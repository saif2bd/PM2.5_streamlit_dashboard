"""F. Dataset, methods, findings and evaluation."""
import pandas as pd
import streamlit as st

from src import config as C
from src import data_loader as L
from src import filters as F
from src import statistics as S
from src import ui

fs, ALL = ui.context()
sites, daily, grid, pairs, excl = (L.load_sites(), L.load_site_daily(), L.load_missingness(), L.load_pairs(),
                                   L.load_exclusions())
raw = L.raw_profile_summary()
dic = L.load_table("data_dictionary")
kpis = L.load_json("kpis")

ui.page_header("Dataset, methods and evaluation",
               "What the data are, how they were prepared, why the dashboard is designed this way, what it shows, "
               "and how well it supports decisions. Numbers on this page use the full study data (2021–2024, all "
               "metros) and do not change with the sidebar filters.")

tabs = st.tabs(["Dataset", "Data dictionary", "Tools", "Visualisation rationale", "Major findings",
                "Effectiveness evaluation", "Provenance and team"])

# ---------------------------------------------------------------- 1 dataset
with tabs[0]:
    obs_all = daily[daily["is_observed"]]
    n_raw_study = int(raw.loc[raw["year"].between(2021, 2024), "rows"].sum())
    n_raw_all = int(raw["rows"].sum())
    n_vars_raw = int(raw["columns"].iloc[0])
    daily_vars = dic[~dic["name"].str.contains(r"\(aqs_sites\)")]
    n_loaded = int((daily_vars["dtype"] != "not loaded").sum())
    n_states = sites["site_id"].str[:2].nunique()
    c = st.columns(4)
    c[0].metric("Raw daily records, 2021–2024", f"{n_raw_study:,}", border=True,
                help="Rows in the four EPA yearly files used for analysis.")
    c[1].metric("Raw variables per record", f"{n_vars_raw}", border=True,
                help=f"{n_loaded} loaded for analysis; {n_vars_raw - n_loaded} not loaded (see dictionary).")
    c[2].metric("Analysed site-days (observed)", f"{len(obs_all):,}", border=True,
                help=f"On a grid of {len(daily):,} site-days ({daily['site_id'].nunique()} sites × {daily['date'].nunique():,} days).")
    c[3].metric("Cohort sites / metros / states", f"{len(sites)} / {sites['metro'].nunique()} / {n_states}",
                border=True)
    st.markdown(f"""
**Main source.** US Environmental Protection Agency (EPA) **AirData** pre-generated daily summary files for
PM2.5 local conditions (parameter code 88101), downloaded from
`https://aqs.epa.gov/aqsweb/airdata/download_files.html`, plus the EPA site register (`aqs_sites`) for elevation,
land use and location setting.

**Metro definition.** US Census Bureau Core-Based Statistical Area (CBSA) delineation file, July 2023
(`list1_2023.xlsx`). Metro membership comes from this file, not from the older CBSA names inside the EPA files.

**Study period and scope.** Daily values from **1 January 2021 to 31 December 2024**, for the **{sites['metro'].nunique()}
metropolitan areas** with the most eligible monitoring locations: {", ".join(ALL)}. Monitors lie in
{n_states} states of the contiguous United States.

**Size.** The four yearly files hold **{n_raw_study:,} raw records** with **{n_vars_raw} variables** each. After
preprocessing, the analytical dataset is **{len(obs_all):,} observed site-days** from **{len(sites)} cohort sites**
(coverage {grid['available'].mean():.2%} of the site × day grid). A further {pairs.loc[pairs['pair_type'] == 'Cohort–donor', 'site_b'].nunique():,}
non-cohort monitors within 500 km appear only as correlation partners on the *Spatial relationships* page.

**About 2025.** The project also downloaded the 2025 file ({int(raw.loc[raw['year'] == 2025, 'rows'].sum()):,} rows;
{n_raw_all:,} raw rows across 2021–2025). Its rows were counted at ingest for the exclusion log, but **no 2025 PM2.5
value is analysed or shown in this dashboard**.
""")
    st.markdown("**Raw records per EPA yearly file**")
    rt = raw.assign(used=raw["year"].map(lambda y: "Analysed (2021–2024)" if y <= 2024 else "Row count only"))
    st.dataframe(rt.rename(columns={"file": "File", "year": "Year", "rows": "Rows", "columns": "Variables",
                                    "used": "Use in dashboard"}), hide_index=True, width="stretch",
                 column_config={"Rows": st.column_config.NumberColumn("Rows", format="localized"),
                                "Year": st.column_config.NumberColumn("Year", format="%d")})
    st.markdown("**Cohort selection** (metros ranked by eligible monitoring locations; the top 10 were selected)")
    cm = L.load_table("cohort_metros")
    st.dataframe(cm[["rank", "cbsa_title", "cbsa_code", "n_locations"]].rename(columns={
        "rank": "Rank", "cbsa_title": "CBSA title (Census 2023)", "cbsa_code": "CBSA code",
        "n_locations": "Eligible locations"}), hide_index=True, width="stretch")
    st.caption(f"Cross-check with the notebook's KPI export: {kpis.get('n_sites')} sites, {kpis.get('n_site_days'):,} "
               f"site-days, coverage {kpis.get('coverage_pct')}%, mean {kpis.get('mean_pm25')} µg/m³ "
               f"({kpis.get('date_min')} to {kpis.get('date_max')}).")

