"""Unit and integration tests for Door2Door (kav_emet)."""
from __future__ import annotations

import datetime as dt
import io

from fastapi.testclient import TestClient

from kav_emet.analytics import (
    compute_best_departure_optimizer,
    compute_empirical_wait_in_window,
    compute_headway_in_window,
    compute_reliability_grade,
    compute_stats,
)
from kav_emet.calendar_il import build_date_list, holiday_info, is_israeli_workday
from kav_emet.db import db_session, init_db
from kav_emet.export_html import render_standalone_html
from kav_emet.stride import interpolate_stop_crossing


def test_calendar_excludes_holidays_and_weekends():
    # 2026-09-21 is Yom Kippur (Monday), 2026-09-20 is Eve (Sunday)
    assert holiday_info(dt.date(2026, 9, 21)) is not None
    assert is_israeli_workday(dt.date(2026, 11, 22)) is True   # Sunday
    assert is_israeli_workday(dt.date(2026, 11, 20)) is False  # Friday
    assert is_israeli_workday(dt.date(2026, 11, 21)) is False  # Saturday

    dates, skipped = build_date_list(
        end_date=dt.date(2026, 9, 24),
        start_date=dt.date(2026, 9, 18),
        include_friday=False,
        exclude_holidays=True,
    )
    assert dt.date(2026, 9, 21) not in dates
    assert any(h["date"] == "2026-09-21" for h in skipped)


def test_gps_interpolation_projects_accurately():
    # Bus travels straight north at 10 m/s from (32.0770, 34.7750) to (32.0790, 34.7750)
    # Distance is ~222.6m -> ~22.26s. Stop is halfway at 32.0780 -> should interpolate near t=1011.1
    pings = [
        (1000.0, 32.0770, 34.7750),
        (1022.26, 32.0790, 34.7750),
        (1045.0, 32.0810, 34.7750),
    ]
    res = interpolate_stop_crossing(pings, 32.0780, 34.7750)
    assert res is not None
    ts, dist_m = res
    assert abs(ts - 1011.13) < 0.5
    assert dist_m < 5.0


def test_analytics_stats_and_reliability_grade():
    vals = [28.0, 30.0, 32.0, 34.0, 36.0, 42.0]
    st = compute_stats(vals)
    assert st is not None
    assert st["n"] == 6
    assert st["min"] == 28.0
    assert st["max"] == 42.0
    assert st["p90"] > st["median"]

    good = compute_reliability_grade(99.0, 17.0, 19.0, 16.0)
    bad = compute_reliability_grade(78.0, 36.0, 52.0, 16.0)
    assert good["score"] > bad["score"]
    assert good["grade"] in ("A+", "A")
    assert bad["grade"] in ("D", "F")


def test_headway_and_optimizer():
    hw = compute_headway_in_window(["07:22", "07:37", "07:47", "08:02", "08:17", "08:32"], 7 * 60 + 30, 8 * 60 + 45)
    assert hw["buses_in_window"] == 5
    assert hw["avg_headway_min"] is not None
    assert 12.0 <= hw["avg_headway_min"] <= 15.0

    trips = (
        [{"h": 7, "m": 10, "dur": 26.0}] * 6
        + [{"h": 7, "m": 45, "dur": 35.0}] * 6
        + [{"h": 8, "m": 15, "dur": 34.0}] * 6
    )
    opt = compute_best_departure_optimizer(trips, 7 * 60 + 30, 8 * 60 + 45)
    assert opt is not None
    assert opt["best_window"]["label"] == "07:00-07:30"
    assert opt["potential_savings_min"] >= 8.0


