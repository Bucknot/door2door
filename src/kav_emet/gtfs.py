"""MOT GTFS downloader, streaming indexer, stop search, and direct-line discovery."""
from __future__ import annotations

import csv
import datetime as dt
import io
import math
import re
import sqlite3
import time
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable

import httpx

from kav_emet.config import GTFS_ZIP_PATH, MOT_GTFS_URL
from kav_emet.db import db_session, init_db

_CITY_RE = re.compile(r"עיר:\s*(.+?)(?:\s+רציף:|\s+קומה:|$)")
_STREET_RE = re.compile(r"רחוב:\s*(.+?)(?:\s+עיר:|$)")


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(math.sqrt(a))


def parse_gtfs_time_sec(ts: str) -> int:
    """Parse HH:MM:SS (may exceed 24:00:00 in GTFS) into seconds from midnight."""
    parts = ts.split(":")
    return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])


def _iter_repaired_csv_dicts(raw_stream: Any) -> Any:
    """
    Yield DictReader rows from a GTFS CSV file while repairing MOT's occasional
    unquoted embedded newlines inside fields (e.g. a stop_name split across 3-4 lines).
    """
    text_stream = io.TextIOWrapper(raw_stream, encoding="utf-8-sig", errors="replace")
    header_line = text_stream.readline()
    if not header_line:
        return
    header = next(csv.reader([header_line]))
    header = [h.strip() for h in header]
    min_commas = max(0, len(header) - 1)

    def _repaired_lines() -> Any:
        buf = ""
        for raw in text_stream:
            stripped = raw.rstrip("\r\n")
            if not stripped and not buf:
                continue
            buf = f"{buf} {stripped}" if buf else stripped
            if buf.count(",") >= min_commas:
                yield buf + "\n"
                buf = ""
        if buf and buf.count(",") >= min_commas:
            yield buf + "\n"

    for values in csv.reader(_repaired_lines()):
        if len(values) < len(header):
            continue
        yield dict(zip(header, values))


def download_gtfs_zip(
    dest_path: Path | None = None,
    progress_cb: Callable[[str, float], None] | None = None,
) -> Path:
    """Stream-download the official MOT GTFS zip file."""
    target = dest_path or GTFS_ZIP_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".zip.tmp")

    if progress_cb:
        progress_cb("Downloading MOT GTFS archive...", 0.05)

    with httpx.Client(timeout=120.0, follow_redirects=True) as client:
        with client.stream("GET", MOT_GTFS_URL, headers={"User-Agent": "KavEmet/0.1"}) as resp:
            resp.raise_for_status()
            total = int(resp.headers.get("Content-Length", "0") or "0")
            downloaded = 0
            with open(tmp, "wb") as f:
                for chunk in resp.iter_bytes(chunk_size=1024 * 256):
                    f.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb and total > 0:
                        pct = 0.05 + 0.35 * min(1.0, downloaded / total)
                        progress_cb(
                            f"Downloading GTFS ({downloaded / 1e6:.1f} / {total / 1e6:.1f} MB)...",
                            pct,
                        )
    tmp.replace(target)
    return target


