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
    assert list(rows) == list(config.COUNTRIES)
    assert rows["USA"]["sample"] and not rows["USA"]["available"]
    assert rows["Turkey"]["count"] == 1200 and rows["UK"]["count"] == len(UK)


def test_every_country_has_a_flag_file():
    """The page shows a broken picture if a flag file is missing or has the wrong name."""
    for country in config.COUNTRIES:
        assert (config.ROOT / sidebar.flag_url(country).lstrip("/")).is_file()
