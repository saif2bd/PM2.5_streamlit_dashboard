# Metropolitan PM2.5 Air Quality and Monitoring Completeness Dashboard, 2021–2024

CCS3133 Information Visualisation — *Design and Development of an Interactive Data Visualization Dashboard for
Data-Driven Decision Making*. Domain: environment. Built with **Python, Streamlit and Plotly**.

## Overview

An interactive, multi-page dashboard of daily fine-particle (PM2.5) concentrations measured at **92 monitoring
sites** in the **10 US metropolitan areas** with the most eligible monitors (Philadelphia, Las Vegas, Phoenix,
Chicago, New York, San Francisco, Boston, Minneapolis, Pittsburgh, Cincinnati), **1 January 2021 – 31 December
2024**. It covers both pollution levels and the completeness and reliability of the monitoring record.

## Objectives

1. Compare PM2.5 levels between metros and over time.
2. Reveal seasonal patterns and unusual episodes.
3. Show where and when monitoring data are missing and how long the gaps last.
4. Make the preprocessing decisions (removals, flags) transparent.
5. Show how strongly nearby monitors agree, which tells analysts how well a neighbour can stand in for a missing day.

## Intended users and decisions supported

| User | Decisions supported |
|---|---|
| Environmental / air-quality analysts | Which metros and months need attention; whether averages are driven by a few extreme days; which neighbours could fill gaps |
| Monitoring-network managers | Which sites and metros have the most missing data or long outages; where maintenance or redundancy would help most |
| Report readers | A transparent, documented view of data provenance and processing before numbers are used |

The dashboard describes concentrations at fixed monitors. It does not estimate personal exposure, health effects or
causes of pollution episodes.

## Folder structure

```
ccs3133_streamlit_dashboard/
├── app.py                       # entry point: page config, shared sidebar filters, navigation
├── app_pages/                   # the six pages (routed by st.navigation in app.py)
│   ├── 1_Overview.py
│   ├── 2_Trends_and_Seasonality.py
│   ├── 3_Distribution_and_Comparison.py
│   ├── 4_Data_Quality_and_Missingness.py
│   ├── 5_Spatial_Relationships.py
│   └── 6_Dataset_Methods_and_Evaluation.py
├── src/
│   ├── config.py                # paths, data contracts, labels, colour system
│   ├── data_loader.py           # cached loading + schema/type validation
│   ├── filters.py               # FilterState, pure filter functions, sidebar widgets
│   ├── statistics.py            # descriptive stats, panel means, gaps, distance bands
│   ├── charts.py                # Plotly figure builders
│   ├── insights.py              # data-derived written findings
│   └── ui.py                    # layout helpers (captions, downloads, KPI context)
├── scripts/prepare_dashboard_data.py   # copies the data bundle from the project into data/
├── data/                        # local copies + MANIFEST.csv (checksums, rows, date ranges)
├── tests/                       # pytest: data contract, calculations, filters, charts, headless pages
├── .streamlit/config.toml       # light theme, headless server
├── team_info.toml               # team names / student IDs (to be completed by the team)
├── requirements.txt             # dashboard-only, pinned
├── README.md · DATA_PROVENANCE.md · RUBRIC_COVERAGE.md
```

The pages folder is called `app_pages/` rather than `pages/` on purpose: Streamlit auto-discovers a `pages/`
folder, and a page opened by URL would then run without the shared filters in `app.py`.

## Data source

- **US EPA AirData** daily summary files for PM2.5 local conditions (parameter 88101),
  https://aqs.epa.gov/aqsweb/airdata/download_files.html — 3,242,020 raw records with 29 variables in the four
  2021–2024 files (4,000,854 across the five files 2021–2025 that the project downloaded; 2025 rows were only
  counted, never analysed here).
- **EPA site register** (`aqs_sites`) for elevation, land use and location setting.
- **US Census Bureau CBSA delineation, July 2023** for metro membership.

The analytical dataset is **129,372 observed site-days** on a 134,412 site-day grid (coverage 96.25%). See
`DATA_PROVENANCE.md` for every copied file and its role.

## Preprocessing summary (done by the project notebook, documented in the dashboard)

| Issue | Treatment |
|---|---|
| Non-hourly summaries (24-hour / block averages) | Removed: only `Sample Duration = '1 HOUR'` daily summaries kept |
| Exceptional-event duplicates | 'Excluded' variant removed when the 'Included' reading exists |
| T640 measurement lineage | Original methods 236/238 removed; aligned 636/638 preferred over corrected 736/738 |
| Co-located / duplicate series | One reference series per site; exact duplicates checked (none found) |
| Invalid values / coordinates | Non-finite or outside [-10, 2000] µg/m³ and invalid coordinates checked (none found); non-contiguous-US sites removed |
| Insufficient daily support | Days with fewer than 18 hourly values removed |
| Co-located locations | Sites within 1 km of a more representative site removed |
| Outliers | **Flagged, not removed** (robust z > 5 within site-month, or neighbour disagreement) |
| Missing values | Kept as missing on a full site × date grid; gaps measured, never filled |
| Elevation recorded as 0 m (dashboard) | Treated as not recorded (placeholder) |