def index_gtfs_zip(
    zip_path: Path | None = None,
    db_path: Path | None = None,
    progress_cb: Callable[[str, float], None] | None = None,
) -> dict[str, Any]:
    """
    Stream-parse MOT GTFS zip and populate SQLite tables (stops, stops_fts, agencies,
    routes, route_patterns, route_departures) in ~15-25 seconds with low RAM usage.
    """
    t0 = time.time()
    zpath = zip_path or GTFS_ZIP_PATH
    init_db(db_path)

    with zipfile.ZipFile(zpath, "r") as zf:
        # 1. English translations map for stops
        if progress_cb:
            progress_cb("Parsing English stop translations...", 0.42)
        en_trans: dict[str, str] = {}
        if "translations.txt" in zf.namelist():
            with zf.open("translations.txt") as f:
                for row in _iter_repaired_csv_dicts(f):
                    if row.get("lang") == "EN" and row.get("trans_id") and row.get("translation"):
                        en_trans[row["trans_id"]] = row["translation"].strip()

        # 2. Agencies
        if progress_cb:
            progress_cb("Indexing agencies & stops...", 0.48)
        agencies_rows: list[tuple[int, str]] = []
        with zf.open("agency.txt") as f:
            for row in _iter_repaired_csv_dicts(f):
                try:
                    agencies_rows.append((int(row["agency_id"]), (row.get("agency_name") or "").strip()))
                except (TypeError, ValueError, KeyError):
                    continue

        # 3. Stops
        stops_rows: list[tuple[Any, ...]] = []
        stop_id_to_code: dict[int, int] = {}
        with zf.open("stops.txt") as f:
            for row in _iter_repaired_csv_dicts(f):
                try:
                    sid = int((row.get("stop_id") or "").strip())
                    lat = float((row.get("stop_lat") or "").strip())
                    lon = float((row.get("stop_lon") or "").strip())
                except (TypeError, ValueError):
                    continue
                scode_str = (row.get("stop_code") or "").strip()
                scode = int(scode_str) if scode_str.isdigit() else sid
                sname = " ".join((row.get("stop_name") or "").split())
                sdesc = " ".join((row.get("stop_desc") or "").split())
                cm = _CITY_RE.search(sdesc)
                sm = _STREET_RE.search(sdesc)
                city = cm.group(1).strip() if cm else ""
                street = sm.group(1).strip() if sm else ""
                sname_en = en_trans.get(sname) or None
                stop_id_to_code[sid] = scode
                stops_rows.append((sid, scode, sname, sname_en, sdesc, city, street, lat, lon))

        # 4. Routes
        if progress_cb:
            progress_cb("Indexing routes & calendar...", 0.55)
        routes_rows: list[tuple[Any, ...]] = []
        with zf.open("routes.txt") as f:
            for row in _iter_repaired_csv_dicts(f):
                try:
                    rid = int((row.get("route_id") or "").strip())
                    aid = int((row.get("agency_id") or "").strip())
                except (TypeError, ValueError):
                    continue
                rshort = (row.get("route_short_name") or "").strip()
                rlong = (row.get("route_long_name") or "").strip()
                rdesc = (row.get("route_desc") or "").strip()
                rtype = int(row["route_type"]) if (row.get("route_type") or "").isdigit() else 3
                parts = rdesc.split("-")
                rmkt = parts[0] if len(parts) >= 1 else ""
                rdir = parts[1] if len(parts) >= 2 else ""
                ralt = parts[2] if len(parts) >= 3 else ""
                routes_rows.append((rid, aid, rshort, rlong, rdesc, rtype, rmkt, rdir, ralt))

        # 5. Calendar service types — ONLY services active on reference date (today in Israel,
        # or earliest calendar start_date if zip is from a different date) so future timetable
        # revisions (e.g. route direction swaps next month) never pollute current route patterns!
        cal_rows: list[dict[str, str]] = []
        with zf.open("calendar.txt") as f:
            for row in _iter_repaired_csv_dicts(f):
                if row.get("service_id") and row.get("start_date") and row.get("end_date"):
                    cal_rows.append(row)

        today_ymd = dt.datetime.now(dt.timezone(dt.timedelta(hours=2))).strftime("%Y%m%d")
        active_today = [r for r in cal_rows if r["start_date"] <= today_ymd <= r["end_date"]]
        if not active_today and cal_rows:
            min_start = min(r["start_date"] for r in cal_rows)
            active_today = [r for r in cal_rows if r["start_date"] <= min_start <= r["end_date"]]

        service_day_type: dict[str, str] = {}
        for row in active_today:
            svc = row["service_id"]
            if row.get("sunday") == "1" or row.get("monday") == "1" or row.get("tuesday") == "1":
                service_day_type[svc] = "weekday"
            elif row.get("friday") == "1":
                service_day_type[svc] = "friday"
            elif row.get("saturday") == "1":
                service_day_type[svc] = "saturday"

        # 6. Trips: map trip_id -> (route_id, day_type), and pick 1 canonical trip per route_id
        # Prefer weekday trips, and pick the most frequent shape_id per route_id so we avoid rare short-turns.
        if progress_cb:
            progress_cb("Selecting canonical route patterns from trips...", 0.62)
        trip_meta: dict[str, tuple[int, str]] = {}
        shape_counts: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        sample_trip_by_route_shape: dict[tuple[int, str], str] = {}
        fallback_trip_by_route: dict[int, str] = {}

        with zf.open("trips.txt") as f:
            for row in _iter_repaired_csv_dicts(f):
                try:
                    tid = row["trip_id"]
                    rid = int(row["route_id"])
                    svc = row["service_id"]
                except (TypeError, ValueError, KeyError):
                    continue
                dtype = service_day_type.get(svc)
                if not dtype:
                    continue
                trip_meta[tid] = (rid, dtype)
                shp = row.get("shape_id") or ""
                if dtype == "weekday":
                    shape_counts[rid][shp] += 1
                    sample_trip_by_route_shape.setdefault((rid, shp), tid)
                fallback_trip_by_route.setdefault(rid, tid)

        canonical_trips: dict[str, int] = {}
        for rid, sc in shape_counts.items():
            best_shp = max(sc.items(), key=lambda kv: kv[1])[0]
            canonical_trips[sample_trip_by_route_shape[(rid, best_shp)]] = rid
        for rid, tid in fallback_trip_by_route.items():
            if rid not in shape_counts:
                canonical_trips[tid] = rid

        # 7. Stream-scan stop_times.txt (fast raw split — 5x faster than csv.DictReader on 10M rows!)
        if progress_cb:
            progress_cb("Scanning stop_times.txt for route patterns & timetables...", 0.70)
        pattern_raw: dict[int, list[tuple[int, int, int, float]]] = defaultdict(list)
        departures_set: dict[tuple[int, str], set[int]] = defaultdict(set)

        with zf.open("stop_times.txt") as f:
            text_stream = io.TextIOWrapper(io.BufferedReader(f, buffer_size=1024 * 1024), encoding="utf-8-sig")
            header = text_stream.readline().strip().split(",")
            idx_tid = header.index("trip_id")
            idx_arr = header.index("arrival_time")
            idx_sid = header.index("stop_id")
            idx_seq = header.index("stop_sequence")
            idx_dist = header.index("shape_dist_traveled") if "shape_dist_traveled" in header else -1

            for line in text_stream:
                parts = line.rstrip("\r\n").split(",")
                if len(parts) <= idx_seq:
                    continue
                tid = parts[idx_tid]
                seq_str = parts[idx_seq]

                # Capture departure time for every trip at stop_sequence == 1
                if seq_str == "1":
                    meta = trip_meta.get(tid)
                    if meta is not None:
                        rid, dtype = meta
                        t_sec = parse_gtfs_time_sec(parts[idx_arr])
                        departures_set[(rid, dtype)].add(t_sec)

                # Capture full stop list for canonical trips only
                canon_rid = canonical_trips.get(tid)
                if canon_rid is not None:
                    sid = int(parts[idx_sid])
                    seq = int(seq_str)
                    t_sec = parse_gtfs_time_sec(parts[idx_arr])
                    dist = float(parts[idx_dist]) if (idx_dist >= 0 and parts[idx_dist]) else 0.0
                    pattern_raw[canon_rid].append((seq, sid, t_sec, dist))

        # Normalize pattern offsets relative to stop_sequence 1
        pattern_rows: list[tuple[int, int, int, int, int, float]] = []
        for rid, stops_list in pattern_raw.items():
            stops_list.sort(key=lambda x: x[0])
            base_sec = stops_list[0][2]
            for seq, sid, t_sec, dist in stops_list:
                scode = stop_id_to_code.get(sid, sid)
                pattern_rows.append((rid, seq, sid, scode, max(0, t_sec - base_sec), dist))

        dep_rows: list[tuple[int, str, int]] = []
        for (rid, dtype), times in departures_set.items():
            for t_sec in sorted(times):
                dep_rows.append((rid, dtype, t_sec))

    # 8. Bulk write into SQLite inside a single transaction
    if progress_cb:
        progress_cb("Writing GTFS index to SQLite...", 0.90)

    with db_session(db_path) as conn:
        conn.execute("DELETE FROM route_departures")
        conn.execute("DELETE FROM route_patterns")
        conn.execute("DELETE FROM routes")
        conn.execute("DELETE FROM stops")
        conn.execute("DELETE FROM agencies")

        conn.executemany("INSERT INTO agencies(agency_id, agency_name) VALUES (?, ?)", agencies_rows)
        conn.executemany(
            """INSERT INTO stops(stop_id, stop_code, stop_name, stop_name_en, stop_desc, city, street, lat, lon)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            stops_rows,
        )
        conn.execute("INSERT INTO stops_fts(stops_fts) VALUES ('rebuild')")
        conn.executemany(
            """INSERT INTO routes(route_id, agency_id, route_short_name, route_long_name, route_desc,
                                  route_type, route_mkt, direction, alternative)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            routes_rows,
        )
        conn.executemany(
            """INSERT INTO route_patterns(route_id, stop_sequence, stop_id, stop_code, offset_sec, shape_dist_m)
               VALUES (?, ?, ?, ?, ?, ?)""",
            pattern_rows,
        )
        conn.executemany(
            "INSERT INTO route_departures(route_id, day_type, start_sec) VALUES (?, ?, ?)",
            dep_rows,
        )
        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('gtfs_indexed_at', ?)", (now_iso,))
        conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('gtfs_stops_count', ?)", (str(len(stops_rows)),))
        conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('gtfs_routes_count', ?)", (str(len(routes_rows)),))

    elapsed = round(time.time() - t0, 1)
    if progress_cb:
        progress_cb(f"GTFS indexed in {elapsed}s", 1.0)
    return {
        "stops": len(stops_rows),
        "routes": len(routes_rows),
        "pattern_stops": len(pattern_rows),
        "departures": len(dep_rows),
        "elapsed_sec": elapsed,
    }


