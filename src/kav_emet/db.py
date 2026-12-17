"""SQLite WAL database layer for GTFS index and SIRI empirical cache."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from kav_emet.config import DATA_DIR, DB_PATH

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agencies (
    agency_id INTEGER PRIMARY KEY,
    agency_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS stops (
    stop_id INTEGER PRIMARY KEY,
    stop_code INTEGER NOT NULL,
    stop_name TEXT NOT NULL,
    stop_name_en TEXT,
    stop_desc TEXT,
    city TEXT,
    street TEXT,
    lat REAL NOT NULL,
    lon REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_stops_code ON stops(stop_code);
CREATE INDEX IF NOT EXISTS idx_stops_lat_lon ON stops(lat, lon);
CREATE INDEX IF NOT EXISTS idx_stops_city ON stops(city);

CREATE VIRTUAL TABLE IF NOT EXISTS stops_fts USING fts5(
    stop_code,
    stop_name,
    stop_name_en,
    city,
    street,
    content='stops',
    content_rowid='stop_id',
    tokenize='unicode61'
);

CREATE TABLE IF NOT EXISTS routes (
    route_id INTEGER PRIMARY KEY,
    agency_id INTEGER NOT NULL,
    route_short_name TEXT NOT NULL,
    route_long_name TEXT NOT NULL,
    route_desc TEXT,
    route_type INTEGER,
    route_mkt TEXT,
    direction TEXT,
    alternative TEXT
);
CREATE INDEX IF NOT EXISTS idx_routes_short ON routes(route_short_name);
CREATE INDEX IF NOT EXISTS idx_routes_agency ON routes(agency_id);

CREATE TABLE IF NOT EXISTS route_patterns (
    route_id INTEGER NOT NULL,
    stop_sequence INTEGER NOT NULL,
    stop_id INTEGER NOT NULL,
    stop_code INTEGER NOT NULL,
    offset_sec INTEGER NOT NULL,
    shape_dist_m REAL,
    PRIMARY KEY (route_id, stop_sequence)
);
CREATE INDEX IF NOT EXISTS idx_rp_stop_code ON route_patterns(stop_code, route_id);
CREATE INDEX IF NOT EXISTS idx_rp_stop_id ON route_patterns(stop_id, route_id);

CREATE TABLE IF NOT EXISTS route_departures (
    route_id INTEGER NOT NULL,
    day_type TEXT NOT NULL,  -- 'weekday' | 'friday' | 'saturday'
    start_sec INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_rdep_route ON route_departures(route_id, day_type, start_sec);

-- SIRI Empirical Cache Tables --

CREATE TABLE IF NOT EXISTS siri_route_map (
    line_ref INTEGER NOT NULL,
    operator_ref INTEGER NOT NULL,
    siri_route_id INTEGER NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (line_ref, operator_ref)
);

CREATE TABLE IF NOT EXISTS route_day_fetches (
    siri_route_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    ride_count INTEGER NOT NULL,
    fetched_at TEXT NOT NULL,
    PRIMARY KEY (siri_route_id, date)
);

CREATE TABLE IF NOT EXISTS ride_stop_crossings (
    siri_route_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    dow TEXT NOT NULL,
    siri_ride_id INTEGER NOT NULL,
    vehicle_ref TEXT,
    scheduled_start_ts REAL,
    stop_code INTEGER NOT NULL,
    stop_sequence INTEGER NOT NULL,
    crossing_ts REAL NOT NULL,
    dist_m REAL NOT NULL,
    PRIMARY KEY (siri_ride_id, stop_sequence)
);
CREATE INDEX IF NOT EXISTS idx_rsc_route_date_stop
    ON ride_stop_crossings(siri_route_id, date, stop_code);
CREATE INDEX IF NOT EXISTS idx_rsc_route_stop
    ON ride_stop_crossings(siri_route_id, stop_code);

CREATE TABLE IF NOT EXISTS rides_execution_fetches (
    line_ref INTEGER NOT NULL,
    operator_ref INTEGER NOT NULL,
    date TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    PRIMARY KEY (line_ref, operator_ref, date)
);

CREATE TABLE IF NOT EXISTS rides_execution (
    line_ref INTEGER NOT NULL,
    operator_ref INTEGER NOT NULL,
    date TEXT NOT NULL,
    dow TEXT NOT NULL,
    gtfs_ride_id INTEGER NOT NULL,
    planned_start_ts REAL NOT NULL,
    actual_start_ts REAL,
    PRIMARY KEY (line_ref, operator_ref, date, gtfs_ride_id)
);
CREATE INDEX IF NOT EXISTS idx_re_lookup
    ON rides_execution(line_ref, operator_ref, date);

CREATE TABLE IF NOT EXISTS saved_commutes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT 'stop', -- 'stop' | 'address'
    origin_stop_code INTEGER,
    dest_stop_code INTEGER,
    origin_label TEXT,
    origin_lat REAL,
    origin_lon REAL,
    dest_label TEXT,
    dest_lat REAL,
    dest_lon REAL,
    radius_m INTEGER NOT NULL DEFAULT 0,
    preferred_start TEXT NOT NULL DEFAULT '07:30',
    preferred_end TEXT NOT NULL DEFAULT '08:45',
    preferred_days TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS geocode_cache (
    query_key TEXT PRIMARY KEY,
    results_json TEXT NOT NULL,
    cached_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS walk_cache (
    pair_key TEXT PRIMARY KEY,
    dist_m REAL NOT NULL,
    duration_min REAL NOT NULL,
    geometry_json TEXT,
    source TEXT NOT NULL,
    cached_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS car_route_cache (
    cache_key TEXT PRIMARY KEY,
    dist_m REAL NOT NULL,
    historic_min REAL NOT NULL,
    no_traffic_min REAL NOT NULL,
    pessimistic_min REAL,
    geometry_json TEXT,
    provider TEXT NOT NULL,
    cached_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS api_quota_usage (
    provider TEXT NOT NULL,
    period_key TEXT NOT NULL,
    request_count INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (provider, period_key)
);
"""


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn


