"""All calculations. No plotting and no Streamlit here, so it is easy to test."""
import numpy as np
import pandas as pd
from scipy import stats

import config as cfg
from src.utilities import format_mw, format_pct, safe_divide


# ---- Headline numbers -----------------------------------------------------
def kpis(df: pd.DataFrame) -> dict:
    total = df["capacity_mw"].sum()
    by_country = df.groupby("country")["capacity_mw"].sum()
    known = df["year_known"]
    return {
        "plants": len(df), "capacity": total,
        "countries": df["country"].nunique(), "fuels": df["fuel"].nunique(),
        "renewable_share": safe_divide(
            df.loc[df["energy_class"] == "Renewable", "capacity_mw"].sum(), total),
        "renewable_count_share": (df["energy_class"] == "Renewable").mean() if len(df) else np.nan,
        "top_country": by_country.idxmax() if len(df) else "n/a",
        "top_country_capacity": by_country.max() if len(df) else np.nan,
        "top_fuel": df["fuel"].mode().iat[0] if len(df) else "n/a",
        "top_fuel_count": int(df["fuel"].value_counts().iat[0]) if len(df) else 0,
        "mean_capacity": df["capacity_mw"].mean(), "median_capacity": df["capacity_mw"].median(),
        "max_capacity": df["capacity_mw"].max(), "min_capacity": df["capacity_mw"].min(),
        "largest_plant": df.loc[df["capacity_mw"].idxmax(), "name"] if len(df) else "n/a",
        "year_known_plants": known.mean() if len(df) else np.nan,
        "year_known_capacity": safe_divide(df.loc[known, "capacity_mw"].sum(), total),
    }


# ---- Grouped tables --------------------------------------------------------
def fuel_table(df: pd.DataFrame, by: str = "fuel") -> pd.DataFrame:
    t = df.groupby(by).agg(
        plants=("capacity_mw", "size"), capacity_mw=("capacity_mw", "sum"),
        median_mw=("capacity_mw", "median"), mean_mw=("capacity_mw", "mean"),
        max_mw=("capacity_mw", "max"), year_known=("year_known", "mean"))
    t["plant_share"] = t["plants"] / t["plants"].sum()
    t["capacity_share"] = t["capacity_mw"] / t["capacity_mw"].sum()
    return t.sort_values("capacity_mw", ascending=False)


def country_table(df: pd.DataFrame) -> pd.DataFrame:
    """Benchmark: size, renewables, and effective number of fuels (1 / HHI)."""
    g = df.groupby("country")
    t = g.agg(plants=("capacity_mw", "size"), capacity_mw=("capacity_mw", "sum"),
              median_mw=("capacity_mw", "median"), year_known=("year_known", "mean"))
    ren = df[df["energy_class"] == "Renewable"].groupby("country")["capacity_mw"].sum()
    t["renewable_share"] = (ren.reindex(t.index).fillna(0) / t["capacity_mw"])
    mix = df.pivot_table(index="country", columns="fuel", values="capacity_mw",
                         aggfunc="sum", fill_value=0)
    share = mix.div(mix.sum(axis=1), axis=0)
    t["dominant_fuel"] = share.idxmax(axis=1)
    t["dominant_share"] = share.max(axis=1)
    t["effective_fuels"] = 1 / (share ** 2).sum(axis=1)
    t["capacity_share"] = t["capacity_mw"] / t["capacity_mw"].sum()
    return t.sort_values("capacity_mw", ascending=False)


def fuel_mix(df: pd.DataFrame, index: str) -> pd.DataFrame:
    """Capacity (MW) by `index` and fuel group, columns in the fixed colour order."""
    t = df.pivot_table(index=index, columns="fuel_group", values="capacity_mw",
                       aggfunc="sum", fill_value=0)
    return t[[f for f in cfg.FUEL_ORDER if f in t.columns]]


def hotspots(df: pd.DataFrame, cell: int = 5, top: int = 10) -> pd.DataFrame:
    """Largest capacity totals on a grid of `cell` x `cell` degrees."""
    d = df.dropna(subset=["latitude", "longitude"])
    if d.empty:
        return pd.DataFrame()
    d = d.assign(lat=np.floor(d["latitude"] / cell) * cell + cell / 2,
                 lon=np.floor(d["longitude"] / cell) * cell + cell / 2)
    t = d.groupby(["lat", "lon"]).agg(
        plants=("capacity_mw", "size"), capacity_mw=("capacity_mw", "sum"),
        main_country=("country", lambda s: s.mode().iat[0]),
        main_fuel=("fuel", lambda s: d.loc[s.index].groupby("fuel")["capacity_mw"].sum().idxmax()))
    return t.nlargest(top, "capacity_mw").reset_index()


