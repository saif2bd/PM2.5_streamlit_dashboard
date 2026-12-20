"""Data-contract, calculation, filter and chart tests."""
from datetime import date

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pytest

from src import charts as Ch
from src import config as C
from src import data_loader as L
from src import filters as F
from src import insights as I
from src import statistics as S


@pytest.fixture(scope="module")
def data():
    sites = L.load_sites()
    return {"sites": sites, "daily": L.load_site_daily(), "grid": L.load_missingness(), "am": L.load_area_month(),
            "pairs": L.load_pairs(), "excl": L.load_exclusions(), "order": L.metro_order(sites)}


# ---------------------------------------------------------------- files and schemas
@pytest.mark.parametrize("name", list(C.FILES))
def test_required_files_exist(name):
    assert (C.DATA_DIR / C.FILES[name]).is_file(), f"missing data/{C.FILES[name]}"


@pytest.mark.parametrize("name", [n for n in C.SCHEMAS])
def test_schemas_valid_and_non_empty(name):
    df = L.read_raw(name)
    assert not df.empty
    assert set(C.SCHEMAS[name]) <= set(df.columns)


def test_schema_error_is_clear():
    with pytest.raises(L.DataBundleError, match="missing required columns"):
        L.validate_schema(pd.DataFrame({"x": [1]}), "sites")


def test_manifest_checksums_match_local_copies():
    import hashlib
    man = L.read_raw("manifest")
    for _, r in man.iterrows():
        h = hashlib.sha256((C.DATA_DIR / r["copied_as"]).read_bytes()).hexdigest()
        assert h == r["sha256"], r["copied_as"]


def test_dates_parse(data):
    d = data["daily"]["date"]
    assert pd.api.types.is_datetime64_any_dtype(d)
    assert d.min() == pd.Timestamp(C.STUDY_START) and d.max() == pd.Timestamp(C.STUDY_END)
    assert pd.api.types.is_datetime64_any_dtype(data["am"]["month_start"])
    assert data["am"]["month_start"].dt.year.between(2021, 2024).all()


def test_no_2025_values_in_analysis_tables(data):
    assert data["daily"]["date"].dt.year.max() == 2024
    assert data["grid"]["date"].dt.year.max() == 2024


def test_site_id_unique(data):
    assert data["sites"]["site_id"].is_unique
    assert len(data["sites"]) == 92 and data["sites"]["metro"].nunique() == 10


def test_joins_do_not_lose_records(data):
    assert len(data["daily"]) == len(L.read_raw("site_daily"))
    assert len(data["grid"]) == len(L.read_raw("missingness"))
    assert data["daily"]["metro"].notna().all()
    assert data["am"]["metro"].notna().all() and len(data["am"]) == len(L.read_raw("area_month"))


def test_pairs_deduplicated(data):
    p = data["pairs"]
    both = p[p["pair_type"] != "Cohort–donor"]
    keys = set(zip(both["site_a"], both["site_b"]))
    assert not any((b, a) in keys for a, b in keys)


# ---------------------------------------------------------------- agreement with notebook exports
def test_headline_values_match_notebook_kpis(data):
    k = L.load_json("kpis")
    obs = data["daily"][data["daily"]["is_observed"]]
    assert len(obs) == k["n_site_days"]
    assert round(obs["pm25"].mean(), 2) == k["mean_pm25"]
    assert round(data["grid"]["available"].mean() * 100, 2) == k["coverage_pct"]


def test_metro_stats_match_notebook_descriptives(data):
    fs = F.FilterState(metros=data["order"])
    tab = S.describe_by(F.filter_daily(data["daily"], fs), "metro").set_index("metro")
    ref = L.load_table("eda_descriptives")
    ref = ref[ref["level"] == "metro"].set_index("metro")
    for m in ref.index:
        assert tab.loc[m, "Count"] == ref.loc[m, "n"]
        assert np.isclose(tab.loc[m, "Mean"], ref.loc[m, "mean"])
        assert np.isclose(tab.loc[m, "Median"], ref.loc[m, "median"])
        assert np.isclose(tab.loc[m, "Q1"], ref.loc[m, "q1"]) and np.isclose(tab.loc[m, "Q3"], ref.loc[m, "q3"])


def test_reference_panel_reproduces_area_month(data):
    fs = F.FilterState(metros=data["order"])
    ts = S.panel_series(F.filter_daily(data["daily"], fs), "MS", min_days=20, min_sites=3)
    m = ts.merge(data["am"], left_on=["metro", "period"], right_on=["metro", "month_start"], how="outer",
                 indicator=True)
    assert (m["_merge"] == "both").all()
    assert np.allclose(m["panel_mean_x"], m["panel_mean_y"])


def test_gap_runs_match_notebook_natural_gaps(data):
    runs = S.gap_runs(data["grid"])
    ref = L.load_table("eda_natural_gaps")
    assert len(runs) == len(ref)
    assert runs["length"].sum() == ref["length"].sum() == int((~data["grid"]["available"]).sum())
    assert sorted(runs["length"]) == sorted(ref["length"])


# ---------------------------------------------------------------- statistics
def test_describe_known_values():
    d = S.describe(pd.Series([1.0, 2.0, 3.0, 4.0, 100.0, np.nan]))
    assert d["Count"] == 5 and d["Mean"] == 22.0 and d["Median"] == 3.0
    assert d["Q1"] == 2.0 and d["Q3"] == 4.0 and d["IQR"] == 2.0 and d["Min"] == 1.0 and d["Max"] == 100.0
    assert np.isclose(d["Std. dev."], pd.Series([1, 2, 3, 4, 100.0]).std())
    assert d["Skewness"] > 0


