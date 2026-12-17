"""Empirical transit analytics: stats, bottlenecks, ghost buses, optimizer, reliability grade."""
from __future__ import annotations

import datetime as dt
import math
import sqlite3
import statistics
from collections import defaultdict
from typing import Any

from kav_emet.config import IL_TZ, MAX_VALID_TRIP_MIN, MIN_VALID_TRIP_MIN
from kav_emet.gtfs import get_route_pattern_stops, get_scheduled_board_times


def percentile(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    k = (len(s) - 1) * p / 100.0
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return float(s[f])
    return float(s[f] * (c - k) + s[c] * (k - f))


def compute_stats(vals: list[float]) -> dict[str, Any] | None:
    if not vals:
        return None
    return {
        "n": len(vals),
        "mean": round(statistics.mean(vals), 1),
        "median": round(statistics.median(vals), 1),
        "std": round(statistics.stdev(vals), 1) if len(vals) > 1 else 0.0,
        "p10": round(percentile(vals, 10), 1),
        "p25": round(percentile(vals, 25), 1),
        "p75": round(percentile(vals, 75), 1),
        "p90": round(percentile(vals, 90), 1),
        "min": round(min(vals), 1),
        "max": round(max(vals), 1),
    }


def compute_reliability_grade(
    execution_rate_pct: float | None,
    p50_min: float | None,
    p90_min: float | None,
    scheduled_min: float,
) -> dict[str, Any]:
    """
    Compute an intuitive A+ to F reliability score (0-100) combining:
      1. Execution rate (45% weight): absence of ghost buses.
      2. Predictability / variance (35% weight): P90 - P50 spread relative to P50.
      3. Schedule honesty (20% weight): P50 vs official GTFS scheduled duration.
    """
    if p50_min is None or p90_min is None or p50_min <= 0:
        return {"score": None, "grade": "N/A", "breakdown": {}}

    # 1. Execution component (100% -> 100, 85% -> 40, <=70% -> 0)
    exec_score = 85.0
    if execution_rate_pct is not None:
        exec_score = max(0.0, min(100.0, 100.0 - (100.0 - execution_rate_pct) * 3.5))

    # 2. Spread component: ratio = (p90 - p50) / p50. <=0.12 -> 100, >=0.50 -> 20
    spread_ratio = max(0.0, (p90_min - p50_min) / max(p50_min, 5.0))
    spread_score = max(10.0, min(100.0, 100.0 - max(0.0, spread_ratio - 0.10) * 200.0))

    # 3. Schedule honesty component: overrun ratio = (p50 - sched) / sched
    overrun_ratio = max(0.0, (p50_min - scheduled_min) / max(scheduled_min, 3.0))
    sched_score = max(10.0, min(100.0, 100.0 - overrun_ratio * 65.0))

    total = round(0.45 * exec_score + 0.35 * spread_score + 0.20 * sched_score, 1)
    if total >= 92:
        grade = "A+"
    elif total >= 85:
        grade = "A"
    elif total >= 77:
        grade = "B+"
    elif total >= 68:
        grade = "B"
    elif total >= 58:
        grade = "C"
    elif total >= 45:
        grade = "D"
    else:
        grade = "F"

    return {
        "score": total,
        "grade": grade,
        "breakdown": {
            "execution": round(exec_score, 1),
            "predictability": round(spread_score, 1),
            "schedule_honesty": round(sched_score, 1),
        },
    }


def _select_checkpoint_stops(
    segment_stops: list[dict[str, Any]],
    max_subsegments: int = 4,
) -> list[dict[str, Any]]:
    """
    Given the ordered GTFS stops from board_seq to alight_seq (inclusive),
    pick 2..max_subsegments+1 evenly spaced checkpoint stops for automatic bottleneck detection.
    """
    n = len(segment_stops)
    if n <= 2:
        return segment_stops
    k = min(max_subsegments, n - 1)
    indices = [round(i * (n - 1) / k) for i in range(k + 1)]
    seen: set[int] = set()
    out = []
    for idx in indices:
        if idx not in seen:
            seen.add(idx)
            out.append(segment_stops[idx])
    return out


def compute_headway_in_window(board_times: list[str], start_min: int, end_min: int) -> dict[str, Any]:
    """Compute scheduled bus count & average headway (minutes) in [start_min, end_min]."""
    mins = []
    for hhmm in board_times:
        h, m = int(hhmm[:2]), int(hhmm[3:5])
        t = h * 60 + m
        if start_min <= t <= end_min:
            mins.append(t)
    mins.sort()
    if len(mins) >= 2:
        gaps = [mins[i + 1] - mins[i] for i in range(len(mins) - 1)]
        avg_hw = round(statistics.mean(gaps), 1)
    elif len(mins) == 1:
        avg_hw = round(max(10.0, (end_min - start_min)), 1)
    else:
        avg_hw = None
    return {
        "buses_in_window": len(mins),
        "avg_headway_min": avg_hw,
        "avg_wait_min": round(avg_hw / 2.0, 1) if avg_hw is not None else None,
        "departures_in_window": [f"{t // 60:02d}:{t % 60:02d}" for t in mins],
    }


def compute_empirical_wait_in_window(
    ts_by_date: dict[str, list[tuple[float, float]]],
    start_min: int,
    end_min: int,
    min_gaps: int = 5,
) -> dict[str, Any] | None:
    """
    Compute actual empirical station wait time for a passenger arriving during [start_min, end_min]
    from real observed same-day GPS arrivals at the boarding stop.
    Uses exact random-arrival CDF over inter-bus gaps g_i: P(wait <= w) = sum(min(w, g_i)) / sum(g_i).
    Returns median wait (50th percentile), expected wait (inspection paradox), and real gap stats,
    or None if fewer than `min_gaps` observed gaps exist.
    """
    gaps: list[float] = []
    for _day_str, pairs in ts_by_date.items():
        if len(pairs) < 2:
            continue
        board_ts = sorted(p[0] for p in pairs)
        for i in range(len(board_ts) - 1):
            g_min = (board_ts[i + 1] - board_ts[i]) / 60.0
            if not (1.0 <= g_min <= 60.0):
                continue
            mid_dt = dt.datetime.fromtimestamp((board_ts[i] + board_ts[i + 1]) / 2.0, tz=IL_TZ)
            mid_m = mid_dt.hour * 60 + mid_dt.minute
            if start_min <= mid_m <= end_min:
                gaps.append(g_min)

    if len(gaps) < min_gaps:
        return None

    tot = sum(gaps)
    lo, hi = 0.0, max(gaps)
    for _ in range(36):
        mid = (lo + hi) / 2.0
        cdf = sum(min(mid, g) for g in gaps) / tot
        if cdf < 0.5:
            lo = mid
        else:
            hi = mid
    median_wait = (lo + hi) / 2.0
    expected_wait = sum(g * g for g in gaps) / (2.0 * tot)

    return {
        "median_wait_min": round(min(25.0, median_wait), 1),
        "expected_wait_min": round(min(25.0, expected_wait), 1),
        "actual_gap_median_min": round(statistics.median(gaps), 1),
        "actual_gap_mean_min": round(statistics.mean(gaps), 1),
        "actual_gap_max_min": round(max(gaps), 1),
        "gaps_n": len(gaps),
    }


def compute_best_departure_optimizer(
    trips: list[dict[str, Any]],
    target_start_min: int,
    target_end_min: int,
) -> dict[str, Any] | None:
    """
    Scan 30-minute bins within ±90 minutes of the user's target commute window to recommend
    the fastest nearby departure window ("Leave X min earlier/later to save Y min").
    """
    if not trips:
        return None
    target_trips = [t for t in trips if target_start_min <= (t["h"] * 60 + t["m"]) <= target_end_min]
    if len(target_trips) < 3:
        return None
    target_mean = statistics.mean(t["dur"] for t in target_trips)
    target_p90 = percentile([t["dur"] for t in target_trips], 90)

    scan_lo = max(5 * 60, (target_start_min - 45) // 30 * 30)
    scan_hi = min(22 * 60, ((target_end_min + 45) // 30) * 30)

    windows: list[dict[str, Any]] = []
    for s in range(scan_lo, scan_hi, 30):
        e = s + 29
        bucket = [t["dur"] for t in trips if s <= (t["h"] * 60 + t["m"]) <= e]
        if len(bucket) >= 4:
            m_val = statistics.mean(bucket)
            p90_val = percentile(bucket, 90)
            windows.append(
                {
                    "start_min": s,
                    "end_min": s + 30,
                    "label": f"{s // 60:02d}:{s % 60:02d}-{((s + 30) // 60):02d}:{(s + 30) % 60:02d}",
                    "n": len(bucket),
                    "mean": round(m_val, 1),
                    "p90": round(p90_val, 1),
                    "delta_mean": round(m_val - target_mean, 1),
                    "delta_p90": round(p90_val - target_p90, 1),
                }
            )

    if not windows:
        return None

    best_win = min(windows, key=lambda w: w["mean"])
    worst_win = max(windows, key=lambda w: w["mean"])
    savings = round(target_mean - best_win["mean"], 1)
    return {
        "target_mean": round(target_mean, 1),
        "target_p90": round(target_p90, 1),
        "best_window": best_win,
        "worst_window": worst_win,
        "potential_savings_min": max(0.0, savings),
        "nearby_windows": windows,
    }


def analyze_line_segment(
    conn: sqlite3.Connection,
    line_info: dict[str, Any],
    dates: list[dt.date],
    start_min: int = 7 * 60 + 30,
    end_min: int = 8 * 60 + 45,
) -> dict[str, Any]:
    """
    Build the complete empirical analytics payload for one line between board_stop and alight_stop
    across `dates` from the SQLite SIRI & GTFS cache.
    """
    line_ref = int(line_info["line_ref"])
    operator_ref = int(line_info["operator_ref"])
    board_seq = int(line_info["board_seq"])
    alight_seq = int(line_info["alight_seq"])
    scheduled_min = float(line_info["scheduled_min"])

    # Look up siri_route_id
    smap = conn.execute(
        "SELECT siri_route_id FROM siri_route_map WHERE line_ref = ? AND operator_ref = ?",
        (line_ref, operator_ref),
    ).fetchone()
    siri_route_id = int(smap["siri_route_id"]) if smap else None

    pattern_stops = get_route_pattern_stops(conn, line_ref)
    segment_stops = [s for s in pattern_stops if board_seq <= int(s["stop_sequence"]) <= alight_seq]
    checkpoints = _select_checkpoint_stops(segment_stops, max_subsegments=4)
    cp_seqs = [int(s["stop_sequence"]) for s in checkpoints]

    date_strs = [d.isoformat() for d in dates]
    trips: list[dict[str, Any]] = []
    gps_dists_orig: list[float] = []
    gps_dists_dest: list[float] = []

    if siri_route_id is not None and date_strs:
        ph_dates = ",".join("?" for _ in date_strs)
        ph_seqs = ",".join("?" for _ in cp_seqs)

        rows = conn.execute(
            f"""SELECT date, dow, siri_ride_id, vehicle_ref, stop_sequence, crossing_ts, dist_m
                FROM ride_stop_crossings
                WHERE siri_route_id = ?
                  AND date IN ({ph_dates})
                  AND stop_sequence IN ({ph_seqs})""",
            [siri_route_id, *date_strs, *cp_seqs],
        ).fetchall()

        by_ride: dict[int, dict[str, Any]] = {}
        for r in rows:
            rid = int(r["siri_ride_id"])
            entry = by_ride.get(rid)
            if entry is None:
                entry = {
                    "date": r["date"],
                    "dow": r["dow"],
                    "vehicle_ref": r["vehicle_ref"],
                    "stops": {},
                }
                by_ride[rid] = entry
            entry["stops"][int(r["stop_sequence"])] = (float(r["crossing_ts"]), float(r["dist_m"]))

        for rid, info in by_ride.items():
            stops_map = info["stops"]
            if board_seq not in stops_map or alight_seq not in stops_map:
                continue
            t0, d0 = stops_map[board_seq]
            t1, d1 = stops_map[alight_seq]
            dur_min = (t1 - t0) / 60.0
            if not (MIN_VALID_TRIP_MIN <= dur_min <= MAX_VALID_TRIP_MIN):
                continue

            gps_dists_orig.append(d0)
            gps_dists_dest.append(d1)

            # Sub-segment timings if all checkpoints exist & are monotonic
            segs: list[float] | None = None
            if len(cp_seqs) >= 3 and all(seq in stops_map for seq in cp_seqs):
                ts_list = [stops_map[seq][0] for seq in cp_seqs]
                if all(ts_list[i] < ts_list[i + 1] for i in range(len(ts_list) - 1)):
                    segs = [round((ts_list[i + 1] - ts_list[i]) / 60.0, 1) for i in range(len(ts_list) - 1)]

            orig_dt = dt.datetime.fromtimestamp(t0, tz=IL_TZ)
            dest_dt = dt.datetime.fromtimestamp(t1, tz=IL_TZ)
            trips.append(
                {
                    "id": rid,
                    "d": info["date"],
                    "w": info["dow"],
                    "h": orig_dt.hour,
                    "m": orig_dt.minute,
                    "o": orig_dt.strftime("%H:%M"),
                    "a": dest_dt.strftime("%H:%M"),
                    "dur": round(dur_min, 1),
                    "s": segs,
                }
            )

    trips.sort(key=lambda x: (x["d"], x["o"]))

    # Scheduled board times & headway (both weekday and Friday for accurate live DOW filtering)
    board_times = get_scheduled_board_times(conn, line_ref, int(line_info["board_offset_sec"]), "weekday")
    friday_board_times = get_scheduled_board_times(conn, line_ref, int(line_info["board_offset_sec"]), "friday")
    all_friday = bool(dates) and all(d.weekday() == 4 for d in dates)
    active_board_times = friday_board_times if (all_friday and friday_board_times) else board_times
    headway_window = compute_headway_in_window(active_board_times, start_min, end_min)

    # Ghost bus & terminus punctuality from rides_execution
    ghost_stats = compute_ghost_bus_stats(conn, line_ref, operator_ref, date_strs, int(line_info["board_offset_sec"]), start_min, end_min)

    # Summary stats for all-day & selected window
    all_durs = [t["dur"] for t in trips]
    win_durs = [t["dur"] for t in trips if start_min <= (t["h"] * 60 + t["m"]) <= end_min]
    overall_stats = compute_stats(all_durs)
    window_stats = compute_stats(win_durs)

    # Reliability Grade (focused on selected window, fallback to all-day)
    ref_stats = window_stats or overall_stats
    exec_rate = (
        ghost_stats["window"]["execution_rate_pct"]
        if ghost_stats["window"]["planned"] >= 5
        else ghost_stats["overall"]["execution_rate_pct"]
    )
    reliability = compute_reliability_grade(
        exec_rate,
        ref_stats["median"] if ref_stats else None,
        ref_stats["p90"] if ref_stats else None,
        scheduled_min,
    )

    # Best departure time optimizer
    optimizer = compute_best_departure_optimizer(trips, start_min, end_min)

    # Effective door-to-door estimate (walk + avg wait + ride)
    walk_min = round((line_info.get("total_walk_m", 0.0) / 75.0), 1)  # ~4.5 km/h walking speed
    avg_wait = headway_window["avg_wait_min"] or 0.0
    effective_door_to_door = (
        round(walk_min + avg_wait + window_stats["mean"], 1) if window_stats else None
    )

    # Checkpoint metadata for UI bottleneck chart & route map
    segment_meta = []
    for i in range(len(checkpoints) - 1):
        a, b = checkpoints[i], checkpoints[i + 1]
        segment_meta.append(
            {
                "from_code": int(a["stop_code"]),
                "from_name": a["stop_name"],
                "from_name_en": a.get("stop_name_en") or a["stop_name"],
                "to_code": int(b["stop_code"]),
                "to_name": b["stop_name"],
                "to_name_en": b.get("stop_name_en") or b["stop_name"],
                "sched_min": round(max(0.5, (int(b["offset_sec"]) - int(a["offset_sec"])) / 60.0), 1),
            }
        )

    route_map_stops = [
        {
            "seq": int(s["stop_sequence"]),
            "code": int(s["stop_code"]),
            "name": s["stop_name"],
            "name_en": s.get("stop_name_en") or s["stop_name"],
            "city": s["city"],
            "lat": float(s["lat"]),
            "lon": float(s["lon"]),
            "is_checkpoint": int(s["stop_sequence"]) in cp_seqs,
        }
        for s in segment_stops
    ]

    return {
        "line": line_info,
        "siri_route_id": siri_route_id,
        "dates_count": len(dates),
        "date_from": date_strs[0] if date_strs else None,
        "date_to": date_strs[-1] if date_strs else None,
        "gps_precision_m": {
            "origin_median": round(statistics.median(gps_dists_orig), 1) if gps_dists_orig else None,
            "dest_median": round(statistics.median(gps_dists_dest), 1) if gps_dists_dest else None,
        },
        "overall": overall_stats,
        "window": window_stats,
        "headway_window": headway_window,
        "walk_min": walk_min,
        "effective_door_to_door_min": effective_door_to_door,
        "ghost_buses": ghost_stats,
        "reliability": reliability,
        "optimizer": optimizer,
        "segments": segment_meta,
        "route_map_stops": route_map_stops,
        "schedule_board_times": board_times,
        "schedule_board_times_friday": friday_board_times,
        "trips": trips,
    }


def compute_ghost_bus_stats(
    conn: sqlite3.Connection,
    line_ref: int,
    operator_ref: int,
    date_strs: list[str],
    board_offset_sec: int,
    start_min: int,
    end_min: int,
) -> dict[str, Any]:
    """Compute scheduled vs executed rides, ghost bus %, and terminus departure delay."""
    empty = {
        "planned": 0,
        "executed": 0,
        "ghost_count": 0,
        "execution_rate_pct": None,
        "ghost_rate_pct": None,
        "avg_terminus_delay_min": None,
    }
    if not date_strs:
        return {"overall": empty, "window": empty, "records": []}

    ph = ",".join("?" for _ in date_strs)
    rows = conn.execute(
        f"""SELECT dow, planned_start_ts, actual_start_ts
            FROM rides_execution
            WHERE line_ref = ? AND operator_ref = ? AND date IN ({ph})""",
        [line_ref, operator_ref, *date_strs],
    ).fetchall()

    def _agg(subset: list[sqlite3.Row]) -> dict[str, Any]:
        if not subset:
            return dict(empty)
        planned = len(subset)
        executed = sum(1 for r in subset if r["actual_start_ts"] is not None)
        ghost = planned - executed
        delays = []
        for r in subset:
            if r["actual_start_ts"] is not None:
                d_min = (float(r["actual_start_ts"]) - float(r["planned_start_ts"])) / 60.0
                if -10.0 <= d_min <= 60.0:
                    delays.append(d_min)
        return {
            "planned": planned,
            "executed": executed,
            "ghost_count": ghost,
            "execution_rate_pct": round(100.0 * executed / planned, 1),
            "ghost_rate_pct": round(100.0 * ghost / planned, 1),
            "avg_terminus_delay_min": round(statistics.mean(delays), 1) if delays else None,
        }

    # Filter window by estimated arrival at boarding stop (planned_start + board_offset_sec)
    # Also emit compact per-ride tuples [dow, est_board_min, executed_0_or_1, delay_min_or_none]
    # so the frontend can recompute exact Ghost Bus % and Terminus Delay for any DOW & time-window filter.
    win_rows = []
    records: list[list[Any]] = []
    for r in rows:
        planned_ts = float(r["planned_start_ts"])
        est_board_dt = dt.datetime.fromtimestamp(planned_ts + board_offset_sec, tz=IL_TZ)
        bm = est_board_dt.hour * 60 + est_board_dt.minute
        if start_min <= bm <= end_min:
            win_rows.append(r)
        is_exec = 1 if r["actual_start_ts"] is not None else 0
        delay_val: float | None = None
        if is_exec:
            d_min = (float(r["actual_start_ts"]) - planned_ts) / 60.0
            if -10.0 <= d_min <= 60.0:
                delay_val = round(d_min, 1)
        records.append([r["dow"], bm, is_exec, delay_val])

    return {"overall": _agg(rows), "window": _agg(win_rows), "records": records}
