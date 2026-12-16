"""
build_dashboard.py
-------------------
Generates docs/index.html — a self-contained, dark-themed interactive
dashboard (Plotly via CDN, no build step) summarizing the soybean crush
margin and grain-complex futures prices. Designed to be served straight
from GitHub Pages (Settings -> Pages -> Deploy from /docs).

Run: python3 src/build_dashboard.py
"""
from __future__ import annotations

import json
from pathlib import Path

from crush_calc import compute_crush_series, corn_wheat_spread, soy_corn_ratio
from data_loader import TICKERS, load_all

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"


def build():
    crush_rows = compute_crush_series()
    cw_spread = corn_wheat_spread()
    sc_ratio = soy_corn_ratio()
    data = load_all()

    # --- indexed price series (base = 100 at first common date) ---
    common = sorted(set.intersection(*[set(data[k]) for k in ("ZS", "ZL", "ZM", "ZC", "ZW")]))
    base = {k: data[k][common[0]].close for k in ("ZS", "ZL", "ZM", "ZC", "ZW")}
    indexed = {
        k: [data[k][d].close / base[k] * 100 for d in common]
        for k in ("ZS", "ZL", "ZM", "ZC", "ZW")
    }
    index_dates = [d.isoformat() for d in common]

    crush_dates = [r.date.isoformat() for r in crush_rows]
    crush_vals = [round(r.crush_dollars_per_bu, 4) for r in crush_rows]

    cw_dates = [d.isoformat() for d, _ in cw_spread]
    cw_vals = [round(v, 2) for _, v in cw_spread]

    sc_dates = [d.isoformat() for d, _ in sc_ratio]
    sc_vals = [round(v, 3) for _, v in sc_ratio]

    latest_crush = crush_rows[-1]
    avg_crush = sum(crush_vals) / len(crush_vals)
    latest_cw = cw_spread[-1][1]
    latest_sc = sc_ratio[-1][1]

    zs_latest = data["ZS"][max(data["ZS"])]
    zl_latest = data["ZL"][max(data["ZL"])]
    zm_latest = data["ZM"][max(data["ZM"])]
    zc_latest = data["ZC"][max(data["ZC"])]
    zw_latest = data["ZW"][max(data["ZW"])]

    payload = {
        "crush": {"dates": crush_dates, "values": crush_vals},
        "index": {"dates": index_dates, "series": indexed},
        "cw_spread": {"dates": cw_dates, "values": cw_vals},
        "sc_ratio": {"dates": sc_dates, "values": sc_vals},
        "kpi": {
            "latest_crush": round(latest_crush.crush_dollars_per_bu, 2),
            "latest_crush_date": latest_crush.date.isoformat(),
            "avg_crush": round(avg_crush, 2),
            "latest_cw": round(latest_cw, 2),
            "latest_sc": round(latest_sc, 3),
            "zs": zs_latest.close, "zl": zl_latest.close, "zm": zm_latest.close,
            "zc": zc_latest.close, "zw": zw_latest.close,
        },
    }

    html = HTML_TEMPLATE.replace("__DATA__", json.dumps(payload))
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(html, encoding="utf-8")
    print(f"Wrote {DOCS / 'index.html'} ({len(html):,} bytes)")


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CBOT Grain & Oilseed Dashboard — Crush Spread Tracker</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
  :root {
    --bg: #0d1117; --panel: #161b22; --border: #30363d;
    --text: #e6edf3; --muted: #8b949e; --accent: #58a6ff;
    --green: #3fb950; --red: #f85149; --yellow: #d29922;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  }
  header {
    padding: 28px 32px 20px; border-bottom: 1px solid var(--border);
  }
  header h1 { margin: 0 0 6px; font-size: 22px; font-weight: 600; }
  header p { margin: 0; color: var(--muted); font-size: 14px; }
  .badges { margin-top: 12px; display: flex; gap: 8px; flex-wrap: wrap; }
  .badge {
    font-size: 12px; padding: 3px 10px; border-radius: 12px;
    background: #1f6feb22; color: var(--accent); border: 1px solid #1f6feb55;
  }
  main { padding: 24px 32px 48px; max-width: 1280px; margin: 0 auto; }
  .kpi-grid {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 14px; margin-bottom: 28px;
  }
  .kpi {
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 10px; padding: 16px 18px;
  }
  .kpi .label { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .04em; }
  .kpi .value { font-size: 26px; font-weight: 600; margin-top: 6px; }
  .kpi .sub { font-size: 12px; color: var(--muted); margin-top: 4px; }
  .pos { color: var(--green); } .neg { color: var(--red); }
  .panel {
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 10px; padding: 18px 20px; margin-bottom: 20px;
  }
  .panel h2 { font-size: 15px; margin: 0 0 4px; font-weight: 600; }
  .panel .desc { font-size: 12.5px; color: var(--muted); margin: 0 0 12px; }
  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
  @media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
  footer { padding: 20px 32px 40px; color: var(--muted); font-size: 12px; border-top: 1px solid var(--border); }
  footer a { color: var(--accent); text-decoration: none; }
  code { background: #1f242c; padding: 1px 5px; border-radius: 4px; font-size: 12px; }
</style>
</head>
<body>

<header>
  <h1>🌾 CBOT Grain &amp; Oilseed Complex Dashboard</h1>
  <p>Soybean board crush margin, indexed futures prices and inter-commodity spreads — ZS · ZL · ZM · ZC · ZW</p>
  <div class="badges">
    <span class="badge">Data: Investing.com (CBOT nearby contracts)</span>
    <span class="badge">Auto-refresh ready: GitHub Actions</span>
    <span class="badge">Built for Bunge Jr. Commodity Trader application</span>
  </div>
</header>

<main>
  <div class="kpi-grid" id="kpis"></div>

  <div class="panel">
    <h2>Soybean Board Crush Margin</h2>
    <p class="desc">Crush margin ($/bu) = [ZL × 11] + [ZM × 0.022 × 100] − ZS. Positive and widening = favorable processing economics.</p>
    <div id="crushChart" style="height:360px;"></div>
  </div>

  <div class="panel">
    <h2>Indexed Futures Prices (Base = 100)</h2>
    <p class="desc">All five contracts rebased to 100 at the start of the window so relative moves are comparable despite different units.</p>
    <div id="indexChart" style="height:380px;"></div>
  </div>

  <div class="grid-2">
    <div class="panel">
      <h2>Corn / Wheat Spread</h2>
      <p class="desc">ZW − ZC, cents/bu. A classic feed-grain relative-value signal.</p>
      <div id="cwChart" style="height:300px;"></div>
    </div>
    <div class="panel">
      <h2>Soy / Corn Ratio</h2>
      <p class="desc">ZS ÷ ZC. Watched as a signal for US farmer planting intentions.</p>
      <div id="scChart" style="height:300px;"></div>
    </div>
  </div>
</main>

<footer>
  Data sourced from <a href="https://www.investing.com/commodities/grains" target="_blank">Investing.com</a> historical data pages for CBOT ZS / ZL / ZM / ZC / ZW nearby contracts.
  Methodology and update instructions in <code>README.md</code>. Not investment advice.
</footer>

<script>
const DATA = __DATA__;
const layoutBase = {
  paper_bgcolor: "#161b22", plot_bgcolor: "#161b22",
  font: { color: "#e6edf3", family: "-apple-system, Segoe UI, Helvetica, Arial, sans-serif", size: 12 },
  margin: { l: 55, r: 20, t: 10, b: 40 },
  xaxis: { gridcolor: "#30363d", showgrid: true },
  yaxis: { gridcolor: "#30363d", showgrid: true },
  legend: { orientation: "h", y: 1.12 },
};
const config = { responsive: true, displayModeBar: false };

// KPI tiles
const k = DATA.kpi;
const kpis = [
  { label: "Latest Crush Margin", value: `$${k.latest_crush.toFixed(2)}/bu`, sub: `as of ${k.latest_crush_date}` },
  { label: "Window Avg Crush Margin", value: `$${k.avg_crush.toFixed(2)}/bu`, sub: "~1 month window" },
  { label: "Corn / Wheat Spread", value: `${k.latest_cw.toFixed(2)}¢/bu`, sub: "ZW − ZC" },
  { label: "Soy / Corn Ratio", value: k.latest_sc.toFixed(2), sub: "ZS ÷ ZC" },
  { label: "ZS Soybeans", value: `${k.zs.toFixed(2)}¢/bu`, sub: "nearby contract" },
  { label: "ZL Soybean Oil", value: `${k.zl.toFixed(2)}¢/lb`, sub: "nearby contract" },
  { label: "ZM Soybean Meal", value: `$${k.zm.toFixed(2)}/ton`, sub: "nearby contract" },
  { label: "ZC Corn / ZW Wheat", value: `${k.zc.toFixed(2)} / ${k.zw.toFixed(2)}`, sub: "cents/bu" },
];
document.getElementById("kpis").innerHTML = kpis.map(t => `
  <div class="kpi">
    <div class="label">${t.label}</div>
    <div class="value">${t.value}</div>
    <div class="sub">${t.sub}</div>
  </div>`).join("");

// Crush margin chart
Plotly.newPlot("crushChart", [{
  x: DATA.crush.dates, y: DATA.crush.values, type: "scatter", mode: "lines",
  line: { color: "#3fb950", width: 2.5 }, fill: "tozeroy", fillcolor: "rgba(63,185,80,0.08)",
  name: "Crush Margin ($/bu)",
}], { ...layoutBase, yaxis: { ...layoutBase.yaxis, title: "$ / bu" } }, config);

// Indexed price chart
const colors = { ZS: "#58a6ff", ZL: "#d29922", ZM: "#f778ba", ZC: "#3fb950", ZW: "#f85149" };
const names = { ZS: "Soybeans (ZS)", ZL: "Soybean Oil (ZL)", ZM: "Soybean Meal (ZM)", ZC: "Corn (ZC)", ZW: "Wheat (ZW)" };
const idxTraces = Object.keys(DATA.index.series).map(k2 => ({
  x: DATA.index.dates, y: DATA.index.series[k2], type: "scatter", mode: "lines",
  line: { color: colors[k2], width: 2 }, name: names[k2],
}));
Plotly.newPlot("indexChart", idxTraces, { ...layoutBase, yaxis: { ...layoutBase.yaxis, title: "Index (start = 100)" } }, config);

// Corn/Wheat spread
Plotly.newPlot("cwChart", [{
  x: DATA.cw_spread.dates, y: DATA.cw_spread.values, type: "scatter", mode: "lines",
  line: { color: "#d29922", width: 2.5 }, name: "Corn/Wheat Spread",
}], { ...layoutBase, yaxis: { ...layoutBase.yaxis, title: "cents / bu" } }, config);

// Soy/Corn ratio
Plotly.newPlot("scChart", [{
  x: DATA.sc_ratio.dates, y: DATA.sc_ratio.values, type: "scatter", mode: "lines",
  line: { color: "#f778ba", width: 2.5 }, name: "Soy/Corn Ratio",
}], { ...layoutBase, yaxis: { ...layoutBase.yaxis, title: "ratio" } }, config);
</script>

</body>
</html>
"""

if __name__ == "__main__":
    build()
