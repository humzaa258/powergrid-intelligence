"""The seven dashboard pages. Each receives the same filtered data and filter state."""
import pandas as pd
import streamlit as st

import charts
import config as cfg
from src import analytics as an
from src.data_loader import load_outline
from src.utilities import analysis_columns, format_mw, format_pct
from views.common import header, insight_cards, kpi_row, show, show_plotly

YEAR_NOTE = ("Commissioning year is when a plant started, not how much electricity it made. "
             "These charts are not annual generation.")


def overview(df, state, log):
    header("Executive overview", "The main numbers for the current selection.")
    k = an.kpis(df)
    kpi_row([
        ("Power plants", f"{k['plants']:,}", f"{format_pct(k['renewable_count_share'])} renewable"),
        ("Installed capacity", format_mw(k["capacity"]), "sum of all plants"),
        ("Countries", f"{k['countries']}", "represented"),
        ("Fuel types", f"{k['fuels']}", "primary fuels"),
        ("Renewable share", format_pct(k["renewable_share"]), "of installed capacity"),
        ("Largest country", k["top_country"], format_mw(k["top_country_capacity"])),
        ("Most common fuel", k["top_fuel"], f"{k['top_fuel_count']:,} plants"),
        ("Average plant", format_mw(k["mean_capacity"]), f"median {format_mw(k['median_capacity'])}"),
        ("Largest plant", format_mw(k["max_capacity"]), k["largest_plant"]),
        ("Smallest plant", format_mw(k["min_capacity"]), "lowest capacity selected"),
    ])
    a, b = st.columns(2)
    with a: show("pie_fuel", df, state, value="capacity")
    with b: show("class_comparison", df, state)
    show("area_cumulative", df, state)
    st.caption(YEAR_NOTE)
    a, b = st.columns(2)
    with a: show("bar_countries", df, state, metric="capacity")
    with b:
        st.markdown("#### Automated findings")
        insight_cards(an.insights(df)[:5])


def landscape(df, state, log):
    header("Global energy landscape", "Where plants are, and how countries compare.")
    by = st.segmented_control("Colour map by", ["Energy class", "Fuel group"], default="Energy class", key="map_by")
    show_plotly(charts.map_plants(df, load_outline(),
                "fuel_group" if by == "Fuel group" else "energy_class"), "map")
    st.caption("Scroll to zoom, drag to move, hover for details, click a legend item to hide it.")
    metric = st.segmented_control("Rank countries by", ["Capacity", "Plants"], default="Capacity", key="rank_by")
    a, b = st.columns(2)
    with a: show("bar_countries", df, state, metric="count" if metric == "Plants" else "capacity")
    with b: show("count_fuel", df, state)
    show("composition_countries", df, state)
    a, b = st.columns(2)
    with a: show_plotly(charts.bubble_countries(df), "bubble")
    with b:
        show("class_comparison", df, state)
    hot = an.hotspots(df)
    if len(hot):
        st.markdown("#### Geographic hotspots")
        st.caption("Largest capacity totals on a grid of 5 by 5 degrees. Coordinates are the cell centre.")
        st.dataframe(hot.assign(capacity_mw=hot["capacity_mw"] / 1000), hide_index=True, width="stretch",
            column_config={"lat": "Latitude", "lon": "Longitude", "plants": "Plants",
                "capacity_mw": st.column_config.NumberColumn("Capacity (GW)", format="%.1f"),
                "main_country": "Main country", "main_fuel": "Main fuel by capacity"})
    st.markdown("#### Country benchmark")
    st.caption("Effective fuels: 1 means one fuel supplies everything; higher means a more balanced mix.")
    t = an.country_table(df).reset_index()
    t[["renewable_share", "dominant_share", "capacity_share", "year_known"]] *= 100
    pct = lambda name: st.column_config.NumberColumn(name, format="%.1f%%")
    st.dataframe(t, hide_index=True, width="stretch", height=360, column_config={
        "country": "Country", "plants": "Plants", "capacity_mw": st.column_config.NumberColumn("Capacity (MW)", format="%.0f"),
        "median_mw": st.column_config.NumberColumn("Median plant (MW)", format="%.1f"), "year_known": pct("Year known"),
        "renewable_share": pct("Renewable"), "dominant_fuel": "Main fuel", "dominant_share": pct("Main fuel share"),
        "effective_fuels": st.column_config.NumberColumn("Effective fuels", format="%.2f"), "capacity_share": pct("Share of total")})


