"""The four menu icons, drawn for this project as SVG shapes.

SVG is a picture described by shapes and coordinates, here on a grid of 24 by 24.
The class names connect each shape to its colour and animation in assets/style.css.
"""

import dash_svg as svg

# The shapes of each icon, drawn from back to front.
# In a path, M means "move to", L "line to", C and S "curve to", A "arc to" and Z "close the shape"
SHAPES = {
    # A folded paper map, its fold lines, and a location pin
    "map": lambda: [
        svg.Path(className="paper", d="M2 10L8 8L16 11L22 9L22 20L16 22L8 19L2 21z"),
        svg.Path(className="crease", d="M8 8L8 13L8 19M16 11L16 16L16 22M2 10L8 13L22 20"),
        # evenodd leaves the small circle inside the pin empty
        svg.Path(className="pin", fillRule="evenodd",
                 d="M12 1a5 5 0 0 0-5 5c0 3.6 5 9 5 9s5-5.4 5-9a5 5 0 0 0-5-5z"
                   "m0 3.2a1.8 1.8 0 1 1 0 3.6 1.8 1.8 0 0 1 0-3.6z"),
    ],
    # Three bars with rounded corners
    "compare": lambda: [
        svg.Rect(className="b1", x="3", y="11", width="5", height="10", rx="1.5"),
        svg.Rect(className="b2", x="9.5", y="4", width="5", height="17", rx="1.5"),
        svg.Rect(className="b3", x="16", y="8", width="5", height="13", rx="1.5"),
    ],
    # A crystal ball with a star inside, on a stand
    "predict": lambda: [
        svg.G(className="globe", children=[
            svg.Circle(className="ball", cx="12", cy="9.5", r="8"),
            svg.G(className="orbit", children=[
                svg.Path(className="spark",
                         d="M12 4.5l1.4 3.6L17 9.5l-3.6 1.4L12 14.5l-1.4-3.6L7 9.5l3.6-1.4z"),
            ]),
        ]),
        svg.Path(className="base", d="M6.5 18.5h11l1.5 3.5H5z"),
    ],
    # A heart
    "about": lambda: [
        svg.Path(className="hrt", d="M12 20.4C11.2 20.4 1.8 14.9 1.8 9C1.8 5.9 4.1 3.7 7 3.7C9 3.7 10.8 4.7 12 6.4"
                                    "C13.2 4.7 15 3.7 17 3.7C19.9 3.7 22.2 5.9 22.2 9C22.2 14.9 12.8 20.4 12 20.4z"),
    ],
}


def sidebar_icon():
    """Three horizontal lines: the button that opens and closes the country sidebar."""
    lines = svg.Path(d="M4 7h16M4 12h16M4 17h16", className="lines")
    return svg.Svg([lines], className="ico", viewBox="0 0 24 24", **{"aria-hidden": "true"})


def menu_icon(name):
    """The icon of one menu button: map, compare, predict or about."""
    # aria-hidden: screen readers skip the picture, because the button already has a text name
    return svg.Svg(SHAPES[name](), className="ico", viewBox="0 0 24 24", **{"aria-hidden": "true"})