def test_empirical_wait_uniform_vs_bunched():
    from kav_emet.config import IL_TZ

    # Day 1-2 with uniform 10-min gaps from 07:30 to 08:40 -> exact median wait = 5.0 min
    uniform_ts = {}
    for day in ("2026-11-22", "2026-11-23"):
        d = dt.date.fromisoformat(day)
        uniform_ts[day] = [
            (dt.datetime(d.year, d.month, d.day, 7, 30, tzinfo=IL_TZ).timestamp() + i * 600, 0.0)
            for i in range(8)
        ]
    u = compute_empirical_wait_in_window(uniform_ts, 7 * 60 + 30, 8 * 60 + 45)
    assert u is not None
    assert abs(u["median_wait_min"] - 5.0) <= 0.1
    assert abs(u["expected_wait_min"] - 5.0) <= 0.1

    # Bunched arrivals (2m, 18m, 2m, 18m -> same 10m avg gap, but much longer true wait)
    bunched_ts = {}
    for day in ("2026-11-22", "2026-11-23"):
        d = dt.date.fromisoformat(day)
        t = dt.datetime(d.year, d.month, d.day, 7, 30, tzinfo=IL_TZ).timestamp()
        pts = [(t, 0.0)]
        for gap in (2, 18, 2, 18, 2, 18):
            t += gap * 60
            pts.append((t, 0.0))
        bunched_ts[day] = pts
    b = compute_empirical_wait_in_window(bunched_ts, 7 * 60 + 30, 8 * 60 + 45)
    assert b is not None
    assert b["median_wait_min"] > 7.5
    assert b["expected_wait_min"] > b["median_wait_min"]

    # Too few gaps -> returns None (triggers clean fallback to scheduled GTFS headway)
    assert compute_empirical_wait_in_window({"2026-11-23": uniform_ts["2026-11-23"][:2]}, 7 * 60 + 30, 8 * 60 + 45) is None


def test_standalone_export_html():
    bundle = {
        "origin": {"stop_code": 25609, "stop_name": "דיזנגוף סנטר/דיזנגוף", "stop_name_en": "Dizengoff Center"},
        "dest": {"stop_code": 27065, "stop_name": "האוניברסיטה/חיים לבנון", "stop_name_en": "Tel Aviv University"},
        "dates": ["2026-11-22", "2026-11-23"],
        "analyses": [
            {
                "line": {"route_short_name": "8", "agency_name": "דן", "scheduled_min": 18.0},
                "window": {"mean": 28.5, "p90": 34.2},
                "overall": {"mean": 24.1, "p90": 31.0},
                "ghost_buses": {
                    "window": {"planned": 10, "executed": 9, "ghost_rate_pct": 10.0},
                    "overall": {"planned": 50, "executed": 48, "ghost_rate_pct": 4.0},
                },
                "reliability": {"grade": "B", "score": 72.0},
                "trips": [{"d": "2026-11-23", "w": "Mon", "h": 8, "m": 5, "o": "08:05", "a": "08:33", "dur": 28.0}],
            }
        ],
    }
    html_he = render_standalone_html(bundle, lang="he")
    assert 'dir="rtl"' in html_he
    assert "דיזנגוף סנטר/דיזנגוף" in html_he
    html_en = render_standalone_html(bundle, lang="en")
    assert 'dir="ltr"' in html_en


def test_api_health_and_gtfs_search_and_discovery():
    from kav_emet.api import create_app

    app = create_app()
    client = TestClient(app)

    r = client.get("/api/health")
    assert r.status_code == 200
    h = r.json()
    assert h["status"] == "ok"

    # If local GTFS is indexed, verify real nationwide search + direct discovery + reverse matching
    if h["gtfs_indexed"]:
        s = client.get("/api/stops/search", params={"q": "25609"})
        assert s.status_code == 200
        assert any(x["stop_code"] == 25609 for x in s.json())

        s_heb = client.get("/api/stops/search", params={"q": "דיזנגוף סנטר"})
        assert s_heb.status_code == 200
        assert any(x["stop_code"] in (25565, 25609) for x in s_heb.json())

        disc = client.get("/api/routes/discover", params={"origin": 25609, "dest": 27065, "radius_m": 0})
        assert disc.status_code == 200
        lines = disc.json()["lines"]
        assert len(lines) >= 1

        rev = client.get("/api/routes/reverse", params={"origin": 25609, "dest": 27065})
        assert rev.status_code == 200
        assert rev.json()["origin_stop_code"] is not None
        assert rev.json()["dest_stop_code"] is not None

    # Test saving & deleting a stop commute bookmark
    save = client.post(
        "/api/commutes",
        json={
            "name": "Test Stop Commute",
            "mode": "stop",
            "origin_stop_code": 25609,
            "dest_stop_code": 27065,
            "radius_m": 0,
            "preferred_start": "07:30",
            "preferred_end": "08:45",
        },
    )
    assert save.status_code == 200
    cid = save.json()["id"]
    listed = client.get("/api/commutes").json()
    assert any(c["id"] == cid for c in listed)
    assert client.delete(f"/api/commutes/{cid}").status_code == 200


