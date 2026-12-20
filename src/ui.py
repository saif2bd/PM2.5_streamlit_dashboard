"""Small layout helpers shared by the pages."""
from __future__ import annotations

import tomllib

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from . import config as C

PLOTLY_CONFIG = {"displaylogo": False, "responsive": True,
                 "toImageButtonOptions": {"format": "png", "scale": 2},
                 "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def inject_css() -> None:
    st.markdown("""
<style>
.block-container {padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1400px;}
h1 {font-size: 1.85rem !important; line-height: 1.25 !important;}
h2 {font-size: 1.35rem !important; margin-top: 1.2rem !important;}
h3 {font-size: 1.12rem !important;}
[data-testid="stMetricValue"] {font-size: 1.55rem;}
[data-testid="stMetricLabel"] p {font-size: 0.86rem; color: #444;}
.caption-src {color: #666; font-size: 0.82rem; margin-top: -0.4rem; margin-bottom: 1rem;}
</style>""", unsafe_allow_html=True)


def page_header(title: str, subtitle: str) -> None:
    st.title(title)
    st.markdown(subtitle)


def filter_banner(fs, all_metros: list[str]) -> None:
    st.info(fs.describe(all_metros), icon=":material/filter_alt:")


def chart(fig: go.Figure, caption: str, key: str | None = None) -> None:
    """Show a Plotly chart at container width with its source/method caption."""
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG, key=key)
    st.markdown(f"<div class='caption-src'>{caption}</div>", unsafe_allow_html=True)


def insights(lines: list[str], title: str = "Key insights") -> None:
    if not lines:
        return
    with st.container(border=True):
        st.markdown(f"**{title}**")
        for ln in lines:
            st.markdown(f"- {ln}")


def empty_warning(what: str = "the current filters") -> None:
    st.warning(f"No data matches {what}. Widen the date range, add metros or months, or press "
               "**Reset filters** in the sidebar.", icon=":material/warning:")


def download(df: pd.DataFrame, label: str, file_name: str, key: str) -> None:
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=file_name, mime="text/csv",
                       key=key, icon=":material/download:")


def fmt_int(v) -> str:
    return f"{int(v):,}"


def team_info() -> dict:
    """Team details from team_info.toml (filled in by the team)."""
    if not C.TEAM_FILE.is_file():
        return {}
    with open(C.TEAM_FILE, "rb") as fh:
        return tomllib.load(fh)


def context():
    """Active FilterState and metro order set by app.py for this rerun."""
    fs = st.session_state.get("active_filters")
    if fs is None:
        st.error("Open the dashboard through app.py:  python -m streamlit run app.py")
        st.stop()
    return fs, st.session_state["all_metros"]
