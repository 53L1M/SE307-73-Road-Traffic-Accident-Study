"""The frame of the app: the top bar with the menu, and the box around each full-screen section."""

from dash import html

from accidents.ui.icons import menu_icon, sidebar_icon

# The five full-screen sections in page order; only one is visible at a time
SECTIONS = ["intro", "map", "compare", "predict", "about"]


def _goto_button(target, name, children, class_name):
    """A button that opens a section. assets/app.js reads its data-goto value when it is clicked."""
    # Names with a dash cannot be written as normal Python arguments, so they are passed in a dictionary.
    # title is the tooltip; aria-label is the name that a screen reader says
    return html.Button(children, className=class_name, title=name, type="button",
                       **{"data-goto": target, "aria-label": name})


def top_bar():
    """The bar at the top: the wordmark, which leads back to the intro, and the four menu buttons."""
    menu = [
        # Icon and label are in one box, so on hover they grow together and stay in the centre
        _goto_button(name, name.capitalize(), html.Span(className="menu-inside", children=[
            menu_icon(name), html.Span(name.capitalize(), className="menu-label")]), "menu-button")
        for name in SECTIONS[1:]
    ]
    return html.Header(className="top-bar glass", children=[
        html.Div(className="brand", children=[
            _goto_button("intro", "53L1M, back to the intro", "53L1M", "wordmark"),
            # Appears when the pointer or the keyboard is on the wordmark area
            html.Button(sidebar_icon(), id="sidebar-toggle", className="icon-button", type="button",
                        title="Countries", **{"aria-label": "Open or close the country list"}),
        ]),
        html.Nav(menu, className="menu", **{"aria-label": "Sections"}),
    ])


def section(name, children):
    """One full-screen section. Its id is the name that the menu buttons point to."""
    return html.Section(children, id=name, className="section")