def test_multimodal_discovery_and_address_bookmarks():
    from kav_emet.api import create_app

    client = TestClient(create_app())
    h = client.get("/api/health").json()
    if not h["gtfs_indexed"]:
        return

    # 1. Unified place search for stop code & Israeli house number (GovMap)
    ps = client.get("/api/places/search", params={"q": "25609"})
    assert ps.status_code == 200
    assert any(x["kind"] == "stop" and x["stop_code"] == 25609 for x in ps.json())

    ps_addr = client.get("/api/places/search", params={"q": "דיזנגוף 50, תל אביב"})
    assert ps_addr.status_code == 200
    assert any("דיזנגוף" in x["label"] for x in ps_addr.json()), ps_addr.json()

    # 2. Multimodal discovery between Dizengoff Center and Tel Aviv University with strict walk caps
    for cap in (400, 600):
        disc = client.get(
            "/api/trip/discover",
            params={
                "olat": 32.0753,
                "olon": 34.7751,
                "dlat": 32.1133,
                "dlon": 34.8044,
                "max_walk_m": cap,
                "allow_transfers": True,
            },
        )
        assert disc.status_code == 200
        itins = disc.json()["itineraries"]
        assert len(itins) >= 1
        for it in itins:
            total_w = it["walk_origin_m"] + it["transfer_walk_m"] + it["walk_dest_m"]
            assert it["walk_origin_m"] <= cap
            assert it["walk_dest_m"] <= cap
            assert total_w <= int(cap * 1.75)

    # 3. Save & delete an address-mode commute bookmark
    save = client.post(
        "/api/commutes",
        json={
            "name": "Center to University",
            "mode": "address",
            "origin_label": "דיזנגוף 50, תל אביב יפו",
            "origin_lat": 32.0753,
            "origin_lon": 34.7751,
            "dest_label": "חיים לבנון 55, תל אביב יפו",
            "dest_lat": 32.1133,
            "dest_lon": 34.8044,
            "radius_m": 800,
            "preferred_start": "07:30",
            "preferred_end": "08:45",
        },
    )
    assert save.status_code == 200
    cid = save.json()["id"]
    assert client.delete(f"/api/commutes/{cid}").status_code == 200


def test_multimodal_export_html():
    bundle = {
        "mode": "address",
        "origin": {"label": "דיזנגוף 50, תל אביב יפו", "lat": 32.0753, "lon": 34.7751},
        "dest": {"label": "חיים לבנון 55, תל אביב יפו", "lat": 32.1133, "lon": 34.8044},
        "dates": ["2026-11-22", "2026-11-23"],
        "itineraries": [
            {
                "id": "tr_1",
                "transfers": 1,
                "summary_label": "5 → 25",
                "total_walk_min": 2.0,
                "scheduled_d2d_min": 28.0,
                "window_d2d": {"mean": 34.2, "p90": 41.5},
                "overall_d2d": {"mean": 31.0, "p90": 38.0},
                "ghost_summary": {"ghost_rate_pct": 5.0},
                "reliability": {"grade": "B+", "score": 78.5},
                "trips": [{"d": "2026-11-23", "w": "Mon", "h": 8, "m": 5, "o": "08:05", "a": "08:39", "dur": 34.0}],
            }
        ],
    }
    html_he = render_standalone_html(bundle, lang="he")
    assert 'dir="rtl"' in html_he
    assert "5 → 25" in html_he


