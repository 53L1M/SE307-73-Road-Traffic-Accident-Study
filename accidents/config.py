"""Project-wide settings: folder paths, years, random seed, countries, bounding boxes and colours."""

from pathlib import Path

# Folders (ROOT is the repository folder, one level above this package)
ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
DATA_UK = ROOT / "data" / "uk"
DATA_USA = ROOT / "data" / "usa"
DATA_TURKEY = ROOT / "data" / "turkey"
IMAGES = ROOT / "images"

# Randomness
# The same seed everywhere, so samples and models give the same result on every run
SEED = 42

# Years
YEARS = list(range(2019, 2026))       # UK, France, Turkey: 2019-2025 (2019 = pre-COVID baseline)
USA_YEARS = list(range(2019, 2023))   # US sample ends March 2023, so 2019-2022
LATEST_YEAR = 2025                    # default year for per-country views and the classifier
COMPARISON_YEAR = 2022                # latest year all four countries share
COVID_YEARS = [2020, 2021]            # shaded in trend charts

# Country key -> ISO-3 code (used by the world map).
# The key is the short name used everywhere in the code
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

# One colour per country, used in every chart and in the app. assets/style.css has the same values
COLOURS = {
    "UK": "#2DD4BF",
    "France": "#B07CFF",
    "USA": "#FFC145",
    "Turkey": "#FF5A5F",
}

# Colours of the dark theme, also the same as in assets/style.css (tests/test_theme.py checks this)
THEME = {
    "page": "#0B0E11",          # page background
    "surface": "#1A1E23",       # cards and charts
    "hover": "#22262B",         # hovered or selected parts, chart grid lines
    "text": "#E8E8E8",
    "text_muted": "#9A9A9A",    # supporting text
    "accent": "#2F5BEA",        # filled buttons, with white text
    "accent_text": "#8AA6FF",   # highlighted text and the keyboard focus ring
}

# Severity has no colours of its own: it is the country colour at these strengths (1.0 = full)
SEVERITY_STRENGTH = {"fatal": 1.0, "serious": 0.6, "slight": 0.3}

# Full names for titles and labels. "Great Britain" because STATS19 has no Northern Ireland data
DISPLAY_NAMES = {
    "UK": "United Kingdom (Great Britain)",
    "France": "France",
    "USA": "United States",
    "Turkey": "Türkiye",
}


def country_years(country):
    """The years of data this project uses for a country."""
    # Only the USA has a shorter range
    return USA_YEARS if country == "USA" else YEARS
