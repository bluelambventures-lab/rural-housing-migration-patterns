"""
Transform + load: join every source into one county-level panel and derive
the urban-core → rural migration metrics.

Outputs (all aggregated to county; no record-level data):
  data/processed/ca_county_panel.csv       one row per county, every metric
  data/processed/ca_core_to_county_flows.csv  urban-core → county net flows
  data/processed/ca_county_panel.geojson   panel + simplified geometry (map input)
  data/processed/typology_summary.csv      metrics rolled up by county type
"""
import pandas as pd

from etl import (extract_acs, extract_demographics, extract_group_quarters, extract_geography, extract_irs_migration, extract_lodes,
                 extract_population, extract_qcew, extract_zillow)
from etl.common import log
from etl.config import IRS_POST_PERIOD, IRS_PRE_PERIOD, PROCESSED


def core_flow_metrics(flows: pd.DataFrame, cores: set[str], pop: pd.DataFrame):
    """Net people and AGI moving from urban-core counties into each county."""
    p = flows[flows.flow_type == "ca_pair"].copy()
    n_years = {"pre": len(IRS_PRE_PERIOD), "post": len(IRS_POST_PERIOD)}

    # Pair-level annual averages by period
    pair = p.groupby(["period", "orig", "dest"])[["n1", "n2", "agi"]].sum().reset_index()
    pair[["n1", "n2", "agi"]] = pair[["n1", "n2", "agi"]].div(pair["period"].map(n_years), axis=0)

    from_core = pair[pair.orig.isin(cores)]
    to_core = pair[pair.dest.isin(cores)]
    inflow = from_core.groupby(["period", "dest"])[["n2", "agi", "n1"]].sum()
    outflow = to_core.groupby(["period", "orig"])[["n2", "agi", "n1"]].sum()
    inflow.index.names = outflow.index.names = ["period", "fips"]
    m = inflow.join(outflow, lsuffix="_in", rsuffix="_out", how="outer").fillna(0)
    m["net_people_from_cores"] = m["n2_in"] - m["n2_out"]
    m["net_agi_from_cores_musd"] = (m["agi_in"] - m["agi_out"]) / 1000  # $K → $M
    m["agi_per_return_in_from_cores"] = 1000 * m["agi_in"] / m["n1_in"].where(m["n1_in"] > 0)
    w = m[["net_people_from_cores", "net_agi_from_cores_musd", "agi_per_return_in_from_cores",
           "n2_in"]].unstack("period")
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    w = w.join(pop.set_index("fips")[["pop_2019"]])
    for per in ("pre", "post"):
        w[f"net_from_cores_per1k_{per}"] = 1000 * w[f"net_people_from_cores_{per}"] / w["pop_2019"]
    w["net_from_cores_per1k_shift"] = w["net_from_cores_per1k_post"] - w["net_from_cores_per1k_pre"]

    # Flow table for map arcs: core → non-core destinations, post period, net
    fc = from_core[from_core.period == "post"].set_index(["orig", "dest"])["n2"]
    tc = to_core[to_core.period == "post"].set_index(["dest", "orig"])["n2"]
    tc.index.names = ["orig", "dest"]
    net = fc.sub(tc, fill_value=0).rename("net_people_per_year_post").reset_index()
    net = net[~net.dest.isin(cores)]
    pre_fc = from_core[from_core.period == "pre"].set_index(["orig", "dest"])["n2"]
    pre_tc = to_core[to_core.period == "pre"].set_index(["dest", "orig"])["n2"]
    pre_tc.index.names = ["orig", "dest"]
    pre = pre_fc.sub(pre_tc, fill_value=0).rename("net_people_per_year_pre").reset_index()
    net = net.merge(pre, on=["orig", "dest"], how="left")
    return w.drop(columns="pop_2019").reset_index(), net