def test_ride_stops_detail_endpoint():
    from kav_emet.api import create_app

    client = TestClient(create_app())
    h = client.get("/api/health").json()
    if not h["gtfs_indexed"]:
        return

    # 404 when route pattern does not exist
    missing = client.get(
        "/api/rides/999999999/stops",
        params={"line_ref": 99999999, "board_seq": 1, "alight_seq": 5},
    )
    assert missing.status_code == 404

    # Dynamically verify any cached ride in SQLite (works regardless of which routes are cached locally)
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT rc.siri_ride_id, m.line_ref, MIN(rc.stop_sequence) AS b_seq, MAX(rc.stop_sequence) AS a_seq
            FROM ride_stop_crossings rc
            JOIN siri_route_map m ON m.siri_route_id = rc.siri_route_id
            JOIN route_patterns rp ON rp.route_id = m.line_ref AND rp.stop_sequence = rc.stop_sequence
            GROUP BY rc.siri_ride_id, m.line_ref
            HAVING COUNT(*) >= 6 AND MAX(rc.stop_sequence) > MIN(rc.stop_sequence) + 4
            LIMIT 1
            """
        ).fetchone()
    if not row:
        return

    rid = int(row["siri_ride_id"])
    line_ref = int(row["line_ref"])
    b_seq = int(row["b_seq"])
    a_seq = int(row["a_seq"])
    resp = client.get(
        f"/api/rides/{rid}/stops",
        params={"line_ref": line_ref, "board_seq": b_seq, "alight_seq": a_seq},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["siri_ride_id"] == rid
    assert data["line_ref"] == line_ref
    observed = [s for s in data["stops"] if s["elapsed_min"] is not None]
    assert len(observed) >= 3
    assert observed[0]["elapsed_min"] == 0.0
    assert observed[-1]["elapsed_min"] > 0


def test_car_profile_google_primary_and_tomtom_fallback():
    from kav_emet.car import _decode_polyline, fetch_car_profile, get_google_quota_status
    from kav_emet.config import GOOGLE_ROUTES_API_KEY, TOMTOM_API_KEY

    init_db()
    # Polyline decoder sanity check (official Google sample)
    pts = _decode_polyline("_p~iF~ps|U_ulLnnqC_mqNvxq`@")
    assert len(pts) == 3
    assert abs(pts[0][0] - 38.5) < 0.01 and abs(pts[0][1] - (-120.2)) < 0.01

    # Local SQLite quota guard works regardless of whether API keys are configured
    q = get_google_quota_status()
    assert q["daily_cap"] <= 165 and q["monthly_cap"] <= 4950

    if not GOOGLE_ROUTES_API_KEY and not TOMTOM_API_KEY:
        assert fetch_car_profile(32.0753, 34.7751, 32.1133, 34.8044) is None
        return

    # Live car comparison check on public Tel Aviv route (Dizengoff Center -> Tel Aviv University)
    prof = fetch_car_profile(32.0753, 34.7751, 32.1133, 34.8044)
    assert prof is not None
    assert prof["provider"] in ("google_routes", "tomtom")
    assert 3.0 <= prof["distance_km"] <= 12.0
    assert prof["no_traffic_min"] > 3.0
    assert "8" in prof["hourly"] and "12" in prof["hourly"] and "17" in prof["hourly"]
    assert prof["hourly"]["8"]["historic_min"] >= prof["hourly"]["8"]["no_traffic_min"]
    assert len(prof["route_coords"]) >= 10


def test_gtfs_repaired_csv_multiline_stops():
    from kav_emet.gtfs import _iter_repaired_csv_dicts

    # Exact malformed MOT stops.txt pattern (unquoted newlines inside stop_name)
    raw_csv = (
        "stop_id,stop_code,stop_name,stop_desc,stop_lat,stop_lon,location_type,parent_station,zone_id\n"
        "35134,6157,גבעת המבתר,רחוב: מסילת ברזל עיר: ירושלים,31.805507,35.234281,0,,6157\n"
        "35135,6158,גבעת התחמושת (צפון)\n"
        "גבעת התחמושת (צפון)\n"
        "גבעת התחמושת (צפון)\n"
        ",רחוב: מסילת ברזל עיר: ירושלים,31.799130,35.231968,0,,6158\n"
        "35136,6159,גבעת התחמושת (צפון),רחוב: מסילת ברזל עיר: ירושלים,31.799077,35.232053,0,,6159\n"
    ).encode("utf-8")

    rows = list(_iter_repaired_csv_dicts(io.BytesIO(raw_csv)))
    assert len(rows) == 3
    r35135 = rows[1]
    assert r35135["stop_id"] == "35135"
    assert abs(float(r35135["stop_lat"]) - 31.799130) < 1e-6
    assert abs(float(r35135["stop_lon"]) - 35.231968) < 1e-6


# ---------------------------------------------------------------------------
# Full offline HTML report export
# ---------------------------------------------------------------------------

def _extract_snapshot(doc: str) -> dict:
    import json as _json

    start = doc.index("window.__D2D_SNAPSHOT__ = ") + len("window.__D2D_SNAPSHOT__ = ")
    end = doc.index(";</script>", start)
    return _json.loads(doc[start:end])


def _two_option_address_bundle() -> dict:
    trip = {"d": "2026-11-23", "w": "Mon", "h": 8, "m": 5, "o": "08:05", "a": "08:39", "dur": 34.0, "ride_ids": [111, 222]}
    return {
        "mode": "address",
        "origin": {"label": "Origin </script><script>alert(1)</script>", "lat": 32.0753, "lon": 34.7751},
        "dest": {"label": "חיים לבנון 55, תל אביב יפו", "lat": 32.1133, "lon": 34.8044},
        "straight_km": 4.9,
        "max_walk_m": 800,
        "allow_transfers": True,
        "start_min": 450,
        "end_min": 525,
        "dates": ["2026-11-22", "2026-11-23"],
        "skipped_holidays": [{"date": "2026-11-24", "he": "חג", "en": "Holiday"}],
        "params": {"mode": "address", "num_days": 15, "include_friday": False, "exclude_holidays": True},
        "itineraries": [
            {"id": "tr_1", "summary_label": "5 → 25", "transfers": 1, "legs": [], "trips": [trip] * 3},
            {"id": "direct_7", "summary_label": "7", "transfers": 0, "legs": [], "trips": [trip] * 5},
        ],
        "car_comparison": None,
    }


def test_full_report_embeds_entire_spa_and_all_options():
    bundle = _two_option_address_bundle()
    view = {"start_min": 420, "end_min": 600, "dows": "Sun,Tue", "active_id": "direct_7", "timed_exit": True, "theme": "light"}
    ride_stops = {"patterns": {"1|1|3": [[1, 100, "A", "A", "TA", 0.0]]}, "rides": {"111|1|1|3": ["v1", "2026-11-23", [0]]}}
    doc = render_standalone_html(bundle, lang="en", view=view, ride_stops=ride_stops)

    # Single self-contained document: no references to the local server's static assets
    assert "/static/" not in doc
    assert 'class="snapshot-mode"' in doc and 'data-theme="light"' in doc and 'dir="ltr"' in doc

    # Every results section of the live dashboard is present (not a reduced re-implementation)
    for el_id in (
        "carCompareBar", "leaderGrid", "journeyStrip", "kpiGrid", "optimizerCard", "hourlyChart", "segChart",
        "routeMap", "halfChart", "histChart", "dowChart", "schedWinChips", "schedAllChips", "tripTableBody",
        "tripModalBackdrop", "snapshotSummary", "dowPills", "presetPills",
    ):
        assert f'id="{el_id}"' in doc, el_id
    assert "function renderHourlyChart" in doc and "function openTripModal" in doc and "function initSnapshot" in doc

    # Malicious labels cannot break out of the inline payload script
    assert "</script><script>alert(1)" not in doc

    snap = _extract_snapshot(doc)
    assert snap["lang"] == "en"
    assert [it["id"] for it in snap["bundle"]["itineraries"]] == ["tr_1", "direct_7"]
    assert len(snap["bundle"]["itineraries"][1]["trips"]) == 5
    assert snap["bundle"]["params"]["num_days"] == 15
    assert snap["view"] == {
        "start_min": 420, "end_min": 600, "dows": ["Sun", "Tue"], "active_id": "direct_7", "timed_exit": True,
        "car_parking_min": 0, "show_car_on_map": False, "sort_key": "d", "sort_asc": False, "theme": "light",
    }
    assert snap["ride_stops"] == ride_stops


def test_report_view_normalization_falls_back_to_bundle_window():
    from kav_emet.export_html import normalize_view

    bundle = {"start_min": 450, "end_min": 525}
    v = normalize_view(bundle, {"start_min": 900, "end_min": 100, "dows": ["Sun", "Bogus"], "sort_key": "evil", "theme": "x"})
    assert (v["start_min"], v["end_min"]) == (450, 525)
    assert v["dows"] == ["Sun"]
    assert v["sort_key"] == "d" and v["theme"] == "dark"
    assert normalize_view(bundle, None)["dows"] == ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri"]


def test_export_filename_is_ascii_safe():
    from kav_emet.export_html import export_filename

    assert export_filename(_two_option_address_bundle()) == "door2door_32.0753_34.7751_to_32.1133_34.8044_2026-11-23.html"
    assert export_filename({"origin": {"stop_code": 25609}, "dest": {"stop_code": 27065}}) == "door2door_25609_to_27065.html"


def test_ride_stops_snapshot_is_compact_and_complete():
    import sqlite3

    from kav_emet.ride_stops import build_ride_stops_snapshot, get_ride_stop_progression

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE stops (stop_id INTEGER, stop_code INTEGER, stop_name TEXT, stop_name_en TEXT, city TEXT);
        CREATE TABLE route_patterns (route_id INTEGER, stop_sequence INTEGER, stop_id INTEGER, stop_code INTEGER,
                                     offset_sec INTEGER, shape_dist_m REAL);
        CREATE TABLE ride_stop_crossings (siri_ride_id INTEGER, stop_sequence INTEGER, crossing_ts REAL, dist_m REAL,
                                          vehicle_ref TEXT, date TEXT);
        INSERT INTO stops VALUES (1, 101, 'א', 'A', 'TA'), (2, 102, 'ב', 'B', 'TA'), (3, 103, 'ג', NULL, 'TA');
        INSERT INTO route_patterns VALUES (9, 1, 1, 101, 0, 0), (9, 2, 2, 102, 120, 0), (9, 3, 3, 103, 300, 0);
        INSERT INTO ride_stop_crossings VALUES
            (555, 1, 1700000000, 5.0, 'BUS-1', '2026-11-23'),
            (555, 3, 1700000420, 7.0, 'BUS-1', '2026-11-23');
        """
    )
    prog = get_ride_stop_progression(conn, 555, 9, 1, 3)
    assert prog["vehicle_ref"] == "BUS-1"
    assert [s["elapsed_min"] for s in prog["stops"]] == [0.0, None, 7.0]
    assert prog["stops"][2]["delay_vs_sched_min"] == 2.0
    assert prog["stops"][2]["stop_name_en"] == "ג"
    assert get_ride_stop_progression(conn, 555, 999, 1, 3) is None

    bundle = {
        "mode": "address",
        "itineraries": [{
            "legs": [
                {"line_ref": 9, "board_seq": 1, "alight_seq": 3, "data_source": "siri_gps"},
                {"line_ref": 77, "board_seq": 1, "alight_seq": 4, "data_source": "dedicated_track_gtfs"},
            ],
            "trips": [{"ride_ids": [555, 9999]}, {"ride_ids": [555, None]}, {"id": "gtfs_x"}],
        }],
    }
    snap = build_ride_stops_snapshot(conn, bundle)
    assert list(snap["patterns"]) == ["9|1|3"]
    assert snap["patterns"]["9|1|3"][0] == [1, 101, "א", "A", "TA", 0.0]
    assert list(snap["rides"]) == ["555|9|1|3"]
    vehicle, date, cross = snap["rides"]["555|9|1|3"]
    assert (vehicle, date) == ("BUS-1", "2026-11-23")
    assert cross[1] == 0 and cross[2][1] == 7.0


