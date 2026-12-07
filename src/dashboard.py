"""Stage 4 - the dashboard.

Builds:
  dashboard/used_car_dashboard.html  - self-contained, offline, two tabs,
                                       brand + fuel filters, KPI cards
  images/dashboard_page1.png         - 1600x900 matplotlib render of page 1
  images/dashboard_page2.png         - 1600x900 matplotlib render of page 2

Run directly:  python src/dashboard.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from plotly.offline import get_plotlyjs  # noqa: E402

from clean import CLEAN_CSV, PROCESSED_DIR, ROOT  # noqa: E402

DASH_DIR = ROOT / "dashboard"
IMAGES = ROOT / "images"
HTML_PATH = DASH_DIR / "used_car_dashboard.html"
SUMMARY_JSON = PROCESSED_DIR / "eda_summary.json"

NAVY = "#1f4e79"
BLUE = "#2e75b6"
LIGHT = "#5b9bd5"
PALE = "#c9d9ea"
ORANGE = "#c55a11"
INK = "#1f2933"
MUTED = "#5f6b7a"


# --------------------------------------------------------------------------
# data preparation
# --------------------------------------------------------------------------
def load_clean() -> pd.DataFrame:
    if not CLEAN_CSV.exists():
        raise FileNotFoundError("Run src/clean.py first - cars_clean.csv is missing.")
    return pd.read_csv(CLEAN_CSV)


def listings_payload(df: pd.DataFrame) -> list[dict]:
    """Compact per-listing records used by the JS to aggregate on the fly."""
    return [
        {
            "b": r.brand,
            "f": r.fuel,
            "t": r.transmission,
            "o": r.owner,
            "st": r.seller_type,
            "p": round(float(r.price_lakh), 3),
            "a": int(r.car_age),
            "k": int(r.km_driven),
            "e": int(r.engine_cc),
            "pw": round(float(r.max_power_bhp), 1),
            "m": round(float(r.mileage_kmpl), 2),
            "ag": r.age_group,
            "sg": r.price_segment,
        }
        for r in df.itertuples(index=False)
    ]


# --------------------------------------------------------------------------
# HTML dashboard
# --------------------------------------------------------------------------
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Used Car Market Dashboard - India</title>
<script>__PLOTLY_JS__</script>
<style>
  :root { --navy:#1f4e79; --blue:#2e75b6; --orange:#c55a11; --ink:#1f2933;
          --muted:#5f6b7a; --line:#dbe3ec; --bg:#f5f7fa; }
  * { box-sizing: border-box; }
  body { margin:0; background:var(--bg); color:var(--ink);
         font-family: "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
  header { background:linear-gradient(100deg,#173a5e 0%,#2e75b6 100%);
           color:#fff; padding:22px 32px 18px; }
  header h1 { margin:0; font-size:24px; letter-spacing:.2px; font-weight:600; }
  header p { margin:6px 0 0; font-size:13px; opacity:.85; }
  .wrap { padding:18px 32px 40px; max-width:1600px; margin:0 auto; }
  .bar { display:flex; flex-wrap:wrap; gap:18px; align-items:flex-end;
         background:#fff; border:1px solid var(--line); border-radius:10px;
         padding:14px 18px; margin-bottom:16px; }
  .field { display:flex; flex-direction:column; gap:5px; }
  .field label { font-size:11px; text-transform:uppercase; letter-spacing:.6px;
                 color:var(--muted); font-weight:600; }
  select { padding:8px 12px; border:1px solid var(--line); border-radius:6px;
           font-size:13px; background:#fff; color:var(--ink); min-width:180px; }
  button { padding:9px 16px; border:0; border-radius:6px; background:var(--blue);
           color:#fff; font-size:13px; font-weight:600; cursor:pointer; }
  button.ghost { background:#eef2f7; color:var(--navy); }
  button:hover { filter:brightness(1.07); }
  .tabs { display:flex; gap:6px; margin-bottom:16px; }
  .tab { padding:11px 22px; background:#e6ecf4; color:var(--navy); cursor:pointer;
         border-radius:8px 8px 0 0; font-size:14px; font-weight:600; }
  .tab.active { background:#fff; box-shadow:0 -2px 6px rgba(0,0,0,.05);
                border-top:3px solid var(--blue); }
  .page { display:none; }
  .page.active { display:block; }
  .kpis { display:grid; grid-template-columns:repeat(4,1fr); gap:16px;
          margin-bottom:16px; }
  .kpi { background:#fff; border:1px solid var(--line); border-left:4px solid var(--blue);
         border-radius:10px; padding:16px 18px; }
  .kpi .lab { font-size:11px; text-transform:uppercase; letter-spacing:.7px;
              color:var(--muted); font-weight:600; }
  .kpi .val { font-size:30px; font-weight:700; color:var(--navy); margin-top:6px;
              line-height:1.1; }
  .kpi .sub { font-size:12px; color:var(--muted); margin-top:5px; }
  .grid2 { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
  .card { background:#fff; border:1px solid var(--line); border-radius:10px;
          padding:8px 10px 4px; }
  .card h3 { margin:8px 6px 0; font-size:14px; color:var(--navy); font-weight:600; }
  .chart { width:100%; height:330px; }
  footer { margin-top:22px; font-size:12px; color:var(--muted); }
  @media (max-width:900px) { .kpis { grid-template-columns:1fr 1fr; }
                             .grid2 { grid-template-columns:1fr; } }
</style>
</head>
<body>
<header>
  <h1>Used Car Market Dashboard &mdash; India</h1>
  <p id="subtitle"></p>
</header>
<div class="wrap">

  <div class="bar">
    <div class="field">
      <label for="brand">Brand</label>
      <select id="brand"><option value="all">All brands</option></select>
    </div>
    <div class="field">
      <label for="fuel">Fuel type</label>
      <select id="fuel"><option value="all">All fuel types</option></select>
    </div>
    <button id="reset" class="ghost">Reset filters</button>
    <div class="field" style="margin-left:auto">
      <label>&nbsp;</label>
      <span id="filternote" style="font-size:13px;color:var(--muted)"></span>
    </div>
  </div>

  <div class="tabs">
    <div class="tab active" data-page="p1">Page 1 &middot; Market overview</div>
    <div class="tab" data-page="p2">Page 2 &middot; Depreciation &amp; drivers</div>
  </div>

  <section class="page active" id="p1">
    <div class="kpis">
      <div class="kpi"><div class="lab">Total listings</div>
        <div class="val" id="k1a">&ndash;</div>
        <div class="sub">cars in the filtered view</div></div>
      <div class="kpi"><div class="lab">Average price</div>
        <div class="val" id="k1b">&ndash;</div>
        <div class="sub">mean selling price, lakh INR</div></div>
      <div class="kpi"><div class="lab">Average car age</div>
        <div class="val" id="k1c">&ndash;</div>
        <div class="sub">years, vs dataset max year 2020</div></div>
      <div class="kpi"><div class="lab">Automatic share</div>
        <div class="val" id="k1d">&ndash;</div>
        <div class="sub">share of automatic listings</div></div>
    </div>
    <div class="grid2">
      <div class="card"><h3>Price distribution (log scale)</h3>
        <div class="chart" id="c_price"></div></div>
      <div class="card"><h3>Price spread by fuel type (log scale)</h3>
        <div class="chart" id="c_fuel_box"></div></div>
      <div class="card"><h3>Top 10 brands by listing volume</h3>
        <div class="chart" id="c_brands"></div></div>
      <div class="card"><h3>Transmission mix</h3>
        <div class="chart" id="c_trans"></div></div>
    </div>
  </section>

  <section class="page" id="p2">
    <div class="kpis">
      <div class="kpi"><div class="lab">Median price</div>
        <div class="val" id="k2a">&ndash;</div>
        <div class="sub">lakh INR</div></div>
      <div class="kpi"><div class="lab">Average km driven</div>
        <div class="val" id="k2b">&ndash;</div>
        <div class="sub">odometer reading</div></div>
      <div class="kpi"><div class="lab">Luxury share</div>
        <div class="val" id="k2c">&ndash;</div>
        <div class="sub">listings priced 20 lakh and above</div></div>
      <div class="kpi"><div class="lab">First-owner share</div>
        <div class="val" id="k2d">&ndash;</div>
        <div class="sub">single-owner listings</div></div>
    </div>
    <div class="grid2">
      <div class="card"><h3>Depreciation curve &mdash; average price by car age</h3>
        <div class="chart" id="c_dep"></div></div>
      <div class="card"><h3>Listings and average price by age group</h3>
        <div class="chart" id="c_agegrp"></div></div>
      <div class="card"><h3>Price segment mix</h3>
        <div class="chart" id="c_segment"></div></div>
      <div class="card"><h3>Correlation of numeric features</h3>
        <div class="chart" id="c_corr"></div></div>
    </div>
  </section>

  <footer id="footer"></footer>
</div>

<script>
const DATA = __DATA__;
const META = __META__;

const fmtInt = n => n.toLocaleString('en-IN');
const fmtLakh = v => v.toFixed(2) + ' L';
const LAYOUT = (extra) => Object.assign({
  margin:{l:56,r:18,t:8,b:44}, paper_bgcolor:'#fff', plot_bgcolor:'#fff',
  font:{family:'Segoe UI, Roboto, Helvetica, Arial, sans-serif', size:11,
        color:'#1f2933'},
  hoverlabel:{bgcolor:'#fff'}
}, extra || {});
const CONFIG = {displayModeBar:false, responsive:true};

function filtered() {
  const b = document.getElementById('brand').value;
  const f = document.getElementById('fuel').value;
  return DATA.filter(d => (b === 'all' || d.b === b) && (f === 'all' || d.f === f));
}

function mean(arr) { return arr.length ? arr.reduce((a,c)=>a+c,0)/arr.length : 0; }
function median(arr) {
  if (!arr.length) return 0;
  const s = [...arr].sort((x,y)=>x-y), m = Math.floor(s.length/2);
  return s.length % 2 ? s[m] : (s[m-1]+s[m])/2;
}
function pearson(xs, ys) {
  const n = xs.length;
  if (n < 3) return 0;
  const mx = mean(xs), my = mean(ys);
  let num=0, dx=0, dy=0;
  for (let i=0;i<n;i++){ const a=xs[i]-mx, b=ys[i]-my; num+=a*b; dx+=a*a; dy+=b*b; }
  return dx && dy ? num/Math.sqrt(dx*dy) : 0;
}

const BINS = [0.2,0.5,0.75,1,1.5,2,3,4,5,7,10,15,20,30,50,100,250];

function priceHistogram(rows) {
  const counts = new Array(BINS.length-1).fill(0);
  rows.forEach(d => {
    for (let i=0;i<BINS.length-1;i++){
      if (d.p >= BINS[i] && (d.p < BINS[i+1] || i === BINS.length-2)) { counts[i]++; break; }
    }
  });
  const xs = BINS.slice(0,-1).map((b,i)=> Math.sqrt(b*BINS[i+1]));
  const labels = BINS.slice(0,-1).map((b,i)=> b + '-' + BINS[i+1]);
  return {xs, counts, labels};
}

function render() {
  const rows = filtered();
  const n = rows.length;
  const prices = rows.map(d=>d.p);
  document.getElementById('filternote').textContent =
    fmtInt(n) + ' of ' + fmtInt(DATA.length) + ' listings in view';

  // ---- page 1 KPIs
  document.getElementById('k1a').textContent = fmtInt(n);
  document.getElementById('k1b').textContent = n ? fmtLakh(mean(prices)) : '—';
  document.getElementById('k1c').textContent =
    n ? mean(rows.map(d=>d.a)).toFixed(1) + ' yrs' : '—';
  const auto = rows.filter(d=>d.t === 'Automatic').length;
  document.getElementById('k1d').textContent =
    n ? (100*auto/n).toFixed(1) + '%' : '—';

  // ---- page 2 KPIs
  document.getElementById('k2a').textContent = n ? fmtLakh(median(prices)) : '—';
  document.getElementById('k2b').textContent =
    n ? fmtInt(Math.round(mean(rows.map(d=>d.k)))) + ' km' : '—';
  const lux = rows.filter(d=>d.sg === 'Luxury').length;
  document.getElementById('k2c').textContent = n ? (100*lux/n).toFixed(2) + '%' : '—';
  const first = rows.filter(d=>d.o === 'First Owner').length;
  document.getElementById('k2d').textContent = n ? (100*first/n).toFixed(1) + '%' : '—';

  // ---- price distribution
  const hist = priceHistogram(rows);
  Plotly.react('c_price', [{
    type:'bar', x:hist.xs, y:hist.counts,
    marker:{color:'#2e75b6', line:{width:0}},
    customdata:hist.labels,
    hovertemplate:'%{customdata} lakh<br>%{y} listings<extra></extra>'
  }], LAYOUT({
    xaxis:{type:'log', title:'Selling price (lakh INR, log scale)',
           tickvals:[0.5,1,2,3,5,10,20,50,100],
           ticktext:['0.5','1','2','3','5','10','20','50','100'],
           gridcolor:'#eceff3'},
    yaxis:{title:'Listings', gridcolor:'#eceff3'},
    bargap:0.06,
    shapes:[{type:'line', x0:median(prices), x1:median(prices), y0:0, y1:1,
             yref:'paper', line:{color:'#c55a11', width:1.6, dash:'dash'}}],
    annotations:[{x:median(prices), y:1, yref:'paper', yanchor:'bottom',
                  text:'median ' + median(prices).toFixed(2) + ' L',
                  showarrow:false, font:{color:'#c55a11', size:11}}]
  }), CONFIG);

  // ---- fuel box
  const fuels = [...new Set(DATA.map(d=>d.f))]
      .sort((a,b)=>DATA.filter(d=>d.f===b).length - DATA.filter(d=>d.f===a).length);
  const fuelTraces = fuels.map(f => ({
    type:'box', name:f, y:rows.filter(d=>d.f===f).map(d=>d.p),
    boxpoints:false, marker:{color:'#5b9bd5'}, line:{width:1.2, color:'#1f4e79'},
    fillcolor:'#c9d9ea', hovertemplate:'%{y:.2f} L<extra>'+f+'</extra>'
  }));
  Plotly.react('c_fuel_box', fuelTraces, LAYOUT({
    yaxis:{type:'log', title:'Price (lakh INR, log scale)',
           tickvals:[0.5,1,2,5,10,20,50,100],
           ticktext:['0.5','1','2','5','10','20','50','100'],
           gridcolor:'#eceff3'},
    xaxis:{title:''}, showlegend:false
  }), CONFIG);

  // ---- top brands
  const byBrand = {};
  rows.forEach(d => { (byBrand[d.b] = byBrand[d.b] || []).push(d.p); });
  const brandRows = Object.entries(byBrand)
    .map(([b,ps]) => ({b, n:ps.length, avg:mean(ps)}))
    .sort((x,y)=>y.n-x.n).slice(0,10).reverse();
  Plotly.react('c_brands', [{
    type:'bar', orientation:'h',
    y:brandRows.map(d=>d.b), x:brandRows.map(d=>d.n),
    marker:{color:'#5b9bd5'},
    text:brandRows.map(d=>fmtInt(d.n) + '  (' + d.avg.toFixed(2) + ' L)'),
    textposition:'outside', textfont:{size:10},
    hovertemplate:'%{y}<br>%{x} listings<extra></extra>'
  }], LAYOUT({
    xaxis:{title:'Listings', gridcolor:'#eceff3'},
    yaxis:{title:'', automargin:true},
    margin:{l:96,r:96,t:8,b:44}
  }), CONFIG);

  // ---- transmission donut
  const trans = {};
  rows.forEach(d => { trans[d.t] = (trans[d.t]||0)+1; });
  const tKeys = Object.keys(trans);
  Plotly.react('c_trans', [{
    type:'pie', hole:0.55,
    labels:tKeys, values:tKeys.map(k=>trans[k]),
    marker:{colors:['#1f4e79','#5b9bd5','#c9d9ea']},
    textinfo:'label+percent', textfont:{size:11},
    hovertemplate:'%{label}<br>%{value} listings (%{percent})<extra></extra>'
  }], LAYOUT({margin:{l:10,r:10,t:10,b:10}, showlegend:false}), CONFIG);

  // ---- depreciation curve
  const byAge = {};
  rows.forEach(d => { (byAge[d.a] = byAge[d.a] || []).push(d.p); });
  const ageKeys = Object.keys(byAge).map(Number).sort((a,b)=>a-b)
      .filter(a => byAge[a].length >= 10 && a <= 20);
  Plotly.react('c_dep', [
    {type:'bar', x:ageKeys, y:ageKeys.map(a=>byAge[a].length), name:'Listings',
     marker:{color:'#e3ebf4'}, yaxis:'y2',
     hovertemplate:'%{x} yrs<br>%{y} listings<extra></extra>'},
    {type:'scatter', mode:'lines+markers', x:ageKeys,
     y:ageKeys.map(a=>mean(byAge[a])), name:'Average price',
     line:{color:'#1f4e79', width:2.6}, marker:{size:6, color:'#c55a11'},
     hovertemplate:'%{x} yrs<br>%{y:.2f} lakh<extra></extra>'}
  ], LAYOUT({
    xaxis:{title:'Car age (years)', gridcolor:'#eceff3'},
    yaxis:{title:'Average price (lakh INR)', gridcolor:'#eceff3'},
    yaxis2:{title:'Listings', overlaying:'y', side:'right', showgrid:false},
    legend:{orientation:'h', y:1.12, x:0},
    margin:{l:56,r:56,t:30,b:44}
  }), CONFIG);

  // ---- age groups
  const ageOrder = ['0-3','4-6','7-10','10+'];
  const agAvg = ageOrder.map(g => mean(rows.filter(d=>d.ag===g).map(d=>d.p)));
  const agN = ageOrder.map(g => rows.filter(d=>d.ag===g).length);
  Plotly.react('c_agegrp', [
    {type:'bar', x:ageOrder, y:agAvg, name:'Average price',
     marker:{color:'#2e75b6'},
     text:agAvg.map(v=>v.toFixed(2)+' L'), textposition:'outside',
     hovertemplate:'%{x} years<br>average %{y:.2f} lakh<extra></extra>'},
    {type:'scatter', mode:'markers+text', x:ageOrder, y:agAvg,
     name:'Listings', yaxis:'y2', marker:{size:2, opacity:0},
     text:agN.map(v=>fmtInt(v)+' cars'), textposition:'bottom center',
     textfont:{size:10, color:'#5f6b7a'}, hoverinfo:'skip'}
  ], LAYOUT({
    xaxis:{title:'Age group (years)'},
    yaxis:{title:'Average price (lakh INR)', gridcolor:'#eceff3'},
    yaxis2:{overlaying:'y', side:'right', showgrid:false, visible:false, range:[0,1]},
    showlegend:false, margin:{l:56,r:20,t:24,b:44}
  }), CONFIG);

  // ---- segments
  const segOrder = ['Budget','Mid','Premium','Luxury'];
  const segN = segOrder.map(s => rows.filter(d=>d.sg===s).length);
  Plotly.react('c_segment', [{
    type:'pie', hole:0.5, labels:segOrder, values:segN,
    marker:{colors:['#c9d9ea','#5b9bd5','#2e75b6','#1f4e79']},
    textinfo:'label+percent',
    hovertemplate:'%{label}: %{value} listings<extra></extra>'
  }], LAYOUT({margin:{l:10,r:10,t:10,b:10}}), CONFIG);

  // ---- correlation heatmap
  const fields = [
    ['p','Price'],['a','Car age'],['k','KM driven'],['e','Engine cc'],
    ['pw','Max power'],['m','Mileage']
  ];
  const z = [], text = [];
  fields.forEach(([ka]) => {
    const rowZ = [], rowT = [];
    fields.forEach(([, ]) => {});
    fields.forEach(([kb]) => {
      const v = pearson(rows.map(d=>d[ka]), rows.map(d=>d[kb]));
      rowZ.push(Number(v.toFixed(2)));
      rowT.push(v.toFixed(2));
    });
    z.push(rowZ); text.push(rowT);
  });
  Plotly.react('c_corr', [{
    type:'heatmap', z:z, x:fields.map(f=>f[1]), y:fields.map(f=>f[1]),
    text:text, texttemplate:'%{text}', textfont:{size:10},
    colorscale:[[0,'#dbe6f2'],[0.5,'#ffffff'],[1,'#1f4e79']],
    zmin:-1, zmax:1, showscale:true, colorbar:{thickness:10, len:0.8},
    hovertemplate:'%{y} vs %{x}<br>r = %{z}<extra></extra>'
  }], LAYOUT({margin:{l:80,r:20,t:10,b:56},
               xaxis:{tickangle:-20}, yaxis:{autorange:'reversed'}}), CONFIG);
}

function fillSelect(id, values, allLabel) {
  const sel = document.getElementById(id);
  values.forEach(v => {
    const o = document.createElement('option');
    o.value = v; o.textContent = v; sel.appendChild(o);
  });
  if (allLabel) sel.options[0].textContent = allLabel;
}

function init() {
  const brands = [...new Set(DATA.map(d=>d.b))].sort();
  const fuels = [...new Set(DATA.map(d=>d.f))].sort();
  fillSelect('brand', brands, 'All brands (' + brands.length + ')');
  fillSelect('fuel', fuels, 'All fuel types');
  document.getElementById('brand').addEventListener('change', render);
  document.getElementById('fuel').addEventListener('change', render);
  document.getElementById('reset').addEventListener('click', () => {
    document.getElementById('brand').value = 'all';
    document.getElementById('fuel').value = 'all';
    render();
  });
  document.querySelectorAll('.tab').forEach(t => {
    t.addEventListener('click', () => {
      document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));
      document.querySelectorAll('.page').forEach(x=>x.classList.remove('active'));
      t.classList.add('active');
      document.getElementById(t.dataset.page).classList.add('active');
      render();
    });
  });
  document.getElementById('subtitle').textContent =
    fmtInt(META.rows) + ' clean listings · ' + META.brands + ' brands · model years ' +
    META.min_year + '–' + META.max_year + ' · CarDekho used-car dataset · prices in lakh INR';
  document.getElementById('footer').textContent =
    'Source: CarDekho "Car details v3" dataset (Kaggle: nehalbirla/vehicle-dataset-from-cardekho). ' +
    'Cleaned by src/clean.py: ' + fmtInt(META.raw_rows) + ' raw rows → ' +
    fmtInt(META.rows) + ' rows. Hover any mark for exact values.';
  render();
}
document.addEventListener('DOMContentLoaded', init);
</script>
</body>
</html>
"""


