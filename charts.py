"""Chart functions. The ten required charts use Matplotlib and Seaborn;
Plotly is used only for the interactive map and the country bubble chart.

Each static chart returns a Matplotlib Figure, so the dashboard and the notebook
share the same code. Too little data gives a readable message, never an error.
"""
import functools

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import seaborn as sns
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MaxNLocator

import config as cfg
from src import analytics as an

_installed = {f.name for f in font_manager.fontManager.ttflist}
_fonts = [f for f in ("Inter", "Segoe UI", "Helvetica Neue", "DejaVu Sans") if f in _installed]
STYLE = {
    "font.family": _fonts, "font.size": 11, "figure.facecolor": cfg.SURFACE,
    "savefig.facecolor": cfg.SURFACE, "axes.facecolor": cfg.SURFACE,
    "text.color": cfg.INK, "axes.labelcolor": cfg.MUTED, "xtick.color": cfg.MUTED,
    "ytick.color": cfg.MUTED, "axes.edgecolor": cfg.GRID, "grid.color": cfg.GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "xtick.major.size": 0,
    "ytick.major.size": 0, "axes.titlesize": 13.5, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.titlepad": 14, "legend.frameon": False,
    "legend.fontsize": 10.5,
}
SEQUENTIAL = LinearSegmentedColormap.from_list("seq", ["#17304F", "#1B64BE", "#338CED", "#CCE3FD"])
DIVERGING = LinearSegmentedColormap.from_list("div", ["#EB6263", "#2B374D", "#338CED"])
LABELS = {
    "capacity_mw": "Capacity (MW)", "commissioning_year": "Commissioning year",
    "latitude": "Latitude", "longitude": "Longitude", "capacity_factor": "Capacity factor",
    "year_of_capacity_data": "Capacity data year", "commissioning_decade": "Decade",
    **{f"generation_gwh_{y}": f"Generation {y} (GWh)" for y in cfg.GENERATION_YEARS},
    **{f"estimated_generation_gwh_{y}": f"Est. generation {y} (GWh)" for y in range(2013, 2018)},
}


def label(col: str) -> str:
    return LABELS.get(col, col.replace("_", " ").capitalize())


# ---- Helpers ------------------------------------------------------------------
def message_figure(text: str, size=(7, 4.3)) -> Figure:
    with mpl.rc_context(STYLE):
        fig = Figure(figsize=size, layout="constrained")
        ax = fig.subplots()
        ax.axis("off")
        ax.text(0.5, 0.5, text, ha="center", va="center", color=cfg.MUTED, wrap=True)
    return fig


def chart(min_rows=1, size=(7, 4.3)):
    """Decorator: apply the shared style and handle selections that are too small."""
    def wrap(func):
        @functools.wraps(func)
        def inner(df, *args, **kwargs):
            if len(df) < min_rows:
                return message_figure("Not enough matching plants for this chart.", size)
            with mpl.rc_context(STYLE):
                fig = Figure(figsize=size, layout="constrained")
                fig.get_layout_engine().set(w_pad=0.14, h_pad=0.14)
                out = func(df, fig, *args, **kwargs)
                return out if out is not None else fig
        return inner
    return wrap


def _mw(v, _=None):
    if v >= 1e6: return f"{v / 1e6:g} TW"
    if v >= 1e3: return f"{v / 1e3:g} GW"
    return f"{v:g} MW"


def _log_mw(v, _=None):
    return _mw(round(10 ** v, 3))


def _log_axis(ax, axis: str, logs: pd.Series):
    """Axis holds log10(MW) but shows readable MW values."""
    lo, hi = int(np.floor(logs.min())), int(np.ceil(logs.max()))
    ticks = range(lo, max(hi, lo + 1) + 1)
    target = ax.xaxis if axis == "x" else ax.yaxis
    target.set_ticks(list(ticks))
    target.set_major_formatter(FuncFormatter(_log_mw))
    (ax.set_xlim if axis == "x" else ax.set_ylim)(logs.min() - 0.1, logs.max() + 0.15)