# ---------------------------------------------------------------- 2 dictionary
DASH_VARS = pd.DataFrame([
    ["site_id", "AQS site identifier (state + county + site number, 9 digits)", "string", "Nominal", "Key; map and table labels", "420910013"],
    ["metro", "Metropolitan area (first principal city of the CBSA title)", "category", "Nominal", "Grouping; filter", "Philadelphia"],
    ["cbsa_code", "Census CBSA code of the metro", "string", "Nominal", "Join key", "37980"],
    ["date", "Calendar date of the daily summary (local standard time)", "date", "Interval", "Time axis; date filter", "2021-01-01"],
    ["pm25", "Daily mean PM2.5 concentration (µg/m³), the 'Arithmetic Mean' of the reference series", "float", "Ratio", "Main measure", "11.06"],
    ["obs_count", "Hourly values behind the daily mean (18–24 after the support rule)", "integer", "Ratio (discrete)", "Data-quality frequency", "24"],
    ["flag_outlier", "True if robust z > 5 within site-month or neighbour disagreement", "boolean", "Nominal (binary)", "Outlier filter and summaries", "False"],
    ["is_observed / available", "True if the site-day has a valid daily value", "boolean", "Nominal (binary)", "Coverage, missingness", "True"],
    ["gap_len", "Length (days) of the missing run a missing day belongs to; 0 if observed", "integer", "Ratio", "Gap analysis", "7"],
    ["lat, lon", "Site latitude / longitude (decimal degrees)", "float", "Interval", "Map; distances", "39.9228, -75.1868"],
    ["elevation", "Site elevation (m above mean sea level); exactly 0 m is treated as not recorded (placeholder)", "float", "Ratio", "Scatter (site attribute)", "333.0"],
    ["land_use", "Predominant land use within 1/4 mile", "category", "Nominal", "Hover detail", "Residential"],
    ["setting", "Location setting (urban and center city, suburban, rural)", "category", "Ordinal", "Scatter grouping", "Suburban"],
    ["coverage_pct", "Share of the site's 2021–2024 days with a valid value (%)", "float", "Ratio", "Map marker size", "97.9"],
    ["panel_mean", "Mean of site-month means in a metro-month (≥ 20 days per site, ≥ 3 sites)", "float", "Ratio", "Trend with CI", "6.47"],
    ["ci_low, ci_high", "t-based 95% confidence interval of panel_mean", "float", "Ratio", "CI band", "5.69, 7.26"],
    ["n_sites", "Sites contributing to a metro-month panel mean", "integer", "Ratio (discrete)", "Hover; reliability", "8"],
    ["distance_km", "Great-circle distance between two sites (km)", "float", "Ratio", "Spatial scatter x-axis", "12.4"],
    ["correlation", "Pearson r of the two sites' daily PM2.5 (2021–2023 overlap)", "float", "Interval (−1 to 1)", "Spatial scatter y-axis", "0.92"],
    ["n_overlap", "Days both sites observed (≥ 100)", "integer", "Ratio (discrete)", "Pair filter; hover", "1015"],
    ["rows_removed / sites_removed", "Records / sites removed by a preprocessing step", "integer", "Ratio", "Exclusions chart", "426325"],
], columns=["Variable", "Description", "Data type", "Measurement level", "Analytical role", "Example value"])

