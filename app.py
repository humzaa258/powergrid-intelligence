"""POWERGRID INTELLIGENCE. Run with:  streamlit run app.py"""
import streamlit as st

import config as cfg
import filters
from src.data_loader import load_data
from src.utilities import ensure_dataset, format_mw
from views import pages
from views.common import CSS

st.set_page_config(page_title="PowerGrid Intelligence", page_icon="⚡", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

try:
    ensure_dataset(cfg.RAW_PATH)
    if not cfg.RAW_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: data/{cfg.DATASET_FILE}")
    data, cleaning_log = load_data(str(cfg.RAW_PATH), cfg.RAW_PATH.stat().st_mtime)
except (FileNotFoundError, ValueError) as error:
    st.error(str(error))
    st.stop()

PAGES = {
    "Executive overview": (pages.overview, ":material/dashboard:"),
    "Global energy landscape": (pages.landscape, ":material/public:"),
    "Fuel intelligence": (pages.fuel, ":material/bolt:"),
    "Temporal analytics": (pages.temporal, ":material/timeline:"),
    "Statistical exploration": (pages.statistics, ":material/analytics:"),
    "Data explorer": (pages.explorer, ":material/table:"),
    "Insights and report": (pages.report, ":material/description:"),
}


def make_page(view):
    """Wrap a view so every page shows the same header and handles empty results."""
    def run():
        if filtered.empty:
            st.warning("No plants match these filters. Widen a range, clear a search, "
                       "or use **Reset all filters** in the sidebar.")
        else:
            view(filtered, state, cleaning_log)
    run.__name__ = view.__name__
    return run


# The sidebar is drawn here, outside the pages, so filters survive page changes.
navigation = st.navigation([
    st.Page(make_page(view), title=title, icon=icon, url_path=view.__name__, default=i == 0)
    for i, (title, (view, icon)) in enumerate(PAGES.items())])
state = filters.sidebar(data)
filtered = filters.apply_filters(data, state)

with st.sidebar:
    st.metric("Records after filtering", f"{len(filtered):,}", f"of {len(data):,}", delta_color="off", delta_arrow="off")
    st.caption(cfg.SOURCE_LINE)

st.markdown(f'<div class="pg-title">POWERGRID <span>INTELLIGENCE</span></div>'
            f'<div class="pg-sub">{cfg.APP_SUBTITLE}</div>', unsafe_allow_html=True)
st.caption(f"Showing **{len(filtered):,}** of {len(data):,} plants, {format_mw(filtered['capacity_mw'].sum())}. "
           f"Filters: {state.describe()}".replace("$", "\\$"))
navigation.run()
