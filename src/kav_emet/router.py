"""Multimodal Address -> Address transit itinerary discovery (Direct + 1-Transfer) over local GTFS."""
from __future__ import annotations

import math
import sqlite3
from collections import defaultdict
from typing import Any

from kav_emet.analytics import compute_headway_in_window
from kav_emet.geocode import WALK_DETOUR_FACTOR, WALK_SPEED_M_PER_MIN, compute_walk_leg
from kav_emet.gtfs import find_nearby_stops, get_scheduled_board_times, haversine_m

# GTFS route_type -> semantic transit mode
def classify_route_mode(route_type: int | None) -> str:
    if route_type == 0:
        return "light_rail"
    if route_type == 2:
        return "rail"
    if route_type == 5:
        return "cable_rail"
    return "bus"


def is_dedicated_track_mode(mode: str) -> bool:
    return mode in ("light_rail", "rail", "cable_rail")


def _est_walk_min(straight_m: float) -> float:
    if straight_m < 20.0:
        return 0.0
    return round((straight_m * WALK_DETOUR_FACTOR) / WALK_SPEED_M_PER_MIN, 1)


def _fetch_route_metadata(conn: sqlite3.Connection, route_ids: set[int]) -> dict[int, dict[str, Any]]:
    if not route_ids:
        return {}
    id_list = list(route_ids)
    out: dict[int, dict[str, Any]] = {}
    for i in range(0, len(id_list), 400):
        chunk = id_list[i : i + 400]
        ph = ",".join("?" for _ in chunk)
        rows = conn.execute(
            f"""SELECT r.route_id, r.agency_id, a.agency_name, r.route_short_name,
                       r.route_long_name, r.route_mkt, r.direction, r.alternative, r.route_type,
                       (SELECT COUNT(*) FROM route_departures d WHERE d.route_id = r.route_id AND d.day_type = 'weekday') AS weekday_trips
                FROM routes r
                JOIN agencies a ON a.agency_id = r.agency_id
                WHERE r.route_id IN ({ph})""",
            chunk,
        ).fetchall()
        for r in rows:
            d = dict(r)
            d["mode"] = classify_route_mode(d["route_type"])
            out[int(d["route_id"])] = d
    return out


def _find_nearby_rail_stops(conn: sqlite3.Connection, lat: float, lon: float, radius_m: int) -> list[dict[str, Any]]:
    """Find nearby Light Rail / Train / Cable stops (route_type in 0, 2, 5) so bus stops never crowd them out."""
    dlat = radius_m / 111320.0
    dlon = radius_m / (111320.0 * max(0.2, math.cos(math.radians(lat))))
    rows = conn.execute(
        """SELECT DISTINCT s.stop_id, s.stop_code, s.stop_name, s.stop_name_en, s.city, s.street, s.lat, s.lon
           FROM stops s
           JOIN route_patterns p ON p.stop_id = s.stop_id
           JOIN routes r ON r.route_id = p.route_id
           WHERE r.route_type IN (0, 2, 5)
             AND s.lat BETWEEN ? AND ?
             AND s.lon BETWEEN ? AND ?""",
        (lat - dlat, lat + dlat, lon - dlon, lon + dlon),
    ).fetchall()
    out = []
    for r in rows:
        d = haversine_m(lat, lon, float(r["lat"]), float(r["lon"]))
        if d <= radius_m:
            item = dict(r)
            item["distance_m"] = round(d, 1)
            item["is_rail"] = True
            out.append(item)
    out.sort(key=lambda x: x["distance_m"])
    return out


