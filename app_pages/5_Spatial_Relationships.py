"""E. Spatial relationships between monitoring sites."""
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
pairs = L.load_pairs()

ui.page_header("Spatial relationships",
               "How similar daily PM2.5 is at two monitoring sites, and how that similarity changes with the "
               "distance between them. Strong nearby correlation means a neighbouring monitor can stand in "
               "for a missing day.")
ui.filter_banner(fs, ALL)
st.caption("Each pair links a cohort site (site A, in the selected metros) to another monitor within 500 km "
           "(site B): another cohort site or a donor site outside the cohort. Correlation is the Pearson r of daily "
           "means over the 2021–2023 days both sites observed (at least 100 overlapping days; monitors in the same co-location group are not paired). The pair statistics are "
           "fixed exports and do not respond to the date, month or outlier filters.")

c1, c2 = st.columns([2, 1])
types = c1.multiselect("Pair types", ["Same metro", "Different metros", "Cohort–donor"],
                       default=["Same metro", "Different metros", "Cohort–donor"], key="sp_types")
min_ov = c2.slider("Minimum overlapping days", 100, 1000, 100, step=50, key="sp_ov",
                   help="Raise to keep only pairs whose correlation rests on more shared days.")

p = F.filter_pairs(pairs, fs)
p = p[p["pair_type"].isin(types) & (p["n_overlap"] >= min_ov)]
if p.empty:
    ui.empty_warning("the current metro and pair filters")
    st.stop()

bins = S.distance_bins(p)
ui.chart(Ch.distance_scatter(p, bins),
         f"{len(p):,} site pairs. Blue points: individual pairs (hover for site IDs, metros and overlapping days). "
         "Orange line and band: median and inter-quartile range of r in 25 km distance bins. "
         "Pairs between two cohort sites are counted once.", key="dscatter")

bands = S.distance_band_summary(p)
rho = S.spearman(p["distance_km"], p["correlation"])
s1, s2 = st.columns([1.1, 1])
with s1:
    st.markdown("**Correlation by distance band**")
    st.dataframe(bands, hide_index=True, width="stretch",
                 column_config={"Median r": st.column_config.NumberColumn(format="%.3f"),
                                "Q1": st.column_config.NumberColumn(format="%.3f"),
                                "Q3": st.column_config.NumberColumn(format="%.3f"),
                                "Share r ≥ 0.8": st.column_config.ProgressColumn(format="percent", min_value=0,
                                                                                  max_value=1)})
    ui.download(bands, "Download distance-band summary (CSV)", "distance_bands.csv", "dl_bands")
with s2:
    ui.insights(I.spatial(p, bands, rho), "Spatial findings")

pb = p.assign(band=pd.cut(p["distance_km"], S.DIST_BANDS, labels=S.DIST_BAND_LABELS, right=False))
ui.chart(Ch.band_box(pb, S.DIST_BAND_LABELS),
         "Boxes show the spread of r within each distance band, separately for pairs inside one metro, pairs across "
         "two cohort metros, and cohort–donor pairs (colour and legend). Box = Q1–Q3, line = median, whiskers = lowest to highest r in the band.", key="bandbox")

with st.expander("Pair data (filtered)"):
    out = p[["site_a", "metro_a", "site_b", "metro_b", "pair_type", "distance_km", "correlation", "n_overlap"]]
    st.dataframe(out.round(3), hide_index=True, width="stretch", height=300)
    ui.download(out.round(4), "Download filtered pairs (CSV)", "neighbour_pairs_filtered.csv", "dl_pairs")
