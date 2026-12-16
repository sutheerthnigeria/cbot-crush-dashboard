"""
make_readme_charts.py
----------------------
Generates static PNG charts (matplotlib) for embedding in README.md, since
GitHub renders README images but not live JS. The interactive version of
these same charts lives in docs/index.html (GitHub Pages dashboard).

Run: python3 src/make_readme_charts.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from crush_calc import compute_crush_series, corn_wheat_spread
from data_loader import load_all

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "docs" / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

DARK_BG = "#0d1117"
PANEL = "#161b22"
TEXT = "#e6edf3"
GRID = "#30363d"
GREEN = "#3fb950"
BLUE = "#58a6ff"
ORANGE = "#d29922"
PINK = "#f778ba"
RED = "#f85149"

plt.rcParams.update({
    "figure.facecolor": DARK_BG, "axes.facecolor": PANEL,
    "axes.edgecolor": GRID, "axes.labelcolor": TEXT,
    "text.color": TEXT, "xtick.color": TEXT, "ytick.color": TEXT,
    "grid.color": GRID, "font.size": 10, "font.family": "DejaVu Sans",
})


def style_ax(ax):
    ax.grid(True, alpha=0.5, linewidth=0.6)
    for spine in ax.spines.values():
        spine.set_color(GRID)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d-%b"))
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(maxticks=8))


def chart_crush_margin():
    rows = compute_crush_series()
    dates = [r.date for r in rows]
    vals = [r.crush_dollars_per_bu for r in rows]
    fig, ax = plt.subplots(figsize=(9, 4), dpi=150)
    ax.plot(dates, vals, color=GREEN, linewidth=2)
    ax.fill_between(dates, vals, min(vals) - 0.05, color=GREEN, alpha=0.1)
    ax.set_ylabel("$ / bu")
    ax.set_title("Soybean Board Crush Margin — Daily", loc="left", fontsize=12, fontweight="bold")
    style_ax(ax)
    fig.tight_layout()
    fig.savefig(ASSETS / "crush_margin.png", facecolor=DARK_BG)
    plt.close(fig)


def chart_indexed_prices():
    data = load_all()
    common = sorted(set.intersection(*[set(data[k]) for k in ("ZS", "ZL", "ZM", "ZC", "ZW")]))
    base = {k: data[k][common[0]].close for k in ("ZS", "ZL", "ZM", "ZC", "ZW")}
    colors = {"ZS": BLUE, "ZL": ORANGE, "ZM": PINK, "ZC": GREEN, "ZW": RED}
    labels = {"ZS": "Soybeans", "ZL": "Soybean Oil", "ZM": "Soybean Meal", "ZC": "Corn", "ZW": "Wheat"}
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=150)
    for k in ("ZS", "ZL", "ZM", "ZC", "ZW"):
        series = [data[k][d].close / base[k] * 100 for d in common]
        ax.plot(common, series, label=labels[k], color=colors[k], linewidth=1.8)
    ax.set_ylabel("Index (start = 100)")
    ax.set_title("Indexed Futures Prices — Soy Complex, Corn & Wheat", loc="left", fontsize=12, fontweight="bold")
    style_ax(ax)
    ax.legend(loc="upper left", facecolor=PANEL, edgecolor=GRID, framealpha=0.9, fontsize=9, ncol=3)
    fig.tight_layout()
    fig.savefig(ASSETS / "indexed_prices.png", facecolor=DARK_BG)
    plt.close(fig)


def chart_corn_wheat_spread():
    spread = corn_wheat_spread()
    dates = [d for d, _ in spread]
    vals = [v for _, v in spread]
    fig, ax = plt.subplots(figsize=(9, 3.6), dpi=150)
    ax.plot(dates, vals, color=ORANGE, linewidth=2)
    ax.axhline(0, color=GRID, linewidth=1)
    ax.set_ylabel("cents / bu")
    ax.set_title("Corn / Wheat Spread (ZW − ZC)", loc="left", fontsize=12, fontweight="bold")
    style_ax(ax)
    fig.tight_layout()
    fig.savefig(ASSETS / "corn_wheat_spread.png", facecolor=DARK_BG)
    plt.close(fig)


if __name__ == "__main__":
    chart_crush_margin()
    chart_indexed_prices()
    chart_corn_wheat_spread()
    print("Charts written to", ASSETS)
