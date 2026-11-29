"""OpenBus Stride API client with route-level GPS stop-crossing interpolation & SQLite caching."""
from __future__ import annotations

import concurrent.futures
import datetime as dt
import math
import sqlite3
import threading
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable

import httpx

from kav_emet.calendar_il import PY_TO_DOW
from kav_emet.config import (
    GPS_MAX_BRACKET_GAP_S,
    GPS_MAX_INTERP_DIST_M,
    GPS_MAX_NEAREST_DIST_M,
    STRIDE_BASE_URL,
    STRIDE_MAX_CONCURRENCY,
    STRIDE_RIDE_BATCH_SIZE,
    STRIDE_TIMEOUT_SEC,
)
from kav_emet.db import db_session
from kav_emet.gtfs import get_route_pattern_stops, haversine_m


def _to_local_xy(lat: float, lon: float, ref_lat: float, ref_lon: float) -> tuple[float, float]:
    x = (lon - ref_lon) * math.cos(math.radians(ref_lat)) * 111320.0
    y = (lat - ref_lat) * 111320.0
    return x, y


def interpolate_stop_crossing(
    pings: list[tuple[float, float, float]],
    target_lat: float,
    target_lon: float,
    min_ts: float | None = None,
    max_dist_m: float = GPS_MAX_NEAREST_DIST_M,
    max_interp_dist_m: float = GPS_MAX_INTERP_DIST_M,
    max_gap_s: float = GPS_MAX_BRACKET_GAP_S,
) -> tuple[float, float] | None:
    """
    Given time-sorted GPS pings [(epoch_s, lat, lon), ...] for one ride,
    find the interpolated timestamp when the bus passed closest to (target_lat, target_lon).
    If min_ts is provided, restricts search to pings at or after min_ts - 60s (monotonic along route).
    Returns (crossing_epoch_s, distance_m) or None.
    """
    if len(pings) < 2:
        return None

    # Quick lat/lon prefilter to skip rides nowhere near stop
    best_k = -1
    best_d = 1e9
    for i, (ts, lat, lon) in enumerate(pings):
        if min_ts is not None and ts < min_ts - 60.0:
            continue
        if abs(lat - target_lat) > 0.006 or abs(lon - target_lon) > 0.007:
            continue
        d = haversine_m(lat, lon, target_lat, target_lon)
        if d < best_d:
            best_d = d
            best_k = i

    if best_k < 0 or best_d > max_dist_m:
        return None

    best_t = pings[best_k][0]
    proj_d = best_d

    for a_idx, b_idx in ((best_k - 1, best_k), (best_k, best_k + 1)):
        if a_idx < 0 or b_idx >= len(pings):
            continue
        ta, lata, lona = pings[a_idx]
        tb, latb, lonb = pings[b_idx]
        gap = tb - ta
        if gap <= 0 or gap > max_gap_s:
            continue
        ax, ay = _to_local_xy(lata, lona, target_lat, target_lon)
        bx, by = _to_local_xy(latb, lonb, target_lat, target_lon)
        vx, vy = bx - ax, by - ay
        v2 = vx * vx + vy * vy
        if v2 < 1.0:
            continue
        alpha = max(0.0, min(1.0, -(ax * vx + ay * vy) / v2))
        px, py = ax + alpha * vx, ay + alpha * vy
        d = math.hypot(px, py)
        if d < proj_d:
            proj_d = d
            best_t = ta + alpha * gap

    if proj_d > max_interp_dist_m:
        return None
    if min_ts is not None and best_t < min_ts - 30.0:
        return None
    return best_t, proj_d


