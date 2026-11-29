"""Israeli address geocoding (Photon + Nominatim + local GTFS stops) & OSRM walking legs."""
from __future__ import annotations

import datetime as dt
import json
import math
import re
import sqlite3
from typing import Any

import httpx

from kav_emet.gtfs import haversine_m, search_stops

# Realistic urban walking speed: 1.3 m/s (~4.68 km/h = 78 m/min)
WALK_SPEED_M_PER_MIN = 78.0
WALK_DETOUR_FACTOR = 1.28

_HEADERS = {"User-Agent": "KavEmet/0.2 (Israeli-Transit-Analytics; personal-local-app)"}
_POINT_RE = re.compile(r"POINT\(\s*([+-]?\d+(?:\.\d+)?)\s+([+-]?\d+(?:\.\d+)?)\s*\)")
_HAS_NUMBER_RE = re.compile(r"\d+")


def _mercator_to_wgs84(x: float, y: float) -> tuple[float, float]:
    """Convert EPSG:3857 (Web Mercator, used by GovMap) to WGS84 (lat, lon)."""
    origin_shift = 20037508.342789244
    lon = (x / origin_shift) * 180.0
    lat = (y / origin_shift) * 180.0
    lat = (180.0 / math.pi) * (2.0 * math.atan(math.exp(lat * math.pi / 180.0)) - math.pi / 2.0)
    return lat, lon


def _format_photon_feature(feat: dict[str, Any]) -> dict[str, Any] | None:
    props = feat.get("properties") or {}
    coords = (feat.get("geometry") or {}).get("coordinates")
    if not coords or len(coords) < 2:
        return None
    lon, lat = float(coords[0]), float(coords[1])
    # Rough Israel bounding sanity check
    if not (29.3 <= lat <= 33.4 and 34.1 <= lon <= 35.9):
        return None

    street = props.get("street") or ""
    hnum = props.get("housenumber") or ""
    name = props.get("name") or ""
    city = props.get("city") or props.get("town") or props.get("village") or props.get("locality") or ""

    if street and hnum:
        primary = f"{street} {hnum}"
    elif name and city and name != city:
        primary = name
    elif street:
        primary = street
    elif name:
        primary = name
    else:
        return None

    label = f"{primary}, {city}" if (city and city not in primary) else primary
    return {
        "kind": "address",
        "label": label,
        "sublabel": city or (props.get("district") or props.get("state") or "Israel"),
        "lat": round(lat, 6),
        "lon": round(lon, 6),
        "source": "photon",
    }


