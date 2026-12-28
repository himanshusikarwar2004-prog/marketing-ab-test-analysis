"""Generate self-contained dark-mode Chart.js Marketing A/B dashboard at docs/index.html."""
import json
from pathlib import Path

ROOT = Path(__file__).parent
data = json.loads((ROOT / "outputs" / "dashboard_data.json").read_text(encoding="utf-8"))
m = data["metrics"]
(ROOT / "docs").mkdir(exist_ok=True)

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Marketing A/B Test — Interactive Experiment Scorecard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
<style>
  :root {{ --bg:#0f172a; --card:#1e293b; --border:#334155; --text:#f8fafc; --muted:#94a3b8; --teal:#14b8a6; --purple:#a78bfa; --blue:#38bdf8; --amber:#f59e0b; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:Inter,system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--text); padding:24px; }}
  .container {{ max-width:1280px; margin:0 auto; }}
  header {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:20px; border-bottom:1px solid var(--border); padding-bottom:16px; }}
  h1 {{ margin:0; font-size:1.5rem; }}
  .sub {{ color:var(--muted); font-size:0.88rem; margin-top:4px; }}
  .repo-link {{ color:var(--blue); text-decoration:none; font-size:0.88rem; border:1px solid var(--border); padding:7px 14px; border-radius:8px; background:var(--card); }}
  .verdict {{ background:rgba(20,184,166,.12); border:1px solid rgba(20,184,166,.45); border-radius:10px; padding:12px 16px; margin-bottom:18px; font-size:0.92rem; color:#99f6e4; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; margin-bottom:18px; }}
  .kpi {{ background:var(--card); border:1px solid var(--border); border-top:3px solid var(--blue); border-radius:10px; padding:16px; }}
  .kpi.teal {{ border-top-color:var(--teal); }} .kpi.purple {{ border-top-color:var(--purple); }} .kpi.amber {{ border-top-color:var(--amber); }}
  .kpi .lbl {{ font-size:0.74rem; color:var(--muted); text-transform:uppercase; font-weight:700; }}
  .kpi .val {{ font-size:1.65rem; font-weight:800; margin-top:6px; }}
  .kpi .note {{ color:var(--muted); font-size:0.78rem; margin-top:4px; }}
  .controls {{ display:flex; gap:10px; align-items:center; margin-bottom:16px; flex-wrap:wrap; }}
  button {{ background:var(--card); color:var(--text); border:1px solid var(--border); padding:8px 14px; border-radius:8px; cursor:pointer; font-size:0.85rem; font-weight:600; }}
  button.active {{ background:#0f766e; border-color:#14b8a6; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(360px,1fr)); gap:16px; margin-bottom:18px; }}
  .panel {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:16px; }}
  .panel h3 {{ margin:0 0 12px; font-size:0.98rem; color:#e2e8f0; }}
  .chart-wrap {{ position:relative; height:270px; }}
  .caveat {{ background:rgba(245,158,11,.1); border:1px solid rgba(245,158,11,.4); border-radius:10px; padding:14px 16px; font-size:0.86rem; color:#fde68a; line-height:1.5; }}
  footer {{ color:var(--muted); font-size:0.78rem; text-align:center; margin-top:20px; }}
</style>
</head>
<body>
<div class="container">
  <header>
    <div>
      <h1>Marketing A/B Test — Experiment Decision Scorecard</h1>
      <div class="sub">Real Kaggle Dataset (n = {m['hygiene']['clean_users']:,} users) &bull; 96% Ad / 4% PSA Holdout &bull; Two-Proportion Z-Test</div>
    </div>
    <a class="repo-link" href="https://github.com/himanshusikarwar2004-prog/marketing-ab-test-analysis" target="_blank">View GitHub Repo &rarr;</a>
  </header>

  <div class="verdict"><strong>RECOMMENDATION: CONTINUE / LAUNCH</strong> — Ads beat the PSA holdout by <strong>+{m['conversion']['abs_lift_pp']:.2f} pp (+{m['conversion']['rel_lift_pct']:.1f}% relative lift)</strong>, 95% CI [{m['conversion']['ci_95_low_pp']:.3f}, {m['conversion']['ci_95_high_pp']:.3f}] pp, z = {m['tests']['z_stat']}, p = {m['tests']['z_p_value']:.2e}.</div>

  <div class="kpis">
    <div class="kpi"><div class="lbl">Treatment (Ad) Rate</div><div class="val">{m['conversion']['rate_ad_pct']:.2f}%</div><div class="note">{m['conversion']['x_ad']:,} / {m['group_balance']['n_ad']:,} users (96%)</div></div>
    <div class="kpi amber"><div class="lbl">Control (PSA) Rate</div><div class="val">{m['conversion']['rate_psa_pct']:.2f}%</div><div class="note">{m['conversion']['x_psa']:,} / {m['group_balance']['n_psa']:,} users (4%)</div></div>
    <div class="kpi teal"><div class="lbl">Incremental / 100k Users</div><div class="val">+{m['conversion']['incremental_per_100k']:,}</div><div class="note">Cohen's h = {m['tests']['cohens_h']}</div></div>
    <div class="kpi purple"><div class="lbl">96/4 Holdout Balance</div><div class="val">PASS</div><div class="note">p = {m['group_balance']['vs_96_4_p']} (vs 50/50 fails)</div></div>
  </div>

  <div class="controls">
    <span style="color:var(--muted);font-size:0.84rem;font-weight:600;">Chart View:</span>
    <button id="bRate" class="active" onclick="setMode('rate')">Conversion Rates (Ad vs PSA)</button>
    <button id="bLift" onclick="setMode('lift')">Incremental Lift (pp)</button>
  </div>

  <div class="grid">
    <div class="panel"><h3>Day of Week Performance</h3><div class="chart-wrap"><canvas id="cDay"></canvas></div></div>
    <div class="panel"><h3>Hour of Day Performance (0–23)</h3><div class="chart-wrap"><canvas id="cHour"></canvas></div></div>
  </div>

  <div class="panel" style="margin-bottom:18px;">
    <h3>Total Ads Shown vs Conversion Rate (%) — Selection Bias Diagnostic</h3>
    <div class="chart-wrap"><canvas id="cBucket"></canvas></div>
  </div>

  <div class="caveat">
    <strong>Analytical Caveats (Senior-Level Diagnostics):</strong><br/>
    1. <strong>96/4 Holdout Design:</strong> Naive 50/50 SRM fails (&chi;&sup2; = {m['group_balance']['vs_50_50_chi2']:,.0f}); verified against the documented 96/4 holdout (p = {m['group_balance']['vs_96_4_p']}).<br/>
    2. <strong>Selection Bias in Ad Volume:</strong> Even the <em>PSA control</em> group rises from 0.40% (1–10 ads) to 15.50% (201+ ads) — high-volume users are inherently more active. Always validate frequency caps via a randomized experiment.
  </div>
  <footer>Built by Himanshu Sikarwar &bull; Data Analyst Portfolio &bull; Source: Real Kaggle Marketing A/B Dataset</footer>
</div>

<script>
const D = {json.dumps(data)};
let mode = 'rate', charts = {{}};
const make = (id, cfg) => {{ if(charts[id]) charts[id].destroy(); charts[id] = new Chart(document.getElementById(id), cfg); }};

function setMode(m) {{
  mode = m;
  bRate.classList.toggle('active', m==='rate');
  bLift.classList.toggle('active', m==='lift');
  render();
}}

function render() {{
  if (mode === 'rate') {{
    make('cDay', {{
      type:'bar',
      data:{{ labels:D.days.map(x=>x.slice(0,3)), datasets:[
        {{ label:'Control (PSA)', data:D.day_psa, backgroundColor:'#64748b' }},
        {{ label:'Treatment (Ad)', data:D.day_ad, backgroundColor:'#14b8a6' }}
      ]}},
      options:{{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#e2e8f0' }} }} }},
        scales:{{ x:{{ ticks:{{ color:'#cbd5e1' }} }}, y:{{ beginAtZero:true, ticks:{{ color:'#cbd5e1', callback:v=>v+'%' }}, grid:{{ color:'rgba(51,65,85,.35)' }} }} }} }}
    }});
    make('cHour', {{
      type:'line',
      data:{{ labels:D.hours, datasets:[
        {{ label:'Control (PSA)', data:D.hour_psa, borderColor:'#94a3b8', borderDash:[5,4], pointRadius:2 }},
        {{ label:'Treatment (Ad)', data:D.hour_ad, borderColor:'#38bdf8', backgroundColor:'rgba(56,189,248,.14)', fill:true, pointRadius:2.5 }}
      ]}},
      options:{{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#e2e8f0' }} }} }},
        scales:{{ x:{{ ticks:{{ color:'#cbd5e1' }} }}, y:{{ beginAtZero:true, ticks:{{ color:'#cbd5e1', callback:v=>v+'%' }}, grid:{{ color:'rgba(51,65,85,.35)' }} }} }} }}
    }});
  }} else {{
    const dLift = D.day_ad.map((v,i)=>+(v-D.day_psa[i]).toFixed(2));
    const hLift = D.hour_ad.map((v,i)=>+(v-D.hour_psa[i]).toFixed(2));
    make('cDay', {{
      type:'bar',
      data:{{ labels:D.days.map(x=>x.slice(0,3)), datasets:[{{ label:'Lift (pp)', data:dLift, backgroundColor:'#34d399' }}] }},
      options:{{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#e2e8f0' }} }} }},
        scales:{{ x:{{ ticks:{{ color:'#cbd5e1' }} }}, y:{{ beginAtZero:true, ticks:{{ color:'#cbd5e1', callback:v=>'+'+v+' pp' }}, grid:{{ color:'rgba(51,65,85,.35)' }} }} }} }}
    }});
    make('cHour', {{
      type:'line',
      data:{{ labels:D.hours, datasets:[{{ label:'Lift (pp)', data:hLift, borderColor:'#a78bfa', backgroundColor:'rgba(167,139,250,.18)', fill:true, pointRadius:3 }}] }},
      options:{{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#e2e8f0' }} }} }},
        scales:{{ x:{{ ticks:{{ color:'#cbd5e1' }} }}, y:{{ ticks:{{ color:'#cbd5e1', callback:v=>v+' pp' }}, grid:{{ color:'rgba(51,65,85,.35)' }} }} }} }}
    }});
  }}
  make('cBucket', {{
    type:'line',
    data:{{ labels:D.buckets, datasets:[
      {{ label:'Control (PSA)', data:D.bucket_psa, borderColor:'#94a3b8', borderDash:[5,4], pointRadius:5 }},
      {{ label:'Treatment (Ad)', data:D.bucket_ad, borderColor:'#14b8a6', backgroundColor:'rgba(20,184,166,.16)', fill:true, pointRadius:5 }}
    ]}},
    options:{{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#e2e8f0' }} }} }},
      scales:{{ x:{{ ticks:{{ color:'#cbd5e1' }} }}, y:{{ beginAtZero:true, ticks:{{ color:'#cbd5e1', callback:v=>v+'%' }}, grid:{{ color:'rgba(51,65,85,.35)' }} }} }} }}
  }});
}}
render();
</script>
</body>
</html>
"""
(ROOT / "docs" / "index.html").write_text(html, encoding="utf-8")
print("Wrote docs/index.html for Marketing A/B Test")
