"""
LEHD Origin-Destination Employment Statistics (LODES8), all jobs (JT00).

Commuting distance and reach into urban cores, by home county:
  * share of resident workers whose job is in a different county
  * share whose job is in an urban-core county
  * share commuting more than 50 miles (tract-centroid straight-line distance)
  * median one-way straight-line distance, miles

LODES blocks are aggregated to tract pairs before distance is computed, and
only county-level summaries are written out. LODES itself is noise-infused by
the Census Bureau for confidentiality.

Output: data/processed/ca_lodes.csv (one row per home county per year)
"""
import numpy as np
import pandas as pd

from etl.common import fetch, log
from etl.config import LODES_BASE_YEAR, LODES_LATEST_YEAR, PROCESSED, URLS

GAZ_TRACTS = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2023_Gazetteer/2023_gaz_tracts_06.txt"
LONG_COMMUTE_MI = 50


def tract_centroids() -> pd.DataFrame:
    g = pd.read_csv(fetch(GAZ_TRACTS), sep="\t", dtype={"GEOID": str})
    g.columns = [c.strip() for c in g.columns]
    return g.set_index("GEOID")[["INTPTLAT", "INTPTLONG"]]


def haversine_mi(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 3958.8 * 2 * np.arcsin(np.sqrt(a))


def tract_pairs(year: int) -> pd.DataFrame:
    path = fetch(URLS["lodes_od"].format(part="main", year=year))
    parts = []
    for chunk in pd.read_csv(path, usecols=["w_geocode", "h_geocode", "S000"],
                             dtype={"w_geocode": str, "h_geocode": str}, chunksize=2_000_000):
        chunk["w"] = chunk["w_geocode"].str[:11]
        chunk["h"] = chunk["h_geocode"].str[:11]
        parts.append(chunk.groupby(["h", "w"], as_index=False)["S000"].sum())
    return pd.concat(parts).groupby(["h", "w"], as_index=False)["S000"].sum()


def weighted_median(values, weights):
    order = np.argsort(values)
    v, w = values[order], weights[order]
    cum = np.cumsum(w)
    return v[np.searchsorted(cum, cum[-1] / 2)]


def build(urban_core_fips: set[str]) -> pd.DataFrame:
    cent = tract_centroids()
    out = []
    for year in (LODES_BASE_YEAR, LODES_LATEST_YEAR):
        tp = tract_pairs(year)
        tp = tp.join(cent, on="h").join(cent, on="w", rsuffix="_w").dropna()
        tp["miles"] = haversine_mi(tp.INTPTLAT, tp.INTPTLONG, tp.INTPTLAT_w, tp.INTPTLONG_w)
        tp["hc"], tp["wc"] = tp["h"].str[:5], tp["w"].str[:5]
        for hc, g in tp.groupby("hc"):
            jobs = g["S000"].to_numpy(float)
            total = jobs.sum()
            out.append({
                "fips": hc, "year": year, "resident_workers": total,
                "work_outside_county_pct": 100 * jobs[(g.wc != hc).to_numpy()].sum() / total,
                "work_in_urban_core_pct": 100 * jobs[g.wc.isin(urban_core_fips).to_numpy()].sum() / total,
                "commute_50mi_plus_pct": 100 * jobs[(g.miles > LONG_COMMUTE_MI).to_numpy()].sum() / total,
                "median_commute_mi": weighted_median(g["miles"].to_numpy(), jobs),
            })
        log.info("LODES %d: %d tract pairs", year, len(tp))
    df = pd.DataFrame(out)
    df.to_csv(PROCESSED / "ca_lodes.csv", index=False)
    return df


if __name__ == "__main__":
    t = pd.read_csv(PROCESSED / "ca_county_typology.csv", dtype={"fips": str})
    build(set(t.loc[t.typology == "Urban core", "fips"]))