def _legend_above(ax, handles=None, labels=None, ncol=9):
    args = (handles, labels) if handles is not None else ()
    ax.legend(*args, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=ncol,
              handlelength=1, handletextpad=0.5, columnspacing=1.2, borderaxespad=0.2)


def _min_rows(ax, n, slots=6, top_down=False):
    """Keep bars thin when only a few categories remain."""
    if n < slots:
        pad = (slots - n) / 2
        low, high = -0.5 - pad, n - 0.5 + pad
        ax.set_ylim(*((high, low) if top_down else (low, high)))


def _fuel_palette(fuels) -> dict:
    return {f: cfg.FUEL_COLORS[cfg.FUEL_GROUP.get(f, "Other")] for f in fuels}


def _fuel_order(df, min_n=1):
    counts = df["fuel"].value_counts()
    keep = counts[counts >= min_n].index
    med = df[df["fuel"].isin(keep)].groupby("fuel")["capacity_mw"].median()
    return med.sort_values(ascending=False).index.tolist()


# ---- 1. Pie -----------------------------------------------------------------------
@chart()
def pie_fuel(df, fig, value="capacity"):
    s = (df.groupby("fuel_group")["capacity_mw"].sum() if value == "capacity"
         else df["fuel_group"].value_counts())
    s = s.reindex([f for f in cfg.FUEL_ORDER if f in s.index])
    share = s / s.sum()
    ax = fig.subplots()
    ax.pie(s, colors=[cfg.FUEL_COLORS[f] for f in s.index], startangle=90, counterclock=False,
           wedgeprops={"linewidth": 2, "edgecolor": cfg.SURFACE}, radius=1.15)
    ax.legend([f"{f}  {p:.1%}" for f, p in share.items()], loc="center left",
              bbox_to_anchor=(1.0, 0.5), labelspacing=0.75, handlelength=1)
    ax.set_title("Fuel distribution by " + ("capacity" if value == "capacity" else "number of plants"))


# ---- 2. Histogram -------------------------------------------------------------------
@chart(min_rows=5)
def hist_capacity(df, fig):
    logs = np.log10(df["capacity_mw"])
    ax = fig.subplots()
    sns.histplot(x=logs, bins=min(40, max(8, int(np.sqrt(len(df))))), color=cfg.ACCENT,
                 edgecolor=cfg.SURFACE, linewidth=1, ax=ax)
    med, mean = df["capacity_mw"].median(), df["capacity_mw"].mean()
    ax.axvline(np.log10(med), color=cfg.INK, lw=1.6, label=f"Median {med:,.1f} MW")
    ax.axvline(np.log10(mean), color=cfg.INK, lw=1.6, ls="--", label=f"Mean {mean:,.1f} MW")
    _log_axis(ax, "x", logs)
    ax.grid(axis="y")
    ax.legend(loc="upper right")
    ax.set(title="Plant capacity distribution", xlabel="Capacity (log scale)", ylabel="Number of plants")


# ---- 3. Line ---------------------------------------------------------------------------
@chart(size=(14, 4.6))
def line_commissioning(df, fig):
    t = an.yearly_capacity(df, "energy_class")
    if len(t) < 3:
        return message_figure("Not enough known commissioning years for a trend.", (14, 4.6))
    t = t / 1000
    smooth = t.rolling(5, center=True, min_periods=1).mean()
    ax = fig.subplots()
    for c in t:
        ax.plot(t.index, t[c], color=cfg.CLASS_COLORS[c], lw=1, alpha=0.35)
        ax.plot(smooth.index, smooth[c], color=cfg.CLASS_COLORS[c], lw=2.4, label=c)
    ax.grid(axis="y")
    ax.set_ylim(0)
    ax.margins(x=0.01)
    ax.xaxis.set_major_locator(MaxNLocator(12, integer=True))
    ax.legend(loc="upper left")
    ax.set(title="Capacity commissioned per year (bold: 5-year average, thin: yearly)",
           xlabel="Commissioning year", ylabel="Capacity added (GW)")