# ---- Time ------------------------------------------------------------------
def yearly_capacity(df: pd.DataFrame, by: str) -> pd.DataFrame:
    """MW per commissioning year; years without a record are filled with 0."""
    d = df[df["year_known"]]
    if d.empty:
        return pd.DataFrame()
    t = d.assign(y=d["commissioning_year"].astype(int)).pivot_table(
        index="y", columns=by, values="capacity_mw", aggfunc="sum", fill_value=0)
    t = t.reindex(range(t.index.min(), t.index.max() + 1), fill_value=0)
    order = cfg.FUEL_ORDER if by == "fuel_group" else cfg.ENERGY_CLASSES
    return t[[c for c in order if c in t.columns]]


# ---- Concentration, outliers, statistics -----------------------------------
def concentration(values: pd.Series) -> dict:
    """Share held by the biggest members, HHI and Gini coefficient."""
    v = np.sort(values.dropna().to_numpy(float))
    n, total = len(v), v.sum()
    if n == 0 or total == 0:
        return {"n": n, "hhi": np.nan, "gini": np.nan, "top5": np.nan, "top10pct": np.nan}
    share = v / total
    return {"n": n, "hhi": float((share ** 2).sum()),
            "gini": float((2 * np.arange(1, n + 1) - n - 1) @ v / (n * total)),
            "top5": float(share[-5:].sum()),
            "top10pct": float(share[-max(1, int(n * 0.10)):].sum())}


def iqr_bounds(s: pd.Series) -> tuple[float, float]:
    q1, q3 = s.quantile([0.25, 0.75])
    return q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)


def outlier_table(df: pd.DataFrame) -> pd.DataFrame:
    """IQR outliers inside each fuel, on MW and on the log10 scale."""
    rows = []
    for fuel, s in df.groupby("fuel")["capacity_mw"]:
        logs = np.log10(s)
        lo, hi = iqr_bounds(s)
        llo, lhi = iqr_bounds(logs)
        rows.append({"fuel": fuel, "plants": len(s), "upper_fence_mw": hi,
                     "outliers": int(((s < lo) | (s > hi)).sum()),
                     "outlier_share": float(((s < lo) | (s > hi)).mean()),
                     "log_outliers": int(((logs < llo) | (logs > lhi)).sum()),
                     "max_mw": s.max()})
    return pd.DataFrame(rows).sort_values("plants", ascending=False).set_index("fuel")


