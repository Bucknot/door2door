"""Historical traffic car travel-time comparison: Google Routes API (primary) + TomTom fallback + SQLite cache."""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

import httpx

from kav_emet.calendar_il import DOW_TO_PY, VALID_DOWS
from kav_emet.config import (
    GOOGLE_ROUTES_API_KEY,
    GOOGLE_ROUTES_DAILY_CAP,
    GOOGLE_ROUTES_MONTHLY_CAP,
    IL_TZ,
    TOMTOM_API_KEY,
)
from kav_emet.db import db_session

GOOGLE_ROUTES_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"
TOMTOM_ROUTING_URL = "https://api.tomtom.com/routing/1/calculateRoute"

CAR_PROFILE_HOURS = list(range(6, 22))  # 06:00 .. 21:00 matching Kav Emet's hourly profile
# Google queries 8 even hours x 2 models (BEST_GUESS + PESSIMISTIC) = 16 calls per new route,
# then linearly interpolates odd hours so 150 calls/day covers ~9 new routes/day & ~280/month at $0.
GOOGLE_SAMPLE_HOURS = [6, 8, 10, 12, 14, 16, 18, 20]


def _next_representative_weekday(day_type: str = "weekday") -> dt.date:
    """
    Return the next upcoming representative day in Israel time.
    Accepts 'weekday' (Monday), 'friday' (Friday), or specific DOW ('Sun'..'Fri').
    Future timestamps make Google Routes & TomTom use their historical traffic profiles
    for that day-of-week & hour without one-off live incident noise.
    """
    today = dt.datetime.now(IL_TZ).date()
    if day_type in DOW_TO_PY:
        target_wd = DOW_TO_PY[day_type]
    elif day_type == "friday":
        target_wd = 4
    else:
        target_wd = 0  # 0=Monday (typical Israeli workday)
    days_ahead = (target_wd - today.weekday()) % 7
    if days_ahead <= 1:
        days_ahead += 7
    return today + dt.timedelta(days=days_ahead)


def _decode_polyline(encoded: str) -> list[list[float]]:
    """Decode a Google Maps encoded polyline string into [[lat, lon], ...]."""
    coords: list[list[float]] = []
    idx = 0
    lat = 0
    lng = 0
    n = len(encoded)
    while idx < n:
        for is_lng in (False, True):
            shift = 0
            result = 0
            while idx < n:
                b = ord(encoded[idx]) - 63
                idx += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            delta = ~(result >> 1) if (result & 1) else (result >> 1)
            if is_lng:
                lng += delta
            else:
                lat += delta
        coords.append([round(lat / 1e5, 5), round(lng / 1e5, 5)])
    return coords


def _downsample_coords(coords: list[list[float]], max_pts: int = 75) -> list[list[float]]:
    if not coords or len(coords) <= max_pts:
        return coords
    step = (len(coords) - 1) / (max_pts - 1)
    return [coords[min(len(coords) - 1, round(i * step))] for i in range(max_pts)]


def _downsample_tomtom_points(points: list[dict[str, float]], max_pts: int = 75) -> list[list[float]]:
    if not points:
        return []
    coords = [[round(p["latitude"], 5), round(p["longitude"], 5)] for p in points]
    return _downsample_coords(coords, max_pts=max_pts)


# ---------------------------------------------------------------------------
# Local SQLite quota guard for Google Routes API (hard safety net below free tier)
# ---------------------------------------------------------------------------

def get_google_quota_status(conn: sqlite3.Connection | None = None) -> dict[str, int]:
    now_il = dt.datetime.now(IL_TZ)
    day_key = now_il.strftime("%Y-%m-%d")
    mon_key = now_il.strftime("%Y-%m")

    def _read(c: sqlite3.Connection) -> dict[str, int]:
        rows = c.execute(
            "SELECT period_key, request_count FROM api_quota_usage WHERE provider = 'google_routes' AND period_key IN (?, ?)",
            (day_key, mon_key),
        ).fetchall()
        counts = {r["period_key"]: int(r["request_count"]) for r in rows}
        return {
            "daily_used": counts.get(day_key, 0),
            "daily_cap": GOOGLE_ROUTES_DAILY_CAP,
            "monthly_used": counts.get(mon_key, 0),
            "monthly_cap": GOOGLE_ROUTES_MONTHLY_CAP,
        }

    if conn is not None:
        return _read(conn)
    with db_session() as c:
        return _read(c)


