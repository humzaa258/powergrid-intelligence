"""Run with:  python -m pytest -q"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from matplotlib.figure import Figure
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import charts, config as cfg
from filters import FilterState, apply_filters, capacity_steps
from src import analytics as an
from src.data_cleaning import add_search_keys, clean_dataset
from src.data_loader import load_outline, read_raw

STATIC = ["pie_fuel", "hist_capacity", "line_commissioning", "bar_countries", "scatter_numeric", "box_fuel",
          "heatmap_correlation", "area_cumulative", "count_fuel", "violin_fuel", "composition_countries",
          "transition_decades", "class_comparison", "capacity_factor_fuel", "lorenz_curve", "year_coverage", "pair_plot"]
PAGES = ["overview", "landscape", "fuel", "temporal", "statistics", "explorer", "report"]


@pytest.fixture(scope="session")
def raw():
    return read_raw()


@pytest.fixture(scope="session")
def df(raw):
    return add_search_keys(clean_dataset(raw)[0])


# ---- Data ----
def test_dataset_meets_requirements(raw):
    assert len(raw) >= 1000 and raw.shape[1] >= 10


def test_packed_dataset_unpacks_identically(tmp_path):
    import lzma
    from src.utilities import ensure_dataset
    (tmp_path / "sample.csv.xz").write_bytes(lzma.compress(b"a,b\r\n1,2\r\n"))
    assert ensure_dataset(tmp_path / "sample.csv").read_bytes() == b"a,b\r\n1,2\r\n"


def test_cleaning_keeps_totals(raw, df):
    assert len(df) == len(raw)
    assert df["capacity_mw"].sum() == pytest.approx(raw["capacity_mw"].sum())
    assert df["year_known"].sum() == raw["commissioning_year"].notna().sum()


def test_processed_file_matches_pipeline(df):
    if not cfg.PROCESSED_PATH.exists():
        pytest.skip("Run python -m src.data_cleaning to create it")
    saved = pd.read_csv(cfg.PROCESSED_PATH, low_memory=False)
    assert len(saved) == len(df)
    assert saved["capacity_mw"].sum() == pytest.approx(df["capacity_mw"].sum())


def test_cleaning_handles_dirty_rows(raw):
    d = raw.head(30).copy()
    d["capacity_mw"] = d["capacity_mw"].astype(object)
    d.loc[0, "capacity_mw"], d.loc[1, "capacity_mw"] = "bad", -5
    d.loc[2, "primary_fuel"], d.loc[3, "latitude"] = np.nan, 999
    out, _ = clean_dataset(pd.concat([d, d.iloc[[9]]]))
    assert len(out) == 28 and (out["fuel"] == "Unknown").sum() == 1 and out["latitude"].isna().sum() == 1


# ---- Filters ----
@pytest.mark.parametrize("state, check", [
    (FilterState(countries=("Pakistan",)), lambda d: (d.country == "Pakistan").all()),
    (FilterState(fuels=("Solar", "Wind")), lambda d: set(d.fuel) == {"Solar", "Wind"}),
    (FilterState(classes=("Renewable",)), lambda d: (d.energy_class == "Renewable").all()),
    (FilterState(years=(1990, 2000), keep_unknown_year=False), lambda d: d.commissioning_year.between(1990, 2000).all()),
    (FilterState(years=(1990, 2000)), lambda d: (~d.year_known).any() and d.commissioning_year.dropna().between(1990, 2000).all()),
    (FilterState(capacity=(100, 500)), lambda d: d.capacity_mw.between(100, 500).all()),
    (FilterState(plant_query="tucurui"), lambda d: (d.name == "Tucuruí").any()),
    (FilterState(country_query="UNITED"), lambda d: d.country.str.contains("United").all()),
    (FilterState(countries=("India",), fuels=("Coal",), capacity=(1000, 5000)),
     lambda d: ((d.country == "India") & (d.fuel == "Coal") & d.capacity_mw.between(1000, 5000)).all()),
])
def test_filters(df, state, check):
    out = apply_filters(df, state)
    assert 0 < len(out) < len(df) and check(out)


def test_filter_edge_cases(df):
    assert len(apply_filters(df, FilterState())) == len(df)
    assert apply_filters(df, FilterState(plant_query="zzz(*[")).empty
    steps = capacity_steps(df["capacity_mw"])
    assert steps[0] == df["capacity_mw"].min() and steps[-1] == df["capacity_mw"].max()


# ---- Analytics ----
def test_known_values(df):
    k = an.kpis(df)
    assert (k["plants"], k["countries"], k["fuels"]) == (34936, 167, 15)
    assert k["renewable_share"] == pytest.approx(0.27196, abs=1e-4)
    c = an.concentration(pd.Series([1.0] * 20))
    assert c["gini"] == pytest.approx(0) and c["hhi"] == pytest.approx(0.05)
    assert an.iqr_bounds(pd.Series([1, 2, 3, 4, 5])) == (-1, 7)


# ---- Charts: full data, small data and data without years ----
@pytest.mark.parametrize("name", STATIC)
def test_static_charts(df, name):
    cases = [df, df.head(1), df.head(0), df[~df.year_known], df[df.country == "Iceland"], df[df.fuel == "Nuclear"]]
    for d in cases:
        fig = getattr(charts, name)(d)
        assert isinstance(fig, Figure)
        fig.canvas.draw()


def test_interactive_charts(df):
    for by in ("energy_class", "fuel_group"):
        assert len(charts.map_plants(df, load_outline(), by).data) > 2
    assert len(charts.bubble_countries(df).data[0].x) == 167


# ---- A different dataset with fewer and extra columns ----
def test_other_dataset_shape(raw):
    small = raw[["name", "country_long", "primary_fuel", "capacity_mw"]].head(200).copy()
    small["staff"] = np.arange(200)
    out = add_search_keys(clean_dataset(small)[0])
    for name in STATIC:
        getattr(charts, name)(out).canvas.draw()
    assert "staff" in out and an.insights(out)


# ---- The running app ----
def app():
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()


def records(at):
    return int(at.metric[0].value.replace(",", ""))


def test_app_filters_and_reset():
    at = app()
    assert not at.exception and records(at) == 34936
    at.multiselect(key="f_country").set_value(["Pakistan"]).run()
    pk = records(at)
    at.multiselect(key="f_class").set_value(["Renewable"]).run()
    assert not at.exception and 0 < records(at) < pk < 34936
    at.slider(key="f_years_0").set_value((1980, 2010)).run()
    assert at.checkbox(key="f_unknown").value is False
    at.select_slider(key="f_capacity_0").set_value((100, 5000)).run()
    assert not at.exception and "100-5,000 MW" in " ".join(c.value for c in at.caption)
    at.text_input(key="f_plant_q").set_value("no such plant").run()
    assert not at.exception and records(at) == 0 and at.warning
    at.button(key="reset_button").click().run()
    assert not at.exception and records(at) == 34936
    assert at.multiselect(key="f_country").value == [] and at.checkbox(key="f_unknown").value is True
    assert at.slider(key="f_years_1").value == (1896, 2020)
    assert at.select_slider(key="f_capacity_1").value == (1, 22500)


VIEW = """
import sys; sys.path.insert(0, {root!r})
import streamlit as st
from filters import FilterState, apply_filters
from src.data_loader import load_data
from views import pages
import config as cfg
df, log = load_data(str(cfg.RAW_PATH), 0.0)
s = FilterState({args})
pages.{page}(apply_filters(df, s), s, log)
"""


@pytest.mark.parametrize("page", PAGES)
@pytest.mark.parametrize("args", ["", "countries=('Iceland',)", "plant_query='three gorges dam'", "countries=('Australia',)"])
def test_every_page(page, args):
    at = AppTest.from_string(VIEW.format(root=str(ROOT), page=page, args=args), default_timeout=120).run()
    assert not at.exception, at.exception
