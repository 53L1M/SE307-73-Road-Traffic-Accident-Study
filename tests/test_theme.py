"""Tests for the colours: the CSS and the Python charts use the same ones, and text is readable on them."""

from accidents import config

CSS = (config.ROOT / "assets" / "style.css").read_text(encoding="utf-8").upper()


def luminance(hex_colour):
    """How bright a colour looks, from 0 (black) to 1 (white). This is the standard WCAG formula."""
    # '#RRGGBB': take the red, green and blue parts and turn each into a number from 0 to 1
    parts = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
    # The eye is most sensitive to green and least to blue
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    """Contrast between two colours, from 1 (the same) to 21 (black on white)."""
    high, low = sorted([luminance(a), luminance(b)], reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_css_and_python_share_the_same_colours():
    """Every colour in config.py is also in the CSS file, so the page and the charts match."""
    for colour in [*config.THEME.values(), *config.COLOURS.values()]:
        assert colour.upper() in CSS


def test_text_and_country_colours_are_readable():
    """4.5 is the minimum contrast that the WCAG accessibility rules ask for normal text."""
    for background in (config.THEME["page"], config.THEME["surface"]):
        for colour in [config.THEME["text_muted"], config.THEME["accent_text"], *config.COLOURS.values()]:
            assert contrast(colour, background) >= 4.5
    assert contrast("#FFFFFF", config.THEME["accent"]) >= 4.5
    # Selected buttons: dark text on the light accent colour
    assert contrast(config.THEME["page"], config.THEME["accent_text"]) >= 4.5