def search_stops(conn: sqlite3.Connection, query: str, limit: int = 20) -> list[dict[str, Any]]:
    """Fast autocomplete by 5-digit stop code, Hebrew/English stop name, city, or street."""
    q = query.strip()
    if not q:
        return []

    # Exact or prefix stop_code search if numeric
    if q.isdigit():
        rows = conn.execute(
            """SELECT stop_id, stop_code, stop_name, stop_name_en, city, street, lat, lon
               FROM stops
               WHERE CAST(stop_code AS TEXT) LIKE ?
               ORDER BY (stop_code = ?) DESC, stop_code ASC
               LIMIT ?""",
            (f"{q}%", int(q), limit),
        ).fetchall()
        return [dict(r) for r in rows]

    # Tokenized FTS5 prefix search (sanitize special FTS chars)
    tokens = [re.sub(r'["\'*():^~+-]', "", tok) for tok in re.split(r"[\s/,]+", q)]
    tokens = [t for t in tokens if t]
    if not tokens:
        return []
    fts_expr = " AND ".join(f'"{t}"*' for t in tokens)

    try:
        rows = conn.execute(
            """SELECT s.stop_id, s.stop_code, s.stop_name, s.stop_name_en, s.city, s.street, s.lat, s.lon
               FROM stops_fts f
               JOIN stops s ON s.stop_id = f.rowid
               WHERE stops_fts MATCH ?
               ORDER BY bm25(stops_fts, 1.0, 5.0, 3.0, 2.0, 1.5)
               LIMIT ?""",
            (fts_expr, limit),
        ).fetchall()
        if rows:
            return [dict(r) for r in rows]
    except sqlite3.OperationalError:
        pass

    # Fallback LIKE search
    like = f"%{q}%"
    rows = conn.execute(
        """SELECT stop_id, stop_code, stop_name, stop_name_en, city, street, lat, lon
           FROM stops
           WHERE stop_name LIKE ? OR city LIKE ? OR stop_name_en LIKE ?
           LIMIT ?""",
        (like, like, like, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def get_stop_by_code(conn: sqlite3.Connection, stop_code: int) -> dict[str, Any] | None:
    row = conn.execute(
        """SELECT stop_id, stop_code, stop_name, stop_name_en, city, street, lat, lon
           FROM stops WHERE stop_code = ? LIMIT 1""",
        (stop_code,),
    ).fetchone()
    return dict(row) if row else None


def find_nearby_stops(conn: sqlite3.Connection, lat: float, lon: float, radius_m: int) -> list[dict[str, Any]]:
    """Find all stops within radius_m meters of (lat, lon)."""
    if radius_m <= 0:
        return []
    dlat = radius_m / 111320.0
    dlon = radius_m / (111320.0 * max(0.2, math.cos(math.radians(lat))))
    rows = conn.execute(
        """SELECT stop_id, stop_code, stop_name, stop_name_en, city, street, lat, lon
           FROM stops
           WHERE lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?""",
        (lat - dlat, lat + dlat, lon - dlon, lon + dlon),
    ).fetchall()
    out = []
    for r in rows:
        d = haversine_m(lat, lon, r["lat"], r["lon"])
        if d <= radius_m:
            item = dict(r)
            item["distance_m"] = round(d, 1)
            out.append(item)
    out.sort(key=lambda x: x["distance_m"])
    return out


def find_direct_lines(
    conn: sqlite3.Connection,
    origin_stop_code: int,
    dest_stop_code: int,
    radius_m: int = 0,
) -> dict[str, Any]:
    """
    Find all direct transit routes running from origin (or within radius_m)
    to destination (or within radius_m) in valid stop_sequence order.
    """
    orig = get_stop_by_code(conn, origin_stop_code)
    dest = get_stop_by_code(conn, dest_stop_code)
    if not orig or not dest:
        return {"origin": orig, "dest": dest, "lines": []}

    orig_candidates = (
        find_nearby_stops(conn, orig["lat"], orig["lon"], radius_m) if radius_m > 0 else [{**orig, "distance_m": 0.0}]
    )
    dest_candidates = (
        find_nearby_stops(conn, dest["lat"], dest["lon"], radius_m) if radius_m > 0 else [{**dest, "distance_m": 0.0}]
    )

    orig_map = {s["stop_code"]: s for s in orig_candidates}
    dest_map = {s["stop_code"]: s for s in dest_candidates}
    if not orig_map or not dest_map:
        return {"origin": orig, "dest": dest, "lines": []}

    orig_ph = ",".join("?" for _ in orig_map)
    dest_ph = ",".join("?" for _ in dest_map)

    rows = conn.execute(
        f"""SELECT
                r.route_id,
                r.agency_id,
                a.agency_name,
                r.route_short_name,
                r.route_long_name,
                r.route_mkt,
                r.direction,
                r.alternative,
                r.route_type,
                p1.stop_code AS board_stop_code,
                p1.stop_sequence AS board_seq,
                p1.offset_sec AS board_offset_sec,
                p2.stop_code AS alight_stop_code,
                p2.stop_sequence AS alight_seq,
                p2.offset_sec AS alight_offset_sec,
                (p2.shape_dist_m - p1.shape_dist_m) AS segment_dist_m
            FROM route_patterns p1
            JOIN route_patterns p2
              ON p1.route_id = p2.route_id AND p1.stop_sequence < p2.stop_sequence
            JOIN routes r ON r.route_id = p1.route_id
            JOIN agencies a ON a.agency_id = r.agency_id
            WHERE p1.stop_code IN ({orig_ph})
              AND p2.stop_code IN ({dest_ph})""",
        [*orig_map.keys(), *dest_map.keys()],
    ).fetchall()

    # Deduplicate per route_id by picking the closest walking-distance stop pair
    best_by_route: dict[int, dict[str, Any]] = {}
    for row in rows:
        rid = row["route_id"]
        o_stop = orig_map[row["board_stop_code"]]
        d_stop = dest_map[row["alight_stop_code"]]
        walk_m = o_stop["distance_m"] + d_stop["distance_m"]
        sched_min = round(max(1.0, (row["alight_offset_sec"] - row["board_offset_sec"]) / 60.0), 1)
        cand = {
            "route_id": rid,
            "line_ref": rid,
            "operator_ref": row["agency_id"],
            "agency_name": row["agency_name"],
            "route_short_name": row["route_short_name"],
            "route_long_name": row["route_long_name"],
            "route_mkt": row["route_mkt"],
            "direction": row["direction"],
            "alternative": row["alternative"],
            "route_type": row["route_type"],
            "board_stop": {
                "stop_code": o_stop["stop_code"],
                "stop_name": o_stop["stop_name"],
                "stop_name_en": o_stop.get("stop_name_en"),
                "city": o_stop["city"],
                "lat": o_stop["lat"],
                "lon": o_stop["lon"],
                "walk_m": o_stop["distance_m"],
            },
            "alight_stop": {
                "stop_code": d_stop["stop_code"],
                "stop_name": d_stop["stop_name"],
                "stop_name_en": d_stop.get("stop_name_en"),
                "city": d_stop["city"],
                "lat": d_stop["lat"],
                "lon": d_stop["lon"],
                "walk_m": d_stop["distance_m"],
            },
            "board_seq": row["board_seq"],
            "alight_seq": row["alight_seq"],
            "stops_between": row["alight_seq"] - row["board_seq"],
            "board_offset_sec": row["board_offset_sec"],
            "scheduled_min": sched_min,
            "segment_dist_km": round(max(0.0, (row["segment_dist_m"] or 0.0) / 1000.0), 2),
            "total_walk_m": round(walk_m, 1),
        }
        prev = best_by_route.get(rid)
        if prev is None or walk_m < prev["total_walk_m"]:
            best_by_route[rid] = cand

    # Attach weekday departure count (to prioritize main high-frequency lines over rare variants)
    lines = list(best_by_route.values())
    for line in lines:
        cnt = conn.execute(
            "SELECT COUNT(*) FROM route_departures WHERE route_id = ? AND day_type = 'weekday'",
            (line["route_id"],),
        ).fetchone()[0]
        line["weekday_trips"] = cnt

    # Sort: exact stop matches first, then highest daily frequency, then shortest scheduled time
    lines.sort(key=lambda x: (x["total_walk_m"] > 0, -x["weekday_trips"], x["scheduled_min"]))
    return {"origin": orig, "dest": dest, "radius_m": radius_m, "lines": lines}


def get_route_pattern_stops(conn: sqlite3.Connection, route_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        """SELECT p.stop_sequence, p.stop_id, p.stop_code, p.offset_sec, p.shape_dist_m,
                  s.stop_name, s.stop_name_en, s.city, s.lat, s.lon
           FROM route_patterns p
           JOIN stops s ON s.stop_id = p.stop_id
           WHERE p.route_id = ?
           ORDER BY p.stop_sequence ASC""",
        (route_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def get_scheduled_board_times(
    conn: sqlite3.Connection,
    route_id: int,
    board_offset_sec: int,
    day_type: str = "weekday",
) -> list[str]:
    """Return sorted HH:MM scheduled arrival times at the boarding stop."""
    rows = conn.execute(
        """SELECT start_sec FROM route_departures
           WHERE route_id = ? AND day_type = ?
           ORDER BY start_sec ASC""",
        (route_id, day_type),
    ).fetchall()
    out: list[str] = []
    for r in rows:
        sec = (r["start_sec"] + board_offset_sec) % 86400
        hh = sec // 3600
        mm = (sec % 3600) // 60
        out.append(f"{hh:02d}:{mm:02d}")
    return sorted(set(out))


def find_reverse_stop_pair(
    conn: sqlite3.Connection,
    origin_stop_code: int,
    dest_stop_code: int,
    search_radius_m: int = 250,
) -> dict[str, Any]:
    """
    Given Origin -> Dest, find the best matching reverse stop pair (near Dest -> near Origin)
    so 1-click Reverse Commute works even when the opposite-direction bus stop is across the street.
    Prefers the opposite direction of a route_mkt that serves the forward direction.
    """
    orig = get_stop_by_code(conn, origin_stop_code)
    dest = get_stop_by_code(conn, dest_stop_code)
    if not orig or not dest:
        return {"origin_stop_code": dest_stop_code, "dest_stop_code": origin_stop_code}

    fwd = find_direct_lines(conn, origin_stop_code, dest_stop_code, radius_m=0)
    fwd_mkts = {ln["route_mkt"] for ln in fwd["lines"] if ln.get("route_mkt")}

    res = find_direct_lines(conn, dest_stop_code, origin_stop_code, radius_m=search_radius_m)
    if res["lines"]:
        # Prefer opposite direction of the exact same line (route_mkt), then highest frequency
        same_mkt = [ln for ln in res["lines"] if ln.get("route_mkt") in fwd_mkts]
        best = same_mkt[0] if same_mkt else res["lines"][0]
        return {
            "origin_stop_code": best["board_stop"]["stop_code"],
            "dest_stop_code": best["alight_stop"]["stop_code"],
            "origin_stop": best["board_stop"],
            "dest_stop": best["alight_stop"],
            "matched_line": best["route_short_name"],
        }
    return {
        "origin_stop_code": dest_stop_code,
        "dest_stop_code": origin_stop_code,
        "origin_stop": dest,
        "dest_stop": orig,
    }