with tabs[1]:
    q = st.text_input("Search variables", placeholder="e.g. date, nominal, outlier", key="dict_q")
    st.markdown("**Raw EPA AirData variables** (from the project's data dictionary)")
    raw_dic = dic.rename(columns={"name": "Variable", "description": "Description", "dtype": "Data type",
                                  "measurement_level": "Measurement level", "role": "Analytical role",
                                  "example": "Example value"})
    raw_dic["Measurement level"] = raw_dic["Measurement level"].str.capitalize()
    raw_dic = raw_dic.fillna("")

    def search(df: pd.DataFrame) -> pd.DataFrame:
        if not q:
            return df
        return df[df.astype(str).apply(lambda r: r.str.contains(q, case=False, regex=False)).any(axis=1)]

    st.table(search(raw_dic).set_index("Variable"))
    st.markdown("**Variables of the analytical dataset used by the dashboard**")
    st.table(search(DASH_VARS).set_index("Variable"))
    lv = raw_dic["Measurement level"].str.split(" ").str[0].value_counts()
    st.caption("Measurement levels of the raw variables: " + ", ".join(f"{k} {v}" for k, v in lv.items())
               + ". 'Not loaded' variables were read for checks only or dropped as redundant.")
    ui.download(DASH_VARS, "Download analytical data dictionary (CSV)", "analytical_data_dictionary.csv", "dl_dict")

# ---------------------------------------------------------------- 3 tools
with tabs[2]:
    st.markdown("""
| Tool | Why it fits this project |
|---|---|
| **Python + pandas + PyArrow** | The preprocessing pipeline is already in Python; the dashboard reads its Parquet exports directly with typed columns (dates, booleans, nullable integers) and fast columnar loading. |
| **Streamlit** | Turns Python analysis code into a multi-page web app with built-in widgets (multiselect, date range, toggles), shared session state so filters persist across pages, `st.cache_data` so each file is loaded and validated once, and simple deployment (one command locally, or Streamlit Community Cloud). |
| **Plotly** | Interactive charts with hover details, zoom, pan, legend toggling and PNG export; supports maps (Scattergeo with the Albers USA projection, no tokens or tile servers), heatmaps, box plots with precomputed statistics, and WebGL scatter for ~10,000 points. |
| **pytest + Streamlit AppTest** | Automated checks of the data contract, calculations, filters, chart builders and every page rendering headlessly. |
""")

# ---------------------------------------------------------------- 4 rationale
RAT = pd.DataFrame([
    ["Site map (Overview)", "Where are the monitors, which have high PM2.5 or poor coverage?", "Geographic position matters for pollution and for gap filling", "Position = location; colour = mean PM2.5; size = coverage", "Hover, zoom, filters"],
    ["Ranked bar (Overview)", "Which metros are highest and lowest?", "Bars from zero allow accurate length comparison; ranking speeds reading", "Length = mean; diamond = median", "Hover, filters"],
    ["Donut (Overview)", "How complete is the record?", "Part-to-whole with only two parts", "Angle = share observed / missing", "Hover, filters"],
    ["Time-series lines (Trends)", "How does PM2.5 change over time?", "Lines show continuity and peaks; small multiples avoid 10 overlapping colours", "x = time; y = panel mean", "Daily/weekly/monthly switch, hover, zoom, filters"],
    ["CI panel (Trends)", "How certain are the monthly means?", "A band shows uncertainty without clutter", "Line = mean; band = 95% CI", "Hover with site count, filters"],
    ["Heatmap (Trends)", "Which months / years are high in which metro?", "Compact matrix for two categorical axes", "Cell colour + printed value", "Month/year switch, hover"],
    ["Histogram (Distribution)", "What is the shape of daily PM2.5?", "Shows skew and tail", "x = PM2.5 bins; y = site-days; colour = outlier flag", "Log scale, zoom to 99.5th percentile, filters"],
    ["Box plot (Distribution)", "How do spread and extremes differ by metro or month?", "Five-number summary per group", "Box/whisker positions; × = maximum", "Metro/month switch, focus toggle"],
    ["Frequency bars (Distribution, Quality)", "How common are missing days, outlier flags, method codes, hourly support levels?", "Counts of categories", "Bar length", "Hover, filters"],
    ["Site scatter (Distribution)", "Is site mean PM2.5 related to elevation, coverage or latitude?", "Relationship between two quantitative variables", "x = attribute; y = mean; hue + shape = setting", "Attribute selector, hover"],
    ["Correlation matrix (Distribution)", "Do metros rise and fall together?", "Pairwise r for many variables at once", "Diverging colour + printed r", "Hover, filters"],
    ["Missingness heatmap (Quality)", "Where and when are data missing?", "Site × time grid exposes outage streaks", "Colour = share missing", "Week/month switch, hover, filters"],
    ["Gap-length bars (Quality)", "Are gaps short or long?", "Binned lengths are easier to read than a skewed histogram", "Bar length", "Days/gaps switch, filters"],
    ["Exclusions bar (Quality)", "Which preprocessing steps removed most data?", "Ranked horizontal bars fit long step names", "Bar length (log option)", "2025 toggle, log toggle, hover reason"],
    ["Distance–correlation scatter (Spatial)", "Does similarity fall with distance?", "Two quantitative variables plus a binned median trend", "x = km; y = r; line = binned median", "Pair-type and overlap filters, hover"],
    ["Band box plot (Spatial)", "How does r vary within distance bands and pair types?", "Compares distributions of grouped data", "Box positions; colour = pair type", "Hover, legend toggling"],
], columns=["Visualisation", "Analytical question", "Why this chart type", "Main encoding", "Interaction"])
with tabs[3]:
    st.table(RAT.set_index("Visualisation"))
    st.caption("Colour rule: ten metros cannot be told apart reliably by hue (especially with colour-vision "
               "deficiency), so metros are encoded by position, labels and small multiples. Hue is used for at most "
               "three series at once, always paired with a line style, marker shape, pattern or printed value.")