def test_export_endpoint_returns_full_report_with_view_state():
    from kav_emet.api import create_app
    from kav_emet.jobs import JobState, job_manager

    job = JobState(id="exporttest01", kind="trip_analyze", status="done", progress=1.0, message="done")
    job.result = _two_option_address_bundle()
    job_manager._jobs[job.id] = job
    try:
        client = TestClient(create_app())
        r = client.get(
            f"/api/jobs/{job.id}/export",
            params={"lang": "he", "start_min": 480, "end_min": 540, "dows": "Mon,Wed", "active_id": "tr_1",
                    "timed_exit": "true", "car_parking_min": 5, "theme": "dark", "sort_key": "dur"},
        )
        assert r.status_code == 200
        assert "attachment" in r.headers["content-disposition"]
        assert r.headers["content-disposition"].endswith('.html"')
        snap = _extract_snapshot(r.text)
        assert snap["view"]["dows"] == ["Mon", "Wed"]
        assert snap["view"]["timed_exit"] is True
        assert snap["view"]["car_parking_min"] == 5
        assert snap["view"]["sort_key"] == "dur"
        assert len(snap["bundle"]["itineraries"]) == 2
        assert "patterns" in snap["ride_stops"]

        assert client.get("/api/jobs/does-not-exist/export").status_code == 404
        assert client.get(f"/api/jobs/{job.id}/export", params={"sort_key": "bad"}).status_code == 422
    finally:
        job_manager._jobs.pop(job.id, None)


