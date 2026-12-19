"""
Blue Lamb Ventures | Technology • Capital • Community
Central configuration for the California urban-to-rural migration pipeline.

Every external source is public. URLs and vintages live here so a pull can be
audited or re-pointed to a newer release in one place.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"            # gitignored download cache
PROCESSED = ROOT / "data" / "processed"  # small, aggregated, committed outputs
DOCS = ROOT / "docs"                     # GitHub Pages site (interactive map)

STATE_FIPS = "06"  # California
STATE_ABBR = "ca"

# ---------------------------------------------------------------------------
# Study windows
# ---------------------------------------------------------------------------
# IRS SOI migration year pairs are labeled by the two filing years, e.g. "2122"
# means address on the 2021 return vs. the 2022 return (moves during ~2021).
IRS_PRE_PERIOD = ["1516", "1617", "1718", "1819"]   # pre-pandemic baseline
IRS_POST_PERIOD = ["1920", "2021", "2122", "2223"]  # pandemic / remote-work era
IRS_YEARS = IRS_PRE_PERIOD + IRS_POST_PERIOD

QCEW_BASE_YEAR = 2019
QCEW_LATEST_YEAR = 2024

ACS_VINTAGE = 2024        # ACS 5-year (2020-2024) table-based summary file
LODES_BASE_YEAR = 2019
LODES_LATEST_YEAR = 2022  # latest LODES8 year published for California

ZHVI_BASE_MONTH = "2019-12"  # Zillow home values: last pre-pandemic month

# ---------------------------------------------------------------------------
# Source URLs
# ---------------------------------------------------------------------------
URLS = {
    "tiger_counties": "https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_county_500k.zip",
    "rucc_2023": "https://www.ers.usda.gov/media/5768/2023-rural-urban-continuum-codes.csv",
    "irs_inflow": "https://www.irs.gov/pub/irs-soi/countyinflow{yy}.csv",
    "popest_2020s": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv",
    "popest_2010s": "https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/counties/totals/co-est2020-alldata.csv",
    "popest_agesex_2020s": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/asrh/cc-est2024-agesex-06.csv",
    "popest_race_2020s": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/asrh/cc-est2024-alldata-06.csv",
    "popest_race_2010s": "https://www2.census.gov/programs-surveys/popest/datasets/2010-2019/counties/asrh/cc-est2019-alldata-06.csv",
    "pl_2020": "https://www2.census.gov/programs-surveys/decennial/2020/data/01-Redistricting_File--PL_94-171/California/ca2020.pl.zip",
    "popest_agesex_2010s": "https://www2.census.gov/programs-surveys/popest/datasets/2010-2019/counties/asrh/cc-est2019-agesex-06.csv",
    "qcew_area": "https://data.bls.gov/cew/data/api/{year}/a/area/{fips}.csv",
    "acs_table": "https://www2.census.gov/programs-surveys/acs/summary_file/{vintage}/table-based-SF/data/5YRData/acsdt5y{vintage}-{table}.dat",
    "zhvi_county": "https://files.zillowstatic.com/research/public_csvs/zhvi/County_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv",
    "lodes_od": "https://lehd.ces.census.gov/data/lodes/LODES8/ca/od/ca_od_{part}_JT00_{year}.csv.gz",
}

# ---------------------------------------------------------------------------
# County typology
# ---------------------------------------------------------------------------
# Urban core: large-metro county (RUCC 1) with >= 750 residents per sq. mi.
# (750 rather than 1,000 so San Diego, whose large rural backcountry dilutes
# its density, is counted with the other coastal cores.)
# Rural: nonmetro county (RUCC 4-9).
# Everything else is "Suburban / small metro" (the exurban ring and
# mid-size metros such as Fresno, Sacramento's outer counties, etc.).
URBAN_CORE_DENSITY = 750.0

# Brand palette (from the Blue Lamb Ventures palette file)
BRAND = {
    "navy": "#184678",
    "teal": "#31A1C2",
    "periwinkle": "#709EDA",
    "olive": "#6D8C2E",
    "cream": "#FFF6E9",
}

BADGE = "Powered by Blue Lamb Ventures | Technology • Capital • Community"
DISCLAIMER = ("Illustrative visualization by Blue Lamb Ventures. "
              "Data aggregated/anonymized to protect client privacy.")