# ---------------------------------------------------------------- 5 findings
with tabs[4]:
    full = F.FilterState(metros=ALL)
    o = F.filter_daily(daily, full, "observed")
    ms = S.metro_summary(o, grid)
    cal = S.calendar_matrix(o, "metro", "month", ALL)
    mon = cal.mean(axis=0)
    ts = S.panel_series(o, "MS")
    pk = ts.loc[ts["panel_mean"].idxmax()]
    yr = S.calendar_matrix(o, "metro", "year", ALL).mean(axis=0)
    runs = S.gap_runs(grid)
    bands = S.distance_band_summary(pairs)
    rho = S.spearman(pairs["distance_km"], pairs["correlation"])
    a = S.describe(o["pm25"])
    hi, lo = ms.iloc[0], ms.iloc[-1]
    wc = ms.sort_values("coverage_pct").iloc[0]
    exs = excl[excl["ingest_year"].isna() | (excl["ingest_year"] <= 2024)].groupby("stage")["rows_removed"].sum()
    FIND = pd.DataFrame([
        ["Metro levels", f"Mean daily PM2.5 ranges from {lo['mean']:.2f} µg/m³ ({lo['metro']}) to {hi['mean']:.2f} µg/m³ "
         f"({hi['metro']}).", "Differences between metros are a few µg/m³; all metro means are within the same order of magnitude."],
        ["Skewed distribution", f"Overall mean {a['Mean']:.2f} vs median {a['Median']:.2f} µg/m³; skewness {a['Skewness']:.1f}; "
         f"maximum {a['Max']:.1f} µg/m³.", "Rare very high days pull averages up; medians and percentiles describe a typical day better."],
        ["Seasonality", f"Calendar-month means (averaged over metros) peak in {C.MONTH_NAMES[int(mon.idxmax()) - 1]} "
         f"({mon.max():.2f}) and are lowest in {C.MONTH_NAMES[int(mon.idxmin()) - 1]} ({mon.min():.2f} µg/m³).",
         "Monitoring and communication resources could be planned around the high months; the data do not show causes."],
        ["Episodes", f"Highest monthly panel mean: {pk['metro']}, {pk['period']:%B %Y} ({pk['panel_mean']:.2f} µg/m³).",
         "Single months can dominate annual averages; episode months should be examined separately."],
        ["Year to year", "Mean of metro means by year: " + ", ".join(f"{int(y)} {v:.2f}" for y, v in yr.items()) + " µg/m³.",
         "Four years are too few to call a trend."],
        ["Completeness", f"{grid['available'].mean():.2%} of site-days observed; lowest metro coverage {wc['metro']} "
         f"({wc['coverage_pct']:.1f}%); longest gap {int(runs['length'].max())} days.",
         "The record is largely complete, but a few long outages hold a large share of missing days and need gap-aware methods."],
        ["Outliers", f"{int(o['flag_outlier'].sum()):,} site-days ({o['flag_outlier'].mean():.2%}) flagged; kept in all analyses by default.",
         "Flags mark days to check, not errors to delete."],
        ["Spatial similarity", f"Median r {bands.iloc[0]['Median r']:.2f} below 25 km vs {bands.iloc[-1]['Median r']:.2f} at "
         f"300–500 km; Spearman ρ(distance, r) = {rho:.2f}.", "Nearby monitors are strong candidates to estimate missing days; distant ones are not."],
        ["Preprocessing", f"Largest removal: '{exs.idxmax()}' ({int(exs.max()):,} rows, 2021–2024 files and pooled later steps).",
         "Most removed rows are alternative summary types, not lost measurements."],
    ], columns=["Topic", "Measured result", "Interpretation"])
    st.table(FIND.set_index("Topic"))
    st.markdown("""
**Limitations**
- Values are daily means at fixed monitors. They describe ambient concentrations at those locations, not what any
  person breathed, and say nothing about health effects.
- Ten metros and 92 sites were selected by monitor count; results do not represent all US cities or rural areas.
- The dataset carries no information on emission sources or weather, so the dashboard cannot explain why a month was high.
- Correlations between sites use 2021–2023 only (the project's development years) and are fixed exports.
- The imputation experiment in the project notebook was run only in pilot mode at the time this dashboard was built,
  so no imputation results are shown here.
""")

