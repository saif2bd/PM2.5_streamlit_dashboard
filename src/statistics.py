"""Aggregations and descriptive statistics used by the pages.

Aggregation rule for comparing metros over time: daily site values are first
averaged per site and period, then averaged across sites (a panel mean), so a
metro with more monitors does not weigh more heavily in its own time series.
Pooled site-day statistics (mean over all observed site-days) are used for the
distribution tables and the ranked bar chart, matching the notebook's EDA.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C

STAT_COLS = ["Count", "Mean", "Median", "Std. dev.", "Min", "Q1", "Q3", "IQR", "Max", "Skewness"]


def describe(values: pd.Series) -> dict:
    """Descriptive statistics of one numeric series (NaN ignored)."""
    v = pd.to_numeric(values, errors="coerce").dropna().astype(float)
    if v.empty:
        return {k: np.nan for k in STAT_COLS} | {"Count": 0}
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    return {"Count": int(v.size), "Mean": v.mean(), "Median": med, "Std. dev.": v.std(ddof=1) if v.size > 1 else np.nan,
            "Min": v.min(), "Q1": q1, "Q3": q3, "IQR": q3 - q1, "Max": v.max(),
            "Skewness": v.skew() if v.size > 2 else np.nan}


def describe_by(df: pd.DataFrame, by: str, value: str = "pm25", order: list | None = None) -> pd.DataFrame:
    """Descriptive statistics per group, plus an 'All selected' row."""
    if df.empty:
        return pd.DataFrame(columns=[by] + STAT_COLS)
    rows = [{by: k, **describe(g[value])} for k, g in df.groupby(by, observed=True)]
    out = pd.DataFrame(rows)
    if order is not None:
        out[by] = pd.Categorical(out[by], [o for o in order if o in set(out[by])], ordered=True)
        out = out.sort_values(by)
        out[by] = out[by].astype(object)
    out = pd.concat([out, pd.DataFrame([{by: "All selected", **describe(df[value])}])], ignore_index=True)
    return out


def box_stats(df: pd.DataFrame, by: str, value: str = "pm25") -> pd.DataFrame:
    """Tukey box-plot statistics per group (whiskers at the most extreme
    values within 1.5 × IQR), plus the true maximum so extremes stay visible."""
    rows = []
    for k, g in df.groupby(by, observed=True):
        v = g[value].dropna().to_numpy(float)
        if v.size == 0:
            continue
        q1, med, q3 = np.percentile(v, [25, 50, 75])
        iqr = q3 - q1
        lo = v[v >= q1 - 1.5 * iqr].min()
        hi = v[v <= q3 + 1.5 * iqr].max()
        rows.append({by: k, "q1": q1, "median": med, "q3": q3, "lower": lo, "upper": hi, "mean": v.mean(),
                     "max": v.max(), "min": v.min(), "n": v.size, "n_beyond": int(((v < lo) | (v > hi)).sum())})
    return pd.DataFrame(rows)


def metro_summary(daily_obs: pd.DataFrame, grid: pd.DataFrame | None = None) -> pd.DataFrame:
    """Per-metro pooled PM2.5 statistics, site counts and coverage."""
    if daily_obs.empty:
        return pd.DataFrame(columns=["metro", "mean", "median", "n_days", "n_sites", "coverage_pct", "n_outliers"])
    g = daily_obs.groupby("metro")
    out = pd.DataFrame({"mean": g["pm25"].mean(), "median": g["pm25"].median(), "sd": g["pm25"].std(),
                        "n_days": g.size(), "n_sites": g["site_id"].nunique(),
                        "n_outliers": g["flag_outlier"].sum().astype(int)})
    if grid is not None and not grid.empty:
        cov = grid.groupby("metro")["available"].mean() * 100
        out["coverage_pct"] = cov
    return out.reset_index().sort_values("mean", ascending=False).reset_index(drop=True)


def site_summary(daily_obs: pd.DataFrame, grid: pd.DataFrame, sites: pd.DataFrame) -> pd.DataFrame:
    """Per-site mean PM2.5 and coverage inside the active filter."""
    cov = grid.groupby("site_id")["available"].agg(coverage_pct=lambda s: s.mean() * 100, grid_days="size")
    pm = daily_obs.groupby("site_id")["pm25"].agg(mean_pm25="mean", n_days="size")
    out = sites.drop(columns=["mean_pm25", "n_days", "coverage_pct"]).merge(cov, on="site_id", how="inner")
    out = out.merge(pm, on="site_id", how="left")
    out["n_days"] = out["n_days"].fillna(0).astype(int)
    return out


def panel_series(daily_obs: pd.DataFrame, freq: str = "MS", min_days: int = 0, min_sites: int = 1) -> pd.DataFrame:
    """Metro panel mean per period: site-period means, then mean across sites.

    freq: 'D' daily, 'W' weekly, 'MS' monthly. A site contributes to a period
    only with at least `min_days` observed days in it, and a metro-period is
    kept only with at least `min_sites` contributing sites. With freq='MS',
    min_days=20 and min_sites=3 this reproduces the notebook's reference
    panel (area_month.parquet). Returns metro, period, panel_mean, n_sites
    and n_site_days.
    """
    if daily_obs.empty:
        return pd.DataFrame(columns=["metro", "period", "panel_mean", "n_sites", "n_site_days"])
    d = daily_obs[["metro", "site_id", "date", "pm25"]].copy()
    if freq == "D":
        d["period"] = d["date"]
    elif freq.startswith("W"):
        d["period"] = d["date"].dt.to_period("W-SUN").dt.start_time
    else:
        d["period"] = d["date"].dt.to_period("M").dt.to_timestamp()
    site = d.groupby(["metro", "site_id", "period"], as_index=False)["pm25"].agg(site_mean="mean", n="size")
    site = site[site["n"] >= min_days]
    out = site.groupby(["metro", "period"], as_index=False).agg(panel_mean=("site_mean", "mean"),
                                                                n_sites=("site_id", "nunique"),
                                                                n_site_days=("n", "sum"))
    out = out[out["n_sites"] >= min_sites]
    return out.sort_values(["metro", "period"]).reset_index(drop=True)


def calendar_matrix(daily_obs: pd.DataFrame, rows: str = "metro", cols: str = "month",
                    order: list | None = None) -> pd.DataFrame:
    """Mean PM2.5 matrix (metro × calendar month or metro × year), using
    site-level means first so each site counts once per cell."""
    if daily_obs.empty:
        return pd.DataFrame()
    site = daily_obs.groupby([rows, "site_id", cols], as_index=False)["pm25"].mean()
    mat = site.groupby([rows, cols])["pm25"].mean().unstack(cols)
    if order is not None:
        mat = mat.reindex([o for o in order if o in mat.index])
    return mat


def monthly_correlation(area_month: pd.DataFrame) -> pd.DataFrame:
    """Pearson correlation between metros' monthly panel-mean series."""
    wide = area_month.pivot_table(index="month_start", columns="metro", values="panel_mean")
    return wide.corr(min_periods=6)