def build_html(df: pd.DataFrame, summary: dict) -> None:
    DASH_DIR.mkdir(parents=True, exist_ok=True)
    payload = listings_payload(df)
    meta = {
        "rows": int(len(df)),
        "raw_rows": int(summary.get("raw_rows", 8128)),
        "brands": int(df["brand"].nunique()),
        "min_year": int(df["year"].min()),
        "max_year": int(df["year"].max()),
    }
    html = (
        HTML_TEMPLATE.replace("__PLOTLY_JS__", get_plotlyjs())
        .replace("__DATA__", json.dumps(payload, separators=(",", ":")))
        .replace("__META__", json.dumps(meta))
    )
    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"html dashboard : {HTML_PATH.relative_to(ROOT)} "
          f"({HTML_PATH.stat().st_size / 1e6:.1f} MB, offline)")


# --------------------------------------------------------------------------
# 1600x900 matplotlib renders of the two dashboard pages
# --------------------------------------------------------------------------
def _kpi_card(fig, x, y, w, h, label, value, sub) -> None:
    fig.patches.append(
        FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012",
                       transform=fig.transFigure, facecolor="white",
                       edgecolor="#dbe3ec", linewidth=1.0, zorder=1)
    )
    fig.patches.append(
        FancyBboxPatch((x, y), 0.004, h, boxstyle="square,pad=0",
                       transform=fig.transFigure, facecolor=BLUE,
                       edgecolor="none", zorder=2)
    )
    fig.text(x + 0.014, y + h - 0.022, label.upper(), fontsize=9.5, color=MUTED,
             weight="bold", zorder=3)
    fig.text(x + 0.014, y + h - 0.068, value, fontsize=25, color=NAVY,
             weight="bold", zorder=3)
    fig.text(x + 0.014, y + 0.014, sub, fontsize=8.5, color=MUTED, zorder=3)


