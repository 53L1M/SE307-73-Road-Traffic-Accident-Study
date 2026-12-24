"""The Dash app. Start it with: python app.py, then open the printed address in a browser.

This file puts the page together. The parts of the page are in accidents/ui, the charts in accidents/charts.py.
"""

import dash
from dash import ClientsideFunction, Input, Output, State, html

from accidents import config
from accidents.io import load_all
from accidents.sources.turkey import load_turkey
from accidents.ui import panel, shell, sidebar

# Address of the app; 127.0.0.1 means that only this computer can open it
HOST = "127.0.0.1"
PORT = 8050

# The Inter font in the three weights the design uses. Offline, the browser uses its own sans-serif font
FONT_URL = "https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap"


def _heading(title, text):
    """The heading of a section and one line of supporting text."""
    return [html.H2(title), html.P(text, className="muted")]


def _add_panel_callbacks(app, data, turkey):
    """Connect the country panel to the data. A callback runs again when one of its Inputs changes."""

    # 1. A country was opened: set up its year selector. Keep the chosen year if the country has it
    @app.callback(
        Output("panel-year", "options"), Output("panel-year", "value"),
        Input("country", "data"), State("panel-year", "value"),
        prevent_initial_call=True)
    def update_years(country, year):
        """The years of the opened country, and the one that is selected."""
        return (panel.year_options(country, data, turkey),
                panel.pick_year(country, year or config.LATEST_YEAR, data, turkey))

    # 2. Then fill the header and the summary
    @app.callback(
        Output("panel-name", "children"), Output("panel-flag", "src"),
        Output("panel-year-text", "children"), Output("panel-note", "children"),
        Output("panel-summary", "children"),
        Input("country", "data"), Input("panel-year", "value"),
        prevent_initial_call=True)
    def update_summary(country, year):
        """The name, flag, selected year, note about missing years, and the summary."""
        if country not in config.COUNTRIES:
            return "", "", "", "", []
        return (config.DISPLAY_NAMES[country], sidebar.flag_url(country), panel.selected_year(year),
                panel.years_note(country, data, turkey), panel.panel_summary(country, year, data, turkey))

    # 3. The charts are made when the panel is fully open, one callback for each part.
    # The accident map in "Where" is large, so it waits until someone scrolls near it
    for tab in panel.TABS:
        trigger = "show-map" if tab == "Where" else "show-charts"

        # tab=tab gives each function its own tab; otherwise all of them would use the last one of the loop
        @app.callback(
            Output(f"{panel.part_id(tab)}-charts", "children"),
            Input(trigger, "data"), Input("country", "data"), Input("panel-year", "value"),
            prevent_initial_call=True)
        def update_part(wanted, country, year, tab=tab):
            """The charts of one part."""
            return panel.panel_part(wanted, country, year, tab, data, turkey)

    # 4. Runs in the browser, in assets/app.js: remembers which country is under the pointer
    app.clientside_callback(ClientsideFunction("ui", "hoverCountry"), Input("world-map", "hoverData"))


def create_app(data, turkey, models=None):
    """Build the app from the country tables, the Turkey table (or None) and the saved models (or None)."""
    app = dash.Dash(__name__, title="Road Traffic Accident Study", update_title=None,
                    # Dash loads every CSS and JS file in this folder by itself
                    assets_folder=str(config.ROOT / "assets"), external_stylesheets=[FONT_URL])
    app.layout = html.Div([
        shell.top_bar(),
        *sidebar.sidebar(sidebar.sidebar_rows(data, turkey)),
        panel.map_bubble(),
        html.Main([
            shell.section("intro", [
                html.H1("Road Traffic Accident Study"),
                html.P("United Kingdom, France, United States and Türkiye", className="muted"),
            ]),
            shell.section("map", panel.map_section(data, turkey)),
            shell.section("compare", _heading("Compare", "The countries side by side.")),
            shell.section("predict", _heading("Predict", "The chance that an accident is severe.")),
            shell.section("about", _heading("About", "Where the data comes from and what it covers.")),
        ]),
    ])
    _add_panel_callbacks(app, data, turkey)
    return app


def main():
    """Load the data and start the app."""
    print("Loading data...")
    turkey = load_turkey()
    app = create_app(load_all(), None if turkey.empty else turkey)
    print(f"Open http://{HOST}:{PORT} in your browser. Press Ctrl+C here to stop the app.")
    app.run(host=HOST, port=PORT, debug=False)


if __name__ == "__main__":
    main()
