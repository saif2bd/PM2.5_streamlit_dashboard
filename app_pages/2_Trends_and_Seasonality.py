"""B. Trends and seasonality."""
import streamlit as st

from src import charts as Ch
from src import config as C
from src import data_loader as L
from src import filters as F
from src import insights as I
from src import statistics as S
from src import ui

fs, ALL = ui.context()
daily, am = L.load_site_daily(), L.load_area_month()

ui.page_header("Trends and seasonality",
               "How PM2.5 changes over time in each metro, which months are typically high or low, and how certain "
               "the monthly averages are.")
ui.filter_banner(fs, ALL)

obs = F.filter_daily(daily, fs, "observed")
if obs.empty:
    ui.empty_warning()
    st.stop()
order = [m for m in ALL if m in set(obs["metro"])]

st.subheader("PM2.5 over time")
c1, c2 = st.columns([1, 2])
gran = c1.segmented_control("Time resolution", ["Daily", "Weekly", "Monthly"], default="Monthly", key="tr_gran")
gran = gran or "Monthly"
freq = {"Daily": "D", "Weekly": "W", "Monthly": "MS"}[gran]
c2.caption("Each metro value is a **panel mean**: daily values are averaged per site first, then across the sites "
           "reporting in that period, so metros with more monitors are not over-weighted. Up to three metros share "
           "one axis (colour + line style); more metros are shown as small multiples on a shared scale.")
ts = S.panel_series(obs, freq)
ui.chart(Ch.trend_lines(ts, order, gran),
         "Hover shows the number of contributing sites for every point. " + C.SOURCE
         + (" Flagged outliers excluded." if not fs.include_outliers else ""), key="trend")

st.subheader("Monthly reference panel with 95% confidence interval")
amf = F.filter_area_month(am, fs)
st.caption("From the notebook's frozen reference panel (`area_month`): a site counts in a month only with ≥ 20 "
           "observed days, and a metro-month needs ≥ 3 such sites. The band is a t-based 95% confidence interval of "
           "the mean across sites; wide bands mean the sites disagree or few sites contributed. This panel is fixed "
           "and does not respond to the outlier or site filters.")
ui.chart(Ch.panel_ci(amf, order) if not amf.empty else Ch.empty_figure("Monthly panel mean with 95% confidence interval"),
         "Panel mean = mean of site-month means. " + C.SOURCE, key="ci")
if not amf.empty:
    w = amf.assign(width=amf["ci_high"] - amf["ci_low"]).sort_values("width", ascending=False).iloc[0]
    st.markdown(f"Widest interval: **{w['metro']} {w['month_start']:%B %Y}** "
                f"({w['ci_low']:.2f}–{w['ci_high']:.2f} µg/m³, {int(w['n_sites'])} sites). "
                f"Contributing sites per metro-month range from {int(amf['n_sites'].min())} to {int(amf['n_sites'].max())}.")

st.subheader("Seasonal and year-to-year pattern")
view = st.segmented_control("Heatmap columns", ["Calendar month", "Year"], default="Calendar month", key="tr_heat")
view = view or "Calendar month"
if view == "Calendar month":
    mat = S.calendar_matrix(obs, "metro", "month", order)
    fig = Ch.heatmap(mat, "Mean PM2.5 by metro and calendar month", "Calendar month", None,
                     x_ticktext=[C.MONTH_NAMES[m - 1] for m in mat.columns])
else:
    mat = S.calendar_matrix(obs, "metro", "year", order)
    fig = Ch.heatmap(mat, "Mean PM2.5 by metro and year", "Year", None)
ui.chart(fig, "Cell = mean of site means for that metro and period (each site weighted equally). Darker = higher. "
              "Cells show values so the chart does not rely on colour alone. " + C.SOURCE, key="heat")

ui.insights(I.trends(S.panel_series(obs, "MS"), S.calendar_matrix(obs, "metro", "month", order)),
            "What the time patterns show")
st.caption("Interpretation note: the dashboard reports when levels were high; it does not identify causes "
           "(for example smoke or weather events), because the dataset contains no source information.")

with st.expander("Data behind the time-series chart"):
    out = ts.rename(columns={"period": "Period start", "panel_mean": "Panel mean (µg/m³)", "n_sites": "Sites",
                             "n_site_days": "Site-days", "metro": "Metro"})
    st.dataframe(out.round({"Panel mean (µg/m³)": 3}), hide_index=True, width="stretch", height=300)
    ui.download(out.round({"Panel mean (µg/m³)": 4}), f"Download {gran.lower()} panel means (CSV)", f"panel_means_{gran.lower()}.csv", "dl_ts")
