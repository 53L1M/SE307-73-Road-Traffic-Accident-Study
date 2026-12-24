"""The Map section: the world map, and the country panel that opens over it.

Half open, the panel shows a short summary. Fully open, it is one scrolling page: the summary at the top,
and below it four parts with all charts.
"""

from dash import dcc, html

from accidents import analysis, charts, config
from accidents.ui.sidebar import short_name

# The four parts of the open panel, in page order. Each also has a button that scrolls to it
TABS = ["Time", "Conditions", "Severity", "Where"]

# The dimensions each part shows. Turkey has a day/night table but no hours, so its Time part is different
TIME_DIMENSIONS = ["hour", "weekday", "month"]
TURKEY_TIME_DIMENSIONS = ["weekday", "month", "daytime", "hour"]
CONDITION_DIMENSIONS = ["weather", "light", "road_surface"]

# One plain sentence above each chart that says what it shows
SHARE_SENTENCES = {
    "hour": "When in the day accidents happen. 17 means from 17:00 to 17:59.",
    "weekday": "Which days of the week have the most accidents.",
    "month": "How accidents are spread over the year.",
    "daytime": "How many accidents happen by day, at twilight and at night.",
    "weather": "The weather at the time of the accident. Most accidents happen in clear weather, "
               "because the weather is clear most of the time.",
    "light": "Whether it was light or dark, and whether a dark road had street lights.",
    "road_surface": "Whether the road was dry, wet or icy.",
}
SEVERE_SENTENCES = {
    "weather": "Of the accidents in each kind of weather, how many were fatal or serious.",
    "light": "Of the accidents in each light condition, how many were fatal or serious.",
    "road_surface": "Of the accidents on each road surface, how many were fatal or serious.",
}

# Words used in notes such as "Turkey: no hourly data"
NOTE_WORDS = {"hour": "hourly", "weekday": "weekday", "month": "monthly", "daytime": "day/night",
              "weather": "weather", "light": "light", "road_surface": "road surface"}

# What the yearly counts of each country stand for
TREND_NOTES = {
    "UK": "Reported injury accidents in Great Britain, without Northern Ireland",
    "France": "Reported injury accidents",
    "USA": "A sample whose sources changed over the years, so this is not a real trend",
    "Turkey": "Accidents with death or injury (TÜİK)",
}

# Dash graph settings: no toolbar, and the mouse wheel never zooms
GRAPH_CONFIG = {"displayModeBar": False, "scrollZoom": False}
# The accident map gets only the + and - buttons
DENSITY_CONFIG = {"displayModeBar": True, "displaylogo": False, "scrollZoom": False,
                  "modeBarButtons": [["zoomInMap", "zoomOutMap"]]}


def year_options(country, data, turkey):
    """All project years for the year selector; years without data for this country are switched off."""
    available = analysis.available_years(country, data, turkey)
    return [{"label": str(year), "value": year, "disabled": year not in available} for year in config.YEARS]


def pick_year(country, wanted, data, turkey):
    """The wanted year if the country has it, otherwise its latest year; None if it has no data at all."""
    available = analysis.available_years(country, data, turkey)
    if not available:
        return None
    return wanted if wanted in available else max(available)


def years_note(country, data, turkey):
    """A line that explains switched-off years, e.g. 'USA data covers 2019-2022'; empty if all years are there."""
    available = analysis.available_years(country, data, turkey)
    if not available or available == config.YEARS:
        return ""
    return f"{country} data covers {min(available)}-{max(available)}"


def chart_card(sentence, fig, height=340, graph_config=GRAPH_CONFIG):
    """A chart in a box with its heading and one sentence as normal page text above it."""
    # The figure's own title would be cut off in a narrow box; page text goes on to the next line instead.
    # The country name before ': ' is left out, because the panel already shows it
    title = fig.layout.title.text.split(": ")[-1]
    subtitle = fig.layout.title.subtitle.text
    fig.update_layout(title=None, height=fig.layout.height or height,
                      margin={"l": 56, "r": 16, "t": 24, "b": 48})
    return html.Div(className="card", children=[
        html.H3(title[0].upper() + title[1:]),
        html.P(sentence, className="muted"),
        dcc.Graph(figure=fig, config=graph_config, responsive=True, style={"height": f"{fig.layout.height}px"}),
        html.P(subtitle, className="muted small") if subtitle else None,
    ])