def discover_multimodal_itineraries(
    conn: sqlite3.Connection,
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    max_walk_m: int = 1000,
    allow_transfers: bool = True,
    max_transfer_walk_m: int | None = None,
    start_min: int = 7 * 60 + 30,
    end_min: int = 8 * 60 + 45,
    max_results: int = 6,
    enrich_osrm: bool = True,
) -> dict[str, Any]:
    """
    Find top Direct (0-transfer) and 1-Transfer public transit itineraries between
    (origin_lat, origin_lon) and (dest_lat, dest_lon) across Bus, Light Rail, and Israel Rail.
    Strictly enforces per-leg pedestrian walking distance `<= max_walk_m` (no rail/LRT override)
    plus a `1.75x` total-trip walking ceiling and prunes clearly inferior slow transfer detours.
    """
    straight_total_m = haversine_m(origin_lat, origin_lon, dest_lat, dest_lon)
    eff_transfer_walk_m = (
        max_transfer_walk_m if max_transfer_walk_m is not None else min(350, max(100, int(max_walk_m * 0.5)))
    )

    # Strictly respect max_walk_m for ALL stops including rail / light rail (no hardcoded override)
    orig_bus = find_nearby_stops(conn, origin_lat, origin_lon, max_walk_m)[:65]
    dest_bus = find_nearby_stops(conn, dest_lat, dest_lon, max_walk_m)[:65]
    orig_rail = _find_nearby_rail_stops(conn, origin_lat, origin_lon, max_walk_m)[:12]
    dest_rail = _find_nearby_rail_stops(conn, dest_lat, dest_lon, max_walk_m)[:12]

    orig_map: dict[int, dict[str, Any]] = {}
    for s in orig_bus + orig_rail:
        orig_map.setdefault(int(s["stop_code"]), s)
    dest_map: dict[int, dict[str, Any]] = {}
    for s in dest_bus + dest_rail:
        dest_map.setdefault(int(s["stop_code"]), s)

    orig_stops = list(orig_map.values())
    dest_stops = list(dest_map.values())
    if not orig_stops or not dest_stops:
        return {
            "straight_km": round(straight_total_m / 1000.0, 2),
            "origin_nearby_stops": len(orig_stops),
            "dest_nearby_stops": len(dest_stops),
            "itineraries": [],
        }

    # --- 1. DIRECT ITINERARIES (0 transfers) ---
    o_ph = ",".join("?" for _ in orig_map)
    d_ph = ",".join("?" for _ in dest_map)
    direct_rows = conn.execute(
        f"""SELECT
                p1.route_id,
                p1.stop_code AS board_code, p1.stop_sequence AS board_seq, p1.offset_sec AS board_off,
                p2.stop_code AS alight_code, p2.stop_sequence AS alight_seq, p2.offset_sec AS alight_off,
                (p2.shape_dist_m - p1.shape_dist_m) AS seg_dist_m
            FROM route_patterns p1
            JOIN route_patterns p2
              ON p1.route_id = p2.route_id AND p1.stop_sequence < p2.stop_sequence
            WHERE p1.stop_code IN ({o_ph})
              AND p2.stop_code IN ({d_ph})""",
        [*orig_map.keys(), *dest_map.keys()],
    ).fetchall()

    direct_route_ids = {int(r["route_id"]) for r in direct_rows}
    meta_map = _fetch_route_metadata(conn, direct_route_ids)

    best_direct_by_key: dict[str, dict[str, Any]] = {}
    for r in direct_rows:
        rid = int(r["route_id"])
        rm = meta_map.get(rid)
        if not rm or rm["weekday_trips"] < 4:
            continue
        o_st = orig_map[int(r["board_code"])]
        d_st = dest_map[int(r["alight_code"])]
        # Pre-filter by estimated per-leg & total street walk (small buffer before exact OSRM verification)
        if (
            o_st["distance_m"] * WALK_DETOUR_FACTOR > max_walk_m * 1.15
            or d_st["distance_m"] * WALK_DETOUR_FACTOR > max_walk_m * 1.15
            or (o_st["distance_m"] + d_st["distance_m"]) * WALK_DETOUR_FACTOR > max_walk_m * 1.85
        ):
            continue
        w1 = _est_walk_min(o_st["distance_m"])
        w2 = _est_walk_min(d_st["distance_m"])
        ride_min = round(max(1.0, (int(r["alight_off"]) - int(r["board_off"])) / 60.0), 1)

        # Estimate headway in user's target window (skip routes with 0 buses in window unless all-day)
        board_times = get_scheduled_board_times(conn, rid, int(r["board_off"]), "weekday")
        hw = compute_headway_in_window(board_times, start_min, end_min)
        if hw["buses_in_window"] == 0 and (end_min - start_min) < 12 * 60:
            # Check slightly wider ±30 min before rejecting
            hw_wide = compute_headway_in_window(board_times, max(0, start_min - 30), min(1439, end_min + 30))
            if hw_wide["buses_in_window"] == 0:
                continue
            wait_min = min(20.0, hw_wide["avg_wait_min"] or 15.0)
        else:
            wait_min = min(20.0, hw["avg_wait_min"] or 12.0)

        # Slight heuristic preference for dedicated track (since bus GTFS underestimates rush hour!)
        score_min = w1 + wait_min + (ride_min * (1.0 if is_dedicated_track_mode(rm["mode"]) else 1.35)) + w2
        est_total = round(w1 + wait_min + ride_min + w2, 1)

        dedup_key = f"direct:{rm['agency_id']}:{rm['route_short_name']}"
        cand = {
            "id": f"direct_{rid}_{o_st['stop_code']}_{d_st['stop_code']}",
            "transfers": 0,
            "score_min": round(score_min, 1),
            "est_total_min": est_total,
            "walk_origin_m": round(o_st["distance_m"]),
            "walk_origin_min": w1,
            "walk_dest_m": round(d_st["distance_m"]),
            "walk_dest_min": w2,
            "legs": [
                {
                    "route_id": rid,
                    "line_ref": rid,
                    "operator_ref": rm["agency_id"],
                    "agency_name": rm["agency_name"],
                    "route_short_name": rm["route_short_name"],
                    "route_long_name": rm["route_long_name"],
                    "route_mkt": rm["route_mkt"],
                    "direction": rm["direction"],
                    "alternative": rm["alternative"],
                    "route_type": rm["route_type"],
                    "mode": rm["mode"],
                    "weekday_trips": rm["weekday_trips"],
                    "board_stop": {
                        "stop_code": o_st["stop_code"],
                        "stop_name": o_st["stop_name"],
                        "stop_name_en": o_st.get("stop_name_en"),
                        "city": o_st["city"],
                        "lat": o_st["lat"],
                        "lon": o_st["lon"],
                        "walk_m": o_st["distance_m"],
                    },
                    "alight_stop": {
                        "stop_code": d_st["stop_code"],
                        "stop_name": d_st["stop_name"],
                        "stop_name_en": d_st.get("stop_name_en"),
                        "city": d_st["city"],
                        "lat": d_st["lat"],
                        "lon": d_st["lon"],
                        "walk_m": d_st["distance_m"],
                    },
                    "board_seq": int(r["board_seq"]),
                    "alight_seq": int(r["alight_seq"]),
                    "stops_between": int(r["alight_seq"]) - int(r["board_seq"]),
                    "board_offset_sec": int(r["board_off"]),
                    "scheduled_min": ride_min,
                    "segment_dist_km": round(max(0.0, (r["seg_dist_m"] or 0.0) / 1000.0), 2),
                    "total_walk_m": round(o_st["distance_m"] + d_st["distance_m"], 1),
                    "est_wait_min": wait_min,
                }
            ],
            "transfer_walk_m": 0,
            "transfer_walk_min": 0.0,
        }
        prev = best_direct_by_key.get(dedup_key)
        if prev is None or cand["score_min"] < prev["score_min"]:
            best_direct_by_key[dedup_key] = cand

    direct_cands = sorted(best_direct_by_key.values(), key=lambda x: x["score_min"])

    # --- 2. 1-TRANSFER ITINERARIES (Leg 1 -> Transfer Hub -> Leg 2) ---
    transfer_cands: list[dict[str, Any]] = []
    if allow_transfers and straight_total_m >= 1200.0:
        transfer_cands = _discover_one_transfer(
            conn=conn,
            orig_map=orig_map,
            dest_map=dest_map,
            direct_short_keys={f"{c['legs'][0]['operator_ref']}:{c['legs'][0]['route_short_name']}" for c in direct_cands},
            max_walk_m=max_walk_m,
            max_transfer_walk_m=eff_transfer_walk_m,
            start_min=start_min,
            end_min=end_min,
        )

    # --- 3. DIVERSE TOP SELECTION (Direct Buses + Direct Rail/LRT + Best 1-Transfer) ---
    selected: list[dict[str, Any]] = []
    direct_rail = [c for c in direct_cands if is_dedicated_track_mode(c["legs"][0]["mode"])]
    direct_bus = [c for c in direct_cands if not is_dedicated_track_mode(c["legs"][0]["mode"])]

    # Include diverse candidates before exact OSRM walking verification
    selected.extend(direct_rail[:2])
    selected.extend(direct_bus[: max_results + 2])
    selected.extend(transfer_cands[: max_results + 2])

    # Deduplicate by id, sort by heuristic score, and enrich a wider pool so strict OSRM filtering keeps best valid options
    dedup_sel: dict[str, dict[str, Any]] = {}
    for c in selected:
        dedup_sel.setdefault(c["id"], c)
    pool = sorted(dedup_sel.values(), key=lambda x: x["score_min"])[: max_results + 8]

    # --- 4. ENRICH WALKING LEGS WITH REAL OSRM STREET PATHS & STRICT WALK CAP ---
    filtered_selected: list[dict[str, Any]] = []
    for itin in pool:
        leg0 = itin["legs"][0]
        leg_last = itin["legs"][-1]
        w_orig = compute_walk_leg(
            conn, origin_lat, origin_lon, leg0["board_stop"]["lat"], leg0["board_stop"]["lon"], use_osrm=enrich_osrm
        )
        w_dest = compute_walk_leg(
            conn, leg_last["alight_stop"]["lat"], leg_last["alight_stop"]["lon"], dest_lat, dest_lon, use_osrm=enrich_osrm
        )
        itin["walk_origin"] = w_orig
        itin["walk_dest"] = w_dest
        itin["walk_origin_m"] = w_orig["dist_m"]
        itin["walk_origin_min"] = w_orig["duration_min"]
        itin["walk_dest_m"] = w_dest["dist_m"]
        itin["walk_dest_min"] = w_dest["duration_min"]

        if itin["transfers"] == 1:
            l1, l2 = itin["legs"][0], itin["legs"][1]
            w_tr = compute_walk_leg(
                conn, l1["alight_stop"]["lat"], l1["alight_stop"]["lon"], l2["board_stop"]["lat"], l2["board_stop"]["lon"], use_osrm=enrich_osrm
            )
            itin["walk_transfer"] = w_tr
            itin["transfer_walk_m"] = w_tr["dist_m"]
            itin["transfer_walk_min"] = w_tr["duration_min"]
        else:
            itin["walk_transfer"] = None

        # STRICT per-leg pedestrian walk enforcement + 1.75x total ceiling (no rail override, no bypass)
        total_walk_m = itin["walk_origin_m"] + itin["walk_dest_m"] + itin["transfer_walk_m"]
        max_total_walk_m = int(max_walk_m * 1.75)
        if (
            itin["walk_origin_m"] <= max_walk_m
            and itin["walk_dest_m"] <= max_walk_m
            and itin["transfer_walk_m"] <= eff_transfer_walk_m
            and total_walk_m <= max_total_walk_m
        ):
            # Update heuristic score using exact OSRM walking minutes
            wait_total = sum(float(l.get("est_wait_min") or 0.0) for l in itin["legs"])
            ride_weighted = sum(
                float(l["scheduled_min"]) * (1.0 if is_dedicated_track_mode(l["mode"]) else 1.35)
                for l in itin["legs"]
            )
            itin["score_min"] = round(
                itin["walk_origin_min"] + itin["transfer_walk_min"] + itin["walk_dest_min"]
                + wait_total + ride_weighted + (4.0 if itin["transfers"] else 0.0),
                1,
            )
            filtered_selected.append(itin)

    filtered_selected.sort(key=lambda x: x["score_min"])

    # Prune clearly inferior slow 1-transfer detours (> 1.55x faster top option, keeping at least top 2)
    if len(filtered_selected) > 2:
        best_score = filtered_selected[0]["score_min"]
        pruned = [
            it for idx, it in enumerate(filtered_selected)
            if idx < 2 or it["transfers"] == 0 or it["score_min"] <= best_score * 1.55
        ]
        filtered_selected = pruned

    filtered_selected = filtered_selected[:max_results]

    return {
        "straight_km": round(straight_total_m / 1000.0, 2),
        "origin_nearby_stops": len(orig_stops),
        "dest_nearby_stops": len(dest_stops),
        "total_direct_found": len(direct_cands),
        "total_transfer_found": len(transfer_cands),
        "itineraries": filtered_selected,
    }


