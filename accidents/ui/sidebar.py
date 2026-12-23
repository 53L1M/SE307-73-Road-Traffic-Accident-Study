"""The sidebar with the four countries. Choosing one makes it glow on the map; it does not open its data.

When the sidebar is closed and only the flags show, a speech bubble next to a flag gives the main numbers.
"""

import dash_svg as svg
from dash import html

from accidents import analysis, config

# Turkey comes first here; charts and the comparison keep the order of config.COUNTRIES
SIDEBAR_ORDER = ["Turkey", "UK", "France", "USA"]

# Size of the small yearly line in the bubble, in pixels
LINE_WIDTH = 150
LINE_HEIGHT = 28


def flag_url(country):
    """Address of a country's flag picture. The four flags were drawn for this project in a simple form."""
    return f"/assets/flags/{country.lower()}.svg"


def short_name(country):
    """The country name without the explanation in brackets, for places with little space."""
    return config.DISPLAY_NAMES[country].split(" (")[0]


def sidebar_rows(data, turkey):
    """What the sidebar and its bubbles show for each country, taken from its latest year."""
    rows = []
    for country in SIDEBAR_ORDER:
        years = analysis.available_years(country, data, turkey)
        year = max(years) if years else None
        table = turkey if country == "Turkey" else data.get(country)
        rows.append({
            "country": country,
            "year": year,
            "count": analysis.accident_count(country, data, turkey, year),
            # The US file is a random sample, so its count is not the real total
            "sample": country == "USA",
            "available": bool(years),
            "busiest_month": analysis.busiest_month(country, table, year) if years else None,
            "yearly": [(y, analysis.accident_count(country, data, turkey, y)) for y in years],
        })
    return rows


def _dot(country):
    """A small round dot in the country's colour."""
    return html.Span(className="dot", style={"background": config.COLOURS[country]})


def _row_button(row):
    """One country in the sidebar: flag, name, year, and the accident count with a dot in the country's colour."""
    country = row["country"]
    name = short_name(country)
    if row["available"]:
        details = f"{row['year']}, sample" if row["sample"] else str(row["year"])
        count = [_dot(country), f"{row['count']:,}"]
        spoken = f"{name}, {row['count']:,} accidents, {details}"
    else:
        details, count, spoken = "No data built", [], f"{name}, no data built"
    # aria-disabled instead of disabled: the Tab key can still reach the button and show its bubble.
    # app.js reads data-choose when the button is clicked, and ignores buttons with aria-disabled
    return html.Button(className="country-row", type="button", **{
        "data-choose": country, "aria-label": spoken,
        "aria-disabled": "false" if row["available"] else "true",
    }, children=[
        html.Img(src=flag_url(country), alt="", className="flag"),
        html.Span(className="row-text", children=[
            html.Span(name, className="item"),
            html.Span(details, className="muted small"),
        ]),
        html.Span(count, className="row-count"),
    ])


def line_points(yearly):
    """Turn (year, count) pairs into the (x, y) points of the small line."""
    highest = max(count for _, count in yearly)
    # The space between two years; max() avoids dividing by zero when there is only one year
    step = LINE_WIDTH / max(len(yearly) - 1, 1)
    # In SVG, y = 0 is the top edge. The line starts at zero accidents, so small changes stay small
    return [(index * step, LINE_HEIGHT - count / highest * LINE_HEIGHT)
            for index, (_, count) in enumerate(yearly)]


def _yearly_line(row):
    """The small line of yearly counts, with the first and last year written under it."""
    colour = config.COLOURS[row["country"]]
    points = line_points(row["yearly"])
    if len(points) == 1:
        # One year makes no line, so draw a dot
        shape = svg.Circle(cx=points[0][0], cy=points[0][1], r=3, fill=colour)
    else:
        shape = svg.Polyline(points=" ".join(f"{x:.1f},{y:.1f}" for x, y in points),
                             fill="none", stroke=colour, strokeWidth=2)
    first, last = row["yearly"][0][0], row["yearly"][-1][0]
    return html.Div(className="bubble-line", children=[
        svg.Svg([shape], width=LINE_WIDTH, height=LINE_HEIGHT, viewBox=f"0 0 {LINE_WIDTH} {LINE_HEIGHT}"),
        html.Div(className="bubble-years muted", children=[
            html.Span(str(first)),
            # The US sample changed over the years, so its line is not a real trend
            html.Span("sample") if row["sample"] else None,
            html.Span(str(last)),
        ]),
    ])


def bubble(row, position):
    """The speech bubble next to one flag; position is the row's place in the list, starting at 0."""
    country = row["country"]
    content = [html.Div(short_name(country), className="item")]
    if row["available"]:
        details = f"{row['year']}, sample" if row["sample"] else str(row["year"])
        content += [
            html.Div([_dot(country), f"{row['count']:,} ", html.Span(f"accidents in {details}", className="muted")]),
            html.Div([html.Span("Busiest month: ", className="muted"), row["busiest_month"]]),
            _yearly_line(row),
        ]
    else:
        content.append(html.Div("No data built", className="muted"))
    # --row is used in style.css to place the bubble beside its flag.
    # aria-hidden: screen readers get the same facts from the button's own text name
    return html.Div(content, id=f"bubble-{country}", className="bubble",
                    style={"--row": position}, **{"aria-hidden": "true"})


def sidebar(rows):
    """The sidebar, and next to it the bubbles. The sidebar cuts off what is wider than itself, so they are outside it."""
    return [
        html.Aside(id="sidebar", className="glass", **{"aria-label": "Countries"}, children=[
            html.H2("Countries", className="sidebar-title"),
            *[_row_button(row) for row in rows],
        ]),
        html.Div([bubble(row, position) for position, row in enumerate(rows)]),
    ]