def _geocode_external(query: str, limit: int = 6) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    seen_labels: set[str] = set()
    seen_coords: set[tuple[int, int]] = set()
    has_num = bool(_HAS_NUMBER_RE.search(query))

    def _add(item: dict[str, Any]) -> None:
        if not (29.3 <= item["lat"] <= 33.4 and 34.1 <= item["lon"] <= 35.9):
            return
        lbl_key = item["label"].strip().lower()
        coord_key = (round(item["lat"] * 4000), round(item["lon"] * 4000))
        if lbl_key in seen_labels or coord_key in seen_coords:
            return
        seen_labels.add(lbl_key)
        seen_coords.add(coord_key)
        results.append(item)

    with httpx.Client(timeout=4.5, headers=_HEADERS) as client:
        # 1. Official Israeli GovMap autocomplete (exact house numbers across Israel!)
        try:
            resp = client.post(
                "https://www.govmap.gov.il/api/search-service/autocomplete",
                json={"searchText": query, "language": "he", "isAccurate": False, "maxResults": limit},
            )
            if resp.status_code == 200:
                for row in resp.json().get("results") or []:
                    shape = row.get("shape") or ""
                    m = _POINT_RE.search(shape)
                    text = (row.get("text") or "").strip()
                    if not m or not text:
                        continue
                    lat, lon = _mercator_to_wgs84(float(m.group(1)), float(m.group(2)))
                    rtype = row.get("type") or "address"
                    _add(
                        {
                            "kind": "address",
                            "label": text,
                            "sublabel": "מפ״י (כתובת מדויקת)" if rtype == "address" else "ישראל",
                            "lat": round(lat, 6),
                            "lon": round(lon, 6),
                            "source": "govmap",
                        }
                    )
        except Exception:
            pass

        # 2. ArcGIS World Geocoder (great for English + exact Israeli house numbers if GovMap didn't return enough)
        if len(results) < 3 and (has_num or any("a" <= ch.lower() <= "z" for ch in query)):
            try:
                resp = client.get(
                    "https://geocode.arcgis.com/arcgis/rest/services/World/GeocodeServer/findAddressCandidates",
                    params={
                        "SingleLine": query,
                        "countryCode": "ISR",
                        "f": "json",
                        "maxLocations": 4,
                        "langCode": "HE" if any("\u0590" <= ch <= "\u05ff" for ch in query) else "EN",
                    },
                )
                if resp.status_code == 200:
                    for cand in resp.json().get("candidates") or []:
                        if float(cand.get("score") or 0) < 75.0:
                            continue
                        loc = cand.get("location") or {}
                        addr = (cand.get("address") or "").strip()
                        if not addr or "x" not in loc or "y" not in loc:
                            continue
                        _add(
                            {
                                "kind": "address",
                                "label": addr,
                                "sublabel": "ישראל",
                                "lat": round(float(loc["y"]), 6),
                                "lon": round(float(loc["x"]), 6),
                                "source": "arcgis",
                            }
                        )
            except Exception:
                pass

        # 3. Photon (OSM Israel bbox — strong for landmarks, neighborhoods & streets)
        if len(results) < limit:
            try:
                resp = client.get(
                    "https://photon.komoot.io/api/",
                    params={
                        "q": query,
                        "limit": limit,
                        "lat": 32.08,
                        "lon": 34.78,
                        "bbox": "34.2,29.4,35.9,33.4",
                    },
                )
                if resp.status_code == 200:
                    for feat in resp.json().get("features") or []:
                        item = _format_photon_feature(feat)
                        if item:
                            _add(item)
            except Exception:
                pass

        # 4. Nominatim fallback if still < 2 results
        if len(results) < 2:
            try:
                resp = client.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={
                        "q": query,
                        "countrycodes": "il",
                        "format": "json",
                        "limit": limit,
                        "addressdetails": 1,
                        "accept-language": "he",
                    },
                )
                if resp.status_code == 200:
                    for row in resp.json() or []:
                        lat, lon = float(row["lat"]), float(row["lon"])
                        addr = row.get("address") or {}
                        road = addr.get("road") or addr.get("pedestrian") or ""
                        hnum = addr.get("house_number") or ""
                        city = addr.get("city") or addr.get("town") or addr.get("village") or ""
                        if road and hnum:
                            label = f"{road} {hnum}" + (f", {city}" if city else "")
                        elif road:
                            label = road + (f", {city}" if city else "")
                        else:
                            parts = [p.strip() for p in (row.get("display_name") or "").split(",")[:2]]
                            label = ", ".join(p for p in parts if p)
                        _add(
                            {
                                "kind": "address",
                                "label": label,
                                "sublabel": city or "ישראל",
                                "lat": round(lat, 6),
                                "lon": round(lon, 6),
                                "source": "nominatim",
                            }
                        )
            except Exception:
                pass

    return results[:limit]


def search_places(conn: sqlite3.Connection, query: str, limit: int = 12) -> list[dict[str, Any]]:
    """
    Unified search returning both Israeli street addresses (cached Photon/Nominatim)
    and matching GTFS transit stops (instant local FTS5).
    """
    q = query.strip()
    if not q:
        return []

    # If user typed a pure 5-digit stop code, return local GTFS stops directly (instant)
    if q.isdigit():
        stops = search_stops(conn, q, limit=limit)
        return [
            {
                "kind": "stop",
                "stop_code": s["stop_code"],
                "label": s["stop_name"],
                "label_en": s.get("stop_name_en"),
                "sublabel": f"{s.get('city') or ''} • #{s['stop_code']}".strip(" •"),
                "lat": s["lat"],
                "lon": s["lon"],
            }
            for s in stops
        ]

    # 1. Check geocode cache (v2 key includes GovMap exact house numbers)
    cache_key = "v2:" + q.lower()
    row = conn.execute("SELECT results_json FROM geocode_cache WHERE query_key = ?", (cache_key,)).fetchone()
    if row:
        addresses = json.loads(row["results_json"])
    else:
        addresses = _geocode_external(q, limit=6)
        if addresses:
            now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
            conn.execute(
                "INSERT OR REPLACE INTO geocode_cache(query_key, results_json, cached_at) VALUES (?, ?, ?)",
                (cache_key, json.dumps(addresses, ensure_ascii=False), now_iso),
            )
            conn.commit()

    # 2. Local GTFS stops matching query (great for landmarks, stations, intersections)
    stops = search_stops(conn, q, limit=6)
    stop_items = [
        {
            "kind": "stop",
            "stop_code": s["stop_code"],
            "label": s["stop_name"],
            "label_en": s.get("stop_name_en"),
            "sublabel": f"{s.get('city') or ''} • #{s['stop_code']}".strip(" •"),
            "lat": s["lat"],
            "lon": s["lon"],
        }
        for s in stops
    ]

    # Put addresses first, then matching transit stops
    return (addresses[:6] + stop_items[:6])[:limit]


