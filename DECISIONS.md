# Architecture & Product Decisions

This document records the engineering and product decisions made for **Door2Door** — single-user, live on-demand empirical transit and car analytics with no nightly batch infrastructure.

---

## 1. Tech Stack: FastAPI + SQLite (WAL) + Zero-Build Vanilla SPA
- **Decision:** Python 3.12 (`uv`), FastAPI, Uvicorn, `httpx`, SQLite with WAL mode + FTS5, and a zero-build static frontend (vanilla JS + custom SVG charts + Leaflet map).
- **Why:**
  - Zero external services (no Docker, Postgres, Redis, or Node build pipeline to maintain).
  - SQLite WAL supports concurrent reads from FastAPI while background workers write newly fetched GPS crossings.
  - Custom SVG charts keep bundle size tiny, work 100% offline, and allow tailored Hebrew RTL tooltips and P90 whiskers.
  - Easy migration path to Postgres + ClickHouse/DuckDB if expanding to multi-user Phase 2.

## 2. On-Demand GTFS Indexing via Canonical Route Patterns
- **Decision:** Download the official MOT GTFS archive (`israel-public-transportation.zip`, ~133 MB) on demand and stream-parse `stop_times.txt` (527 MB) directly from the zip without extracting it to disk. Store **one canonical weekday stop pattern per `route_id`** (the most frequent `shape_id`) plus a compact `route_departures` table of start times.
- **Why:**
  - Full `stop_times.txt` has ~10M rows (>1 GB in SQLite). Storing canonical patterns + start times reduces the entire country's transit network to **~250k pattern rows (~25–40 MB SQLite DB)** and builds in ~15–20 seconds.
  - Enables **<15ms nationwide direct-line discovery** between any two stops (even with a 500m walking radius) and exact GTFS scheduled durations & headways.
  - **Active-Calendar Filtering:** MOT `calendar.txt` bundles future timetable revisions (for example, Dan Line 38 swaps `route_id` directions on 2026-12-11!). We filter `calendar.txt` strictly to services active on the current Israel date so future revisions never corrupt current route patterns or double-count departures.
  - **Trade-off:** Rare short-turn sub-variants on the same `route_id` are approximated by the primary shape; acceptable for Phase 1 since MOT assigns separate `route_id`s to distinct directions and major alternatives (`route_alternative`).

## 3. Route-Level Stop-Crossing Caching (Not Pair-Level)
- **Decision:** Whenever a cold `(siri_route_id, date)` is fetched from OpenBus Stride, compute linearly interpolated GPS crossing timestamps for **all stops on that route's pattern** and cache them in `ride_stop_crossings`.
- **Why:**
  - Stride API returns full ride GPS pings regardless of which two stops the user asked for.
  - Computing crossings for all ~35 stops along the route costs ~1ms per ride in Python, and guarantees that **every future query on that line** (any other stop pair, sub-segment bottleneck breakdown, or time window) is served instantaneously from SQLite with zero redundant Stride calls.

## 4. Sub-Minute GPS Crossing Interpolation
- **Decision:** Project each stop's `(lat, lon)` onto the bracketing GPS ping segments `(P_{k-1} -> P_k)` and `(P_k -> P_{k+1})` in local tangent-plane meters, requiring nearest ping `<= 350m`, projected distance `<= 250m`, and ping gap `<= 240s`, enforcing monotonic progression along `stop_sequence`.
- **Why:** SIRI pings arrive roughly every 30–60 seconds (~300–500m apart). Projection reduces stop-passage error to ~10–15 meters median (verified empirically on Line 38: 8.6–16.4m).

## 5. Polite Concurrency & Resilience Against Hasadna Stride API
- **Decision:** Cap concurrent Stride requests to 4 workers, batch `siri_vehicle_locations` by 12 `siri_ride_ids` per request (indexed lookup, ~0.35s per batch vs. >60s timeout on bounding-box scans), retry `429/502/503/504` with linear backoff, and isolate single-day failures so one missing day never aborts a multi-week analysis.
- **Why:** Respects Hasadna's non-profit infrastructure while keeping a 15-weekday cold fetch to ~15–20 seconds per line.

## 6. Reliability Grade (A+ to F) & Ghost Bus Integration
- **Decision:** Integrate `/rides_execution/list` (cached per `line_ref, operator_ref, date`) to compute **Ghost Bus %** (`actual_start_time IS NULL`) and **Terminus Departure Delay**. Combine into a 0–100 Reliability Score:
  - **45%** Execution Rate (absence of ghost buses)
  - **35%** Predictability (`(P90 - P50) / P50` spread)
  - **20%** Schedule Honesty (`P50` vs. official GTFS duration)
- **Why:** Commuters care about *whether the bus shows up* and *whether it might randomly take 50 minutes* just as much as the average ride duration.

