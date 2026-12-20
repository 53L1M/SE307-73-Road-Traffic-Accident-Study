from pathlib import Path
import pandas as pd
from accidents import schema
from accidents.sources.uk import load_uk_raw, clean_uk

FIX = Path(__file__).parent / "fixtures" / "uk_collisions.csv"

def test_clean_uk():
    df, report = clean_uk(load_uk_raw(FIX))
    assert schema.validate(df) == []
    assert report["rows_in"] == 5 and report["dropped"]["no date"] == 1
    assert len(df) == 3                                   # bad date + duplicate removed
    r1 = df.iloc[0]
    assert (r1.severity, r1.weather, r1.light, r1.road_surface, r1.urban_rural) == \
           ("fatal", "rain", "dark_lit", "wet", "urban")
    assert (r1.hour, r1.weekday, r1.month) == (17, 3, 12)  # 25 Dec 2025 is Thursday
    assert pd.isna(df.iloc[1].hour) and df.iloc[1].light == "dark_unknown"
    assert df.iloc[2].weather == "unknown" and pd.isna(df.iloc[2].lat)
