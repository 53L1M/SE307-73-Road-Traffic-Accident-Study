import pandas as pd
from accidents import schema

def _raw():
    return pd.DataFrame({
        "accident_id": ["a", "a", "b"],
        "datetime": pd.to_datetime(["2025-03-03 08:15", "2025-03-03 08:15", "2025-03-09 00:00"]),
        "_time_known": [True, True, False],
        "light": ["daylight", "daylight", "dark_lit"],
        "lat": [51.5, 51.5, 10.0], "lon": [-0.1, -0.1, 10.0],
        "severity": ["slight", "slight", "fatal"],
    })

def test_finalize_shape_and_time_parts():
    out = schema.finalize(_raw(), "UK")
    assert list(out.columns) == schema.COLUMNS
    assert len(out) == 2                                  # duplicate id dropped
    first, second = out.iloc[0], out.iloc[1]
    assert (first.month, first.weekday, first.hour) == (3, 0, 8)   # 3 Mar 2025 is Monday
    assert pd.isna(second.hour)                           # time unknown
    assert second.weekday == 6                            # Sunday
    assert bool(first.is_daytime) is True and bool(second.is_daytime) is False
    assert pd.isna(second.lat) and pd.isna(second.lon)    # outside UK bbox
    assert (out.country == "UK").all()

def test_validate_flags_bad_category():
    out = schema.finalize(_raw(), "UK")
    assert schema.validate(out) == []
    bad = out.astype({"weather": "object"})
    bad.loc[0, "weather"] = "sunny"
    assert any("weather" in p for p in schema.validate(bad))

def test_combine_years():
    a = schema.finalize(_raw(), "UK")
    b = schema.finalize(_raw().assign(
        accident_id=["c", "c", "d"],
        datetime=pd.to_datetime(["2019-05-01 10:00"] * 3)), "UK")
    ra, rb = schema.new_report(3), schema.new_report(3)
    ra.update(rows_out=2, dropped={"no date": 1}); rb.update(rows_out=2, dropped={"no date": 0})
    df, report = schema.combine([(a, ra), (b, rb)])
    assert schema.validate(df) == [] and len(df) == 4
    assert str(df.weather.dtype) == "category" and str(df.hour.dtype) == "Int64"
    assert report["rows_in"] == 6 and report["dropped"]["no date"] == 1
    assert report["years"] == {2019: 2, 2025: 2}

def test_format_report_mentions_counts():
    r = schema.new_report(10)
    r["dropped"]["no date"] = 2
    r["rows_out"] = 8
    text = schema.format_report(r, "UK")
    assert "10" in text and "8" in text and "no date" in text
