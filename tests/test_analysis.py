"""Tests for the analysis functions: shares, severe rates, yearly counts and the country comparison."""

from pathlib import Path

import pandas as pd

from accidents import analysis
from accidents.sources.uk import clean_uk, load_uk_raw

FIX = Path(__file__).parent / "fixtures"

# Three cleaned UK accidents, all in 2025: one fatal in rain, one without a time, one with unknown weather
UK = clean_uk(load_uk_raw(FIX / "uk_collisions.csv"))[0]

# A small Turkey table in the same shape as load_turkey() gives: 100 accidents in every month of 2025
TR = pd.DataFrame({"year": 2025, "dimension": "month", "category": [str(m) for m in range(1, 13)],
                   "share_pct": [100 / 12] * 12, "count": [100.0] * 12, "source_url": "x"})


def test_share_by_hour_ignores_na():
    """Accidents without a time are left out, and the remaining shares still add up to 100."""
    s = analysis.share_by(UK, "hour")
    assert s["count"].sum() == UK.hour.notna().sum()
    assert abs(s.share_pct.sum() - 100) < 1e-9


def test_share_by_uses_natural_order():
    """Rows follow the clock, the calendar or the schema order, not the size of the count."""
    assert list(analysis.share_by(UK, "hour").category) == [9, 17]
    assert list(analysis.share_by(UK, "month").category) == [3, 6, 12]
    # Rain comes before fog in the schema
    assert list(analysis.share_by(UK, "weather").category) == ["rain", "fog"]


def test_share_by_leaves_out_unknown():
    """'unknown' is not a weather type, so it is not part of the 100%."""
    s = analysis.share_by(UK, "weather")
    assert "unknown" not in set(s.category)
    assert list(s.share_pct) == [50.0, 50.0]


def test_share_by_daytime_comes_from_light():
    """Day and night are worked out from the light condition: here one daylight and two dark accidents."""
    s = analysis.share_by(UK, "daytime").set_index("category")
    assert s.loc["day", "count"] == 1 and s.loc["night", "count"] == 2


def test_share_by_missing_dimension_returns_none():
    """A country without road surface data gives None, not an error."""
    no_surface = UK.assign(road_surface=pd.NA)
    assert analysis.share_by(no_surface, "road_surface") is None


def test_severe_rate():
    """The only accident in rain is fatal, so its severe rate is 100%; without severity data the result is None."""
    r = analysis.severe_rate_by(UK, "weather")
    rain = r.set_index("category").loc["rain"]
    assert rain.severe == 1 and rain.severe_pct == 100.0
    assert analysis.severe_rate_by(UK.assign(severity=pd.NA), "weather") is None


def test_severe_rate_ignores_unknown_severity():
    """An accident without a severity is not counted as 'not severe'."""
    # Only the first accident (fatal, on a wet road) keeps its severity
    one_known = UK.assign(severity=UK.severity.where(UK.index == 0))
    r = analysis.severe_rate_by(one_known, "road_surface")
    assert list(r.category) == ["wet"] and list(r.accidents) == [1]


def test_us_impact_distribution():
    """The US impact levels are counted in order; the UK has none, so it gives None."""
    usa = pd.DataFrame({"us_traffic_impact": pd.array([2, 2, 4, 2, None], dtype="Int64")})
    d = analysis.us_impact_distribution(usa)
    assert list(d.level) == [2, 4] and list(d["count"]) == [3, 1]
    assert list(d.share_pct) == [75.0, 25.0]
    assert analysis.us_impact_distribution(UK) is None


def test_compare_notes_missing():
    """Turkey has no hourly data: it is left out with a note, but it is included when comparing months."""
    long, notes = analysis.compare({"UK": UK}, TR, ["UK", "Turkey"], "hour", 2025)
    assert set(long.country) == {"UK"} and any("Turkey" in n for n in notes)
    long, _ = analysis.compare({"UK": UK}, TR, ["UK", "Turkey"], "month", 2025)
    assert set(long.country) == {"UK", "Turkey"}


