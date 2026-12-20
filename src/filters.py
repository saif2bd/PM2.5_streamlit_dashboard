"""Shared sidebar filters and the pure functions that apply them.

The sidebar is rendered once in app.py (the navigation frame), so the same
widgets and their session-state keys persist across every page.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

import pandas as pd
import streamlit as st

from . import config as C

STUDY_START = date.fromisoformat(C.STUDY_START)
STUDY_END = date.fromisoformat(C.STUDY_END)


@dataclass
class FilterState:
    metros: list[str]
    start: date = STUDY_START
    end: date = STUDY_END
    years: list[int] = field(default_factory=lambda: list(C.STUDY_YEARS))
    months: list[int] = field(default_factory=lambda: list(range(1, 13)))
    sites: list[str] = field(default_factory=list)  # empty = all sites of the selected metros
    include_outliers: bool = True

    @property
    def period_label(self) -> str:
        return f"{self.start:%d %b %Y} – {self.end:%d %b %Y}"

    def describe(self, all_metros: list[str]) -> str:
        metros = "all 10 metros" if set(self.metros) == set(all_metros) else ", ".join(self.metros) or "none"
        parts = [f"**Period:** {self.period_label}", f"**Metros:** {metros}"]
        if len(self.years) < len(C.STUDY_YEARS):
            parts.append("**Years:** " + ", ".join(map(str, sorted(self.years))))
        if len(self.months) < 12:
            parts.append("**Months:** " + ", ".join(C.MONTH_NAMES[m - 1] for m in sorted(self.months)))
        if self.sites:
            parts.append(f"**Sites:** {len(self.sites)} selected")
        parts.append("**Flagged outliers:** " + ("included" if self.include_outliers else "excluded"))
        return " · ".join(parts)


# ---------------------------------------------------------------- pure filters
def _calendar_mask(dates: pd.Series, fs: FilterState) -> pd.Series:
    d = pd.to_datetime(dates)
    return (d >= pd.Timestamp(fs.start)) & (d <= pd.Timestamp(fs.end)) \
        & d.dt.year.isin(fs.years) & d.dt.month.isin(fs.months)


def filter_daily(df: pd.DataFrame, fs: FilterState, observed: str = "observed") -> pd.DataFrame:
    """Filter the daily site table.

    observed: 'observed' (rows with a PM2.5 value), 'missing' or 'all'.
    Flagged outliers are dropped only when the user excludes them; missing
    rows are never outliers.
    """
    m = df["metro"].isin(fs.metros) & _calendar_mask(df["date"], fs)
    if fs.sites:
        m &= df["site_id"].isin(fs.sites)
    if observed == "observed":
        m &= df["is_observed"]
    elif observed == "missing":
        m &= ~df["is_observed"]
    if not fs.include_outliers:
        m &= ~df["flag_outlier"]
    return df.loc[m]


def filter_grid(df: pd.DataFrame, fs: FilterState) -> pd.DataFrame:
    """Filter a site × date table (missingness) by metro, site and calendar."""
    m = df["metro"].isin(fs.metros) & _calendar_mask(df["date"], fs)
    if fs.sites:
        m &= df["site_id"].isin(fs.sites)
    return df.loc[m]


def filter_area_month(df: pd.DataFrame, fs: FilterState) -> pd.DataFrame:
    """Monthly panel means: keep months that overlap the date range."""
    start = pd.Timestamp(fs.start).to_period("M").to_timestamp()
    m = df["metro"].isin(fs.metros) & (df["month_start"] >= start) & (df["month_start"] <= pd.Timestamp(fs.end)) \
        & df["year"].isin(fs.years) & df["month_num"].isin(fs.months)
    return df.loc[m]


def filter_sites(df: pd.DataFrame, fs: FilterState) -> pd.DataFrame:
    m = df["metro"].isin(fs.metros)
    if fs.sites:
        m &= df["site_id"].isin(fs.sites)
    return df.loc[m]


def filter_pairs(df: pd.DataFrame, fs: FilterState) -> pd.DataFrame:
    """Neighbour pairs whose cohort site (site_a) is in the selection."""
    m = df["metro_a"].isin(fs.metros)
    if fs.sites:
        m &= df["site_a"].isin(fs.sites)
    return df.loc[m]


def filter_gaps(gaps: pd.DataFrame, sites: pd.DataFrame, fs: FilterState) -> pd.DataFrame:
    """Natural gap runs whose start date falls inside the selected period."""
    keep = filter_sites(sites, fs)["site_id"]
    return gaps.loc[gaps["site_id"].isin(keep) & _calendar_mask(gaps["start"], fs)]


# ---------------------------------------------------------------- sidebar widgets
KEYS = ("f_metros", "f_dates", "f_years", "f_months", "f_sites", "f_outliers")


def _defaults(all_metros: list[str]) -> dict:
    return {"f_metros": list(all_metros), "f_dates": (STUDY_START, STUDY_END), "f_years": list(C.STUDY_YEARS),
            "f_months": list(range(1, 13)), "f_sites": [], "f_outliers": True}


def reset_filters(all_metros: list[str]) -> None:
    for k, v in _defaults(all_metros).items():
        st.session_state[k] = v


def render_sidebar(sites: pd.DataFrame, all_metros: list[str]) -> FilterState:
    """Render the shared sidebar and return the active FilterState."""
    for k, v in _defaults(all_metros).items():
        st.session_state.setdefault(k, v)

    sb = st.sidebar
    sb.markdown("### Filters")
    sb.caption("Filters apply to every analytical page and are kept while you navigate.")
    metros = sb.multiselect("Metropolitan areas", all_metros, key="f_metros",
                            help="Cohort metros (Census CBSA July 2023 delineation).")
    dates = sb.date_input("Date range", min_value=STUDY_START, max_value=STUDY_END, key="f_dates",
                          format="YYYY-MM-DD", help="Analysis window inside 2021-01-01 to 2024-12-31.")
    with sb.expander("More filters", expanded=False):
        years = st.multiselect("Years", C.STUDY_YEARS, key="f_years")
        months = st.multiselect("Months", list(range(1, 13)), key="f_months",
                                format_func=lambda m: C.MONTH_NAMES[m - 1])
        site_opts = sites.loc[sites["metro"].isin(metros), "site_id"].tolist()
        labels = sites.set_index("site_id")["site_label"].to_dict()
        # drop sites that no longer belong to the selected metros before rendering
        st.session_state["f_sites"] = [s for s in st.session_state["f_sites"] if s in site_opts]
        sel_sites = st.multiselect("Monitoring sites (optional)", site_opts, key="f_sites",
                                   format_func=lambda s: labels.get(s, s),
                                   help="Leave empty to include every site of the selected metros.")
        outliers = st.toggle("Include flagged outliers", key="f_outliers",
                             help="Outliers were flagged (robust z > 5 within site-month, or neighbour "
                                  "disagreement), never removed, in preprocessing.")
    sb.button("Reset filters", on_click=reset_filters, args=(all_metros,), width="stretch")

    if isinstance(dates, (tuple, list)) and len(dates) == 2:
        start, end = dates
    elif isinstance(dates, (tuple, list)) and len(dates) == 1:
        start, end = dates[0], STUDY_END  # user is still choosing the end date
    else:
        start, end = STUDY_START, STUDY_END
    return FilterState(metros=list(metros), start=start, end=end, years=list(years), months=list(months),
                       sites=list(sel_sites), include_outliers=bool(outliers))
