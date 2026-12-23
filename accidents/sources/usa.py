"""Cleaner for the US Accidents sample (Moosavi et al., Kaggle): keeps the chosen years and maps free-text weather to categories."""

import pandas as pd

from accidents import schema
from accidents.config import USA_YEARS

# Only these columns are read from the (large) Kaggle file
USED_COLUMNS = ["ID", "Severity", "Start_Time", "Start_Lat", "Start_Lng",
                "Weather_Condition", "Sunrise_Sunset"]

# Weather keywords, checked in this order; the first group that matches wins
# The order matters: 'Light Rain / Windy' must become rain, not wind
WEATHER_KEYWORDS = [
    ("snow", ["snow", "sleet", "ice", "wintry", "hail"]),
    ("rain", ["rain", "drizzle", "thunder", "storm", "shower", "t-storm"]),
    ("fog", ["fog", "mist", "haze", "smoke"]),
    ("wind", ["windy", "wind"]),
    ("clear", ["fair", "clear", "cloudy", "clouds", "overcast"]),
]

# 'Sunrise_Sunset' -> light category (anything else -> "unknown")
# The source does not say if a street was lit, so night becomes 'dark_unknown'
LIGHT = {"Day": "daylight", "Night": "dark_unknown"}


def load_usa_raw(path):
    """Read the US Accidents CSV, keeping only the columns this project uses."""
    return pd.read_csv(path, usecols=USED_COLUMNS, low_memory=False)


def map_us_weather(text):
    """Map a free-text weather description (e.g. 'Light Rain / Windy') to a harmonised category."""
    if pd.isna(text) or str(text).strip() == "":
        return "unknown"
    # Lower case, so 'Rain' and 'rain' both match
    text = str(text).lower()
    for category, keywords in WEATHER_KEYWORDS:
        if any(word in text for word in keywords):
            return category
    return "other"


def clean_usa(raw, years=USA_YEARS):
    """Clean the US Accidents table for the given years into the harmonised schema; returns (table, report).

    'Severity' (1-4) is impact on traffic, not injury, so it goes to 'us_traffic_impact' and 'severity' stays empty.
    """
    report = schema.new_report(len(raw))

    # Drop rows whose start time can't be read, then rows from other years
    start = pd.to_datetime(raw["Start_Time"], format="mixed", errors="coerce")
    report["dropped"]["no date"] = int(start.isna().sum())
    # 2023 is left out because the source ends in March 2023
    in_year = start.dt.year.isin(years)
    report["dropped"]["other year"] = int((start.notna() & ~in_year).sum())
    raw = raw[in_year]
    start = start[in_year]

    # Columns the source does not have (injury severity, road surface, speed limit) are added
    # as missing by finalize()
    frame = pd.DataFrame({
        "accident_id": raw["ID"].astype(str),
        "datetime": start,
        "us_traffic_impact": raw["Severity"],
        "weather": raw["Weather_Condition"].map(map_us_weather),
        "light": raw["Sunrise_Sunset"].map(LIGHT).fillna("unknown"),
        "urban_rural": "unknown",
        "lat": raw["Start_Lat"],
        "lon": raw["Start_Lng"],
    })

    # The shared last step: time parts, coordinate check, duplicates and types
    df = schema.finalize(frame, "USA")
    report["dropped"]["duplicate id"] = len(frame) - len(df)
    report["rows_out"] = len(df)
    report["missing"] = df.isna().sum().to_dict()
    return df, report
