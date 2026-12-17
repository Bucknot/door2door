"""FastAPI backend for Kav Emet — REST API, SSE live progress streaming, and SPA serving."""
from __future__ import annotations

import asyncio
import datetime as dt
import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from kav_emet import __version__
from kav_emet.calendar_il import VALID_DOWS, normalize_days_of_week
from kav_emet.car import fetch_car_profile, get_google_quota_status
from kav_emet.config import CARTO_API_KEY, GTFS_ZIP_PATH
from kav_emet.db import db_session, init_db
from kav_emet.export_html import export_filename, render_standalone_html
from kav_emet.geocode import reverse_geocode, search_places
from kav_emet.gtfs import find_direct_lines, find_reverse_stop_pair, get_stop_by_code, search_stops
from kav_emet.jobs import job_manager
from kav_emet.ride_stops import build_ride_stops_snapshot, get_ride_stop_progression
from kav_emet.router import discover_multimodal_itineraries

STATIC_DIR = Path(__file__).resolve().parent / "static"


class AnalyzeRequest(BaseModel):
    origin_stop_code: int
    dest_stop_code: int
    radius_m: int = Field(default=0, ge=0, le=2000)
    route_ids: list[int] | None = None
    num_days: int = Field(default=15, ge=3, le=40)
    include_friday: bool = False
    days_of_week: list[str] | None = None
    exclude_holidays: bool = True
    start_min: int = Field(default=7 * 60 + 30, ge=0, le=1439)
    end_min: int = Field(default=8 * 60 + 45, ge=1, le=1439)
    end_date: str | None = None


class TripAnalyzeRequest(BaseModel):
    origin_lat: float
    origin_lon: float
    origin_label: str = "Origin"
    dest_lat: float
    dest_lon: float
    dest_label: str = "Destination"
    max_walk_m: int = Field(default=1000, ge=200, le=2000)
    allow_transfers: bool = True
    num_days: int = Field(default=15, ge=3, le=40)
    include_friday: bool = False
    days_of_week: list[str] | None = None
    exclude_holidays: bool = True
    start_min: int = Field(default=7 * 60 + 30, ge=0, le=1439)
    end_min: int = Field(default=8 * 60 + 45, ge=1, le=1439)
    end_date: str | None = None
    max_itineraries: int = Field(default=6, ge=1, le=8)


class SaveCommuteRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    mode: str = Field(default="stop", pattern="^(stop|address)$")
    origin_stop_code: int | None = None
    dest_stop_code: int | None = None
    origin_label: str | None = None
    origin_lat: float | None = None
    origin_lon: float | None = None
    dest_label: str | None = None
    dest_lat: float | None = None
    dest_lon: float | None = None
    radius_m: int = Field(default=0, ge=0, le=2000)
    preferred_start: str = "07:30"
    preferred_end: str = "08:45"
    preferred_days: str | None = None


class RefreshGtfsRequest(BaseModel):
    download: bool = True


