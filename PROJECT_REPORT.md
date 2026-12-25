# Project report: POWERGRID INTELLIGENCE

**Course:** Exploratory Data Analysis  **Instructor:** Ali Hassan Sherazi
**Dataset:** Global Power Plant Database v1.3.0, World Resources Institute (CC BY 4.0)

## 1. Summary
This project analyses 34,936 power plants with 5.71 TW of capacity in 167 countries. By number, 71.0% of plants are renewable. By capacity, renewables hold only 27.2%, while coal alone holds 34.4%. Capacity is concentrated: five countries hold 59.2%, and the largest 10% of plants hold 75.6%. A seven-page dashboard lets the viewer test these results with linked filters.

## 2. Problem and questions
Counts of new solar and wind sites are often used to describe the energy transition. Counts alone can mislead, because plants differ greatly in size. The project asks:

1. Which fuels and countries dominate, by count and by capacity?
2. How large is the renewable share?
3. How concentrated is capacity?
4. How does plant size differ between fuels, and are extreme values errors?
5. How did the fuel mix change, and how reliable is that trend?

## 3. Dataset
The database has 36 columns: location, capacity, up to four fuels, owner, commissioning year, reported generation for 2013-2019 and WRI's estimates for 2013-2017. It was chosen because it is real, global, openly licensed, large enough to filter, and untidy enough to need careful cleaning.

## 4. Preprocessing
Capacity, coordinates, country and fuel are complete. The main problems were:

- **Missing commissioning years (50.1%).** Kept as missing. Coverage is 99.8% in the US, 25.6% in China and 0% in the UK and Australia, so filling the gaps would create a false trend.
- **Fractional years (2,060).** Rounded down, with the original kept.
- **Impossible generation (87 plants) and negative generation (324 plants).** Flagged and excluded from capacity factors.
- **Fourteen rows sharing name, place and fuel.** Their capacities differ, so they were kept as separate units.
- **Untidy names.** Extra spaces removed from 713 names; 70 damaged names flagged.

No plant was removed. [METHODOLOGY.md](METHODOLOGY.md) gives every rule.

## 5. Analysis and results

### 5.1 Fuels
| Fuel | Plants | Share of plants | Share of capacity | Median size (MW) |
|---|---|---|---|---|
| Coal | 2,330 | 6.7% | 34.4% | 600.0 |
| Gas | 3,998 | 11.4% | 26.2% | 147.5 |
| Hydro | 7,156 | 20.5% | 18.5% | 20.0 |
| Nuclear | 195 | 0.6% | 7.1% | 1,888.0 |
| Wind | 5,344 | 15.3% | 4.6% | 27.0 |
| Oil | 2,320 | 6.6% | 4.6% | 9.0 |
| Solar | 10,665 | 30.5% | 3.3% | 5.8 |

Hydro makes up 67.9% of renewable capacity, so in this snapshot "renewable" mostly means dams.

### 5.2 Countries
China (1,415 GW) and the United States (1,205 GW) hold 45.9% of capacity. Their mixes differ: China is 67.5% coal, while gas leads in the US at 45.4%. Brazil is 83.3% renewable, mostly hydro. Finland has the most balanced mix among countries with at least 10 plants, while 10 countries get at least 90% of capacity from one fuel.

### 5.3 Plant size
The mean plant (163.4 MW) is 9.8 times the median (16.7 MW). Size differs between fuels (Kruskal-Wallis, p < 0.001, epsilon-squared 0.32). Renewable plants tend to be smaller than non-renewable ones (medians 11.5 and 137.0 MW, Cliff's delta −0.50).

### 5.4 Outliers
Within fuels, the IQR rule marks 3,616 plants on the MW scale but only 115 on a log scale. The largest are real sites such as Three Gorges (22,500 MW). They were kept, because removing them would remove much of the world's capacity.

### 5.5 Time
Hydro led the earliest decades, followed by coal and gas. Wind and solar rose from 0.5% of dated capacity in the 1990s to 12.8% in the 2010s, while coal was still the largest group in the 2010s. The drop after 2016 probably reflects incomplete recent records.

### 5.6 Output
Capacity and 2019 reported generation are strongly related (Spearman 0.80). Median capacity factors are 84.9% for nuclear, 30.3% for wind and 16.8% for solar. Of the plants behind these figures, 85.4% are in the US.

## 6. Visualisation and dashboard
All ten required charts use Matplotlib and Seaborn. Plotly is used only for the zoomable map and country bubble chart. Capacity uses log scales, each fuel group keeps one colour everywhere, and the colour order was checked for colour-vision deficiency.

One function, `apply_filters`, filters the data. Every page receives its result, so all charts and KPI cards change together. When nothing matches, the app explains this instead of failing.

## 7. Testing
The automated suite has 64 checks. The dashboard was also run in a real browser to test search, both sliders, page changes, CSV export, an empty result and reset. Testing was done on Linux.

## 8. Limitations
- The data is a snapshot from June 2021 and is no longer maintained.
- Missing years are uneven by country, so time charts favour well-documented countries.
- Closed plants are largely absent.
- Capacity is not generation, and reported generation is mostly from the US.
- The analysis describes patterns and does not prove causes.

## 9. Conclusion
The recorded power system is mostly renewable by number of plants but mostly fossil by capacity. The choice of measure changes the story, so both should be reported. Future work could add current and retired plants, join population and emissions, and compare capacity with national generation statistics.
