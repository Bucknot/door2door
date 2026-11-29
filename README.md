# דלת לדלת / Door2Door

**Empirical Door-to-Door Israeli Public Transit & Private Car Commute Analytics**

Stop guessing commute times from optimistic GTFS schedules. **Door2Door** measures how long an Israeli commute *actually* takes door-to-door — combining **real historical bus GPS (SIRI) telemetry**, **official Ministry of Transportation (MOT) GTFS timetables**, **pedestrian sidewalk walking**, **same-day transfer simulation**, **Light Rail / Israel Railways**, and **historical private car traffic** — all inside a fast local FastAPI + SQLite app with zero external database dependencies.

---

## Key Features

- **Address → Address & Stop → Stop Analysis**
  - Israeli house-number autocomplete powered by **GovMap**, **ArcGIS World Geocoder**, **Photon/Nominatim**, and local **SQLite FTS5** GTFS stops — plus an interactive map pin picker.
  - Discovers **direct buses**, **Light Rail / Israel Railways**, and **1-transfer combinations** locally in SQLite with strict per-leg pedestrian walking caps (adjustable slider `200m–2,000m`, routed over real sidewalks via FOSSGIS pedestrian OSRM).
- **Real Historical GPS Telemetry (OpenBus Stride SIRI)**
  - Interpolates exact sub-minute stop-crossing timestamps for every ride across the last `10–30` Israeli workdays (Sun–Thu, auto-excluding Israeli holidays; optional Fridays).
  - Computes **Mean**, **Median (P50)**, **IQR (P25–P75)**, **90th Percentile safe budget (P90)**, **Ghost Bus %**, **Reliability Grade (A+ to F)**, and **Scheduled vs. Actual GPS departure chips**.
  - **Empirical Station Wait Time:** Calculates real random-arrival median wait from observed GPS inter-arrival gaps (accounting for bus bunching), with a 1-click **Timed Exit (2m wait)** toggle for live-tracker commuters.
- **Same-Day Transfer Simulation**
  - Matches each historical Leg 1 arrival (+ transfer walk buffer) against the actual next Leg 2 departure on that same calendar date to reveal real transfer waits and missed-connection risk.
- **Private Car Benchmark (Optional — Google Routes + TomTom Fallback)**
  - Compares transit against historical weekday car drive times (`06:00–21:00`) including **Typical (`BEST_GUESS`)** and **Heavy Rush (`PESSIMISTIC`)** ranges, interactive parking buffer (`+0m / +5m / +10m`), shaded hourly rush-hour band, and optional car route map overlay.
  - Includes a built-in **SQLite daily & monthly quota guard** to stay strictly within free API tiers.
- **Interactive Diagnostics & Trip Explorer**
  - Full-day hourly comparison chart, sub-segment bottleneck breakdown (rush vs. off-peak), interactive Leaflet route & congestion map, 30-minute departure optimizer, and day-of-week distribution.
  - **Clickable Measured Trips Explorer:** Click any historical ride to inspect its full chronological door-to-door timeline, sub-segment comparison, and **stop-by-stop GPS progression** (`HH:MM:SS`, vehicle ID, slow-spot highlights, delay vs. GTFS).
- **Bilingual RTL/LTR & Local Persistence**
  - Native **Hebrew (`dir="rtl"`)** with instant **English (`dir="ltr"`)** toggle, Dark/Light theme, `localStorage` persistence for theme/preferences/recent searches, SQLite saved commutes, and 1-click **Offline HTML Export**.

---

## Quick Start

