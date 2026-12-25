"""Cleaning pipeline. The raw file is only ever read, never changed.

Rebuild the processed dataset with:  python -m src.data_cleaning
"""
import numpy as np
import pandas as pd

import config as cfg
from src.utilities import ensure_dataset, normalise_text


def standardise_schema(raw: pd.DataFrame) -> pd.DataFrame:
    """Rename columns, check required ones, and add missing optional ones."""
    df = raw.rename(columns=cfg.COLUMN_MAP).reset_index(drop=True)
    missing = [c for c in cfg.REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing required column(s): {missing}. "
                         "Check COLUMN_MAP in config.py.")
    for col in cfg.OPTIONAL_NUMERIC:
        if col not in df.columns:
            df[col] = np.nan
    return df


def tidy_text(df: pd.DataFrame) -> pd.DataFrame:
    """Trim text and collapse repeated spaces; empty text becomes missing."""
    for col in df.select_dtypes(exclude="number").columns:
        mask = df[col].notna()
        clean = (df.loc[mask, col].astype(str)
                 .str.replace(r"\s+", " ", regex=True).str.strip())
        df[col] = clean.replace("", np.nan).reindex(df.index).astype(object)
    return df


def clean_dataset(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (clean data, log of each step with the number of rows affected)."""
    log = []

    def note(step, rows, reason):
        log.append({"step": step, "rows_affected": int(rows), "reason": reason})

    df = standardise_schema(raw)

    before = df["name"].astype(str)
    df = tidy_text(df)
    note("Trim and collapse spaces in plant names",
         (before != df["name"].astype(str)).sum(), "Stray spaces split identical names")

    exact = df.duplicated()
    df = df[~exact].reset_index(drop=True)
    note("Remove fully identical rows", exact.sum(), "Exact copies add no information")

    # Numeric types; text that is not a number becomes missing
    for col in ["capacity_mw", *cfg.OPTIONAL_NUMERIC,
                *[c for c in cfg.GENERATION_COLUMNS if c in df.columns]]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    bad = ~(df["capacity_mw"] > 0)
    df = df[~bad].reset_index(drop=True)
    note("Remove rows without a positive capacity", bad.sum(),
         "Capacity is the core measure of every analysis")

    bad = (df["latitude"].abs() > 90) | (df["longitude"].abs() > 180)
    df.loc[bad, ["latitude", "longitude"]] = np.nan
    note("Blank impossible coordinates", bad.sum(), "Outside the valid globe range")

    for col in ("name", "country", "fuel"):
        gaps = df[col].isna()
        df[col] = df[col].fillna("Unknown")
        note(f"Label missing {col} as 'Unknown'", gaps.sum(),
             "Keeps the plant visible instead of dropping it")

    # Same plant, place and fuel but another capacity: separate units, so keep + flag
    key = ["country", "name", "latitude", "longitude", "fuel"]
    df["possible_duplicate"] = df.duplicated(key, keep=False)
    note("Flag possible duplicates (kept)", df["possible_duplicate"].sum(),
         "Capacity or year differs, so these look like separate units or phases")

    df["name_corrupted"] = df["name"].str.contains("\ufffd", regex=False)
    note("Flag names with unreadable characters (kept)", df["name_corrupted"].sum(),
         "The lost characters cannot be recovered from the file")

    # Fractional years (e.g. 1984.53) are averages over a plant's units
    year = df["commissioning_year"]
    df["commissioning_year_raw"] = year
    note("Round fractional commissioning years down",
         (year.notna() & (year % 1 != 0)).sum(), "Original value kept in *_raw")
    df["commissioning_year"] = np.floor(year).astype("Int64")
    df["year_known"] = df["commissioning_year"].notna()
    note("Leave missing commissioning years missing", (~df["year_known"]).sum(),
         "Guessing years would invent a trend")
    df["commissioning_decade"] = (df["commissioning_year"] // 10 * 10).astype("Int64")

    # Taxonomy
    df["fuel_group"] = df["fuel"].map(cfg.FUEL_GROUP).fillna("Other")
    df["energy_class"] = np.select(
        [df["fuel"].isin(cfg.RENEWABLE), df["fuel"].isin(cfg.NON_RENEWABLE)],
        ["Renewable", "Non-renewable"], default="Unclassified")

    # Reported generation: flag anomalies, then use plausible values only
    gen_cols = [c for c in cfg.GENERATION_COLUMNS if c in df.columns]
    if gen_cols:
        gen = df[gen_cols]
        ceiling = df["capacity_mw"] * cfg.HOURS_PER_YEAR / 1000      # GWh per year
        negative, too_high = gen.lt(0), gen.gt(ceiling, axis=0)
        df["generation_negative"] = negative.any(axis=1)
        df["generation_above_max"] = too_high.any(axis=1)
        note("Flag negative reported generation (kept)", df["generation_negative"].sum(),
             "Can be real: a plant may use more power than it produces")
        note("Flag generation above the physical maximum (kept)",
             df["generation_above_max"].sum(), "More than capacity x 8,760 hours")
        # Mean capacity factor over the plant's plausible, positive years
        valid = gen.where(gen.gt(0) & ~too_high)
        df["capacity_factor"] = valid.div(ceiling, axis=0).mean(axis=1)
    else:
        df["capacity_factor"] = np.nan

    return df, pd.DataFrame(log)


def add_search_keys(df: pd.DataFrame) -> pd.DataFrame:
    """Hidden helper columns that make text search fast and accent-free."""
    df["_name_key"] = df["name"].map(normalise_text)
    df["_country_key"] = df["country"].map(normalise_text)
    return df


if __name__ == "__main__":
    data, steps = clean_dataset(pd.read_csv(ensure_dataset(cfg.RAW_PATH), low_memory=False))
    data.to_csv(cfg.PROCESSED_PATH, index=False, encoding="utf-8")
    print(steps.to_string(index=False))
    print(f"\nSaved {len(data):,} rows x {data.shape[1]} columns to {cfg.PROCESSED_PATH}")
