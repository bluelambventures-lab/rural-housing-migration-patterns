"""
Census Population Estimates Program (PEP): components of change and age.

  * co-est2020-alldata / co-est2024-alldata: population, net domestic migration
  * cc-est2019-agesex / cc-est2024-agesex: median age and age-group counts

Output: data/processed/ca_population.csv (one row per county)
"""
import pandas as pd

from etl.common import fetch
from etl.config import PROCESSED, STATE_FIPS, URLS


def _read(url):
    df = pd.read_csv(fetch(url), dtype={"STATE": str, "COUNTY": str}, encoding="latin-1")
    df = df[(df["STATE"] == STATE_FIPS) & (df["COUNTY"] != "000")].copy()
    df["fips"] = df["STATE"] + df["COUNTY"]
    return df


def build() -> pd.DataFrame:
    a = _read(URLS["popest_2010s"]).set_index("fips")
    b = _read(URLS["popest_2020s"]).set_index("fips")
    out = pd.DataFrame(index=b.index)
    out["pop_2015"] = a["POPESTIMATE2015"]
    out["pop_2019"] = a["POPESTIMATE2019"]
    out["pop_2024"] = b["POPESTIMATE2024"]
    # Net domestic migration, summed over each window (July-to-July years)
    out["netdom_2015_19"] = a[[f"DOMESTICMIG{y}" for y in range(2016, 2020)]].sum(axis=1)
    out["netdom_2020_24"] = b[[f"DOMESTICMIG{y}" for y in range(2021, 2025)]].sum(axis=1)
    out["netdom_rate_2015_19"] = 1000 * out["netdom_2015_19"] / out["pop_2015"] / 4
    out["netdom_rate_2020_24"] = 1000 * out["netdom_2020_24"] / out["pop_2019"] / 4
    out["pop_chg_pct_2019_24"] = 100 * (out["pop_2024"] / out["pop_2019"] - 1)

    # Age structure: YEAR 12 = 7/1/2019 in the 2010s file, YEAR 6 = 7/1/2024 in the 2020s file
    age19 = _read(URLS["popest_agesex_2010s"]).query("YEAR == 12").set_index("fips")
    age24 = _read(URLS["popest_agesex_2020s"]).query("YEAR == 6").set_index("fips")
    for yr, df in (("2019", age19), ("2024", age24)):
        out[f"median_age_{yr}"] = df["MEDIAN_AGE_TOT"]
        out[f"share_25_44_{yr}"] = 100 * df["AGE2544_TOT"] / df["POPESTIMATE"]
        out[f"share_65plus_{yr}"] = 100 * df["AGE65PLUS_TOT"] / df["POPESTIMATE"]
    out["median_age_chg"] = out["median_age_2024"] - out["median_age_2019"]
    out["share_25_44_chg"] = out["share_25_44_2024"] - out["share_25_44_2019"]
    out["share_65plus_chg"] = out["share_65plus_2024"] - out["share_65plus_2019"]
    out = out.reset_index()
    out.to_csv(PROCESSED / "ca_population.csv", index=False)
    return out


if __name__ == "__main__":
    build()