def gap_runs(grid: pd.DataFrame) -> pd.DataFrame:
    """Runs of consecutive missing days per site inside the filtered grid.

    Runs are cut at the edges of the selected period, so a gap that starts
    before the period counts only the days inside it.
    """
    if grid.empty:
        return pd.DataFrame(columns=["site_id", "metro", "start", "end", "length"])
    g = grid.sort_values(["site_id", "date"])
    miss = ~g["available"].to_numpy()
    new_site = g["site_id"].ne(g["site_id"].shift()).to_numpy()
    step = g["date"].diff().dt.days.ne(1).to_numpy()
    start_run = miss & (new_site | step | ~np.roll(miss, 1))
    start_run[0] = miss[0]
    run_id = np.cumsum(start_run)
    r = g.loc[miss].assign(run=run_id[miss])
    out = r.groupby("run").agg(site_id=("site_id", "first"), metro=("metro", "first"),
                               start=("date", "min"), end=("date", "max"), length=("date", "size"))
    return out.reset_index(drop=True)


GAP_BINS = [0, 1, 3, 7, 14, 30, 90, np.inf]
GAP_LABELS = ["1 day", "2–3 days", "4–7 days", "8–14 days", "15–30 days", "31–90 days", "> 90 days"]


def gap_length_table(runs: pd.DataFrame) -> pd.DataFrame:
    """Number of gaps and missing site-days per gap-length band."""
    if runs.empty:
        return pd.DataFrame({"band": GAP_LABELS, "gaps": 0, "missing_days": 0, "share_days": 0.0})
    band = pd.cut(runs["length"], GAP_BINS, labels=GAP_LABELS, right=True)
    t = runs.groupby(band, observed=False)["length"].agg(gaps="size", missing_days="sum").reset_index()
    t = t.rename(columns={"length": "band"})
    t.columns = ["band", "gaps", "missing_days"]
    total = t["missing_days"].sum()
    t["share_days"] = t["missing_days"] / total if total else 0.0
    return t