## Pages

| Page | Content |
|---|---|
| **Overview** | Title, purpose, source; 8 KPI cards; US site map (colour = mean PM2.5, size = coverage); ranked metro bar chart with medians; observed-vs-missing donut; dynamic key insights; metro table + CSV download |
| **Trends and seasonality** | Daily/weekly/monthly panel-mean lines (overlay ≤ 3 metros, small multiples otherwise); monthly reference panel with 95% CI and site counts; metro × month / year heatmap; dynamic findings |
| **Distribution and comparison** | Descriptive-statistics table (by metro, year or month); histogram (log option, zoom option, outlier flag); box plots by metro or month; frequency charts; site scatter (elevation / coverage / latitude by setting); metro correlation matrix |
| **Data quality and missingness** | Site × week missingness heatmap; missing share by metro; gap-length distribution; simultaneous gaps; preprocessing exclusions; hourly-support frequency; outlier summary; full preprocessing record |
| **Spatial relationships** | Distance vs correlation scatter with 25 km binned median and IQR; distance-band table; band × pair-type box plot; pair filters |
| **Dataset, methods and evaluation** | Dataset description; searchable data dictionaries with measurement levels; tool justification; visualisation rationale; data-derived major findings and limitations; effectiveness evaluation; provenance and team |

**Shared filters (sidebar):** metropolitan areas, date range, years, months, monitoring sites, include/exclude
flagged outliers, and Reset. They persist across pages and drive the KPIs, charts, tables, insights and downloads.
Page-level controls add time resolution, grouping, log scales, zoom, pair type and minimum overlap.

## Visualisation rationale (short)

Charts were chosen for the question each answers: ranked bars from zero for comparing levels, lines and small
multiples for change over time, heatmaps for two categorical axes, histograms and box plots for distributions,
scatter plots for relationships, a map for location. Ten metros cannot be told apart by colour, so metros are encoded
by position, labels and small multiples; hue is used for at most three series and always with a second cue (line
style, marker shape, pattern or printed values). The full table is on the *Dataset, methods and evaluation* page.

## Installation and running

Use the folder that contains `app.py` as the working directory.

**Windows (PowerShell)**

```powershell
cd ccs3133_streamlit_dashboard
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

**macOS / Linux**

```bash
cd ccs3133_streamlit_dashboard
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Streamlit prints a local URL (normally http://localhost:8501). Python 3.11 or newer is required; the pinned versions
were tested with Python 3.14.5 on Windows 11.

## Tests

```
python -m pytest -q
```

The tests check that every bundle file exists and matches its manifest checksum, the data contracts, date parsing,
unique site IDs, join completeness, agreement with the notebook (KPIs, metro statistics, reference panel, gap runs),
the statistics and filter functions, that chart builders return titled Plotly figures, and (headless, with
Streamlit's AppTest) that every page renders without exceptions with default, restrictive and empty filters.

## Known limitations

- Values are daily means at fixed monitors; they are not personal exposure and imply nothing about health effects.
- The 10 metros and 92 sites were chosen by monitor count and do not represent all US areas.
- No emission-source or weather data, so the dashboard shows when levels were high, not why.
- Site-pair correlations (2021–2023) and the monthly reference panel are fixed notebook exports; they do not respond
  to every filter (the pages say so).
- Light theme only; layouts target laptop and desktop screens; Plotly charts have limited screen-reader support.
- The project's imputation experiment had only been run in pilot mode, so no imputation results are shown.
- No formal usability study has been carried out.

## Replacing the data bundle

1. Re-run the project notebook so that `working/dashboard_data/` and `working/tables/` are up to date.
2. From this folder run `python scripts/prepare_dashboard_data.py` (or pass `--project-root PATH`).
3. Run `python -m pytest -q`. The tests that compare against the notebook's own tables will flag any contract change.

## Isolation

Everything for the dashboard lives in this folder. It reads only its own `data/` copies at runtime, uses relative
paths, and wrote nothing elsewhere in the PM2.5 project. Deleting `ccs3133_streamlit_dashboard/` leaves the project
exactly as it was.

## Team

Course and team details are read from `team_info.toml`. Member names and student IDs were not found in the project
files, so they are left blank there for the team to fill in.
#   P M 2 . 5 _ s t r e a m l i t _ d a s h b o a r d  
 