"""
trade_data.py
-------------
Global exports/imports by country for all five contracts on the dashboard
(soybeans, soybean meal, soybean oil, corn, wheat), for the "Global Trade
Flows" map.

Unlike the illustrative placeholder this replaced, every figure below is
read directly off USDA's own country-by-country world trade tables,
published monthly and reviewed by USDA's interagency World Agricultural
Outlook Board. These are the same tables USDA itself cites in the WASDE.

Sources (current marketing-year forecast at time of writing):
  - Wheat & Corn: USDA FAS, "Grain: World Markets and Trade", December 2026
    https://apps.fas.usda.gov/psdonline/circulars/2026/12/grain.pdf
    (World Wheat Exports/Imports and World Corn Exports/Imports tables,
    MY 2026/27, converted from thousand to million metric tons)
  - Soybeans, Soybean Meal, Soybean Oil: USDA FAS, "Oilseeds: World Markets
    and Trade", November 2026
    https://apps.fas.usda.gov/psdonline/circulars/2026/11/oilseeds.pdf
    (Tables 07/08/09, MY 2026/27 forecast)

Notes on scope:
  - Figures are in million metric tons (MMT) per marketing year, per USDA's
    own forecast tables (not calendar-year customs data).
  - USDA reports the European Union as ONE bloc line, not broken out by
    member state (it is not aggregated by us — USDA's own table already
    presents it that way). A per-country choropleth needs one ISO-3 shape
    per value, so an earlier version of this module simply dropped that
    line — which left all 27 EU members looking blank even where the bloc
    is a major trader (e.g. the EU is the world's #2 wheat exporter here,
    ahead of Canada). Fixed: every EU line is kept as an ("EU", ...) tuple
    below and build_dashboard.py expands it across all 27 current member
    ISO-3 codes, each shaded by the SAME bloc-wide value, with a hover
    label that says plainly that the number is EU-wide, not national.
  - USDA's "Other"/"Others" and "Unaccounted" lines are a residual across
    many smaller countries that the table doesn't itemize — these cannot
    be placed on a map at all (no single country). They are kept out of
    the per-country list but captured in OTHER_MMT below, and the built
    dashboard shows, under each map, what fraction of USDA's world total
    the visible countries actually account for.
  - These are USDA's own forecasts, which get revised monthly (next Grain
    and Oilseeds WMT releases update these numbers) — not a live customs
    feed. For actual historical trade flows, see USDA FAS PSD Online
    (https://apps.fas.usda.gov/psdonline) or UN Comtrade for bilateral data.
  - Africa shows up almost only as an importer across these five crops
    (Egypt, Algeria, Nigeria, Morocco, Sudan, Kenya for wheat/corn/soy) —
    South Africa (corn, 2.6 MMT) is the only African country that cracks
    USDA's top-exporters list for any of the five. That's a real reading
    of the data, not a gap in it: Africa is a large net importer and a
    minor global exporter of grains/oilseeds specifically (its major ag
    export crops lie elsewhere — cocoa, coffee, cotton).

To refresh: re-run this module's WebFetch-sourced update against the latest
circular PDFs linked above (or PSD Online once an API key is available) and
replace the tuples below.
"""
from __future__ import annotations

# EU-27 current member states, used to expand any ("EU", "European Union", mmt)
# row into one shaded value per member — see note above.
EU_MEMBERS = [
    "AUT", "BEL", "BGR", "HRV", "CYP", "CZE", "DNK", "EST", "FIN", "FRA",
    "DEU", "GRC", "HUN", "IRL", "ITA", "LVA", "LTU", "LUX", "MLT", "NLD",
    "POL", "PRT", "ROU", "SVK", "SVN", "ESP", "SWE",
]

# ISO-3166 alpha-3 codes (Plotly choropleth locationmode="ISO-3")
# Each entry: (iso3, country, million_metric_tons); iso3 == "EU" is the bloc,
# expanded at build time — see EU_MEMBERS above.

