"""
American Community Survey 5-year estimates, via the Census Bureau's
table-based summary files (no API key needed).

Housing cost, commuting, remote work, education and mobility for each county.

Output: data/processed/ca_acs.csv (one row per county)
"""
import pandas as pd

from etl.common import fetch
from etl.config import ACS_VINTAGE, PROCESSED, STATE_FIPS, URLS

TABLES = ["b01003", "b01002", "b19013", "b25077", "b25064", "b25070", "b08303",
          "b08301", "b08013", "b15003", "b07003", "b23025"]
COUNTY_PREFIX = f"0500000US{STATE_FIPS}"


def load_table(table: str) -> pd.DataFrame:
    path = fetch(URLS["acs_table"].format(vintage=ACS_VINTAGE, table=table))
    keep = []
    # Files cover every U.S. geography; stream and keep only CA counties.
    for chunk in pd.read_csv(path, sep="|", dtype=str, chunksize=200_000):
        keep.append(chunk[chunk["GEO_ID"].str.startswith(COUNTY_PREFIX)])
    df = pd.concat(keep)
    df["fips"] = df["GEO_ID"].str[-5:]
    est = [c for c in df.columns if "_E" in c]
    df[est] = df[est].apply(pd.to_numeric, errors="coerce")
    return df.set_index("fips")[est]


def build() -> pd.DataFrame:
    t = {name: load_table(name) for name in TABLES}
    e = lambda tab, n: t[tab][f"{tab.upper()}_E{n:03d}"]
    out = pd.DataFrame(index=t["b01003"].index)
    out["acs_pop"] = e("b01003", 1)
    out["acs_median_age"] = e("b01002", 1)
    out["median_hh_income"] = e("b19013", 1)
    out["median_home_value"] = e("b25077", 1)
    out["median_gross_rent"] = e("b25064", 1)
    out["price_to_income"] = out["median_home_value"] / out["median_hh_income"]
    computed = e("b25070", 1) - e("b25070", 11)  # renters with rent burden computed
    out["rent_burden_30plus_pct"] = 100 * sum(e("b25070", n) for n in (7, 8, 9, 10)) / computed
    workers, wfh = e("b08301", 1), e("b08301", 21)
    out["wfh_pct"] = 100 * wfh / workers
    out["mean_commute_min"] = e("b08013", 1) / (workers - wfh)
    out["commute_60plus_pct"] = 100 * (e("b08303", 12) + e("b08303", 13)) / e("b08303", 1)
    out["bachelors_plus_pct"] = 100 * sum(e("b15003", n) for n in (22, 23, 24, 25)) / e("b15003", 1)
    out["moved_in_from_other_ca_county_pct"] = 100 * e("b07003", 10) / e("b07003", 1)
    out["moved_in_from_other_state_pct"] = 100 * e("b07003", 13) / e("b07003", 1)
    out["unemployment_pct"] = 100 * e("b23025", 5) / e("b23025", 3)
    out = out.reset_index()
    out.to_csv(PROCESSED / "ca_acs.csv", index=False)
    return out


if __name__ == "__main__":
    build()