## 7. Automatic Bottleneck Segmentation (No Hardcoded Waypoints)
- **Decision:** For any origin-to-destination segment on any line in Israel, automatically select up to 4 evenly spaced checkpoint stops from `route_patterns` and compare rush-hour vs. off-peak (11:00–14:00) durations across each sub-segment.
- **Why:** Works universally for any line in the country without manual waypoint curation, and immediately reveals where rush-hour time is lost along a route's corridor.

## 8. Israeli Calendar & Holiday Filtering
- **Decision:** Embed a 2025–2027 Israeli holiday table (`calendar_il.py`), default to Israeli Sun–Thu workdays excluding holidays, and default `end_date` to yesterday (Asia/Jerusalem) so incomplete in-progress trips from today don't skew stats.
- **Why:** Chol HaMoed, Fridays, and national holidays dramatically distort weekday rush-hour averages.

## 9. UI Language, RTL/LTR, & Offline Export
- **Decision:** Default to native **Hebrew (`dir="rtl"`)** with a 1-click **English (`dir="ltr"`)** toggle using official MOT `translations.txt` English stop names where available, Dark/Light theme, SQLite-persisted Saved Commutes, URL query-string state sharing, and 1-click Export to standalone offline HTML.

---

## Phase 2 Decisions (Address → Address Multimodal & Transfer Simulation)

## 10. Zero-Key Israeli Geocoding & Realistic Sidewalk Walking
- **Decision:** Use **Photon** (OpenStreetMap Israel bounding box) with **Nominatim** fallback, merged with local SQLite FTS5 GTFS stops, and cached in `geocode_cache`. Use **FOSSGIS dedicated pedestrian OSRM** (`routing.openstreetmap.de/routed-foot`, cached in `walk_cache`) for real sidewalk geometry & street distance, computing duration at a realistic urban pace (**78 m/min = 1.3 m/s**).
- **Why:** The default `router.project-osrm.org` demo server routes `/foot/` with a car profile (creating 2–3x highway U-turn detours); FOSSGIS `routed-foot` uses actual sidewalks and crosswalks while falling back cleanly to `1.28 × Haversine` offline.

## 11. Local Multimodal Router (Direct + Spatial-Hashed 1-Transfer + Strict Per-Leg Walk Cap)
- **Decision:** Keep routing 100% local in SQLite (`router.py`) without requiring an OpenTripPlanner JVM container. Include nearby Light Rail / Israel Rail stops (`route_type IN (0, 2, 5)`) strictly within `max_walk_m` (no hardcoded radius override), discover 1-transfer itineraries via a ~250m spatial hash grid, strictly enforce **per-leg pedestrian walk `<= max_walk_m`** (`transfer_walk_m <= min(250, 0.6 * max_walk_m)`) plus a **`1.75x` total-walk ceiling** after real pedestrian OSRM verification, and prune slow 1-transfer detours (`> 1.55x` best option). Max walk per leg is controlled via a slider (`200m–2,000m`, default `1,000m`).
- **Why:** Ensures short-walk direct routes rank cleanly while strictly honoring the user's walking limit and pruning slow transfer detours.

## 12. Same-Day Empirical Transfer Simulation & Dedicated-Track Rail Handling
- **Decision:** For 1-transfer itineraries (`trip_eval.py`), match every real historical Leg 1 arrival on date `D` + `transfer_walk_min + 1m buffer` to the **first real Leg 2 departure on that exact same date `D`** (`bisect_left`). For Rail/Light Rail legs (`route_type 0, 2, 5`) without bus SIRI AVL boxes, synthesize exact per-date schedules from GTFS and badge them `Dedicated Track (GTFS)`.
- **Why:** Adding independent leg averages hides missed transfers, while summing P90s overestimates. Same-day chronological matching produces true empirical end-to-end Door-to-Door P50/P90, actual transfer wait distributions, and missed-connection risk.

## 13. Empirical Station Wait Time & Timed-Exit Toggle
- **Decision:** Replace scheduled `GTFS headway / 2` with the **exact empirical median random-arrival wait** ($\frac{\sum \min(w, g_i)}{\sum g_i} = 0.5$) computed directly from real cached SIRI GPS inter-arrival gaps at the boarding stop during the user's selected window (falling back to GTFS for Dedicated-Track Rail/LRT or < 5 observed gaps). Expose a live **Timed Exit (2m wait)** checkbox in the UI that instantly recalculates Door-to-Door KPIs, charts, and leaderboard ranking without re-fetching.
- **Why:** Ghost buses and bus bunching make real stop wait times substantially longer than `headway / 2`, while commuters who check a live tracker before leaving home can toggle Timed Exit to model their real experience accurately.

