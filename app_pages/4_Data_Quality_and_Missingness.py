"""D. Data quality and missingness."""
import pandas as pd
import streamlit as st

from src import charts as Ch
from src import config as C
from src import data_loader as L
from src import filters as F
from src import insights as I
from src import statistics as S
from src import ui

fs, ALL = ui.context()
daily, grid, excl = L.load_site_daily(), L.load_missingness(), L.load_exclusions()

ui.page_header("Data quality and missingness",
               "Where and when monitoring data are missing, how long gaps last, what preprocessing removed or "
               "flagged, and why.")
ui.filter_banner(fs, ALL)

g = F.filter_grid(grid, fs)
if g.empty:
    ui.empty_warning()
    st.stop()
order = [m for m in ALL if m in set(g["metro"])]

# ---------------------------------------------------------------- missingness map
st.subheader("Where are the gaps?")
res = st.segmented_control("Heatmap resolution", ["Week", "Month"], default="Week", key="mh_res") or "Week"
mat = S.missing_heatmap_matrix(g, "W" if res == "Week" else "M")
mat = mat.reindex(sorted(mat.index, key=lambda s: (order.index(s.split(" · ")[0]), s)))
fig = Ch.heatmap(mat, f"Share of missing days per site and {res.lower()}", res + " starting", None,
                 z_label="Share<br>missing", fmt=".0%", hover_z="Missing: %{z:.0%} of days", show_text=False,
                 x_ticktext=[f"{c:%Y-%m-%d}" for c in mat.columns], height=max(380, 13 * len(mat) + 160),
                 colorscale=[[0, "#ffffff"], [0.001, C.SEQ[0]], [1, C.SEQ[-1]]], zmin=0, zmax=1)
fig.update_xaxes(type="date", tickformat="%b %Y")
fig.update_xaxes(tickvals=None)
fig.update_yaxes(tickfont={"size": 9})
ui.chart(fig, "Rows = monitoring sites grouped by metro (label: metro · site ID). White = complete; darker blue = more "
              "days missing in that period. Long dark streaks are multi-week outages.", key="mheat")

m1, m2 = st.columns(2)
with m1:
    mm = g.groupby("metro").agg(site_days=("available", "size"), missing_days=("available", lambda s: int((~s).sum())))
    mm["missing_pct"] = mm["missing_days"] / mm["site_days"] * 100
    mm = mm.reset_index().sort_values("missing_pct")
    ui.chart(Ch.bar(mm, "metro", "missing_pct", "Missing site-days by metro", "Metro", "Missing site-days (%)",
                    "<b>%{y}</b><br>Missing: %{x:.2f}%<br>Missing site-days: %{customdata[0]:,}",
                    horizontal=True, text_fmt=".1f", customdata=["missing_days"],
                    height=max(320, 36 * len(mm) + 110)),
             "Share of site-days without a valid daily value. Value labels are percentages.", key="mmetro")
with m2:
    runs = S.gap_runs(g)
    gl = S.gap_length_table(runs)
    view = st.segmented_control("Count", ["Missing site-days", "Number of gaps"], default="Missing site-days",
                                key="gap_view") or "Missing site-days"
    ycol = "missing_days" if view == "Missing site-days" else "gaps"
    ui.chart(Ch.bar(gl, "band", ycol, "Gap-length distribution", "Length of consecutive missing run",
                    view, "%{x}: %{y:,}", text_fmt=",", height=380),
             "A gap is a run of consecutive missing days at one site, cut at the edges of the selected period.",
             key="gaplen")

simul = L.load_table("eda_simultaneous_gaps")
simul = simul[simul["metro"].isin(fs.metros)]
if not simul.empty:
    st.markdown("**Simultaneous gaps** (notebook table, full 2021–2024, not filtered by date): share of a metro's "
                "missing site-days on which at least one other site in the same metro was also missing.")
    st.dataframe(simul[["metro", "missing_site_days", "share_simultaneous", "max_sites_missing_same_day"]]
                 .rename(columns={"metro": "Metro", "missing_site_days": "Missing site-days",
                                  "share_simultaneous": "Share simultaneous",
                                  "max_sites_missing_same_day": "Max sites missing on one day"}),
                 hide_index=True, width="stretch",
                 column_config={"Share simultaneous": st.column_config.ProgressColumn(
                     "Share simultaneous", format="percent", min_value=0, max_value=1)})

