"""Tests for the French cleaner, using small made-up files in the BAAC format."""

from pathlib import Path
import pandas as pd
from accidents import schema
from accidents.sources.france import read_baac_csv, clean_france

FIX = Path(__file__).parent / "fixtures"

def _clean():
    """Clean the 2025-style example files."""
    return clean_france(read_baac_csv(FIX / "fr_caracteristiques.csv"),
                        read_baac_csv(FIX / "fr_lieux.csv"),
                        read_baac_csv(FIX / "fr_usagers.csv"))

def test_clean_france():
    """Severity is the worst injury of each accident, and codes, times and comma decimals are read correctly."""
    df, report = _clean()
    assert schema.validate(df) == []
    a, b, c = (df.set_index("accident_id").loc[k] for k in ["A", "B", "C"])
    assert a.severity == "fatal" and b.severity == "serious" and pd.isna(c.severity)
    assert (a.light, a.weather, a.road_surface, a.urban_rural) == ("dark_lit", "clear", "wet", "urban")
    assert (a.hour, a.weekday) == (8, 0)              # 14 Jul 2025 is Monday
    assert abs(a.lat - 48.8566) < 1e-6 and a.speed_limit == 50
    # B has an empty time; C has a normal one
    assert pd.isna(b.hour) and c.hour == 23

def test_two_years_with_different_formats():
    """Years with another ID column name and text encoding can be cleaned and joined."""
    y2025 = _clean()
    y2019 = clean_france(read_baac_csv(FIX / "fr2019_caracteristiques.csv"),
                         read_baac_csv(FIX / "fr_lieux.csv"),
                         read_baac_csv(FIX / "fr_usagers.csv"))
    df, report = schema.combine([y2019, y2025])
    assert schema.validate(df) == [] and report["years"] == {2019: 2, 2025: 3}
    first = df.set_index("accident_id").loc["201900000001"]
    assert first.hour == 1 and first.weather == "unknown"

def test_no_person_columns():
    """No information about individual people reaches the cleaned table."""
    df, _ = _clean()
    assert not {"grav", "sexe", "an_nais"} & set(df.columns)
