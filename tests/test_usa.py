from pathlib import Path
import pandas as pd
from accidents import schema
from accidents.sources.usa import load_usa_raw, clean_usa, map_us_weather

FIX = Path(__file__).parent / "fixtures" / "us_accidents.csv"

def test_weather_keywords():
    assert map_us_weather("Light Rain / Windy") == "rain"
    assert map_us_weather("Light Snow") == "snow"
    assert map_us_weather("Fair / Windy") == "wind"
    assert map_us_weather("Mostly Cloudy") == "clear"
    assert map_us_weather("Sand") == "other"
    assert map_us_weather(float("nan")) == "unknown"

def test_clean_usa():
    df, report = clean_usa(load_usa_raw(FIX), year=2022)
    assert schema.validate(df) == []
    assert len(df) == 3 and report["dropped"]["other year"] == 1
    assert df.iloc[0].us_traffic_impact == 3 and pd.isna(df.iloc[0].severity)
    assert df.iloc[0].hour == 7 and df.iloc[1].light == "dark_unknown"
    assert df.iloc[2].weather == "unknown"