def _record_google_calls(n_calls: int) -> None:
    if n_calls <= 0:
        return
    now_il = dt.datetime.now(IL_TZ)
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
    day_key = now_il.strftime("%Y-%m-%d")
    mon_key = now_il.strftime("%Y-%m")
    with db_session() as conn:
        for pk in (day_key, mon_key):
            conn.execute(
                """INSERT INTO api_quota_usage(provider, period_key, request_count, updated_at)
                   VALUES ('google_routes', ?, ?, ?)
                   ON CONFLICT(provider, period_key)
                   DO UPDATE SET request_count = request_count + excluded.request_count,
                                 updated_at = excluded.updated_at""",
                (pk, n_calls, now_iso),
            )


def _can_spend_google_calls(needed: int) -> bool:
    st = get_google_quota_status()
    return (st["daily_used"] + needed <= st["daily_cap"]) and (st["monthly_used"] + needed <= st["monthly_cap"])


# ---------------------------------------------------------------------------
# Provider 1: Google Routes API (BEST_GUESS + PESSIMISTIC backed by Waze + Android)
# ---------------------------------------------------------------------------

def _g_cache_key(olat: float, olon: float, dlat: float, dlon: float, day_type: str, hour: int) -> str:
    return f"g2:{olat:.4f},{olon:.4f}->{dlat:.4f},{dlon:.4f}:{day_type}:h{hour:02d}"


def _parse_google_duration_sec(val: str | None) -> float | None:
    if not val or not isinstance(val, str):
        return None
    s = val.strip()
    if s.endswith("s"):
        s = s[:-1]
    try:
        return float(s)
    except ValueError:
        return None


def _call_google_route(
    olat: float,
    olon: float,
    dlat: float,
    dlon: float,
    rep_date: dt.date,
    hour: int,
    traffic_model: str,
    want_polyline: bool,
    api_key: str,
) -> tuple[dict[str, Any] | None, str | None]:
    depart_dt = dt.datetime(rep_date.year, rep_date.month, rep_date.day, hour, 0, tzinfo=IL_TZ)
    fields = "routes.duration,routes.staticDuration,routes.distanceMeters"
    if want_polyline:
        fields += ",routes.polyline.encodedPolyline"
    payload = {
        "origin": {"location": {"latLng": {"latitude": round(olat, 6), "longitude": round(olon, 6)}}},
        "destination": {"location": {"latLng": {"latitude": round(dlat, 6), "longitude": round(dlon, 6)}}},
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_AWARE_OPTIMAL",
        "departureTime": depart_dt.isoformat(),
        "trafficModel": traffic_model,
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                GOOGLE_ROUTES_URL,
                json=payload,
                headers={"X-Goog-Api-Key": api_key, "X-Goog-FieldMask": fields},
            )
            if resp.status_code >= 500:
                time.sleep(0.35)
                resp = client.post(
                    GOOGLE_ROUTES_URL,
                    json=payload,
                    headers={"X-Goog-Api-Key": api_key, "X-Goog-FieldMask": fields},
                )
    except Exception as e:
        return None, f"google_network_error:{type(e).__name__}"

    if resp.status_code == 403:
        return None, "google_403_permission_denied"
    if resp.status_code == 429:
        return None, "google_429_quota_exceeded"
    if resp.status_code != 200:
        return None, f"google_http_{resp.status_code}"

    data = resp.json()
    routes = data.get("routes") or []
    if not routes:
        return None, "google_no_routes"
    rt = routes[0]
    dur_s = _parse_google_duration_sec(rt.get("duration"))
    stat_s = _parse_google_duration_sec(rt.get("staticDuration")) or dur_s
    dist_m = rt.get("distanceMeters")
    if not dur_s or not dist_m:
        return None, "google_incomplete_summary"

    coords: list[list[float]] | None = None
    if want_polyline:
        enc = (rt.get("polyline") or {}).get("encodedPolyline")
        if enc:
            coords = _downsample_coords(_decode_polyline(enc), max_pts=75)

    return {
        "dist_m": float(dist_m),
        "dur_min": round(dur_s / 60.0, 1),
        "static_min": round((stat_s or dur_s) / 60.0, 1),
        "coords": coords,
    }, None


