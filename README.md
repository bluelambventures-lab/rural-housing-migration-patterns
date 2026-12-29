<p align="center">
  <a href="https://bluelambventures-lab.github.io/rural-housing-migration-patterns/"><img src="docs/preview.png" alt="California map of net movers out of urban cores by county" width="900"></a>
</p>
<h3 align="center"><a href="https://bluelambventures-lab.github.io/rural-housing-migration-patterns/">Open the live map →</a></h3>

<p align="center">
  <img src="assets/blv-lamb.png" alt="Blue Lamb Ventures" width="120">
</p>

<h1 align="center">Blue Lamb Ventures · California Urban-to-Rural Migration</h1>
<p align="center"><b>Technology • Capital • Community</b></p>

A reproducible, county-level look at how people and household income moved out of
California's urban cores after 2019, and how that lines up with jobs, industry
shifts, housing costs, commuting distance and age. Every number is rebuilt from
public federal data by the ETL scripts in this repo.

**Interactive map:** [`docs/index.html`](docs/index.html) (turn on GitHub Pages from `/docs` to host it).

> *Illustrative visualization by Blue Lamb Ventures. Data aggregated/anonymized to protect client privacy.*

---

## Privacy shield

- **Public data only.** No client, deal-flow, LP/GP or proprietary data is used or stored.
- **County aggregates only.** Every committed file is at county or county-pair level. LODES block records are rolled up to tracts in memory and only county summaries are written.
- **Source-side suppression is respected.** IRS withholds county pairs under 20 households and BLS withholds small cells; these stay *missing* ("Not published") and are never imputed.
- **Raw downloads are gitignored** (`data/raw/`), as are `.env` files and any `data/client/` or `data/private/` folder, so a client dataset dropped in later can't be committed by accident.

## What the data shows

| | 2015–19 | 2019–23 | Change |
|---|---:|---:|---:|
| Net people per year leaving the 9 urban cores for other CA counties (IRS) | 101,400 | 115,600 | **+14%** |
| Net household income (AGI) per year moving with them, nominal | $3.6B | $6.9B | **+91%** |
| …of which to the 21 rural counties | $239M | $404M | +69% |
| Urban-core net domestic migration, all destinations (Census PEP, 2015–19 vs 2020–24) | −680K | −1.28M | 1.9× |

- **Capital follows the movers.** People leaving the cores rose modestly, but the income they carried nearly doubled. Households arriving in Nevada County from the cores report about $172K average AGI, against a local median household income of about $90K.
- **Most of the move is to the exurban ring, with the Sierra foothills leading the rural counties.** The largest flows run Los Angeles → San Bernardino/Riverside and Bay Area → San Joaquin. Per resident, the top rural gainers are Amador, Calaveras, Nevada, Mono and Tuolumne.
- **Housing is the pull.** Since December 2019, mid-tier home values rose about 40% in the cores and 44% in suburban counties, against 19% in rural ones (Zillow ZHVI, population-weighted).
- **Remote work makes it possible, and long commutes are the cost.** 32% of rural resident workers commute more than 50 miles (straight-line, LODES 2022), against 12% in the cores, and the share of rural workers with a job in an urban core rose 1.8 points from 2019.
- **Industry is shifting.** Where BLS publishes it, tech and knowledge jobs (NAICS 51 + 54) grew 5% in rural counties from 2019 to 2024 and fell 1.4% in the cores.
- **Demographics.** The cores' median age rose 1.4 years from 2019 to 2024. The rural median barely moved (+0.1).
- **Race and ethnicity.** Rural counties diversified fastest: their diversity index rose 3.1 points from 2019 to 2024, against 0.5 in the cores. The White (non-Hispanic) share fell in every county type. Hispanic shares grew most outside the cores (+2.7 points rural), and Asian shares grew most inside them (+1.8).
- **Languages.** 16% of rural residents speak a language other than English at home, against 48% in the cores, and 5% speak English less than very well (19% in the cores). Spanish is the most common non-English language in all 58 counties. The Census records languages, not dialects.

Population-weighted figures come from `data/processed/ca_county_panel.csv` and `typology_summary.csv`.

## County typology

| Type | Rule | Counties |
|---|---|---:|
| Urban core | USDA RUCC 2023 = 1 and ≥ 750 people per sq. mi. (Alameda, Contra Costa, Los Angeles, Orange, Sacramento, San Diego, San Francisco, San Mateo, Santa Clara) | 9 |
| Suburban / small metro | Every other metro county (RUCC 1–3) | 28 |
| Rural | Nonmetro, RUCC 4–9 | 21 |