WHEAT = {
    "label": "Wheat",
    "ticker": "ZW",
    "source": "USDA FAS, Grain: World Markets and Trade, Dec 2026 (MY 2026/27)",
    "total_mmt": 209.046,
    "other_mmt": {"exports": 14.846, "imports": 65.329 + 4.717},  # "Others" + "Unaccounted"
    "exports": [
        ("RUS", "Russia", 38.000),
        ("EU", "European Union", 32.500),
        ("CAN", "Canada", 30.500),
        ("AUS", "Australia", 24.500),
        ("USA", "United States", 20.500),
        ("ARG", "Argentina", 18.000),
        ("UKR", "Ukraine", 10.500),
        ("KAZ", "Kazakhstan", 9.500),
        ("TUR", "Turkey", 6.000),
        ("UZB", "Uzbekistan", 2.500),
        ("BRA", "Brazil", 1.700),
    ],
    "imports": [
        ("IDN", "Indonesia", 12.500),
        ("EGY", "Egypt", 11.000),
        ("DZA", "Algeria", 8.300),
        ("BRA", "Brazil", 8.000),
        ("PHL", "Philippines", 7.300),
        ("EU", "European Union", 6.500),
        ("BGD", "Bangladesh", 6.500),
        ("VNM", "Vietnam", 6.400),
        ("CHN", "China", 6.000),
        ("MEX", "Mexico", 5.800),
        ("NGA", "Nigeria", 5.700),
        ("JPN", "Japan", 5.550),
        ("USA", "United States", 4.000),
        ("AFG", "Afghanistan", 4.700),
        ("KOR", "Korea, South", 4.700),
        ("YEM", "Yemen", 4.150),
        ("SAU", "Saudi Arabia", 4.100),
        ("UZB", "Uzbekistan", 4.000),
        ("MAR", "Morocco", 3.700),
        ("GBR", "United Kingdom", 3.600),
        ("THA", "Thailand", 3.500),
        ("TUR", "Turkey", 3.000),
        ("SDN", "Sudan", 2.700),
        ("KEN", "Kenya", 2.600),
        ("ISR", "Israel", 2.400),
        ("ECU", "Ecuador", 2.300),
    ],
}

CORN = {
    "label": "Corn",
    "ticker": "ZC",
    "source": "USDA FAS, Grain: World Markets and Trade, Dec 2026 (MY 2026/27)",
    "total_mmt": 206.810,
    "other_mmt": {"exports": 6.110, "imports": 24.030 + 7.380},  # "Others" + "Unaccounted"
    "exports": [
        ("USA", "United States", 80.000),
        ("ARG", "Argentina", 44.000),
        ("BRA", "Brazil", 41.000),
        ("UKR", "Ukraine", 19.000),
        ("EU", "European Union", 1.600),
        ("RUS", "Russia", 3.200),
        ("PRY", "Paraguay", 3.100),
        ("CAN", "Canada", 2.800),
        ("ZAF", "South Africa", 2.600),
        ("MMR", "Myanmar (Burma)", 2.400),
        ("SRB", "Serbia", 1.000),
    ],
    "imports": [
        ("MEX", "Mexico", 26.700),
        ("EU", "European Union", 22.500),
        ("JPN", "Japan", 15.500),
        ("VNM", "Vietnam", 15.200),
        ("EGY", "Egypt", 12.500),
        ("KOR", "Korea, South", 11.300),
        ("COL", "Colombia", 8.700),
        ("IRN", "Iran", 8.500),
        ("PER", "Peru", 5.000),
        ("DZA", "Algeria", 4.900),
        ("SAU", "Saudi Arabia", 4.700),
        ("TWN", "Taiwan", 4.550),
        ("MYS", "Malaysia", 4.150),
        ("CHN", "China", 4.000),
        ("TUR", "Turkey", 3.500),
        ("MAR", "Morocco", 3.450),
        ("PHL", "Philippines", 3.200),
        ("CHL", "Chile", 2.700),
        ("GBR", "United Kingdom", 2.500),
        ("CAN", "Canada", 2.000),
        ("GTM", "Guatemala", 2.000),
        ("BGD", "Bangladesh", 1.800),
        ("BRA", "Brazil", 1.800),
        ("KEN", "Kenya", 1.800),
        ("THA", "Thailand", 1.800),
        ("USA", "United States", 0.650),
    ],
}

