"""The Dash app. Start it with: python app.py, then open the printed address in a browser.

This file puts the page together. The parts of the page are in accidents/ui, the charts in accidents/charts.py.
"""

import dash
from dash import html

from accidents import config
from accidents.io import load_all
from accidents.sources.turkey import load_turkey
from accidents.ui import shell

# Address of the app; 127.0.0.1 means that only this computer can open it
HOST = "127.0.0.1"
PORT = 8050

# The Inter font in the three weights the design uses. Offline, the browser uses its own sans-serif font
FONT_URL = "https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap"


def _heading(title, text):
    """The heading of a section and one line of supporting text."""
    return [html.H2(title), html.P(text, className="muted")]


def create_app(data, turkey, models=None):
    """Build the app from the country tables, the Turkey table (or None) and the saved models (or None)."""
    app = dash.Dash(__name__, title="Road Traffic Accident Study", update_title=None,
                    # Dash loads every CSS and JS file in this folder by itself
                    assets_folder=str(config.ROOT / "assets"), external_stylesheets=[FONT_URL])
    app.layout = html.Div([
        shell.top_bar(),
        html.Main([
            shell.section("intro", [
                html.H1("Road Traffic Accident Study"),
                html.P("United Kingdom, France, United States and Türkiye", className="muted"),
            ]),
            shell.section("map", _heading("Map", "Road accidents in four countries.")),
            shell.section("compare", _heading("Compare", "The countries side by side.")),
            shell.section("predict", _heading("Predict", "The chance that an accident is severe.")),
            shell.section("about", _heading("About", "Where the data comes from and what it covers.")),
        ]),
    ])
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