# ---------------------------------------------------------------- preprocessing
st.subheader("What did preprocessing remove?")
st.caption("The exclusion log covers the raw ingest of the EPA yearly files. Year-specific filter steps (1.4) are "
           "listed per file; later steps (1.5–1.9) pool all ingested years. The 2025 file was only row-counted at "
           "ingest: its PM2.5 values are not analysed anywhere in this dashboard.")
e1, e2 = st.columns([1, 1])
inc25 = e1.toggle("Include 2025 ingest rows in year-specific steps", value=False, key="ex25")
logx = e2.toggle("Log-scale axis", value=True, key="exlog")
ex = excl if inc25 else excl[excl["ingest_year"].isna() | (excl["ingest_year"] <= 2024)]
agg = ex.groupby("stage", sort=False).agg(rows_removed=("rows_removed", "sum"), sites_removed=("sites_removed", "sum"),
                                          reason=("reason", "first")).reset_index()
nz = agg[agg["rows_removed"] > 0].sort_values("rows_removed")
ui.chart(Ch.bar(nz, "stage", "rows_removed", "Rows removed by preprocessing step", "Preprocessing step",
                "Rows removed" + (" (log scale)" if logx else ""),
                "<b>%{y}</b><br>Rows removed: %{x:,}<br>%{customdata[0]}", horizontal=True,
                text_fmt=",", log=logx, customdata=["reason"], height=max(340, 38 * len(nz) + 120)),
         f"Steps that removed no rows are listed in the table below. Sum of rows removed in the steps shown: "
         f"{int(nz['rows_removed'].sum()):,}.", key="excl")
with st.expander("Full exclusion log"):
    st.dataframe(ex[["step", "reason", "rows_removed", "sites_removed"]], hide_index=True, width="stretch")
    ui.download(ex[["step", "reason", "rows_removed", "sites_removed"]], "Download exclusion log (CSV)",
                "exclusion_log.csv", "dl_excl")

# ---------------------------------------------------------------- daily support and outliers
st.subheader("Daily support and outliers")
o1, o2 = st.columns(2)
obs = F.filter_daily(daily, fs, "observed")
with o1:
    oc = obs["obs_count"].value_counts().sort_index().rename_axis("obs_count").reset_index(name="site_days")
    oc["obs_count"] = oc["obs_count"].astype(int).astype(str)
    ui.chart(Ch.bar(oc, "obs_count", "site_days", "Hourly observations per retained site-day", "Observation Count "
                    "(hours with data)", "Site-days (log scale)", "%{x} hours: %{y:,} site-days", text_fmt=",",
                    log=True, height=380),
             "Days with fewer than 18 hourly values were removed in step 1.7, so the axis starts at 18.", key="obsc")
with o2:
    osum = S.outlier_summary(obs)
    osum = osum.set_index("metro").reindex([m for m in order if m in set(osum["metro"])]).reset_index()
    ui.chart(Ch.bar(osum, "metro", "share_pct", "Share of observed site-days flagged as outliers", "Metro",
                    "Flagged site-days (%)", "<b>%{x}</b><br>Flagged: %{y:.2f}%<br>Count: %{customdata[0]:,}"
                    "", text_fmt=".2f", customdata=["flagged"], height=380),
             "Outliers were flagged, never removed. " + ("Flagged rows are currently excluded by the sidebar filter, "
                                                        "so shares are zero." if not fs.include_outliers else ""),
             key="outshare")
if not osum.empty:
    st.dataframe(osum.rename(columns={"metro": "Metro", "site_days": "Observed site-days", "flagged": "Flagged",
                                      "share_pct": "Flagged (%)", "median_flagged": "Median of flagged (µg/m³)",
                                      "max_flagged": "Max of flagged (µg/m³)"}).round(2),
                 hide_index=True, width="stretch")

mm2 = g.groupby("metro").agg(missing_days=("available", lambda s: int((~s).sum())),
                             missing_pct=("available", lambda s: (~s).mean() * 100)).reset_index()
ui.insights(I.quality(mm2, runs, nz), "Data-quality findings")

with st.expander("Notebook frequency tables: exceptional events and T640 series kinds (2021–2024, all cohort sites)"):
    fe = L.load_table("eda_freq_event").copy()
    fe["event_type"] = fe["event_type"].fillna("None (no event)")
    fk = L.load_table("eda_freq_series_kind").copy()
    c1, c2 = st.columns(2)
    c1.markdown("**Event Type of analysed site-days**")
    c1.dataframe(fe.rename(columns={"event_type": "Event type"}), hide_index=True, width="stretch")
    c1.caption("'Included' = an exceptional event (e.g. a wildfire) was flagged by the agency and the value is kept.")
    c2.markdown("**T640 series kind of analysed site-days**")
    c2.dataframe(fk.rename(columns={"series_kind": "Series kind"}), hide_index=True, width="stretch")
    c2.caption("aligned = 636/638, corrected = 736/738, other = non-T640 methods.")

