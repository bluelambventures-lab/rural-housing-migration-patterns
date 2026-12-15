"""
Zillow Home Value Index (ZHVI), all homes, mid-tier, smoothed & seasonally
adjusted, county level.

Output: data/processed/ca_zhvi.csv (one row per county)
"""
import pandas as pd

from etl.common import fetch
from etl.config import PROCESSED, STATE_FIPS, URLS, ZHVI_BASE_MONTH


def build() -> pd.DataFrame:
    df = pd.read_csv(fetch(URLS["zhvi_county"]), dtype={"StateCodeFIPS": str, "MunicipalCodeFIPS": str})
    df = df[df["StateCodeFIPS"].str.zfill(2) == STATE_FIPS].copy()
    df["fips"] = df["StateCodeFIPS"].str.zfill(2) + df["MunicipalCodeFIPS"].str.zfill(3)
    months = [c for c in df.columns if c[:4].isdigit()]
    base = next(c for c in months if c.startswith(ZHVI_BASE_MONTH))
    latest = months[-1]
    out = pd.DataFrame({
        "fips": df["fips"],
        "zhvi_base": df[base],
        "zhvi_latest": df[latest],
    })
    out["zhvi_chg_pct"] = 100 * (out["zhvi_latest"] / out["zhvi_base"] - 1)
    out["zhvi_base_month"], out["zhvi_latest_month"] = base, latest
    out.to_csv(PROCESSED / "ca_zhvi.csv", index=False)
    return out


if __name__ == "__main__":
    build()