SOYBEANS = {
    "label": "Soybeans",
    "ticker": "ZS",
    "source": "USDA FAS, Oilseeds: World Markets and Trade, Nov 2026 (MY 2026/27), Table 07",
    "total_mmt": 192.55,
    "other_mmt": {"exports": 7.94, "imports": 25.38},
    "exports": [
        ("BRA", "Brazil", 118.00),
        ("USA", "United States", 46.81),
        ("PRY", "Paraguay", 7.35),
        ("ARG", "Argentina", 6.75),
        ("CAN", "Canada", 5.70),
    ],
    "imports": [
        ("CHN", "China", 115.00),
        ("EU", "European Union", 13.70),
        ("MEX", "Mexico", 6.75),
        ("ARG", "Argentina", 6.50),
        ("EGY", "Egypt", 5.00),
        ("TUR", "Turkey", 4.55),
        ("THA", "Thailand", 4.40),
        ("VNM", "Vietnam", 3.50),
        ("JPN", "Japan", 3.30),
        ("PAK", "Pakistan", 3.30),
    ],
}

SOYBEAN_MEAL = {
    "label": "Soybean Meal",
    "ticker": "ZM",
    "source": "USDA FAS, Oilseeds: World Markets and Trade, Nov 2026 (MY 2026/27), Table 08",
    "total_mmt": 90.11,
    "other_mmt": {"exports": 8.19, "imports": 31.50},
    "exports": [
        ("ARG", "Argentina", 30.00),
        ("BRA", "Brazil", 27.30),
        ("USA", "United States", 20.59),
        ("BOL", "Bolivia", 2.03),
        ("PRY", "Paraguay", 2.00),
    ],
    "imports": [
        ("EU", "European Union", 20.40),
        ("IDN", "Indonesia", 6.98),
        ("VNM", "Vietnam", 6.50),
        ("PHL", "Philippines", 3.85),
        ("THA", "Thailand", 3.40),
        ("MEX", "Mexico", 3.25),
        ("IRN", "Iran", 2.60),
        ("GBR", "United Kingdom", 2.60),
        ("COL", "Colombia", 2.55),
        ("ECU", "Ecuador", 2.55),
    ],
}

SOYBEAN_OIL = {
    "label": "Soybean Oil",
    "ticker": "ZL",
    "source": "USDA FAS, Oilseeds: World Markets and Trade, Nov 2026 (MY 2026/27), Table 09",
    "total_mmt": 15.10,
    "other_mmt": {"exports": 2.83, "imports": 3.75},
    "exports": [
        ("ARG", "Argentina", 6.75),
        ("BRA", "Brazil", 1.90),
        ("CHN", "China", 1.00),
        ("EU", "European Union", 0.80),
        ("RUS", "Russia", 0.70),
        ("PRY", "Paraguay", 0.60),
        ("TUR", "Turkey", 0.52),
    ],
    "imports": [
        ("IND", "India", 5.00),
        ("BGD", "Bangladesh", 0.80),
        ("EU", "European Union", 0.65),
        ("MAR", "Morocco", 0.65),
        ("PER", "Peru", 0.60),
        ("CAN", "Canada", 0.58),
        ("KOR", "Korea, South", 0.48),
        ("DZA", "Algeria", 0.45),
        ("COL", "Colombia", 0.40),
        ("VEN", "Venezuela", 0.36),
    ],
}

COMMODITIES = {
    "ZS": SOYBEANS,
    "ZM": SOYBEAN_MEAL,
    "ZL": SOYBEAN_OIL,
    "ZC": CORN,
    "ZW": WHEAT,
}

NOTE = (
    "USDA FAS country-level world trade forecasts (MY 2026/27): Wheat & Corn from "
    "\"Grain: World Markets and Trade\" (Dec 2026); Soybeans, Soybean Meal & Soybean "
    "Oil from \"Oilseeds: World Markets and Trade\" (Nov 2026). The EU is shaded as "
    "one bloc value across all 27 members (USDA reports it that way, not broken out "
    "nationally). Figures are USDA's own forecasts and are revised monthly — not a "
    "live customs feed."
)

if __name__ == "__main__":
    for key, c in COMMODITIES.items():
        print(key, c["label"], "exports:", len(c["exports"]), "imports:", len(c["imports"]))