def _fetch_google_car_profile(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    day_type: str,
    api_key: str,
) -> tuple[dict[str, Any] | None, str | None]:
    if not api_key:
        return None, "google_no_key"

    cached: dict[int, dict[str, Any]] = {}
    missing_hours: list[int] = []
    route_coords: list[list[float]] | None = None

    with db_session() as conn:
        keys = [_g_cache_key(origin_lat, origin_lon, dest_lat, dest_lon, day_type, h) for h in GOOGLE_SAMPLE_HOURS]
        ph = ",".join("?" for _ in keys)
        rows = conn.execute(
            f"""SELECT cache_key, dist_m, historic_min, no_traffic_min, pessimistic_min, geometry_json
                FROM car_route_cache WHERE cache_key IN ({ph})""",
            keys,
        ).fetchall()
        row_map = {r["cache_key"]: r for r in rows}

        for h in GOOGLE_SAMPLE_HOURS:
            ck = _g_cache_key(origin_lat, origin_lon, dest_lat, dest_lon, day_type, h)
            r = row_map.get(ck)
            if r and r["pessimistic_min"] is not None:
                geom = json.loads(r["geometry_json"]) if r["geometry_json"] else None
                if geom and (route_coords is None or h == 8):
                    route_coords = geom
                cached[h] = {
                    "hour": h,
                    "dist_m": float(r["dist_m"]),
                    "historic_min": float(r["historic_min"]),
                    "pessimistic_min": float(r["pessimistic_min"]),
                    "no_traffic_min": float(r["no_traffic_min"]),
                    "coords": geom,
                }
            else:
                missing_hours.append(h)

    if missing_hours:
        needed_calls = len(missing_hours) * 2
        if not _can_spend_google_calls(needed_calls):
            return None, "google_local_cap_reached"

        rep_date = _next_representative_weekday(day_type)
        # Probe first with 1 single request (hour 8 or first missing) so 403/429 fails fast!
        probe_h = 8 if 8 in missing_hours else missing_hours[0]
        probe_best, err = _call_google_route(
            origin_lat, origin_lon, dest_lat, dest_lon, rep_date, probe_h, "BEST_GUESS", True, api_key
        )
        if err or not probe_best:
            return None, err or "google_probe_failed"
        _record_google_calls(1)

        # Probe succeeded — fetch remaining (hour, model) pairs concurrently
        results_by_h: dict[int, dict[str, dict[str, Any]]] = {probe_h: {"BEST_GUESS": probe_best}}
        tasks: list[tuple[int, str, bool]] = [(probe_h, "PESSIMISTIC", False)]
        for h in missing_hours:
            if h == probe_h:
                continue
            tasks.append((h, "BEST_GUESS", False))
            tasks.append((h, "PESSIMISTIC", False))

        calls_made = 0
        with ThreadPoolExecutor(max_workers=3) as pool:
            futs = {
                pool.submit(
                    _call_google_route,
                    origin_lat,
                    origin_lon,
                    dest_lat,
                    dest_lon,
                    rep_date,
                    h,
                    model,
                    wp,
                    api_key,
                ): (h, model)
                for (h, model, wp) in tasks
            }
            for fut in as_completed(futs):
                h, model = futs[fut]
                res, call_err = fut.result()
                if res:
                    calls_made += 1
                    results_by_h.setdefault(h, {})[model] = res
                elif call_err == "google_429_quota_exceeded":
                    # Stop recording/failing silently; keep whatever succeeded or fall back
                    pass
        _record_google_calls(calls_made)

        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        with db_session() as conn:
            for h, pair in results_by_h.items():
                bg = pair.get("BEST_GUESS")
                ps = pair.get("PESSIMISTIC")
                if not bg or not ps:
                    continue
                hist_m = bg["dur_min"]
                pess_m = max(hist_m, ps["dur_min"])
                free_m = min(bg["static_min"], hist_m)
                coords = bg.get("coords")
                if coords and (route_coords is None or h == 8):
                    route_coords = coords
                cached[h] = {
                    "hour": h,
                    "dist_m": bg["dist_m"],
                    "historic_min": hist_m,
                    "pessimistic_min": pess_m,
                    "no_traffic_min": free_m,
                    "coords": coords,
                }
                ck = _g_cache_key(origin_lat, origin_lon, dest_lat, dest_lon, day_type, h)
                conn.execute(
                    """INSERT OR REPLACE INTO car_route_cache
                       (cache_key, dist_m, historic_min, no_traffic_min, pessimistic_min, geometry_json, provider, cached_at)
                       VALUES (?, ?, ?, ?, ?, ?, 'google_routes', ?)""",
                    (
                        ck,
                        bg["dist_m"],
                        hist_m,
                        free_m,
                        pess_m,
                        json.dumps(coords) if coords else None,
                        now_iso,
                    ),
                )

    if not cached:
        return None, "google_empty_result"

    # Build full 06..21 hourly map (interpolating odd hours linearly between sampled even hours)
    hourly_out: dict[str, dict[str, Any]] = {}
    sampled_sorted = sorted(cached.keys())
    for h in CAR_PROFILE_HOURS:
        if h in cached:
            item = cached[h]
            hist_m = item["historic_min"]
            pess_m = item["pessimistic_min"]
            free_m = item["no_traffic_min"]
            dist_km = round(item["dist_m"] / 1000.0, 1)
        else:
            lo = max((x for x in sampled_sorted if x < h), default=sampled_sorted[0])
            hi = min((x for x in sampled_sorted if x > h), default=sampled_sorted[-1])
            if lo == hi:
                item = cached[lo]
                hist_m, pess_m, free_m = item["historic_min"], item["pessimistic_min"], item["no_traffic_min"]
                dist_km = round(item["dist_m"] / 1000.0, 1)
            else:
                frac = (h - lo) / (hi - lo)
                a, b = cached[lo], cached[hi]
                hist_m = round(a["historic_min"] + frac * (b["historic_min"] - a["historic_min"]), 1)
                pess_m = round(a["pessimistic_min"] + frac * (b["pessimistic_min"] - a["pessimistic_min"]), 1)
                free_m = round(a["no_traffic_min"] + frac * (b["no_traffic_min"] - a["no_traffic_min"]), 1)
                dist_km = round(((a["dist_m"] + b["dist_m"]) / 2.0) / 1000.0, 1)

        hourly_out[str(h)] = {
            "historic_min": round(hist_m, 1),
            "pessimistic_min": round(max(hist_m, pess_m), 1),
            "no_traffic_min": round(free_m, 1),
            "delay_min": round(max(0.0, hist_m - free_m), 1),
            "dist_km": dist_km,
        }

    dists = [c["dist_m"] for c in cached.values()]
    frees = [c["no_traffic_min"] for c in cached.values()]
    pesses = [c["pessimistic_min"] for c in cached.values()]

    return {
        "provider": "google_routes",
        "has_range": True,
        "day_type": day_type,
        "distance_km": round(statistics.median(dists) / 1000.0, 1),
        "no_traffic_min": round(min(frees), 1),
        "peak_min": round(max(pesses), 1),
        "hourly": hourly_out,
        "route_coords": route_coords or [],
        "quota": get_google_quota_status(),
    }, None