def test_describe_empty():
    d = S.describe(pd.Series([], dtype=float))
    assert d["Count"] == 0 and np.isnan(d["Mean"])


def test_panel_series_weights_sites_equally():
    df = pd.DataFrame({"metro": "M", "site_id": ["a"] * 3 + ["b"],
                       "date": pd.to_datetime(["2021-01-01", "2021-01-02", "2021-01-03", "2021-01-01"]),
                       "pm25": [10.0, 10.0, 10.0, 2.0]})
    ts = S.panel_series(df, "MS")
    assert ts["panel_mean"].iloc[0] == 6.0 and ts["n_sites"].iloc[0] == 2


def test_gap_runs_simple():
    g = pd.DataFrame({"site_id": ["a"] * 6, "metro": "M", "date": pd.date_range("2021-01-01", periods=6),
                      "available": [True, False, False, True, False, True]})
    runs = S.gap_runs(g)
    assert runs["length"].tolist() == [2, 1]


def test_distance_band_summary(data):
    b = S.distance_band_summary(data["pairs"])
    assert b["Pairs"].sum() == len(data["pairs"])
    assert b["Median r"].iloc[0] > b["Median r"].iloc[-1]


# ---------------------------------------------------------------- filters
def test_filters_restrict_rows(data):
    fs = F.FilterState(metros=["Boston"], start=date(2022, 1, 1), end=date(2022, 12, 31), months=[1, 2],
                       include_outliers=False)
    d = F.filter_daily(data["daily"], fs)
    assert set(d["metro"]) == {"Boston"}
    assert d["date"].dt.year.eq(2022).all() and set(d["date"].dt.month) == {1, 2}
    assert not d["flag_outlier"].any() and d["is_observed"].all()
    miss = F.filter_daily(data["daily"], fs, "missing")
    assert not miss["is_observed"].any()
    am = F.filter_area_month(data["am"], fs)
    assert set(am["metro"]) == {"Boston"} and set(am["month_num"]) <= {1, 2}


def test_site_filter(data):
    site = data["sites"]["site_id"].iloc[0]
    fs = F.FilterState(metros=data["order"], sites=[site])
    assert set(F.filter_daily(data["daily"], fs)["site_id"]) == {site}
    assert set(F.filter_pairs(data["pairs"], fs)["site_a"]) == {site}


def test_empty_filters_do_not_raise(data):
    fs = F.FilterState(metros=[], years=[], months=[])
    d = F.filter_daily(data["daily"], fs)
    g = F.filter_grid(data["grid"], fs)
    assert d.empty and g.empty
    # every statistic and chart must handle the empty selection
    S.describe_by(d, "metro"); S.metro_summary(d, g); S.panel_series(d); S.gap_length_table(S.gap_runs(g))
    S.box_stats(d, "metro"); S.distance_band_summary(F.filter_pairs(data["pairs"], fs)); S.outlier_summary(d)
    figs = [Ch.metro_rank_bar(S.metro_summary(d, g)), Ch.trend_lines(S.panel_series(d), [], "Monthly"),
            Ch.panel_ci(F.filter_area_month(data["am"], fs), []), Ch.histogram(d["pm25"], d["flag_outlier"], True, None),
            Ch.box_plot(S.box_stats(d, "metro"), "metro", "Metro", []), Ch.availability_donut(0, 0),
            Ch.distance_scatter(F.filter_pairs(data["pairs"], fs), pd.DataFrame()),
            Ch.heatmap(pd.DataFrame(), "t", "x", "y")]
    assert all(isinstance(f, go.Figure) for f in figs)
    assert I.overview(S.metro_summary(d, g), 0, 0, 0) == []


# ---------------------------------------------------------------- charts
def test_chart_functions_return_figures(data):
    fs = F.FilterState(metros=data["order"])
    o, g = F.filter_daily(data["daily"], fs), F.filter_grid(data["grid"], fs)
    order = data["order"]
    figs = {
        "map": Ch.site_map(S.site_summary(o, g, data["sites"])),
        "rank": Ch.metro_rank_bar(S.metro_summary(o, g)),
        "donut": Ch.availability_donut(int(g["available"].sum()), int((~g["available"]).sum())),
        "trend10": Ch.trend_lines(S.panel_series(o, "W"), order, "Weekly"),
        "trend2": Ch.trend_lines(S.panel_series(o[o["metro"].isin(order[:2])], "MS"), order, "Monthly"),
        "ci": Ch.panel_ci(data["am"], order),
        "heat": Ch.heatmap(S.calendar_matrix(o, "metro", "month", order), "t", "Month", None),
        "hist": Ch.histogram(o["pm25"], o["flag_outlier"], True, None),
        "box": Ch.box_plot(S.box_stats(o, "metro"), "metro", "Metro", order),
        "scatter": Ch.site_scatter(S.site_summary(o, g, data["sites"]), "elevation", "Elevation (m)"),
        "dist": Ch.distance_scatter(data["pairs"], S.distance_bins(data["pairs"])),
        "bar": Ch.bar(pd.DataFrame({"a": ["x"], "b": [1]}), "a", "b", "t", "x", "y", "%{y}"),
    }
    for name, f in figs.items():
        assert isinstance(f, go.Figure), name
        assert f.layout.title.text, f"{name} has no title"
        assert len(f.data) > 0, f"{name} is empty"
    assert C.PM in (figs["hist"].layout.xaxis.title.text or "")
    assert figs["rank"].layout.xaxis.range[0] == 0  # bars start at zero
    # ten metros -> small multiples in one hue, never ten colours
    colours = {t.line.color for t in figs["trend10"].data}
    assert colours == {C.SERIES[0]}
