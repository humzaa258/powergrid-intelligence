"""Small helpers shared by every module."""
import lzma
import os
import shutil
import unicodedata

import numpy as np
import pandas as pd


def ensure_dataset(path):
    """Unpack `<name>.csv.xz` to the original CSV if only the packed copy exists.

    The small submission ZIP carries the packed copy. The result is byte-identical.
    """
    packed = path.with_name(path.name + ".xz")
    if not path.exists() and packed.exists():
        temporary = path.with_name(path.name + ".part")
        with lzma.open(packed, "rb") as source, open(temporary, "wb") as target:
            shutil.copyfileobj(source, target)
        os.replace(temporary, path)
    return path


def normalise_text(value) -> str:
    """Lower-case, accent-free text, so 'tucurui' finds 'Tucuruí'."""
    text = unicodedata.normalize("NFKD", str(value))
    return "".join(c for c in text if not unicodedata.combining(c)).lower().strip()


def format_mw(value) -> str:
    """Readable capacity: MW, GW or TW."""
    if value is None or pd.isna(value):
        return "n/a"
    for limit, unit in ((1e6, "TW"), (1e3, "GW")):
        if abs(value) >= limit:
            return f"{value / limit:,.2f} {unit}" if limit == 1e6 else f"{value / limit:,.1f} {unit}"
    return f"{value:,.1f} MW"


def format_pct(value, digits=1) -> str:
    return "n/a" if value is None or pd.isna(value) else f"{100 * value:.{digits}f}%"


def safe_divide(a, b) -> float:
    return float(a) / float(b) if b else np.nan


def analysis_columns(df: pd.DataFrame) -> list[str]:
    """Numeric columns with at least two distinct values (extra columns included)."""
    skip = {"commissioning_year_raw"}
    return [c for c in df.select_dtypes("number").columns
            if c not in skip and df[c].nunique(dropna=True) > 1]