# ---- 4. Bar -------------------------------------------------------------------------------
@chart(size=(7, 5.2))
def bar_countries(df, fig, metric="capacity", top=12):
    s = (df.groupby("country")["capacity_mw"].sum() / 1000 if metric == "capacity"
         else df["country"].value_counts()).nlargest(top)
    ax = fig.subplots()
    ax.barh(s.index[::-1], s.values[::-1], color=cfg.ACCENT, height=0.68)
    for y, v in enumerate(s.values[::-1]):
        ax.text(v + s.max() * 0.012, y, f"{v:,.1f}" if metric == "capacity" else f"{v:,}",
                va="center", fontsize=10.5)
    ax.set_xlim(0, s.max() * 1.13)
    _min_rows(ax, len(s))
    ax.grid(axis="x")
    what = "installed capacity" if metric == "capacity" else "number of plants"
    ax.set(title=f"Top countries by {what}", ylabel="Country",
           xlabel="Installed capacity (GW)" if metric == "capacity" else "Number of plants")


# ---- 5. Scatter ----------------------------------------------------------------------------
@chart(size=(7, 4.8))
def scatter_numeric(df, fig, x="capacity_mw", y="generation_gwh_2019"):
    if x == y or not {x, y} <= set(df.columns):
        return message_figure("Choose two different columns.", (7, 4.8))
    d = df[[x, y, "energy_class"]].dropna().copy()
    d[[x, y]] = d[[x, y]].astype(float)
    log = {c: ("mw" in c or "gwh" in c) for c in (x, y)}
    for c in (x, y):
        if log[c]:
            d = d[d[c] > 0]                      # log scale cannot show zero or below
    if len(d) < 5:
        return message_figure("Fewer than 5 plants have both values.", (7, 4.8))
    ax = fig.subplots()
    d = d.sample(frac=1, random_state=0)         # mix order so no class hides another
    ax.scatter(d[x], d[y], c=d["energy_class"].map(cfg.CLASS_COLORS), s=12, alpha=0.45, linewidths=0)
    handles = [ax.scatter([], [], color=cfg.CLASS_COLORS[c], s=45) for c in cfg.ENERGY_CLASSES]
    if log[x]: ax.set_xscale("log")
    if log[y]: ax.set_yscale("log")
    ax.grid(True)
    ax.set(xlabel=label(x) + (" (log)" if log[x] else ""), ylabel=label(y) + (" (log)" if log[y] else ""))
    rho = d[x].corr(d[y], method="spearman")
    ax.set_title(f"{label(x)} vs {label(y)}\nSpearman ρ = {rho:.2f}, n = {len(d):,}", pad=30)
    _legend_above(ax, handles, cfg.ENERGY_CLASSES)


# ---- 6. Box --------------------------------------------------------------------------------
@chart(min_rows=5, size=(14, 4.8))
def box_fuel(df, fig):
    order = _fuel_order(df)
    logs = np.log10(df["capacity_mw"])
    ax = fig.subplots()
    sns.boxplot(x=df["fuel"], y=logs, order=order, hue=df["fuel"], hue_order=order,
                palette=_fuel_palette(order), saturation=1, width=0.55, ax=ax, legend=False,
                linecolor=cfg.MUTED, linewidth=1.2, medianprops={"color": cfg.INK, "linewidth": 2},
                flierprops={"marker": "o", "markersize": 3, "alpha": 0.35,
                            "markerfacecolor": cfg.MUTED, "markeredgewidth": 0})
    _log_axis(ax, "y", logs)
    ax.grid(axis="y")
    ax.tick_params(axis="x", labelrotation=20 if len(order) > 10 else 0)
    ax.set(title="Capacity spread, median and outliers by fuel", xlabel="Fuel", ylabel="Capacity (log scale)")


