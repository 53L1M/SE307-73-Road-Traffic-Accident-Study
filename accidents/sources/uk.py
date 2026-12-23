"""Cleaner for the UK STATS19 collision file (DfT): maps its numeric codes to the harmonised schema."""

import pandas as pd

from accidents import schema

# STATS19 code -> harmonised category (from the DfT data guide).
# Any code not listed here becomes "unknown" (or missing, for severity).
SEVERITY = {1: "fatal", 2: "serious", 3: "slight"}
WEATHER = {1: "clear", 2: "rain", 3: "snow", 4: "wind", 5: "rain", 6: "snow",
           7: "fog", 8: "other", 9: "unknown", -1: "unknown"}
LIGHT = {1: "daylight", 4: "dark_lit", 5: "dark_unlit", 6: "dark_unlit",
         7: "dark_unknown", -1: "unknown"}
SURFACE = {1: "dry", 2: "wet", 3: "snow_ice", 4: "snow_ice", 5: "wet",
           6: "other", 7: "other", 9: "unknown", -1: "unknown"}
URBAN_RURAL = {1: "urban", 2: "rural", 3: "unknown", -1: "unknown"}

# Speed limit codes that mean "not known"
MISSING_SPEED = [-1, 99]


def load_uk_raw(path):
    """Read a STATS19 collision CSV; older 'accident_*' column names are renamed to 'collision_*'."""
    # low_memory=False reads each column as a whole, so its type is consistent
    raw = pd.read_csv(path, low_memory=False)
    raw = raw.rename(columns=lambda c: "collision_" + c[len("accident_"):] if c.startswith("accident_") else c)
    return raw


def _map_codes(column, mapping, default="unknown"):
    """Turn a column of numeric codes into category names using a mapping dict."""
    # errors='coerce' turns text that is not a number into a missing value instead of an error
    codes = pd.to_numeric(column, errors="coerce")
    # map() looks each code up in the dictionary; codes that are not in it become the default
    return codes.map(mapping).fillna(default)


def clean_uk(raw):
    """Clean a raw STATS19 table into the harmonised schema; returns (table, cleaning report)."""
    report = schema.new_report(len(raw))

    # Drop rows whose date can't be read
    date = pd.to_datetime(raw["date"], format="%d/%m/%Y", errors="coerce")
    report["dropped"]["no date"] = int(date.isna().sum())
    raw = raw[date.notna()]
    date = date[date.notna()]

    # Date + time; rows with an empty or invalid time keep the date only
    time_text = raw["time"].fillna("").astype(str)
    date_time = pd.to_datetime(raw["date"].astype(str) + " " + time_text,
                               format="%d/%m/%Y %H:%M", errors="coerce")
    # date_time is missing wherever the time could not be read
    time_known = date_time.notna()

    speed = pd.to_numeric(raw["speed_limit"], errors="coerce")

    # One line per harmonised column. Severity has no 'unknown' category, so it becomes missing
    frame = pd.DataFrame({
        "accident_id": raw["collision_index"].astype(str),
        "datetime": date_time.fillna(date),
        "_time_known": time_known,
        "severity": _map_codes(raw["collision_severity"], SEVERITY, default=pd.NA),
        "weather": _map_codes(raw["weather_conditions"], WEATHER),
        "light": _map_codes(raw["light_conditions"], LIGHT),
        "road_surface": _map_codes(raw["road_surface_conditions"], SURFACE),
        "speed_limit": speed.where(~speed.isin(MISSING_SPEED)),
        "urban_rural": _map_codes(raw["urban_or_rural_area"], URBAN_RURAL),
        "lat": raw["latitude"],
        "lon": raw["longitude"],
    })

    # The shared last step: time parts, coordinate check, duplicates and types
    df = schema.finalize(frame, "UK")
    report["dropped"]["duplicate id"] = len(frame) - len(df)
    report["rows_out"] = len(df)
    report["missing"] = df.isna().sum().to_dict()
    return df, report