def test_calendar_specific_days_of_week_filtering():
    from kav_emet.calendar_il import PY_TO_DOW, normalize_days_of_week

    assert normalize_days_of_week(["Thu", "Sun", "Bogus"]) == ["Sun", "Thu"]
    assert normalize_days_of_week(None, include_friday=True) == ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri"]
    assert normalize_days_of_week(None, include_friday=False) == ["Sun", "Mon", "Tue", "Wed", "Thu"]

    # Collect 10 Tuesdays and Thursdays (skipping holidays) — must ONLY return Tue/Thu
    dates, _ = build_date_list(
        end_date=dt.date(2026, 11, 30),
        num_days=10,
        exclude_holidays=True,
        days_of_week=["Tue", "Thu"],
    )
    assert len(dates) == 10
    assert all(PY_TO_DOW[d.weekday()] in ("Tue", "Thu") for d in dates)

    # Single day of week with deep lookback (15 Thursdays > 120 calendar days) must still collect all 15
    thursdays, _ = build_date_list(
        end_date=dt.date(2026, 11, 30),
        num_days=15,
        exclude_holidays=True,
        days_of_week=["Thu"],
    )
    assert len(thursdays) == 15
    assert all(PY_TO_DOW[d.weekday()] == "Thu" for d in thursdays)