def fuel(df, state, log):
    header("Fuel intelligence", "Compare fuels, then look closely at one.")
    a, b = st.columns(2)
    with a: show("pie_fuel", df, state, value="count")
    with b: show("capacity_factor_fuel", df, state)
    st.caption("Capacity factor is actual output divided by maximum possible output. "
               "Reported generation comes mostly from US plants, so this is not a world average.")
    show("box_fuel", df, state)
    t = an.fuel_table(df).reset_index()
    t[["plant_share", "capacity_share", "year_known"]] *= 100
    pct = lambda name: st.column_config.NumberColumn(name, format="%.1f%%")
    st.dataframe(t, hide_index=True, width="stretch", column_config={
        "fuel": "Fuel", "plants": "Plants", "capacity_mw": st.column_config.NumberColumn("Capacity (MW)", format="%.0f"),
        "median_mw": st.column_config.NumberColumn("Median (MW)", format="%.1f"), "mean_mw": st.column_config.NumberColumn("Mean (MW)", format="%.1f"),
        "max_mw": st.column_config.NumberColumn("Largest (MW)", format="%.0f"), "year_known": pct("Year known"),
        "plant_share": pct("Share of plants"), "capacity_share": pct("Share of capacity")})

    st.markdown("#### Fuel profile")
    main = ["Solar", "Wind", "Hydro", "Coal", "Gas", "Nuclear"]
    present = set(df["fuel"].unique())
    options = [f for f in main if f in present] + sorted(present - set(main))
    if st.session_state.get("fuel_pick") not in options:
        st.session_state.pop("fuel_pick", None)
    pick = st.selectbox("Fuel", options, key="fuel_pick")
    d = df[df["fuel"] == pick]
    k = an.kpis(d)
    cf = d["capacity_factor"].dropna()
    kpi_row([
        ("Plants", f"{k['plants']:,}", f"{format_pct(len(d) / len(df))} of selection"),
        ("Capacity", format_mw(k["capacity"]), f"{format_pct(k['capacity'] / df['capacity_mw'].sum())} of selection"),
        ("Median plant", format_mw(k["median_capacity"]), f"mean {format_mw(k['mean_capacity'])}"),
        ("Largest plant", format_mw(k["max_capacity"]), k["largest_plant"]),
        ("Leading country", k["top_country"], format_mw(k["top_country_capacity"])),
        ("Median capacity factor", format_pct(cf.median()) if len(cf) >= 10 else "n/a", f"{len(cf):,} plants report output"),
    ])
    a, b = st.columns(2)
    with a: show("bar_countries", d, (state, pick), metric="capacity", top=10)
    with b: show("hist_capacity", d, (state, pick))


def temporal(df, state, log):
    header("Temporal analytics", "When today's recorded plants were commissioned.")
    st.info(YEAR_NOTE)
    k = an.kpis(df)
    known = df[df["year_known"]]
    kpi_row([
        ("Year known", format_pct(k["year_known_plants"]), "of selected plants"),
        ("Capacity covered", format_pct(k["year_known_capacity"]), "of selected capacity"),
        ("Median year", f"{known['commissioning_year'].median():.0f}" if len(known) else "n/a", "of plants with a known year"),
        ("Oldest record", str(known["commissioning_year"].min()) if len(known) else "n/a",
         known.loc[known["commissioning_year"].astype(int).idxmin(), "name"] if len(known) else ""),
    ])
    show("line_commissioning", df, state)
    st.caption("In the full dataset the drop after 2016 probably reflects incomplete recent records, not a real slowdown.")
    show("area_cumulative", df, state)
    show("transition_decades", df, state)
    st.caption("Read decades with few plants with care. The 2020s contain only the year 2020.")
    a, b = st.columns(2)
    with a: show("year_coverage", df, state)
    with b:
        st.markdown("#### Capacity by period")
        if len(known):
            t = known.groupby("commissioning_decade").agg(plants=("name", "size"), gw=("capacity_mw", lambda s: s.sum() / 1000),
                                                          median=("capacity_mw", "median")).reset_index()
            t["commissioning_decade"] = t["commissioning_decade"].astype(str) + "s"
            st.dataframe(t, hide_index=True, width="stretch", column_config={
                "commissioning_decade": "Decade", "plants": "Plants", "gw": st.column_config.NumberColumn("Capacity (GW)", format="%.1f"),
                "median": st.column_config.NumberColumn("Median plant (MW)", format="%.1f")})
        else:
            st.info("No selected plant has a known commissioning year.")


