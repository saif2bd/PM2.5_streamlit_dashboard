"""Central constants: paths, data contracts, labels and the colour system.

All paths are relative to this dashboard folder, so the app runs from any
location and never touches the parent project at runtime.
"""
from __future__ import annotations

from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = APP_DIR / "data"
TEAM_FILE = APP_DIR / "team_info.toml"

DASHBOARD_TITLE = "Metropolitan PM2.5 Air Quality and Monitoring Completeness Dashboard, 2021–2024"
STUDY_START = "2021-01-01"
STUDY_END = "2024-12-31"
STUDY_YEARS = [2021, 2022, 2023, 2024]

PM = "PM2.5 (µg/m³)"
UNIT = "µg/m³"
SOURCE = ("Source: US EPA AirData daily PM2.5 summaries (parameter 88101, 1-hour sample duration), "
          "2021–2024, cleaned by the project notebook (Parts 1–2).")

# ---------------------------------------------------------------- data contract
FILES = {
    "sites": "sites.parquet",
    "site_daily": "site_daily.parquet",
    "area_month": "area_month.parquet",
    "missingness": "missingness.parquet",
    "neighbour_pairs": "neighbour_pairs.parquet",
    "exclusions": "exclusions.csv",
    "kpis": "kpis.json",
    "data_dictionary": "data_dictionary.csv",
    "duplicate_classes": "duplicate_classes.csv",
    "eda_descriptives": "eda_descriptives.csv",
    "eda_natural_gaps": "eda_natural_gaps.csv",
    "eda_simultaneous_gaps": "eda_simultaneous_gaps.csv",
    "eda_freq_method": "eda_freq_method.csv",
    "eda_freq_event": "eda_freq_event.csv",
    "eda_freq_series_kind": "eda_freq_series_kind.csv",
    "cohort_metros": "cohort_metros.csv",
    "raw_profile": "raw_profile.json",
    "source_manifest": "source_manifest.csv",
    "manifest": "MANIFEST.csv",
}

SCHEMAS: dict[str, list[str]] = {
    "sites": ["site_id", "cbsa_code", "metro_name", "lat", "lon", "elevation", "land_use", "setting",
              "n_days", "coverage_pct", "mean_pm25"],
    "site_daily": ["site_id", "date", "pm25", "obs_count", "flag_outlier", "is_observed"],
    "area_month": ["cbsa_code", "month", "panel_mean", "n_sites", "ci_low", "ci_high"],
    "missingness": ["site_id", "date", "available", "gap_len"],
    "neighbour_pairs": ["site_a", "site_b", "distance_km", "correlation", "n_overlap"],
    "exclusions": ["step", "reason", "rows_removed", "sites_removed"],
    "data_dictionary": ["name", "description", "dtype", "measurement_level", "role", "example"],
    "duplicate_classes": ["class", "pairs", "site_dates"],
    "eda_descriptives": ["metro", "n", "mean", "median", "sd", "q1", "q3", "min", "max", "level", "iqr"],
    "eda_natural_gaps": ["site_id", "start", "length", "cbsa_code"],
    "eda_simultaneous_gaps": ["cbsa_code", "metro", "missing_site_days", "share_simultaneous",
                              "max_sites_missing_same_day"],
    "eda_freq_method": ["method_code"],
    "eda_freq_event": ["event_type"],
    "eda_freq_series_kind": ["series_kind"],
    "cohort_metros": ["cbsa_code", "cbsa_title", "n_locations", "n_site_ids", "rank", "selected"],
    "source_manifest": ["filename", "url", "sha256"],
    "manifest": ["source", "copied_as", "sha256", "rows", "columns"],
}

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# 25 km distance bands for the spatial page (pairs were exported up to 500 km)
DIST_BIN_KM = 25
DIST_MAX_KM = 500

# ---------------------------------------------------------------- colour system
# Categorical slots validated (dataviz validator, light surface) for all pairs:
# only the first three hues are safe together, so charts never colour-code ten
# metros at once. Metros are encoded by position (bars, heatmap rows, facets);
# hue is used only when at most three series share a plot, always with a
# second encoding (dash style or marker symbol) and a legend.
SERIES = ["#257de0", "#f47230", "#00b894"]
DASHES = ["solid", "dash", "dot"]
SYMBOLS = ["circle", "diamond", "square"]
NEUTRAL = "#9c9c9c"
INK = "#191919"
INK2 = "#666666"
GRID = "#e6e6e6"
SURFACE = "#ffffff"
# Single-hue sequential ramp (blue, light -> dark) for magnitude
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
SEQ_SCALE = [[i / (len(SEQ) - 1), c] for i, c in enumerate(SEQ)]
# Diverging blue <-> red around a gray midpoint (correlation matrices)
DIVERGING = [[0.0, "#ec4647"], [0.5, "#efefef"], [1.0, "#1757ac"]]

FONT = "Source Sans Pro, Segoe UI, Helvetica, Arial, sans-serif"


def short_metro(name: str) -> str:
    """Short display name of a CBSA title: the first principal city.

    'Minneapolis-St. Paul-Bloomington, MN-WI' -> 'Minneapolis';
    'Pittsburgh, PA' -> 'Pittsburgh'.
    """
    return str(name).split(",")[0].split("-")[0].strip()