def test_ghost_bus_stats_emits_per_day_records():
    import sqlite3

    from kav_emet.analytics import compute_ghost_bus_stats
    from kav_emet.config import IL_TZ

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE rides_execution (
            line_ref INTEGER, operator_ref INTEGER, date TEXT, dow TEXT,
            gtfs_ride_id INTEGER, planned_start_ts REAL, actual_start_ts REAL
        );
        """
    )
    # 2026-11-22 = Sun, 2026-11-23 = Mon
    t_sun = dt.datetime(2026, 11, 22, 8, 0, tzinfo=IL_TZ).timestamp()
    t_mon = dt.datetime(2026, 11, 23, 8, 0, tzinfo=IL_TZ).timestamp()
    conn.executemany(
        "INSERT INTO rides_execution VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            (100, 3, "2026-11-22", "Sun", 1, t_sun, t_sun + 120),        # executed, +2.0m
            (100, 3, "2026-11-22", "Sun", 2, t_sun + 600, None),         # ghost on Sun
            (100, 3, "2026-11-23", "Mon", 3, t_mon, t_mon + 60),         # executed, +1.0m
            (100, 3, "2026-11-23", "Mon", 4, t_mon + 600, t_mon + 660),  # executed, +1.0m
        ],
    )
    res = compute_ghost_bus_stats(conn, 100, 3, ["2026-11-22", "2026-11-23"], 0, 7 * 60 + 30, 8 * 60 + 45)
    assert res["overall"]["planned"] == 4
    assert res["overall"]["ghost_count"] == 1
    assert len(res["records"]) == 4
    sun_recs = [r for r in res["records"] if r[0] == "Sun"]
    mon_recs = [r for r in res["records"] if r[0] == "Mon"]
    assert len(sun_recs) == 2 and sum(r[2] for r in sun_recs) == 1
    assert len(mon_recs) == 2 and sum(r[2] for r in mon_recs) == 2
    assert sun_recs[0][3] == 2.0


def test_car_representative_weekday_per_dow_and_api_validation():
    from kav_emet.api import create_app
    from kav_emet.calendar_il import DOW_TO_PY, VALID_DOWS
    from kav_emet.car import _next_representative_weekday

    for d in VALID_DOWS:
        rep = _next_representative_weekday(d)
        assert rep.weekday() == DOW_TO_PY[d]

    client = TestClient(create_app())
    # Invalid days_of_week rejected cleanly
    bad = client.post(
        "/api/analyze",
        json={
            "origin_stop_code": 25609,
            "dest_stop_code": 27065,
            "days_of_week": ["NotADay"],
        },
    )
    assert bad.status_code == 400

    # Invalid day_type on /api/car/profile rejected cleanly
    bad_car = client.get(
        "/api/car/profile",
        params={"olat": 32.0753, "olon": 34.7751, "dlat": 32.1133, "dlon": 34.8044, "day_type": "Sat"},
    )
    assert bad_car.status_code == 422

    # Commute bookmark persists preferred_days cleanly
    save = client.post(
        "/api/commutes",
        json={
            "name": "Tue Thu Low-Traffic Commute",
            "mode": "stop",
            "origin_stop_code": 25609,
            "dest_stop_code": 27065,
            "radius_m": 0,
            "preferred_start": "07:30",
            "preferred_end": "08:45",
            "preferred_days": "Thu,Tue",
        },
    )
    assert save.status_code == 200
    cid = save.json()["id"]
    try:
        listed = client.get("/api/commutes").json()
        saved_item = next(c for c in listed if c["id"] == cid)
        assert saved_item["preferred_days"] == "Tue,Thu"
    finally:
        client.delete(f"/api/commutes/{cid}")


def test_export_view_defaults_to_bundle_days_of_week():
    from kav_emet.export_html import normalize_view

    bundle = {"start_min": 450, "end_min": 525, "days_of_week": ["Tue", "Thu"]}
    assert normalize_view(bundle, None)["dows"] == ["Tue", "Thu"]
    assert normalize_view(bundle, {"dows": "Thu"})["dows"] == ["Thu"]