def init_db(db_path: Path | None = None) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        # Lightweight migration for Phase 1 saved_commutes tables (make stop codes nullable & add address columns)
        col_info = conn.execute("PRAGMA table_info(saved_commutes)").fetchall()
        cols = {r["name"]: r for r in col_info}
        needs_rebuild = (
            ("origin_stop_code" in cols and cols["origin_stop_code"]["notnull"] == 1)
            or "origin_lat" not in cols
        )
        if needs_rebuild:
            conn.executescript(
                """
                CREATE TABLE saved_commutes_v2 (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    mode TEXT NOT NULL DEFAULT 'stop',
                    origin_stop_code INTEGER,
                    dest_stop_code INTEGER,
                    origin_label TEXT,
                    origin_lat REAL,
                    origin_lon REAL,
                    dest_label TEXT,
                    dest_lat REAL,
                    dest_lon REAL,
                    radius_m INTEGER NOT NULL DEFAULT 0,
                    preferred_start TEXT NOT NULL DEFAULT '07:30',
                    preferred_end TEXT NOT NULL DEFAULT '08:45',
                    created_at TEXT NOT NULL
                );
                INSERT INTO saved_commutes_v2(id, name, origin_stop_code, dest_stop_code, radius_m, preferred_start, preferred_end, created_at)
                SELECT id, name, origin_stop_code, dest_stop_code, radius_m, preferred_start, preferred_end, created_at FROM saved_commutes;
                DROP TABLE saved_commutes;
                ALTER TABLE saved_commutes_v2 RENAME TO saved_commutes;
                """
            )
        # Lightweight migration: add preferred_days to existing saved_commutes tables
        sc_cols = {r["name"] for r in conn.execute("PRAGMA table_info(saved_commutes)").fetchall()}
        if sc_cols and "preferred_days" not in sc_cols:
            conn.execute("ALTER TABLE saved_commutes ADD COLUMN preferred_days TEXT")
        # Lightweight migration: add pessimistic_min to existing car_route_cache tables
        car_cols = {r["name"] for r in conn.execute("PRAGMA table_info(car_route_cache)").fetchall()}
        if car_cols and "pessimistic_min" not in car_cols:
            conn.execute("ALTER TABLE car_route_cache ADD COLUMN pessimistic_min REAL")
        conn.commit()
    finally:
        conn.close()


@contextmanager
def db_session(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
