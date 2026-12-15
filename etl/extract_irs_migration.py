"""
IRS Statistics of Income (SOI) county-to-county migration.

For each tax-year pair we keep California-to-California county flows and each
county's total U.S. inflow. Fields:
  n1  = returns (≈ households), n2 = exemptions/individuals (≈ people),
  agi = adjusted gross income of movers, in $ thousands.

Privacy note: IRS already suppresses any county pair with fewer than 20
returns, folding them into "Other flows" rows, so the published file holds no
individual-level data. We only use aggregated county pairs.

Output: data/processed/ca_irs_county_flows.csv (long, one row per pair-year)
"""
import pandas as pd

from etl.common import fetch, log
from etl.config import IRS_POST_PERIOD, IRS_YEARS, PROCESSED, STATE_FIPS, URLS


def load_year(yy: str) -> pd.DataFrame:
    path = fetch(URLS["irs_inflow"].format(yy=yy))
    df = pd.read_csv(path, dtype=str, encoding="latin-1")
    df.columns = [c.lower() for c in df.columns]
    for c in ("n1", "n2", "agi"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    # Some vintages drop leading zeros ("6" instead of "06"); normalize.
    for c, w in (("y2_statefips", 2), ("y1_statefips", 2), ("y2_countyfips", 3), ("y1_countyfips", 3)):
        df[c] = df[c].str.strip().str.zfill(w)
    df = df[(df["y2_statefips"] == STATE_FIPS) & (df["y2_countyfips"] != "000")]
    df["dest"] = df["y2_statefips"] + df["y2_countyfips"]
    df["orig"] = df["y1_statefips"] + df["y1_countyfips"]
    # Real CA→CA county pairs (excludes summary codes 96/97/98 and non-movers)
    pairs = df[(df["y1_statefips"] == STATE_FIPS) & (df["orig"] != df["dest"])
               & (df["y1_countyfips"] != "000")].copy()
    pairs["flow_type"] = "ca_pair"
    # Total U.S. inflow (code 97, county 000) and out-of-state inflow (97/003 in newer files)
    tot = df[(df["y1_statefips"] == "97") & (df["y1_countyfips"] == "000")].copy()
    tot["orig"] = "US_TOTAL"
    tot["flow_type"] = "us_total_in"
    out = pd.concat([pairs, tot])
    out["year_pair"] = yy
    out["period"] = "post" if yy in IRS_POST_PERIOD else "pre"
    # IRS uses -1 for suppressed cells
    out.loc[out["n1"] < 0, ["n1", "n2", "agi"]] = pd.NA
    return out[["year_pair", "period", "orig", "dest", "flow_type", "n1", "n2", "agi"]]


def build() -> pd.DataFrame:
    flows = pd.concat([load_year(y) for y in IRS_YEARS], ignore_index=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    flows.to_csv(PROCESSED / "ca_irs_county_flows.csv", index=False)
    log.info("IRS flows: %d rows across %d year pairs", len(flows), flows.year_pair.nunique())
    return flows


if __name__ == "__main__":
    build()