# ---------------------------------------------------------------------------
# Provider 2 (Fallback): TomTom Routing API
# ---------------------------------------------------------------------------

def _tt_cache_key(olat: float, olon: float, dlat: float, dlon: float, day_type: str, hour: int) -> str:
    return f"tt:{olat:.4f},{olon:.4f}->{dlat:.4f},{dlon:.4f}:{day_type}:h{hour:02d}"


def _fetch_tomtom_hour(
    olat: float,
    olon: float,
    dlat: float,
    dlon: float,
    rep_date: dt.date,
    hour: int,
    want_geometry: bool,
    api_key: str,
) -> dict[str, Any] | None:
    depart_dt = dt.datetime(rep_date.year, rep_date.month, rep_date.day, hour, 0, tzinfo=IL_TZ)
    url = f"{TOMTOM_ROUTING_URL}/{olat:.6f},{olon:.6f}:{dlat:.6f},{dlon:.6f}/json"
    params = {
        "key": api_key,
        "traffic": "true",
        "departAt": depart_dt.isoformat(),
        "computeTravelTimeFor": "all",
        "routeType": "fastest",
        "travelMode": "car",
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url, params=params)
            if resp.status_code == 429:
                time.sleep(0.55)
                resp = client.get(url, params=params)
            if resp.status_code != 200:
                return None
            data = resp.json()
    except Exception:
        return None

    routes = data.get("routes") or []
    if not routes:
        return None
    rt = routes[0]
    summary = rt.get("summary") or {}
    hist_s = summary.get("historicTrafficTravelTimeInSeconds") or summary.get("travelTimeInSeconds")
    free_s = summary.get("noTrafficTravelTimeInSeconds") or hist_s
    dist_m = summary.get("lengthInMeters")
    if not hist_s or not dist_m:
        return None

    coords: list[list[float]] | None = None
    if want_geometry:
        legs = rt.get("legs") or []
        if legs and legs[0].get("points"):
            coords = _downsample_tomtom_points(legs[0]["points"], max_pts=75)

    return {
        "hour": hour,
        "dist_m": float(dist_m),
        "historic_min": round(float(hist_s) / 60.0, 1),
        "no_traffic_min": round(float(free_s) / 60.0, 1),
        "coords": coords,
        "provider": "tomtom",
    }


