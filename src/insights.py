"""Data-derived written insights. Each function computes its numbers from
the filtered data and returns short markdown sentences; nothing is hard-coded.
Wording separates what was measured from how it may be read, and makes no
causal or health claims.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C


def _fmt(v: float, d: int = 2) -> str:
    return "n/a" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:,.{d}f}"


def overview(summary: pd.DataFrame, n_obs: int, n_miss: int, n_flag: int) -> list[str]:
    out = []
    if len(summary) >= 2:
        hi, lo = summary.iloc[0], summary.iloc[-1]
        out.append(f"**Highest vs lowest:** {hi['metro']} has the highest mean daily PM2.5 "
                   f"({_fmt(hi['mean'])} {C.UNIT}) and {lo['metro']} the lowest ({_fmt(lo['mean'])} {C.UNIT}); "
                   f"a gap of {_fmt(hi['mean'] - lo['mean'])} {C.UNIT} across the selected metros.")
        skew = summary.assign(diff=summary["mean"] - summary["median"]).sort_values("diff", ascending=False).iloc[0]
        out.append(f"**Skew:** every selected metro's mean exceeds its median; the largest difference is "
                   f"{skew['metro']} ({_fmt(skew['diff'])} {C.UNIT}), so a few high days pull the average up."
                   if (summary["mean"] > summary["median"]).all() else
                   f"**Skew:** the mean–median difference is largest in {skew['metro']} ({_fmt(skew['diff'])} {C.UNIT}).")
    elif len(summary) == 1:
        r = summary.iloc[0]
        out.append(f"**{r['metro']}:** mean {_fmt(r['mean'])} {C.UNIT}, median {_fmt(r['median'])} {C.UNIT}.")
    total = n_obs + n_miss
    if total:
        cov_line = f"**Completeness:** {n_obs / total:.1%} of {total:,} site-days in the selection have a valid daily value"
        if "coverage_pct" in summary and summary["coverage_pct"].notna().any():
            w = summary.sort_values("coverage_pct").iloc[0]
            cov_line += f"; the least complete metro is {w['metro']} ({_fmt(w['coverage_pct'], 1)}%)"
        out.append(cov_line + f". {n_flag:,} observed site-days ({(n_flag / n_obs if n_obs else 0):.2%}) carry an outlier flag.")
    return out


def trends(ts_month: pd.DataFrame, cal: pd.DataFrame) -> list[str]:
    out = []
    if ts_month.empty:
        return out
    pk = ts_month.loc[ts_month["panel_mean"].idxmax()]
    lw = ts_month.loc[ts_month["panel_mean"].idxmin()]
    out.append(f"**Peak month:** the highest monthly panel mean is {pk['metro']} in {pk['period']:%B %Y} "
               f"({_fmt(pk['panel_mean'])} {C.UNIT}, {int(pk['n_sites'])} sites); the lowest is {lw['metro']} in "
               f"{lw['period']:%B %Y} ({_fmt(lw['panel_mean'])} {C.UNIT}).")
    if cal is not None and not cal.empty and cal.shape[1] >= 3:
        col_mean = cal.mean(axis=0)
        hi_m, lo_m = int(col_mean.idxmax()), int(col_mean.idxmin())
        out.append(f"**Seasonality:** averaged over the selected metros, {C.MONTH_NAMES[hi_m - 1]} has the highest "
                   f"calendar-month mean ({_fmt(col_mean.max())} {C.UNIT}) and {C.MONTH_NAMES[lo_m - 1]} the lowest "
                   f"({_fmt(col_mean.min())} {C.UNIT}).")
        rng = (cal.max(axis=1) - cal.min(axis=1)).sort_values(ascending=False)
        if len(rng) >= 2:
            out.append(f"**Seasonal range:** {rng.index[0]} varies most across calendar months "
                       f"({_fmt(rng.iloc[0])} {C.UNIT} between its highest and lowest month) and {rng.index[-1]} least "
                       f"({_fmt(rng.iloc[-1])} {C.UNIT}). The data show when levels are high, not why.")
    return out


def distribution(stats: pd.DataFrame, by: str) -> list[str]:
    out = []
    s = stats[stats[by] != "All selected"]
    allr = stats[stats[by] == "All selected"]
    if not allr.empty and allr.iloc[0]["Count"] > 0:
        a = allr.iloc[0]
        out.append(f"**Right-skewed:** across {int(a['Count']):,} site-days the mean ({_fmt(a['Mean'])} {C.UNIT}) exceeds "
                   f"the median ({_fmt(a['Median'])} {C.UNIT}) and skewness is {_fmt(a['Skewness'])}; half of all days "
                   f"lie between {_fmt(a['Q1'])} and {_fmt(a['Q3'])} {C.UNIT}, while the maximum is {_fmt(a['Max'], 1)} {C.UNIT}.")
    if len(s) >= 2:
        w = s.sort_values("IQR", ascending=False)
        out.append(f"**Spread:** the inter-quartile range is widest for {w.iloc[0][by]} ({_fmt(w.iloc[0]['IQR'])} {C.UNIT}) "
                   f"and narrowest for {w.iloc[-1][by]} ({_fmt(w.iloc[-1]['IQR'])} {C.UNIT}).")
        neg = s[s["Min"] < 0]
        if len(neg):
            out.append(f"**Small negative values:** {len(neg)} group(s) contain slightly negative daily means "
                       f"(lowest {_fmt(s['Min'].min())} {C.UNIT}). They are within the instrument tolerance kept by "
                       "the validity rule ([-10, 2000] µg/m³) and were not altered.")
    return out


def quality(miss_by_metro: pd.DataFrame, runs: pd.DataFrame, excl: pd.DataFrame) -> list[str]:
    out = []
    if not miss_by_metro.empty:
        w = miss_by_metro.sort_values("missing_pct", ascending=False).iloc[0]
        out.append(f"**Least complete metro:** {w['metro']} misses {_fmt(w['missing_pct'], 1)}% of its site-days "
                   f"({int(w['missing_days']):,} days).")
    if not runs.empty:
        lg = runs.sort_values("length", ascending=False).iloc[0]
        long_share = runs.loc[runs["length"] > 30, "length"].sum() / runs["length"].sum()
        out.append(f"**Long gaps:** the longest run of missing days is {int(lg['length'])} days at site {lg['site_id']} "
                   f"({lg['metro']}, from {lg['start']:%d %b %Y}); gaps longer than 30 days hold {long_share:.0%} of all "
                   f"missing site-days, although most gaps ({(runs['length'] <= 7).mean():.0%}) last a week or less.")
    if not excl.empty:
        top = excl.groupby("stage")["rows_removed"].sum().sort_values(ascending=False)
        out.append(f"**Largest exclusion:** '{top.index[0]}' removed {int(top.iloc[0]):,} rows "
                   f"({top.iloc[0] / top.sum():.0%} of all removed rows in the steps shown).")
    return out


def spatial(pairs: pd.DataFrame, bands: pd.DataFrame, rho: float) -> list[str]:
    out = []
    if pairs.empty or bands.empty:
        return out
    b = bands[bands["Pairs"] > 0]
    first, last = b.iloc[0], b.iloc[-1]
    trend = "decreases" if rho < -0.1 else ("increases" if rho > 0.1 else "shows no clear monotonic change")
    out.append(f"**Distance decay:** correlation {trend} with distance (Spearman ρ = {_fmt(rho)} over "
               f"{len(pairs):,} pairs). Median r is {_fmt(first['Median r'])} for {first['Distance band']} and "
               f"{_fmt(last['Median r'])} for {last['Distance band']}.")
    near = pairs[pairs["distance_km"] < 50]
    if len(near):
        out.append(f"**Near neighbours:** {(near['correlation'] >= 0.8).mean():.0%} of the {len(near):,} pairs closer "
                   "than 50 km correlate at r ≥ 0.8, which supports using nearby monitors as donors for gap filling.")
    low = pairs[pairs["correlation"] < 0.3]
    if len(low):
        out.append(f"**Weakly related pairs:** {len(low):,} pairs ({len(low) / len(pairs):.0%}) have r < 0.3; "
                   f"their median distance is {_fmt(low['distance_km'].median(), 0)} km.")
    return out
