"""Tests for the US cleaner, using a small made-up file in the US Accidents format."""

from pathlib import Path
import pandas as pd
from accidents import schema
from accidents.sources.usa import load_usa_raw, clean_usa, map_us_weather

FIX = Path(__file__).parent / "fixtures" / "us_accidents.csv"

def test_weather_keywords():
    """Free-text weather is mapped by keywords, and the more serious condition wins."""
    assert map_us_weather("Light Rain / Windy") == "rain"
    assert map_us_weather("Light Snow") == "snow"
    assert map_us_weather("Fair / Windy") == "wind"
    assert map_us_weather("Mostly Cloudy") == "clear"
    assert map_us_weather("Sand") == "other"
    assert map_us_weather(float("nan")) == "unknown"

def test_clean_usa_default_years():
    """By default only 2019-2022 is kept, so the 2023 row is dropped."""
    df, report = clean_usa(load_usa_raw(FIX))             # 2019-2022
    assert schema.validate(df) == []
    assert len(df) == 4 and report["dropped"]["other year"] == 1   # the 2023 row
    assert sorted(df.year.unique()) == [2021, 2022]

def test_clean_usa_one_year():
    """One year can be chosen, and traffic impact is never stored as injury severity."""
    df, report = clean_usa(load_usa_raw(FIX), years=[2022])
    assert len(df) == 3 and report["dropped"]["other year"] == 2
    assert df.iloc[0].us_traffic_impact == 3 and pd.isna(df.iloc[0].severity)
    assert df.iloc[0].hour == 7 and df.iloc[1].light == "dark_unknown"
    assert df.iloc[2].weather == "unknown"


def test_scattered_clouds_is_clear_but_funnel_cloud_is_not():
    """'Clouds' means dry weather, but a funnel cloud is not clear weather."""
    assert map_us_weather("Scattered Clouds") == "clear"
    assert map_us_weather("Funnel Cloud") == "other"