def _fetch_tomtom_car_profile(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    day_type: str,
    api_key: str,
    fallback_reason: str | None = None,
) -> dict[str, Any] | None:
    if not api_key:
        return None

    cached: dict[int, dict[str, Any]] = {}
    missing_hours: list[int] = []
    route_coords: list[list[float]] | None = None

    with db_session() as conn:
        keys = [_tt_cache_key(origin_lat, origin_lon, dest_lat, dest_lon, day_type, h) for h in CAR_PROFILE_HOURS]
        ph = ",".join("?" for _ in keys)
        rows = conn.execute(
            f"""SELECT cache_key, dist_m, historic_min, no_traffic_min, geometry_json, provider
                FROM car_route_cache WHERE cache_key IN ({ph})""",
            keys,
        ).fetchall()
        row_map = {r["cache_key"]: r for r in rows}

        for h in CAR_PROFILE_HOURS:
            ck = _tt_cache_key(origin_lat, origin_lon, dest_lat, dest_lon, day_type, h)
            r = row_map.get(ck)
            if r:
                geom = json.loads(r["geometry_json"]) if r["geometry_json"] else None
                if geom and (route_coords is None or h == 8):
                    route_coords = geom
                cached[h] = {
                    "hour": h,
                    "dist_m": float(r["dist_m"]),
                    "historic_min": float(r["historic_min"]),
                    "no_traffic_min": float(r["no_traffic_min"]),
                    "coords": geom,
                    "provider": r["provider"],
                }
            else:
                missing_hours.append(h)

    if missing_hours:
        rep_date = _next_representative_weekday(day_type)
        geom_hour = 8 if 8 in missing_hours else missing_hours[0]
        fetched: list[dict[str, Any]] = []

        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = []
            for idx, h in enumerate(missing_hours):
                if idx > 0 and idx % 3 == 0:
                    time.sleep(0.32)
                futures.append(
                    pool.submit(
                        _fetch_tomtom_hour,
                        origin_lat,
                        origin_lon,
                        dest_lat,
                        dest_lon,
                        rep_date,
                        h,
                        h == geom_hour or route_coords is None,
                        api_key,
                    )
                )
            for fut in as_completed(futures):
                res = fut.result()
                if res:
                    fetched.append(res)

        if fetched:
            now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
            with db_session() as conn:
                for item in fetched:
                    h = item["hour"]
                    if item["coords"] and (route_coords is None or h == 8):
                        route_coords = item["coords"]
                    cached[h] = item
                    ck = _tt_cache_key(origin_lat, origin_lon, dest_lat, dest_lon, day_type, h)
                    conn.execute(
                        """INSERT OR REPLACE INTO car_route_cache
                           (cache_key, dist_m, historic_min, no_traffic_min, pessimistic_min, geometry_json, provider, cached_at)
                           VALUES (?, ?, ?, ?, NULL, ?, ?, ?)""",
                        (
                            ck,
                            item["dist_m"],
                            item["historic_min"],
                            item["no_traffic_min"],
                            json.dumps(item["coords"]) if item["coords"] else None,
                            item["provider"],
                            now_iso,
                        ),
                    )

    if not cached:
        return None

    hourly_out: dict[str, dict[str, Any]] = {}
    for h in sorted(cached):
        item = cached[h]
        hourly_out[str(h)] = {
            "historic_min": round(item["historic_min"], 1),
            "pessimistic_min": None,
            "no_traffic_min": round(item["no_traffic_min"], 1),
            "delay_min": round(max(0.0, item["historic_min"] - item["no_traffic_min"]), 1),
            "dist_km": round(item["dist_m"] / 1000.0, 1),
        }

    dists = [c["dist_m"] for c in cached.values()]
    frees = [c["no_traffic_min"] for c in cached.values()]
    hists = [c["historic_min"] for c in cached.values()]

    return {
        "provider": "tomtom",
        "has_range": False,
        "fallback_reason": fallback_reason,
        "day_type": day_type,
        "distance_km": round(statistics.median(dists) / 1000.0, 1),
        "no_traffic_min": round(min(frees), 1),
        "peak_min": round(max(hists), 1),
        "hourly": hourly_out,
        "route_coords": route_coords or [],
    }


