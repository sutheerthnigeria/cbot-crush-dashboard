"""
fetch_daily_data.py
--------------------
Pulls new daily CBOT settlement bars for the five tracked contracts and
appends them to the matching CSV in /data, so the "Daily data refresh"
workflow has real new data to rebuild the dashboard from.

This step was a placeholder (commented out) since the repo was first built,
which is why the dashboard's price data was stuck at its initial-commit
date even though the workflow itself ran "successfully" every day.

Primary source: Yahoo Finance's public chart endpoint for the CME/CBOT
continuous front-month contract (no auth required). Falls back to Stooq's
CSV endpoint for any ticker Yahoo fails to return.

A failure on one ticker is logged and skipped rather than aborting the
whole run -- a partial refresh is better than none, and the next day's
run will pick up anything missed (each source returns the last ~10
sessions, not just today, so a short outage self-heals).
"""
from __future__ import annotations

import csv
import sys
import time
import urllib.request
import urllib.error
import json
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# ticker -> (csv filename, Yahoo symbol, Stooq symbol)
SOURCES = {
    "ZS": ("soybean_zs.csv", "ZS=F", "zs.f"),
    "ZL": ("soybean_oil_zl.csv", "ZL=F", "zl.f"),
    "ZM": ("soybean_meal_zm.csv", "ZM=F", "zm.f"),
    "ZC": ("corn_zc.csv", "ZC=F", "zc.f"),
    "ZW": ("wheat_zw.csv", "ZW=F", "zw.f"),
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}


@dataclass(frozen=True)
class Bar:
    d: date
    close: float
    open: float
    high: float
    low: float


def _get(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_yahoo(symbol: str) -> list[Bar]:
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        "?range=10d&interval=1d"
    )
    raw = _get(url)
    payload = json.loads(raw)
    result = payload["chart"]["result"][0]
    timestamps = result["timestamp"]
    quote = result["indicators"]["quote"][0]
    bars = []
    for i, ts in enumerate(timestamps):
        o, h, l, c = (quote[k][i] for k in ("open", "high", "low", "close"))
        if None in (o, h, l, c):
            continue  # in-progress/incomplete session
        # Yahoo's daily bar for these contracts is timestamped at local
        # midnight US/Eastern (confirmed empirically: every timestamp lands
        # on :00:00 after converting to America/New_York), not CBOT's own
        # Chicago time zone -- converting via zoneinfo avoids the off-by-one
        # day a hardcoded UTC offset would introduce, and handles DST.
        d = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(EASTERN).date()
        bars.append(Bar(d=d, close=round(c, 2), open=round(o, 2),
                         high=round(h, 2), low=round(l, 2)))
    return bars


def fetch_stooq(symbol: str) -> list[Bar]:
    url = f"https://stooq.com/q/d/l/?s={symbol}&i=d"
    raw = _get(url).decode("utf-8", errors="replace")
    lines = [ln for ln in raw.splitlines() if ln.strip()]
    if not lines or "Date" not in lines[0]:
        return []
    bars = []
    for row in csv.DictReader(lines):
        try:
            d = datetime.strptime(row["Date"], "%Y-%m-%d").date()
            bars.append(Bar(
                d=d,
                close=round(float(row["Close"]), 2),
                open=round(float(row["Open"]), 2),
                high=round(float(row["High"]), 2),
                low=round(float(row["Low"]), 2),
            ))
        except (KeyError, ValueError):
            continue
    # Stooq returns the full history; only the tail is needed here.
    return sorted(bars, key=lambda b: b.d)[-10:]


def load_existing(path: Path) -> dict[date, Bar]:
    out: dict[date, Bar] = {}
    if not path.exists():
        return out
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            d = datetime.strptime(row["Date"], "%Y-%m-%d").date()
            out[d] = Bar(d=d, close=float(row["Close"]), open=float(row["Open"]),
                         high=float(row["High"]), low=float(row["Low"]))
    return out


def write_series(path: Path, bars: dict[date, Bar]) -> None:
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Date", "Close", "Open", "High", "Low"])
        for d in sorted(bars):
            b = bars[d]
            w.writerow([d.isoformat(), f"{b.close:.2f}", f"{b.open:.2f}",
                        f"{b.high:.2f}", f"{b.low:.2f}"])


def main() -> int:
    any_updated = False
    had_failure = False
    for ticker, (filename, yahoo_sym, stooq_sym) in SOURCES.items():
        path = DATA_DIR / filename
        existing = load_existing(path)
        last_date = max(existing) if existing else None

        new_bars: list[Bar] = []
        source_used = None
        for label, fetch_fn, sym in (("Yahoo", fetch_yahoo, yahoo_sym),
                                      ("Stooq", fetch_stooq, stooq_sym)):
            try:
                new_bars = fetch_fn(sym)
                if new_bars:
                    source_used = label
                    break
            except (urllib.error.URLError, urllib.error.HTTPError,
                    json.JSONDecodeError, KeyError, TimeoutError) as exc:
                print(f"  {ticker}: {label} fetch failed ({exc!r})", file=sys.stderr)
            time.sleep(1)  # be polite between source attempts

        if not new_bars:
            print(f"{ticker}: no data from any source, leaving {filename} as-is")
            had_failure = True
            continue

        added = 0
        for b in new_bars:
            if b.d not in existing:
                existing[b.d] = b
                added += 1

        if added:
            write_series(path, existing)
            any_updated = True
            newest = max(existing)
            print(f"{ticker}: +{added} session(s) via {source_used}, "
                  f"newest now {newest} close={existing[newest].close}")
        else:
            newest = max(existing) if existing else None
            print(f"{ticker}: already current via {source_used} "
                  f"(newest {newest}, matches last {last_date})")

    if not any_updated:
        print("No tickers had new sessions to add.")
    if had_failure:
        print("One or more tickers could not be fetched from any source this run.",
              file=sys.stderr)
    # Never hard-fail the workflow on a data-source hiccup -- a stale CSV for one
    # contract is far less disruptive than blocking the whole daily rebuild/deploy.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
