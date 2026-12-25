"""Loading, with caching when running inside Streamlit."""
import json

import pandas as pd
import streamlit as st

import config as cfg
from src.data_cleaning import add_search_keys, clean_dataset
from src.utilities import ensure_dataset


def read_raw(path=cfg.RAW_PATH) -> pd.DataFrame:
    ensure_dataset(path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}. Put the original CSV in data/.")
    return pd.read_csv(path, low_memory=False)


@st.cache_data(show_spinner="Loading and cleaning the dataset...")
def load_data(path: str, modified: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Clean the raw file once; `modified` makes the cache refresh if it changes."""
    df, log = clean_dataset(read_raw(cfg.Path(path)))
    return add_search_keys(df), log


@st.cache_data
def load_outline() -> dict:
    """Natural Earth land and border lines, stored locally so the map works offline."""
    return json.loads(cfg.OUTLINE_PATH.read_text(encoding="utf-8"))