def _note(text):
    """A box with a short message in the place of a missing chart."""
    return html.Div(html.P(text, className="muted"), className="card note")


def _country_table(country, data, turkey):
    """The table of one country, or None if the country is unknown or was not built."""
    if not analysis.available_years(country, data, turkey):
        return None
    return turkey if country == "Turkey" else data[country]


def _share_cards(country, table, year, dimensions):
    """One share chart per dimension, or a note where the country has no such data."""
    cards = []
    for dimension in dimensions:
        if country == "Turkey":
            share = analysis.turkey_share(table, dimension, year)
        else:
            share = analysis.share_by(analysis.filter_year(table, year), dimension)
        if share is None:
            cards.append(_note(f"{country}: no {NOTE_WORDS[dimension]} data"))
            continue
        sentence = SHARE_SENTENCES[dimension]
        if country == "USA" and dimension == "month":
            sentence += " The US data has gaps, so a low month can be missing data and not fewer accidents."
        cards.append(chart_card(sentence, charts.share_chart(share, dimension, country)))
    return cards


def _severity_cards(country, table, year):
    """The Severity part: injury severity for the UK and France, traffic impact for the USA, a note for Turkey."""
    if country == "Turkey":
        return [_note("Turkey: no severity data for single accidents")]
    rows = analysis.filter_year(table, year)
    if country == "USA":
        return [chart_card("This is about traffic. The US data does not say how badly people were hurt.",
                           charts.us_impact_chart(analysis.us_impact_distribution(rows)))]
    cards = [chart_card("Every accident counts as its worst injury.",
                        charts.severity_mix_chart(analysis.severity_mix(rows), country))]
    for dimension in CONDITION_DIMENSIONS:
        rates = analysis.severe_rate_by(rows, dimension)
        cards.append(chart_card(SEVERE_SENTENCES[dimension], charts.severe_rate_chart(rates, dimension, country)))
    return cards


def _where_cards(country, table, year):
    """The Where part: a density map, or for Turkey a ranking of its 81 provinces."""
    rows = analysis.filter_year(table, year)
    if country == "Turkey":
        return [chart_card("Each province's share of all accidents. Large cities also have the most people and traffic.",
                           charts.turkey_province_chart(rows))]
    return [chart_card("Brighter places had more accidents. That does not make them more dangerous: "
                       "cities also have more traffic.",
                       charts.density_map(rows, country), height=520, graph_config=DENSITY_CONFIG)]


def panel_summary(country, year, data, turkey):
    """The top of the panel: up to three large figures, and the yearly trend with the selected year marked."""
    table = _country_table(country, data, turkey)
    if table is None:
        return []
    figures = [html.Div(className="figure", children=[
        html.Div(figure["value"], className="figure-value"),
        html.Div(figure["label"], className="muted"),
    ]) for figure in analysis.headline_figures(country, table, year)]
    # The trend always shows all years; the selected one is highlighted
    counts = analysis.turkey_yearly(table) if country == "Turkey" else analysis.yearly_counts(table)
    trend = charts.trend_chart(counts, country, selected=year)
    # The figures stand to the left of the trend, so both fit into the half-open panel
    return [html.Div(className="summary", children=[
        html.Div(figures, className="figures"),
        chart_card(TREND_NOTES[country], trend, height=190),
    ])]


def panel_tab(country, year, tab, data, turkey):
    """The charts of one part of the open panel."""
    table = _country_table(country, data, turkey)
    if table is None:
        return []
    if tab == "Time":
        dimensions = TURKEY_TIME_DIMENSIONS if country == "Turkey" else TIME_DIMENSIONS
        return _share_cards(country, table, year, dimensions)
    if tab == "Conditions":
        return _share_cards(country, table, year, CONDITION_DIMENSIONS)
    if tab == "Severity":
        return _severity_cards(country, table, year)
    return _where_cards(country, table, year)