The density floor is 750 rather than 1,000 so San Diego, whose large backcountry pulls its density down, counts with the other coastal cores. It is set in `etl/config.py`.

## Data sources

| Theme | Source | Vintage | Script |
|---|---|---|---|
| Migration and capital | [IRS SOI county-to-county migration](https://www.irs.gov/statistics/soi-tax-stats-migration-data) | Filing years 2015–2023 | `etl/extract_irs_migration.py` |
| Population, age | [Census Population Estimates](https://www.census.gov/programs-surveys/popest.html) | Vintages 2020 and 2024 | `etl/extract_population.py` |
| Race and ethnicity | Census Population Estimates, county characteristics by race and Hispanic origin | July 2019 and July 2024 | `etl/extract_demographics.py` |
| Incarcerated and group-quarters population | 2020 Census P.L. 94-171 table P5; Census PEP group-quarters estimates | April 2020; 2015–2024 | `etl/extract_group_quarters.py` |
| Languages spoken at home | ACS 5-year table C16001 (with English ability) | 2020–2024 | `etl/extract_demographics.py` |
| Housing, income, commute time, remote work | [ACS 5-year, table-based summary file](https://www.census.gov/programs-surveys/acs/data/summary-file.html) | 2020–2024 | `etl/extract_acs.py` |
| Jobs, pay, industry | [BLS QCEW](https://www.bls.gov/cew/) county annual averages | 2019, 2024 | `etl/extract_qcew.py` |
| Home values | [Zillow ZHVI](https://www.zillow.com/research/data/), county, mid-tier | Dec 2019 → latest month | `etl/extract_zillow.py` |
| Commuting distance | [LEHD LODES8](https://lehd.ces.census.gov/data/) origin-destination, all jobs | 2019, 2022 | `etl/extract_lodes.py` |
| Rural / urban codes | [USDA ERS Rural-Urban Continuum Codes](https://www.ers.usda.gov/data-products/rural-urban-continuum-codes) | 2023 | `etl/extract_geography.py` |
| Boundaries | [Census cartographic boundary files](https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html) | 2023, 1:500k | `etl/extract_geography.py` |

No API keys are needed. The ACS comes from the Census summary files instead of the Census API, which now requires a key.

## Repository layout

```
├── run_pipeline.py            # one command: pull → transform → map
├── Makefile                   # make install / data / map / all / clean
├── requirements.txt
├── etl/
│   ├── config.py              # URLs, vintages, study windows, typology rule, brand palette
│   ├── common.py              # cached downloader with retries
│   ├── extract_geography.py   # county shapes + USDA RUCC → typology
│   ├── extract_irs_migration.py
│   ├── extract_population.py
│   ├── extract_acs.py
│   ├── extract_qcew.py
│   ├── extract_zillow.py
│   ├── extract_lodes.py
│   ├── extract_demographics.py  # race/ethnicity + languages at home
│   ├── extract_group_quarters.py  # incarcerated + group-quarters population
│   └── build_panel.py         # joins everything, derives core→county metrics
├── viz/
│   ├── template.html          # branded Leaflet map template
│   └── build_map.py           # injects aggregated data → docs/index.html
├── data/
│   ├── raw/                   # download cache (gitignored)
│   └── processed/             # county-level outputs (committed)
├── docs/index.html            # the interactive map (GitHub Pages)
└── assets/                    # Blue Lamb Ventures logo + palette
```

## Run it

```bash
pip install -r requirements.txt
python run_pipeline.py            # ~1 minute after downloads; ~500 MB of raw files are cached in data/raw/
python run_pipeline.py --refresh  # re-download every source
python run_pipeline.py --no-extract  # rebuild the panel and map from data/processed only
```

To move to newer releases, change the vintages at the top of `etl/config.py` (for example add `"2324"` to `IRS_POST_PERIOD` when the IRS publishes it).

## Outputs

| File | Grain | What's in it |
|---|---|---|
| `ca_county_panel.csv` / `.geojson` | County | Every metric below, plus typology (123 columns) |
| `ca_core_to_county_flows.csv` | Core → county pair | Net people per year, 2015–19 and 2019–23 |
| `ca_irs_county_flows.csv` | County pair × year | IRS CA→CA flows (returns, people, AGI) |
| `typology_summary.csv` | County type | Roll-ups of population, migration, AGI and jobs |
| `ca_qcew_supersectors.csv` | County × supersector × year | Private employment by NAICS supersector |
| `ca_acs.csv`, `ca_population.csv`, `ca_demographics.csv`, `ca_group_quarters.csv`, `ca_qcew.csv`, `ca_zhvi.csv`, `ca_lodes.csv` | County | Per-source extracts |

Key derived fields: `net_from_cores_per1k_post` (net movers from urban cores per 1,000 residents a year), `net_agi_from_cores_musd_post` ($M a year), `agi_per_return_in_from_cores_post`, `zhvi_chg_pct`, `price_to_income`, `wfh_pct`, `tech_emp_chg_pct`, `commute_50mi_plus_pct_2022`, `work_in_urban_core_pct_chg`, `median_age_chg`, `hispanic_pct_2024` / `_chg` (and the other race groups), `diversity_index_2024` / `_chg`, `non_english_home_pct`, `spanish_home_pct`, `limited_english_pct`, `top_non_english_lang`. `_pre` means filing years 2015–2019 and `_post` means 2019–2023.

## Caveats

- **IRS covers tax filers only** and misses people who don't file. Pairs under 20 households are suppressed, so Alpine, Modoc, Sierra and Trinity have no published core flows.
- **AGI is nominal.** Consumer prices rose about 11% between the midpoints of the two windows (CPI-U, 2017 to 2021), so in real terms the income shift is about +73%, not +91%.
- **Prisons count where they are.** See [Incarcerated population](#incarcerated-population) below. Census estimates of net domestic migration include prison changes; the IRS flows don't.
- **Commute distance is straight-line** between home and work tract centers, not road miles. LODES jobs are counted at the employer's reporting address.
- **Language groups are broad.** ACS county files group smaller languages, so "Other Indo-European" (Punjabi, Hindi, Farsi and others) and "Other Asian & Pacific Island" hide a lot of detail. Language is a 2020–24 snapshot, not a change.
- **ACS 2020–2024 is a five-year average** covering the pandemic years, so it is a snapshot, not a change.

## Incarcerated population

The Census counts people in prisons and jails as residents of the county where they are held. When a prison shrinks, Census population estimates book the drop as people moving out of that county, which can swamp real household moves in a small rural county.

| Term | Definition | Source |
|---|---|---|
| Adults in prisons and jails (`incarcerated_adult_2020`) | Census group-quarters type "correctional facilities for adults" on April 1, 2020: state and federal prisons, local jails and other municipal confinement, correctional residential centers (halfway houses), military disciplinary barracks and immigration detention. **Juvenile facilities are excluded** and reported separately (`juvenile_facility_2020`). | 2020 Census P.L. 94-171, table P5 |
| Share of residents (`incarcerated_pct_2020`) | Adults in prisons and jails ÷ April 2020 population base | Same, with Census PEP base |
| Prison county (`prison_county`) | Adults in prisons and jails ≥ 3% of residents. Seven counties qualify: Lassen (26.5%), Del Norte (10.1%), Amador (10.0%), Kings (9.0%), Tuolumne (5.1%), Imperial (4.1%), Madera (3.9%). | Derived |
| Group-quarters change (`gq_chg_2015_19`, `gq_chg_2020_24`) | Change in the total group-quarters population over each migration window, all types (prisons, jails, nursing homes, college dorms, military barracks). Census publishes no yearly county series for prisons alone, so this is the closest public measure; in prison counties it is mostly prisons. | Census PEP vintages 2020 and 2024 |
| Net domestic migration excluding group quarters (`netdom_ex_gq_*`) | Net domestic migration minus the group-quarters change in the same window. This is an approximation, because Census routes group-quarters change through the migration component. | Derived |

**What it changes:**
- From 2020 to 2024, rural group quarters fell by 4,657 people, about half of the rural counties' 9,464 net domestic loss. Lassen alone fell by 3,218. Excluding group quarters, the rural rate is −1.4 per 1,000 a year instead of −2.8.
- Amador and Kings did not lose group-quarters population in 2020–24, so their migration figures aren't being pulled down by prisons in that window.
- **The IRS-based urban-core flow metrics are not affected.** IRS counts tax filers by filing address, so incarcerated people are essentially absent.

The script is `etl/extract_group_quarters.py`.

## Showing it to clients

This repo is a template for any "where are people and money moving, and why" question. Swap the state FIPS in `etl/config.py`, or join a client's own portfolio data at county or tract level (aggregated first, per the privacy shield), and the same pipeline shows where a fund's capital, a lender's book or a housing developer's pipeline sits against migration, jobs and affordability.

---

<p align="center"><sub>Powered by Blue Lamb Ventures | Technology • Capital • Community<br>
Illustrative visualization by Blue Lamb Ventures. Data aggregated/anonymized to protect client privacy.</sub></p>
