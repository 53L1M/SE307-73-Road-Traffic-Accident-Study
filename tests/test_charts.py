"""Tests for the chart functions: the right marks, labels and messages, and that a PNG can be saved."""

from pathlib import Path

import pandas as pd
import pytest

from accidents import analysis, charts, config
from accidents.sources.uk import clean_uk, load_uk_raw

# Three cleaned UK accidents from the test file
UK = clean_uk(load_uk_raw(Path(__file__).parent / "fixtures" / "uk_collisions.csv"))[0]


def map_keys(fig):
    """All country keys stored in a world map, which the app reads when a country is clicked."""
    return [key for trace in fig.data if trace.customdata is not None for key in trace.customdata.flatten()]


def test_share_chart_has_bars():
    """One set of bars, labelled with day names instead of the numbers 0-6."""
    fig = charts.share_chart(analysis.share_by(UK, "weekday"), "weekday", "UK")
    assert len(fig.data) == 1
    assert set(fig.data[0].x) <= {"Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"}


def test_share_chart_none_is_empty_with_message():
    """Without data the chart is empty and its title says why."""
    fig = charts.share_chart(None, "hour", "Turkey")
    assert len(fig.data) == 0 and "not available" in fig.layout.title.text.lower()


def test_category_labels_are_readable():
    """Schema names such as 'dark_unlit' are shown as normal English."""
    fig = charts.share_chart(analysis.share_by(UK, "light"), "light", "UK")
    assert list(fig.data[0].x) == ["Daylight", "Dark, lit road", "Dark, lighting unknown"]


def test_severe_rate_chart():
    """The bars show the severe percentage; without severity data there is a message."""
    fig = charts.severe_rate_chart(analysis.severe_rate_by(UK, "weather"), "weather", "UK")
    assert list(fig.data[0].x) == ["Rain", "Fog"] and list(fig.data[0].y) == [100.0, 0.0]
    empty = charts.severe_rate_chart(None, "weather", "USA")
    assert len(empty.data) == 0 and "not available" in empty.layout.title.text.lower()


def test_us_impact_title():
    """The title must make clear that the US number is not about injuries, with and without data."""
    dist = pd.DataFrame({"level": [2, 4], "count": [3, 1], "share_pct": [75.0, 25.0]})
    for fig in [charts.us_impact_chart(None), charts.us_impact_chart(dist)]:
        assert "traffic impact (not injury)" in fig.layout.title.text.lower()


def test_density_map_samples_large_tables():
    """Only accidents with coordinates are drawn, and never more than max_points."""
    # Two of the three accidents have coordinates
    assert len(charts.density_map(UK, "UK").data[0].lat) == 2
    assert len(charts.density_map(UK, "UK", max_points=1).data[0].lat) == 1
    no_places = UK.assign(lat=float("nan"), lon=float("nan"))
    assert len(charts.density_map(no_places, "UK").data) == 0


def test_turkey_province_chart_sorted():
    """The province with the largest share is at the top (Plotly draws the last bar at the top)."""
    turkey = pd.DataFrame({"year": 2025, "dimension": "province", "category": ["Ankara", "İstanbul", "Bartın"],
                           "share_pct": [30.0, 60.0, 10.0], "count": [3.0, 6.0, 1.0], "source_url": "x"})
    fig = charts.turkey_province_chart(turkey)
    assert list(fig.data[0].y) == ["Bartın", "Ankara", "İstanbul"]
    # With several years in the table, only the latest one is drawn
    two_years = pd.concat([turkey.assign(year=2024), turkey])
    assert len(charts.turkey_province_chart(two_years).data[0].y) == 3


def test_world_map_marks_available_countries():
    """Only countries with data carry a key, so only they react to a click."""
    keys = map_keys(charts.world_map(["UK", "France"]))
    assert {key for key in keys if key is not None} == {"UK", "France"}


def test_world_map_greys_country_without_data():
    """A project country without data is grey and carries no key, so it cannot be clicked."""
    fig = charts.world_map(["UK", "France", "Turkey"])
    assert "USA" not in map_keys(fig)
    assert next(trace for trace in fig.data if trace.name == "USA").colorscale[0][1] == charts.GREY


def test_world_map_has_no_plotly_hover_box():
    """The app shows its own bubble, so Plotly draws no box; the four countries must still send hover events."""
    for trace in charts.world_map(["UK", "France"]).data:
        assert trace.hovertemplate is None
        # "none" hides the box but keeps the events; "skip" stops both
        assert trace.hoverinfo == ("none" if trace.name in ("UK", "France") else "skip")


def test_world_map_has_one_trace_per_country():
    """Each project country is its own group, so the app can make one country glow by its name."""
    names = [trace.name for trace in charts.world_map(["UK", "France"]).data]
    assert {"UK", "France"} <= set(names)


def test_world_map_leaves_out_antarctica():
    """Antarctica is not drawn, but the map covers all latitudes, because Plotly cuts a zoomed map at its range."""
    fig = charts.world_map(["UK"])
    assert "ATA" not in {code for trace in fig.data for code in trace.locations}
    assert not fig.layout.geo.showland and list(fig.layout.geo.lataxis.range) == [-90, 90]