# ---------------------------------------------------------------------------
# Unified Entrypoint: Google Routes Primary -> TomTom Fallback
# ---------------------------------------------------------------------------

def _load_cached_car_profile_only(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    day_type: str,
) -> dict[str, Any] | None:
    """Load an already-cached Google or TomTom car profile from SQLite without making network calls."""
    # Check Google Routes cache first (complete set of sampled hours)
    g_cached: dict[int, dict[str, Any]] = {}
    with db_session() as conn:
        g_keys = [_g_cache_key(origin_lat, origin_lon, dest_lat, dest_lon, day_type, h) for h in GOOGLE_SAMPLE_HOURS]
        ph = ",".join("?" for _ in g_keys)
        rows = conn.execute(
            f"""SELECT cache_key, dist_m, historic_min, no_traffic_min, pessimistic_min
                FROM car_route_cache WHERE cache_key IN ({ph})""",
            g_keys,
        ).fetchall()
        row_map = {r["cache_key"]: r for r in rows}
        for h in GOOGLE_SAMPLE_HOURS:
            r = row_map.get(_g_cache_key(origin_lat, origin_lon, dest_lat, dest_lon, day_type, h))
            if r and r["pessimistic_min"] is not None:
                g_cached[h] = {
                    "hour": h,
                    "dist_m": float(r["dist_m"]),
                    "historic_min": float(r["historic_min"]),
                    "pessimistic_min": float(r["pessimistic_min"]),
                    "no_traffic_min": float(r["no_traffic_min"]),
                }
        if len(g_cached) == len(GOOGLE_SAMPLE_HOURS):
            hourly_out: dict[str, dict[str, Any]] = {}
            sampled_sorted = sorted(g_cached.keys())
            for h in CAR_PROFILE_HOURS:
                if h in g_cached:
                    item = g_cached[h]
                    hist_m, pess_m, free_m = item["historic_min"], item["pessimistic_min"], item["no_traffic_min"]
                    dist_km = round(item["dist_m"] / 1000.0, 1)
                else:
                    lo = max((x for x in sampled_sorted if x < h), default=sampled_sorted[0])
                    hi = min((x for x in sampled_sorted if x > h), default=sampled_sorted[-1])
                    if lo == hi:
                        item = g_cached[lo]
                        hist_m, pess_m, free_m = item["historic_min"], item["pessimistic_min"], item["no_traffic_min"]
                        dist_km = round(item["dist_m"] / 1000.0, 1)
                    else:
                        frac = (h - lo) / (hi - lo)
                        a, b = g_cached[lo], g_cached[hi]
                        hist_m = round(a["historic_min"] + frac * (b["historic_min"] - a["historic_min"]), 1)
                        pess_m = round(a["pessimistic_min"] + frac * (b["pessimistic_min"] - a["pessimistic_min"]), 1)
                        free_m = round(a["no_traffic_min"] + frac * (b["no_traffic_min"] - a["no_traffic_min"]), 1)
                        dist_km = round(((a["dist_m"] + b["dist_m"]) / 2.0) / 1000.0, 1)
                hourly_out[str(h)] = {
                    "historic_min": round(hist_m, 1),
                    "pessimistic_min": round(max(hist_m, pess_m), 1),
                    "no_traffic_min": round(free_m, 1),
                    "delay_min": round(max(0.0, hist_m - free_m), 1),
                    "dist_km": dist_km,
                }
            return {
                "provider": "google_routes",
                "has_range": True,
                "day_type": day_type,
                "distance_km": round(statistics.median(c["dist_m"] for c in g_cached.values()) / 1000.0, 1),
                "no_traffic_min": round(min(c["no_traffic_min"] for c in g_cached.values()), 1),
                "peak_min": round(max(c["pessimistic_min"] for c in g_cached.values()), 1),
                "hourly": hourly_out,
            }

        # Fallback: check TomTom cache
        tt_keys = [_tt_cache_key(origin_lat, origin_lon, dest_lat, dest_lon, day_type, h) for h in CAR_PROFILE_HOURS]
        ph_tt = ",".join("?" for _ in tt_keys)
        tt_rows = conn.execute(
            f"""SELECT cache_key, dist_m, historic_min, no_traffic_min
                FROM car_route_cache WHERE cache_key IN ({ph_tt})""",
            tt_keys,
        ).fetchall()
        if not tt_rows:
            return None
        tt_map = {r["cache_key"]: r for r in tt_rows}
        hourly_tt: dict[str, dict[str, Any]] = {}
        dists, frees, hists = [], [], []
        for h in CAR_PROFILE_HOURS:
            r = tt_map.get(_tt_cache_key(origin_lat, origin_lon, dest_lat, dest_lon, day_type, h))
            if not r:
                continue
            hm, fm, dm = float(r["historic_min"]), float(r["no_traffic_min"]), float(r["dist_m"])
            dists.append(dm)
            frees.append(fm)
            hists.append(hm)
            hourly_tt[str(h)] = {
                "historic_min": round(hm, 1),
                "pessimistic_min": None,
                "no_traffic_min": round(fm, 1),
                "delay_min": round(max(0.0, hm - fm), 1),
                "dist_km": round(dm / 1000.0, 1),
            }
        if not hourly_tt:
            return None
        return {
            "provider": "tomtom",
            "has_range": False,
            "day_type": day_type,
            "distance_km": round(statistics.median(dists) / 1000.0, 1),
            "no_traffic_min": round(min(frees), 1),
            "peak_min": round(max(hists), 1),
            "hourly": hourly_tt,
        }


