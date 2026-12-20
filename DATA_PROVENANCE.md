# Data provenance

The dashboard reads **only** the files in `data/`. They were copied (never moved) from the PM2.5 project folder by
`scripts/prepare_dashboard_data.py`, which verifies each copy's SHA-256 against its source and writes
`data/MANIFEST.csv` (source path, copied name, checksum, size, row and column counts, date range, role).

## Origin of the data

| Layer | Source |
|---|---|
| Raw measurements | US EPA AirData pre-generated daily summary files, PM2.5 local conditions (parameter 88101), `daily_88101_2021.zip` … `daily_88101_2025.zip`, from https://aqs.epa.gov/aqsweb/airdata/download_files.html |
| Site attributes | EPA `aqs_sites.zip` (elevation, land use, location setting) |
| Metro membership | US Census Bureau CBSA delineation file, July 2023 (`list1_2023.xlsx`) |
| Processing | The project notebook `PM25_Imputation_Study_Experiment.ipynb`, Parts 1–2 (ingest, filtering, T640 lineage resolution, cohort selection, outlier flags, EDA), which wrote `working/dashboard_data/` and `working/tables/` |

URLs and checksums of the raw files are in `data/source_manifest.csv` (a copy of the project's `data/raw/MANIFEST.csv`).

## Files copied

| Copied as (`data/`) | Project source | Rows × cols | Role in the dashboard |
|---|---|---|---|
| `sites.parquet` | `working/dashboard_data/sites.parquet` | 92 × 11 | Site metadata: map, metro join, site filter, scatter |
| `site_daily.parquet` | `working/dashboard_data/site_daily.parquet` | 134,412 × 6 | Main measure: daily PM2.5 on the full 2021-01-01 to 2024-12-31 site-day grid |
| `area_month.parquet` | `working/dashboard_data/area_month.parquet` | 480 × 6 | Monthly reference panel mean with 95% CI (Trends), metro correlation matrix |
| `missingness.parquet` | `working/dashboard_data/missingness.parquet` | 134,412 × 4 | Missingness heatmap, coverage, gap runs |
| `neighbour_pairs.parquet` | `working/dashboard_data/neighbour_pairs.parquet` | 10,478 × 5 | Spatial page (distance vs correlation) |
| `exclusions.csv` | `working/dashboard_data/exclusions.csv` | 30 × 4 | Preprocessing exclusions chart and log |
| `kpis.json` | `working/dashboard_data/kpis.json` | – | Cross-check of headline values (tests and Methods page) |
| `data_dictionary.csv` | `working/tables/data_dictionary.csv` | 32 × 6 | Raw-variable dictionary (types, measurement levels, roles) |
| `duplicate_classes.csv` | `working/tables/duplicate_classes.csv` | 3 × 3 | Duplicate classification in the preprocessing record |
| `eda_descriptives.csv` | `working/tables/eda_descriptives.csv` | 262 × 15 | Test oracle: dashboard statistics must equal the notebook's |
| `eda_natural_gaps.csv` | `working/tables/eda_natural_gaps.csv` | 1,070 × 4 | Test oracle: dashboard gap runs must equal the notebook's |
| `eda_simultaneous_gaps.csv` | `working/tables/eda_simultaneous_gaps.csv` | 10 × 5 | Simultaneous-gap table (Data quality) |
| `eda_freq_method.csv` | `working/tables/eda_freq_method.csv` | 10 × 6 | Method-code frequency chart |
| `eda_freq_event.csv` | `working/tables/eda_freq_event.csv` | 2 × 5 | Exceptional-event frequency table |
| `eda_freq_series_kind.csv` | `working/tables/eda_freq_series_kind.csv` | 3 × 5 | T640 series-kind frequency table |
| `cohort_metros.csv` | `working/tables/cohort_metros.csv` | 10 × 6 | Cohort selection table (Methods) |
| `raw_profile.json` | `outputs/phase1/phase1_profile.json` | – | Raw record and variable counts per EPA yearly file |
| `source_manifest.csv` | `data/raw/MANIFEST.csv` | 8 × 7 | Raw download URLs and checksums |

## Deliberately not used

- **`working/pilot/`** (all pilot experiment outputs). These come from a `PILOT_ONLY=True` dry run of the imputation
  experiment (Philadelphia and Las Vegas; train 2021, validate 2022, test 2023). They are not full results, so the
  dashboard shows none of them. No non-pilot run (`PILOT_ONLY=False`) had been completed when the dashboard was built.
- **`working/dashboard_data/coverage_2025_counts.csv`**: 2025 coverage counts. Not needed for the 2021–2024
  analysis and left out to avoid any suggestion that 2025 values are analysed.
- **Existing PNG figures** in `working/figures/`: every chart is rebuilt interactively from the data.

## 2025 rows

The raw 2025 file was row-counted at ingest, so `raw_profile.json` and the year-specific steps of `exclusions.csv`
contain 2025 **row counts**. No 2025 PM2.5 value exists in any copied table (`site_daily`, `missingness` and
`area_month` end on 2024-12-31; a test checks this), and the exclusions chart excludes 2025 rows by default.

## Dashboard-side data handling

The copied files are never modified. At load time the dashboard only:

- zero-pads site IDs to 9 characters and parses dates;
- derives short metro names from CBSA titles (e.g. "Minneapolis-St. Paul-Bloomington, MN-WI" → "Minneapolis");
- keeps one direction of cohort–cohort neighbour pairs (the export lists them in both directions);
- treats a site elevation of exactly 0 m as not recorded (10 sites, including inland Las Vegas and Pittsburgh sites).

## Refreshing the bundle

Run from the dashboard folder (reads the parent project, writes only `data/`):

```
python scripts/prepare_dashboard_data.py
```

If any source is missing, the script lists it and copies nothing.
