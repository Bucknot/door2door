"""Configuration for Door2Door (kav_emet)."""
from __future__ import annotations

import os
from pathlib import Path
from zoneinfo import ZoneInfo

IL_TZ = ZoneInfo("Asia/Jerusalem")

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _load_dotenv(env_path: Path) -> None:
    """Load KEY=VALUE pairs from a local .env file without overriding existing env vars."""
    if not env_path.is_file():
        return
    try:
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k:
                os.environ.setdefault(k, v)
    except OSError:
        pass


_load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = Path(os.environ.get("KAV_EMET_DATA_DIR", str(PROJECT_ROOT / "data")))
DB_PATH = Path(os.environ.get("KAV_EMET_DB_PATH", str(DATA_DIR / "kav_emet.db")))
GTFS_ZIP_PATH = DATA_DIR / "gtfs.zip"

MOT_GTFS_URL = "https://gtfs.mot.gov.il/gtfsfiles/israel-public-transportation.zip"
STRIDE_BASE_URL = "https://open-bus-stride-api.hasadna.org.il"

# Optional API keys — configure via environment variables or local .env (never commit keys)
CARTO_API_KEY = os.environ.get("KAV_EMET_CARTO_API_KEY", "")
TOMTOM_API_KEY = os.environ.get("KAV_EMET_TOMTOM_API_KEY", "")
GOOGLE_ROUTES_API_KEY = os.environ.get("KAV_EMET_GOOGLE_ROUTES_API_KEY", "")
GOOGLE_ROUTES_DAILY_CAP = int(os.environ.get("KAV_EMET_GOOGLE_DAILY_CAP", "160"))
GOOGLE_ROUTES_MONTHLY_CAP = int(os.environ.get("KAV_EMET_GOOGLE_MONTHLY_CAP", "4900"))

# Polite concurrency & timeout limits for Hasadna's Stride API
STRIDE_MAX_CONCURRENCY = int(os.environ.get("KAV_EMET_STRIDE_CONCURRENCY", "4"))
STRIDE_TIMEOUT_SEC = float(os.environ.get("KAV_EMET_STRIDE_TIMEOUT", "45.0"))
STRIDE_RIDE_BATCH_SIZE = 12

# GPS crossing interpolation tolerances
GPS_MAX_NEAREST_DIST_M = 350.0
GPS_MAX_INTERP_DIST_M = 250.0
GPS_MAX_BRACKET_GAP_S = 240.0
MIN_VALID_TRIP_MIN = 2.0
MAX_VALID_TRIP_MIN = 180.0