def fetch_car_comparison_for_dows(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    days_of_week: list[str] | None = None,
    google_api_key: str | None = None,
    tomtom_api_key: str | None = None,
) -> dict[str, Any] | None:
    """
    Fetch the car profile tailored to `days_of_week` while respecting API quota:
    - If a single day is selected (e.g. ['Thu'] or ['Sun'] or ['Fri']), fetch that exact day.
    - Otherwise fetch the representative 'weekday' baseline (Monday), and attach any already-cached
      per-day profiles in `by_dow` (zero extra API calls) so switching days uses exact cached profiles.
    """
    clean_dows = [d for d in VALID_DOWS if d in (days_of_week or [])]
    primary_day_type = clean_dows[0] if len(clean_dows) == 1 else "weekday"

    prof = fetch_car_profile(
        origin_lat,
        origin_lon,
        dest_lat,
        dest_lon,
        day_type=primary_day_type,
        google_api_key=google_api_key,
        tomtom_api_key=tomtom_api_key,
    )
    if prof is None:
        return None

    by_dow: dict[str, dict[str, Any]] = {}
    if primary_day_type in VALID_DOWS:
        by_dow[primary_day_type] = {
            "provider": prof["provider"],
            "has_range": prof.get("has_range", False),
            "day_type": primary_day_type,
            "distance_km": prof["distance_km"],
            "no_traffic_min": prof["no_traffic_min"],
            "peak_min": prof["peak_min"],
            "hourly": prof["hourly"],
        }
    elif primary_day_type == "weekday":
        # 'weekday' queries Monday in Google/TomTom, so Mon is directly represented!
        by_dow["Mon"] = {
            "provider": prof["provider"],
            "has_range": prof.get("has_range", False),
            "day_type": "Mon",
            "distance_km": prof["distance_km"],
            "no_traffic_min": prof["no_traffic_min"],
            "peak_min": prof["peak_min"],
            "hourly": prof["hourly"],
        }

    # Load any other already-cached per-day profiles (0 API calls)
    for d in VALID_DOWS:
        if d in by_dow:
            continue
        cached_d = _load_cached_car_profile_only(origin_lat, origin_lon, dest_lat, dest_lon, d)
        if cached_d is not None:
            by_dow[d] = cached_d

    prof["by_dow"] = by_dow
    prof["origin_lat"] = round(origin_lat, 6)
    prof["origin_lon"] = round(origin_lon, 6)
    prof["dest_lat"] = round(dest_lat, 6)
    prof["dest_lon"] = round(dest_lon, 6)
    return prof


