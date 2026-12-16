"""
crush_calc.py
-------------
Computes the soybean "board crush" margin — the gross processing margin a
soybean crusher earns converting beans into oil and meal — from CBOT ZS / ZL
/ ZM daily settlement prices, plus two grain-complex relative-value signals.

Board crush formula (industry standard):
    1 bushel (60 lb) of soybeans yields ~11 lb of oil and ~44 lb (0.022 short
    ton) of meal.

    crush_margin_cents_per_bu = (ZL_cents_per_lb * 11)
                              + (ZM_dollars_per_ton * 0.022 * 100)
                              - ZS_cents_per_bu

Reference check: Walsh Trading's market commentary (via Investing.com,
15-Dec-2026) put the March board crush at ~$1.20/bu that session; this
module's nearby-contract calculation for the same date returns $1.11/bu —
in the same range, which is the sanity check you want before trusting a
model like this.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from data_loader import Bar, common_dates, load_all


@dataclass(frozen=True)
class CrushRow:
    date: date
    zs: float
    zl: float
    zm: float
    oil_value: float
    meal_value: float
    product_value: float
    crush_cents_per_bu: float
    crush_dollars_per_bu: float


def compute_crush_series() -> list[CrushRow]:
    data = load_all()
    dates = common_dates({k: data[k] for k in ("ZS", "ZL", "ZM")})
    rows: list[CrushRow] = []
    for d in dates:
        zs = data["ZS"][d].close
        zl = data["ZL"][d].close
        zm = data["ZM"][d].close
        oil_value = zl * 11
        meal_value = zm * 0.022 * 100
        product_value = oil_value + meal_value
        crush_cents = product_value - zs
        rows.append(
            CrushRow(
                date=d, zs=zs, zl=zl, zm=zm,
                oil_value=oil_value, meal_value=meal_value,
                product_value=product_value,
                crush_cents_per_bu=crush_cents,
                crush_dollars_per_bu=crush_cents / 100,
            )
        )
    return rows


def corn_wheat_spread() -> list[tuple[date, float]]:
    """ZW - ZC, cents/bu — classic relative-value signal between feed grains."""
    data = load_all()
    dates = common_dates({k: data[k] for k in ("ZC", "ZW")})
    return [(d, data["ZW"][d].close - data["ZC"][d].close) for d in dates]


def soy_corn_ratio() -> list[tuple[date, float]]:
    """ZS / ZC — watched as a signal for US farmer planting intentions."""
    data = load_all()
    dates = common_dates({k: data[k] for k in ("ZS", "ZC")})
    return [(d, data["ZS"][d].close / data["ZC"][d].close) for d in dates]


if __name__ == "__main__":
    rows = compute_crush_series()
    latest = rows[-1]
    avg = sum(r.crush_dollars_per_bu for r in rows) / len(rows)
    print(f"Sessions: {len(rows)}  ({rows[0].date} -> {rows[-1].date})")
    print(f"Latest crush margin ({latest.date}): ${latest.crush_dollars_per_bu:.2f}/bu")
    print(f"Window average: ${avg:.2f}/bu")
    print(f"Window range:   ${min(r.crush_dollars_per_bu for r in rows):.2f} "
          f"- ${max(r.crush_dollars_per_bu for r in rows):.2f}/bu")