class StrideClient:
    """Thread-safe, resilient HTTP client for Hasadna's OpenBus Stride API."""

    def __init__(self, base_url: str = STRIDE_BASE_URL, timeout: float = STRIDE_TIMEOUT_SEC) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._local = threading.local()
        self._clients: list[httpx.Client] = []
        self._lock = threading.Lock()

    def _get_client(self) -> httpx.Client:
        c = getattr(self._local, "client", None)
        if c is None:
            c = httpx.Client(
                base_url=self.base_url,
                timeout=self.timeout,
                headers={"User-Agent": "KavEmet/0.1 (personal-transit-analytics)"},
                limits=httpx.Limits(max_connections=4, max_keepalive_connections=2),
            )
            self._local.client = c
            with self._lock:
                self._clients.append(c)
        return c

    def close(self) -> None:
        with self._lock:
            for c in self._clients:
                try:
                    c.close()
                except Exception:
                    pass
            self._clients.clear()

    def get_json(self, path: str, params: dict[str, Any], retries: int = 3) -> Any:
        last_err: Exception | None = None
        for attempt in range(retries):
            try:
                resp = self._get_client().get(path, params=params)
                if resp.status_code in (429, 502, 503, 504):
                    time.sleep(1.5 * (attempt + 1))
                    continue
                resp.raise_for_status()
                return resp.json()
            except Exception as e:
                last_err = e
                if attempt < retries - 1:
                    time.sleep(1.2 * (attempt + 1))
        raise RuntimeError(f"Stride API request failed for {path}: {last_err}")

    def resolve_siri_route_id(self, conn: sqlite3.Connection, line_ref: int, operator_ref: int) -> int | None:
        row = conn.execute(
            "SELECT siri_route_id FROM siri_route_map WHERE line_ref = ? AND operator_ref = ?",
            (line_ref, operator_ref),
        ).fetchone()
        if row:
            return int(row["siri_route_id"])

        data = self.get_json(
            "/siri_routes/list",
            {"line_refs": str(line_ref), "operator_refs": str(operator_ref), "limit": 5},
        )
        if not data:
            return None
        siri_route_id = int(data[0]["id"])
        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        conn.execute(
            """INSERT OR REPLACE INTO siri_route_map(line_ref, operator_ref, siri_route_id, updated_at)
               VALUES (?, ?, ?, ?)""",
            (line_ref, operator_ref, siri_route_id, now_iso),
        )
        conn.commit()
        return siri_route_id

    def fetch_day_crossings(
        self,
        siri_route_id: int,
        day: dt.date,
        pattern_stops: list[dict[str, Any]],
    ) -> tuple[int, list[tuple[Any, ...]]]:
        """
        Fetch all SIRI rides & GPS locations for (siri_route_id, day) and compute
        interpolated crossing timestamps for ALL stops on the route pattern.
        Returns (ride_count, crossing_rows_for_sqlite).
        """
        t_from = f"{day.isoformat()}T02:30:00+00:00"
        t_to = f"{day.isoformat()}T22:30:00+00:00"
        rides = self.get_json(
            "/siri_rides/list",
            {
                "siri_route_ids": str(siri_route_id),
                "scheduled_start_time_from": t_from,
                "scheduled_start_time_to": t_to,
                "limit": 300,
            },
        )
        if not rides:
            return 0, []

        ride_ids = [int(r["id"]) for r in rides]
        pings_by_ride: dict[int, list[tuple[float, float, float]]] = defaultdict(list)

        for i in range(0, len(ride_ids), STRIDE_RIDE_BATCH_SIZE):
            batch = ",".join(str(x) for x in ride_ids[i : i + STRIDE_RIDE_BATCH_SIZE])
            offset = 0
            while True:
                svl = self.get_json(
                    "/siri_vehicle_locations/list",
                    {"siri_rides__ids": batch, "limit": 5000, "offset": offset},
                )
                for p in svl:
                    ts = dt.datetime.fromisoformat(p["recorded_at_time"]).timestamp()
                    pings_by_ride[int(p["siri_ride__id"])].append((ts, float(p["lat"]), float(p["lon"])))
                if len(svl) < 5000:
                    break
                offset += 5000

        dow = PY_TO_DOW[day.weekday()]
        day_str = day.isoformat()
        rows: list[tuple[Any, ...]] = []

        for r in rides:
            rid = int(r["id"])
            raw_pings = pings_by_ride.get(rid)
            if not raw_pings or len(raw_pings) < 4:
                continue

            # Sort & deduplicate timestamps
            raw_pings.sort(key=lambda x: x[0])
            pings: list[tuple[float, float, float]] = []
            last_ts = -1.0
            for p in raw_pings:
                if p[0] != last_ts:
                    pings.append(p)
                    last_ts = p[0]

            sched_start_ts = (
                dt.datetime.fromisoformat(r["scheduled_start_time"]).timestamp()
                if r.get("scheduled_start_time")
                else None
            )
            vehicle_ref = str(r.get("vehicle_ref") or "")

            last_crossing_ts: float | None = None
            for st in pattern_stops:
                res = interpolate_stop_crossing(
                    pings,
                    float(st["lat"]),
                    float(st["lon"]),
                    min_ts=last_crossing_ts,
                )
                if res is not None:
                    cross_ts, dist_m = res
                    # Keep monotonic progress along route
                    if last_crossing_ts is None or cross_ts >= last_crossing_ts - 15.0:
                        last_crossing_ts = max(last_crossing_ts or cross_ts, cross_ts)
                        rows.append(
                            (
                                siri_route_id,
                                day_str,
                                dow,
                                rid,
                                vehicle_ref,
                                sched_start_ts,
                                int(st["stop_code"]),
                                int(st["stop_sequence"]),
                                round(cross_ts, 2),
                                round(dist_m, 1),
                            )
                        )

        return len(rides), rows

    def fetch_rides_execution(
        self,
        line_ref: int,
        operator_ref: int,
        date_from: dt.date,
        date_to: dt.date,
    ) -> list[dict[str, Any]]:
        """Fetch scheduled vs executed rides for Ghost Bus & Terminus Delay metrics."""
        out: list[dict[str, Any]] = []
        offset = 0
        while True:
            batch = self.get_json(
                "/rides_execution/list",
                {
                    "date_from": date_from.isoformat(),
                    "date_to": date_to.isoformat(),
                    "operator_ref": str(operator_ref),
                    "line_ref": str(line_ref),
                    "limit": 1000,
                    "offset": offset,
                },
            )
            if not batch:
                break
            out.extend(batch)
            if len(batch) < 1000:
                break
            offset += 1000
        return out