def build(run_extracts: bool = True):
    geo = extract_geography.build()
    cores = set(geo.loc[geo.typology == "Urban core", "fips"])
    if run_extracts:
        flows = extract_irs_migration.build()
        pop = extract_population.build()
        acs = extract_acs.build()
        qcew = extract_qcew.build()
        zhvi = extract_zillow.build()
        lodes = extract_lodes.build(cores)
        demo = extract_demographics.build()
        gq = extract_group_quarters.build(pop)
    else:
        rd = lambda n: pd.read_csv(PROCESSED / n, dtype={"fips": str, "orig": str, "dest": str})
        flows, pop, acs, qcew, zhvi, lodes, demo, gq = (rd(n) for n in (
            "ca_irs_county_flows.csv", "ca_population.csv", "ca_acs.csv",
            "ca_qcew.csv", "ca_zhvi.csv", "ca_lodes.csv", "ca_demographics.csv",
            "ca_group_quarters.csv"))

    core_m, net_pairs = core_flow_metrics(flows, cores, pop)

    lw = lodes.pivot(index="fips", columns="year")
    lw.columns = [f"{a}_{b}" for a, b in lw.columns]
    years = sorted(lodes.year.unique())
    for k in ("work_in_urban_core_pct", "commute_50mi_plus_pct", "median_commute_mi", "work_outside_county_pct"):
        lw[f"{k}_chg"] = lw[f"{k}_{years[-1]}"] - lw[f"{k}_{years[0]}"]

    panel = (geo.drop(columns="geometry")
             .merge(pop, on="fips", how="left")
             .merge(core_m, on="fips", how="left")
             .merge(acs, on="fips", how="left")
             .merge(qcew, on="fips", how="left")
             .merge(zhvi, on="fips", how="left")
             .merge(lw.reset_index(), on="fips", how="left")
             .merge(demo, on="fips", how="left")
             .merge(gq, on="fips", how="left"))
    panel = panel.sort_values("fips")
    panel.to_csv(PROCESSED / "ca_county_panel.csv", index=False, float_format="%.4f")

    names = geo.set_index("fips")["county"]
    net_pairs["orig_name"] = net_pairs.orig.map(names)
    net_pairs["dest_name"] = net_pairs.dest.map(names)
    net_pairs["dest_typology"] = net_pairs.dest.map(geo.set_index("fips")["typology"])
    net_pairs.sort_values("net_people_per_year_post", ascending=False).to_csv(
        PROCESSED / "ca_core_to_county_flows.csv", index=False, float_format="%.1f")

    # Typology roll-up (population-weighted where it matters)
    agg = panel.groupby("typology").agg(
        counties=("fips", "count"), pop_2019=("pop_2019", "sum"), pop_2024=("pop_2024", "sum"),
        netdom_2015_19=("netdom_2015_19", "sum"), netdom_2020_24=("netdom_2020_24", "sum"),
        gq_chg_2015_19=("gq_chg_2015_19", "sum"), gq_chg_2020_24=("gq_chg_2020_24", "sum"),
        netdom_ex_gq_2015_19=("netdom_ex_gq_2015_19", "sum"), netdom_ex_gq_2020_24=("netdom_ex_gq_2020_24", "sum"),
        incarcerated_adult_2020=("incarcerated_adult_2020", "sum"),
        net_people_from_cores_pre=("net_people_from_cores_pre", "sum"),
        net_people_from_cores_post=("net_people_from_cores_post", "sum"),
        net_agi_from_cores_musd_pre=("net_agi_from_cores_musd_pre", "sum"),
        net_agi_from_cores_musd_post=("net_agi_from_cores_musd_post", "sum"),
        emp_2019=("emp_2019", "sum"), emp_2024=("emp_2024", "sum"),
    )
    agg["pop_chg_pct"] = 100 * (agg.pop_2024 / agg.pop_2019 - 1)
    agg["emp_chg_pct"] = 100 * (agg.emp_2024 / agg.emp_2019 - 1)
    agg.to_csv(PROCESSED / "typology_summary.csv", float_format="%.2f")

    gj = geo[["fips", "geometry"]].copy()
    gj["geometry"] = gj.geometry.simplify(0.003, preserve_topology=True)
    gj.merge(panel, on="fips").to_file(PROCESSED / "ca_county_panel.geojson", driver="GeoJSON")
    log.info("Panel written: %d counties x %d columns", *panel.shape)
    return panel, net_pairs, agg


if __name__ == "__main__":
    import sys
    build(run_extracts="--no-extract" not in sys.argv)