# ---- 7. Heatmap -----------------------------------------------------------------------------
@chart(min_rows=30, size=(14, 6.6))
def heatmap_correlation(df, fig, columns=None):
    columns = columns or default_correlation_columns(df)
    if len(columns) < 2:
        return message_figure("Choose at least two numeric columns.", (14, 6.6))
    c = an.correlation(df, columns).rename(index=label, columns=label)
    ax = fig.subplots()
    sns.heatmap(c, vmin=-1, vmax=1, cmap=DIVERGING, annot=True, fmt=".2f", linewidths=2,
                linecolor=cfg.SURFACE, annot_kws={"color": cfg.INK, "fontsize": 11}, ax=ax,
                cbar_kws={"label": "Spearman correlation", "shrink": 0.85})
    ax.tick_params(axis="x", labelrotation=25)
    ax.tick_params(axis="y", labelrotation=0)
    ax.set(title="Correlation matrix (blank: fewer than 30 plants have both values)",
           xlabel="Feature", ylabel="Feature")


def default_correlation_columns(df):
    want = ["capacity_mw", "commissioning_year", "latitude", "longitude", "generation_gwh_2017",
            "generation_gwh_2019", "estimated_generation_gwh_2017", "capacity_factor"]
    return [c for c in want if c in df.columns and df[c].nunique() > 1]


# ---- 8. Area ---------------------------------------------------------------------------------
@chart(size=(14, 5))
def area_cumulative(df, fig):
    t = an.yearly_capacity(df, "fuel_group")
    if len(t) < 3:
        return message_figure("Not enough known commissioning years for a trend.", (14, 5))
    t = t.cumsum() / 1000
    ax = fig.subplots()
    ax.stackplot(t.index, t.T.to_numpy(), colors=[cfg.FUEL_COLORS[c] for c in t],
                 labels=list(t), edgecolor=cfg.SURFACE, linewidth=1)
    ax.grid(axis="y")
    ax.margins(x=0)
    ax.xaxis.set_major_locator(MaxNLocator(12, integer=True))
    ax.set_title("Cumulative capacity by fuel (plants with a known year)", pad=32)
    ax.set(xlabel="Commissioning year", ylabel="Cumulative capacity (GW)")
    _legend_above(ax)


# ---- 9. Count ----------------------------------------------------------------------------------
@chart(size=(7, 5.2))
def count_fuel(df, fig):
    order = df["fuel"].value_counts().index.tolist()
    ax = fig.subplots()
    sns.countplot(y=df["fuel"], order=order, hue=df["fuel"], hue_order=order, legend=False,
                  palette=_fuel_palette(order), saturation=1, width=0.7, ax=ax)
    counts = df["fuel"].value_counts()
    for y, f in enumerate(order):
        ax.text(counts[f] + counts.max() * 0.012, y, f"{counts[f]:,}", va="center", fontsize=10.5)
    ax.set_xlim(0, counts.max() * 1.13)
    _min_rows(ax, len(order), top_down=True)
    ax.grid(axis="x")
    ax.set(title="Number of plants by fuel", xlabel="Number of plants", ylabel="Fuel")


# ---- 10. Violin -----------------------------------------------------------------------------------
@chart(min_rows=20, size=(14, 4.8))
def violin_fuel(df, fig):
    order = _fuel_order(df, min_n=20)
    if not order:
        return message_figure("No fuel has 20 or more matching plants.", (14, 4.8))
    d = df[df["fuel"].isin(order)]
    logs = np.log10(d["capacity_mw"])
    ax = fig.subplots()
    sns.violinplot(x=d["fuel"], y=logs, order=order, hue=d["fuel"], hue_order=order, cut=0,
                   palette=_fuel_palette(order), saturation=1, density_norm="width", width=0.8,
                   inner="quart", linewidth=1.1, linecolor=cfg.INK, legend=False, ax=ax)
    _log_axis(ax, "y", logs)
    ax.grid(axis="y")
    ax.tick_params(axis="x", labelrotation=20 if len(order) > 10 else 0)
    ax.set(title="Capacity density by fuel (dashed lines: quartiles; fuels with 20+ plants)",
           xlabel="Fuel", ylabel="Capacity (log scale)")


