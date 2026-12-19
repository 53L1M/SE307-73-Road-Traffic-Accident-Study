"""Project-wide settings: folder paths, years, random seed, countries, bounding boxes and colours."""

from pathlib import Path

# Folders (ROOT is the repository folder, one level above this package)
ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
DATA_USA = ROOT / "data" / "usa"
DATA_TURKEY = ROOT / "data" / "turkey"
IMAGES = ROOT / "images"

# Randomness and years
SEED = 42
COMMON_YEAR = 2025   # UK, France and Turkey
USA_YEAR = 2022      # last full year in the US Accidents sample

# Country key -> ISO-3 code (used by the world map)
COUNTRIES = {"UK": "GBR", "France": "FRA", "USA": "USA", "Turkey": "TUR"}

# Countries with one row per accident (Turkey has only aggregate tables)
RECORD_COUNTRIES = ["UK", "France", "USA"]

# Rough bounding boxes: (lat_min, lat_max, lon_min, lon_max).
# France is metropolitan France only; overseas rows get missing coordinates.
BBOX = {
    "UK": (49.8, 61.0, -8.7, 2.0),
    "France": (41.3, 51.2, -5.3, 9.7),
    "USA": (24.4, 49.5, -125.0, -66.9),
}

# One colour per country, used in every chart
COLOURS = {
    "UK": "#1f77b4",
    "France": "#2ca02c",
    "USA": "#ff7f0e",
    "Turkey": "#d62728",
}

DISPLAY_NAMES = {
    "UK": "United Kingdom (Great Britain)",
    "France": "France",
    "USA": "United States",
    "Turkey": "Türkiye",
}
