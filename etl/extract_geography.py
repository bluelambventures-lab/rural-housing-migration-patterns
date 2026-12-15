"""
County geography + urban/rural typology.

Sources
  * Census cartographic boundary file, counties 1:500k (TIGER/GENZ 2023)
  * USDA ERS Rural-Urban Continuum Codes 2023

Output: data/processed/ca_county_typology.csv, data/processed/ca_counties.geojson
"""
import geopandas as gpd
import pandas as pd

from etl.common import fetch, log
from etl.config import PROCESSED, STATE_FIPS, URBAN_CORE_DENSITY, URLS

SQ_M_PER_SQ_MI = 2_589_988.11


def load_counties() -> gpd.GeoDataFrame:
    shp = fetch(URLS["tiger_counties"])
    gdf = gpd.read_file(f"zip://{shp}")
    gdf = gdf[gdf["STATEFP"] == STATE_FIPS].copy()
    gdf["fips"] = gdf["GEOID"]
    gdf["county"] = gdf["NAME"]
    gdf["land_sq_mi"] = gdf["ALAND"] / SQ_M_PER_SQ_MI
    return gdf[["fips", "county", "land_sq_mi", "geometry"]].to_crs(4326)


def load_rucc() -> pd.DataFrame:
    path = fetch(URLS["rucc_2023"])
    df = pd.read_csv(path, dtype={"FIPS": str}, encoding="latin-1")
    df = df[df["FIPS"].str.startswith(STATE_FIPS)]
    wide = df.pivot_table(index="FIPS", columns="Attribute", values="Value", aggfunc="first")
    out = pd.DataFrame({
        "fips": wide.index,
        "rucc_2023": pd.to_numeric(wide["RUCC_2023"]).astype(int).values,
        "rucc_desc": wide["Description"].values,
        "pop_2020": pd.to_numeric(wide["Population_2020"]).values,
    })
    return out.reset_index(drop=True)


def classify(row) -> str:
    if row.rucc_2023 == 1 and row.density_2020 >= URBAN_CORE_DENSITY:
        return "Urban core"
    if row.rucc_2023 >= 4:
        return "Rural"
    return "Suburban / small metro"


def build() -> gpd.GeoDataFrame:
    gdf = load_counties().merge(load_rucc(), on="fips", how="left")
    gdf["density_2020"] = gdf["pop_2020"] / gdf["land_sq_mi"]
    gdf["typology"] = gdf.apply(classify, axis=1)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    cols = ["fips", "county", "rucc_2023", "rucc_desc", "pop_2020", "land_sq_mi", "density_2020", "typology"]
    gdf[cols].sort_values("fips").to_csv(PROCESSED / "ca_county_typology.csv", index=False)
    log.info("Typology counts: %s", gdf["typology"].value_counts().to_dict())
    return gdf


if __name__ == "__main__":
    build()