def descriptive(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    t = df[columns].astype(float).describe().T
    t["skew"] = df[columns].astype(float).skew()
    t["missing_%"] = df[columns].isna().mean() * 100
    return t.rename(columns={"50%": "median"})


def correlation(df: pd.DataFrame, columns: list[str], min_pairs: int = 30) -> pd.DataFrame:
    """Spearman rank correlation: suited to skewed data, blank below min_pairs."""
    return df[columns].astype(float).corr(method="spearman", min_periods=min_pairs)


def fuel_test(df: pd.DataFrame, min_n: int = 20) -> dict | None:
    """Kruskal-Wallis across fuels, with epsilon-squared effect size."""
    groups = {f: s.to_numpy() for f, s in df.groupby("fuel")["capacity_mw"] if len(s) >= min_n}
    if len(groups) < 2 or np.unique(np.concatenate(list(groups.values()))).size < 2:
        return None
    h, p = stats.kruskal(*groups.values())
    n = sum(map(len, groups.values()))
    return {"h": float(h), "p": float(p), "n": n, "groups": len(groups),
            "epsilon2": float(h / (n - 1))}


def class_test(df: pd.DataFrame, min_n: int = 20) -> dict | None:
    """Mann-Whitney U, renewable vs non-renewable, with Cliff's delta."""
    a = df.loc[df["energy_class"] == "Renewable", "capacity_mw"]
    b = df.loc[df["energy_class"] == "Non-renewable", "capacity_mw"]
    if min(len(a), len(b)) < min_n:
        return None
    u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
    return {"u": float(u), "p": float(p), "delta": float(2 * u / (len(a) * len(b)) - 1),
            "median_ren": a.median(), "median_non": b.median()}


def p_text(p: float) -> str:
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


# ---- Written insights --------------------------------------------------------
LIMITATIONS = [
    "The database is a frozen snapshot (v1.3.0, June 2021), not today's power system.",
    "About half of all plants have no commissioning year, and coverage differs by country "
    "(US nearly complete, UK and Australia none). Time charts mostly show where years were recorded.",
    "Plants that already closed are largely absent, so early decades look smaller than they were.",
    "Capacity is what a plant could produce, not what it did produce. Commissioning records "
    "are not annual electricity generation.",
    "Reported generation exists for about a third of plants, and most of those are in the US.",
    "Associations shown here do not prove causes.",
]


def insights(df: pd.DataFrame) -> list[tuple[str, str, str]]:
    """(category, headline, detail) computed from whatever data is passed in."""
    if df.empty:
        return []
    out, k = [], kpis(df)
    fuels, countries = fuel_table(df), country_table(df)

    if len(fuels) > 1:
        a, b = fuels["plants"].idxmax(), fuels.index[0]
        if a != b:
            out.append(("Finding", f"{a} leads by number of plants, {b} leads by capacity",
                f"{a}: {fuels.at[a, 'plants']:,} plants but {format_pct(fuels.at[a, 'capacity_share'])} of capacity. "
                f"{b}: {fuels.at[b, 'plants']:,} plants and {format_pct(fuels.at[b, 'capacity_share'])}."))
        else:
            out.append(("Finding", f"{a} leads on both plant count and capacity",
                f"It has {fuels.at[a, 'plants']:,} plants and {format_pct(fuels.at[a, 'capacity_share'])} of capacity."))
    if df["energy_class"].nunique() > 1:
        out.append(("Finding", f"Renewables are {format_pct(k['renewable_count_share'])} of plants "
            f"and {format_pct(k['renewable_share'])} of capacity",
            f"Median plant: renewable {format_mw(df.loc[df['energy_class'] == 'Renewable', 'capacity_mw'].median())}, "
            f"non-renewable {format_mw(df.loc[df['energy_class'] == 'Non-renewable', 'capacity_mw'].median())}."))
    if len(countries) > 5:
        c = concentration(countries["capacity_mw"])
        out.append(("Finding", f"Five countries hold {format_pct(c['top5'])} of capacity",
            f"They are {', '.join(countries.index[:5])}, out of {len(countries)} countries selected."))
    elif len(countries) > 1:
        out.append(("Finding", f"{countries.index[0]} has the most capacity in this selection",
            f"{format_mw(countries['capacity_mw'].iat[0])}, or {format_pct(countries['capacity_share'].iat[0])}."))
    if len(df) >= 20:
        c = concentration(df["capacity_mw"])
        out.append(("Pattern", f"The largest 10% of plants hold {format_pct(c['top10pct'])} of capacity",
            f"The largest is {k['largest_plant']} at {format_mw(k['max_capacity'])}; "
            f"the median plant is {format_mw(k['median_capacity'])}."))
    big = countries[countries["plants"] >= 10]
    if len(big) >= 3:
        d = big["effective_fuels"].idxmax()
        out.append(("Pattern", f"{d} has the most balanced fuel mix",
            f"Its capacity is spread as if over {big.at[d, 'effective_fuels']:.1f} equal fuels "
            "(countries with at least 10 plants)."))
    known = df[df["year_known"]]
    if len(known) >= 30:
        dec = fuel_mix(known, "commissioning_decade")
        peak = dec.sum(axis=1).idxmax()
        out.append(("Pattern", f"The {peak}s added more dated capacity than any other decade",
            f"Largest fuel group that decade: {dec.loc[peak].idxmax()}. Years are known for "
            f"{format_pct(k['year_known_plants'])} of plants and {format_pct(k['year_known_capacity'])} of capacity."))
    if len(df) >= 20 and k["median_capacity"] > 0:
        out.append(("Statistic", f"The mean plant is {k['mean_capacity'] / k['median_capacity']:.1f} times the median",
            f"Mean {format_mw(k['mean_capacity'])}, median {format_mw(k['median_capacity'])}, "
            f"skewness {df['capacity_mw'].skew():.1f}. The median describes a typical plant better."))
    t = fuel_test(df)
    if t:
        verdict = "differs" if t["p"] < 0.05 else "does not clearly differ"
        out.append(("Statistic", f"Plant size {verdict} between fuels",
            f"Kruskal-Wallis H = {t['h']:,.0f}, {p_text(t['p'])}, effect size {t['epsilon2']:.2f} "
            f"over {t['groups']} fuels with 20 or more plants."))
    t = class_test(df)
    if t:
        out.append(("Statistic", "Median size: renewable "
            f"{format_mw(t['median_ren'])}, non-renewable {format_mw(t['median_non'])}",
            f"Mann-Whitney {p_text(t['p'])}, Cliff's delta {t['delta']:.2f} "
            "(-1 to 1; negative means renewable plants tend to be smaller)."))
    return out


def summary_markdown(df: pd.DataFrame, filters_text: str) -> str:
    k = kpis(df)
    lines = [f"# {cfg.APP_TITLE}: analysis summary", "", f"**Filters:** {filters_text}", "",
             f"- Plants: {k['plants']:,}", f"- Capacity: {format_mw(k['capacity'])}",
             f"- Countries: {k['countries']}", f"- Fuels: {k['fuels']}",
             f"- Renewable capacity share: {format_pct(k['renewable_share'])}", ""]
    items = insights(df)
    for title, kind in (("Findings", "Finding"), ("Patterns", "Pattern"), ("Statistics", "Statistic")):
        rows = [f"- **{h}.** {d}" for c, h, d in items if c == kind]
        if rows:
            lines += [f"## {title}", *rows, ""]
    lines += ["## Limitations", *[f"- {x}" for x in LIMITATIONS], "", cfg.SOURCE_LINE, ""]
    return "\n".join(lines)
