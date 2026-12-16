# 🌾 CBOT Grain & Oilseed Complex Dashboard

![Status](https://img.shields.io/badge/status-active-brightgreen)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-lightgrey)
![Dashboard](https://img.shields.io/badge/dashboard-GitHub%20Pages-informational)
![Data](https://img.shields.io/badge/data-Investing.com-orange)

A daily-updatable tracker for the **soybean board crush margin** and the wider **CBOT grain & oilseed complex** (Soybeans, Soybean Oil, Soybean Meal, Corn, Wheat) — built to mirror how a commodity trading desk monitors processing economics and inter-commodity relative value.

**[🔴 Live interactive dashboard →](https://claude.ai/artifact/9PECdU1hE5ELDJiPUGbCuj)** *(or serve `/docs` via GitHub Pages — see below)*

> Built as a CV / portfolio project for commodity trading roles (soybean complex, pricing & risk support), inspired by Bunge's Amsterdam & Rotterdam oilseed processing business.

---

## What it does

1. **Soybean board crush margin** — the gross margin a crusher earns converting beans into oil + meal, computed from CBOT ZS / ZL / ZM daily settlements.
2. **Indexed multi-commodity price chart** — ZS, ZL, ZM, ZC, ZW rebased to 100 so very differently priced/denominated contracts can be compared on one chart.
3. **Corn / Wheat spread** and **Soy / Corn ratio** — two relative-value signals trading desks watch for substitution and planting-intention reads.

| Metric (as of 15-Dec-2026) | Value |
|---|---|
| Latest crush margin | **$1.11 / bu** |
| Window average crush margin | $1.69 / bu |
| Window range | $1.11 – $1.95 / bu |
| Corn / Wheat spread | 118.75 ¢/bu |
| Soy / Corn ratio | 2.80 |

*(22 trading sessions, 16-Nov-2026 → 15-Dec-2026; soybean price history independently extends back to 24-Sep-2026 — see `data/soybean_zs.csv`.)*

### Methodology validation
Walsh Trading's market commentary (via Investing.com, 15-Dec-2026) put the March board crush at **~$1.20/bu** that session. This model's nearby-contract calculation for the same date returns **$1.11/bu** — in the same range, confirming the formula and unit conversions are correctly applied.

---

## Dashboard preview

![Crush margin chart](docs/assets/crush_margin.png)
![Indexed prices chart](docs/assets/indexed_prices.png)
![Corn/Wheat spread chart](docs/assets/corn_wheat_spread.png)

*(Static charts above are regenerated from `data/*.csv` on every run; the live version in `docs/index.html` is interactive — hover for exact values.)*

---

## The crush margin formula

A standard 60 lb bushel of soybeans yields ~11 lb of oil and ~44 lb (0.022 short ton) of meal:

```
crush_margin ($/bu) = [ ZL (¢/lb) × 11 ]  +  [ ZM ($/short ton) × 0.022 × 100 ]  −  ZS (¢/bu)
                        ─────────────────      ──────────────────────────────────    ────────
                           oil value                      meal value                soybean cost
                                            ÷ 100 to convert cents → dollars
```

See [`src/crush_calc.py`](src/crush_calc.py) for the implementation — plain Python, no hidden constants, every input traceable to a source row in `/data`.

---

## Repo structure

```
.
├── data/                     # Daily OHLC CSVs per contract — the only hand-maintained input
│   ├── soybean_zs.csv        # ZS  US Soybeans      (cents/bu)
│   ├── soybean_oil_zl.csv    # ZL  US Soybean Oil    (cents/lb)
│   ├── soybean_meal_zm.csv   # ZM  US Soybean Meal   ($/short ton)
│   ├── corn_zc.csv           # ZC  US Corn           (cents/bu)
│   └── wheat_zw.csv          # ZW  US Wheat          (cents/bu)
├── src/
│   ├── data_loader.py        # Loads/validates the CSVs into typed Bar objects
│   ├── crush_calc.py         # Crush margin, corn/wheat spread, soy/corn ratio
│   ├── build_dashboard.py    # Generates docs/index.html (Plotly, GitHub Pages–ready)
│   └── make_readme_charts.py # Generates the static PNGs embedded above (matplotlib)
├── docs/
│   ├── index.html            # Self-contained interactive dashboard (served by GitHub Pages)
│   └── assets/*.png          # Static chart images for this README
├── .github/workflows/
│   └── daily-update.yml      # Scheduled job: re-fetch data, rebuild dashboard, commit, redeploy
├── requirements.txt
└── README.md
```

---

## Running it locally

```bash
pip install -r requirements.txt

# Recompute the crush margin / spreads and print a quick summary
python3 src/crush_calc.py

# Rebuild the interactive dashboard (docs/index.html)
python3 src/build_dashboard.py

# Regenerate the static README charts (docs/assets/*.png)
python3 src/make_readme_charts.py
```

Then enable **Settings → Pages → Deploy from a branch → `/docs`** on the GitHub repo to serve the dashboard at `https://<user>.github.io/<repo>/`.

## Keeping it current

Each trading day, append that day's **Date, Close, Open, High, Low** to the relevant CSV in `/data` (newest row last) — from the contract's Investing.com historical-data page:

- [ZS — US Soybeans](https://www.investing.com/commodities/us-soybeans-historical-data)
- [ZL — US Soybean Oil](https://www.investing.com/commodities/us-soybean-oil-historical-data)
- [ZM — US Soybean Meal](https://www.investing.com/commodities/us-soybean-meal-historical-data)
- [ZC — US Corn](https://www.investing.com/commodities/us-corn-historical-data)
- [ZW — US Wheat](https://www.investing.com/commodities/us-wheat-historical-data)

Every downstream calculation, chart and dashboard tile reads straight from these CSVs — nothing is hardcoded, so re-running the two build scripts is the only step needed after an update. `.github/workflows/daily-update.yml` sketches how this becomes a fully unattended daily job (scrape → commit → redeploy Pages) once a scraping step is wired in.

---

## Why this project

Built while applying for Bunge's *Junior Commodity Trader — Amsterdam & Rotterdam* role. Bunge's Amsterdam/Rotterdam hub processes soybeans into oil and meal for European food, feed and biofuel demand — crush margin is the single number that tells a trader whether it's economic to buy beans and run the plant versus sell or hold inventory, and the corn/wheat and soy/corn relationships inform origination and substitution decisions across the wider complex. This directly mirrors the JD's call for "supporting pricing and risk management across multiple products" with "intermediate Excel or programming skills."

A companion pair of Excel workbooks (`.xlsx`, formula-driven, no hardcoded results) covering the same two models is available on request / in the portfolio alongside this repo.

## License

MIT — see [`LICENSE`](LICENSE). Data is sourced from Investing.com for personal/educational use; see their [terms](https://www.investing.com/about-us/terms-and-conditions) before redistributing.
