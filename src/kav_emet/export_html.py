"""Export any analysis result (Stop->Stop OR Address->Address multimodal) into a single self-contained HTML report.

Instead of re-implementing a reduced dashboard, the export inlines the *real* SPA (index.html + styles.css + app.js)
and boots it in "snapshot mode" from an embedded payload:

* the complete analysis bundle (every itinerary / line, all measured trips, car benchmark, schedules, maps, params)
* the exact view the user was looking at (time window, day filter, active option, Timed Exit, parking, sort, theme)
* pre-computed stop-by-stop GPS progressions for every measured ride, so the trip-detail modal works offline

Every section and interactive control of the live results dashboard is therefore available in the exported file.
Only the Leaflet basemap and web fonts are loaded from a CDN (the report degrades gracefully when fully offline).
"""
from __future__ import annotations

import datetime as dt
import html as html_lib
import json
import re
from pathlib import Path
from typing import Any

from kav_emet import __version__

STATIC_DIR = Path(__file__).parent / "static"

VALID_DOWS = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri")


def _json_for_script(obj: Any) -> str:
    """Serialize to JSON that is safe to embed inside an inline <script> element."""
    return (
        json.dumps(obj, separators=(",", ":"), ensure_ascii=False)
        .replace("</", "<\\/")
        .replace("<!--", "<\\!--")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _inline_safe(code: str, tag: str) -> str:
    """Prevent inlined CSS/JS from prematurely closing its host element."""
    return re.sub(rf"</({tag})", r"<\\/\1", code, flags=re.IGNORECASE)


def report_title(bundle: dict[str, Any], lang: str = "he") -> str:
    orig = bundle.get("origin") or {}
    dest = bundle.get("dest") or {}
    if lang == "he":
        o = orig.get("label") or orig.get("stop_name") or ""
        d = dest.get("label") or dest.get("stop_name") or ""
        return f"דלת לדלת / Door2Door — {o} ← {d}"
    o = orig.get("label") or orig.get("stop_name_en") or orig.get("stop_name") or ""
    d = dest.get("label") or dest.get("stop_name_en") or dest.get("stop_name") or ""
    return f"Door2Door / דלת לדלת — {o} → {d}"


def normalize_view(bundle: dict[str, Any], view: dict[str, Any] | None) -> dict[str, Any]:
    """Validate/complete the UI view state that the report should open with."""
    v = dict(view or {})
    params = bundle.get("params") or {}
    out: dict[str, Any] = {}

    def _int(x: Any, default: int, lo: int, hi: int) -> int:
        try:
            return max(lo, min(hi, int(x)))
        except (TypeError, ValueError):
            return default

    start_default = int(bundle.get("start_min", params.get("start_min", 7 * 60 + 30)))
    end_default = int(bundle.get("end_min", params.get("end_min", 8 * 60 + 45)))
    out["start_min"] = _int(v.get("start_min"), start_default, 0, 23 * 60 + 59)
    out["end_min"] = _int(v.get("end_min"), end_default, 0, 23 * 60 + 59)
    if out["start_min"] >= out["end_min"]:
        out["start_min"], out["end_min"] = start_default, end_default

    dows = v.get("dows")
    if isinstance(dows, str):
        dows = [d.strip() for d in dows.split(",")]
    dows = [d for d in (dows or []) if d in VALID_DOWS]
    bundle_dows = bundle.get("days_of_week") or params.get("days_of_week")
    if isinstance(bundle_dows, list):
        bundle_dows = [d for d in VALID_DOWS if d in bundle_dows]
    else:
        bundle_dows = None
    out["dows"] = dows or bundle_dows or list(VALID_DOWS)

    out["active_id"] = str(v["active_id"]) if v.get("active_id") not in (None, "") else None
    out["timed_exit"] = bool(v.get("timed_exit", False))
    out["car_parking_min"] = _int(v.get("car_parking_min"), 0, 0, 30)
    out["show_car_on_map"] = bool(v.get("show_car_on_map", False))
    out["sort_key"] = v.get("sort_key") if v.get("sort_key") in ("d", "w", "o", "a", "dur") else "d"
    out["sort_asc"] = bool(v.get("sort_asc", False))
    out["theme"] = v.get("theme") if v.get("theme") in ("light", "dark") else "dark"
    return out


def render_standalone_html(
    analysis_bundle: dict[str, Any],
    lang: str = "he",
    view: dict[str, Any] | None = None,
    ride_stops: dict[str, Any] | None = None,
    carto_key: str = "",
) -> str:
    """Render a full, self-contained interactive HTML report for an analysis bundle."""
    lang = "en" if lang == "en" else "he"
    direction = "rtl" if lang == "he" else "ltr"
    norm_view = normalize_view(analysis_bundle, view)

    snapshot = {
        "version": __version__,
        "exported_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "lang": lang,
        "view": norm_view,
        "carto_key": carto_key or "",
        "bundle": analysis_bundle,
        "ride_stops": ride_stops or {"patterns": {}, "rides": {}},
    }

    index_html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    css = (STATIC_DIR / "styles.css").read_text(encoding="utf-8")
    app_js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")

    title = html_lib.escape(report_title(analysis_bundle, lang))
    doc = index_html

    # <html lang/dir/theme> + <title>
    doc = re.sub(
        r"<html[^>]*>",
        f'<html lang="{lang}" dir="{direction}" data-theme="{norm_view["theme"]}" class="snapshot-mode">',
        doc,
        count=1,
    )
    doc = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", doc, count=1, flags=re.DOTALL)

    # The live page restores theme from localStorage; the report must open in the exported theme instead.
    doc = re.sub(r"<script>try\{var _t=localStorage.*?</script>\s*", "", doc, count=1, flags=re.DOTALL)

    # Inline stylesheet (function replacement avoids backslash-escape processing of the CSS/JS text)
    doc = re.sub(
        r'<link rel="stylesheet" href="/static/styles\.css[^"]*"\s*/?>',
        lambda _m: f"<style>\n{_inline_safe(css, 'style')}\n</style>",
        doc,
        count=1,
    )

    # Snapshot payload + inline app script
    payload = f"<script>window.__D2D_SNAPSHOT__ = {_json_for_script(snapshot)};</script>"
    doc = re.sub(
        r'<script src="/static/app\.js[^"]*"></script>',
        lambda _m: f"{payload}\n<script>\n{_inline_safe(app_js, 'script')}\n</script>",
        doc,
        count=1,
    )

    if "__D2D_SNAPSHOT__" not in doc or "/static/styles.css" in doc:
        raise RuntimeError("Failed to inline SPA assets into the HTML export (index.html markup changed?)")
    return doc


def export_filename(bundle: dict[str, Any]) -> str:
    """ASCII-safe download filename for a report."""
    orig = bundle.get("origin") or {}
    dest = bundle.get("dest") or {}

    def _tag(p: dict[str, Any], fallback: str) -> str:
        if p.get("stop_code"):
            return str(p["stop_code"])
        if p.get("lat") is not None and p.get("lon") is not None:
            return f"{float(p['lat']):.4f}_{float(p['lon']):.4f}"
        return fallback

    dates = bundle.get("dates") or []
    date_tag = f"_{dates[-1]}" if dates else ""
    raw = f"door2door_{_tag(orig, 'origin')}_to_{_tag(dest, 'dest')}{date_tag}.html"
    return re.sub(r"[^A-Za-z0-9._-]", "_", raw)
