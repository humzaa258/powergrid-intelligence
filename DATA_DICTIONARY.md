# Data dictionary

Columns of `data/processed_dataset.csv` (34,936 rows, 46 columns). The original file has 36 columns; `country`, `country_long` and `primary_fuel` were renamed to `country_code`, `country` and `fuel`.

| Column | Meaning | Type | Missing | Origin |
|---|---|---|---|---|
| `country_code` | Three-letter country code | Text | 0.0% | Original |
| `country` | Country name | Text | 0.0% | Original |
| `name` | Plant name | Text | 0.0% | Original |
| `gppd_idnr` | Unique plant ID | Text | 0.0% | Original |
| `capacity_mw` | Electrical capacity in megawatts | Number | 0.0% | Original |
| `latitude` | Latitude in degrees | Number | 0.0% | Original |
| `longitude` | Longitude in degrees | Number | 0.0% | Original |
| `fuel` | Primary fuel (source column `primary_fuel`) | Text | 0.0% | Original |
| `other_fuel1` | Secondary fuel 1 | Text | 94.4% | Original |
| `other_fuel2` | Secondary fuel 2 | Text | 99.2% | Original |
| `other_fuel3` | Secondary fuel 3 | Text | 99.7% | Original |
| `commissioning_year` | Year the plant started, rounded down | Number | 50.1% | Original |
| `owner` | Majority owner | Text | 40.3% | Original |
| `source` | Organisation that reported the plant | Text | 0.0% | Original |
| `url` | Link to the source | Text | 0.1% | Original |
| `geolocation_source` | Source of the coordinates | Text | 1.2% | Original |
| `wepp_id` | ID in the Platts WEPP database | Text | 53.5% | Original |
| `year_of_capacity_data` | Year the capacity was reported | Number | 57.4% | Original |
| `generation_gwh_2013` | Reported generation in 2013, GWh | Number | 81.6% | Original |
| `generation_gwh_2014` | Reported generation in 2014, GWh | Number | 79.3% | Original |
| `generation_gwh_2015` | Reported generation in 2015, GWh | Number | 76.5% | Original |
| `generation_gwh_2016` | Reported generation in 2016, GWh | Number | 73.8% | Original |
| `generation_gwh_2017` | Reported generation in 2017, GWh | Number | 72.8% | Original |
| `generation_gwh_2018` | Reported generation in 2018, GWh | Number | 72.4% | Original |
| `generation_gwh_2019` | Reported generation in 2019, GWh | Number | 72.4% | Original |
| `generation_data_source` | Source of reported generation | Text | 67.4% | Original |
| `estimated_generation_gwh_2013` | WRI estimate of generation in 2013, GWh | Number | 53.9% | Original |
| `estimated_generation_gwh_2014` | WRI estimate of generation in 2014, GWh | Number | 52.8% | Original |
| `estimated_generation_gwh_2015` | WRI estimate of generation in 2015, GWh | Number | 51.2% | Original |
| `estimated_generation_gwh_2016` | WRI estimate of generation in 2016, GWh | Number | 49.7% | Original |
| `estimated_generation_gwh_2017` | WRI estimate of generation in 2017, GWh | Number | 5.1% | Original |
| `estimated_generation_note_2013` | Method of the 2013 estimate | Text | 0.0% | Original |
| `estimated_generation_note_2014` | Method of the 2014 estimate | Text | 0.0% | Original |
| `estimated_generation_note_2015` | Method of the 2015 estimate | Text | 0.0% | Original |
| `estimated_generation_note_2016` | Method of the 2016 estimate | Text | 0.0% | Original |
| `estimated_generation_note_2017` | Method of the 2017 estimate | Text | 0.0% | Original |
| `possible_duplicate` | Shares name, place and fuel with another row | Boolean | 0.0% | Derived |
| `name_corrupted` | Name has unreadable characters | Boolean | 0.0% | Derived |
| `commissioning_year_raw` | Original year, including fractions | Number | 50.1% | Derived |
| `year_known` | Commissioning year is available | Boolean | 0.0% | Derived |
| `commissioning_decade` | Decade of commissioning | Number | 50.1% | Derived |
| `fuel_group` | One of 9 fuel groups used for chart colours | Text | 0.0% | Derived |
| `energy_class` | Renewable, Non-renewable or Unclassified | Text | 0.0% | Derived |
| `generation_negative` | At least one negative generation value | Boolean | 0.0% | Derived |
| `generation_above_max` | At least one value above capacity × 8,760 h | Boolean | 0.0% | Derived |
| `capacity_factor` | Mean plausible capacity factor, 0 to 1 | Number | 68.4% | Derived |