def panel_part(wanted, country, year, tab, data, turkey):
    """The charts of one part, or nothing as long as app.js has not asked for them."""
    return panel_tab(country, year, tab, data, turkey) if wanted else []


def part_id(tab):
    """The id of a part on the page, e.g. 'Time' -> 'part-time'."""
    return f"part-{tab.lower()}"


def selected_year(year):
    """The selected year as a short text beside the country name, for when the year buttons are away."""
    return f"· {year}" if year else ""


def country_panel():
    """The empty panel. app.py fills it when a country is opened; app.js opens, closes and scrolls it."""
    part_buttons = [html.Button(tab, type="button", **{"data-part": part_id(tab)}) for tab in TABS]
    parts = [html.Section(id=part_id(tab), children=[
        html.H3(tab, className="part-title"),
        html.Div(id=f"{part_id(tab)}-charts", className="cards"),
    ]) for tab in TABS]
    return html.Div(id="panel", className="glass", tabIndex="-1", role="region",
                    **{"aria-label": "Country data"}, children=[
        html.Button(id="panel-handle", type="button", title="Show more or less",
                    **{"aria-label": "Show more or less"}),
        html.Div(className="panel-header", children=[
            html.Img(id="panel-flag", className="flag", alt="", src=""),
            html.Div(className="panel-title", children=[
                html.H2(id="panel-name"),
                # Visible only while the year buttons are away
                html.Span(id="panel-year-text", className="muted small"),
            ]),
            dcc.RadioItems(id="panel-year", className="choices", options=[], value=None),
            html.Span(id="panel-note", className="muted small"),
            html.Button("✕", id="panel-close", className="icon-button", type="button",
                        title="Close", **{"aria-label": "Close"}),
        ]),
        # The buttons are outside the scrolling box, so they always stay visible
        html.Nav(part_buttons, id="panel-parts-menu", className="choices", **{"aria-label": "Parts"}),
        html.Div(id="panel-scroll", children=[
            html.Div(id="panel-summary"),
            html.Div(parts, id="panel-parts"),
        ]),
    ])


def map_bubble():
    """The speech bubble that follows the pointer on the map.

    It holds all four names; app.js shows the one of the country under the pointer.
    aria-hidden: screen readers use the "Open ..." buttons of the map instead.
    """
    names = [html.Div(short_name(country), className="item", **{"data-name": country})
             for country in config.COUNTRIES]
    return html.Div([*names, html.Div("Click to explore", className="muted")],
                    id="map-bubble", className="bubble map-bubble", **{"aria-hidden": "true"})


def map_section(data, turkey):
    """Everything in the Map section: the world map, its zoom buttons and the country panel."""
    built = [country for country in config.COUNTRIES if analysis.available_years(country, data, turkey)]
    # The map itself only works with a mouse. These buttons appear when the Tab key reaches them
    keyboard_buttons = [html.Button(f"Open {short_name(country)}", className="keyboard-only", type="button",
                                    **{"data-open": country}) for country in built]
    zoom_buttons = [html.Button(sign, className="icon-button", type="button", title=name,
                                **{"data-zoom": factor, "aria-label": name})
                    for sign, name, factor in [("+", "Zoom in", "1.5"), ("−", "Zoom out", "0.667")]]
    return [
        html.H2("Map", className="screen-reader-only"),
        dcc.Graph(id="world-map", figure=charts.world_map(built), config=GRAPH_CONFIG, responsive=True,
                  # Without this, the last country would stay "under the pointer" when the pointer is on the sea
                  clear_on_unhover=True),
        html.Div(keyboard_buttons, className="map-keyboard"),
        html.Div(zoom_buttons, className="map-zoom glass"),
        # The key of the country whose data is shown, written by app.js
        dcc.Store(id="country"),
        # Written by app.js when the charts, and later the accident map, are needed
        dcc.Store(id="show-charts", data=False),
        dcc.Store(id="show-map", data=False),
        country_panel(),
    ]
