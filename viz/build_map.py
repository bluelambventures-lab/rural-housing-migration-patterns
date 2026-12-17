"""
Build the Blue Lamb Ventures interactive map (docs/index.html).

Reads the processed county panel and core→county flows, keeps only aggregated
county-level fields, and injects them into viz/template.html as JSON. The
result is a single self-contained HTML file (Leaflet from cdnjs, no map
tiles), suitable for GitHub Pages or any static host.
"""
import base64
import json

import geopandas as gpd
import pandas as pd

from etl.config import BADGE, DISCLAIMER, DOCS, PROCESSED, ROOT

# Fields shipped to the browser. Everything else in the panel stays in the CSV.
FIELDS = [
    "fips", "county", "typology", "rucc_2023", "pop_2024", "pop_2019",
    # Community
    "net_from_cores_per1k_post", "net_from_cores_per1k_pre", "net_from_cores_per1k_shift",
    "net_people_from_cores_post", "netdom_rate_2015_19", "netdom_rate_2020_24",
    "median_age_2024", "median_age_chg", "share_25_44_chg", "share_65plus_chg",
    "commute_50mi_plus_pct_2022", "commute_50mi_plus_pct_chg", "work_in_urban_core_pct_2022",
    "work_in_urban_core_pct_chg", "median_commute_mi_2022", "mean_commute_min", "bachelors_plus_pct",
    # Capital
    "net_agi_from_cores_musd_post", "net_agi_from_cores_musd_pre", "agi_per_return_in_from_cores_post",
    "median_hh_income", "median_home_value", "zhvi_latest", "zhvi_chg_pct", "price_to_income",
    "median_gross_rent", "rent_burden_30plus_pct", "pay_2024", "pay_chg_pct",
    # Technology
    "wfh_pct", "tech_emp_chg_pct", "tech_share_2024", "emp_chg_pct", "emp_2024",
    "top_gaining_sector", "top_gaining_sector_jobs", "unemployment_pct",
    # Demographics: race / ethnicity (PEP 2019 vs 2024) and languages at home (ACS 2020-24)
    "hispanic_pct_2024", "hispanic_pct_chg", "nh_white_pct_2024", "nh_white_pct_chg",
    "nh_asian_pct_2024", "nh_asian_pct_chg", "nh_black_pct_2024", "nh_black_pct_chg",
    "nh_aian_pct_2024", "nh_nhpi_pct_2024", "nh_multi_pct_2024", "nh_multi_pct_chg",
    "diversity_index_2024", "diversity_index_chg", "largest_group",
    "non_english_home_pct", "spanish_home_pct", "asian_pi_lang_home_pct", "limited_english_pct",
    "top_non_english_lang", "second_non_english_lang", "second_lang_home_pct",
    # Incarcerated / group-quarters population (2020 Census P5, PEP GQ estimates)
    "incarcerated_adult_2020", "incarcerated_pct_2020", "prison_county", "gq_chg_2020_24",
    "gq_chg_rate_2020_24", "netdom_ex_gq_rate_2020_24", "netdom_ex_gq_rate_2015_19",
]


def _clean(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, float):
        return None if pd.isna(v) else round(v, 2)
    return v


