# POWERGRID INTELLIGENCE

**Global Energy Infrastructure, Power Generation & Renewable Transition Analytics Platform**

An exploratory data analysis and interactive Streamlit dashboard covering 34,936 power plants in 167 countries.

**Live dashboard:** https://powergrid-intelligence-tobibtt9r6xxsgpckjpkys.streamlit.app/

**Source code:** https://github.com/humzaa258/powergrid-intelligence

If the live app is asleep, press the button on the page to wake it and wait a moment.

![Executive overview](assets/dashboard_assets/01_executive_overview.png)

## Objectives
- Show where the world's recorded power plants are, what they run on and how large they are.
- Compare renewable and non-renewable infrastructure by plant count and by capacity.
- Trace how the fuel mix changed by commissioning year, and show how reliable that trend is.
- Let anyone explore the data with filters that update every chart.

## Dataset
| | |
|---|---|
| Name | Global Power Plant Database v1.3.0 (June 2021) |
| Publisher | World Resources Institute (WRI) and partners |
| Source | https://datasets.wri.org/dataset/globalpowerplantdatabase |
| File used | https://github.com/wri/global-power-plant-database, `output_database/global_power_plant_database.csv` |
| License | [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Size | 34,936 rows, 36 columns |

Credit: Global Energy Observatory, Google, KTH Royal Institute of Technology in Stockholm, Enipedia, World Resources Institute. *Global Power Plant Database* v1.3.0.

The original file is unchanged in `data/`. WRI no longer maintains the database.

## Install and run
Needs Python 3.11 or newer.

**Windows, simplest:** double-click `run_dashboard.bat`. The first run installs the packages, so it needs internet.

**Windows, by hand** (open a terminal in this folder):
```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
**macOS or Linux:** use `python3 -m venv .venv` and `source .venv/bin/activate`, then the same last two commands.

The dashboard opens at http://localhost:8501. Press Ctrl+C in the terminal to stop it.

| Task | Command |
|---|---|
| Open the notebook | `jupyter notebook notebooks/analysis.ipynb` |
| Rebuild the processed dataset | `python -m src.data_cleaning` |
| Run the tests | `python -m pytest -q` |

## Dependencies
Pandas, NumPy, Matplotlib, Seaborn and Streamlit are the core. SciPy runs the statistical tests, and Plotly draws the interactive map and bubble chart. Versions are in `requirements.txt`.

## Dashboard
| Page | Contents |
|---|---|
| Executive overview | 10 KPI cards, fuel share, cumulative growth, automated findings |
| Global energy landscape | Zoomable map, country ranking, fuel composition, hotspots, benchmark table |
| Fuel intelligence | Fuel comparison, capacity factor, detailed profile of any fuel |
| Temporal analytics | Yearly and cumulative capacity, fuel mix by decade, coverage of the year data |
| Statistical exploration | Histogram, violin, box, scatter, heatmap, pair plot, outliers |
| Data explorer | Search, column choice, sorting, CSV export |
| Insights and report | Findings written from the current filters, with a downloadable summary |

**Filters:** countries, country search, plant search, fuel types, energy class, capacity range, commissioning years, unknown-year switch and one reset button. They combine and apply to every page.

### The ten required charts
| Chart | Function in `charts.py` | Page |
|---|---|---|
| Pie | `pie_fuel` | Overview, Fuel |
| Histogram | `hist_capacity` | Fuel, Statistics |
| Line | `line_commissioning` | Temporal |
| Bar | `bar_countries` | Overview, Landscape, Fuel |
| Scatter | `scatter_numeric` | Statistics |
| Box | `box_fuel` | Fuel, Statistics |
| Heatmap | `heatmap_correlation` | Statistics |
| Area (cumulative) | `area_cumulative` | Overview, Temporal |
| Count | `count_fuel` | Landscape |
| Violin | `violin_fuel` | Statistics |

Bonus: pair plot, bubble chart, interactive map, renewable comparison, fuel composition, fuel mix by decade, capacity factor, Lorenz curve and year coverage.

## Project structure
```
app.py            page navigation and layout
filters.py        the only place where rows are filtered
charts.py         all chart functions
config.py         paths, column mapping, fuel groups, colours
src/              loading, cleaning, calculations, helpers
views/            the seven pages and shared page parts
notebooks/        analysis.ipynb (executed EDA)
data/             original and processed datasets
assets/           screenshots and offline map outlines
tests/            automated tests
```
**Another dataset:** put the CSV in `data/`, then set `DATASET_FILE` and `COLUMN_MAP` in `config.py`. It needs a name, country, fuel and capacity column. Extra columns appear automatically in the Data explorer, and numeric ones in the scatter plot and heatmap choices.

## EDA method
Quality checks, documented cleaning, univariate, bivariate and multivariate analysis, IQR outliers, time analysis and rank-based tests. Details are in [METHODOLOGY.md](METHODOLOGY.md).

## Key findings
1. Solar has the most plants (30.5%) but only 3.3% of capacity.
2. Renewables are 71.0% of plants and 27.2% of capacity.
3. Coal is the largest fuel by capacity: 34.4% from 2,330 plants.
4. Hydro provides 67.9% of renewable capacity.
5. Five countries hold 59.2% of capacity.
6. The largest 10% of plants hold 75.6% of capacity.
7. Wind and solar rose from 0.5% of dated capacity in the 1990s to 12.8% in the 2010s.

## More screenshots
| | |
|---|---|
| ![Landscape](assets/dashboard_assets/02_global_landscape.png) | ![Fuel](assets/dashboard_assets/03_fuel_intelligence.png) |
| ![Temporal](assets/dashboard_assets/04_temporal_analytics.png) | ![Statistics](assets/dashboard_assets/05_statistical_exploration.png) |
| ![Explorer](assets/dashboard_assets/06_data_explorer.png) | ![Report](assets/dashboard_assets/07_insights_report.png) |

Filtered to Pakistan: [screenshot](assets/dashboard_assets/08_filtered_pakistan.png)

## Limitations
- The data is a 2021 snapshot, not today's power system.
- 50.1% of plants have no commissioning year, unevenly by country.
- Closed plants are largely absent.
- Capacity is not generation. Reported generation covers about a third of plants, mostly in the US.
- Results are descriptive and do not prove causes.

Code: MIT License. Data: CC BY 4.0. See [LICENSE](LICENSE).
