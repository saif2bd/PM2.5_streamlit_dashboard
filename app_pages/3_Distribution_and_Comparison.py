"""C. Distribution and comparison (exploratory data analysis)."""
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
sites, daily, grid, am = L.load_sites(), L.load_site_daily(), L.load_missingness(), L.load_area_month()

ui.page_header("Distribution and comparison",
               "Descriptive statistics, distributions, frequencies and relationships of daily PM2.5 across metros, "
               "months and monitoring sites.")
ui.filter_banner(fs, ALL)

obs = F.filter_daily(daily, fs, "observed")
if obs.empty:
    ui.empty_warning()
    st.stop()
order = [m for m in ALL if m in set(obs["metro"])]

# ---------------------------------------------------------------- descriptive statistics
st.subheader("Descriptive statistics")
by = st.segmented_control("Group by", ["Metro", "Year", "Calendar month"], default="Metro", key="ds_by") or "Metro"
col = {"Metro": "metro", "Year": "year", "Calendar month": "month"}[by]
grp_order = order if col == "metro" else sorted(obs[col].unique())
stats = S.describe_by(obs, col, order=grp_order)
if col == "month":
    stats[col] = stats[col].map(lambda m: C.MONTH_NAMES[int(m) - 1] if m != "All selected" else m)
show = stats.rename(columns={col: by})
st.dataframe(show, hide_index=True, width="stretch",
             column_config={c: st.column_config.NumberColumn(c, format="%.2f") for c in S.STAT_COLS if c != "Count"}
             | {"Count": st.column_config.NumberColumn("Count", format="%d")})
st.caption("All values in µg/m³ except Count (site-days) and Skewness (unitless). Q1/Q3 = 25th/75th percentiles; "
           "IQR = Q3 − Q1. " + C.SOURCE)
ui.download(show, "Download descriptive statistics (CSV)", f"descriptives_by_{col}.csv", "dl_desc")

# ---------------------------------------------------------------- histogram + box
st.subheader("Distribution of daily values")
h1, h2, h3 = st.columns([1, 1, 2])
log_y = h1.toggle("Log-scale counts", value=True, key="hist_log",
                  help="A log scale keeps the rare high days visible next to the common low ones.")
zoom = h2.toggle("Zoom to 99.5th percentile", value=False, key="hist_zoom",
                 help="Narrows the x-axis only; no data are removed. The caption reports what lies beyond.")
x_max = float(obs["pm25"].quantile(0.995)) if zoom else None
ui.chart(Ch.histogram(obs["pm25"], obs["flag_outlier"], log_y, x_max),
         ("Bin width = 1/120 of the shown range. Orange = site-days flagged as outliers in preprocessing, overlaid on "
          "the blue unflagged site-days (each bar counts from zero). "
          + (f"Zoomed: {int((obs['pm25'] > x_max).sum()):,} site-days above {x_max:.1f} µg/m³ are outside the view. "
             if zoom else "Full range shown. ") + C.SOURCE), key="hist")

bx = st.segmented_control("Box plot by", ["Metro", "Calendar month"], default="Metro", key="box_by") or "Metro"
bcol = "metro" if bx == "Metro" else "month"
bs = S.box_stats(obs, bcol)
if bcol == "month":
    bs["month"] = bs["month"].map(lambda m: C.MONTH_NAMES[int(m) - 1])
    b_order = [C.MONTH_NAMES[m - 1] for m in sorted(obs["month"].unique())]
else:
    b_order = order
fig = Ch.box_plot(bs, bcol, bx, b_order)
zoom_box = st.toggle("Focus on boxes (hide extreme maxima from the axis)", value=True, key="box_zoom")
if zoom_box and not bs.empty:
    fig.update_yaxes(range=Ch.box_zoom_range(bs))
ui.chart(fig, ("Box = inter-quartile range, line = median, dashed = mean, whiskers = most extreme values within "
               "1.5 × IQR, × = maximum. " + ("The y-axis is focused on the boxes; maxima above it are listed in the "
                                            "descriptive table. " if zoom_box else "")
               + "Statistics are computed from all observed site-days. " + C.SOURCE), key="box")

