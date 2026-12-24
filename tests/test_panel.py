"""Tests for the country panel and the sidebar: right content, notes for missing data, and valid years."""

from accidents import analysis, config
from accidents.ui import panel, sidebar
from tests.test_analysis import TR, UK

DATA = {"UK": UK}


def test_panel_empty_for_unknown_or_missing_country():
    """Nothing chosen, a country outside the project, or one without a built file: no content and no error."""
    for country in (None, "Germany", "USA"):
        assert panel.panel_summary(country, 2025, DATA, TR) == []
        assert panel.panel_tab(country, 2025, "Time", DATA, TR) == []


def test_every_tab_has_content():
    """All four tabs show something for the UK."""
    for tab in panel.TABS:
        assert panel.panel_tab("UK", 2025, tab, DATA, TR)


def test_every_tab_works_for_turkey():
    """Turkey has only summary tables, so its tabs show those charts or a note, never an error."""
    for tab in panel.TABS:
        assert panel.panel_tab("Turkey", 2025, tab, DATA, TR)


def test_turkey_hour_is_a_note():
    """TÜİK publishes no hours: the panel says so instead of showing an empty chart."""
    assert "Turkey: no hourly data" in str(panel.panel_tab("Turkey", 2025, "Time", DATA, TR))


def test_year_falls_back_to_latest_available():
    """The US data ends in 2022: later years are switched off, and 2022 is chosen instead of 2025."""
    usa = UK.assign(country="USA", year=2022)
    assert panel.pick_year("USA", 2025, {"USA": usa}, TR) == 2022
    options = {o["value"]: o.get("disabled", False) for o in panel.year_options("USA", {"USA": usa}, TR)}
    assert list(options) == config.YEARS and options[2025] and not options[2022]
    assert panel.pick_year("USA", 2025, {}, TR) is None


def test_headline_figures_only_what_exists():
    """The small Turkey table has no day/night data, so the night figure is left out."""
    labels = [f["label"] for f in analysis.headline_figures("Turkey", TR, 2025)]
    assert len(labels) == 2 and not any("night" in label.lower() for label in labels)


def test_headline_figures_for_a_record_country():
    """Two of the three UK accidents happened in the dark; US figures are marked as a sample."""
    figures = analysis.headline_figures("UK", UK, 2025)
    assert [f["value"] for f in figures][0] == "3" and figures[2]["value"] == "67%"
    assert analysis.headline_figures("USA", UK, 2025)[0]["label"].endswith("(sample)")


def test_sidebar_rows_mark_sample_and_missing():
    """All four countries are listed; the USA is a sample and here has no file."""
    rows = {r["country"]: r for r in sidebar.sidebar_rows(DATA, TR)}
    assert list(rows) == sidebar.SIDEBAR_ORDER
    assert rows["USA"]["sample"] and not rows["USA"]["available"]
    assert rows["Turkey"]["count"] == 1200 and rows["UK"]["count"] == len(UK)


def test_every_country_has_a_flag_file():
    """The page shows a broken picture if a flag file is missing or has the wrong name."""
    for country in config.COUNTRIES:
        assert (config.ROOT / sidebar.flag_url(country).lstrip("/")).is_file()


def test_turkey_is_first_only_in_the_sidebar():
    """The sidebar has its own order; the charts and the comparison keep the order of config.py."""
    assert [r["country"] for r in sidebar.sidebar_rows(DATA, TR)] == ["Turkey", "UK", "France", "USA"]
    assert list(config.COUNTRIES) == ["UK", "France", "USA", "Turkey"]


def test_bubble_content():
    """The bubble shows name, year, busiest month and the yearly line; only the USA is marked as a sample."""
    usa = UK.assign(country="USA", year=2022)
    rows = {r["country"]: r for r in sidebar.sidebar_rows({"UK": UK, "USA": usa}, TR)}
    assert rows["Turkey"]["yearly"] == [(2025, 1200)]
    text = str(sidebar.bubble(rows["USA"], 3))
    assert "United States" in text and "sample" in text and "2022" in text
    assert rows["USA"]["busiest_month"] in text
    assert "sample" not in str(sidebar.bubble(rows["UK"], 1))


def test_bubble_without_data():
    """A country without a built file still has a bubble that says so."""
    rows = {r["country"]: r for r in sidebar.sidebar_rows(DATA, TR)}
    text = str(sidebar.bubble(rows["France"], 2))
    assert "France" in text and "No data built" in text


def test_yearly_line_points():
    """The line starts at the left edge and ends at the right one, and the highest year is at the top."""
    points = sidebar.line_points([(2019, 50), (2020, 0), (2021, 100)])
    # In SVG, y grows downwards: the largest count has the smallest y, and 0 lies on the ground line
    assert [x for x, _ in points] == [0, sidebar.LINE_WIDTH / 2, sidebar.LINE_WIDTH]
    assert [y for _, y in points] == [sidebar.LINE_HEIGHT / 2, sidebar.LINE_HEIGHT, 0]


def test_open_panel_has_a_button_for_each_part():
    """Every button in the panel leads to a part that is really on the page, in the order of TABS."""
    parts = list(panel.country_panel()._traverse())
    ids = {getattr(c, "id", None) for c in parts}
    buttons = [getattr(c, "data-part") for c in parts if getattr(c, "data-part", None)]
    assert buttons == [panel.part_id(tab) for tab in panel.TABS] and set(buttons) <= ids


def test_parts_stay_empty_until_wanted():
    """The charts of a part are made only when app.js asks for them."""
    assert panel.panel_part(False, "UK", 2025, "Where", DATA, TR) == []
    assert panel.panel_part(True, "UK", 2025, "Where", DATA, TR)


def test_selected_year_text():
    """The short text beside the country name while the year buttons are away."""
    assert panel.selected_year(2025) == "· 2025"
    assert panel.selected_year(None) == ""


def test_panel_header_has_a_place_for_the_year_text():
    """app.py writes the selected year into this element."""
    assert "panel-year-text" in {getattr(c, "id", None) for c in panel.country_panel()._traverse()}


def test_map_bubble_names_every_country():
    """The map bubble holds all four short names; app.js shows the one under the pointer."""
    bubble = panel.map_bubble()
    names = {getattr(c, "data-name"): c.children for c in bubble._traverse() if getattr(c, "data-name", None)}
    assert names == {country: sidebar.short_name(country) for country in config.COUNTRIES}
    assert "Click to explore" in str(bubble)
