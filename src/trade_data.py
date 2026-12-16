"""
trade_data.py
-------------
Country-level 2024 export/import volumes (million metric tons, MMT) for the
five CBOT-tracked commodities, pulled live from the UN Comtrade public
"preview" API — not USDA's World Markets and Trade bloc tables, which this
replaces.

WHY THE SWITCH
    The previous version of this file sourced USDA WMT tables and spread
    every "European Union" bloc line across all 27 ISO3 member codes with an
    identical value, because USDA reports the EU as one line, not 27. That
    was flagged (correctly) as misleading shading on a choropleth map, and
    as a broader "many countries aren't shown here" accuracy concern. This
    rebuild pulls each country's own customs-derived trade total from UN
    Comtrade instead, so EU member states now carry distinct, real figures
    (whichever members were queried — see each commodity's rows) instead of
    one bloc number copy-pasted 27 times.

SOURCE & METHOD
    API:      https://comtradeapi.un.org/public/v1/preview/C/A/HS
              (classic regime "C", annual frequency "A", HS commodity
              classification — this is UN Comtrade's free, keyless preview
              tier, rate-limited to roughly 1 request/second).
    URL shape used for every row below:
        https://comtradeapi.un.org/public/v1/preview/C/A/HS
            ?reporterCode=<UN M49 numeric code>
            &period=<2024 or 2023>
            &partnerCode=0            (0 = "World" — the reporter's total
                                        trade with everyone, not a specific
                                        bilateral partner)
            &cmdCode=<HS4 code>
            &flowCode=<X|M>           (X = exports, M = imports)
    Reporter codes are UN M49 numeric codes (NOT the ISO3-alpha codes used
    elsewhere in this project for the Plotly choropleth) and were looked up
    from https://comtradeapi.un.org/files/v1/app/reference/Reporters.json —
    never guessed from memory.
    HS4 codes used: Wheat=1001, Corn/Maize=1005, Soybeans=1201,
    Soybean meal/oilcake=2304, Soybean oil=1507.
    Units: Comtrade returns netWgt in kilograms; every mmt figure below is
    netWgt / 1e9. USD values (primaryValue) are ignored — this project is
    unit-of-physical-volume, not value, throughout.

ONE-REPORTER-PER-CALL LIMITATION (free tier)
    The preview API has no "give me every country" or "give me the true
    world total" endpoint. reporterCode=0 was tested as a hoped-for "World"
    pseudo-reporter and confirmed to return an empty result set — there is
    no single authoritative world-total call available on this tier. Each
    call below returns at most one reporter's own world-facing total for
    one HS4/flow/year. Because of that, "total_mmt" below is NOT a verified
    world total (unlike the old USDA-sourced total_mmt) — it is the sum of
    the specific countries actually queried and successfully returned,
    labeled candidly as "sampled_mmt" in the payload build_dashboard.py
    produces, with coverage described as "countries shown here," never as
    "% of world trade."

ESTIMATED / DIRECTLY-REPORTED FLAGS
    Every Comtrade record carries isReported (did the country itself submit
    this figure to Comtrade for this exact year?) and isAggregate (is this
    a computed aggregate across all partners, which "partnerCode=0" always
    is, rather than one bilateral line?). In practice, every single
    successful pull used for this rebuild came back isReported: false,
    isAggregate: true — none of the sampled reporter/HS4/flow/year
    combinations had a directly-submitted world aggregate on file; Comtrade
    is instead mirroring/estimating the world total from bilateral partner
    data. That is reflected honestly below as `estimated=True` on every row
    (no row in this file is estimated=False) and surfaced in the dashboard
    UI as "(est.)" rather than silently presented as hard customs fact.

YEAR / VINTAGE
    period=2024 was requested first for every country; period=2023 was used
    as a one-time fallback only where noted per-row, and is flagged with
    year=2023 in that row. A handful of countries returned no record for
    either year (see "DROPPED / UNAVAILABLE" below) and are simply absent
    rather than filled with a guess.

    IMPORTANT VINTAGE CAVEAT FOR THE WHOLE DASHBOARD: this file is 2024
    (or 2023) calendar-year customs actuals. The rest of this dashboard
    (crush margin, futures prices, corn/wheat spread, soy/corn ratio) is
    built from forward-looking/real-time 2026 futures data. These are two
    different vintages and must not be read as describing the same moment
    — the dashboard UI labels the trade section accordingly.

DROPPED / UNAVAILABLE (sampled but no usable 2024 or 2023 figure)
    Wheat exports:   Russia (no self-reported figure either year — Russia
                      has not published detailed Comtrade customs data since
                      2022), Australia, Kazakhstan, Turkey, Bulgaria.
    Wheat imports:   Indonesia, Egypt, Bangladesh, China, Nigeria, Spain.
    Corn exports:    (all queried countries returned data).
    Corn imports:    Mexico (returned netWgt=0, treated as not a credible
                      figure for the world's largest corn importer and
                      dropped rather than shown as zero), Morocco.
    Soybean imports: Mexico (netWgt=0, same reasoning as above), Egypt.
    Soybean meal imp:Indonesia, Vietnam, Philippines, Thailand, Mexico,
                      Iran, Ecuador, France, Germany, Spain.
    Soybean oil exp: Argentina — notable gap: Argentina is the world's
                      largest soybean-oil exporter but its Comtrade call
                      failed repeatedly on this session and was dropped
                      rather than retried indefinitely.
    Soybean oil imp: India — notable gap: India is the world's largest
                      soybean-oil importer; its call failed repeatedly and
                      was dropped. Also Bangladesh, Morocco, Peru, Canada,
                      Korea, Colombia, Venezuela (not all were retried).

    None of the above are fabricated or back-filled — they are simply
    absent from "exports"/"imports" below. Coverage percentages in the
    dashboard are computed only from the rows actually present.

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
#               record (every row currently in this file is True — see
#               docstring above)
#   year      - 2024 unless noted 2023 (one-time fallback)
# ---------------------------------------------------------------------------

WHEAT = {
    "label": "Wheat",
    "ticker": "ZW",
    "source": "UN Comtrade (HS 1001), reporter-vs-World, 2024 calendar year "
               "(2023 fallback noted per row) — comtradeapi.un.org public preview API",
    "exports": [
        ("CAN", "Canada", 25.60, True, 2024),
        ("USA", "United States", 21.79, True, 2024),
        ("UKR", "Ukraine", 20.66, True, 2024),
        ("FRA", "France", 15.08, True, 2024),
        ("ROU", "Romania", 7.46, True, 2024),
        ("DEU", "Germany", 6.91, True, 2024),
        ("ARG", "Argentina", 6.68, True, 2024),
        ("POL", "Poland", 5.04, True, 2024),
        ("BRA", "Brazil", 2.83, True, 2024),
        ("UZB", "Uzbekistan", 0.02, True, 2024),
    ],
    "imports": [
        ("DZA", "Algeria", 10.57, True, 2024),
        ("ITA", "Italy", 9.18, True, 2024),
        ("PHL", "Philippines", 6.76, True, 2024),
        ("MAR", "Morocco", 6.31, True, 2024),
        ("VNM", "Vietnam", 4.50, True, 2023),
    ],
}

CORN = {
    "label": "Corn",
    "ticker": "ZC",
    "source": "UN Comtrade (HS 1005), reporter-vs-World, 2024 calendar year — "
               "comtradeapi.un.org public preview API",
    "exports": [
        ("USA", "United States", 62.59, True, 2024),
        ("BRA", "Brazil", 39.78, True, 2024),
        ("ARG", "Argentina", 32.06, True, 2024),
        ("UKR", "Ukraine", 29.62, True, 2024),
        ("ROU", "Romania", 2.89, True, 2024),
    ],
    "imports": [
        ("JPN", "Japan", 15.28, True, 2024),
        ("KOR", "South Korea", 11.34, True, 2024),
        ("COL", "Colombia", 6.85, True, 2024),
        ("NLD", "Netherlands", 5.05, True, 2024),
    ],
}

SOYBEANS = {
    "label": "Soybeans",
    "ticker": "ZS",
    "source": "UN Comtrade (HS 1201), reporter-vs-World, 2024 calendar year — "
               "comtradeapi.un.org public preview API",
    "exports": [
        ("BRA", "Brazil", 98.81, True, 2024),
        ("USA", "United States", 52.33, True, 2024),
        ("PRY", "Paraguay", 7.99, True, 2024),
        ("CAN", "Canada", 5.13, True, 2024),
        ("ARG", "Argentina", 4.15, True, 2024),
    ],
    "imports": [
        ("CHN", "China", 105.03, True, 2024),
        ("THA", "Thailand", 3.87, True, 2024),
        ("DEU", "Germany", 3.64, True, 2024),
        ("NLD", "Netherlands", 2.46, True, 2024),
    ],
}

SOYBEAN_MEAL = {
    "label": "Soybean Meal",
    "ticker": "ZM",
    "source": "UN Comtrade (HS 2304), reporter-vs-World, 2024 calendar year — "
               "comtradeapi.un.org public preview API",
    "exports": [
        ("BRA", "Brazil", 23.14, True, 2024),
        ("ARG", "Argentina", 16.67, True, 2024),
        ("USA", "United States", 11.71, True, 2024),
        ("PRY", "Paraguay", 1.65, True, 2024),
        ("BOL", "Bolivia", 1.49, True, 2024),
    ],
    "imports": [
        ("NLD", "Netherlands", 2.47, True, 2024),
        ("GBR", "United Kingdom", 2.11, True, 2024),
        ("COL", "Colombia", 1.71, True, 2024),
    ],
}

SOYBEAN_OIL = {
    "label": "Soybean Oil",
    "ticker": "ZL",
    "source": "UN Comtrade (HS 1507), reporter-vs-World, 2024 calendar year — "
               "comtradeapi.un.org public preview API",
    "exports": [
        ("BRA", "Brazil", 1.37, True, 2024),
        ("NLD", "Netherlands", 0.43, True, 2024),
        ("TUR", "Turkey", 0.39, True, 2024),
        ("CHN", "China", 0.13, True, 2024),
    ],
    "imports": [
        ("DZA", "Algeria", 0.74, True, 2024),
        ("ESP", "Spain", 0.29, True, 2024),
        ("NLD", "Netherlands", 0.15, True, 2024),
    ],
}

COMMODITIES = {"ZS": SOYBEANS, "ZM": SOYBEAN_MEAL, "ZL": SOYBEAN_OIL, "ZC": CORN, "ZW": WHEAT}

NOTE = (
    "Country figures are each reporter's own total trade with the world "
    "(UN Comtrade, partnerCode=0), 2024 calendar year unless marked 2023. "
    "Every figure here is Comtrade-estimated/mirrored (isReported=false in "
    "the source API) rather than a reporter-submitted world aggregate — "
    "marked (est.) throughout — so treat volumes as a good-faith customs- "
    "derived estimate, not an audited total. Only a sample of countries per "
    "commodity/flow was queried (the free preview API allows one reporter "
    "per call); 'coverage' below describes only the countries actually shown, "
    "not a percentage of verified world trade — no single-call world total "
    "is available on this API tier. This is 2024/2023 historical customs "
    "data, a different vintage from the real-time 2026 futures data used "
    "elsewhere on this dashboard."
)

if __name__ == "__main__":
    for key, c in COMMODITIES.items():
        print(f"{key} ({c['label']}): {len(c['exports'])} export rows, {len(c['imports'])} import rows")
