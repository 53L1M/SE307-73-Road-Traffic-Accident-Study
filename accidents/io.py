"""Reads and writes the processed (cleaned) files, one gzip-compressed CSV per country."""

import pandas as pd

from accidents import config, schema

# Committed files, used when the raw data can't be downloaded
USA_COMMITTED_NAME = "usa_2019_2022.csv.gz"
UK_COMMITTED_NAME = "uk_2019_2020.csv.gz"


def write_processed(df, path):
    """Save a cleaned table as a gzip-compressed CSV, creating the folder if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # mtime=0 keeps the file identical when the data is identical, so Git sees no false change
    df.to_csv(path, index=False, date_format="%Y-%m-%d %H:%M:%S",
              compression={"method": "gzip", "mtime": 0})


def read_processed(path):
    """Load a cleaned table and give every column the type schema.finalize() gives it."""
    # A CSV file stores only text, so the column types must be given again when reading
    types = {"country": str, "accident_id": str, "is_daytime": "boolean",
             "speed_limit": "float64", "lat": "float64", "lon": "float64"}
    types.update({col: "Int64" for col in schema.INT_COLUMNS})
    types.update({col: pd.CategoricalDtype(allowed) for col, allowed in schema.CATEGORIES.items()})
    return pd.read_csv(path, dtype=types, parse_dates=["datetime"])


def processed_path(country):
    """Where a country's cleaned file is; the USA falls back to the file committed in the repository."""
    path = config.DATA_PROCESSED / f"{country.lower()}.csv.gz"
    if country == "USA" and not path.exists():
        return config.DATA_USA / USA_COMMITTED_NAME
    return path


def load_all():
    """Load every record-level country whose file exists: {country: table}."""
    data = {}
    # Turkey is not in this list: its tables are read by sources/turkey.py
    for country in config.RECORD_COUNTRIES:
        path = processed_path(country)
        if path.exists():
            data[country] = read_processed(path)
        else:
            print(f"{country}: no processed file, skipped. Run: python -m accidents.build")
    return data