# ---- Bonus static charts ----------------------------------------------------------------------------
def _stacked_share(ax, share, horizontal):
    left = np.zeros(len(share))
    pos = np.arange(len(share))
    for f in share:
        v = share[f].to_numpy() * 100
        kw = dict(color=cfg.FUEL_COLORS[f], edgecolor=cfg.SURFACE, linewidth=1.5, label=f)
        ax.barh(pos, v, left=left, height=0.72, **kw) if horizontal else \
            ax.bar(pos, v, bottom=left, width=0.72, **kw)
        for p, val, start in zip(pos, v, left):
            if val >= (9 if horizontal else 8):
                xy = (start + val / 2, p) if horizontal else (p, start + val / 2)
                ax.text(*xy, f"{val:.0f}", ha="center", va="center", color="white", fontsize=10)
        left += v


@chart(size=(14, 5.4))
def composition_countries(df, fig, top=10):
    """Fuel composition of the largest countries (100% bars)."""
    names = df.groupby("country")["capacity_mw"].sum().nlargest(top).index
    t = an.fuel_mix(df[df["country"].isin(names)], "country").loc[names[::-1]]
    ax = fig.subplots()
    _stacked_share(ax, t.div(t.sum(axis=1), axis=0), True)
    ax.set_yticks(range(len(t)), t.index)
    _min_rows(ax, len(t))
    ax.set_xlim(0, 100)
    ax.set_title("Fuel composition of the largest countries", pad=32)
    ax.set(xlabel="Share of capacity (%)", ylabel="Country")
    _legend_above(ax)


@chart(size=(14, 5))
def transition_decades(df, fig):
    """How the fuel mix of newly commissioned capacity changed."""
    d = df[df["year_known"]]
    t = an.fuel_mix(d, "commissioning_decade") if len(d) else pd.DataFrame()
    if len(t) < 2:
        return message_figure("Needs known years from at least two decades.", (14, 5))
    n = d["commissioning_decade"].value_counts()
    ax = fig.subplots()
    _stacked_share(ax, t.div(t.sum(axis=1), axis=0), False)
    ax.set_xticks(range(len(t)), [f"{i}s\nn={n[i]:,}" for i in t.index])
    ax.set_ylim(0, 100)
    ax.set_title("Fuel mix of capacity commissioned in each decade", pad=32)
    ax.set(xlabel="Commissioning decade (n = plants)", ylabel="Share of capacity (%)")
    _legend_above(ax)


@chart(size=(7, 4.3))
def class_comparison(df, fig):
    t = pd.DataFrame({"Plants": df["energy_class"].value_counts(normalize=True),
                      "Capacity": df.groupby("energy_class")["capacity_mw"].sum()
                      / df["capacity_mw"].sum()}).reindex(cfg.ENERGY_CLASSES).fillna(0) * 100
    ax = fig.subplots()
    y = np.arange(3)
    for off, col, color in ((-0.2, "Plants", "#9FC8F5"), (0.2, "Capacity", cfg.ACCENT)):
        ax.barh(y + off, t[col], height=0.36, color=color, label=f"Share of {col.lower()}")
        for yy, v in zip(y + off, t[col]):
            ax.text(v + 1, yy, f"{v:.1f}%", va="center", fontsize=10.5)
    ax.set_yticks(y, t.index)
    ax.invert_yaxis()
    ax.set_xlim(0, 112)
    ax.set_xticks(range(0, 101, 20))
    ax.grid(axis="x")
    ax.set_title("Renewable vs non-renewable", pad=32)
    ax.set(xlabel="Share (%)", ylabel="Energy class")
    _legend_above(ax)


@chart(size=(7, 4.6))
def capacity_factor_fuel(df, fig, min_n=10):
    g = df.dropna(subset=["capacity_factor"]).groupby("fuel")["capacity_factor"]
    t = g.quantile([0.25, 0.5, 0.75]).unstack() if g.ngroups else pd.DataFrame()
    if len(t):
        t = t[g.size() >= min_n].sort_values(0.5) * 100
    if t.empty:
        return message_figure("Fewer than 10 plants per fuel report generation.", (7, 4.6))
    ax = fig.subplots()
    colors = [_fuel_palette([f])[f] for f in t.index]
    ax.hlines(range(len(t)), t[0.25], t[0.75], color=colors, lw=5, alpha=0.5)
    ax.scatter(t[0.5], range(len(t)), color=colors, s=75, zorder=3, edgecolor=cfg.SURFACE, linewidth=1.5)
    _min_rows(ax, len(t))
    ax.set_yticks(range(len(t)), [f"{f} (n={g.size()[f]:,})" for f in t.index])
    ax.set_xlim(0, 100)
    ax.grid(axis="x")
    ax.set(title="Capacity factor by fuel (dot: median, bar: middle 50%)",
           xlabel="Mean reported capacity factor, 2013-2019 (%)", ylabel="Fuel")


