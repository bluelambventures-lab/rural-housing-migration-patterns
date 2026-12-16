"""
Race / ethnicity and languages spoken at home, by county.

Sources
  * Census Population Estimates, county characteristics by race and Hispanic
    origin (cc-est2019-alldata, cc-est2024-alldata): July 2019 vs. July 2024,
    so the shift lines up with the migration windows.
  * ACS 5-year 2020-2024, table C16001 "Language spoken at home for the
    population 5 years and over" (with English-ability detail). The Census
    Bureau records languages, not dialects; this is the closest public measure.

Groups are mutually exclusive: Hispanic or Latino (any race), then
non-Hispanic White, Black, Asian, American Indian / Alaska Native, Native
Hawaiian / Pacific Islander, and two or more races.

Output: data/processed/ca_demographics.csv (one row per county)
"""
import pandas as pd

from etl.common import fetch
from etl.config import ACS_VINTAGE, PROCESSED, STATE_FIPS, URLS

RACE_GROUPS = {
    "hispanic": "H", "nh_white": "NHWA", "nh_black": "NHBA", "nh_asian": "NHAA",
    "nh_aian": "NHIA", "nh_nhpi": "NHNA", "nh_multi": "NHTOM",
}
RACE_LABELS = {
    "hispanic": "Hispanic or Latino", "nh_white": "White", "nh_black": "Black",
    "nh_asian": "Asian", "nh_aian": "American Indian / Alaska Native",
    "nh_nhpi": "Pacific Islander", "nh_multi": "Two or more races",
}
# C16001 language groups: first line number of each (total, then +1 "very
# well", +2 "less than very well")
LANG_GROUPS = {
    "Spanish": 3, "French, Haitian or Cajun": 6, "German or West Germanic": 9,
    "Russian, Polish or other Slavic": 12, "Other Indo-European": 15, "Korean": 18,
    "Chinese": 21, "Vietnamese": 24, "Tagalog (incl. Filipino)": 27,
    "Other Asian & Pacific Island": 30, "Arabic": 33, "Other languages": 36,
}
ASIAN_PI_LANGS = ["Korean", "Chinese", "Vietnamese", "Tagalog (incl. Filipino)", "Other Asian & Pacific Island"]


def race_shares(url: str, year_code: int) -> pd.DataFrame:
    df = pd.read_csv(fetch(url), dtype={"STATE": str, "COUNTY": str}, encoding="latin-1")
    df = df[(df.STATE == STATE_FIPS) & (df.YEAR == year_code) & (df.AGEGRP == 0)].copy()
    df["fips"] = df.STATE + df.COUNTY
    df = df.set_index("fips")
    out = pd.DataFrame(index=df.index)
    for k, code in RACE_GROUPS.items():
        out[k] = 100 * (df[f"{code}_MALE"] + df[f"{code}_FEMALE"]) / df["TOT_POP"]
    return out


def build() -> pd.DataFrame:
    r19 = race_shares(URLS["popest_race_2010s"], 12)  # 7/1/2019
    r24 = race_shares(URLS["popest_race_2020s"], 6)   # 7/1/2024
    out = pd.DataFrame(index=r24.index)
    for k in RACE_GROUPS:
        out[f"{k}_pct_2024"] = r24[k]
        out[f"{k}_pct_chg"] = r24[k] - r19[k]
    shares = r24[list(RACE_GROUPS)]
    out["largest_group"] = shares.idxmax(axis=1).map(RACE_LABELS)
    # Diversity index: chance two random residents are in different groups (0-100)
    out["diversity_index_2024"] = 100 * (1 - ((shares / 100) ** 2).sum(axis=1))
    out["diversity_index_chg"] = out["diversity_index_2024"] - 100 * (1 - ((r19[list(RACE_GROUPS)] / 100) ** 2).sum(axis=1))

    # Languages (ACS C16001)
    path = fetch(URLS["acs_table"].format(vintage=ACS_VINTAGE, table="c16001"))
    keep = [c[c["GEO_ID"].str.startswith(f"0500000US{STATE_FIPS}")]
            for c in pd.read_csv(path, sep="|", dtype=str, chunksize=200_000)]
    lang = pd.concat(keep)
    lang["fips"] = lang["GEO_ID"].str[-5:]
    lang = lang.set_index("fips")
    e = lambda n: pd.to_numeric(lang[f"C16001_E{n:03d}"], errors="coerce")
    total = e(1)
    out["non_english_home_pct"] = 100 * (total - e(2)) / total
    out["spanish_home_pct"] = 100 * e(3) / total
    out["asian_pi_lang_home_pct"] = 100 * sum(e(LANG_GROUPS[g]) for g in ASIAN_PI_LANGS) / total
    out["limited_english_pct"] = 100 * sum(e(n + 2) for n in LANG_GROUPS.values()) / total
    by_lang = pd.DataFrame({g: e(n) for g, n in LANG_GROUPS.items()})
    out["top_non_english_lang"] = by_lang.idxmax(axis=1)
    second = by_lang.apply(lambda r: r.drop(r.idxmax()).idxmax(), axis=1)
    out["second_non_english_lang"] = second
    out["second_lang_home_pct"] = 100 * by_lang.apply(lambda r: r.drop(r.idxmax()).max(), axis=1) / total

    out = out.reset_index()
    out.to_csv(PROCESSED / "ca_demographics.csv", index=False, float_format="%.3f")
    return out


if __name__ == "__main__":
    build()
