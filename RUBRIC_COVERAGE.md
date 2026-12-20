# Rubric coverage

Status key: **Done** = implemented, rendered and covered by automated tests (headless page rendering plus the
calculation and data tests). Page names refer to the dashboard's navigation; "Methods" = *Dataset, methods and
evaluation*.

## 1. Dataset description

| Requirement | Page | Component | Source table | Status |
|---|---|---|---|---|
| Dataset source | Overview; Methods → Dataset | Source statement; source paragraph | `source_manifest.csv` | Done |
| Number of raw records | Methods → Dataset | KPI "Raw daily records, 2021–2024" (3,242,020) + per-file table | `raw_profile.json` | Done |
| Number of variables | Methods → Dataset | KPI "Raw variables per record" (29), loaded count in help | `raw_profile.json`, `data_dictionary.csv` | Done |
| Variable descriptions | Methods → Data dictionary | Raw and analytical dictionaries (searchable) | `data_dictionary.csv` | Done |
| Data types | Methods → Data dictionary | "Data type" column | `data_dictionary.csv` | Done |
| Measurement levels | Methods → Data dictionary | "Measurement level" column + level counts | `data_dictionary.csv` | Done |

## 2. Data preprocessing

| Issue | Page | Component | Source table | Status |
|---|---|---|---|---|
| Missing values | Data quality | Missingness heatmap, missing by metro, gap lengths, preprocessing record | `missingness.parquet` | Done |
| Duplicate records | Data quality | Preprocessing record (exact duplicates; duplicate-series classes) | `exclusions.csv`, `duplicate_classes.csv` | Done |
| Incorrect / invalid values | Data quality | Preprocessing record (validity range; negative-value note in Distribution insights) | `exclusions.csv` | Done |
| Inconsistent formats | Data quality | Preprocessing record (dates, zero-padded codes, Event Type 'None') | notebook rules | Done |
| Outliers | Data quality; Distribution | Outlier share chart + table; histogram flag; outlier filter | `site_daily.parquet` | Done |
| Invalid observations | Data quality | Exclusions chart (daily support < 18 h, non-hourly summaries, coordinates) | `exclusions.csv` | Done |
| Methods used for each issue | Data quality | Preprocessing record: issue, detection, treatment, reason | `exclusions.csv`, `duplicate_classes.csv` | Done |

## 3. Exploratory data analysis

| Method | Page | Component | Status |
|---|---|---|---|
| Descriptive statistics | Distribution | Table (count, mean, median, SD, min, Q1, Q3, IQR, max, skewness) by metro / year / month | Done |
| Frequency analysis | Distribution; Data quality | Observed vs missing, outlier flag, method code, hourly support, event type, series kind | Done |
| Histograms | Distribution | Daily PM2.5 histogram (log / zoom, flagged overlay) | Done |
| Box plots | Distribution; Spatial | By metro / calendar month; by distance band × pair type | Done |
| Scatter plots | Distribution; Spatial | Site attribute vs mean PM2.5; distance vs correlation | Done |
| Correlation analysis | Distribution; Spatial | Metro correlation matrix; distance–correlation with Spearman ρ | Done |
| Distribution analysis | Distribution | Histogram, box plots, skewness, written findings | Done |
| Written interpretation | Every analytical page | Data-derived "Key insights / findings" boxes; Methods → Major findings | Done |

## 4. At least six meaningful visualisations — 21 Plotly charts

| # | Visualisation | Page |
|---|---|---|
| 1 | US monitoring-site map | Overview |
| 2 | Ranked mean PM2.5 bar chart (with medians) | Overview |
| 3 | Observed vs missing donut | Overview |
| 4 | Panel-mean time series (overlay / small multiples) | Trends |
| 5 | Monthly reference panel with 95% CI | Trends |
| 6 | Metro × month / year heatmap | Trends |
| 7 | Daily PM2.5 histogram | Distribution |
| 8 | Box plot by metro / month | Distribution |
| 9 | Observed vs missing frequency bar | Distribution |
| 10 | Outlier-flag frequency bar | Distribution |
| 11 | Method-code frequency bar | Distribution |
| 12 | Site attribute vs mean PM2.5 scatter | Distribution |
| 13 | Metro correlation matrix | Distribution |
| 14 | Site × week missingness heatmap | Data quality |
| 15 | Missing share by metro bar | Data quality |
| 16 | Gap-length distribution bar | Data quality |
| 17 | Preprocessing exclusions bar | Data quality |
| 18 | Hourly-support (Observation Count) frequency bar | Data quality |
| 19 | Outlier share by metro bar | Data quality |
| 20 | Distance vs correlation scatter with binned median | Spatial |
| 21 | Correlation by distance band × pair type box plot | Spatial |

## 5. Interactive dashboard

| Requirement | Implementation | Status |
|---|---|---|
| ≥ 5 interactive visualisations | 21 Plotly charts with hover, zoom, pan, legend toggling and PNG export; most also respond to filters | Done |
| ≥ 2 functional filters | Metro multiselect and date range (plus years, months, sites, outlier toggle, reset), shared across pages | Done |
| Correct titles | Descriptive title on every chart (tested) | Done |
| Axis labels and PM2.5 units | "PM2.5 (µg/m³)" on every concentration axis; units in hovers and tables | Done |
| Legends | Legend whenever two or more series share a chart; colour never the only cue | Done |
| Professional layout | Wide layout, consistent page structure, bordered KPI cards, captions | Done |
| Clear navigation | Six pages in two labelled sidebar sections; clean URLs | Done |
| Findings and interpretations | Dynamic insight boxes; Methods → Major findings (measured vs interpretation) | Done |
| Effectiveness evaluation | Methods → Effectiveness evaluation (honest; no usability study claimed) | Done |
| Downloads | CSV downloads of filtered summaries on every analytical page | Done |
| Empty-filter handling | Warning instead of error on every page (tested) | Done |

## Restrictions honoured

| Rule | How |
|---|---|
| Main period labelled 2021–2024 | Title, sidebar, captions; analysis tables end 2024-12-31 (tested) |
| No 2025 PM2.5 values | None in the bundle; 2025 appears only as raw row counts, labelled as such |
| Pilot outputs not presented as results | `working/pilot/` not copied; Methods page states why |
| No synthetic data | All values come from the copied project files |
| Project isolation | Everything inside `ccs3133_streamlit_dashboard/`; project files verified unchanged by checksum |

## Left for the team

| Item | Where |
|---|---|
| Team member names and student IDs | `team_info.toml` |
