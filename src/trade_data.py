"""
trade_data.py
-------------
Approximate global soybean trade flows (exports / imports) by country, for
the "Global Soybean Trade Flows" map on the dashboard.

IMPORTANT — unlike the futures price data in /data (real daily settlement
prices scraped from Investing.com), these trade volumes are ILLUSTRATIVE,
rounded, marketing-year estimates compiled from public reporting. They are
meant to show realistic global trade patterns, not serve as a precise,
citable customs dataset. Treat any single figure here as approximate.

Sources consulted (2025/26 marketing year unless noted):
  - USDA FAS / WASDE, Oil Crops Outlook (Jan 2026): global soybean export
    forecast ~187.6-189 million metric tons (MMT); Brazil exports ~112-114
    MMT; US exports ~44.5 MMT in MY2025/26.
  - China General Administration of Customs (GACC) via S&P Global Commodity
    Insights: China imported a record 111.82 MMT of soybeans in calendar
    2025 (+6.5% y/y); Brazil's share of that ~82.33 MMT.
  - European Commission data (via topagrar.com): EU imported ~8.7 MMT of
    soybeans Jul-2025 to mid-Mar-2026 (partial season) — annualized and
    rounded here to the Netherlands as the bloc's dominant entry/trans-
    shipment port (Rotterdam/Amsterdam), not Dutch domestic consumption.
  - UkrAgroConsult / Oil World (via biofuelsdigest.com): Jan-Apr 2026
    cumulative shipments — Brazil 40.24 MMT, US 17.04 MMT, Paraguay 3.94
    MMT, Canada 1.17 MMT — used to sense-check relative country shares.
  - Other importers (Mexico, Egypt, Indonesia, Thailand, Japan, Vietnam)
    are rounded to typical recent annual volumes reported across the above
    sources and general USDA PSD country tables; treat these as rough
    estimates rather than cited point figures.

Figures are in million metric tons (MMT) per marketing year.
"""
from __future__ import annotations

# ISO-3166 alpha-3 codes (Plotly choropleth locationmode="ISO-3")
EXPORTERS = [
    # (iso3, country, volume_mmt)
    ("BRA", "Brazil", 113.0),
    ("USA", "United States", 44.5),
    ("ARG", "Argentina", 7.0),
    ("PRY", "Paraguay", 6.5),
    ("CAN", "Canada", 3.5),
    ("URY", "Uruguay", 2.0),
]

IMPORTERS = [
    ("CHN", "China", 112.0),
    ("NLD", "Netherlands", 8.0),   # EU's dominant entry port (Rotterdam/Amsterdam)
    ("MEX", "Mexico", 6.0),
    ("EGY", "Egypt", 4.0),
    ("JPN", "Japan", 3.0),
    ("IDN", "Indonesia", 3.0),
    ("THA", "Thailand", 2.5),
    ("VNM", "Vietnam", 2.0),
]

NOTE = (
    "Illustrative, rounded marketing-year 2025/26 estimates (million metric tons) "
    "compiled from USDA FAS/WASDE, China GACC and EU Commission reporting. "
    "Not a live trade feed — see src/trade_data.py for sources."
)

if __name__ == "__main__":
    print("Exporters:", EXPORTERS)
    print("Importers:", IMPORTERS)