# ---------------------------------------------------------------- preprocessing table
st.subheader("Preprocessing record")
dup = L.load_table("duplicate_classes").set_index("class")
step = excl.groupby("stage")["rows_removed"].sum()


def rr(stage: str) -> str:
    return f"{int(step.get(stage, 0)):,} rows removed"


PRE = pd.DataFrame([
    ["Missing values", "Full site × date grid built for 2021–2024; a site-day is missing when no valid daily value exists.",
     "Kept as missing (not filled); gap runs measured.", "Filling natural gaps would invent data and bias completeness "
     "and later imputation tests."],
    ["Exact duplicates", "Same site, POC, date and summary.", f"Checked: {rr('1.6 exact duplicates')}.",
     "Guarantees one record per series and day."],
    ["Same-site duplicate series", f"Same site-date classified: revised copy ({int(dup.loc['revised copy', 'pairs']):,} pairs), "
     f"exact copy ({int(dup.loc['exact copy', 'pairs']):,}), independent co-located series "
     f"({int(dup.loc['independent co-located series', 'pairs']):,}).",
     f"One reference series kept per site ({rr('1.5 reference series')}).", "Prevents double counting co-located instruments."],
    ["Invalid PM2.5 values", "Non-finite values or values outside [-10, 2000] µg/m³.", f"{rr('1.6 invalid values')}.",
     "Small negative daily means within instrument tolerance are valid EPA data and are kept."],
    ["Coordinate validation", "Missing, zero or out-of-range latitude/longitude; sites outside the contiguous US.",
     f"Invalid: {rr('1.6 invalid coordinates')}; outside contiguous US: {rr('1.6 outside contiguous US')}.",
     "The map, distances and donor search need valid contiguous-US coordinates."],
    ["Date / category formats", "Date Local parsed as ISO dates; State, County and Site codes zero-padded (2/3/4 digits); "
     "Event Type literal 'None' preserved (read with keep_default_na=False).", "Standardised identifiers and dates.",
     "Consistent keys for joining sites, days and metro membership."],
    ["Non-hourly summaries", "Sample Duration other than '1 HOUR' (24-hour and block averages).",
     f"{rr('1.4 sample duration')} (all ingested years).", "Keeps one consistent daily summary type."],
    ["Insufficient daily support", "Observation Count < 18 hourly values.", f"{rr('1.7 daily support')}.",
     "A daily mean from fewer than 18 of 24 hours is not representative."],
    ["Exceptional-event records", "Event Type 'Excluded' duplicates an 'Included' reading.", f"{rr('1.4 event type')} (all ingested years).",
     "Keeps the event-included value once; events are not removed."],
    ["Measurement lineage (T640)", "Method codes 236/238 superseded by aligned 636/638 and corrected 736/738 series.",
     f"Original 236/238: {rr('1.5 T640 original methods')}; overlapping lower-priority rows: {rr('1.5 lineage overlap')}.",
     "Follows the EPA T640 correction advisory; one consistent series per site."],
    ["Co-located locations", "A site within 1 km of another, more representative site.",
     f"{rr('1.8 co-located duplicate location')}.", "Avoids counting one location twice."],
    ["Outliers", "Robust z > 5 within site-month, or the nearest site within 50 km reports < value/3 while value > 35 µg/m³.",
     f"Flagged, not removed ({int(daily['flag_outlier'].sum()):,} site-days).", "High days can be real pollution "
     "episodes; removing them would bias high-concentration results."],
    ["Placeholder site elevation (dashboard)", "Elevation recorded as exactly 0 m in the EPA site register, including "
     "inland sites hundreds of metres above sea level.", f"Treated as not recorded in the dashboard "
     f"({int((L.load_sites()['elevation'] == 0).sum())} sites); source files unchanged.",
     "A placeholder zero would distort the elevation scatter."],
    ["Out-of-scope donor sites", "Sites farther than 500 km from every cohort site.", f"{rr('1.9 outside donor radius')}.",
     "Only nearby sites are useful as spatial donors."],
], columns=["Issue investigated", "Detection method", "Treatment", "Reason for treatment"])
st.table(PRE.set_index("Issue investigated"))
ui.download(PRE, "Download preprocessing record (CSV)", "preprocessing_record.csv", "dl_pre")