ui.insights(I.distribution(S.describe_by(obs, "metro", order=order), "metro"), "Distribution findings")

# ---------------------------------------------------------------- frequency analysis
st.subheader("Frequency analysis")
f1, f2 = st.columns(2)
with f1:
    g = F.filter_grid(grid, fs)
    freq_obs = pd.DataFrame({"status": ["Observed", "Missing"],
                             "site_days": [int(g["available"].sum()), int((~g["available"]).sum())]})
    ui.chart(Ch.bar(freq_obs, "status", "site_days", "Observed vs missing site-days", "Status", "Site-days",
                    "%{x}: %{y:,} site-days", text_fmt=",", height=360),
             "Counts on the site × date grid of the selection.", key="f_obs")
with f2:
    of = obs.groupby("flag_outlier").size().rename(index={False: "Not flagged", True: "Flagged outlier"})
    of = of.reindex(["Not flagged", "Flagged outlier"]).fillna(0).astype(int).reset_index()
    of.columns = ["flag", "site_days"]
    ui.chart(Ch.bar(of, "flag", "site_days", "Outlier-flag frequency (observed site-days)", "Flag",
                    "Site-days (log scale)", "%{x}: %{y:,} site-days", text_fmt=",", log=True, height=360),
             "Log scale so the small flagged group is readable. Flags: robust z > 5 within site-month, or a "
             "neighbour-disagreement check.", key="f_out")

ce = L.load_table("eda_freq_method")
ce = ce[ce["method_code"].astype(str) != "All"][["method_code", "All"]].rename(columns={"All": "site_days"})
ce["method_code"] = ce["method_code"].astype(str)
ui.chart(Ch.bar(ce.sort_values("site_days", ascending=False), "method_code", "site_days",
                "Analysed site-days by EPA method code (2021–2024, all cohort sites)", "EPA method code",
                "Site-days", "Method %{x}: %{y:,} site-days", text_fmt=","),
         "Static table from the notebook (not filtered). 636/638 = aligned T640 series, 736/738 = corrected T640 "
         "series; 236/238 (original T640) were excluded in preprocessing.", key="f_meth")

# ---------------------------------------------------------------- relationships
st.subheader("Relationships")
g = F.filter_grid(grid, fs)
ss = S.site_summary(obs, g, sites)
xvar = st.selectbox("Site attribute (x-axis)", ["Elevation (m above sea level)", "Coverage (%)", "Latitude (°N)"],
                    key="sc_x")
xcol = {"Elevation (m above sea level)": "elevation_m", "Coverage (%)": "coverage_pct", "Latitude (°N)": "lat"}[xvar]
n_pts = int(ss[[xcol, "mean_pm25"]].dropna().shape[0])
note = ""
if xcol == "elevation_m":
    n0 = int(ss["elevation_m"].isna().sum())
    note = (f" {n0} selected site(s) have elevation recorded as exactly 0 m in the EPA site register, a placeholder "
            "(it occurs at inland sites such as Las Vegas and Pittsburgh); they are treated as not recorded and omitted.")
ok = ss[[xcol, "mean_pm25"]].dropna()
ui.chart(Ch.site_scatter(ss, xcol, xvar),
         f"One point per site; colour and marker shape both show the location setting. Spearman ρ = "
         f"{S.spearman(ok[xcol], ok['mean_pm25']):.2f} (n = {n_pts} sites). Association only, not cause; site "
         "attributes come from the EPA site register." + note, key="sc")

amf = F.filter_area_month(am, fs)
corr = S.monthly_correlation(amf)
corr = corr.reindex(index=[m for m in order if m in corr.index], columns=[m for m in order if m in corr.columns])
ui.chart(Ch.heatmap(corr, "Correlation of monthly panel means between metros", None, None, z_label="r",
                    fmt=".2f", colorscale=C.DIVERGING, zmin=-1, zmax=1, hover_z="Pearson r: %{z:.2f}")
         if len(corr) >= 2 else
         Ch.empty_figure("Correlation of monthly panel means between metros", "Select at least two metros"),
         "Pearson r between metros' monthly reference-panel means (blue = positive, red = negative, gray = 0; values "
         "printed in each cell). High r means the two metros rise and fall in the same months.", key="corr")
