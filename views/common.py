"""Shared page parts: styling, KPI cards and cached chart rendering."""
import html
import io
import threading

import streamlit as st

import charts
import config as cfg

_LOCK = threading.RLock()      # Matplotlib is not safe across simultaneous sessions

CSS = f"""<style>
.block-container {{padding-top: 3.2rem; padding-bottom: 3rem; max-width: 1500px;}}
.pg-title {{font-size: 1.7rem; font-weight: 700; color: {cfg.INK}; line-height: 1.2;}}
.pg-title span {{color: #22D3EE;}}
.pg-sub {{color: {cfg.MUTED}; font-size: .95rem; margin: .15rem 0 .9rem;}}
.pg-kpis {{display: grid; grid-template-columns: repeat(auto-fit, minmax(var(--w), 1fr)); gap: 12px; margin: .4rem 0 1.1rem;}}
.pg-kpi {{background: {cfg.SURFACE}; border: 1px solid {cfg.BORDER}; border-radius: 10px; padding: 13px 15px;}}
.pg-kpi .l {{color: {cfg.MUTED}; font-size: .82rem;}}
.pg-kpi .v {{color: {cfg.INK}; font-size: 1.45rem; font-weight: 650; line-height: 1.3; overflow-wrap: anywhere;}}
.pg-kpi .n {{color: {cfg.MUTED}; font-size: .8rem; overflow-wrap: anywhere;}}
.pg-item {{background: {cfg.SURFACE}; border: 1px solid {cfg.BORDER}; border-radius: 10px; padding: 12px 16px; margin-bottom: 10px;}}
.pg-item b {{color: {cfg.INK};}} .pg-item div {{color: {cfg.MUTED}; font-size: .92rem; margin-top: 2px;}}
[data-testid="stImage"] img {{border: 1px solid {cfg.BORDER}; border-radius: 10px;}}
[data-testid="stPlotlyChart"] {{border: 1px solid {cfg.BORDER}; border-radius: 10px; overflow: hidden;}}
[data-testid="stSidebar"] {{border-right: 1px solid {cfg.BORDER};}}
</style>"""


def header(title: str, description: str) -> None:
    st.subheader(title)
    st.caption(description)


def kpi_row(cards: list[tuple[str, str, str]]) -> None:
    body = "".join(f'<div class="pg-kpi"><div class="l">{html.escape(l)}</div>'
                   f'<div class="v">{html.escape(str(v))}</div><div class="n">{html.escape(n)}</div></div>'
                   for l, v, n in cards)
    st.markdown(f'<div class="pg-kpis" style="--w:{150 if len(cards) == 6 else 175}px">{body}</div>', unsafe_allow_html=True)


def insight_cards(items) -> None:
    for _, head, detail in items:
        st.markdown(f'<div class="pg-item"><b>{html.escape(head)}</b><div>{html.escape(detail)}</div></div>',
                    unsafe_allow_html=True)


@st.cache_data(show_spinner=False, max_entries=300)
def _png(name: str, state, options: tuple, _df) -> bytes:
    """Cached by chart name + filters + options; `_df` is not hashed (that is slow)."""
    with _LOCK:
        fig = getattr(charts, name)(_df, **dict(options))
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150,
                    **({"bbox_inches": "tight", "pad_inches": 0.25} if name == "pair_plot" else {}))
    return buf.getvalue()


def show(name: str, df, state, **options) -> None:
    """Draw a Matplotlib chart for the current filter state."""
    opts = tuple((k, tuple(v) if isinstance(v, list) else v) for k, v in options.items())
    st.image(_png(name, state, opts, df), width="stretch")


def show_plotly(fig, key: str) -> None:
    st.plotly_chart(fig, width="stretch", key=key, theme=None,
                    config={"scrollZoom": True, "displaylogo": False})