def test_compare_notes_missing_year():
    """A year nobody has gives an empty table and notes that name the year."""
    long, notes = analysis.compare({"UK": UK}, TR, ["UK", "Turkey"], "month", 2019)
    assert long.empty and any("2019" in n for n in notes)


def test_compare_without_data():
    """A country whose file is missing, no Turkey table, or nothing selected: never an exception."""
    long, notes = analysis.compare({}, None, ["USA", "Turkey"], "month", 2022)
    assert long.empty and notes == ["USA: no data for 2022", "Turkey: no data for 2022"]
    long, notes = analysis.compare({"UK": UK}, TR, [], "month", 2025)
    assert list(long.columns) == ["country", "category", "share_pct"] and notes == []


def test_turkey_share():
    """Months become numbers, like in the other countries; a dimension or year Turkey lacks gives None."""
    s = analysis.turkey_share(TR, "month", 2025)
    assert list(s.columns) == ["category", "count", "share_pct"]
    assert list(s.category) == list(range(1, 13))
    assert analysis.turkey_share(TR, "hour", 2025) is None
    assert analysis.turkey_share(TR, "month", 2019) is None


def test_yearly_counts_and_turkey_yearly():
    """Accidents are counted per year, for record countries and for Turkey's monthly table."""
    two_years = pd.concat([UK, UK.assign(year=2019, accident_id=UK.accident_id + "x")])
    counts = analysis.yearly_counts(two_years)
    assert list(counts.year) == [2019, 2025] and list(counts["count"]) == [len(UK), len(UK)]
    assert analysis.turkey_yearly(TR).set_index("year").loc[2025, "count"] == 1200
    assert analysis.turkey_yearly(TR.assign(count=float("nan"))) is None
    assert analysis.available_years("USA", {"UK": UK}, TR) == []
    assert analysis.available_years("UK", {"UK": two_years}, TR) == [2019, 2025]
    assert analysis.available_years("Turkey", {}, TR) == [2025]
    assert analysis.available_years("Turkey", {}, None) == []


def test_accident_count():
    """One year or all years together; a country without data has 0 accidents."""
    two_years = pd.concat([UK, UK.assign(year=2019, accident_id=UK.accident_id + "x")])
    assert analysis.accident_count("UK", {"UK": two_years}, TR) == 6
    assert analysis.accident_count("UK", {"UK": two_years}, TR, 2019) == 3
    assert analysis.accident_count("Turkey", {}, TR, 2025) == 1200
    assert analysis.accident_count("USA", {}, TR) == 0 and analysis.accident_count("Turkey", {}, None) == 0


def test_severity_mix_adds_up():
    """The shares of fatal, serious and slight add up to 100, in that order; no severity data gives None."""
    mix = analysis.severity_mix(UK)
    assert list(mix.severity) == ["fatal", "serious", "slight"]
    assert abs(mix.share_pct.sum() - 100) < 1e-9 and mix["count"].sum() == len(UK)
    assert analysis.severity_mix(UK.assign(severity=pd.NA)) is None


def test_turkey_daytime_order():
    """Turkey's day/night table comes out in the same order as for the other countries: day, twilight, night."""
    daytime = pd.DataFrame({"year": 2025, "dimension": "daytime", "category": ["day", "night", "twilight"],
                            "share_pct": [60.0, 30.0, 10.0], "count": [6.0, 3.0, 1.0], "source_url": "x"})
    s = analysis.turkey_share(daytime, "daytime", 2025)
    assert list(s.category) == ["day", "twilight", "night"] and list(s.share_pct) == [60.0, 10.0, 30.0]


def test_busiest_month():
    """The full name of the month with the most accidents; None for a year without data."""
    # The three test accidents are in March, June and December, one in each
    assert analysis.busiest_month("UK", UK, 2025) in ("March", "June", "December")
    assert analysis.busiest_month("UK", UK, 2019) is None
    summer = TR.assign(share_pct=[20.0 if month == "8" else 7.0 for month in TR.category])
    assert analysis.busiest_month("Turkey", summer, 2025) == "August"