@chart(min_rows=10)
def lorenz_curve(df, fig):
    v = np.sort(df["capacity_mw"].to_numpy(float))
    ax = fig.subplots()
    x = np.linspace(0, 100, len(v) + 1)
    y = np.insert(v.cumsum() / v.sum(), 0, 0) * 100
    ax.plot(x, y, color=cfg.ACCENT, lw=2.4, label="Actual plants")
    ax.plot([0, 100], [0, 100], color=cfg.MUTED, lw=1.2, ls="--", label="If all plants were equal")
    ax.grid(True)
    ax.legend(loc="upper left")
    ax.set(title=f"Capacity concentration (Gini = {an.concentration(df['capacity_mw'])['gini']:.2f})",
           xlabel="Plants, smallest to largest (%)", ylabel="Cumulative capacity (%)", xlim=(0, 100), ylim=(0, 100))


@chart(min_rows=1, size=(7, 4.3))
def year_coverage(df, fig, top=12):
    """How much of each country's record has a commissioning year."""
    g = df.groupby("country")["year_known"].agg(["mean", "size"]).nlargest(top, "size")
    ax = fig.subplots()
    ax.barh(g.index[::-1], np.full(len(g), 100), color=cfg.GRID, height=0.62)
    ax.barh(g.index[::-1], g["mean"][::-1] * 100, color=cfg.ACCENT, height=0.62)
    for y, v in enumerate(g["mean"][::-1] * 100):
        ax.text(102, y, f"{v:.0f}%", va="center", fontsize=10.5)
    _min_rows(ax, len(g))
    ax.set_xlim(0, 112)
    ax.set_xticks(range(0, 101, 25))
    ax.set(title="Commissioning year coverage", xlabel="Plants with a known year (%)", ylabel="Country")


def pair_plot(df, max_rows=1500) -> Figure:
    """Seaborn pair plot on log-scaled values (a fixed random sample when large)."""
    d = pd.DataFrame({"Capacity (log10 MW)": np.log10(df["capacity_mw"]),
                      "Commissioning year": df["commissioning_year"].astype(float),
                      "Latitude": df["latitude"], "Capacity factor": df["capacity_factor"],
                      "Class": df["energy_class"]})
    num = [c for c in d.columns[:4] if d[c].notna().sum() >= 10 and d[c].nunique() > 3]
    d = d.dropna(subset=num)
    d = d[d["Class"].isin(d["Class"].value_counts().loc[lambda s: s >= 5].index)]
    if len(num) < 2 or len(d) < 20:
        return message_figure("Fewer than 20 plants have all the values a pair plot needs.")
    n = len(d)
    if n > max_rows:
        d = d.sample(max_rows, random_state=42)
    with mpl.rc_context(STYLE):
        grid = sns.pairplot(d, vars=num, hue="Class", palette=cfg.CLASS_COLORS, corner=True, height=2.3,
                            hue_order=[c for c in cfg.ENERGY_CLASSES if c in set(d["Class"])],
                            aspect=1.25, plot_kws={"s": 12, "alpha": 0.5, "linewidth": 0},
                            diag_kws={"common_norm": False, "warn_singular": False})
        grid.figure.suptitle(f"Pair plot ({len(d):,} of {n:,} plants with complete values)", x=0.02,
                             ha="left", y=1.03, fontweight="bold", fontsize=13.5, color=cfg.INK)
        plt.close(grid.figure)
    return grid.figure