### Prerequisites
- Python **3.11+**
- [`uv`](https://docs.astral.sh/uv/) (recommended) or `pip`

### 1. Clone & Install
```bash
git clone https://github.com/Bucknot/door2door.git
cd door2door

uv venv .venv
uv pip install --python .venv/bin/python -e ".[dev]"
```

### 2. Optional Environment Configuration
Core Israeli transit analytics (**MOT GTFS + OpenBus Stride GPS + GovMap + pedestrian OSRM**) work out of the box with **zero API keys**.

To enable **historical private car comparison** (and optional CARTO tile key), copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

| Variable | Required? | Purpose |
| :--- | :---: | :--- |
| `KAV_EMET_GOOGLE_ROUTES_API_KEY` | Optional | Google Maps **Routes API** (`BEST_GUESS` + `PESSIMISTIC` Israeli rush-hour car ranges; 5,000 free calls/month) |
| `KAV_EMET_GOOGLE_DAILY_CAP` | Optional | Local SQLite daily hard cap (default `160`, keeping max monthly usage below 5,000 free calls) |
| `KAV_EMET_GOOGLE_MONTHLY_CAP` | Optional | Local SQLite monthly hard cap (default `4900`) |
| `KAV_EMET_TOMTOM_API_KEY` | Optional | TomTom Routing API (2,500 free/day, no card required) — used standalone or as automatic fallback |
| `KAV_EMET_CARTO_API_KEY` | Optional | CARTO Voyager basemap key (tiles also work without a key) |

> **Tip for Google Cloud $0 guarantee:** Restrict your key to **Routes API** only and set a server-side daily quota override (e.g., `160` requests/day on `routes.googleapis.com/compute_routes_requests`) in Google Cloud Console. Combined with Door2Door's local SQLite cache and quota guard, repeat searches consume **0 calls**.

### 3. Index MOT GTFS & Start the App
```bash
# Downloads (~130 MB) & indexes Israel's GTFS into local SQLite (~15 seconds)
.venv/bin/kav-emet index-gtfs

# Launch the web app on http://127.0.0.1:8038
./run.sh
```
Open **[http://127.0.0.1:8038](http://127.0.0.1:8038)** in your browser! (You can also refresh GTFS anytime from the **"Refresh GTFS"** button in the header.)

---

## Architecture Overview

```text
src/kav_emet/
├── api.py          # FastAPI REST & SSE endpoints + static SPA hosting
├── jobs.py         # Background analysis & GTFS refresh workers with live SSE progress
├── gtfs.py         # Streaming MOT GTFS downloader, multi-line CSV repair, SQLite FTS5 indexer
├── geocode.py      # GovMap + ArcGIS + Photon/Nominatim geocoding & FOSSGIS pedestrian OSRM
├── router.py       # Local multimodal router (direct bus/rail + spatial-hashed 1-transfer)
├── stride.py       # Concurrent OpenBus Stride SIRI GPS & ride-execution fetcher + crossing interpolator
├── trip_eval.py    # Empirical door-to-door evaluator & same-day chronological transfer simulator
├── analytics.py    # P50/P90 stats, reliability grading, ghost buses, empirical wait & optimizer
├── car.py          # Historical car profile (Google Routes primary + TomTom fallback + SQLite quota guard)
├── calendar_il.py  # Israeli workdays & holiday exclusions (2025–2027)
├── export_html.py  # Self-contained offline HTML report exporter
├── db.py           # SQLite WAL schema, caches & lightweight migrations
├── config.py       # Env & .env configuration
└── static/         # Zero-build vanilla SPA (index.html, styles.css, app.js)
```

See [DECISIONS.md](DECISIONS.md) for engineering rationale behind GPS interpolation, route-level caching, active-calendar filtering, and empirical wait modeling.

---

## Key API Endpoints

- `GET /api/health` — GTFS index status, local SIRI cache counts, and Google Routes quota status
- `GET /api/places/search?q=...` — Unified Israeli address & GTFS stop autocomplete
- `GET /api/trip/discover?olat=...&olon=...&dlat=...&dlon=...` — Local multimodal itinerary discovery
- `POST /api/trip/analyze` — Start asynchronous Address → Address empirical analysis job
- `POST /api/analyze` — Start asynchronous Stop → Stop analysis job
- `GET /api/jobs/{job_id}/stream` — Live Server-Sent Events (SSE) progress stream
- `GET /api/rides/{siri_ride_id}/stops` — Stop-by-stop GPS crossing progression for a measured ride
- `GET /api/jobs/{job_id}/export` — Standalone offline HTML snapshot export

---

## Development & Tests

```bash
# JS syntax check
node --check src/kav_emet/static/app.js

# Run unit & integration test suite
.venv/bin/pytest -v
```

---

## Data Attribution
- **Public Transit Schedules:** Israel Ministry of Transportation (MOT) official GTFS feed
- **Real-Time Bus GPS & Execution Telemetry:** [Hasadna — OpenBus Stride API](https://open-bus-stride-api.hasadna.org.il/)
- **Geocoding & Walking Geometry:** Survey of Israel (GovMap), OpenStreetMap contributors, FOSSGIS OSRM
- **Basemaps & Optional Car Traffic:** CARTO Voyager, Google Maps Routes API, TomTom Routing API

## License
MIT — see [LICENSE](LICENSE).