def fetch_car_profile(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    day_type: str = "weekday",
    google_api_key: str | None = None,
    tomtom_api_key: str | None = None,
) -> dict[str, Any] | None:
    """
    Fetch the full 06:00-21:00 historical car travel time profile:
    1. Primary: Google Routes API (BEST_GUESS + PESSIMISTIC, backed by Waze + Android traffic),
       protected by local daily (145) and monthly (4,500) SQLite hard caps.
    2. Fallback: TomTom Routing API if Google is unavailable, denied, or over quota.
    """
    if abs(origin_lat - dest_lat) < 0.00025 and abs(origin_lon - dest_lon) < 0.00025:
        return None

    g_key = google_api_key if google_api_key is not None else GOOGLE_ROUTES_API_KEY
    tt_key = tomtom_api_key if tomtom_api_key is not None else TOMTOM_API_KEY

    fallback_reason: str | None = None
    if g_key:
        g_prof, err = _fetch_google_car_profile(origin_lat, origin_lon, dest_lat, dest_lon, day_type, g_key)
        if g_prof is not None:
            return g_prof
        fallback_reason = err

    return _fetch_tomtom_car_profile(
        origin_lat, origin_lon, dest_lat, dest_lon, day_type, tt_key, fallback_reason=fallback_reason
    )
