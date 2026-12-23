"""The harmonised schema every record-level country is cleaned into, plus helpers to finish, check and report on a cleaned table."""

import pandas as pd

from accidents import config

# Every country ends up with the same columns and the same category names,
# so one analysis function works for all of them.
# Output columns, in this exact order
COLUMNS = [
    "country", "accident_id", "datetime",
    "year", "month", "weekday", "hour", "is_daytime",
    "weather", "light", "road_surface", "speed_limit", "urban_rural",
    "severity", "us_traffic_impact", "lat", "lon",
]

# Allowed values of each category column, in display order
CATEGORIES = {
    "weather": ["clear", "rain", "snow", "fog", "wind", "other", "unknown"],
    "light": ["daylight", "twilight", "dark_lit", "dark_unlit", "dark_unknown", "unknown"],
    "road_surface": ["dry", "wet", "snow_ice", "other", "unknown"],
    "urban_rural": ["urban", "rural", "unknown"],
    "severity": ["fatal", "serious", "slight"],
}

# Light condition -> day / twilight / night (None means we can't tell)
LIGHT_TO_DAYTIME = {
    "daylight": "day",
    "twilight": "twilight",
    "dark_lit": "night",
    "dark_unlit": "night",
    "dark_unknown": "night",
    "unknown": None,
}

# Whole-number columns that may have gaps. pandas' 'Int64' type (capital I) allows missing values, plain int does not
INT_COLUMNS = ["year", "month", "weekday", "hour", "us_traffic_impact"]


def finalize(df, country):
    """Turn a cleaner's output into exactly the harmonised schema for one country."""
    # Work on a copy, so the caller's table is not changed
    out = df.copy()

    # 1. Add any harmonised column the source doesn't have, as missing
    for col in COLUMNS:
        if col not in out.columns:
            out[col] = pd.NA
    out["country"] = country
    out["accident_id"] = out["accident_id"].astype(str)

    # 2. Time parts from the datetime; hour is missing when the source had no time
    out["datetime"] = pd.to_datetime(out["datetime"])
    out["year"] = out["datetime"].dt.year
    out["month"] = out["datetime"].dt.month
    out["weekday"] = out["datetime"].dt.weekday          # 0 = Monday
    # A missing time would otherwise look like midnight (hour 0), so '_time_known' tells which hours are real
    out["hour"] = out["datetime"].dt.hour
    if "_time_known" in out.columns:
        time_known = out["_time_known"].fillna(False).astype(bool)
        out["hour"] = out["hour"].where(time_known)

    # 3. Daylight -> True, dark -> False, twilight or unknown -> missing
    daytime = out["light"].astype("object").map(LIGHT_TO_DAYTIME)
    out["is_daytime"] = daytime.map({"day": True, "night": False}).astype("boolean")

    # 4. Coordinates outside the country's bounding box become missing
    lat = pd.to_numeric(out["lat"], errors="coerce")
    lon = pd.to_numeric(out["lon"], errors="coerce")
    if country in config.BBOX:
        lat_min, lat_max, lon_min, lon_max = config.BBOX[country]
        # A coordinate counts only if both latitude and longitude are inside the box
        inside = lat.between(lat_min, lat_max) & lon.between(lon_min, lon_max)
        lat = lat.where(inside)
        lon = lon.where(inside)
    out["lat"] = lat
    out["lon"] = lon

    # 5. One row per accident
    out = out.drop_duplicates(subset="accident_id", keep="first")

    # 6. Types: categories in a fixed order, nullable integers, float speed limit
    for col, allowed in CATEGORIES.items():
        # Stop on an unexpected value: pandas would silently turn it into a missing one
        bad = set(out[col].dropna().astype(str)) - set(allowed)
        if bad:
            raise ValueError(f"{country}: column '{col}' has unexpected values {sorted(bad)}")
        out[col] = pd.Categorical(out[col], categories=allowed)
    for col in INT_COLUMNS:
        out[col] = pd.to_numeric(out[col], errors="coerce").astype("Int64")
    out["speed_limit"] = pd.to_numeric(out["speed_limit"], errors="coerce").astype("float64")

    # 7. Exactly the harmonised columns, in order
    return out[COLUMNS].reset_index(drop=True)


def validate(df):
    """Return a list of problems with a harmonised table; an empty list means it is valid."""
    # Collect all problems instead of stopping at the first one
    problems = []
    missing = [c for c in COLUMNS if c not in df.columns]
    extra = [c for c in df.columns if c not in COLUMNS]
    if missing:
        problems.append(f"missing columns: {missing}")
    if extra:
        problems.append(f"extra columns: {extra}")

    for col, allowed in CATEGORIES.items():
        if col in df.columns:
            bad = set(df[col].dropna().astype(str)) - set(allowed)
            if bad:
                problems.append(f"{col}: unexpected values {sorted(bad)}")

    # Numbers must be in their possible range
    for col, low, high in [("hour", 0, 23), ("weekday", 0, 6)]:
        if col in df.columns:
            values = pd.to_numeric(df[col], errors="coerce").dropna()
            if ((values < low) | (values > high)).any():
                problems.append(f"{col}: values outside {low}-{high}")
    return problems


def combine(parts):
    """Join several cleaned years of one country (a list of (table, report) pairs) and add up their reports."""
    frames = [df for df, _ in parts]
    if frames:
        df = pd.concat(frames, ignore_index=True)
    else:
        df = pd.DataFrame(columns=COLUMNS)
    # The same accident ID in two years would be counted twice, so keep the first one
    rows_before = len(df)
    df = df.drop_duplicates(subset="accident_id", keep="first").reset_index(drop=True)

    # Make sure the types are the same as finalize() gives, whatever the parts were
    for col, allowed in CATEGORIES.items():
        df[col] = pd.Categorical(df[col], categories=allowed)
    for col in INT_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    # Add up the reports
    report = new_report(0)
    for _, part_report in parts:
        report["rows_in"] += part_report["rows_in"]
        for reason, count in part_report["dropped"].items():
            # get(reason, 0) starts at 0 the first time a reason appears
            report["dropped"][reason] = report["dropped"].get(reason, 0) + count
    if rows_before > len(df):
        duplicates = rows_before - len(df)
        report["dropped"]["duplicate id"] = report["dropped"].get("duplicate id", 0) + duplicates
    report["rows_out"] = len(df)
    report["missing"] = df.isna().sum().to_dict()
    report["years"] = {int(year): int(count) for year, count in df["year"].value_counts().sort_index().items()}
    return df, report


def new_report(rows_in):
    """Start an empty cleaning report for a table of rows_in rows."""
    return {"rows_in": rows_in, "dropped": {}, "rows_out": 0, "missing": {}}


def format_report(report, country):
    """Turn a cleaning report into readable text, printed by the build command."""
    lines = [f"Cleaning report: {country}", f"  rows in:  {report['rows_in']:,}"]
    for reason, count in report["dropped"].items():
        lines.append(f"  dropped ({reason}): {count:,}")
    lines.append(f"  rows out: {report['rows_out']:,}")
    if report.get("years"):
        per_year = ", ".join(f"{year}: {count:,}" for year, count in report["years"].items())
        lines.append(f"  rows per year: {per_year}")
    # List only the columns that have missing values
    missing = {col: n for col, n in report["missing"].items() if n}
    if missing:
        lines.append("  missing values per column:")
        for col, n in missing.items():
            lines.append(f"    {col}: {n:,}")
    return "\n".join(lines)
