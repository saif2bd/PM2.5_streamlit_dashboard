"""Plotly figure builders. Every function returns a go.Figure with a title,
axis labels with units, a legend where more than one series is drawn, and
hover templates. None of them colour-code more than three series at once.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import config as C


def style(fig: go.Figure, title: str, x: str | None = None, y: str | None = None, height: int = 420,
          legend: bool = True) -> go.Figure:
    """Apply the shared academic style."""
    fig.update_layout(
        template="plotly_white",
        title={"text": title, "x": 0, "xanchor": "left", "font": {"size": 16, "color": C.INK}},
        font={"family": C.FONT, "size": 13, "color": C.INK},
        paper_bgcolor=C.SURFACE, plot_bgcolor=C.SURFACE, height=height,
        margin={"l": 60, "r": 20, "t": 60, "b": 50},
        hoverlabel={"bgcolor": "white", "font_size": 13, "font_family": C.FONT},
        showlegend=legend,
        legend={"orientation": "h", "yanchor": "top", "y": -0.18, "xanchor": "left", "x": 0, "title_text": ""},
    )
    fig.update_xaxes(gridcolor=C.GRID, linecolor="#bdbdbd", zeroline=False, title_font={"color": C.INK2})
    fig.update_yaxes(gridcolor=C.GRID, linecolor="#bdbdbd", zeroline=False, title_font={"color": C.INK2})
    if x is not None:
        fig.update_xaxes(title_text=x)
    if y is not None:
        fig.update_yaxes(title_text=y)
    return fig


def empty_figure(title: str, message: str = "No data for the current filter selection") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, x=0.5, y=0.5, xref="paper", yref="paper",
                       font={"size": 14, "color": C.INK2})
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return style(fig, title, legend=False, height=300)


# ---------------------------------------------------------------- overview
def site_map(site_sum: pd.DataFrame) -> go.Figure:
    """US map of monitoring sites: colour = mean PM2.5, size = coverage."""
    title = "Monitoring sites by mean PM2.5 and coverage"
    d = site_sum.dropna(subset=["mean_pm25"])
    if d.empty:
        return empty_figure(title)
    cov = d["coverage_pct"].clip(lower=50)
    size = 7 + (cov - 50) / 50 * 13
    fig = go.Figure(go.Scattergeo(
        lon=d["lon"], lat=d["lat"], mode="markers",
        marker={"size": size, "color": d["mean_pm25"], "colorscale": C.SEQ_SCALE, "cmin": float(d["mean_pm25"].min()),
                "cmax": float(d["mean_pm25"].max()), "line": {"width": 1, "color": "white"}, "opacity": 0.95,
                "colorbar": {"title": {"text": "Mean<br>PM2.5<br>(µg/m³)"}, "thickness": 14, "len": 0.75}},
        customdata=np.stack([d["site_id"], d["metro"], d["mean_pm25"], d["coverage_pct"], d["n_days"],
                             d["setting"]], axis=1),
        hovertemplate=("<b>Site %{customdata[0]}</b><br>Metro: %{customdata[1]}<br>"
                       "Mean PM2.5: %{customdata[2]:.2f} µg/m³<br>Coverage: %{customdata[3]:.1f}%<br>"
                       "Observed days: %{customdata[4]:,}<br>Setting: %{customdata[5]}<extra></extra>"),
        name="Monitoring site"))
    fig.update_geos(scope="usa", projection_type="albers usa", showland=True, landcolor="#f5f5f5",
                    subunitcolor="#cfcfcf", countrycolor="#cfcfcf", showlakes=False, bgcolor=C.SURFACE)
    style(fig, title, legend=False, height=520)
    fig.update_layout(margin={"l": 0, "r": 0, "t": 50, "b": 0}, geo={"domain": {"x": [0, 0.94], "y": [0, 1]}})
    return fig


def metro_rank_bar(summary: pd.DataFrame) -> go.Figure:
    """Horizontal ranked bars of mean PM2.5 per metro, with median markers."""
    title = "Mean daily PM2.5 by metropolitan area (ranked)"
    if summary.empty:
        return empty_figure(title)
    d = summary.sort_values("mean")
    fig = go.Figure()
    fig.add_bar(y=d["metro"], x=d["mean"], orientation="h", name="Mean", marker_color=C.SERIES[0],
                text=d["mean"].map(lambda v: f"{v:.2f}"), textposition="outside", cliponaxis=False,
                customdata=np.stack([d["median"], d["n_sites"], d["n_days"]], axis=1),
                hovertemplate=("<b>%{y}</b><br>Mean: %{x:.2f} µg/m³<br>Median: %{customdata[0]:.2f} µg/m³<br>"
                               "Sites: %{customdata[1]}<br>Observed site-days: %{customdata[2]:,}<extra></extra>"))
    fig.add_scatter(y=d["metro"], x=d["median"], mode="markers", name="Median",
                    marker={"symbol": "diamond", "size": 10, "color": C.SERIES[1], "line": {"width": 1.5, "color": "white"}},
                    hovertemplate="<b>%{y}</b><br>Median: %{x:.2f} µg/m³<extra></extra>")
    style(fig, title, x=f"Mean daily {C.PM}", y=None, height=max(320, 42 * len(d) + 120))
    fig.update_xaxes(rangemode="tozero", range=[0, float(d["mean"].max()) * 1.15])
    return fig


def availability_donut(n_obs: int, n_miss: int) -> go.Figure:
    title = "Observed vs missing site-days"
    if n_obs + n_miss == 0:
        return empty_figure(title)
    tot = n_obs + n_miss
    fig = go.Figure(go.Pie(labels=[f"Observed ({n_obs / tot:.2%})", f"Missing ({n_miss / tot:.2%})"],
                           values=[n_obs, n_miss], hole=0.6, sort=False, direction="clockwise",
                           marker={"colors": [C.SERIES[0], C.NEUTRAL], "line": {"color": "white", "width": 2}},
                           textinfo="none",
                           hovertemplate="%{label}: %{value:,} site-days<extra></extra>"))
    style(fig, title, height=380)
    fig.add_annotation(text=f"<b>{n_obs / (n_obs + n_miss):.1%}</b><br>coverage", x=0.5, y=0.5, showarrow=False,
                       font={"size": 15})
    return fig


# ---------------------------------------------------------------- trends
def trend_lines(ts: pd.DataFrame, order: list[str], freq_label: str) -> go.Figure:
    """Panel-mean time series per metro. Up to three metros share one axis
    (hue + dash); more metros are drawn as small multiples in one colour."""
    title = f"{freq_label} PM2.5 panel mean by metropolitan area"
    if ts.empty:
        return empty_figure(title)
    metros = [m for m in order if m in set(ts["metro"])]
    hover = ("<b>%{fullData.name}</b><br>%{x|%d %b %Y}<br>Panel mean: %{y:.2f} µg/m³"
             "<br>Contributing sites: %{customdata[0]}<extra></extra>")
    if len(metros) <= 3:
        fig = go.Figure()
        for i, m in enumerate(metros):
            d = ts[ts["metro"] == m]
            fig.add_scatter(x=d["period"], y=d["panel_mean"], mode="lines", name=m,
                            line={"color": C.SERIES[i], "dash": C.DASHES[i], "width": 2},
                            customdata=d[["n_sites"]].to_numpy(), hovertemplate=hover)
        style(fig, title, x="Date", y=C.PM, height=430)
        fig.update_yaxes(rangemode="tozero")
        return fig
    ncols = 2
    nrows = int(np.ceil(len(metros) / ncols))
    fig = make_subplots(rows=nrows, cols=ncols, shared_xaxes=True, shared_yaxes=True, subplot_titles=metros,
                        vertical_spacing=0.06 if nrows > 3 else 0.1, horizontal_spacing=0.05)
    for i, m in enumerate(metros):
        d = ts[ts["metro"] == m]
        fig.add_scatter(x=d["period"], y=d["panel_mean"], mode="lines", name=m, showlegend=False,
                        line={"color": C.SERIES[0], "width": 1.6}, customdata=d[["n_sites"]].to_numpy(),
                        hovertemplate=hover, row=i // ncols + 1, col=i % ncols + 1)
    style(fig, title + " (small multiples, shared scales)", legend=False, height=170 * nrows + 110)
    fig.update_yaxes(range=[min(0.0, float(ts["panel_mean"].min())), float(ts["panel_mean"].max()) * 1.05])
    for r in range(1, nrows + 1):
        fig.update_yaxes(title_text=C.PM if r == (nrows + 1) // 2 else None, row=r, col=1)
    fig.update_annotations(font={"size": 13, "color": C.INK})
    return fig


def panel_ci(am: pd.DataFrame, order: list[str]) -> go.Figure:
    """Monthly panel mean with its 95% confidence interval (area_month)."""
    title = "Monthly panel mean with 95% confidence interval"
    if am.empty:
        return empty_figure(title)
    metros = [m for m in order if m in set(am["metro"])]
    ncols = 1 if len(metros) == 1 else 2
    nrows = int(np.ceil(len(metros) / ncols))
    fig = make_subplots(rows=nrows, cols=ncols, shared_xaxes=True, shared_yaxes=True, subplot_titles=metros,
                        vertical_spacing=0.06 if nrows > 3 else 0.12, horizontal_spacing=0.05)
    for i, m in enumerate(metros):
        d = am[am["metro"] == m].sort_values("month_start")
        r, c = i // ncols + 1, i % ncols + 1
        first = i == 0
        fig.add_scatter(x=pd.concat([d["month_start"], d["month_start"][::-1]]),
                        y=pd.concat([d["ci_high"], d["ci_low"][::-1]]), fill="toself", mode="lines",
                        line={"width": 0}, fillcolor="rgba(37,125,224,0.18)", hoverinfo="skip",
                        name="95% confidence interval", legendgroup="ci", showlegend=first, row=r, col=c)
        fig.add_scatter(x=d["month_start"], y=d["panel_mean"], mode="lines+markers", name="Panel mean",
                        legendgroup="mean", showlegend=first, line={"color": C.SERIES[0], "width": 1.8},
                        marker={"size": 4},
                        customdata=np.stack([d["ci_low"], d["ci_high"], d["n_sites"]], axis=1),
                        hovertemplate=(f"<b>{m}</b><br>%{{x|%b %Y}}<br>Panel mean: %{{y:.2f}} µg/m³<br>"
                                       "95% CI: %{customdata[0]:.2f} – %{customdata[1]:.2f}<br>"
                                       "Sites: %{customdata[2]}<extra></extra>"), row=r, col=c)
    style(fig, title, height=max(380, 175 * nrows + 130))
    fig.update_layout(legend={"y": -0.06 if nrows > 2 else -0.15})
    # identical y-range in every panel so metros can be compared by height
    fig.update_yaxes(range=[min(0.0, float(am["ci_low"].min())), float(am["ci_high"].max()) * 1.05])
    for r in range(1, nrows + 1):
        fig.update_yaxes(title_text=C.PM if r == (nrows + 1) // 2 else None, row=r, col=1)
    fig.update_annotations(font={"size": 13, "color": C.INK})
    return fig


def heatmap(mat: pd.DataFrame, title: str, x_label: str, y_label: str | None, z_label: str = "Mean<br>PM2.5<br>(µg/m³)",
            x_ticktext: list[str] | None = None, fmt: str = ".1f", colorscale=None, zmin=None, zmax=None,
            hover_z: str = "Mean PM2.5: %{z:.2f} µg/m³", height: int | None = None, show_text: bool = True) -> go.Figure:
    if mat is None or mat.empty:
        return empty_figure(title)
    x = list(mat.columns)
    fig = go.Figure(go.Heatmap(
        z=mat.to_numpy(float), x=x_ticktext or [str(c) for c in x], y=[str(i) for i in mat.index],
        colorscale=colorscale or C.SEQ_SCALE, zmin=zmin, zmax=zmax, xgap=2, ygap=2,
        texttemplate=f"%{{z:{fmt}}}" if show_text else None, textfont={"size": 11},
        colorbar={"title": {"text": z_label}, "thickness": 14},
        hovertemplate=f"%{{y}} · %{{x}}<br>{hover_z}<extra></extra>"))
    style(fig, title, x=x_label, y=y_label, legend=False, height=height or max(320, 34 * len(mat) + 140))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=False, type="category")
    return fig


# ---------------------------------------------------------------- distributions
def histogram(values: pd.Series, flagged: pd.Series | None, log_y: bool, x_max: float | None, nbins: int = 120) -> go.Figure:
    """Histogram of daily PM2.5; flagged outliers overlaid in a second colour
    (overlay, not stack, so heights stay correct on a log axis)."""
    title = "Distribution of daily PM2.5 (site-days)"
    if values.empty:
        return empty_figure(title)
    hi = float(values.max()) if x_max is None else x_max
    lo = min(0.0, float(values.min()))
    size = (hi - lo) / nbins
    fig = go.Figure()
    base = values if flagged is None else values[~flagged]
    fig.add_histogram(x=base, name="Not flagged", marker_color=C.SERIES[0], opacity=0.85,
                      xbins={"start": lo, "end": hi + size, "size": size},
                      hovertemplate="PM2.5 %{x} µg/m³<br>Site-days: %{y:,}<extra></extra>")
    if flagged is not None and flagged.any():
        fig.add_histogram(x=values[flagged], name="Flagged outlier", marker_color=C.SERIES[1], opacity=0.85,
                          xbins={"start": lo, "end": hi + size, "size": size},
                          hovertemplate="PM2.5 %{x} µg/m³<br>Flagged site-days: %{y:,}<extra></extra>")
    fig.update_layout(barmode="overlay", bargap=0.0, legend={"traceorder": "normal"})
    style(fig, title, x=C.PM, y="Number of site-days" + (" (log scale)" if log_y else ""), height=420)
    if log_y:
        fig.update_yaxes(type="log")
    fig.update_xaxes(range=[lo, hi])
    return fig


def box_plot(bs: pd.DataFrame, by: str, x_label: str, order: list) -> go.Figure:
    """Pre-computed Tukey box plots with the maximum marked, so extremes are
    shown without drawing every one of ~130,000 points."""
    title = f"PM2.5 spread by {x_label.lower()} (box = Q1–Q3, whiskers = 1.5 × IQR)"
    if bs.empty:
        return empty_figure(title)
    d = bs.set_index(by).reindex([o for o in order if o in set(bs[by])]).reset_index()
    labels = [str(v) for v in d[by]]
    fig = go.Figure()
    fig.add_trace(go.Box(x=labels, q1=d["q1"], median=d["median"], q3=d["q3"], lowerfence=d["lower"],
                         upperfence=d["upper"], mean=d["mean"], name="Daily PM2.5 distribution",
                         marker_color=C.SERIES[0], fillcolor="rgba(37,125,224,0.25)", line={"width": 1.6},
                         boxmean=True, hoverinfo="y"))
    fig.add_scatter(x=labels, y=d["max"], mode="markers", name="Maximum (beyond whisker)",
                    marker={"symbol": "x-thin", "size": 10, "line": {"width": 2, "color": C.SERIES[1]}},
                    customdata=np.stack([d["n"], d["n_beyond"]], axis=1),
                    hovertemplate=("%{x}<br>Maximum: %{y:.1f} µg/m³<br>Site-days: %{customdata[0]:,}<br>"
                                   "Beyond whiskers: %{customdata[1]:,}<extra></extra>"))
    style(fig, title, x=x_label, y=C.PM, height=460)
    fig.update_yaxes(rangemode="tozero")
    return fig


def box_zoom_range(bs: pd.DataFrame) -> list[float]:
    """y-range that shows boxes and whiskers but not the extreme maxima."""
    if bs.empty:
        return [0, 1]
    return [min(0.0, float(bs["lower"].min())), float(bs["upper"].max()) * 1.1]


def bar(df: pd.DataFrame, x: str, y: str, title: str, x_label: str, y_label: str, hover: str,
        color: str = C.SERIES[0], horizontal: bool = False, text_fmt: str | None = None,
        log: bool = False, height: int = 380, customdata: list[str] | None = None) -> go.Figure:
    """Single-series bar chart (no legend needed)."""
    if df.empty:
        return empty_figure(title)
    kw = {"y": df[x], "x": df[y], "orientation": "h"} if horizontal else {"x": df[x], "y": df[y]}
    fig = go.Figure(go.Bar(**kw, marker_color=color, hovertemplate=hover + "<extra></extra>",
                           customdata=df[customdata].to_numpy() if customdata else None,
                           text=df[y].map(lambda v: format(v, text_fmt)) if text_fmt else None,
                           textposition="outside" if text_fmt else None, cliponaxis=False))
    style(fig, title, x=y_label if horizontal else x_label, y=x_label if horizontal else y_label,
          legend=False, height=height)
    val_axis = fig.update_xaxes if horizontal else fig.update_yaxes
    vmax = float(pd.to_numeric(df[y]).max())
    # headroom so value labels outside the bars are not clipped
    if log:
        vmin = float(pd.to_numeric(df[y])[pd.to_numeric(df[y]) > 0].min()) if (pd.to_numeric(df[y]) > 0).any() else 1.0
        val_axis(type="log", range=[np.log10(max(vmin, 1.0)) - 0.3 if vmin >= 1 else np.log10(vmin) - 0.3,
                                    np.log10(max(vmax, 1.0)) + (0.35 if text_fmt else 0.1)])
    else:
        val_axis(range=[0, vmax * (1.15 if text_fmt else 1.05) if vmax > 0 else 1])
    if not horizontal:
        fig.update_xaxes(type="category")
    return fig


def grouped_share_bar(df: pd.DataFrame, cat: str, cols: list[str], names: list[str], title: str, x_label: str,
                      y_label: str, pct: bool = True, height: int = 400) -> go.Figure:
    """Up to three series side by side (hue + pattern), e.g. outlier share."""
    if df.empty:
        return empty_figure(title)
    fig = go.Figure()
    patterns = ["", "/", "."]
    for i, (c, n) in enumerate(zip(cols, names)):
        fig.add_bar(x=df[cat], y=df[c], name=n, marker={"color": C.SERIES[i], "pattern_shape": patterns[i]},
                    hovertemplate=f"%{{x}}<br>{n}: %{{y:{'.2f' if pct else ',.0f'}}}{'%' if pct else ''}<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.25)
    style(fig, title, x=x_label, y=y_label, height=height)
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(type="category")
    return fig


def site_scatter(site_sum: pd.DataFrame, x: str, x_label: str) -> go.Figure:
    """Site mean PM2.5 against a site attribute, by location setting
    (three settings: hue + marker symbol)."""
    title = f"Site mean PM2.5 vs {x_label.split(' (')[0].lower()}, by location setting"
    d = site_sum.dropna(subset=["mean_pm25", x])
    if d.empty:
        return empty_figure(title)
    fig = go.Figure()
    for i, s in enumerate(sorted(d["setting"].unique())):
        g = d[d["setting"] == s]
        fig.add_scatter(x=g[x], y=g["mean_pm25"], mode="markers", name=s,
                        marker={"color": C.SERIES[i % 3], "symbol": C.SYMBOLS[i % 3], "size": 10,
                                "line": {"width": 1.5, "color": "white"}},
                        customdata=np.stack([g["site_id"], g["metro"], g["coverage_pct"]], axis=1),
                        hovertemplate=("<b>Site %{customdata[0]}</b> (%{customdata[1]})<br>"
                                       f"{x_label}: %{{x:,.1f}}<br>Mean PM2.5: %{{y:.2f}} µg/m³<br>"
                                       "Coverage: %{customdata[2]:.1f}%<extra></extra>"))
    style(fig, title, x=x_label, y=f"Site mean {C.PM}", height=420)
    fig.update_yaxes(rangemode="tozero")
    return fig


# ---------------------------------------------------------------- spatial
def distance_scatter(pairs: pd.DataFrame, bins: pd.DataFrame) -> go.Figure:
    title = "Daily PM2.5 correlation between monitoring sites vs distance"
    if pairs.empty:
        return empty_figure(title)
    fig = go.Figure()
    fig.add_trace(go.Scattergl(
        x=pairs["distance_km"], y=pairs["correlation"], mode="markers", name="Site pair",
        marker={"size": 5, "color": C.SERIES[0], "opacity": 0.25},
        customdata=np.stack([pairs["site_a"], pairs["metro_a"], pairs["site_b"], pairs["metro_b"],
                             pairs["n_overlap"], pairs["pair_type"]], axis=1),
        hovertemplate=("Site A: %{customdata[0]} (%{customdata[1]})<br>Site B: %{customdata[2]} (%{customdata[3]})"
                       "<br>Pair type: %{customdata[5]}<br>Distance: %{x:.1f} km<br>Correlation r: %{y:.3f}"
                       "<br>Overlapping days: %{customdata[4]:,}<extra></extra>")))
    if not bins.empty:
        # WebGL traces always draw above SVG traces, so the trend layers are
        # WebGL too; otherwise the dense point cloud would hide them.
        fig.add_trace(go.Scattergl(x=pd.concat([bins["mid_km"], bins["mid_km"][::-1]]),
                                   y=pd.concat([bins["q3"], bins["q1"][::-1]]), fill="toself", mode="lines",
                                   line={"width": 1, "color": C.SERIES[1], "dash": "dot"},
                                   fillcolor="rgba(244,114,48,0.22)", hoverinfo="skip",
                                   name="Inter-quartile range per 25 km bin"))
        fig.add_trace(go.Scattergl(x=bins["mid_km"], y=bins["median"], mode="lines+markers", name="Median per 25 km bin",
                                   line={"color": C.SERIES[1], "width": 3},
                                   marker={"symbol": "diamond", "size": 9, "line": {"width": 1.5, "color": "white"}},
                                   customdata=np.stack([bins["band"], bins["n_pairs"]], axis=1),
                                   hovertemplate=("Band %{customdata[0]}<br>Median r: %{y:.3f}<br>"
                                                  "Pairs: %{customdata[1]:,}<extra></extra>")))
    style(fig, title, x="Distance between sites (km)", y="Pearson correlation of daily PM2.5 (r)", height=500)
    fig.update_yaxes(range=[min(-0.4, float(pairs["correlation"].min()) - 0.05), 1.02])
    fig.update_xaxes(range=[0, C.DIST_MAX_KM])
    return fig


def band_box(pairs: pd.DataFrame, bands: list[str], labels_col: str = "band") -> go.Figure:
    title = "Correlation distribution by distance band and pair type"
    if pairs.empty:
        return empty_figure(title)
    fig = go.Figure()
    types = [t for t in ["Same metro", "Different metros", "Cohort–donor"] if t in set(pairs["pair_type"])]
    for i, t in enumerate(types):
        g = pairs[pairs["pair_type"] == t]
        fig.add_box(x=g[labels_col].astype(str), y=g["correlation"], name=t, marker_color=C.SERIES[i],
                    boxpoints=False, line={"width": 1.5})
    fig.update_layout(boxmode="group")
    style(fig, title, x="Distance band", y="Pearson correlation (r)", height=440)
    fig.update_xaxes(categoryorder="array", categoryarray=bands)
    return fig
