"""Load and validate the local data bundle in ./data.

Every loader checks the file exists, checks the expected columns (data
contract), parses dates and types, and raises a clear error instead of
returning partial or invented data.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from . import config as C


class DataBundleError(RuntimeError):
    """Raised when a bundle file is missing, unreadable or breaks its contract."""


def data_path(name: str, data_dir: Path | None = None) -> Path:
    path = (data_dir or C.DATA_DIR) / C.FILES[name]
    if not path.is_file():
        raise DataBundleError(
            f"Missing data file: data/{C.FILES[name]}. Run `python scripts/prepare_dashboard_data.py` "
            "from the dashboard folder to copy the bundle from the PM2.5 project.")
    return path


def validate_schema(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """Check the columns of a table against its data contract."""
    expected = C.SCHEMAS.get(name, [])
    missing = [c for c in expected if c not in df.columns]
    if missing:
        raise DataBundleError(f"data/{C.FILES[name]} is missing required columns {missing}; "
                              f"found {list(df.columns)}")
    if df.empty:
        raise DataBundleError(f"data/{C.FILES[name]} contains no rows")
    return df


def read_raw(name: str, data_dir: Path | None = None) -> pd.DataFrame:
    """Read one tabular bundle file and validate its schema (no caching)."""
    path = data_path(name, data_dir)
    try:
        if path.suffix == ".parquet":
            df = pd.read_parquet(path)
        else:
            df = pd.read_csv(path, dtype=str if name in ("eda_natural_gaps",) else None, keep_default_na=True)
    except Exception as exc:  # re-raised with the file name; never swallowed
        raise DataBundleError(f"Could not read data/{C.FILES[name]}: {exc}") from exc
    return validate_schema(df, name)


def _site_id(s: pd.Series) -> pd.Series:
    return s.astype(str).str.strip().str.zfill(9)


def _dates(s: pd.Series, name: str, col: str, fmt: str | None = None) -> pd.Series:
    out = pd.to_datetime(s, errors="coerce", format=fmt)
    if out.isna().any():
        raise DataBundleError(f"{name}.{col}: {int(out.isna().sum())} values are not valid dates")
    return out


# ---------------------------------------------------------------- core tables
@st.cache_data(show_spinner=False)
def load_sites() -> pd.DataFrame:
    df = read_raw("sites").copy()
    df["site_id"] = _site_id(df["site_id"])
    df["cbsa_code"] = df["cbsa_code"].astype(str)
    if df["site_id"].duplicated().any():
        raise DataBundleError("sites.site_id is not unique")
    for col in ("lat", "lon", "elevation", "coverage_pct", "mean_pm25"):
        df[col] = pd.to_numeric(df[col], errors="raise")
    if not (df["lat"].between(-90, 90).all() and df["lon"].between(-180, 180).all()):
        raise DataBundleError("sites: coordinates out of range")
    # Elevation recorded as exactly 0 m is a placeholder in the EPA site register
    # (it occurs, for example, at Las Vegas and Pittsburgh sites, which lie
    # hundreds of metres above sea level), so it is treated as not recorded.
    df["elevation_m"] = df["elevation"].where(df["elevation"] != 0)
    df["metro"] = df["metro_name"].map(C.short_metro)
    df["land_use"] = df["land_use"].fillna("Not recorded").str.title()
    df["setting"] = df["setting"].fillna("Not recorded").str.title()
    df["site_label"] = df["metro"] + " · " + df["site_id"]
    return df.sort_values(["metro", "site_id"]).reset_index(drop=True)


def metro_order(sites: pd.DataFrame) -> list[str]:
    """Metros ordered by number of cohort sites (the cohort ranking), then name."""
    counts = sites.groupby("metro").size().reset_index(name="n")
    return counts.sort_values(["n", "metro"], ascending=[False, True])["metro"].tolist()


@st.cache_data(show_spinner=False)
def load_site_daily() -> pd.DataFrame:
    """Daily site table joined to metro metadata, with calendar fields."""
    df = read_raw("site_daily").copy()
    df["site_id"] = _site_id(df["site_id"])
    df["date"] = _dates(df["date"], "site_daily", "date")
    df["pm25"] = pd.to_numeric(df["pm25"], errors="raise").astype(float)
    df["obs_count"] = pd.to_numeric(df["obs_count"], errors="coerce").astype("Int16")
    df["flag_outlier"] = df["flag_outlier"].astype(bool)
    df["is_observed"] = df["is_observed"].astype(bool)
    if (df["is_observed"] & df["pm25"].isna()).any():
        raise DataBundleError("site_daily: observed rows without a PM2.5 value")
    sites = load_sites()[["site_id", "cbsa_code", "metro", "metro_name"]]
    n0 = len(df)
    df = df.merge(sites, on="site_id", how="inner", validate="many_to_one")
    if len(df) != n0:
        raise DataBundleError(f"site_daily: {n0 - len(df)} rows have no matching site in sites.parquet")
    df["year"] = df["date"].dt.year.astype(int)
    df["month"] = df["date"].dt.month.astype(int)
    return df


@st.cache_data(show_spinner=False)
def load_area_month() -> pd.DataFrame:
    df = read_raw("area_month").copy()
    df["cbsa_code"] = df["cbsa_code"].astype(str)
    df["month_start"] = _dates(df["month"].astype(str), "area_month", "month", fmt="%Y-%m")
    for col in ("panel_mean", "ci_low", "ci_high"):
        df[col] = pd.to_numeric(df[col], errors="raise")
    names = load_sites().drop_duplicates("cbsa_code").set_index("cbsa_code")["metro"]
    df["metro"] = df["cbsa_code"].map(names)
    if df["metro"].isna().any():
        raise DataBundleError("area_month: CBSA codes without a cohort metro: "
                              f"{sorted(df.loc[df['metro'].isna(), 'cbsa_code'].unique())}")
    df["year"] = df["month_start"].dt.year
    df["month_num"] = df["month_start"].dt.month
    return df


@st.cache_data(show_spinner=False)
def load_missingness() -> pd.DataFrame:
    df = read_raw("missingness").copy()
    df["site_id"] = _site_id(df["site_id"])
    df["date"] = _dates(df["date"], "missingness", "date")
    df["available"] = df["available"].astype(bool)
    sites = load_sites()[["site_id", "metro", "site_label"]]
    n0 = len(df)
    df = df.merge(sites, on="site_id", how="inner", validate="many_to_one")
    if len(df) != n0:
        raise DataBundleError("missingness: rows without a matching site")
    return df


@st.cache_data(show_spinner=False)
def load_pairs() -> pd.DataFrame:
    """Neighbour pairs, de-duplicated, labelled with metro of each site.

    site_a is always a cohort site; site_b may be a cohort site or a donor site
    (a non-cohort monitor within 500 km). Cohort-cohort pairs appear in both
    directions in the export, so one direction is kept.
    """
    df = read_raw("neighbour_pairs").copy()
    df["site_a"], df["site_b"] = _site_id(df["site_a"]), _site_id(df["site_b"])
    sites = load_sites().set_index("site_id")["metro"]
    if not df["site_a"].isin(sites.index).all():
        raise DataBundleError("neighbour_pairs: site_a values that are not cohort sites")
    df["metro_a"] = df["site_a"].map(sites)
    df["metro_b"] = df["site_b"].map(sites)
    both = df["metro_b"].notna()
    dup = both & (df["site_a"] > df["site_b"])
    df = df.loc[~dup].copy()
    df["pair_type"] = np.where(df["metro_b"].isna(), "Cohort–donor",
                               np.where(df["metro_a"] == df["metro_b"], "Same metro", "Different metros"))
    df["metro_b"] = df["metro_b"].fillna("Donor site")
    return df.reset_index(drop=True)


@st.cache_data(show_spinner=False)
def load_exclusions() -> pd.DataFrame:
    df = read_raw("exclusions").copy()
    df["rows_removed"] = pd.to_numeric(df["rows_removed"], errors="raise").astype(int)
    df["sites_removed"] = pd.to_numeric(df["sites_removed"], errors="raise").astype(int)
    yr = df["step"].str.extract(r"\((\d{4})\)")[0]
    df["ingest_year"] = yr.astype(float).astype("Int64")
    df["stage"] = df["step"].str.replace(r"\s*\(\d{4}\)", "", regex=True).str.strip()
    return df


@st.cache_data(show_spinner=False)
def load_table(name: str) -> pd.DataFrame:
    """Small auxiliary tables (dictionary, frequency tables, manifests)."""
    df = read_raw(name).copy()
    if name == "eda_natural_gaps":
        df["site_id"] = _site_id(df["site_id"])
        df["start"] = _dates(df["start"], name, "start")
        df["length"] = df["length"].astype(int)
    return df


@st.cache_data(show_spinner=False)
def load_json(name: str) -> dict:
    path = data_path(name)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise DataBundleError(f"data/{C.FILES[name]} is not valid JSON: {exc}") from exc


def raw_profile_summary() -> pd.DataFrame:
    """Rows and columns per raw EPA yearly file, from the Phase-1 profile."""
    prof = load_json("raw_profile")
    rows = []
    for key, val in prof.items():
        if key.startswith("daily_88101_") and isinstance(val, dict) and "rows" in val:
            # the profiler appended a helper 'year' column; it is not an EPA variable
            cols = [c for c in val.get("cols", []) if c != "year"]
            rows.append({"file": key, "year": int(key[-8:-4]), "rows": int(val["rows"]), "columns": len(cols)})
    if not rows:
        raise DataBundleError("raw_profile.json has no per-file row counts")
    return pd.DataFrame(rows).sort_values("year").reset_index(drop=True)
