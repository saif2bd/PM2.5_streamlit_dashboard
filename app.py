"""Entry point: page config, shared sidebar filters and navigation.

Run from this folder:  python -m streamlit run app.py
"""
from __future__ import annotations

import streamlit as st

from src import config as C
from src import data_loader as L
from src import filters as F
from src import ui

st.set_page_config(page_title="Metro PM2.5 Dashboard 2021–2024", page_icon=":material/air:", layout="wide",
                   initial_sidebar_state="expanded")
ui.inject_css()

try:
    sites = L.load_sites()
except L.DataBundleError as exc:  # shown to the user; the app cannot run without the bundle
    st.error(f"The data bundle could not be loaded: {exc}")
    st.stop()

ALL_METROS = L.metro_order(sites)

# Pages live in app_pages/ (not pages/) so Streamlit's automatic multipage
# discovery never runs a page on its own without this frame and its filters.
pages = {
    "Dashboard": [
        st.Page("app_pages/1_Overview.py", title="Overview", icon=":material/dashboard:", default=True),
        st.Page("app_pages/2_Trends_and_Seasonality.py", title="Trends and seasonality", icon=":material/show_chart:",
                url_path="trends"),
        st.Page("app_pages/3_Distribution_and_Comparison.py", title="Distribution and comparison",
                icon=":material/bar_chart:", url_path="distribution"),
        st.Page("app_pages/4_Data_Quality_and_Missingness.py", title="Data quality and missingness",
                icon=":material/rule:", url_path="data-quality"),
        st.Page("app_pages/5_Spatial_Relationships.py", title="Spatial relationships", icon=":material/hub:",
                url_path="spatial"),
    ],
    "Documentation": [
        st.Page("app_pages/6_Dataset_Methods_and_Evaluation.py", title="Dataset, methods and evaluation",
                icon=":material/menu_book:", url_path="methods"),
    ],
}
nav = st.navigation(pages)

st.session_state["active_filters"] = F.render_sidebar(sites, ALL_METROS)
st.session_state["all_metros"] = ALL_METROS
st.sidebar.divider()
st.sidebar.caption(f"Study period 2021–2024 · {len(ALL_METROS)} metropolitan areas · {len(sites)} cohort "
                   "monitoring sites. Source: US EPA AirData (PM2.5, parameter 88101).")

nav.run()