def statistics(df, state, log):
    header("Statistical exploration", "Distributions, relationships and outliers.")
    cols = analysis_columns(df)
    a, b = st.columns(2)
    with a: show("hist_capacity", df, state)
    with b: show("lorenz_curve", df, state)
    show("violin_fuel", df, state)
    show("box_fuel", df, state)

    st.markdown("#### Relationship between two features")
    if len(cols) >= 2:
        for key, want in (("sx", "capacity_mw"), ("sy", "generation_gwh_2019")):
            if st.session_state.get(key) not in cols:
                st.session_state[key] = want if want in cols else cols[0 if key == "sx" else -1]
        a, b = st.columns([1, 2])
        with a:
            x = st.selectbox("Horizontal axis", cols, key="sx", format_func=charts.label)
            y = st.selectbox("Vertical axis", cols, key="sy", format_func=charts.label)
            st.caption("Capacity and generation use log scales, so zero and negative values are left out. "
                       "Estimated generation is modelled from capacity, so a strong link there is expected.")
        with b: show("scatter_numeric", df, state, x=x, y=y)
        chosen = st.multiselect("Heatmap features (empty: recommended set)", cols, key="heat", format_func=charts.label) \
            if set(st.session_state.get("heat", [])) <= set(cols) else []
        show("heatmap_correlation", df, state, columns=chosen)
        show("pair_plot", df, state)
        with st.expander("Descriptive statistics"):
            st.dataframe(an.descriptive(df, cols).rename(index=charts.label).round(2), width="stretch")
    else:
        st.info("This selection has too few varying numeric features to compare.")

    st.markdown("#### Outliers by fuel (IQR method)")
    st.caption("An outlier is beyond 1.5 × IQR from the middle half of its own fuel. On the log scale far fewer "
               "remain, which shows most are simply large plants in a skewed distribution. None are removed.")
    t = an.outlier_table(df).reset_index()
    t["outlier_share"] *= 100
    st.dataframe(t, hide_index=True, width="stretch", column_config={
        "fuel": "Fuel", "plants": "Plants", "upper_fence_mw": st.column_config.NumberColumn("Upper limit (MW)", format="%.1f"),
        "outliers": "Outliers", "outlier_share": st.column_config.NumberColumn("Outlier share", format="%.1f%%"),
        "log_outliers": "Outliers on log scale", "max_mw": st.column_config.NumberColumn("Largest (MW)", format="%.0f")})
    st.markdown("#### Largest plants")
    st.dataframe(df.nlargest(15, "capacity_mw")[["name", "country", "fuel", "capacity_mw", "commissioning_year"]],
                 hide_index=True, width="stretch", column_config={"name": "Plant", "country": "Country", "fuel": "Fuel",
                 "capacity_mw": st.column_config.NumberColumn("Capacity (MW)", format="%.0f"),
                 "commissioning_year": st.column_config.NumberColumn("Year", format="%d")})


def explorer(df, state, log):
    header("Data explorer", "Search, sort and export the filtered records.")
    visible = [c for c in df.columns if not c.startswith("_")]
    default = [c for c in ["name", "country", "fuel", "energy_class", "capacity_mw", "commissioning_year", "owner"] if c in visible]
    cols = st.multiselect("Columns", visible, default=default, key="ex_cols") or default
    a, b, c = st.columns([2, 1, 1])
    text = a.text_input("Search in the shown columns", key="ex_search")
    if st.session_state.get("ex_sort") not in cols:
        st.session_state["ex_sort"] = "capacity_mw" if "capacity_mw" in cols else cols[0]
    sort = b.selectbox("Sort by", cols, key="ex_sort")
    order = c.selectbox("Order", ["Descending", "Ascending"], key="ex_order")
    table = df[cols]
    if text.strip():
        hit = pd.Series(False, index=table.index)
        for col in cols:
            hit |= table[col].astype("string").str.contains(text.strip(), case=False, regex=False).fillna(False).astype(bool)
        table = table[hit]
    table = table.sort_values(sort, ascending=order == "Ascending", na_position="last")
    st.caption(f"{len(table):,} records")
    st.dataframe(table, hide_index=True, width="stretch", height=480,
                 column_config={"commissioning_year": st.column_config.NumberColumn("commissioning_year", format="%d")})
    a, b = st.columns(2)
    # utf-8-sig keeps accented names correct when the file is opened in Excel
    a.download_button("Download these records (CSV)", table.to_csv(index=False).encode("utf-8-sig"),
                      "powergrid_filtered.csv", "text/csv", width="stretch", key="dl_view")
    b.download_button("Download all columns (CSV)", df.loc[table.index, visible].to_csv(index=False).encode("utf-8-sig"),
                      "powergrid_filtered_full.csv", "text/csv", width="stretch", key="dl_full")
    with st.expander("How the data was cleaned"):
        st.dataframe(log, hide_index=True, width="stretch",
                     column_config={"step": "Step", "rows_affected": "Rows affected", "reason": "Reason"})


def report(df, state, log):
    header("Insights and report", "Written from the current selection; change a filter and it is recalculated.")
    items = an.insights(df)
    for title, kind in (("Important findings", "Finding"), ("Notable patterns", "Pattern"),
                        ("Statistical observations", "Statistic")):
        rows = [i for i in items if i[0] == kind]
        if rows:
            st.markdown(f"#### {title}")
            insight_cards(rows)
    st.markdown("#### Limitations")
    st.markdown("\n".join(f"- {x}" for x in an.LIMITATIONS))
    st.download_button("Download analysis summary", an.summary_markdown(df, state.describe()).encode("utf-8"),
                       "powergrid_summary.md", "text/markdown", key="dl_summary")