def missing_heatmap_matrix(grid: pd.DataFrame, freq: str = "W") -> pd.DataFrame:
    """Share of missing days per site and week (or month)."""
    if grid.empty:
        return pd.DataFrame()
    per = grid["date"].dt.to_period("W-SUN" if freq == "W" else "M").dt.start_time
    m = (~grid["available"]).groupby([grid["site_label"], per]).mean().unstack()
    return m.sort_index()


def distance_bins(pairs: pd.DataFrame, width: int = C.DIST_BIN_KM, max_km: int = C.DIST_MAX_KM) -> pd.DataFrame:
    """Median and inter-quartile range of correlation per distance band."""
    if pairs.empty:
        return pd.DataFrame(columns=["band", "mid_km", "n_pairs", "median", "q1", "q3"])
    edges = np.arange(0, max_km + width, width)
    b = pd.cut(pairs["distance_km"], edges, right=False)
    t = pairs.groupby(b, observed=True)["correlation"].agg(
        n_pairs="size", median="median", q1=lambda s: s.quantile(0.25), q3=lambda s: s.quantile(0.75)).reset_index()
    t["mid_km"] = t["distance_km"].map(lambda iv: iv.left + width / 2).astype(float)
    t["band"] = t["distance_km"].map(lambda iv: f"{int(iv.left)}–{int(iv.right)} km")
    return t.drop(columns="distance_km")


DIST_BANDS = [0, 25, 50, 100, 200, 300, 500.0001]
DIST_BAND_LABELS = ["< 25 km", "25–50 km", "50–100 km", "100–200 km", "200–300 km", "300–500 km"]


def distance_band_summary(pairs: pd.DataFrame) -> pd.DataFrame:
    """Correlation summary in decision-friendly distance bands."""
    if pairs.empty:
        return pd.DataFrame(columns=["Distance band", "Pairs", "Median r", "Q1", "Q3", "Share r ≥ 0.8"])
    b = pd.cut(pairs["distance_km"], DIST_BANDS, labels=DIST_BAND_LABELS, right=False)
    t = pairs.groupby(b, observed=False)["correlation"].agg(
        Pairs="size", **{"Median r": "median", "Q1": lambda s: s.quantile(0.25), "Q3": lambda s: s.quantile(0.75),
                         "Share r ≥ 0.8": lambda s: (s >= 0.8).mean() if len(s) else np.nan}).reset_index()
    return t.rename(columns={"distance_km": "Distance band"})


def spearman(x: pd.Series, y: pd.Series) -> float:
    """Spearman rank correlation without SciPy."""
    if len(x) < 3:
        return float("nan")
    return float(pd.Series(x).rank().corr(pd.Series(y).rank()))


def outlier_summary(daily_obs: pd.DataFrame) -> pd.DataFrame:
    """Flagged-outlier counts and shares per metro, with PM2.5 of flagged days."""
    if daily_obs.empty:
        return pd.DataFrame(columns=["metro", "site_days", "flagged", "share_pct", "median_flagged", "max_flagged"])
    g = daily_obs.groupby("metro")
    out = pd.DataFrame({"site_days": g.size(), "flagged": g["flag_outlier"].sum().astype(int)})
    fl = daily_obs[daily_obs["flag_outlier"]].groupby("metro")["pm25"]
    out["share_pct"] = out["flagged"] / out["site_days"] * 100
    out["median_flagged"] = fl.median()
    out["max_flagged"] = fl.max()
    return out.reset_index().sort_values("share_pct", ascending=False).reset_index(drop=True)
