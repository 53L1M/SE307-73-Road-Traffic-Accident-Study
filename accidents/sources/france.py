"""Cleaner for the French BAAC files (ONISR): joins accidents, places and users, and maps codes to the harmonised schema."""

import pandas as pd

from accidents import schema

# BAAC code -> harmonised category (from the ONISR file description).
# Any code not listed here becomes "unknown".
LIGHT = {1: "daylight", 2: "twilight", 3: "dark_unlit", 4: "dark_unlit", 5: "dark_lit", -1: "unknown"}
WEATHER = {1: "clear", 2: "rain", 3: "rain", 4: "snow", 5: "fog", 6: "wind",
           7: "other", 8: "clear", 9: "other", -1: "unknown"}   # 8 = overcast, no rain
SURFACE = {1: "dry", 2: "wet", 3: "wet", 4: "wet", 5: "snow_ice", 6: "other",
           7: "snow_ice", 8: "other", 9: "other", -1: "unknown"}
URBAN_RURAL = {1: "rural", 2: "urban"}   # 'agg': 1 = outside a built-up area

# Accident severity = the worst injury among its users.
# 'grav': 1 = unharmed, 2 = killed, 3 = hospitalised, 4 = light injury.
# The codes are not in order of seriousness, so each gets a rank: a higher rank is a worse injury
GRAV_RANK = {2: 3, 3: 2, 4: 1}
RANK_TO_SEVERITY = {3: "fatal", 2: "serious", 1: "slight"}


def read_baac_csv(path):
    """Read one BAAC file (';'-separated, all columns as text); tries UTF-8, then Latin-1."""
    try:
        df = pd.read_csv(path, sep=";", dtype=str, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(path, sep=";", dtype=str, encoding="latin-1")
    # Some years call the accident ID 'Accident_Id' instead of 'Num_Acc'
    df = df.rename(columns={"Accident_Id": "Num_Acc"})
    # Spaces around an ID would break the join between the three files
    df["Num_Acc"] = df["Num_Acc"].str.strip()
    return df


def _number(column):
    """Text column -> numbers: strips spaces and reads a comma as the decimal mark."""
    text = column.astype(str).str.strip().str.replace(",", ".", regex=False)
    return pd.to_numeric(text, errors="coerce")


def _map_codes(column, mapping):
    """Turn a column of code numbers into category names; unlisted codes become 'unknown'."""
    return _number(column).map(mapping).fillna("unknown")


def _hour_minute(hrmn):
    """Split 'HH:MM' or 'HHMM' text into hour and minute; invalid or empty -> missing."""
    digits = hrmn.fillna("").str.strip().str.replace(":", "", regex=False)
    valid = digits.str.fullmatch(r"\d{3,4}")      # empty text is not a time
    text = digits.str.zfill(4)                    # '805' -> '0805'
    hour = pd.to_numeric(text.str[:2], errors="coerce").where(valid)
    minute = pd.to_numeric(text.str[2:], errors="coerce").where(valid)
    # Values such as 25:70 are not real times
    ok = (hour < 24) & (minute < 60)
    return hour.where(ok), minute.where(ok)


def _accident_severity(usagers):
    """Worst injury per accident (Num_Acc -> 'fatal'/'serious'/'slight'); no person columns are kept."""
    rank = _number(usagers["grav"]).map(GRAV_RANK)
    # Group all users of the same accident and take the highest rank
    worst = rank.groupby(usagers["Num_Acc"]).max()
    return worst.map(RANK_TO_SEVERITY)


def clean_france(carac, lieux, usagers):
    """Clean the BAAC accident, place and user tables into the harmonised schema; returns (table, report)."""
    report = schema.new_report(len(carac))

    # Drop accidents whose date can't be built
    date = pd.to_datetime(pd.DataFrame({
        "year": _number(carac["an"]),
        "month": _number(carac["mois"]),
        "day": _number(carac["jour"]),
    }), errors="coerce")
    report["dropped"]["no date"] = int(date.isna().sum())
    carac = carac[date.notna()]
    date = date[date.notna()]

    # Add the time when it is known
    hour, minute = _hour_minute(carac["hrmn"])
    time_known = hour.notna()
    # An unknown time counts as 00:00 here; time_known marks it, and finalize() removes that hour
    date_time = date + pd.to_timedelta(hour.fillna(0) * 60 + minute.fillna(0), unit="min")

    # One place row per accident: take the first one
    place = lieux.drop_duplicates(subset="Num_Acc", keep="first").set_index("Num_Acc")
    # ids.map(...) finds each accident's row in another table, like a lookup
    ids = carac["Num_Acc"]
    speed = _number(ids.map(place["vma"]))

    frame = pd.DataFrame({
        "accident_id": ids,
        "datetime": date_time,
        "_time_known": time_known,
        "severity": ids.map(_accident_severity(usagers)),
        "weather": _map_codes(carac["atm"], WEATHER),
        "light": _map_codes(carac["lum"], LIGHT),
        "road_surface": _map_codes(ids.map(place["surf"]), SURFACE),
        # -1 and 0 are not real speed limits
        "speed_limit": speed.where(speed > 0),
        "urban_rural": _map_codes(carac["agg"], URBAN_RURAL),
        "lat": _number(carac["lat"]),
        "lon": _number(carac["long"]),
    })

    # The shared last step: time parts, coordinate check, duplicates and types
    df = schema.finalize(frame, "France")
    report["dropped"]["duplicate id"] = len(frame) - len(df)
    report["rows_out"] = len(df)
    report["missing"] = df.isna().sum().to_dict()
    return df, report
