"""
BLS Quarterly Census of Employment and Wages (QCEW), annual county averages.

Job prospects and industry shifts, 2019 vs. latest year:
  * total covered employment and average annual pay
  * private employment by NAICS supersector (own_code 5, agglvl 73)
  * "tech & knowledge" jobs = Information (NAICS 51) + Professional,
    Scientific & Technical Services (NAICS 54), private sector (agglvl 74)

Cells BLS suppresses for confidentiality (disclosure_code "N") are kept as
missing, never imputed.

Output: data/processed/ca_qcew.csv (one row per county),
        data/processed/ca_qcew_supersectors.csv (long)
"""
import pandas as pd

from etl.common import fetch, log
from etl.config import PROCESSED, QCEW_BASE_YEAR, QCEW_LATEST_YEAR, URLS

SUPERSECTORS = {
    "1011": "Natural resources & mining", "1012": "Construction", "1013": "Manufacturing",
    "1021": "Trade, transport & utilities", "1022": "Information", "1023": "Financial activities",
    "1024": "Professional & business services", "1025": "Education & health",
    "1026": "Leisure & hospitality", "1027": "Other services",
}
CA_COUNTY_FIPS = [f"06{c:03d}" for c in range(1, 116, 2)]


def load(year: int, fips: str) -> pd.DataFrame:
    path = fetch(URLS["qcew_area"].format(year=year, fips=fips), f"qcew/{year}_{fips}.csv")
    df = pd.read_csv(path, dtype={"area_fips": str, "own_code": str, "industry_code": str,
                                  "agglvl_code": str, "disclosure_code": str})
    df.loc[df["disclosure_code"] == "N", ["annual_avg_emplvl", "avg_annual_pay"]] = pd.NA
    return df


def summarize(df: pd.DataFrame) -> dict:
    tot = df[(df.own_code == "0") & (df.industry_code == "10")]
    tech = df[(df.own_code == "5") & (df.agglvl_code == "74") & df.industry_code.isin(["51", "54"])]
    priv = df[(df.own_code == "5") & (df.industry_code == "10")]
    return {
        "emp": tot["annual_avg_emplvl"].sum(min_count=1),
        "pay": tot["avg_annual_pay"].mean(),
        "private_emp": priv["annual_avg_emplvl"].sum(min_count=1),
        # if either sector is suppressed, the tech total is unknown
        "tech_emp": tech["annual_avg_emplvl"].sum(min_count=2) if len(tech) == 2 else pd.NA,
    }


def build():
    rows, sectors = [], []
    for fips in CA_COUNTY_FIPS:
        rec = {"fips": fips}
        for yr in (QCEW_BASE_YEAR, QCEW_LATEST_YEAR):
            df = load(yr, fips)
            for k, v in summarize(df).items():
                rec[f"{k}_{yr}"] = v
            ss = df[(df.own_code == "5") & (df.agglvl_code == "73") & df.industry_code.isin(SUPERSECTORS)]
            for _, r in ss.iterrows():
                sectors.append({"fips": fips, "year": yr, "supersector": SUPERSECTORS[r.industry_code],
                                "emp": r.annual_avg_emplvl})
        rows.append(rec)
    out = pd.DataFrame(rows)
    b, l = QCEW_BASE_YEAR, QCEW_LATEST_YEAR
    num = lambda c: pd.to_numeric(out[c], errors="coerce")
    out["emp_chg_pct"] = 100 * (num(f"emp_{l}") / num(f"emp_{b}") - 1)
    out["pay_chg_pct"] = 100 * (num(f"pay_{l}") / num(f"pay_{b}") - 1)
    out["tech_emp_chg_pct"] = 100 * (num(f"tech_emp_{l}") / num(f"tech_emp_{b}") - 1)
    out[f"tech_share_{l}"] = 100 * num(f"tech_emp_{l}") / num(f"private_emp_{l}")

    sec = pd.DataFrame(sectors)
    sec.to_csv(PROCESSED / "ca_qcew_supersectors.csv", index=False)
    # Biggest-gaining supersector per county (absolute jobs) = headline industry shift
    w = sec.pivot_table(index=["fips", "supersector"], columns="year", values="emp").dropna()
    w["gain"] = w[l] - w[b]
    top = w.reset_index().sort_values("gain", ascending=False).groupby("fips").head(1)
    out = out.merge(top[["fips", "supersector", "gain"]].rename(
        columns={"supersector": "top_gaining_sector", "gain": "top_gaining_sector_jobs"}), on="fips", how="left")
    out.to_csv(PROCESSED / "ca_qcew.csv", index=False)
    log.info("QCEW: %d counties", len(out))
    return out


if __name__ == "__main__":
    build()
