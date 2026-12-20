"""A. Overview and decision support."""
import streamlit as st

from src import charts as Ch
from src import config as C
from src import data_loader as L
from src import filters as F
from src import insights as I
from src import statistics as S
from src import ui

fs, ALL = ui.context()
sites, daily, grid = L.load_sites(), L.load_site_daily(), L.load_missingness()

ui.page_header(C.DASHBOARD_TITLE,
               "**Purpose.** Help environmental analysts and air-quality monitoring managers compare fine-particle "
               "(PM2.5) levels across ten large US metropolitan areas, see when levels rise, and judge how complete "
               "and reliable the monitoring record is before using it for decisions.")
st.caption("**Data source.** US EPA AirData daily summary files (PM2.5 local conditions, parameter 88101, 1-hour "
           "sample duration), 2021–2024, with metro membership from the US Census Bureau July 2023 CBSA delineation. "
           "Values are daily means at fixed monitoring sites, not personal exposure. "
           "See *Dataset, methods and evaluation* for the full preprocessing record.")
ui.filter_banner(fs, ALL)

obs = F.filter_daily(daily, fs, "observed")
g = F.filter_grid(grid, fs)
if g.empty:
    ui.empty_warning()
    st.stop()

n_obs, n_miss = int(g["available"].sum()), int((~g["available"]).sum())
n_flag = int(obs["flag_outlier"].sum())
k = st.columns(4)
k[0].metric("Metros selected", f"{g['metro'].nunique()}", border=True)
k[1].metric("Monitoring sites", f"{g['site_id'].nunique():,}", border=True)
k[2].metric("Observed site-days", f"{len(obs):,}", border=True,
            help="Site-days with a valid daily mean (after the outlier filter, if outliers are excluded).")
k[3].metric("Coverage", f"{n_obs / (n_obs + n_miss):.2%}", border=True,
            help="Observed ÷ all site-days on the site × date grid of the selection.")
k = st.columns(4)
k[0].metric("Mean PM2.5", f"{obs['pm25'].mean():.2f} µg/m³" if len(obs) else "–", border=True)
k[1].metric("Median PM2.5", f"{obs['pm25'].median():.2f} µg/m³" if len(obs) else "–", border=True)
k[2].metric("Flagged outliers", f"{n_flag:,}", border=True,
            help="Flagged, not removed. Toggle them off under More filters in the sidebar.")
k[3].metric("Flagged share", f"{n_flag / len(obs):.2%}" if len(obs) else "–", border=True,
            help="Flagged outliers ÷ observed site-days in the selection.")
if obs.empty:
    ui.empty_warning("the observed-value filters (all matching site-days are missing or excluded)")
    st.stop()

site_sum = S.site_summary(obs, g, sites)
summary = S.metro_summary(obs, g)

ui.chart(Ch.site_map(site_sum),
         "Each marker is one cohort monitoring site. Colour: mean daily PM2.5 in the selection (single-hue scale, "
         "darker = higher). Size: share of site-days observed. Albers USA projection; no map tiles or tokens. "
         "Scroll to zoom, drag to pan, hover for site details. " + C.SOURCE, key="map")

left, right = st.columns([1.6, 1])
with left:
    ui.chart(Ch.metro_rank_bar(summary),
             "Bars: mean of all observed site-days in each metro; diamonds: median. Axis starts at zero. Hover for "
             "site and day counts. " + C.SOURCE, key="rank")
with right:
    ui.chart(Ch.availability_donut(n_obs, n_miss),
             "Site-days on the full daily grid of the selected sites and period. Missing = no valid daily value "
             "(no data, or fewer than 18 hourly observations).", key="donut")

ui.insights(I.overview(summary, n_obs, n_miss, n_flag), "Key insights for the current selection")
with st.expander("Metro summary table"):
    tbl = summary.rename(columns={"metro": "Metro", "mean": "Mean (µg/m³)", "median": "Median (µg/m³)",
                                  "sd": "Std. dev. (µg/m³)", "n_days": "Observed site-days", "n_sites": "Sites",
                                  "n_outliers": "Flagged outliers", "coverage_pct": "Coverage (%)"})
    st.dataframe(tbl.round(2), hide_index=True, width="stretch")
    ui.download(tbl.round(4), "Download metro summary (CSV)", "metro_summary.csv", "dl_metro")
