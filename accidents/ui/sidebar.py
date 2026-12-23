"""The sidebar with the four countries. Choosing one makes it glow on the map; it does not open its data."""

from dash import html

from accidents import analysis, config


def flag_url(country):
    """Address of a country's flag picture. The four flags were drawn for this project in a simple form."""
    return f"/assets/flags/{country.lower()}.svg"


def short_name(country):
    """The country name without the explanation in brackets, for places with little space."""
    return config.DISPLAY_NAMES[country].split(" (")[0]


def sidebar_rows(data, turkey):
    """What the sidebar shows for each country: its latest year and the number of accidents in that year."""
    rows = []
    for country in config.COUNTRIES:
        years = analysis.available_years(country, data, turkey)
        year = max(years) if years else None
        rows.append({
            "country": country,
            "year": year,
            "count": analysis.accident_count(country, data, turkey, year),
            # The US file is a random sample, so its count is not the real total
            "sample": country == "USA",
            "available": bool(years),
        })
    return rows


def _row_button(row):
    """One country in the sidebar: flag, name, year, and the accident count with a dot in the country's colour."""
    country = row["country"]
    if row["available"]:
        details = f"{row['year']}, sample" if row["sample"] else str(row["year"])
        count = [html.Span(className="dot", style={"background": config.COLOURS[country]}), f"{row['count']:,}"]
    else:
        details, count = "No data built", []
    # app.js reads data-choose when the button is clicked. The tooltip helps when only the flag is visible
    return html.Button(className="country-row", type="button", disabled=not row["available"],
                       title=short_name(country), **{"data-choose": country}, children=[
        html.Img(src=flag_url(country), alt="", className="flag"),
        html.Span(className="row-text", children=[
            html.Span(short_name(country), className="item"),
            html.Span(details, className="muted small"),
        ]),
        html.Span(count, className="row-count"),
    ])


def sidebar(rows):
    """The whole sidebar. When it is closed, CSS leaves only the column of flags visible."""
    return html.Aside(id="sidebar", className="glass", **{"aria-label": "Countries"}, children=[
        html.H2("Countries", className="sidebar-title"),
        *[_row_button(row) for row in rows],
    ])