def create_app() -> FastAPI:
    init_db()
    app = FastAPI(
        title="דלת לדלת / Door2Door — Empirical Israeli Transit & Car Analytics",
        version=__version__,
    )

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/", response_class=HTMLResponse)
    def serve_index() -> Any:
        index_path = STATIC_DIR / "index.html"
        if not index_path.exists():
            return HTMLResponse("<h1>Kav Emet UI not found</h1>", status_code=404)
        return FileResponse(
            index_path,
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0",
            },
        )

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        with db_session() as conn:
            meta = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM meta").fetchall()}
            stops_count = conn.execute("SELECT COUNT(*) FROM stops").fetchone()[0]
            routes_count = conn.execute("SELECT COUNT(*) FROM routes").fetchone()[0]
            cached_days = conn.execute("SELECT COUNT(*) FROM route_day_fetches").fetchone()[0]
            cached_crossings = conn.execute("SELECT COUNT(*) FROM ride_stop_crossings").fetchone()[0]
            cached_exec = conn.execute("SELECT COUNT(*) FROM rides_execution").fetchone()[0]
            google_quota = get_google_quota_status(conn)
        return {
            "status": "ok",
            "version": __version__,
            "carto_api_key": CARTO_API_KEY,
            "gtfs_indexed": stops_count > 0 and routes_count > 0,
            "gtfs_zip_present": GTFS_ZIP_PATH.exists(),
            "gtfs_indexed_at": meta.get("gtfs_indexed_at"),
            "stops_count": stops_count,
            "routes_count": routes_count,
            "google_routes_quota": google_quota,
            "siri_cache": {
                "route_days": cached_days,
                "stop_crossings": cached_crossings,
                "execution_records": cached_exec,
            },
        }

    @app.get("/api/rides/{siri_ride_id}/stops")
    def api_ride_stops(
        siri_ride_id: int,
        line_ref: int = Query(...),
        board_seq: int = Query(...),
        alight_seq: int = Query(...),
    ) -> dict[str, Any]:
        """Return actual GPS stop-by-stop progression vs. GTFS schedule for one measured SIRI ride."""
        with db_session() as conn:
            prog = get_ride_stop_progression(conn, siri_ride_id, line_ref, board_seq, alight_seq)
        if prog is None:
            raise HTTPException(status_code=404, detail="Ride stop pattern not found")
        return prog

    @app.get("/api/stops/search")
    def api_search_stops(q: str = Query(..., min_length=1), limit: int = Query(15, ge=1, le=50)) -> list[dict[str, Any]]:
        with db_session() as conn:
            return search_stops(conn, q, limit=limit)

    @app.get("/api/stops/{stop_code}")
    def api_get_stop(stop_code: int) -> dict[str, Any]:
        with db_session() as conn:
            stop = get_stop_by_code(conn, stop_code)
        if not stop:
            raise HTTPException(status_code=404, detail=f"Stop {stop_code} not found")
        return stop

    @app.get("/api/places/search")
    def api_search_places(q: str = Query(..., min_length=1), limit: int = Query(12, ge=1, le=30)) -> list[dict[str, Any]]:
        with db_session() as conn:
            return search_places(conn, q, limit=limit)

    @app.get("/api/places/reverse")
    def api_reverse_place(lat: float = Query(...), lon: float = Query(...)) -> dict[str, Any]:
        with db_session() as conn:
            return reverse_geocode(conn, lat, lon)

    @app.get("/api/trip/discover")
    def api_discover_trip(
        olat: float = Query(...),
        olon: float = Query(...),
        dlat: float = Query(...),
        dlon: float = Query(...),
        max_walk_m: int = Query(1000, ge=200, le=2000),
        allow_transfers: bool = Query(True),
        start_min: int = Query(7 * 60 + 30, ge=0, le=1439),
        end_min: int = Query(8 * 60 + 45, ge=1, le=1439),
    ) -> dict[str, Any]:
        with db_session() as conn:
            return discover_multimodal_itineraries(
                conn,
                origin_lat=olat,
                origin_lon=olon,
                dest_lat=dlat,
                dest_lon=dlon,
                max_walk_m=max_walk_m,
                allow_transfers=allow_transfers,
                start_min=start_min,
                end_min=end_min,
            )

    @app.post("/api/trip/analyze")
    def api_start_trip_analyze(req: TripAnalyzeRequest) -> dict[str, Any]:
        if req.start_min >= req.end_min:
            raise HTTPException(status_code=400, detail="start_min must be earlier than end_min")
        if req.days_of_week is not None:
            valid = [d for d in req.days_of_week if d in VALID_DOWS]
            if not valid:
                raise HTTPException(status_code=400, detail="days_of_week must contain at least one valid day (Sun..Fri)")
        job = job_manager.start_address_analysis(
            origin_lat=req.origin_lat,
            origin_lon=req.origin_lon,
            origin_label=req.origin_label,
            dest_lat=req.dest_lat,
            dest_lon=req.dest_lon,
            dest_label=req.dest_label,
            max_walk_m=req.max_walk_m,
            allow_transfers=req.allow_transfers,
            num_days=req.num_days,
            include_friday=req.include_friday,
            exclude_holidays=req.exclude_holidays,
            start_min=req.start_min,
            end_min=req.end_min,
            end_date_iso=req.end_date,
            max_itineraries=req.max_itineraries,
            days_of_week=req.days_of_week,
        )
        return {"job_id": job.id, "status": job.status}

    @app.get("/api/routes/discover")
    def api_discover_routes(
        origin: int = Query(...),
        dest: int = Query(...),
        radius_m: int = Query(0, ge=0, le=1000),
    ) -> dict[str, Any]:
        with db_session() as conn:
            res = find_direct_lines(conn, origin, dest, radius_m=radius_m)
        if not res["origin"] or not res["dest"]:
            raise HTTPException(status_code=404, detail="Origin or destination stop not found")
        return res

    @app.get("/api/routes/reverse")
    def api_reverse_stops(origin: int = Query(...), dest: int = Query(...)) -> dict[str, Any]:
        with db_session() as conn:
            return find_reverse_stop_pair(conn, origin, dest)

    @app.post("/api/analyze")
    def api_start_analyze(req: AnalyzeRequest) -> dict[str, Any]:
        if req.start_min >= req.end_min:
            raise HTTPException(status_code=400, detail="start_min must be earlier than end_min")
        if req.days_of_week is not None:
            valid = [d for d in req.days_of_week if d in VALID_DOWS]
            if not valid:
                raise HTTPException(status_code=400, detail="days_of_week must contain at least one valid day (Sun..Fri)")
        job = job_manager.start_analysis(
            origin_stop_code=req.origin_stop_code,
            dest_stop_code=req.dest_stop_code,
            radius_m=req.radius_m,
            route_ids=req.route_ids,
            num_days=req.num_days,
            include_friday=req.include_friday,
            exclude_holidays=req.exclude_holidays,
            start_min=req.start_min,
            end_min=req.end_min,
            end_date_iso=req.end_date,
            days_of_week=req.days_of_week,
        )
        return {"job_id": job.id, "status": job.status}

    @app.get("/api/car/profile")
    def api_car_profile(
        olat: float = Query(...),
        olon: float = Query(...),
        dlat: float = Query(...),
        dlon: float = Query(...),
        day_type: str = Query(..., pattern="^(weekday|friday|Sun|Mon|Tue|Wed|Thu|Fri)$"),
        job_id: str | None = Query(None, max_length=64),
    ) -> dict[str, Any]:
        """Fetch (or serve from SQLite cache) the historical car travel-time profile for a specific day of the week."""
        prof = fetch_car_profile(olat, olon, dlat, dlon, day_type=day_type)
        if prof is None:
            raise HTTPException(status_code=404, detail="Car traffic profile unavailable for this route/day")
        # Also attach into the active job's bundle so subsequent offline HTML exports include it
        if job_id and day_type in VALID_DOWS:
            job = job_manager.get(job_id)
            if job and job.result and isinstance(job.result.get("car_comparison"), dict):
                by_dow = job.result["car_comparison"].setdefault("by_dow", {})
                by_dow[day_type] = {
                    "provider": prof["provider"],
                    "has_range": prof.get("has_range", False),
                    "day_type": day_type,
                    "distance_km": prof["distance_km"],
                    "no_traffic_min": prof["no_traffic_min"],
                    "peak_min": prof["peak_min"],
                    "hourly": prof["hourly"],
                }
        return prof

    @app.post("/api/gtfs/refresh")
    def api_refresh_gtfs(req: RefreshGtfsRequest | None = None) -> dict[str, Any]:
        do_download = req.download if req else True
        if not do_download and not GTFS_ZIP_PATH.exists():
            do_download = True
        job = job_manager.start_gtfs_refresh(download=do_download)
        return {"job_id": job.id, "status": job.status}

    @app.get("/api/jobs/{job_id}")
    def api_get_job(job_id: str) -> dict[str, Any]:
        job = job_manager.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        return {
            "id": job.id,
            "kind": job.kind,
            "status": job.status,
            "progress": round(job.progress, 3),
            "message": job.message,
            "details": job.details,
            "result": job.result,
            "error": job.error,
        }

    @app.get("/api/jobs/{job_id}/stream")
    async def api_stream_job(job_id: str) -> StreamingResponse:
        job = job_manager.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        loop = asyncio.get_running_loop()
        q = job_manager.subscribe(job_id, loop)

        async def event_gen():
            try:
                while True:
                    try:
                        event = await asyncio.wait_for(q.get(), timeout=20.0)
                    except asyncio.TimeoutError:
                        yield ": keepalive\n\n"
                        continue
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                    if event.get("status") in ("done", "error"):
                        break
            finally:
                job_manager.unsubscribe(job_id, q)

        return StreamingResponse(event_gen(), media_type="text/event-stream")

    @app.get("/api/jobs/{job_id}/export")
    def api_export_job(
        job_id: str,
        lang: str = Query("he", pattern="^(he|en)$"),
        start_min: int | None = Query(None, ge=0, le=23 * 60 + 59),
        end_min: int | None = Query(None, ge=0, le=23 * 60 + 59),
        dows: str | None = Query(None, max_length=40),
        active_id: str | None = Query(None, max_length=200),
        timed_exit: bool = False,
        car_parking_min: int = Query(0, ge=0, le=30),
        show_car_on_map: bool = False,
        sort_key: str = Query("d", pattern="^(d|w|o|a|dur)$"),
        sort_asc: bool = False,
        theme: str = Query("dark", pattern="^(dark|light)$"),
        include_stops: bool = True,
    ) -> HTMLResponse:
        """Download a full self-contained HTML report (every option, section & measured ride) for a finished job."""
        job = job_manager.get(job_id)
        if not job or job.status != "done" or not job.result:
            raise HTTPException(status_code=404, detail="Completed analysis job not found")

        view = {
            "start_min": start_min,
            "end_min": end_min,
            "dows": dows,
            "active_id": active_id,
            "timed_exit": timed_exit,
            "car_parking_min": car_parking_min,
            "show_car_on_map": show_car_on_map,
            "sort_key": sort_key,
            "sort_asc": sort_asc,
            "theme": theme,
        }
        ride_stops = None
        if include_stops:
            with db_session() as conn:
                ride_stops = build_ride_stops_snapshot(conn, job.result)

        html_doc = render_standalone_html(
            job.result, lang=lang, view=view, ride_stops=ride_stops, carto_key=CARTO_API_KEY or ""
        )
        filename = export_filename(job.result)
        return HTMLResponse(
            content=html_doc,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @app.get("/api/commutes")
    def api_list_commutes() -> list[dict[str, Any]]:
        with db_session() as conn:
            rows = conn.execute(
                """SELECT c.*,
                          s1.stop_name AS origin_name, s1.city AS origin_city,
                          s2.stop_name AS dest_name, s2.city AS dest_city
                   FROM saved_commutes c
                   LEFT JOIN stops s1 ON s1.stop_code = c.origin_stop_code
                   LEFT JOIN stops s2 ON s2.stop_code = c.dest_stop_code
                   ORDER BY c.id DESC"""
            ).fetchall()
            return [dict(r) for r in rows]

    @app.post("/api/commutes")
    def api_save_commute(req: SaveCommuteRequest) -> dict[str, Any]:
        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        clean_days: str | None = None
        if req.preferred_days:
            raw_days = [d.strip() for d in req.preferred_days.split(",") if d.strip() in VALID_DOWS]
            if raw_days:
                clean_days = ",".join(normalize_days_of_week(raw_days))
        with db_session() as conn:
            cur = conn.execute(
                """INSERT INTO saved_commutes
                   (name, mode, origin_stop_code, dest_stop_code,
                    origin_label, origin_lat, origin_lon,
                    dest_label, dest_lat, dest_lon,
                    radius_m, preferred_start, preferred_end, preferred_days, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    req.name.strip(),
                    req.mode,
                    req.origin_stop_code,
                    req.dest_stop_code,
                    req.origin_label,
                    req.origin_lat,
                    req.origin_lon,
                    req.dest_label,
                    req.dest_lat,
                    req.dest_lon,
                    req.radius_m,
                    req.preferred_start,
                    req.preferred_end,
                    clean_days,
                    now_iso,
                ),
            )
            cid = cur.lastrowid
        return {"id": cid, "status": "saved"}

    @app.delete("/api/commutes/{commute_id}")
    def api_delete_commute(commute_id: int) -> dict[str, Any]:
        with db_session() as conn:
            conn.execute("DELETE FROM saved_commutes WHERE id = ?", (commute_id,))
        return {"status": "deleted"}

    @app.delete("/api/cache/siri")
    def api_clear_siri_cache() -> dict[str, Any]:
        with db_session() as conn:
            conn.execute("DELETE FROM ride_stop_crossings")
            conn.execute("DELETE FROM route_day_fetches")
            conn.execute("DELETE FROM rides_execution")
            conn.execute("DELETE FROM rides_execution_fetches")
        return {"status": "cleared"}

    return app


app = create_app()
