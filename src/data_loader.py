"""
data_loader.py
--------------
Loads daily CBOT futures settlement data for the grain & oilseed complex
(Soybeans, Soybean Oil, Soybean Meal, Corn, Wheat) from the CSVs in /data.

Each CSV holds Date, Close, Open, High, Low for one contract, sourced from
Investing.com's historical-data pages for the nearby CBOT contract:

    ZS  https://www.investing.com/commodities/us-soybeans-historical-data
    ZL  https://www.investing.com/commodities/us-soybean-oil-historical-data
    ZM  https://www.investing.com/commodities/us-soybean-meal-historical-data
    ZC  https://www.investing.com/commodities/us-corn-historical-data
    ZW  https://www.investing.com/commodities/us-wheat-historical-data

To extend the dataset, append new rows to the relevant CSV (newest date last)
and re-run the dashboard / notebook — everything downstream recalculates
from the CSVs, nothing is hardcoded.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

TICKERS = {
    "ZS": ("soybean_zs.csv", "US Soybeans", "cents/bu"),
    "ZL": ("soybean_oil_zl.csv", "US Soybean Oil", "cents/lb"),
    "ZM": ("soybean_meal_zm.csv", "US Soybean Meal", "$/short ton"),
    "ZC": ("corn_zc.csv", "US Corn", "cents/bu"),
    "ZW": ("wheat_zw.csv", "US Wheat", "cents/bu"),
}


@dataclass(frozen=True)
class Bar:
    date: date
    close: float
    open: float
    high: float
    low: float


def load_series(ticker: str) -> dict[date, Bar]:
    """Load one contract's daily bars, keyed by date."""
    filename, _, _ = TICKERS[ticker]
    path = DATA_DIR / filename
    out: dict[date, Bar] = {}
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            d = datetime.strptime(row["Date"], "%Y-%m-%d").date()
            out[d] = Bar(
                date=d,
                close=float(row["Close"]),
                open=float(row["Open"]),
                high=float(row["High"]),
                low=float(row["Low"]),
            )
    return out


def load_all() -> dict[str, dict[date, Bar]]:
    """Load all five contracts."""
    return {ticker: load_series(ticker) for ticker in TICKERS}


def common_dates(series: dict[str, dict[date, Bar]]) -> list[date]:
    """Dates present in every supplied series, sorted ascending."""
    sets = [set(s.keys()) for s in series.values()]
    return sorted(set.intersection(*sets)) if sets else []


if __name__ == "__main__":
    data = load_all()
    for ticker, (_, name, unit) in TICKERS.items():
        bars = data[ticker]
        latest = max(bars)
        print(f"{ticker:>3} {name:<18} {len(bars):>3} sessions  "
              f"latest {latest}: {bars[latest].close:.2f} {unit}")
