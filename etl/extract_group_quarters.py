"""
Incarcerated and other group-quarters population, by county.

Why it matters: the Census Bureau counts people in prisons and jails as
residents of the county where the facility is, not where they lived before.
When a state prison shrinks or closes, the Population Estimates Program books
the drop as *domestic out-migration* from that county. In small rural counties
this can swamp the real household moves.

Definitions used here
  * Incarcerated population = 2020 Census "correctional facilities for adults"
    (group-quarters code 101-106): state and federal prisons, local jails and
    other municipal confinement, correctional residential centers (halfway
    houses) and military disciplinary barracks. Immigration detention is
    counted in the same category. Measured on Census Day, April 1, 2020.
  * Juvenile facilities (group-quarters codes 201-203) are reported separately
    and NOT included in the incarcerated count.
  * Group-quarters change = change in the Population Estimates Program's total
    group-quarters population over each migration window (all GQ types: prisons,
    jails, nursing homes, college dorms, military barracks). PEP publishes no
    county series for correctional facilities alone, so this is the best
    public measure of change; in prison counties it is dominated by prisons.
  * Prison county = adult correctional population of at least 3% of residents
    in 2020.

Effect on the analysis
  * IRS SOI migration (the urban-core flow metrics) counts tax filers by
    their filing address, so incarcerated people are essentially absent from
    it. Those metrics need no adjustment.
  * Census PEP net domestic migration does include group-quarters moves, so we
    also publish netdom_ex_gq_*: net domestic migration minus the
    group-quarters change in the same window (an approximation; PEP routes
    group-quarters change through the migration component).

Sources
  * 2020 Census Redistricting Data (P.L. 94-171), table P5
  * Census PEP county totals, vintages 2020 (GQESTIMATES2015, 2019) and 2024
    (GQESTIMATES2020, 2024)

Output: data/processed/ca_group_quarters.csv (one row per county)
"""
import zipfile

import pandas as pd

from etl.common import fetch
from etl.config import PROCESSED, STATE_FIPS, URLS

PRISON_COUNTY_THRESHOLD_PCT = 3.0


def census_2020_p5() -> pd.DataFrame:
    """Table P5 for CA counties from the 2020 P.L. 94-171 summary file."""
    with zipfile.ZipFile(fetch(URLS["pl_2020"])) as z:
        geo = pd.read_csv(z.open("cageo2020.pl"), sep="|", header=None, dtype=str,
                          encoding="latin-1", usecols=[2, 7, 8])
        seg3 = pd.read_csv(z.open("ca000032020.pl"), sep="|", header=None, dtype=str)
    geo.columns = ["sumlev", "logrecno", "geoid"]
    geo = geo[geo.sumlev == "050"]
    # Segment 3: FILEID|STUSAB|CHARITER|CIFSN|LOGRECNO|P0050001..P0050010
    seg3 = seg3.iloc[:, 4:15]
    seg3.columns = ["logrecno"] + [f"P5_{i:03d}" for i in range(1, 11)]
    df = geo.merge(seg3, on="logrecno")
    df["fips"] = df.geoid.str[-5:]
    num = df.filter(like="P5_").apply(pd.to_numeric)
    return pd.DataFrame({
        "fips": df.fips,
        "gq_total_2020": num["P5_001"],
        "incarcerated_adult_2020": num["P5_003"],
        "juvenile_facility_2020": num["P5_004"],
        "nursing_facility_2020": num["P5_005"],
        "college_housing_2020": num["P5_008"],
        "military_quarters_2020": num["P5_009"],
    })


def pep_gq() -> pd.DataFrame:
    def read(url):
        d = pd.read_csv(fetch(url), dtype={"STATE": str, "COUNTY": str}, encoding="latin-1")
        d = d[(d.STATE == STATE_FIPS) & (d.COUNTY != "000")]
        d = d.copy()
        d["fips"] = d.STATE + d.COUNTY
        return d.set_index("fips")
    a, b = read(URLS["popest_2010s"]), read(URLS["popest_2020s"])
    out = pd.DataFrame(index=b.index)
    # Windows match the net-domestic-migration sums in extract_population.py
    out["gq_chg_2015_19"] = a["GQESTIMATES2019"] - a["GQESTIMATES2015"]
    out["gq_chg_2020_24"] = b["GQESTIMATES2024"] - b["GQESTIMATES2020"]
    out["gq_2024"] = b["GQESTIMATES2024"]
    return out.reset_index()


def build(pop: pd.DataFrame | None = None) -> pd.DataFrame:
    if pop is None:
        pop = pd.read_csv(PROCESSED / "ca_population.csv", dtype={"fips": str})
    df = census_2020_p5().merge(pep_gq(), on="fips").merge(
        pop[["fips", "pop_2015", "pop_2019", "netdom_2015_19", "netdom_2020_24"]], on="fips")
    total_2020 = pd.read_csv(fetch(URLS["popest_2020s"]), dtype={"STATE": str, "COUNTY": str},
                             encoding="latin-1").query("STATE == @STATE_FIPS and COUNTY != '000'")
    base = (total_2020.STATE + total_2020.COUNTY).to_frame("fips").assign(pop_base=total_2020.ESTIMATESBASE2020.values)
    df = df.merge(base, on="fips")
    df["incarcerated_pct_2020"] = 100 * df.incarcerated_adult_2020 / df.pop_base
    df["prison_county"] = df.incarcerated_pct_2020 >= PRISON_COUNTY_THRESHOLD_PCT
    df["netdom_ex_gq_2015_19"] = df.netdom_2015_19 - df.gq_chg_2015_19
    df["netdom_ex_gq_2020_24"] = df.netdom_2020_24 - df.gq_chg_2020_24
    df["netdom_ex_gq_rate_2015_19"] = 1000 * df.netdom_ex_gq_2015_19 / df.pop_2015 / 4
    df["netdom_ex_gq_rate_2020_24"] = 1000 * df.netdom_ex_gq_2020_24 / df.pop_2019 / 4
    df["gq_chg_rate_2020_24"] = 1000 * df.gq_chg_2020_24 / df.pop_2019 / 4
    out = df.drop(columns=["pop_2015", "pop_2019", "netdom_2015_19", "netdom_2020_24", "pop_base"])
    out.to_csv(PROCESSED / "ca_group_quarters.csv", index=False, float_format="%.3f")
    return out


if __name__ == "__main__":
    build()
