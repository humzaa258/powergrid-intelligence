"""Central configuration: paths, column mapping, fuel taxonomy and colours.

To use a different dataset, put the CSV in data/, change DATASET_FILE and map
its column names to the internal names in COLUMN_MAP. Extra columns are kept
and appear automatically in the Data Explorer and Statistical Exploration pages.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DATASET_FILE = "global_power_plant_database.csv"      # original name, unchanged
RAW_PATH = DATA_DIR / DATASET_FILE
PROCESSED_PATH = DATA_DIR / "processed_dataset.csv"
OUTLINE_PATH = ROOT / "assets" / "geo" / "world_outline.json"

APP_TITLE = "POWERGRID INTELLIGENCE"
APP_SUBTITLE = ("Global Energy Infrastructure, Power Generation & "
                "Renewable Transition Analytics Platform")
SOURCE_LINE = ("Source: Global Power Plant Database v1.3.0, World Resources "
               "Institute (CC BY 4.0)")

# source column -> internal column (only renamed columns need listing)
COLUMN_MAP = {"country": "country_code", "country_long": "country",
              "primary_fuel": "fuel"}
REQUIRED_COLUMNS = ["name", "country", "fuel", "capacity_mw"]
# If absent from the source these are created empty, so every page still runs.
OPTIONAL_NUMERIC = ["latitude", "longitude", "commissioning_year"]

GENERATION_YEARS = list(range(2013, 2020))
GENERATION_COLUMNS = [f"generation_gwh_{y}" for y in GENERATION_YEARS]
HOURS_PER_YEAR = 8760

# ---- Fuel taxonomy -------------------------------------------------------
FUEL_GROUP = {
    "Hydro": "Hydro", "Gas": "Gas", "Wind": "Wind", "Solar": "Solar",
    "Oil": "Oil", "Petcoke": "Oil",                 # petroleum coke
    "Biomass": "Other renewables", "Geothermal": "Other renewables",
    "Wave and Tidal": "Other renewables",
    "Nuclear": "Nuclear", "Coal": "Coal",
}                                                    # anything else -> "Other"
RENEWABLE = {"Hydro", "Wind", "Solar", "Biomass", "Geothermal", "Wave and Tidal"}
NON_RENEWABLE = {"Coal", "Gas", "Oil", "Petcoke", "Nuclear"}
# Waste, Cogeneration, Storage, Other, Unknown: not enough information to classify
ENERGY_CLASSES = ["Renewable", "Non-renewable", "Unclassified"]

# ---- Colours (order checked for colour-vision deficiency on SURFACE) ------
BG, SURFACE, BORDER, GRID = "#0B1220", "#121B2E", "#22304A", "#24324C"
INK, MUTED = "#E6EDF7", "#9FB0C9"
ACCENT, NEUTRAL = "#338CED", "#7D8AA3"
FUEL_COLORS = {
    "Hydro": "#338CED", "Gas": "#E76624", "Wind": "#00A888", "Solar": "#D28E05",
    "Oil": "#E24D8B", "Other renewables": "#0AAC23", "Nuclear": "#9887EF",
    "Coal": "#EB6263", "Other": NEUTRAL,
}
FUEL_ORDER = list(FUEL_COLORS)
CLASS_COLORS = {"Renewable": "#00A888", "Non-renewable": "#E76624",
                "Unclassified": NEUTRAL}