def test_severity_mix_chart():
    """Three parts of one bar, each named in text, with a weaker colour for less severe accidents."""
    fig = charts.severity_mix_chart(analysis.severity_mix(UK), "UK")
    assert [trace.name for trace in fig.data] == ["Fatal 33.3%", "Serious 0.0%", "Slight 66.7%"]
    assert [trace.opacity for trace in fig.data] == [1.0, 0.6, 0.3]
    assert len(charts.severity_mix_chart(None, "Turkey").data) == 0


def test_trend_chart_marks_covid():
    """One line and one shaded COVID-19 area; without data there is a message."""
    counts = pd.DataFrame({"year": [2019, 2020, 2021, 2022], "count": [10, 6, 8, 9]})
    fig = charts.trend_chart(counts, "UK")
    assert len(fig.data) == 1 and len(fig.layout.shapes) == 1
    assert charts.trend_chart(counts, "USA", note="a sample").layout.title.subtitle.text == "a sample"
    assert "not available" in charts.trend_chart(None, "Turkey").layout.title.text.lower()


def test_covid_label_is_at_the_top_left():
    """The label is in the top left corner of the shaded area, which starts half a year before 2020."""
    counts = pd.DataFrame({"year": [2019, 2020, 2021, 2022], "count": [10, 6, 8, 9]})
    label = charts.trend_chart(counts, "UK", selected=2020).layout.annotations[0]
    assert (label.text, label.x, label.y) == ("COVID-19", 2019.5, 1)
    assert (label.xanchor, label.yanchor) == ("left", "top")


def test_trend_chart_has_room_for_label_and_number():
    """Above the highest point there is more than half its height free, so number and label do not overlap."""
    counts = pd.DataFrame({"year": [2019, 2020, 2021, 2022], "count": [100, 80, 90, 95]})
    assert charts.trend_chart(counts, "France", selected=2020).layout.yaxis.range[1] >= 160


def test_trend_chart_highlights_the_selected_year():
    """The selected year is a larger point with its count above it; a year without data adds no point."""
    counts = pd.DataFrame({"year": [2019, 2020, 2021, 2022], "count": [10, 6, 8, 12000]})
    fig = charts.trend_chart(counts, "UK", selected=2022)
    point = fig.data[1]
    assert list(point.x) == [2022] and list(point.text) == ["12,000"]
    assert point.marker.size > fig.data[0].marker.size
    # Free space above the highest point, so the number is not cut off
    assert fig.layout.yaxis.range[1] > 12000
    assert len(charts.trend_chart(counts, "UK", selected=2025).data) == 1


def test_comparison_chart():
    """One group of bars per country in the country's colour, categories in natural order, notes under the title."""
    # France has no hour 9 here, so the order must not depend on which country comes first
    long = pd.DataFrame({"country": ["France", "UK", "UK"], "category": [17, 9, 17], "share_pct": [100.0, 40.0, 60.0]})
    fig = charts.comparison_chart(long, ["Turkey: no hour data"], "hour")
    assert [trace.marker.color for trace in fig.data] == [config.COLOURS["France"], config.COLOURS["UK"]]
    assert list(fig.layout.xaxis.categoryarray) == ["09", "17"]
    assert "Turkey: no hour data" in fig.layout.title.subtitle.text


def test_comparison_chart_empty():
    """Nothing to compare gives an empty chart that tells the user what to do."""
    empty = pd.DataFrame(columns=["country", "category", "share_pct"])
    fig = charts.comparison_chart(empty, [], "hour")
    assert len(fig.data) == 0
    assert fig.layout.title.text == "Select at least one country with data for this dimension"


def test_charts_use_the_dark_surface():
    """Charts have the same dark background as the app, with and without data."""
    for share in [analysis.share_by(UK, "weekday"), None]:
        fig = charts.share_chart(share, "weekday", "UK")
        assert fig.layout.paper_bgcolor == config.THEME["surface"]
        assert fig.layout.font.color == config.THEME["text"]


def test_save_png(tmp_path, monkeypatch, capsys):
    """A chart is saved as a real PNG file (every PNG starts with the same few bytes)."""
    # Save into a temporary folder, not into the project's images folder
    monkeypatch.setattr(config, "IMAGES", tmp_path)
    path = charts.save_png(charts.us_impact_chart(None), "x")
    # Kaleido draws with Chrome; a computer without Chrome cannot run this test
    if path is None and "ChromeNotFoundError" in capsys.readouterr().out:
        pytest.skip("Chrome is not installed")
    assert path == tmp_path / "x.png" and path.read_bytes().startswith(b"\x89PNG")


def test_save_png_failure_returns_none(tmp_path, monkeypatch, capsys):
    """If the image cannot be made, the program prints one line and goes on."""
    def broken(*args, **kwargs):
        """Stands in for Kaleido and always fails."""
        raise RuntimeError("no browser")

    monkeypatch.setattr(config, "IMAGES", tmp_path)
    monkeypatch.setattr("kaleido.calc_fig_sync", broken)
    assert charts.save_png(charts.us_impact_chart(None), "x") is None
    assert "no browser" in capsys.readouterr().out
