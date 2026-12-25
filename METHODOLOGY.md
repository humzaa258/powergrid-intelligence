# Methodology

## 1. Cleaning
Code: `src/data_cleaning.py`. The original file is never edited.

| Step | Rows affected | Decision and reason |
|---|---|---|
| Trim and collapse spaces in names | 713 | Stray spaces make equal names look different |
| Remove identical rows | 0 | Checked; none exist |
| Remove rows without positive capacity | 0 | Checked; none exist |
| Blank impossible coordinates | 0 | Checked; none exist |
| Label missing name, country or fuel "Unknown" | 0 | Protects the app if another dataset is used |
| Flag possible duplicates | 14 | Same name, place and fuel but different capacity; likely separate units, so kept |
| Flag unreadable names | 70 | Lost characters cannot be recovered |
| Round fractional years down | 2,060 | Original kept in `commissioning_year_raw` |
| Leave missing years missing | 17,489 | Filling them would invent a trend |
| Flag negative generation | 324 | A plant can use more power than it produces |
| Flag generation above the maximum | 87 | More than capacity × 8,760 hours |

No plant is deleted. Row count and total capacity are identical before and after.

## 2. Fuel groups and energy classes
- **Renewable:** hydro, wind, solar, biomass, geothermal, wave and tidal.
- **Non-renewable:** coal, gas, oil, petcoke, nuclear.
- **Unclassified:** waste, cogeneration, storage, other. The data does not say what they run on.

Renewable share = renewable capacity ÷ all capacity, including unclassified (0.4%). Nuclear is low-carbon but not renewable. Charts merge 15 fuels into 9 groups so colours stay distinguishable; filters and tables keep all 15.

## 3. Measures
| Measure | Definition |
|---|---|
| Capacity factor | Reported generation ÷ (capacity × 8,760 h), averaged over plausible years 2013-2019 |
| HHI | Sum of squared shares |
| Effective fuels | 1 ÷ HHI of a country's fuel shares |
| Gini | 0 = all plants equal, 1 = one plant holds everything |
| IQR outlier | Below Q1 − 1.5 × IQR or above Q3 + 1.5 × IQR, within each fuel |
| Hotspot | Capacity summed on a grid of 5 × 5 degrees |

## 4. Statistics
- **Log scale:** capacity runs from 1 to 22,500 MW with skewness 8.9.
- **Spearman correlation:** uses ranks, so extreme values do not dominate. Cells with fewer than 30 pairs are blank.
- **Kruskal-Wallis** compares fuels and **Mann-Whitney U** compares energy classes. Neither needs a normal distribution. Groups need at least 20 plants.
- **Effect sizes** (epsilon-squared, Cliff's delta) are always shown, because tiny differences become significant in large data.
- The database is not a random sample, so p-values are descriptive support, not proof.
- **No clustering:** a simple rule (one fuel supplies at least half of capacity) already segments countries clearly.

## 5. Time analysis
Only plants with a known year are used, and coverage is shown beside the charts. Narrowing the year filter removes unknown-year plants; a checkbox brings them back.

## 6. Testing
`python -m pytest -q` runs 63 checks: cleaning, every filter, analytics, all charts on full, tiny, empty and year-less data, every page under four selections, filter reset, and a dataset with different columns.
