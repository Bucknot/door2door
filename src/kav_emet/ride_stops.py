"""Stop-by-stop GPS progression for a measured SIRI ride (shared by the live API and the offline HTML export)."""
from __future__ import annotations

import datetime as dt
import sqlite3
from typing import Any

from kav_emet.config import IL_TZ


def _pattern_rows(conn: sqlite3.Connection, line_ref: int, board_seq: int, alight_seq: int) -> list[sqlite3.Row]:
    return conn.execute(
        """SELECT p.stop_sequence, p.stop_code, p.offset_sec,
                  s.stop_name, s.stop_name_en, s.city
           FROM route_patterns p
           JOIN stops s ON s.stop_id = p.stop_id
           WHERE p.route_id = ?
             AND p.stop_sequence BETWEEN ? AND ?
           ORDER BY p.stop_sequence ASC""",
        (line_ref, board_seq, alight_seq),
    ).fetchall()


def _crossings(conn: sqlite3.Connection, siri_ride_id: int, board_seq: int, alight_seq: int) -> dict[int, sqlite3.Row]:
    rows = conn.execute(
        """SELECT stop_sequence, crossing_ts, dist_m, vehicle_ref, date
           FROM ride_stop_crossings
           WHERE siri_ride_id = ? AND stop_sequence BETWEEN ? AND ?""",
        (siri_ride_id, board_seq, alight_seq),
    ).fetchall()
    return {int(r["stop_sequence"]): r for r in rows}


def get_ride_stop_progression(
    conn: sqlite3.Connection,
    siri_ride_id: int,
    line_ref: int,
    board_seq: int,
    alight_seq: int,
) -> dict[str, Any] | None:
    """Return actual GPS stop-by-stop progression vs. GTFS schedule, or None if the route pattern is unknown."""
    pattern = _pattern_rows(conn, line_ref, board_seq, alight_seq)
    if not pattern:
        return None
    cross = _crossings(conn, siri_ride_id, board_seq, alight_seq)

    base_off = int(pattern[0]["offset_sec"])
    base_ts: float | None = None
    vehicle_ref = None
    ride_date = None
    for p in pattern:
        c = cross.get(int(p["stop_sequence"]))
        if c is None:
            continue
        if base_ts is None:
            base_ts = float(c["crossing_ts"])
        if not vehicle_ref and c["vehicle_ref"]:
            vehicle_ref = c["vehicle_ref"]
        if not ride_date and c["date"]:
            ride_date = c["date"]

    stops_out: list[dict[str, Any]] = []
    prev_ts = None
    for p in pattern:
        c = cross.get(int(p["stop_sequence"]))
        sched_elapsed = round((int(p["offset_sec"]) - base_off) / 60.0, 1)
        if c is not None and base_ts is not None:
            cts = float(c["crossing_ts"])
            act_time = dt.datetime.fromtimestamp(cts, tz=IL_TZ).strftime("%H:%M:%S")
            elapsed = round((cts - base_ts) / 60.0, 1)
            step_delta = round((cts - prev_ts) / 60.0, 1) if prev_ts is not None else 0.0
            delay_vs_sched = round(elapsed - sched_elapsed, 1)
            prev_ts = cts
        else:
            act_time = elapsed = step_delta = delay_vs_sched = None

        stops_out.append(
            {
                "seq": int(p["stop_sequence"]),
                "stop_code": int(p["stop_code"]),
                "stop_name": p["stop_name"],
                "stop_name_en": p["stop_name_en"] or p["stop_name"],
                "city": p["city"],
                "actual_time": act_time,
                "elapsed_min": elapsed,
                "step_min": step_delta,
                "sched_elapsed_min": sched_elapsed,
                "delay_vs_sched_min": delay_vs_sched,
                "gps_dist_m": round(float(c["dist_m"]), 1) if c is not None and c["dist_m"] is not None else None,
            }
        )

    return {
        "siri_ride_id": siri_ride_id,
        "line_ref": line_ref,
        "date": ride_date,
        "vehicle_ref": vehicle_ref,
        "stops": stops_out,
    }


# ---------------------------------------------------------------------------
# Compact bulk snapshot for the offline HTML export
# ---------------------------------------------------------------------------

def _bundle_legs_and_trips(bundle: dict[str, Any]) -> list[tuple[list[dict[str, Any]], list[dict[str, Any]]]]:
    """Mirror the frontend's normalizeItems(): (legs, trips) for every option in the bundle."""
    out: list[tuple[list[dict[str, Any]], list[dict[str, Any]]]] = []
    if bundle.get("mode") == "address":
        for it in bundle.get("itineraries") or []:
            out.append((it.get("legs") or [], it.get("trips") or []))
    else:
        for a in bundle.get("analyses") or []:
            line = dict(a.get("line") or {})
            line.setdefault("data_source", "siri_gps")
            out.append(([line], a.get("trips") or []))
    return out


def build_ride_stops_snapshot(conn: sqlite3.Connection, bundle: dict[str, Any]) -> dict[str, Any]:
    """Pre-compute stop-by-stop GPS progressions for every measured ride in a bundle, in a compact form.

    Output shape (decoded by app.js `snapshotRideStops`):
      patterns: { "line_ref|board_seq|alight_seq": [[seq, stop_code, name, name_en, city, sched_elapsed_min], ...] }
      rides:    { "ride_id|line_ref|board_seq|alight_seq": [vehicle_ref, date, [[actual_time, elapsed_min, step_min, gps_dist_m] | 0, ...]] }
    """
    patterns: dict[str, list[list[Any]]] = {}
    rides: dict[str, list[Any]] = {}
    missing_patterns: set[str] = set()

    for legs, trips in _bundle_legs_and_trips(bundle):
        for tr in trips:
            ride_ids = tr.get("ride_ids")
            if not isinstance(ride_ids, list):
                ride_ids = [tr["id"]] if isinstance(tr.get("id"), int) else []
            for i, leg in enumerate(legs):
                rid = ride_ids[i] if i < len(ride_ids) else None
                if not isinstance(rid, int) or leg.get("data_source") == "dedicated_track_gtfs":
                    continue
                if leg.get("line_ref") is None or leg.get("board_seq") is None or leg.get("alight_seq") is None:
                    continue
                line_ref, b_seq, a_seq = int(leg["line_ref"]), int(leg["board_seq"]), int(leg["alight_seq"])
                pkey = f"{line_ref}|{b_seq}|{a_seq}"
                rkey = f"{rid}|{pkey}"
                if rkey in rides or pkey in missing_patterns:
                    continue
                prog = get_ride_stop_progression(conn, rid, line_ref, b_seq, a_seq)
                if prog is None:
                    missing_patterns.add(pkey)
                    continue
                if pkey not in patterns:
                    patterns[pkey] = [
                        [s["seq"], s["stop_code"], s["stop_name"], s["stop_name_en"], s["city"], s["sched_elapsed_min"]]
                        for s in prog["stops"]
                    ]
                rides[rkey] = [
                    prog["vehicle_ref"],
                    prog["date"],
                    [
                        [s["actual_time"], s["elapsed_min"], s["step_min"], s["gps_dist_m"]] if s["actual_time"] else 0
                        for s in prog["stops"]
                    ],
                ]
    return {"patterns": patterns, "rides": rides}