def reverse_geocode(conn: sqlite3.Connection, lat: float, lon: float) -> dict[str, Any]:
    """Convert a map click (lat, lon) to a human-readable Israeli address (cached)."""
    cache_key = f"rev:{lat:.5f},{lon:.5f}"
    row = conn.execute("SELECT results_json FROM geocode_cache WHERE query_key = ?", (cache_key,)).fetchone()
    if row:
        return json.loads(row["results_json"])

    result = {
        "kind": "address",
        "label": f"{lat:.5f}, {lon:.5f}",
        "sublabel": "Map Pin",
        "lat": round(lat, 6),
        "lon": round(lon, 6),
        "source": "coords",
    }
    try:
        with httpx.Client(timeout=4.0, headers=_HEADERS) as client:
            resp = client.get(
                "https://nominatim.openstreetmap.org/reverse",
                params={"lat": lat, "lon": lon, "format": "json", "addressdetails": 1, "accept-language": "he"},
            )
            if resp.status_code == 200:
                data = resp.json()
                addr = data.get("address") or {}
                road = addr.get("road") or addr.get("pedestrian") or addr.get("neighbourhood") or ""
                hnum = addr.get("house_number") or ""
                city = addr.get("city") or addr.get("town") or addr.get("village") or ""
                if road:
                    lbl = f"{road} {hnum}".strip()
                    if city:
                        lbl = f"{lbl}, {city}"
                    result["label"] = lbl
                    result["sublabel"] = city or "ישראל"
                    result["source"] = "nominatim"
    except Exception:
        pass

    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
    conn.execute(
        "INSERT OR REPLACE INTO geocode_cache(query_key, results_json, cached_at) VALUES (?, ?, ?)",
        (cache_key, json.dumps(result, ensure_ascii=False), now_iso),
    )
    conn.commit()
    return result


def compute_walk_leg(
    conn: sqlite3.Connection | None,
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
    use_osrm: bool = True,
) -> dict[str, Any]:
    """
    Compute realistic walking distance (meters), duration (minutes at 78 m/min), and polyline
    [[lat, lon], ...] between two points. Uses cached OSRM foot routing with instant offline fallback.
    """
    straight_m = haversine_m(lat1, lon1, lat2, lon2)
    if straight_m < 20.0:
        return {
            "dist_m": round(straight_m),
            "duration_min": 0.0,
            "coords": [[round(lat1, 6), round(lon1, 6)], [round(lat2, 6), round(lon2, 6)]],
            "source": "same_spot",
        }

    pair_key = f"{lat1:.4f},{lon1:.4f}->{lat2:.4f},{lon2:.4f}"
    if conn is not None:
        row = conn.execute(
            "SELECT dist_m, duration_min, geometry_json, source FROM walk_cache WHERE pair_key = ?",
            (pair_key,),
        ).fetchone()
        if row:
            return {
                "dist_m": round(float(row["dist_m"])),
                "duration_min": round(float(row["duration_min"]), 1),
                "coords": json.loads(row["geometry_json"]) if row["geometry_json"] else [[lat1, lon1], [lat2, lon2]],
                "source": row["source"],
            }

    dist_m = straight_m * WALK_DETOUR_FACTOR
    coords = [[round(lat1, 6), round(lon1, 6)], [round(lat2, 6), round(lon2, 6)]]
    source = "estimate"

    if use_osrm:
        try:
            # FOSSGIS dedicated pedestrian foot-routing OSRM (real sidewalks & crosswalks, not car one-ways)
            url = f"https://routing.openstreetmap.de/routed-foot/route/v1/foot/{lon1:.6f},{lat1:.6f};{lon2:.6f},{lat2:.6f}"
            with httpx.Client(timeout=3.0, headers=_HEADERS) as client:
                resp = client.get(url, params={"overview": "simplified", "geometries": "geojson"})
                if resp.status_code == 200:
                    data = resp.json()
                    routes = data.get("routes") or []
                    if routes:
                        rt = routes[0]
                        osrm_dist = float(rt["distance"])
                        if straight_m * 0.9 <= osrm_dist <= max(350.0, straight_m * 2.2):
                            dist_m = osrm_dist
                            geom = (rt.get("geometry") or {}).get("coordinates") or []
                            if geom:
                                coords = [[round(c[1], 6), round(c[0], 6)] for c in geom]
                            source = "osrm_foot"
        except Exception:
            pass

    dur_min = round(dist_m / WALK_SPEED_M_PER_MIN, 1)
    if conn is not None:
        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        conn.execute(
            """INSERT OR REPLACE INTO walk_cache(pair_key, dist_m, duration_min, geometry_json, source, cached_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (pair_key, dist_m, dur_min, json.dumps(coords), source, now_iso),
        )
        conn.commit()

    return {
        "dist_m": round(dist_m),
        "duration_min": dur_min,
        "coords": coords,
        "source": source,
    }