def build():
    gdf = gpd.read_file(PROCESSED / "ca_county_panel.geojson")
    gdf["fips"] = gdf["fips"].astype(str).str.zfill(5)
    pts = gdf.to_crs(3310).representative_point().to_crs(4326)
    cent = {f: [round(p.y, 4), round(p.x, 4)] for f, p in zip(gdf.fips, pts)}

    feats = []
    for _, r in gdf.iterrows():
        props = {k: _clean(r[k]) for k in FIELDS if k in r}
        props["pop_2024"] = int(r["pop_2024"])
        agi = r.get("net_agi_from_cores_musd_post")
        props["net_agi_per_res_post"] = None if pd.isna(agi) else round(agi * 1e6 / r["pop_2019"], 1)
        geom = json.loads(gpd.GeoSeries([r.geometry]).set_precision(0.001).to_json())["features"][0]["geometry"]
        feats.append({"type": "Feature", "properties": props, "geometry": geom})
    counties = {"type": "FeatureCollection", "features": feats}

    flows = pd.read_csv(PROCESSED / "ca_core_to_county_flows.csv", dtype={"orig": str, "dest": str})
    flows["orig"] = flows["orig"].str.zfill(5)
    flows["dest"] = flows["dest"].str.zfill(5)
    flows = flows[flows.net_people_per_year_post > 0]
    keep = pd.concat([flows.head(30), flows[flows.dest_typology == "Rural"].head(25)]).drop_duplicates()
    arcs = [{"o": r.orig, "d": r.dest, "on": r.orig_name, "dn": r.dest_name, "t": r.dest_typology,
             "n": round(r.net_people_per_year_post), "p": round(r.net_people_per_year_pre or 0),
             "a": cent[r.orig], "b": cent[r.dest]} for r in keep.itertuples()]

    summary = pd.read_csv(PROCESSED / "typology_summary.csv").set_index("typology")
    panel = pd.read_csv(PROCESSED / "ca_county_panel.csv", dtype={"fips": str})
    zmonth = panel["zhvi_latest_month"].dropna().iloc[0]

    def wavg(col, wt="pop_2019"):
        out = {}
        for t, d in panel.groupby("typology"):
            d = d[d[col].notna()]
            out[t] = round(float((d[col] * d[wt]).sum() / d[wt].sum()), 2)
        return out

    noncore = panel[panel.typology != "Urban core"]
    stats = {
        "agi_pre": round(noncore.net_agi_from_cores_musd_pre.sum()),
        "agi_post": round(noncore.net_agi_from_cores_musd_post.sum()),
        "ppl_pre": round(noncore.net_people_from_cores_pre.sum()),
        "ppl_post": round(noncore.net_people_from_cores_post.sum()),
        "rural_agi_pre": round(summary.loc["Rural", "net_agi_from_cores_musd_pre"]),
        "rural_agi_post": round(summary.loc["Rural", "net_agi_from_cores_musd_post"]),
        "rural_ppl_pre": round(summary.loc["Rural", "net_people_from_cores_pre"]),
        "rural_ppl_post": round(summary.loc["Rural", "net_people_from_cores_post"]),
        "core_netdom_pre": int(summary.loc["Urban core", "netdom_2015_19"]),
        "core_netdom_post": int(summary.loc["Urban core", "netdom_2020_24"]),
        "zmonth": zmonth,
        "rural_gq_chg": int(summary.loc["Rural", "gq_chg_2020_24"]),
        "rural_netdom_post": int(summary.loc["Rural", "netdom_2020_24"]),
        "by_type": {
            "netdom_rate_2015_19": wavg("netdom_rate_2015_19"),
            "netdom_rate_2020_24": wavg("netdom_rate_2020_24"),
            "netdom_ex_gq_rate_2020_24": wavg("netdom_ex_gq_rate_2020_24"),
            "zhvi_chg_pct": wavg("zhvi_chg_pct"),
            "price_to_income": wavg("price_to_income"),
            "wfh_pct": wavg("wfh_pct"),
            "commute_50mi_plus_pct_2022": wavg("commute_50mi_plus_pct_2022"),
            "work_in_urban_core_pct_chg": wavg("work_in_urban_core_pct_chg"),
            "median_age_chg": wavg("median_age_chg"),
            "emp_chg_pct": wavg("emp_chg_pct"),
            "tech_emp_chg_pct": wavg("tech_emp_chg_pct"),
            "diversity_index_chg": wavg("diversity_index_chg", "pop_2024"),
            "hispanic_pct_chg": wavg("hispanic_pct_chg", "pop_2024"),
            "nh_white_pct_chg": wavg("nh_white_pct_chg", "pop_2024"),
            "nh_asian_pct_chg": wavg("nh_asian_pct_chg", "pop_2024"),
            "non_english_home_pct": wavg("non_english_home_pct", "pop_2024"),
            "limited_english_pct": wavg("limited_english_pct", "pop_2024"),
        },
        "counts": summary["counties"].astype(int).to_dict(),
    }

    logo = base64.b64encode((ROOT / "assets" / "blv-lamb-256.png").read_bytes()).decode()
    logo_sm = base64.b64encode((ROOT / "assets" / "blv-lamb-128.png").read_bytes()).decode()
    html = (ROOT / "viz" / "template.html").read_text()
    for key, val in {
        "__COUNTIES__": json.dumps(counties, separators=(",", ":")),
        "__ARCS__": json.dumps(arcs, separators=(",", ":")),
        "__STATS__": json.dumps(stats, separators=(",", ":")),
        "__LOGO_SM__": f"data:image/png;base64,{logo_sm}",
        "__LOGO_HERO__": f"data:image/png;base64,{logo}",
        "__BADGE__": BADGE,
        "__DISCLAIMER__": DISCLAIMER,
    }.items():
        html = html.replace(key, val)
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(html)
    print(f"wrote {DOCS / 'index.html'} ({len(html) / 1024:.0f} KB)")


if __name__ == "__main__":
    build()
