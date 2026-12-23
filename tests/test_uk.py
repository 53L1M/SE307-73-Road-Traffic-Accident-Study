"""Tests for the UK cleaner, using a small made-up file in the STATS19 format."""

from pathlib import Path
import pandas as pd
from accidents import schema
from accidents.sources.uk import load_uk_raw, clean_uk

FIX = Path(__file__).parent / "fixtures" / "uk_collisions.csv"

def test_clean_uk():
    """Codes become the right categories; the bad date and the duplicate are dropped; unknown values stay unknown."""
    df, report = clean_uk(load_uk_raw(FIX))
    assert schema.validate(df) == []
    assert report["rows_in"] == 5 and report["dropped"]["no date"] == 1
    assert len(df) == 3                                   # bad date + duplicate removed
    # Row 1: every code is known
    r1 = df.iloc[0]
    assert (r1.severity, r1.weather, r1.light, r1.road_surface, r1.urban_rural) == \
           ("fatal", "rain", "dark_lit", "wet", "urban")
    assert (r1.hour, r1.weekday, r1.month) == (17, 3, 12)  # 25 Dec 2025 is Thursday
    # Row 2: the time is empty, so the row stays but has no hour
    assert pd.isna(df.iloc[1].hour) and df.iloc[1].light == "dark_unknown"
    # Row 3: weather code 99 is not in the guide, and -1 is not a real latitude
    assert df.iloc[2].weather == "unknown" and pd.isna(df.iloc[2].lat)