def _header(fig, title: str, subtitle: str, page_label: str) -> None:
    band = plt.Rectangle((0, 0.925), 1, 0.075, transform=fig.transFigure,
                         facecolor=NAVY, edgecolor="none", zorder=0)
    fig.patches.append(band)
    fig.patches.append(plt.Rectangle((0, 0.925), 1, 0.008,
                                     transform=fig.transFigure,
                                     facecolor=BLUE, edgecolor="none", zorder=1))
    fig.text(0.022, 0.962, title, fontsize=19, color="white", weight="bold")
    fig.text(0.022, 0.937, subtitle, fontsize=9.5, color="#cfe0f1")
    fig.text(0.978, 0.955, page_label, fontsize=10, color="white", ha="right")


def _card(fig, rect, title):
    ax = fig.add_axes(rect)
    ax.set_title(title, fontsize=11.5, color=NAVY, weight="bold", pad=8,
                 loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_facecolor("white")
    return ax


def render_pages(df: pd.DataFrame, summary: dict) -> None:
    IMAGES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.size": 9, "axes.grid": True, "grid.alpha": 0.22,
        "grid.linestyle": "--", "grid.color": "#9aa5b1",
        "axes.edgecolor": "#c7d0da", "axes.labelcolor": INK,
        "xtick.color": MUTED, "ytick.color": MUTED,
    })

    # ------------------------------------------------------------------ page 1
    fig = plt.figure(figsize=(16, 9), dpi=100)
    fig.patch.set_facecolor("#f5f7fa")
    _header(fig, "Used Car Market Dashboard — India",
            f"{len(df):,} clean listings · {df['brand'].nunique()} brands · "
            f"model years {df['year'].min()}–{df['year'].max()} · prices in lakh INR",
            "Page 1 · Market overview")

    kpis = [
        ("Total listings", f"{len(df):,}", "cars in the cleaned dataset"),
        ("Average price", f"{summary['avg_price_lakh']:.2f} L",
         f"median {summary['median_price_lakh']:.2f} lakh"),
        ("Average car age", f"{summary['avg_car_age']:.1f} yrs",
         "vs dataset max year 2020"),
        ("Automatic share", f"{summary['automatic_share']:.1f}%",
         f"avg {summary['automatic_avg_price']:.2f} L vs "
         f"{summary['manual_avg_price']:.2f} L manual"),
    ]
    for i, (lab, val, sub) in enumerate(kpis):
        _kpi_card(fig, 0.022 + i * 0.2425, 0.795, 0.2315, 0.105, lab, val, sub)

    # price distribution
    ax = _card(fig, [0.055, 0.465, 0.40, 0.285], "Price distribution (log scale)")
    bins = [0.2, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 7, 10, 15, 20, 30, 50, 100, 250]
    ax.hist(df["price_lakh"], bins=bins, color=BLUE, edgecolor="white")
    ax.set_xscale("log")
    ax.set_xticks([0.5, 1, 2, 3, 5, 10, 20, 50, 100])
    ax.set_xticklabels(["0.5", "1", "2", "3", "5", "10", "20", "50", "100"])
    ax.axvline(summary["median_price_lakh"], color=ORANGE, ls="--", lw=1.6,
               label=f"Median {summary['median_price_lakh']:.2f} L")
    ax.legend(loc="upper left", frameon=False, fontsize=8.5)
    ax.set_xlabel("Selling price (lakh INR, log scale)")
    ax.set_ylabel("Listings")

    # fuel box
    ax = _card(fig, [0.545, 0.465, 0.43, 0.285],
               "Price spread by fuel type (log scale)")
    order = df["fuel"].value_counts().index.tolist()
    box = ax.boxplot([df.loc[df["fuel"] == f, "price_lakh"] for f in order],
                     tick_labels=order, patch_artist=True, widths=0.5,
                     showfliers=False,
                     medianprops=dict(color=NAVY, linewidth=1.6))
    for patch in box["boxes"]:
        patch.set_facecolor(PALE)
        patch.set_edgecolor(NAVY)
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.set_ylabel("Price (lakh INR, log scale)")
    ax.set_xlabel("Fuel type")
    for i, f in enumerate(order, start=1):
        ax.annotate(f"n={int((df['fuel'] == f).sum()):,}",
                    xy=(i, 0.03), xycoords=("data", "axes fraction"),
                    ha="center", fontsize=8, color=MUTED)

    # top brands
    ax = _card(fig, [0.075, 0.075, 0.40, 0.30],
               "Top 10 brands by listing volume")
    top = (df["brand"].value_counts().head(10)).sort_values()
    bars = ax.barh(top.index, top.values, color=LIGHT, edgecolor="white")
    for bar, b in zip(bars, top.index):
        avg = df.loc[df["brand"] == b, "price_lakh"].mean()
        ax.text(bar.get_width() + 18, bar.get_y() + bar.get_height() / 2,
                f"{int(bar.get_width()):,} ({avg:.2f} L)", va="center",
                fontsize=8, color=INK)
    ax.set_xlabel("Listings")
    ax.set_xlim(0, top.max() * 1.30)

    # transmission donut
    ax = _card(fig, [0.565, 0.075, 0.20, 0.30], "Transmission mix")
    trans = df["transmission"].value_counts()
    ax.pie(trans.values, labels=trans.index, autopct="%1.1f%%",
           colors=[NAVY, LIGHT, PALE], startangle=90,
           wedgeprops=dict(width=0.42, edgecolor="white"),
           textprops=dict(fontsize=9))
    ax.grid(False)

    # segment mix (right corner of page 1)
    ax = _card(fig, [0.80, 0.075, 0.175, 0.30], "Price segment mix")
    seg = df["price_segment"].value_counts().reindex(
        ["Budget", "Mid", "Premium", "Luxury"])
    ax.barh(seg.index[::-1], seg.values[::-1], color=[NAVY, BLUE, LIGHT, PALE],
            edgecolor="white")
    for i, v in enumerate(seg.values[::-1]):
        ax.text(v + 40, i, f"{v:,} ({100*v/len(df):.1f}%)", va="center",
                fontsize=8)
    ax.set_xlim(0, seg.max() * 1.45)
    ax.set_xlabel("Listings")

    fig.savefig(IMAGES / "dashboard_page1.png", dpi=100,
                facecolor=fig.get_facecolor())
    plt.close(fig)

    # ------------------------------------------------------------------ page 2
    fig = plt.figure(figsize=(16, 9), dpi=100)
    fig.patch.set_facecolor("#f5f7fa")
    _header(fig, "Used Car Market Dashboard — India",
            f"{len(df):,} clean listings · model years {df['year'].min()}–"
            f"{df['year'].max()} · prices in lakh INR",
            "Page 2 · Depreciation & drivers")

    by_age = (df.groupby("car_age")
              .agg(n=("price_lakh", "size"), avg=("price_lakh", "mean"))
              .reset_index())
    by_age = by_age[(by_age["n"] >= 10) & (by_age["car_age"] <= 20)]
    kpis = [
        ("Median price", f"{summary['median_price_lakh']:.2f} L",
         "50th percentile, lakh INR"),
        ("Average km driven", f"{summary['avg_km_driven']:,}",
         "odometer reading"),
        ("Luxury share", f"{summary['luxury_share']:.2f}%",
         "listings priced 20 lakh and above"),
        ("First-owner share", f"{summary['first_owner_share']:.1f}%",
         "single-owner listings"),
    ]
    for i, (lab, val, sub) in enumerate(kpis):
        _kpi_card(fig, 0.022 + i * 0.2425, 0.795, 0.2315, 0.105, lab, val, sub)

    # depreciation
    ax = _card(fig, [0.055, 0.465, 0.40, 0.285],
               "Depreciation curve — average price by car age")
    ax2 = ax.twinx()
    ax2.bar(by_age["car_age"], by_age["n"], color="#e3ebf4", width=0.7)
    ax2.set_ylabel("Listings", color=MUTED)
    ax2.grid(False)
    ax2.spines[["top"]].set_visible(False)
    ax.plot(by_age["car_age"], by_age["avg"], color=NAVY, marker="o",
            markersize=5, linewidth=2.2, zorder=5)
    ax.set_zorder(ax2.get_zorder() + 1)
    ax.patch.set_visible(False)
    ax.set_xlabel("Car age (years)")
    ax.set_ylabel("Average price (lakh INR)")
    ax.set_xlim(-0.8, by_age["car_age"].max() + 0.8)

    # age groups
    ax = _card(fig, [0.545, 0.465, 0.43, 0.285],
               "Listings and average price by age group")
    order_g = ["0-3", "4-6", "7-10", "10+"]
    agg = df.groupby("age_group")["price_lakh"].agg(["size", "mean"]).reindex(order_g)
    bars = ax.bar(order_g, agg["mean"], color=BLUE, edgecolor="white", width=0.55)
    for bar, v, n in zip(bars, agg["mean"], agg["size"]):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.18,
                f"{v:.2f} L\nn={n:,}", ha="center", fontsize=8.5, color=INK)
    ax.set_ylabel("Average price (lakh INR)")
    ax.set_xlabel("Age group (years)")
    ax.set_ylim(0, agg["mean"].max() * 1.30)

    # segment donut
    ax = _card(fig, [0.055, 0.075, 0.24, 0.30], "Price segment mix")
    seg = df["price_segment"].value_counts().reindex(
        ["Budget", "Mid", "Premium", "Luxury"])
    ax.pie(seg.values, labels=[f"{s}" for s in seg.index],
           autopct="%1.1f%%", colors=[PALE, LIGHT, BLUE, NAVY], startangle=90,
           wedgeprops=dict(width=0.45, edgecolor="white"),
           textprops=dict(fontsize=9))
    ax.grid(False)

    # correlation heatmap
    ax = _card(fig, [0.36, 0.075, 0.35, 0.30], "Correlation of numeric features")
    cols = ["price_lakh", "car_age", "km_driven", "engine_cc",
            "max_power_bhp", "mileage_kmpl"]
    labels = ["Price", "Car age", "KM driven", "Engine cc", "Max power",
              "Mileage"]
    corr = df[cols].corr().values
    im = ax.imshow(corr, cmap="Blues", vmin=-1, vmax=1)
    ax.set_xticks(range(len(labels)), labels, rotation=28, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f"{corr[i, j]:.2f}", ha="center", va="center",
                    fontsize=8.5,
                    color="white" if abs(corr[i, j]) > 0.55 else INK)
    ax.grid(False)
    fig.colorbar(im, ax=ax, fraction=0.042, pad=0.03)

    # insights panel
    ax = _card(fig, [0.745, 0.075, 0.232, 0.30], "What drives price")
    ax.axis("off")
    ax.grid(False)
    lines = [
        f"Max power  r = {summary['corr_price']['max_power_bhp']:.2f}",
        f"Engine size  r = {summary['corr_price']['engine_cc']:.2f}",
        f"Car age  r = {summary['corr_price']['car_age']:.2f}",
        f"KM driven  r = {summary['corr_price']['km_driven']:.2f}",
        f"Mileage  r = {summary['corr_price']['mileage_kmpl']:.2f}",
        "",
        f"Newest 0-3 yr cars average "
        f"{summary['age_group']['0-3']['avg_price']:.2f} L,",
        f"10+ yr cars average "
        f"{summary['age_group']['10+']['avg_price']:.2f} L "
        f"({100 * summary['age_group']['10+']['avg_price'] / summary['age_group']['0-3']['avg_price']:.0f}% of that).",
        f"Diesel averages {summary['fuel']['Diesel']['avg_price']:.2f} L",
        f"vs petrol {summary['fuel']['Petrol']['avg_price']:.2f} L.",
    ]
    for i, line in enumerate(lines):
        ax.text(0.02, 0.93 - i * 0.088, line, fontsize=9, color=INK,
                transform=ax.transAxes, weight="bold" if i == 0 else "normal")

    fig.savefig(IMAGES / "dashboard_page2.png", dpi=100,
                facecolor=fig.get_facecolor())
    plt.close(fig)
    print("dashboard pages: images/dashboard_page1.png, images/dashboard_page2.png "
          "(1600x900)")


def main() -> None:
    df = load_clean()
    summary = json.loads(SUMMARY_JSON.read_text(encoding="utf-8"))
    summary["raw_rows"] = json.loads(
        (PROCESSED_DIR / "clean_stats.json").read_text(encoding="utf-8"))["raw_rows"]
    build_html(df, summary)
    render_pages(df, summary)


if __name__ == "__main__":
    main()
