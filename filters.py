"""Central filter engine.

FilterState  -> the user's choices (plain data)
apply_filters -> the ONLY place where rows are filtered
sidebar      -> draws the widgets and returns a FilterState
Every page receives the same filtered table, so all charts update together.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
import streamlit as st

import config as cfg
from src.utilities import normalise_text


@dataclass(frozen=True)
class FilterState:
    """Empty tuple / None / '' always means 'no restriction'."""
    countries: tuple = ()
    fuels: tuple = ()
    classes: tuple = ()
    years: tuple | None = None
    keep_unknown_year: bool = True
    capacity: tuple | None = None
    plant_query: str = ""
    country_query: str = ""

    def describe(self) -> str:
        parts = []
        if self.countries: parts.append("Country: " + ", ".join(self.countries))
        if self.country_query: parts.append(f'Country contains "{self.country_query}"')
        if self.fuels: parts.append("Fuel: " + ", ".join(self.fuels))
        if self.classes: parts.append("Class: " + ", ".join(self.classes))
        if self.years: parts.append(f"Years {self.years[0]}-{self.years[1]}")
        if not self.keep_unknown_year: parts.append("Known year only")
        if self.capacity: parts.append(f"{self.capacity[0]:,g}-{self.capacity[1]:,g} MW")
        if self.plant_query: parts.append(f'Plant contains "{self.plant_query}"')
        return "; ".join(parts) or "None (full dataset)"


def apply_filters(df: pd.DataFrame, f: FilterState) -> pd.DataFrame:
    """Combine every active filter with AND."""
    mask = pd.Series(True, index=df.index)
    if f.countries:
        mask &= df["country"].isin(f.countries)
    if f.fuels:
        mask &= df["fuel"].isin(f.fuels)
    if f.classes:
        mask &= df["energy_class"].isin(f.classes)
    if f.years:
        inside = df["commissioning_year"].between(*f.years).fillna(False).astype(bool)
        mask &= inside | ~df["year_known"]          # unknown years handled just below
    if not f.keep_unknown_year:
        mask &= df["year_known"]
    if f.capacity:
        mask &= df["capacity_mw"].between(*f.capacity)
    # regex=False: characters such as ( or * are searched literally
    if f.plant_query.strip():
        mask &= df["_name_key"].str.contains(normalise_text(f.plant_query), regex=False)
    if f.country_query.strip():
        mask &= df["_country_key"].str.contains(normalise_text(f.country_query), regex=False)
    return df[mask]


def capacity_steps(s: pd.Series) -> list[float]:
    """1-2-5 steps, because capacity runs from 1 MW to over 20,000 MW."""
    lo, hi = float(s.min()), float(s.max())
    steps = [m * 10.0 ** e for e in range(-3, 8) for m in (1, 2, 5)]
    return sorted({lo, hi, *[x for x in steps if lo < x < hi]})


# ---- Sidebar ------------------------------------------------------------------
def _defaults() -> dict:
    return {"f_country": [], "f_country_q": "", "f_fuel": [], "f_class": [], "f_unknown": True, "f_plant_q": ""}


def reset(defaults: dict) -> None:
    """Runs before the next redraw, so all widgets return to their defaults."""
    for key, value in defaults.items():
        st.session_state[key] = value
    # Range sliders reset by getting a new key, which rebuilds them at full range
    st.session_state["reset_count"] = st.session_state.get("reset_count", 0) + 1


def _year_changed(key: str, full: tuple) -> None:
    """A narrowed range drops unknown years; the user can add them back."""
    st.session_state["f_unknown"] = tuple(st.session_state[key]) == full


def sidebar(df: pd.DataFrame) -> FilterState:
    defaults = _defaults()
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)
    version = st.session_state.get("reset_count", 0)
    capacity = years = None

    with st.sidebar:
        st.markdown("### Filters")
        st.caption("Every filter applies to every page.")
        st.button("Reset all filters", on_click=reset, args=(defaults,),
                  width="stretch", key="reset_button")
        st.text_input("Search plant name", key="f_plant_q", placeholder="e.g. Tarbela")
        st.multiselect("Countries", sorted(df["country"].unique()), key="f_country",
                       placeholder="All countries")
        st.text_input("Search country", key="f_country_q", placeholder="e.g. united")
        st.multiselect("Fuel types", df["fuel"].value_counts().index.tolist(), key="f_fuel",
                       placeholder="All fuels")
        st.multiselect("Energy class", cfg.ENERGY_CLASSES, key="f_class", placeholder="All classes",
                       help="Waste, cogeneration, storage and 'other' are unclassified "
                            "because the data does not say what they run on.")
        steps = capacity_steps(df["capacity_mw"])
        if len(steps) > 1:
            full = (steps[0], steps[-1])
            chosen = st.select_slider("Installed capacity (MW)", steps, value=full,
                                      key=f"f_capacity_{version}", format_func=lambda v: f"{float(v):,g}")
            capacity = None if tuple(chosen) == full else tuple(chosen)
        known = df["commissioning_year"].dropna()
        if known.nunique() > 1:
            full, key = (int(known.min()), int(known.max())), f"f_years_{version}"
            chosen = st.slider("Commissioning year", *full, value=full, key=key,
                               on_change=_year_changed, args=(key, full))
            years = None if tuple(chosen) == full else tuple(chosen)
            st.checkbox("Include plants with unknown year", key="f_unknown",
                        help="Switched off automatically when you narrow the year range.")

    s = st.session_state
    return FilterState(
        countries=tuple(s["f_country"]), fuels=tuple(s["f_fuel"]), classes=tuple(s["f_class"]),
        years=years, keep_unknown_year=bool(s["f_unknown"]),
        capacity=capacity,
        plant_query=s["f_plant_q"].strip(), country_query=s["f_country_q"].strip())
