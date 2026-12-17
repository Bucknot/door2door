"""Background job runner with live Server-Sent Events (SSE) progress updates."""
from __future__ import annotations

import asyncio
import datetime as dt
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from kav_emet.analytics import analyze_line_segment
from kav_emet.calendar_il import build_date_list, normalize_days_of_week
from kav_emet.car import fetch_car_comparison_for_dows
from kav_emet.config import IL_TZ
from kav_emet.db import db_session
from kav_emet.gtfs import download_gtfs_zip, find_direct_lines, index_gtfs_zip
from kav_emet.router import discover_multimodal_itineraries, is_dedicated_track_mode
from kav_emet.stride import ensure_route_data_cached
from kav_emet.trip_eval import evaluate_multimodal_itinerary


@dataclass
class JobState:
    id: str
    kind: str  # 'analyze' | 'gtfs_refresh'
    status: str = "queued"  # queued | running | done | error
    progress: float = 0.0
    message: str = ""
    details: dict[str, Any] = field(default_factory=dict)
    result: dict[str, Any] | None = None
    error: str | None = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


class JobManager:
    def __init__(self) -> None:
        self._jobs: dict[str, JobState] = {}
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[tuple[asyncio.AbstractEventLoop, asyncio.Queue[dict[str, Any]]]]] = {}

    def get(self, job_id: str) -> JobState | None:
        with self._lock:
            return self._jobs.get(job_id)

    def _emit(self, job: JobState) -> None:
        job.updated_at = time.time()
        payload = {
            "id": job.id,
            "kind": job.kind,
            "status": job.status,
            "progress": round(job.progress, 3),
            "message": job.message,
            "details": job.details,
            "error": job.error,
        }
        with self._lock:
            subs = list(self._subscribers.get(job.id, []))
        for loop, q in subs:
            loop.call_soon_threadsafe(q.put_nowait, payload)

    def subscribe(self, job_id: str, loop: asyncio.AbstractEventLoop) -> asyncio.Queue[dict[str, Any]]:
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        with self._lock:
            self._subscribers.setdefault(job_id, []).append((loop, q))
            job = self._jobs.get(job_id)
        if job:
            q.put_nowait(
                {
                    "id": job.id,
                    "kind": job.kind,
                    "status": job.status,
                    "progress": round(job.progress, 3),
                    "message": job.message,
                    "details": job.details,
                    "error": job.error,
                }
            )
        return q

    def unsubscribe(self, job_id: str, q: asyncio.Queue[dict[str, Any]]) -> None:
        with self._lock:
            subs = self._subscribers.get(job_id, [])
            self._subscribers[job_id] = [(lp, qq) for lp, qq in subs if qq is not q]

    def start_gtfs_refresh(self, download: bool = True) -> JobState:
        job = JobState(id=uuid.uuid4().hex[:12], kind="gtfs_refresh", status="running", message="Starting GTFS update...")
        with self._lock:
            self._jobs[job.id] = job

        def _worker() -> None:
            try:
                def cb(msg: str, pct: float) -> None:
                    job.message = msg
                    job.progress = pct
                    self._emit(job)

                if download:
                    download_gtfs_zip(progress_cb=cb)
                stats = index_gtfs_zip(progress_cb=cb)
                job.status = "done"
                job.progress = 1.0
                job.message = f"Indexed {stats['stops']:,} stops & {stats['routes']:,} routes in {stats['elapsed_sec']}s"
                job.result = stats
                self._emit(job)
            except Exception as e:
                job.status = "error"
                job.error = str(e)
                job.message = f"GTFS update failed: {e}"
                self._emit(job)

        threading.Thread(target=_worker, daemon=True).start()
        return job

    def start_analysis(
        self,
        origin_stop_code: int,
        dest_stop_code: int,
        radius_m: int = 0,
        route_ids: list[int] | None = None,
        num_days: int = 15,
        include_friday: bool = False,
        exclude_holidays: bool = True,
        start_min: int = 7 * 60 + 30,
        end_min: int = 8 * 60 + 45,
        end_date_iso: str | None = None,
        days_of_week: list[str] | None = None,
    ) -> JobState:
        norm_dows = normalize_days_of_week(days_of_week, include_friday=include_friday)
        eff_include_friday = "Fri" in norm_dows
        params: dict[str, Any] = {
            "mode": "stop",
            "origin_stop_code": origin_stop_code,
            "dest_stop_code": dest_stop_code,
            "radius_m": radius_m,
            "route_ids": list(route_ids) if route_ids else None,
            "num_days": num_days,
            "include_friday": eff_include_friday,
            "days_of_week": norm_dows,
            "exclude_holidays": exclude_holidays,
            "start_min": start_min,
            "end_min": end_min,
            "end_date": end_date_iso,
        }
        job = JobState(
            id=uuid.uuid4().hex[:12],
            kind="analyze",
            status="running",
            progress=0.02,
            message="Discovering direct lines...",
        )
        with self._lock:
            self._jobs[job.id] = job

        def _worker() -> None:
            t0 = time.time()
            try:
                # Default end_date = yesterday in Israel time (today's SIRI rides are still in progress)
                if end_date_iso:
                    end_d = dt.date.fromisoformat(end_date_iso)
                else:
                    end_d = dt.datetime.now(IL_TZ).date() - dt.timedelta(days=1)

                dates, skipped_holidays = build_date_list(
                    end_date=end_d,
                    num_days=max(3, min(40, num_days)),
                    include_friday=eff_include_friday,
                    exclude_holidays=exclude_holidays,
                    days_of_week=norm_dows,
                )

                with db_session() as conn:
                    discovery = find_direct_lines(conn, origin_stop_code, dest_stop_code, radius_m=radius_m)

                # Fetch historical car benchmark concurrently while transit data loads
                car_holder: dict[str, Any] = {"data": None}
                car_thread: threading.Thread | None = None
                if discovery.get("origin") and discovery.get("dest"):
                    orig_s, dest_s = discovery["origin"], discovery["dest"]
                    def _run_car_stop() -> None:
                        car_holder["data"] = fetch_car_comparison_for_dows(
                            float(orig_s["lat"]), float(orig_s["lon"]),
                            float(dest_s["lat"]), float(dest_s["lon"]),
                            days_of_week=norm_dows,
                        )
                    car_thread = threading.Thread(target=_run_car_stop, daemon=True)
                    car_thread.start()

                all_lines = discovery["lines"]
                if not all_lines:
                    if car_thread:
                        car_thread.join(timeout=12.0)
                    job.status = "done"
                    job.progress = 1.0
                    job.message = "No direct lines found between these stops."
                    job.result = {
                        "mode": "stop",
                        "origin": discovery["origin"],
                        "dest": discovery["dest"],
                        "radius_m": radius_m,
                        "dates": [d.isoformat() for d in dates],
                        "days_of_week": norm_dows,
                        "skipped_holidays": skipped_holidays,
                        "analyses": [],
                        "car_comparison": car_holder["data"],
                        "elapsed_sec": round(time.time() - t0, 1),
                        "params": params,
                        "generated_at": dt.datetime.now(IL_TZ).isoformat(timespec="seconds"),
                    }
                    self._emit(job)
                    return

                # Select requested route_ids, or top 4 highest-frequency direct lines (deduped by route_short_name)
                if route_ids:
                    wanted = set(route_ids)
                    selected_lines = [ln for ln in all_lines if ln["route_id"] in wanted]
                else:
                    selected_lines = []
                    seen_short: set[str] = set()
                    for ln in all_lines:
                        key = f"{ln['operator_ref']}:{ln['route_short_name']}"
                        if key not in seen_short:
                            seen_short.add(key)
                            selected_lines.append(ln)
                        if len(selected_lines) >= 4:
                            break

                analyses: list[dict[str, Any]] = []
                n_lines = len(selected_lines)

                for idx, ln in enumerate(selected_lines):
                    base_p = idx / n_lines
                    span_p = 1.0 / n_lines
                    job.message = f"Fetching Line {ln['route_short_name']} ({ln['agency_name']}) [{idx + 1}/{n_lines}]..."
                    job.progress = round(base_p + 0.05 * span_p, 3)
                    job.details = {"current_line": ln["route_short_name"], "line_index": idx + 1, "line_total": n_lines}
                    self._emit(job)

                    def line_cb(info: dict[str, Any]) -> None:
                        job.progress = round(base_p + span_p * (0.1 + 0.85 * info.get("progress", 0.0)), 3)
                        job.details = {
                            **info,
                            "current_line": ln["route_short_name"],
                            "line_index": idx + 1,
                            "line_total": n_lines,
                        }
                        if info.get("missing_days", 0) == 0:
                            job.message = f"Line {ln['route_short_name']}: loaded {info['cached_days']} days from local cache"
                        else:
                            job.message = (
                                f"Line {ln['route_short_name']}: fetched {info['done_days']}/{info['missing_days']} "
                                f"new days ({info['cached_days']} cached)"
                            )
                        self._emit(job)

                    cache_res = ensure_route_data_cached(
                        line_ref=ln["line_ref"],
                        operator_ref=ln["operator_ref"],
                        dates=dates,
                        progress_cb=line_cb,
                    )

                    with db_session() as conn:
                        analysis = analyze_line_segment(
                            conn,
                            ln,
                            dates=dates,
                            start_min=start_min,
                            end_min=end_min,
                        )
                        analysis["cache_info"] = cache_res
                        analyses.append(analysis)

                # Rank lines by effective door-to-door time (or window mean, fallback overall mean)
                def _rank_key(a: dict[str, Any]) -> tuple[int, float]:
                    if a["effective_door_to_door_min"] is not None:
                        return (0, a["effective_door_to_door_min"])
                    if a["window"] is not None:
                        return (1, a["window"]["mean"])
                    if a["overall"] is not None:
                        return (2, a["overall"]["mean"])
                    return (3, 9999.0)

                analyses.sort(key=_rank_key)
                if car_thread:
                    car_thread.join(timeout=12.0)

                job.status = "done"
                job.progress = 1.0
                job.message = f"Done in {time.time() - t0:.1f}s"
                job.result = {
                    "mode": "stop",
                    "origin": discovery["origin"],
                    "dest": discovery["dest"],
                    "radius_m": radius_m,
                    "start_min": start_min,
                    "end_min": end_min,
                    "dates": [d.isoformat() for d in dates],
                    "days_of_week": norm_dows,
                    "skipped_holidays": skipped_holidays,
                    "available_lines_count": len(all_lines),
                    "analyses": analyses,
                    "car_comparison": car_holder["data"],
                    "elapsed_sec": round(time.time() - t0, 1),
                    "params": params,
                    "generated_at": dt.datetime.now(IL_TZ).isoformat(timespec="seconds"),
                }
                self._emit(job)
            except Exception as e:
                job.status = "error"
                job.error = str(e)
                job.message = f"Analysis failed: {e}"
                self._emit(job)

        threading.Thread(target=_worker, daemon=True).start()
        return job

    def start_address_analysis(
        self,
        origin_lat: float,
        origin_lon: float,
        origin_label: str,
        dest_lat: float,
        dest_lon: float,
        dest_label: str,
        max_walk_m: int = 1000,
        allow_transfers: bool = True,
        num_days: int = 15,
        include_friday: bool = False,
        exclude_holidays: bool = True,
        start_min: int = 7 * 60 + 30,
        end_min: int = 8 * 60 + 45,
        end_date_iso: str | None = None,
        max_itineraries: int = 6,
        days_of_week: list[str] | None = None,
    ) -> JobState:
        norm_dows = normalize_days_of_week(days_of_week, include_friday=include_friday)
        eff_include_friday = "Fri" in norm_dows
        params: dict[str, Any] = {
            "mode": "address",
            "max_walk_m": max_walk_m,
            "allow_transfers": allow_transfers,
            "num_days": num_days,
            "include_friday": eff_include_friday,
            "days_of_week": norm_dows,
            "exclude_holidays": exclude_holidays,
            "start_min": start_min,
            "end_min": end_min,
            "end_date": end_date_iso,
            "max_itineraries": max_itineraries,
        }
        job = JobState(
            id=uuid.uuid4().hex[:12],
            kind="trip_analyze",
            status="running",
            progress=0.03,
            message="Discovering multimodal routes (buses, light rail, transfers)...",
        )
        with self._lock:
            self._jobs[job.id] = job

        def _worker() -> None:
            t0 = time.time()
            try:
                if end_date_iso:
                    end_d = dt.date.fromisoformat(end_date_iso)
                else:
                    end_d = dt.datetime.now(IL_TZ).date() - dt.timedelta(days=1)

                dates, skipped_holidays = build_date_list(
                    end_date=end_d,
                    num_days=max(3, min(40, num_days)),
                    include_friday=eff_include_friday,
                    exclude_holidays=exclude_holidays,
                    days_of_week=norm_dows,
                )

                # Fetch historical car benchmark concurrently with route discovery & Stride GPS
                car_holder: dict[str, Any] = {"data": None}
                def _run_car_addr() -> None:
                    car_holder["data"] = fetch_car_comparison_for_dows(
                        origin_lat, origin_lon, dest_lat, dest_lon,
                        days_of_week=norm_dows,
                    )
                car_thread = threading.Thread(target=_run_car_addr, daemon=True)
                car_thread.start()

                with db_session() as conn:
                    disc = discover_multimodal_itineraries(
                        conn,
                        origin_lat=origin_lat,
                        origin_lon=origin_lon,
                        dest_lat=dest_lat,
                        dest_lon=dest_lon,
                        max_walk_m=max_walk_m,
                        allow_transfers=allow_transfers,
                        start_min=start_min,
                        end_min=end_min,
                        max_results=max_itineraries,
                        enrich_osrm=True,
                    )

                itineraries = disc["itineraries"]
                if not itineraries:
                    car_thread.join(timeout=12.0)
                    job.status = "done"
                    job.progress = 1.0
                    job.message = "No transit options found within walking radius."
                    job.result = {
                        "mode": "address",
                        "origin": {"label": origin_label, "lat": origin_lat, "lon": origin_lon},
                        "dest": {"label": dest_label, "lat": dest_lat, "lon": dest_lon},
                        "straight_km": disc["straight_km"],
                        "dates": [d.isoformat() for d in dates],
                        "days_of_week": norm_dows,
                        "skipped_holidays": skipped_holidays,
                        "itineraries": [],
                        "car_comparison": car_holder["data"],
                        "elapsed_sec": round(time.time() - t0, 1),
                        "params": params,
                        "generated_at": dt.datetime.now(IL_TZ).isoformat(timespec="seconds"),
                    }
                    self._emit(job)
                    return

                # Collect unique BUS legs needing SIRI GPS data (rail/LRT uses dedicated-track GTFS)
                bus_routes: dict[tuple[int, int], str] = {}
                for it in itineraries:
                    for leg in it["legs"]:
                        if not is_dedicated_track_mode(leg["mode"]):
                            bus_routes[(int(leg["line_ref"]), int(leg["operator_ref"]))] = (
                                f"{leg['route_short_name']} ({leg['agency_name']})"
                            )

                route_items = list(bus_routes.items())
                n_routes = len(route_items)
                job.progress = 0.08
                job.message = f"Found {len(itineraries)} itineraries ({n_routes} bus lines to measure)..."
                self._emit(job)

                for idx, ((line_ref, operator_ref), label) in enumerate(route_items):
                    base_p = 0.08 + 0.80 * (idx / max(1, n_routes))
                    span_p = 0.80 / max(1, n_routes)

                    def r_cb(info: dict[str, Any]) -> None:
                        job.progress = round(base_p + span_p * info.get("progress", 0.0), 3)
                        if info.get("missing_days", 0) == 0:
                            job.message = f"[{idx + 1}/{n_routes}] Line {label}: loaded {info['cached_days']} days from cache"
                        else:
                            job.message = (
                                f"[{idx + 1}/{n_routes}] Line {label}: fetched {info['done_days']}/{info['missing_days']} "
                                f"days ({info['cached_days']} cached)"
                            )
                        self._emit(job)

                    ensure_route_data_cached(
                        line_ref=line_ref,
                        operator_ref=operator_ref,
                        dates=dates,
                        progress_cb=r_cb,
                    )

                job.progress = 0.92
                job.message = "Running empirical door-to-door & transfer simulations..."
                self._emit(job)

                evaluated: list[dict[str, Any]] = []
                with db_session() as conn:
                    for it in itineraries:
                        ev = evaluate_multimodal_itinerary(
                            conn, it, dates=dates, start_min=start_min, end_min=end_min
                        )
                        if ev["overall_d2d"] is not None:
                            evaluated.append(ev)

                # Rank by real empirical Door-to-Door Mean in target window (prefer measured GPS/Rail over gtfs_fallback)
                def _d2d_rank(ev: dict[str, Any]) -> tuple[int, int, float]:
                    is_fallback = 1 if ev.get("data_source") == "gtfs_fallback" else 0
                    if ev["window_d2d"] is not None:
                        return (is_fallback, 0, float(ev["window_d2d"]["mean"]))
                    if ev["overall_d2d"] is not None:
                        return (is_fallback, 1, float(ev["overall_d2d"]["mean"]))
                    return (is_fallback, 2, 9999.0)

                evaluated.sort(key=_d2d_rank)
                car_thread.join(timeout=12.0)

                job.status = "done"
                job.progress = 1.0
                job.message = f"Analyzed {len(evaluated)} multimodal options in {time.time() - t0:.1f}s"
                job.result = {
                    "mode": "address",
                    "origin": {"label": origin_label, "lat": origin_lat, "lon": origin_lon},
                    "dest": {"label": dest_label, "lat": dest_lat, "lon": dest_lon},
                    "straight_km": disc["straight_km"],
                    "max_walk_m": max_walk_m,
                    "allow_transfers": allow_transfers,
                    "start_min": start_min,
                    "end_min": end_min,
                    "dates": [d.isoformat() for d in dates],
                    "days_of_week": norm_dows,
                    "skipped_holidays": skipped_holidays,
                    "itineraries": evaluated,
                    "car_comparison": car_holder["data"],
                    "elapsed_sec": round(time.time() - t0, 1),
                    "params": params,
                    "generated_at": dt.datetime.now(IL_TZ).isoformat(timespec="seconds"),
                }
                self._emit(job)
            except Exception as e:
                job.status = "error"
                job.error = str(e)
                job.message = f"Address analysis failed: {e}"
                self._emit(job)

        threading.Thread(target=_worker, daemon=True).start()
        return job


job_manager = JobManager()