def ensure_route_data_cached(
    line_ref: int,
    operator_ref: int,
    dates: list[dt.date],
    db_path: Path | None = None,
    progress_cb: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """
    Ensure SIRI GPS stop crossings AND rides_execution records are cached in SQLite
    for (line_ref, operator_ref) across `dates`. Only missing dates hit the live API.
    """
    client = StrideClient()
    try:
        with db_session(db_path) as conn:
            siri_route_id = client.resolve_siri_route_id(conn, line_ref, operator_ref)
            if siri_route_id is None:
                return {"siri_route_id": None, "fetched_days": 0, "cached_days": 0, "error": "SIRI route not found"}

            pattern_stops = get_route_pattern_stops(conn, line_ref)
            if not pattern_stops:
                return {"siri_route_id": siri_route_id, "fetched_days": 0, "cached_days": 0, "error": "GTFS route pattern missing"}

            date_strs = [d.isoformat() for d in dates]
            ph = ",".join("?" for _ in date_strs)
            existing_gps = {
                r["date"]
                for r in conn.execute(
                    f"SELECT date FROM route_day_fetches WHERE siri_route_id = ? AND date IN ({ph})",
                    [siri_route_id, *date_strs],
                ).fetchall()
            }
            existing_exec = {
                r["date"]
                for r in conn.execute(
                    f"SELECT date FROM rides_execution_fetches WHERE line_ref = ? AND operator_ref = ? AND date IN ({ph})",
                    [line_ref, operator_ref, *date_strs],
                ).fetchall()
            }

        missing_gps_days = [d for d in dates if d.isoformat() not in existing_gps]
        missing_exec_days = [d for d in dates if d.isoformat() not in existing_exec]

        total_steps = len(missing_gps_days) + (1 if missing_exec_days else 0)
        done_steps = 0

        if progress_cb:
            progress_cb(
                {
                    "stage": "fetching",
                    "line_ref": line_ref,
                    "cached_days": len(existing_gps),
                    "missing_days": len(missing_gps_days),
                    "done_days": 0,
                    "total_days": len(missing_gps_days),
                    "progress": 0.05 if total_steps > 0 else 1.0,
                }
            )

        # Fetch missing rides_execution AND missing GPS days concurrently in one pool!
        total_rides_fetched = 0
        if missing_gps_days or missing_exec_days:
            def _run_exec() -> None:
                exec_rows = client.fetch_rides_execution(
                    line_ref, operator_ref, min(missing_exec_days), max(missing_exec_days)
                )
                now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
                to_insert: list[tuple[Any, ...]] = []
                for item in exec_rows:
                    p_str = item.get("planned_start_time")
                    if not p_str:
                        continue
                    p_dt = dt.datetime.fromisoformat(p_str)
                    day_iso = p_dt.date().isoformat()
                    dow = PY_TO_DOW[p_dt.date().weekday()]
                    a_str = item.get("actual_start_time")
                    a_ts = dt.datetime.fromisoformat(a_str).timestamp() if a_str else None
                    to_insert.append(
                        (
                            line_ref,
                            operator_ref,
                            day_iso,
                            dow,
                            int(item["gtfs_ride_id"]),
                            p_dt.timestamp(),
                            a_ts,
                        )
                    )
                with db_session(db_path) as conn:
                    conn.executemany(
                        """INSERT OR REPLACE INTO rides_execution
                           (line_ref, operator_ref, date, dow, gtfs_ride_id, planned_start_ts, actual_start_ts)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        to_insert,
                    )
                    conn.executemany(
                        """INSERT OR REPLACE INTO rides_execution_fetches
                           (line_ref, operator_ref, date, fetched_at) VALUES (?, ?, ?, ?)""",
                        [(line_ref, operator_ref, d.isoformat(), now_iso) for d in missing_exec_days],
                    )

            with concurrent.futures.ThreadPoolExecutor(max_workers=STRIDE_MAX_CONCURRENCY + 1) as pool:
                fut_map: dict[concurrent.futures.Future[Any], tuple[str, Any]] = {}
                if missing_exec_days:
                    fut_map[pool.submit(_run_exec)] = ("exec", None)
                for d in missing_gps_days:
                    fut_map[pool.submit(client.fetch_day_crossings, siri_route_id, d, pattern_stops)] = ("gps", d)

                completed_gps = 0
                for fut in concurrent.futures.as_completed(fut_map):
                    kind, d = fut_map[fut]
                    done_steps += 1
                    if kind == "exec":
                        try:
                            fut.result()
                        except Exception:
                            pass
                    else:
                        completed_gps += 1
                        try:
                            ride_count, crossing_rows = fut.result()
                            total_rides_fetched += ride_count
                            now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
                            with db_session(db_path) as conn:
                                if crossing_rows:
                                    conn.executemany(
                                        """INSERT OR REPLACE INTO ride_stop_crossings
                                           (siri_route_id, date, dow, siri_ride_id, vehicle_ref,
                                            scheduled_start_ts, stop_code, stop_sequence, crossing_ts, dist_m)
                                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                                        crossing_rows,
                                    )
                                conn.execute(
                                    """INSERT OR REPLACE INTO route_day_fetches
                                       (siri_route_id, date, ride_count, fetched_at)
                                       VALUES (?, ?, ?, ?)""",
                                    (siri_route_id, d.isoformat(), ride_count, now_iso),
                                )
                        except Exception:
                            pass

                    if progress_cb:
                        progress_cb(
                            {
                                "stage": "fetching",
                                "line_ref": line_ref,
                                "cached_days": len(existing_gps),
                                "missing_days": len(missing_gps_days),
                                "done_days": completed_gps,
                                "total_days": len(missing_gps_days),
                                "last_date": d.isoformat() if d else None,
                                "rides_fetched": total_rides_fetched,
                                "progress": round(done_steps / max(1, total_steps), 3),
                            }
                        )

        return {
            "siri_route_id": siri_route_id,
            "fetched_days": len(missing_gps_days),
            "cached_days": len(existing_gps),
            "rides_fetched": total_rides_fetched,
        }
    finally:
        client.close()
