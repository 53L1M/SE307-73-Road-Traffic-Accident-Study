"""Tests for the Dash app: the page can be built, with and without data."""

import app
from accidents.ui import icons, shell
from tests.test_analysis import TR, UK


def ids(component):
    """The ids of all parts inside a page component."""
    return {c.id for c in component._traverse() if getattr(c, "id", None)}


def test_app_has_the_five_sections():
    """All five sections are on the page; CSS and JavaScript decide which one is visible."""
    assert {"intro", "map", "compare", "predict", "about"} <= ids(app.create_app({"UK": UK}, TR).layout)


def test_app_builds_without_any_data():
    """With no processed files at all, the app still starts."""
    assert app.create_app({}, None).layout is not None


def test_menu_buttons_lead_to_existing_sections():
    """Each menu button names a real section and has a text name for screen readers and as a tooltip."""
    buttons = [c for c in shell.top_bar()._traverse() if getattr(c, "data-goto", None)]
    targets = [getattr(button, "data-goto") for button in buttons]
    # The wordmark goes to the intro, then the four menu buttons follow
    assert targets == shell.SECTIONS
    assert all(getattr(button, "aria-label") and button.title for button in buttons)


def test_menu_icons_have_no_own_colours():
    """The icon colours come from the CSS file, so an active button can change its icon's colour."""
    for name in shell.SECTIONS[1:]:
        shapes = list(icons.menu_icon(name)._traverse())
        assert shapes and all(getattr(shape, "fill", None) is None for shape in shapes)


def test_map_bubble_is_outside_the_sections():
    """The sections will move later, and a bubble inside them would move along."""
    layout = app.create_app({"UK": UK}, TR).layout
    map_section = next(c for c in layout._traverse() if getattr(c, "id", None) == "map")
    assert "map-bubble" in ids(layout) and "map-bubble" not in ids(map_section)