# ---------------------------------------------------------------- 6 evaluation
with tabs[5]:
    st.markdown("""
This is a self-evaluation against the project brief by the team, using the information-design criteria taught in
the course. **No formal usability study with external users has been carried out.**

| Criterion | Assessment |
|---|---|
| **Decision support** | Answers the brief's questions directly: which metros are high or low (ranked bar, map), when levels rise (trend, heatmap), how reliable the record is (coverage, gaps, CI widths), and which neighbours could fill gaps (distance–correlation). Each analytical page ends with data-derived findings that update with the filters. |
| **Information design** | Overview first, then detail on demand (expanders, hover, downloads). Bars start at zero; box plots and histograms say when an axis is zoomed and how many values lie outside it. Units (µg/m³) on every PM2.5 axis; each chart has a source or method caption. |
| **Filters** | Metro and date-range filters, plus year, month, site and outlier filters, act on KPIs, charts, tables, insights and downloads, and persist across pages. Fixed exports (reference panel, pair correlations, notebook frequency tables) are labelled as not responding to every filter. An empty selection shows a warning instead of an error. |
| **Navigation and readability** | Six pages in two labelled sections; consistent header → filter summary → charts → findings → tables order on every page; wide layout with responsive columns. |
| **Performance** | Files are loaded and validated once and cached; daily data are aggregated before plotting; box plots use precomputed statistics instead of drawing ~130,000 points; the 9,000+ point scatter uses WebGL. |
| **Accessibility** | Colour-blind-checked palette with at most three hues per chart, each paired with dashes, marker shapes, patterns or printed values; single-hue sequential scales; hover text and downloadable tables give a non-visual route to every number. Not tested with screen readers; Plotly charts have limited screen-reader support. |
| **Limitations** | Light theme only; charts are not tuned for phones; some context tables are static; no user testing. |
| **Improvements with more data** | Meteorology and smoke/fire data to explain episodes; more metros and years; 2025 results and imputation-method comparisons once the full (non-pilot) experiment has run; population data to relate concentrations to people potentially affected. |
""")

# ---------------------------------------------------------------- 7 provenance + team
with tabs[6]:
    st.markdown("**Files in this dashboard's data bundle** (copied, never moved, from the PM2.5 project by "
                "`scripts/prepare_dashboard_data.py`)")
    man = L.load_table("manifest")
    st.dataframe(man[["copied_as", "source", "rows", "columns", "date_range", "sha256", "role"]], hide_index=True,
                 width="stretch")
    st.markdown("**Raw source files** (download URLs and checksums recorded by the project)")
    st.dataframe(L.load_table("source_manifest")[["filename", "url", "sha256"]], hide_index=True, width="stretch")
    st.info("The project's imputation experiment outputs (`working/pilot/`) come from a PILOT_ONLY dry run "
            "(Philadelphia and Las Vegas; train 2021, validate 2022, test 2023). They are not full results and are "
            "deliberately excluded from this dashboard.", icon=":material/info:")
    team = ui.team_info()
    members = [m for m in team.get("members", []) if m.get("name")]
    st.markdown(f"**Course:** {team.get('course_code', 'CCS3133')} {team.get('course_name', 'Information Visualisation')}"
                f" · **Team:** {team.get('team_name') or 'not set'}")
    if members:
        st.dataframe(pd.DataFrame(members), hide_index=True)
    else:
        st.caption("Team member names and student IDs are not configured yet. Add them to `team_info.toml` in the "
                   "dashboard folder.")
