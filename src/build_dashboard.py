"""
build_dashboard.py
-------------------
Generates docs/index.html — a self-contained, dark-themed interactive
dashboard (Plotly via CDN, no build step) summarizing the soybean crush
margin, grain-complex futures prices, raw source data, and an illustrative
global soybean trade-flow map. Designed to be served straight from GitHub
Pages (Settings -> Pages -> Deploy from /docs).

Run: python3 src/build_dashboard.py
"""
from __future__ import annotations

import json
from pathlib import Path

from crush_calc import compute_crush_series, corn_wheat_spread, soy_corn_ratio
from data_loader import TICKERS, load_all
from trade_data import COMMODITIES, NOTE as TRADE_NOTE

# CBOT bushel weights vary by grain (soybeans/wheat: 60 lb/bu; corn: 56 lb/bu),
# so each contract needs its own cents(or $)-per-unit -> $/MT factor. Figures
# are the standard trade conversion constants (1 bushel soybeans/wheat =
# 27.2155 kg -> 36.7437 bu/MT; 1 bushel corn = 25.4012 kg -> 39.3684 bu/MT;
# 1 short ton = 0.907185 MT; 1 lb = 0.453592 kg -> 2204.62 lb/MT).
CONVERSIONS = {
    "ZS": "1 bu = 27.22 kg (60 lb)  \u2022  $/MT = cents/bu \u00f7 100 \u00d7 36.7437",
    "ZL": "1 lb = 0.4536 kg  \u2022  $/MT = cents/lb \u00f7 100 \u00d7 2204.62",
    "ZM": "1 short ton = 0.9072 MT  \u2022  $/MT = $/short ton \u00d7 1.1023",
    "ZC": "1 bu = 25.40 kg (56 lb)  \u2022  $/MT = cents/bu \u00f7 100 \u00d7 39.3684",
    "ZW": "1 bu = 27.22 kg (60 lb)  \u2022  $/MT = cents/bu \u00f7 100 \u00d7 36.7437",
}


def _rows_payload(rows):
    """Turn a (iso3, country, mmt, estimated, year) tuple list into dict rows
    plus the straight sum of mmt actually sampled (no EU-bloc expansion —
    every row here is already a single real country pulled from UN Comtrade)."""
    out = []
    sampled_mmt = 0.0
    for iso3, country, mmt, estimated, year in rows:
        sampled_mmt += mmt
        out.append({
            "iso3": iso3, "country": country, "mmt": mmt,
            "estimated": estimated, "year": year,
        })
    return out, sampled_mmt