def _discover_one_transfer(
    conn: sqlite3.Connection,
    orig_map: dict[int, dict[str, Any]],
    dest_map: dict[int, dict[str, Any]],
    direct_short_keys: set[str],
    max_walk_m: int,
    max_transfer_walk_m: int,
    start_min: int,
    end_min: int,
) -> list[dict[str, Any]]:
    """Fast spatial-hashed 1-transfer discovery over route_patterns."""
    # Pick top 25 closest stops on each end PLUS any rail/LRT stops in orig_map/dest_map
    o_sorted = sorted(orig_map.values(), key=lambda x: x["distance_m"])
    d_sorted = sorted(dest_map.values(), key=lambda x: x["distance_m"])
    o_codes = list(dict.fromkeys([s["stop_code"] for s in o_sorted[:25]] + [s["stop_code"] for s in o_sorted if s.get("is_rail")]))
    d_codes = list(dict.fromkeys([s["stop_code"] for s in d_sorted[:25]] + [s["stop_code"] for s in d_sorted if s.get("is_rail")]))

    # 1. Best boarding stop per outbound route
    o_ph = ",".join("?" for _ in o_codes)
    out_board_rows = conn.execute(
        f"""SELECT p.route_id, p.stop_code, p.stop_sequence, p.offset_sec, p.shape_dist_m
            FROM route_patterns p
            WHERE p.stop_code IN ({o_ph})""",
        o_codes,
    ).fetchall()

    out_best: dict[int, dict[str, Any]] = {}
    for r in out_board_rows:
        rid = int(r["route_id"])
        st = orig_map[int(r["stop_code"])]
        prev = out_best.get(rid)
        if prev is None or st["distance_m"] < prev["walk_m"]:
            out_best[rid] = {
                "route_id": rid,
                "stop_code": int(r["stop_code"]),
                "seq": int(r["stop_sequence"]),
                "off": int(r["offset_sec"]),
                "dist_m": float(r["shape_dist_m"] or 0.0),
                "walk_m": st["distance_m"],
            }

    # 2. Best alighting stop per inbound route
    d_ph = ",".join("?" for _ in d_codes)
    in_alight_rows = conn.execute(
        f"""SELECT p.route_id, p.stop_code, p.stop_sequence, p.offset_sec, p.shape_dist_m
            FROM route_patterns p
            WHERE p.stop_code IN ({d_ph})""",
        d_codes,
    ).fetchall()

    in_best: dict[int, dict[str, Any]] = {}
    for r in in_alight_rows:
        rid = int(r["route_id"])
        st = dest_map[int(r["stop_code"])]
        prev = in_best.get(rid)
        if prev is None or st["distance_m"] < prev["walk_m"]:
            in_best[rid] = {
                "route_id": rid,
                "stop_code": int(r["stop_code"]),
                "seq": int(r["stop_sequence"]),
                "off": int(r["offset_sec"]),
                "dist_m": float(r["shape_dist_m"] or 0.0),
                "walk_m": st["distance_m"],
            }

    all_rids = set(out_best.keys()) | set(in_best.keys())
    meta_map = _fetch_route_metadata(conn, all_rids)

    # Filter to reasonably frequent routes (weekday_trips >= 14 -> at least hourly/commuter)
    # and cap to top 40 outbound + top 40 inbound by frequency & proximity
    out_rids = [
        rid for rid in out_best
        if rid in meta_map and meta_map[rid]["weekday_trips"] >= 14
    ]
    out_rids.sort(key=lambda rid: (not is_dedicated_track_mode(meta_map[rid]["mode"]), out_best[rid]["walk_m"] / 150.0 - meta_map[rid]["weekday_trips"] / 30.0))
    out_rids = out_rids[:40]

    in_rids = [
        rid for rid in in_best
        if rid in meta_map and meta_map[rid]["weekday_trips"] >= 14
    ]
    in_rids.sort(key=lambda rid: (not is_dedicated_track_mode(meta_map[rid]["mode"]), in_best[rid]["walk_m"] / 150.0 - meta_map[rid]["weekday_trips"] / 30.0))
    in_rids = in_rids[:40]

    if not out_rids or not in_rids:
        return []

    # 3. Fetch downstream stops of outbound routes -> index into ~250m spatial grid
    cell_deg = 0.0025  # ~250-280m grid cell
    grid: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)

    out_ph = ",".join("?" for _ in out_rids)
    out_stops_rows = conn.execute(
        f"""SELECT p.route_id, p.stop_sequence, p.stop_code, p.offset_sec, p.shape_dist_m,
                   s.stop_name, s.stop_name_en, s.city, s.lat, s.lon
            FROM route_patterns p
            JOIN stops s ON s.stop_id = p.stop_id
            WHERE p.route_id IN ({out_ph})""",
        out_rids,
    ).fetchall()

    for r in out_stops_rows:
        rid = int(r["route_id"])
        b = out_best[rid]
        seq = int(r["stop_sequence"])
        if seq <= b["seq"]:
            continue
        ride1_min = (int(r["offset_sec"]) - b["off"]) / 60.0
        if not (2.5 <= ride1_min <= 65.0):
            continue
        lat, lon = float(r["lat"]), float(r["lon"])
        gx, gy = int(math.floor(lat / cell_deg)), int(math.floor(lon / cell_deg))
        grid[(gx, gy)].append(
            {
                "route_id": rid,
                "alight_seq": seq,
                "alight_code": int(r["stop_code"]),
                "alight_off": int(r["offset_sec"]),
                "alight_dist_m": float(r["shape_dist_m"] or 0.0),
                "ride1_min": ride1_min,
                "stop": {
                    "stop_code": int(r["stop_code"]),
                    "stop_name": r["stop_name"],
                    "stop_name_en": r["stop_name_en"],
                    "city": r["city"],
                    "lat": lat,
                    "lon": lon,
                },
            }
        )

    # 4. Scan upstream stops of inbound routes and probe 3x3 neighboring grid cells
    in_ph = ",".join("?" for _ in in_rids)
    in_stops_rows = conn.execute(
        f"""SELECT p.route_id, p.stop_sequence, p.stop_code, p.offset_sec, p.shape_dist_m,
                   s.stop_name, s.stop_name_en, s.city, s.lat, s.lon
            FROM route_patterns p
            JOIN stops s ON s.stop_id = p.stop_id
            WHERE p.route_id IN ({in_ph})""",
        in_rids,
    ).fetchall()

    best_by_pair: dict[str, dict[str, Any]] = {}
    headway_cache: dict[tuple[int, int], float | None] = {}

    def _get_wait(rid: int, off: int, s_min: int, e_min: int) -> float | None:
        key = (rid, off)
        if key not in headway_cache:
            bt = get_scheduled_board_times(conn, rid, off, "weekday")
            hw = compute_headway_in_window(bt, s_min, e_min)
            headway_cache[key] = min(20.0, hw["avg_wait_min"]) if hw["avg_wait_min"] is not None else None
        return headway_cache[key]

    for r in in_stops_rows:
        rid2 = int(r["route_id"])
        al2 = in_best[rid2]
        seq2 = int(r["stop_sequence"])
        if seq2 >= al2["seq"]:
            continue
        ride2_min = (al2["off"] - int(r["offset_sec"])) / 60.0
        if not (2.5 <= ride2_min <= 65.0):
            continue
        lat2, lon2 = float(r["lat"]), float(r["lon"])
        gx, gy = int(math.floor(lat2 / cell_deg)), int(math.floor(lon2 / cell_deg))
        rm2 = meta_map[rid2]

        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for out_item in grid.get((gx + dx, gy + dy), ()):
                    rid1 = out_item["route_id"]
                    if rid1 == rid2:
                        continue
                    rm1 = meta_map[rid1]
                    if rm1["route_short_name"] == rm2["route_short_name"] and rm1["agency_id"] == rm2["agency_id"]:
                        continue
                    # Skip trivial transfer where one leg is already a direct line unless it pairs with rail/LRT
                    k1 = f"{rm1['agency_id']}:{rm1['route_short_name']}"
                    k2 = f"{rm2['agency_id']}:{rm2['route_short_name']}"
                    if (k1 in direct_short_keys or k2 in direct_short_keys) and not (
                        is_dedicated_track_mode(rm1["mode"]) or is_dedicated_track_mode(rm2["mode"])
                    ):
                        continue

                    s1 = out_item["stop"]
                    tr_m = 0.0 if s1["stop_code"] == int(r["stop_code"]) else haversine_m(s1["lat"], s1["lon"], lat2, lon2)
                    if tr_m > max_transfer_walk_m:
                        continue

                    b1 = out_best[rid1]
                    # Pre-filter by estimated per-leg & total walk across origin + transfer + dest
                    if (
                        b1["walk_m"] * WALK_DETOUR_FACTOR > max_walk_m * 1.15
                        or al2["walk_m"] * WALK_DETOUR_FACTOR > max_walk_m * 1.15
                        or (b1["walk_m"] + tr_m + al2["walk_m"]) * WALK_DETOUR_FACTOR > max_walk_m * 1.85
                    ):
                        continue
                    w1 = _est_walk_min(b1["walk_m"])
                    w_tr = _est_walk_min(tr_m)
                    w2 = _est_walk_min(al2["walk_m"])

                    # Coarse score before checking headways
                    raw_time = w1 + out_item["ride1_min"] + w_tr + ride2_min + w2
                    pair_key = f"{rm1['agency_id']}:{rm1['route_short_name']}->{rm2['agency_id']}:{rm2['route_short_name']}"
                    prev = best_by_pair.get(pair_key)
                    if prev is not None and raw_time >= prev["_raw_time"]:
                        continue

                    wait1 = _get_wait(rid1, b1["off"], start_min, end_min)
                    wait2 = _get_wait(rid2, int(r["offset_sec"]), start_min, min(1439, end_min + 45))
                    if wait1 is None or wait2 is None:
                        continue

                    # Penalize transfer slightly (+4 min friction) + bus congestion factor
                    m1_fac = 1.0 if is_dedicated_track_mode(rm1["mode"]) else 1.32
                    m2_fac = 1.0 if is_dedicated_track_mode(rm2["mode"]) else 1.32
                    score = w1 + wait1 + out_item["ride1_min"] * m1_fac + w_tr + wait2 + 4.0 + ride2_min * m2_fac + w2
                    est_total = round(w1 + wait1 + out_item["ride1_min"] + w_tr + wait2 + ride2_min + w2, 1)

                    o_st = orig_map[b1["stop_code"]]
                    d_st = dest_map[al2["stop_code"]]
                    s2 = {
                        "stop_code": int(r["stop_code"]),
                        "stop_name": r["stop_name"],
                        "stop_name_en": r["stop_name_en"],
                        "city": r["city"],
                        "lat": lat2,
                        "lon": lon2,
                        "walk_m": 0.0,
                    }
                    best_by_pair[pair_key] = {
                        "_raw_time": raw_time,
                        "id": f"tr_{rid1}_{rid2}_{s1['stop_code']}_{s2['stop_code']}",
                        "transfers": 1,
                        "score_min": round(score, 1),
                        "est_total_min": est_total,
                        "walk_origin_m": round(o_st["distance_m"]),
                        "walk_origin_min": w1,
                        "walk_dest_m": round(d_st["distance_m"]),
                        "walk_dest_min": w2,
                        "transfer_walk_m": round(tr_m),
                        "transfer_walk_min": w_tr,
                        "legs": [
                            {
                                "route_id": rid1,
                                "line_ref": rid1,
                                "operator_ref": rm1["agency_id"],
                                "agency_name": rm1["agency_name"],
                                "route_short_name": rm1["route_short_name"],
                                "route_long_name": rm1["route_long_name"],
                                "route_mkt": rm1["route_mkt"],
                                "direction": rm1["direction"],
                                "alternative": rm1["alternative"],
                                "route_type": rm1["route_type"],
                                "mode": rm1["mode"],
                                "weekday_trips": rm1["weekday_trips"],
                                "board_stop": {
                                    "stop_code": o_st["stop_code"],
                                    "stop_name": o_st["stop_name"],
                                    "stop_name_en": o_st.get("stop_name_en"),
                                    "city": o_st["city"],
                                    "lat": o_st["lat"],
                                    "lon": o_st["lon"],
                                    "walk_m": o_st["distance_m"],
                                },
                                "alight_stop": {**s1, "walk_m": 0.0},
                                "board_seq": b1["seq"],
                                "alight_seq": out_item["alight_seq"],
                                "stops_between": out_item["alight_seq"] - b1["seq"],
                                "board_offset_sec": b1["off"],
                                "scheduled_min": round(out_item["ride1_min"], 1),
                                "segment_dist_km": round(max(0.0, (out_item["alight_dist_m"] - b1["dist_m"]) / 1000.0), 2),
                                "total_walk_m": round(o_st["distance_m"], 1),
                                "est_wait_min": wait1,
                            },
                            {
                                "route_id": rid2,
                                "line_ref": rid2,
                                "operator_ref": rm2["agency_id"],
                                "agency_name": rm2["agency_name"],
                                "route_short_name": rm2["route_short_name"],
                                "route_long_name": rm2["route_long_name"],
                                "route_mkt": rm2["route_mkt"],
                                "direction": rm2["direction"],
                                "alternative": rm2["alternative"],
                                "route_type": rm2["route_type"],
                                "mode": rm2["mode"],
                                "weekday_trips": rm2["weekday_trips"],
                                "board_stop": s2,
                                "alight_stop": {
                                    "stop_code": d_st["stop_code"],
                                    "stop_name": d_st["stop_name"],
                                    "stop_name_en": d_st.get("stop_name_en"),
                                    "city": d_st["city"],
                                    "lat": d_st["lat"],
                                    "lon": d_st["lon"],
                                    "walk_m": d_st["distance_m"],
                                },
                                "board_seq": seq2,
                                "alight_seq": al2["seq"],
                                "stops_between": al2["seq"] - seq2,
                                "board_offset_sec": int(r["offset_sec"]),
                                "scheduled_min": round(ride2_min, 1),
                                "segment_dist_km": round(max(0.0, (al2["dist_m"] - float(r["shape_dist_m"] or 0.0)) / 1000.0), 2),
                                "total_walk_m": round(d_st["distance_m"], 1),
                                "est_wait_min": wait2,
                            },
                        ],
                    }

    cands = sorted(best_by_pair.values(), key=lambda x: x["score_min"])
    for c in cands:
        c.pop("_raw_time", None)
    return cands[:12]
