"""Export any live analysis result (Stop->Stop OR Address->Address multimodal) into a standalone offline HTML file."""
from __future__ import annotations

import html as html_lib
import json
from typing import Any


def render_standalone_html(analysis_bundle: dict[str, Any], lang: str = "he") -> str:
    orig = analysis_bundle.get("origin") or {}
    dest = analysis_bundle.get("dest") or {}
    is_addr = analysis_bundle.get("mode") == "address"

    o_he = orig.get("label") or orig.get("stop_name") or ""
    d_he = dest.get("label") or dest.get("stop_name") or ""
    o_en = orig.get("label") or orig.get("stop_name_en") or orig.get("stop_name") or ""
    d_en = dest.get("label") or dest.get("stop_name_en") or dest.get("stop_name") or ""

    title = f"דלת לדלת / Door2Door — {o_he} ↔ {d_he}" if lang == "he" else f"Door2Door / דלת לדלת — {o_en} <-> {d_en}"
    embedded = json.dumps(analysis_bundle, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    direction = "rtl" if lang == "he" else "ltr"
    safe_title = html_lib.escape(title)

    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{safe_title}</title>
<style>
  :root {{
    --bg:#0b1120; --surface:#111827; --surface2:#1e293b; --border:#2a374b;
    --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; --accent2:#f97316;
    --green:#22c55e; --amber:#f59e0b; --red:#ef4444; --purple:#a78bfa;
  }}
  body {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Heebo",sans-serif; background:var(--bg); color:var(--text); margin:0; padding:24px 18px 60px; line-height:1.5; }}
  .wrap {{ max-width:1160px; margin:0 auto; }}
  .card {{ background:var(--surface); border:1px solid var(--border); border-radius:16px; padding:18px 20px; margin-bottom:18px; }}
  h1 {{ margin:0 0 6px; font-size:24px; }}
  h2 {{ margin:0 0 12px; font-size:16px; }}
  .muted {{ color:var(--muted); font-size:13px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(175px,1fr)); gap:12px; margin:16px 0; }}
  .kpi {{ background:var(--surface2); border:1px solid var(--border); border-radius:12px; padding:14px; }}
  .kpi .v {{ font-size:24px; font-weight:800; color:var(--accent); }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th,td {{ padding:8px 10px; border-bottom:1px solid var(--border); text-align:start; }}
  th {{ background:var(--surface2); color:var(--muted); }}
  .tabs {{ display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px; }}
  .tab {{ background:var(--surface2); color:var(--text); border:1px solid var(--border); padding:8px 14px; border-radius:10px; cursor:pointer; font-weight:700; }}
  .tab.active {{ background:var(--accent); color:#fff; border-color:var(--accent); }}
  svg {{ width:100%; height:auto; display:block; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <h1>{safe_title}</h1>
    <div class="muted" id="metaLine"></div>
    <div class="tabs" id="lineTabs" style="margin-top:14px"></div>
  </div>
  <div id="content"></div>
</div>
<script>
const BUNDLE = {embedded};
const LANG = {json.dumps(lang)};
const IS_ADDR = {json.dumps(is_addr)};
let activeIdx = 0;

function mean(a){{ return a.length ? a.reduce((x,y)=>x+y,0)/a.length : 0; }}

function render() {{
  const ds = BUNDLE.dates || [];
  document.getElementById('metaLine').textContent = (LANG === 'he'
    ? `דוח אופליין מיוצא מ-דלת לדלת / Door2Door • ${{ds.length}} ימים (${{ds[0]||''}} עד ${{ds[ds.length-1]||''}})`
    : `Offline snapshot exported from Door2Door / דלת לדלת • ${{ds.length}} days (${{ds[0]||''}} to ${{ds[ds.length-1]||''}})`);

  const items = IS_ADDR ? (BUNDLE.itineraries || []) : (BUNDLE.analyses || []);
  const tabs = document.getElementById('lineTabs');
  tabs.innerHTML = items.map((item, i) => {{
    const lbl = IS_ADDR ? item.summary_label : `${{LANG==='he'?'קו':'Line'}} ${{item.line.route_short_name}} (${{item.line.agency_name}})`;
    return `<button class="tab ${{i===activeIdx?'active':''}}" onclick="activeIdx=${{i}};render()">${{lbl}} — ${{item.reliability.grade}}</button>`;
  }}).join('');

  const item = items[activeIdx];
  if (!item) {{ document.getElementById('content').innerHTML = '<div class="card">No data</div>'; return; }}

  const w = IS_ADDR ? (item.window_d2d || item.overall_d2d) : (item.window || item.overall);
  const sched = IS_ADDR ? item.scheduled_d2d_min : item.line.scheduled_min;
  const gb = IS_ADDR ? item.ghost_summary : (item.ghost_buses.window.planned >= 5 ? item.ghost_buses.window : item.ghost_buses.overall);
  const trips = item.trips || [];

  const hrs = []; for(let h=6;h<=21;h++) hrs.push(h);
  const pts = hrs.map((h,i) => {{
    const vals = trips.filter(t => t.h === h).map(t => t.dur);
    return {{ h, i, m: vals.length ? mean(vals) : null, n: vals.length }};
  }});
  const yMax = Math.max(45, ...pts.filter(p=>p.m).map(p=>p.m + 5));
  const W=1060, H=250, pad={{l:46,r:20,t:20,b:34}};
  const xP = i => pad.l + (i/(hrs.length-1))*(W-pad.l-pad.r);
  const yP = v => pad.t + ((yMax - v)/yMax)*(H-pad.t-pad.b);
  const poly = pts.filter(p=>p.m!==null).map(p=>`${{xP(p.i).toFixed(1)}},${{yP(p.m).toFixed(1)}}`).join(' ');
  let svg = `<div style="direction:ltr"><svg viewBox="0 0 ${{W}} ${{H}}">`;
  for(let y=10;y<yMax;y+=10){{
    svg += `<line x1="${{pad.l}}" y1="${{yP(y)}}" x2="${{W-pad.r}}" y2="${{yP(y)}}" stroke="#2a374b" stroke-dasharray="3,4"/>`;
    svg += `<text x="${{pad.l-6}}" y="${{yP(y)+4}}" text-anchor="end" font-size="11" fill="#94a3b8">${{y}}m</text>`;
  }}
  svg += `<line x1="${{pad.l}}" y1="${{yP(sched)}}" x2="${{W-pad.r}}" y2="${{yP(sched)}}" stroke="#22c55e" stroke-width="2" stroke-dasharray="6,4"/>`;
  svg += `<polyline fill="none" stroke="#38bdf8" stroke-width="3" points="${{poly}}"/>`;
  pts.forEach(p => {{
    svg += `<text x="${{xP(p.i)}}" y="${{H-10}}" text-anchor="middle" font-size="11" fill="#94a3b8">${{String(p.h).padStart(2,'0')}}:00</text>`;
    if(p.m!==null) svg += `<circle cx="${{xP(p.i)}}" cy="${{yP(p.m)}}" r="4.5" fill="#38bdf8"/>`;
  }});
  svg += `</svg></div>`;

  const walkKpi = IS_ADDR ? `<div class="kpi"><div class="muted">${{LANG==='he'?'הליכה כוללת':'Total Walk'}}</div><div class="v" style="color:var(--purple)">${{item.total_walk_min}} ${{LANG==='he'?'דק׳':'min'}}</div></div>` : '';

  document.getElementById('content').innerHTML = `
    <div class="kpis">
      <div class="kpi"><div class="muted">${{IS_ADDR ? (LANG==='he'?'ממוצע מדלת לדלת':'Door-to-Door Mean') : (LANG==='he'?'ממוצע':'Mean')}}</div><div class="v">${{w ? w.mean : '—'}} ${{LANG==='he'?'דק׳':'min'}}</div></div>
      <div class="kpi"><div class="muted">${{LANG==='he'?'אחוזון 90 (בטוח)':'P90 Safe Budget'}}</div><div class="v" style="color:var(--accent2)">${{w ? w.p90 : '—'}} ${{LANG==='he'?'דק׳':'min'}}</div></div>
      ${{walkKpi}}
      <div class="kpi"><div class="muted">${{LANG==='he'?'ציון אמינות':'Reliability'}}</div><div class="v" style="color:var(--green)">${{item.reliability.grade}} (${{item.reliability.score ?? '—'}})</div></div>
      <div class="kpi"><div class="muted">${{LANG==='he'?'אוטובוסי רפאים':'Ghost Buses'}}</div><div class="v" style="color:var(--red)">${{gb && gb.ghost_rate_pct !== null ? gb.ghost_rate_pct + '%' : '—'}}</div></div>
      <div class="kpi"><div class="muted">${{LANG==='he'?'לו״ז רשמי':'Scheduled'}}</div><div class="v" style="color:var(--muted)">${{sched}} ${{LANG==='he'?'דק׳':'min'}}</div></div>
    </div>
    <div class="card"><h2>${{LANG==='he'?'פרופיל שעתי מול לו״ז':'Hourly Profile vs. Schedule'}}</h2>${{svg}}</div>
    <div class="card">
      <h2>${{LANG==='he'?'נסיעות מדודות':'Measured Trips'}} (${{trips.length}})</h2>
      <div style="max-height:360px;overflow:auto">
        <table>
          <thead><tr><th>Date</th><th>Day</th><th>Start</th><th>End</th><th>${{IS_ADDR?'Door-to-Door':'Duration'}}</th></tr></thead>
          <tbody>${{trips.slice(0,200).map(t=>`<tr><td>${{t.d}}</td><td>${{t.w}}</td><td>${{t.o}}</td><td>${{t.a}}</td><td><b>${{t.dur}} min</b></td></tr>`).join('')}}</tbody>
        </table>
      </div>
    </div>
  `;
}}
render();
</script>
</body>
</html>"""
