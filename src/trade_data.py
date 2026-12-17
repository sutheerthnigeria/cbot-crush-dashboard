"""
trade_data.py
-------------
Country-level export/import volumes (million metric tons, MMT) for the
five CBOT-tracked commodities, pulled live from the UN Comtrade public
"preview" API. 2025 calendar-year figures are used wherever Comtrade
returned a usable record; 2024 (or, for one row, 2023) is used as a
per-row fallback where 2025 had no data, and is flagged with that row's
own `year` field. This is Comtrade-only data — no USDA figures are
blended in anywhere, including for countries Comtrade can't cover (see
"NOT SHOWN" below), per an explicit choice to show real gaps as gaps
rather than patch them with a different source.

SOURCE & METHOD
    API:      https://comtradeapi.un.org/public/v1/preview/C/A/HS
              (classic regime "C", annual frequency "A", HS commodity
              classification — this is UN Comtrade's free, keyless preview
              tier, rate-limited and intermittently throttled).
    URL shape used for every row below:
        https://comtradeapi.un.org/public/v1/preview/C/A/HS
            ?reporterCode=<UN M49 numeric code>
            &period=<2025, 2024, or 2023>
            &partnerCode=0            (0 = "World" — the reporter's total
                                        trade with everyone, not a specific
                                        bilateral partner)
            &cmdCode=<HS4 code>
            &flowCode=<X|M>           (X = exports, M = imports)
    Reporter codes are UN M49 numeric codes (NOT the ISO3-alpha codes used
    elsewhere in this project for the Plotly choropleth).
    HS4 codes used: Wheat=1001, Corn/Maize=1005, Soybeans=1201,
    Soybean meal/oilcake=2304, Soybean oil=1507.
    Units: Comtrade returns netWgt in kilograms; every mmt figure below is
    netWgt / 1e9. USD values (primaryValue) are ignored.

ONE-REPORTER-PER-CALL LIMITATION (free tier)
    There is no "give me every country" or "give me the true world total"
    endpoint (reporterCode=0 returns an empty result set). Each call
    returns at most one reporter's own world-facing total for one
    HS4/flow/year. "total_mmt"/coverage figures below describe only the
    countries actually queried and successfully returned ("sampled"), not
    a percentage of verified world trade.

ESTIMATED / DIRECTLY-REPORTED FLAGS
    Every Comtrade record carries isReported (did the country itself
    submit this figure for this exact year?) and isAggregate. In practice
    every successful pull used for this file came back isReported: false
    — Comtrade is mirroring/estimating the world total from bilateral
    partner data rather than using a reporter-submitted aggregate. That is
    reflected as `estimated=True` on every row (no row here is
    estimated=False) and surfaced in the UI as "(est.)".

YEAR / VINTAGE
    period=2025 was requested first for every row. Where 2025 had no
    usable record (empty result, or netWgt null/0 for a country where a
    zero isn't credible), the row falls back to the previously-confirmed
    2024 figure, or — for Vietnam wheat imports, which has never returned
    a 2024 record either — 2023. Each row's own `year` field says which
    year its figure is actually from.

NOT SHOWN (no usable record for 2025 OR any fallback year, after retrying)
    Wheat exports:   Russia — has not published detailed Comtrade customs
                      data for any recent year (2022 onward); retried at
                      both 2025 and 2024, both empty.
    Wheat imports:   Indonesia, Egypt, Bangladesh, China, Nigeria, Spain —
                      all retried at 2025, all still empty/null/failed.
    Corn imports:    Mexico — returned netWgt=0 at both 2024 and 2025,
                      not a credible figure for the world's largest corn
                      importer; treated as unavailable rather than shown
                      as zero.
    Soybean imports: Egypt — retried at 2025, still unavailable.
    Soybean meal imp:Vietnam — retried at 2025, still empty.
    Soybean oil imp: India — world's largest soybean-oil importer;
                      retried at 2025, still returns a null/unusable
                      record. Most consequential remaining gap on this
                      specific map.

    None of the above are fabricated or back-filled from USDA or any
    other source — they are simply absent from "exports"/"imports"
    below, and are called out explicitly in the dashboard UI under each
    affected map.

NEWLY RECOVERED THIS ROUND (previously "not shown", now have 2025 data)
    Wheat exports: Australia, Kazakhstan, Turkey, Bulgaria (all failed in
    the prior 2024-only pull, all retried successfully at 2025).
    Corn imports: Morocco. Soybean imports: Mexico.
    Soybean meal imports: Indonesia. Soybean oil exports: Argentina — the
    world's #1 soybean-oil exporter, previously the single most
    consequential gap on the whole trade section.

Run `python3 trade_data.py` for a quick per-commodity row-count sanity
check.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Row shape: (iso3, country, mmt, estimated, year)
#   iso3      - ISO 3166-1 alpha-3, for the Plotly choropleth (locationmode
#               "ISO-3"). This is NOT the UN M49 code used to query the API.
#   country   - display name
#   mmt       - million metric tons (netWgt / 1e9), reporter's own total
#               trade with the world (partnerCode=0) for that HS4/flow/year
#   estimated - True if Comtrade's own isReported flag was False for this
#               record (every row currently in this file is True)
#   year      - 2025 unless noted 2024 or 2023 (per-row fallback)
# ---------------------------------------------------------------------------

WHEAT = {
    "label": "Wheat",
    "ticker": "ZW",
    "source": "UN Comtrade (HS 1001), reporter-vs-World, 2025 calendar year "
               "(2024 fallback noted per row) — comtradeapi.un.org public preview API",
    "exports": [
        ("CAN", "Canada", 29.91, True, 2025),
        ("USA", "United States", 25.06, True, 2025),
        ("AUS", "Australia", 24.77, True, 2025),
        ("UKR", "Ukraine", 20.66, True, 2024),
        ("FRA", "France", 14.40, True, 2025),
        ("ARG", "Argentina", 11.15, True, 2025),
        ("KAZ", "Kazakhstan", 8.20, True, 2025),
        ("ROU", "Romania", 8.49, True, 2025),
        ("BGR", "Bulgaria", 5.73, True, 2025),
        ("DEU", "Germany", 5.09, True, 2025),
        ("POL", "Poland", 5.04, True, 2024),
        ("BRA", "Brazil", 2.32, True, 2025),
        ("TUR", "Turkey", 1.34, True, 2025),
        ("UZB", "Uzbekistan", 0.04, True, 2025),
    ],
    "imports": [
        ("DZA", "Algeria", 10.57, True, 2024),
        ("ITA", "Italy", 9.18, True, 2024),
        ("PHL", "Philippines", 6.68, True, 2025),
        ("MAR", "Morocco", 6.49, True, 2025),
        ("VNM", "Vietnam", 4.50, True, 2023),
    ],
    "not_shown": {
        "exports": ["Russia (no Comtrade customs data filed since 2022)"],
        "imports": [
            "Indonesia", "Egypt", "Bangladesh", "China", "Nigeria", "Spain",
            "(all: no usable Comtrade record for 2025 or 2024)",
        ],
    },
}

CORN = {
    "label": "Corn",
    "ticker": "ZC",
    "source": "UN Comtrade (HS 1005), reporter-vs-World, 2025 calendar year "
               "(2024 fallback noted per row) — comtradeapi.un.org public preview API",
    "exports": [
        ("USA", "United States", 80.77, True, 2025),
        ("BRA", "Brazil", 40.98, True, 2025),
        ("ARG", "Argentina", 28.62, True, 2025),
        ("UKR", "Ukraine", 29.62, True, 2024),
        ("ROU", "Romania", 2.89, True, 2024),
    ],
    "imports": [
        ("JPN", "Japan", 15.58, True, 2025),
        ("KOR", "South Korea", 11.34, True, 2024),
        ("COL", "Colombia", 7.69, True, 2025),
        ("NLD", "Netherlands", 3.68, True, 2025),
        ("MAR", "Morocco", 3.29, True, 2025),
    ],
    "not_shown": {
        "exports": [],
        "imports": ["Mexico (netWgt reported as 0 at both 2024 and 2025 — not a credible figure for the world's largest corn importer, so dropped rather than shown as zero)"],
    },
}

SOYBEANS = {
    "label": "Soybeans",
    "ticker": "ZS",
    "source": "UN Comtrade (HS 1201), reporter-vs-World, 2025 calendar year "
               "(2024 fallback noted per row) — comtradeapi.un.org public preview API",
    "exports": [
        ("BRA", "Brazil", 108.18, True, 2025),
        ("USA", "United States", 39.37, True, 2025),
        ("ARG", "Argentina", 11.85, True, 2025),
        ("PRY", "Paraguay", 6.40, True, 2025),
        ("CAN", "Canada", 5.74, True, 2025),
    ],
    "imports": [
        ("CHN", "China", 105.03, True, 2024),
        ("MEX", "Mexico", 6.48, True, 2025),
        ("THA", "Thailand", 4.28, True, 2025),
        ("DEU", "Germany", 3.40, True, 2025),
        ("NLD", "Netherlands", 2.15, True, 2025),
    ],
    "not_shown": {
        "exports": [],
        "imports": ["Egypt (no usable Comtrade record for 2025 or 2024)"],
    },
}

SOYBEAN_MEAL = {
    "label": "Soybean Meal",
    "ticker": "ZM",
    "source": "UN Comtrade (HS 2304), reporter-vs-World, 2025 calendar year "
               "(2024 fallback noted per row) — comtradeapi.un.org public preview API",
    "exports": [
        ("BRA", "Brazil", 23.14, True, 2024),
        ("ARG", "Argentina", 17.22, True, 2025),
        ("USA", "United States", 12.68, True, 2025),
        ("PRY", "Paraguay", 2.13, True, 2025),
        ("BOL", "Bolivia", 1.88, True, 2025),
    ],
    "imports": [
        ("IDN", "Indonesia", 5.96, True, 2025),
        ("GBR", "United Kingdom", 2.47, True, 2025),
        ("NLD", "Netherlands", 2.44, True, 2025),
        ("COL", "Colombia", 1.71, True, 2024),
    ],
    "not_shown": {
        "exports": [],
        "imports": ["Vietnam (no usable Comtrade record for 2025 or 2024)"],
    },
}

SOYBEAN_OIL = {
    "label": "Soybean Oil",
    "ticker": "ZL",
    "source": "UN Comtrade (HS 1507), reporter-vs-World, 2025 calendar year "
               "(2024 fallback noted per row) — comtradeapi.un.org public preview API",
    "exports": [
        ("ARG", "Argentina", 5.57, True, 2025),
        ("BRA", "Brazil", 1.37, True, 2024),
        ("CHN", "China", 0.56, True, 2025),
        ("TUR", "Turkey", 0.49, True, 2025),
        ("NLD", "Netherlands", 0.48, True, 2025),
    ],
    "imports": [
        ("DZA", "Algeria", 0.74, True, 2024),
        ("ESP", "Spain", 0.29, True, 2024),
        ("NLD", "Netherlands", 0.15, True, 2024),
    ],
    "not_shown": {
        "exports": [],
        "imports": ["India (world's largest soybean-oil importer — no usable Comtrade record for 2025 or 2024; most consequential remaining gap)"],
    },
}

COMMODITIES = {"ZS": SOYBEANS, "ZM": SOYBEAN_MEAL, "ZL": SOYBEAN_OIL, "ZC": CORN, "ZW": WHEAT}

NOTE = (
    "Country figures are each reporter's own total trade with the world "
    "(UN Comtrade, partnerCode=0). 2025 calendar year is used wherever "
    "Comtrade had a usable record; a small number of rows fall back to "
    "2024 (one to 2023), marked per row. Every figure here is "
    "Comtrade-estimated/mirrored (isReported=false in the source API) "
    "rather than a reporter-submitted world aggregate — marked (est.) "
    "throughout. Only a sample of countries per commodity/flow was "
    "queried (the free preview API allows one reporter per call); "
    "'coverage' below describes only the countries actually shown, not a "
    "percentage of verified world trade. This is Comtrade-only data — no "
    "USDA figures are blended in, including to fill gaps; countries "
    "Comtrade couldn't supply a usable figure for are listed explicitly "
    "under each map rather than omitted silently or estimated from "
    "another source. This is historical 2025/2024 customs data, a "
    "different vintage from the real-time 2026 futures data used "
    "elsewhere on this dashboard."
)

if __name__ == "__main__":
    for key, c in COMMODITIES.items():
        print(f"{key} ({c['label']}): {len(c['exports'])} export rows, {len(c['imports'])} import rows")