# ---- Interactive charts (Plotly) -----------------------------------------------------------------------
def _plotly_layout(fig, height, **kw):
    fig.update_layout(height=height, paper_bgcolor=cfg.SURFACE, plot_bgcolor=cfg.SURFACE,
                      font=dict(color=cfg.INK, size=13), margin=dict(l=10, r=10, t=80, b=10),
                      legend=dict(orientation="h", y=1.0, yanchor="bottom", x=0, title_text="", itemsizing="constant"),
                      title=dict(x=0.015, xanchor="left", font=dict(size=16)),
                      hoverlabel=dict(bgcolor=cfg.BG, bordercolor=cfg.BORDER, font_color=cfg.INK), **kw)
    return fig


def map_plants(df, outline, colour_by="energy_class", height=560) -> go.Figure:
    """Zoomable plant map. Outlines are local, so it needs no internet or map key."""
    colours = cfg.CLASS_COLORS if colour_by == "energy_class" else cfg.FUEL_COLORS
    fig = go.Figure(go.Scattergl(x=outline["lon"], y=outline["lat"], mode="lines", hoverinfo="skip",
                                 line=dict(color="#3B4F73", width=1), showlegend=False))
    d = df.dropna(subset=["latitude", "longitude"])
    for name, color in colours.items():
        p = d[d[colour_by] == name]
        if p.empty:
            continue
        year = p["commissioning_year"].astype("string").fillna("unknown")
        fig.add_scattergl(
            x=p["longitude"], y=p["latitude"], mode="markers", name=f"{name} ({len(p):,})",
            marker=dict(color=color, opacity=0.6, line=dict(width=0), size=np.clip(np.sqrt(p["capacity_mw"]) / 5, 3, 26)),
            customdata=np.stack([p["name"].str.replace("<", "&lt;"), p["country"], p["fuel"],
                                 p["capacity_mw"].map("{:,.1f}".format), year], axis=-1),
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}, %{customdata[2]}<br>"
                          "%{customdata[3]} MW, commissioned %{customdata[4]}<extra></extra>")
    _plotly_layout(fig, height, title_text="Power plants worldwide (larger dots: more capacity)", dragmode="pan")
    fig.update_xaxes(visible=False, range=[-180, 180], constrain="domain")
    fig.update_yaxes(visible=False, range=[-58, 80], scaleanchor="x", scaleratio=1.2)
    # Legend below the map, so it never covers the title in a narrow window
    fig.update_layout(margin=dict(l=10, r=10, t=55, b=10), legend=dict(y=-0.01, yanchor="top"))
    return fig


def bubble_countries(df, height=470) -> go.Figure:
    t = an.country_table(df)
    size = np.sqrt(t["capacity_mw"] / t["capacity_mw"].max()) * 60
    names = [n.replace("United States of America", "United States") if i < 6 else "" for i, n in enumerate(t.index)]
    fig = go.Figure(go.Scatter(
        x=t["plants"], y=t["renewable_share"] * 100, mode="markers+text", text=names,
        textposition=["bottom center" if i == 1 else "top center" for i in range(len(t))], textfont=dict(color=cfg.INK, size=12),
        marker=dict(size=size.clip(lower=5), color=cfg.ACCENT, opacity=0.6, line=dict(color=cfg.SURFACE, width=1.5)),
        customdata=np.stack([t.index, (t["capacity_mw"] / 1000).map("{:,.1f}".format), t["dominant_fuel"]], axis=-1),
        hovertemplate="<b>%{customdata[0]}</b><br>%{x:,} plants, %{customdata[1]} GW<br>"
                      "%{y:.0f}% renewable, mainly %{customdata[2]}<extra></extra>"))
    _plotly_layout(fig, height, title_text="Countries by size and renewable share (bubble: capacity)")
    fig.update_layout(margin=dict(l=70, r=20, t=60, b=75))
    fig.update_xaxes(type="log", dtick=1, range=[-0.15, max(1.0, np.log10(t["plants"].max()) + 0.5)], title="Number of plants (log scale)", gridcolor=cfg.GRID, zeroline=False)
    fig.update_yaxes(title="Renewable share of capacity (%)", range=[-6, 112], tickvals=[0, 25, 50, 75, 100], gridcolor=cfg.GRID, zeroline=False)
    return fig