def _commodity_payload(c):
    exp_rows, exp_sampled = _rows_payload(c["exports"])
    imp_rows, imp_sampled = _rows_payload(c["imports"])
    not_shown = c.get("not_shown", {"exports": [], "imports": []})
    return {
        "label": c["label"],
        "source": c["source"],
        "exports": exp_rows,
        "imports": imp_rows,
        "coverage": {
            "exports_sampled_mmt": round(exp_sampled, 2),
            "imports_sampled_mmt": round(imp_sampled, 2),
            "exports_n": len(exp_rows),
            "imports_n": len(imp_rows),
        },
        "not_shown": {
            "exports": not_shown.get("exports", []),
            "imports": not_shown.get("imports", []),
        },
    }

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

    # --- raw OHLC per contract, newest first, for the Raw Data section ---
    raw = {}
    for ticker, (_, name, unit) in TICKERS.items():
        bars = data[ticker]
        rows = sorted(bars.values(), key=lambda b: b.date, reverse=True)
        raw[ticker] = {
            "name": name, "unit": unit, "conversion": CONVERSIONS[ticker],
            "rows": [
                {"date": b.date.isoformat(), "close": b.close, "open": b.open,
                 "high": b.high, "low": b.low}
                for b in rows
            ],
        }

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
        "raw": raw,
        "trade": {
            "commodities": {key: _commodity_payload(c) for key, c in COMMODITIES.items()},
            "note": TRADE_NOTE,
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
    display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; flex-wrap: wrap;
  }
  header h1 { margin: 0 0 6px; font-size: 22px; font-weight: 600; }
  header p { margin: 0; color: var(--muted); font-size: 14px; }
  .badges { margin-top: 12px; display: flex; gap: 8px; flex-wrap: wrap; }
  .badge {
    font-size: 12px; padding: 3px 10px; border-radius: 12px;
    background: #1f6feb22; color: var(--accent); border: 1px solid #1f6feb55;
  }
  #refreshBtn {
    display: flex; align-items: center; gap: 7px;
    background: var(--panel); color: var(--text); border: 1px solid var(--border);
    border-radius: 8px; padding: 9px 16px; font-size: 13px; cursor: pointer;
    font-family: inherit; white-space: nowrap; height: fit-content;
  }
  #refreshBtn:hover { border-color: var(--accent); color: var(--accent); }
  #refreshBtn.spinning svg { animation: spin 0.7s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }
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

  /* Raw data tabs/table */
  .tabs { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 14px; }
  .tab-btn {
    background: #0d1117; color: var(--muted); border: 1px solid var(--border);
    border-radius: 7px; padding: 6px 14px; font-size: 13px; cursor: pointer; font-family: inherit;
  }
  .tab-btn.active { background: var(--accent); color: #0d1117; border-color: var(--accent); font-weight: 600; }
  .table-wrap { max-height: 360px; overflow-y: auto; border: 1px solid var(--border); border-radius: 8px; }
  table.raw { width: 100%; border-collapse: collapse; font-size: 12.5px; }
  table.raw thead th {
    position: sticky; top: 0; background: #1c222b; color: var(--text);
    text-align: right; padding: 8px 12px; border-bottom: 1px solid var(--border); z-index: 1;
  }
  table.raw thead th:first-child, table.raw td:first-child { text-align: left; }
  table.raw td { text-align: right; padding: 6px 12px; color: var(--text); border-bottom: 1px solid #21262d; }
  table.raw tbody tr:hover { background: #1c222b; }

  /* Trade map toggle */
  .map-toggle { display: flex; gap: 8px; margin-bottom: 12px; }
  .map-toggle button {
    background: #0d1117; color: var(--muted); border: 1px solid var(--border);
    border-radius: 7px; padding: 7px 16px; font-size: 13px; cursor: pointer; font-family: inherit;
  }
  .map-toggle button.active { background: var(--accent); color: #0d1117; border-color: var(--accent); font-weight: 600; }
  .trade-note { font-size: 11.5px; color: var(--muted); margin-top: 10px; line-height: 1.5; }
  .trade-gap { font-size: 11.5px; color: #f0883e; margin-top: 6px; line-height: 1.5; }
  .trade-gap:empty { display: none; }
  .raw-unit { font-size: 11.5px; color: #f0883e; margin: 10px 0 8px; line-height: 1.5; }
  .raw-conv { color: var(--muted); font-family: "SFMono-Regular", Consolas, monospace; }
  .kpi-conv {
    font-size: 11.5px; color: var(--muted); margin: -16px 0 28px; line-height: 1.6;
    font-family: "SFMono-Regular", Consolas, monospace;
  }
</style>
</head>
<body>

<header>
  <div>
    <h1>🌾 CBOT Grain &amp; Oilseed Complex Dashboard</h1>
    <p>Soybean board crush margin, indexed futures prices and inter-commodity spreads — ZS · ZL · ZM · ZC · ZW</p>
    <div class="badges">
      <span class="badge">Data: Yahoo Finance / Stooq (CBOT nearby contracts)</span>
      <span class="badge">Auto-refresh: daily via GitHub Actions</span>
    </div>
  </div>
  <button id="refreshBtn" onclick="refreshDashboard()">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
      <path d="M23 4v6h-6M1 20v-6h6"/>
      <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>
    </svg>
    <span id="refreshLabel">Refresh</span>
  </button>
</header>

<main>
  <div class="kpi-grid" id="kpis"></div>
  <p class="kpi-conv" id="kpiConv"></p>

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

  <div class="panel">
    <h2>🌍 Global Trade Flows (2025 actuals, UN Comtrade)</h2>
    <p class="desc">Country-level exports/imports by commodity, pulled directly from UN Comtrade customs declarations (HS codes, 2025 calendar year, 2024/2023 fallback noted per country) — real per-country figures, Comtrade-only (no USDA blending, including to fill gaps). Hover a country for its volume, sourcing, and vintage year. Color scale: red = lower volume, green = higher volume (scaled within each view). Note: this is historical 2025/2024 trade data, a different vintage from the real-time 2026 futures data in the rest of this dashboard.</p>
    <div class="map-toggle" id="commodityToggle"></div>
    <div class="map-toggle">
      <button id="btnExports" class="active" onclick="showTradeMap(currentCommodity, 'exports')">Exports</button>
      <button id="btnImports" onclick="showTradeMap(currentCommodity, 'imports')">Imports</button>
    </div>
    <div id="tradeMap" style="height:440px;"></div>
    <p class="trade-note" id="tradeNote"></p>
    <p class="trade-gap" id="tradeGap"></p>
  </div>

  <div class="panel">
    <h2>📄 Raw Data</h2>
    <p class="desc">Source daily OHLC futures prices behind every chart above. Newest session first.</p>
    <div class="tabs" id="rawTabs"></div>
    <p class="raw-unit" id="rawUnit"></p>
    <div class="table-wrap"><table class="raw" id="rawTable"></table></div>
  </div>
</main>

<footer>
  Historical prices originally compiled from Investing.com; the daily refresh pulls new sessions from Yahoo Finance (Stooq as fallback) for CBOT ZS / ZL / ZM / ZC / ZW nearby contracts.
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

// Refresh button — bypasses cache and reloads the deployed page
function refreshDashboard() {
  const btn = document.getElementById("refreshBtn");
  const label = document.getElementById("refreshLabel");
  btn.classList.add("spinning");
  label.textContent = "Refreshing…";
  const url = new URL(window.location.href);
  url.searchParams.set("_r", Date.now());
  setTimeout(() => { window.location.href = url.toString(); }, 350);
}

// KPI tiles
const k = DATA.kpi;
// Same $/MT factors as the Raw Data section's conversion lines -- shown here
// too since these four cards sit side by side with three different units
// (cents/bu, cents/lb, $/short ton) and are the first thing anyone sees.
const mtZS = (k.zs / 100 * 36.7437).toFixed(2);
const mtZL = (k.zl / 100 * 2204.62).toFixed(2);
const mtZM = (k.zm * 1.1023).toFixed(2);
const mtZC = (k.zc / 100 * 39.3684).toFixed(2);
const mtZW = (k.zw / 100 * 36.7437).toFixed(2);
const kpis = [
  { label: "Latest Crush Margin", value: `$${k.latest_crush.toFixed(2)}/bu`, sub: `as of ${k.latest_crush_date}` },
  { label: "Window Avg Crush Margin", value: `$${k.avg_crush.toFixed(2)}/bu`, sub: "~1 month window" },
  { label: "Corn / Wheat Spread", value: `${k.latest_cw.toFixed(2)}¢/bu`, sub: "ZW − ZC" },
  { label: "Soy / Corn Ratio", value: k.latest_sc.toFixed(2), sub: "ZS ÷ ZC" },
  { label: "ZS Soybeans", value: `${k.zs.toFixed(2)}¢/bu`, sub: `1 bu = 27.22 kg  •  ≈ $${mtZS}/MT` },
  { label: "ZL Soybean Oil", value: `${k.zl.toFixed(2)}¢/lb`, sub: `1 lb = 0.4536 kg  •  ≈ $${mtZL}/MT` },
  { label: "ZM Soybean Meal", value: `$${k.zm.toFixed(2)}/ton`, sub: `1 ton = 0.9072 MT  •  ≈ $${mtZM}/MT` },
  { label: "ZC Corn / ZW Wheat", value: `${k.zc.toFixed(2)} / ${k.zw.toFixed(2)}`, sub: `1 bu = 25.40 / 27.22 kg  •  ≈ $${mtZC} / $${mtZW} per MT` },
];
document.getElementById("kpis").innerHTML = kpis.map(t => `
  <div class="kpi">
    <div class="label">${t.label}</div>
    <div class="value">${t.value}</div>
    <div class="sub">${t.sub}</div>
  </div>`).join("");
document.getElementById("kpiConv").innerHTML =
  `Weight basis: 1 bu soybeans/wheat = 27.22 kg (60 lb)  •  1 bu corn = 25.40 kg (56 lb)  •  ` +
  `1 lb = 0.4536 kg  •  1 short ton = 0.9072 MT  —  cents/bu, cents/lb and $/short ton above each ` +
  `convert to $/MT using these factors.`;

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

// ---- Global trade flow map ----
const mapLayoutBase = {
  paper_bgcolor: "#161b22",
  font: { color: "#e6edf3", family: "-apple-system, Segoe UI, Helvetica, Arial, sans-serif", size: 12 },
  margin: { l: 0, r: 0, t: 0, b: 0 },
  geo: {
    bgcolor: "#161b22",
    showframe: false,
    showcoastlines: true, coastlinecolor: "#30363d",
    showland: true, landcolor: "#21262d",
    showocean: true, oceancolor: "#0d1117",
    projection: { type: "natural earth" },
  },
};

const commodityOrder = ["ZS", "ZM", "ZL", "ZC", "ZW"];
let currentCommodity = "ZS";

document.getElementById("commodityToggle").innerHTML = commodityOrder.map(k => {
  const c = DATA.trade.commodities[k];
  return `<button id="cmd-${k}" class="${k === currentCommodity ? "active" : ""}" onclick="selectCommodity('${k}')">${c.label}</button>`;
}).join("");

function selectCommodity(key) {
  currentCommodity = key;
  commodityOrder.forEach(k => document.getElementById("cmd-" + k).classList.toggle("active", k === key));
  const activeDir = document.getElementById("btnImports").classList.contains("active") ? "imports" : "exports";
  showTradeMap(key, activeDir);
}

function tradeTrace(commodityKey, kind) {
  const commodity = DATA.trade.commodities[commodityKey];
  const rows = kind === "exports" ? commodity.exports : commodity.imports;
  return [{
    type: "choropleth",
    locationmode: "ISO-3",
    locations: rows.map(r => r.iso3),
    z: rows.map(r => r.mmt),
    text: rows.map(r => `${r.country}${r.estimated ? " (est.)" : ""}<br>${r.mmt.toFixed(2)} MMT (CY ${r.year}, UN Comtrade)`),
    hoverinfo: "text",
    colorscale: "RdYlGn",
    colorbar: { title: "MMT / yr", tickfont: { color: "#e6edf3" }, titlefont: { color: "#e6edf3" } },
    marker: { line: { color: "#0d1117", width: 0.6 } },
  }];
}

function showTradeMap(commodityKey, kind) {
  document.getElementById("btnExports").classList.toggle("active", kind === "exports");
  document.getElementById("btnImports").classList.toggle("active", kind === "imports");
  const commodity = DATA.trade.commodities[commodityKey];
  Plotly.react("tradeMap", tradeTrace(commodityKey, kind), mapLayoutBase, config);
  const cov = commodity.coverage;
  const n = kind === "exports" ? cov.exports_n : cov.imports_n;
  const sampledMmt = kind === "exports" ? cov.exports_sampled_mmt : cov.imports_sampled_mmt;
  document.getElementById("tradeNote").textContent =
    `${commodity.label} ${kind === "exports" ? "exporters" : "importers"} — ${commodity.source}. ` +
    `The ${n} countries shown here account for ${sampledMmt.toFixed(2)} MMT of documented Comtrade ` +
    `trade (a sample, not a verified world total — the free Comtrade API has no single "world total" call). ` + DATA.trade.note;
  const gaps = kind === "exports" ? commodity.not_shown.exports : commodity.not_shown.imports;
  document.getElementById("tradeGap").textContent = gaps && gaps.length
    ? `⚠ Not shown: ${gaps.join(", ")}.`
    : "";
}
showTradeMap(currentCommodity, "exports");

// ---- Raw data tabs ----
const tickerOrder = ["ZS", "ZL", "ZM", "ZC", "ZW"];
function renderRawTable(ticker) {
  tickerOrder.forEach(t => {
    const btn = document.getElementById("tab-" + t);
    if (btn) btn.classList.toggle("active", t === ticker);
  });
  const info = DATA.raw[ticker];
  const table = document.getElementById("rawTable");
  const head = `<thead><tr><th>Date</th><th>Close (${info.unit})</th><th>Open (${info.unit})</th><th>High (${info.unit})</th><th>Low (${info.unit})</th></tr></thead>`;
  const body = "<tbody>" + info.rows.map(r => `
    <tr><td>${r.date}</td><td>${r.close.toFixed(2)}</td><td>${r.open.toFixed(2)}</td><td>${r.high.toFixed(2)}</td><td>${r.low.toFixed(2)}</td></tr>
  `).join("") + "</tbody>";
  table.innerHTML = head + body;
  document.getElementById("rawUnit").innerHTML =
    `⚠ All prices below are in ${info.unit} — not comparable across tabs without converting ` +
    `(each CBOT contract is quoted in its own convention, not a different currency).` +
    `<br><span class="raw-conv">↳ ${info.conversion}</span>`;
}
document.getElementById("rawTabs").innerHTML = tickerOrder.map(t => {
  const info = DATA.raw[t];
  return `<button id="tab-${t}" class="tab-btn" onclick="renderRawTable('${t}')">${t} — ${info.name} (${info.unit})</button>`;
}).join("");
renderRawTable("ZS");
</script>

</body>
</html>
"""

if __name__ == "__main__":
    build()
