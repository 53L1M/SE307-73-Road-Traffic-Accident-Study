"""Chart functions: each one turns a result table from analysis.py into a Plotly figure.

They never read files. When there is no data they return an empty figure whose title says so,
so the app always has something to show. save_png() saves a figure as an image for the README.
"""

import warnings

import numpy as np
import plotly.graph_objects as go
import pycountry

from accidents import config, schema
from accidents.analysis import DAYTIME_ORDER

# Readable names of the dimensions, used in titles and under the x axis
DIMENSION_NAMES = {
    "hour": "hour of day", "weekday": "day of the week", "month": "month",
    "daytime": "time of day", "weather": "weather", "light": "light condition",
    "road_surface": "road surface",
}

WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Category names that need more than a capital letter to be clear
CATEGORY_NAMES = {
    "dark_lit": "Dark, lit road", "dark_unlit": "Dark, unlit road",
    "dark_unknown": "Dark, lighting unknown", "snow_ice": "Snow or ice",
}

# Map view of each country: centre latitude, centre longitude and zoom level
MAP_VIEWS = {"UK": (54.7, -3.2, 3.9), "France": (46.6, 2.4, 4.1), "USA": (38.5, -96.5, 2.8)}

# Strongest colour of the density map = number of dots / this value. A bigger value gives a brighter map (chosen by trying)
DENSITY_DIVISOR = 1000

# World map greys: a project country without data for the year, and all other countries
GREY = "#6B7178"
DARK_GREY = "#2B3036"

# Text shown when the pointer is on a country that needs an explanation
MAP_NOTES = {"UK": "Great Britain only (STATS19 excludes Northern Ireland)"}

# Up to this many bars, the value is written on each bar; more would overlap
MAX_LABELLED_BARS = 12


def _label(dimension, category):
    """Text shown for one category, e.g. weekday 0 -> 'Mon' and 'snow_ice' -> 'Snow or ice'."""
    if dimension == "hour":
        return f"{int(category):02d}"
    if dimension == "weekday":
        return WEEKDAY_NAMES[int(category)]
    if dimension == "month":
        # Months start at 1, list positions start at 0
        return MONTH_NAMES[int(category) - 1]
    return CATEGORY_NAMES.get(category, str(category).capitalize())


def _all_categories(dimension):
    """Every possible category of a dimension in natural order."""
    number_ranges = {"hour": range(24), "weekday": range(7), "month": range(1, 13)}
    if dimension in number_ranges:
        return list(number_ranges[dimension])
    if dimension == "daytime":
        return DAYTIME_ORDER
    return schema.CATEGORIES[dimension]


def apply_theme(fig):
    """Give a figure the app's dark colours and font. Every public chart function returns its figure through this."""
    fig.update_layout(
        # A solid background, so a saved PNG is also readable on GitHub's white page
        paper_bgcolor=config.THEME["surface"], plot_bgcolor=config.THEME["surface"],
        font={"color": config.THEME["text"], "family": "Inter, system-ui, sans-serif"},
        title_subtitle_font_color=config.THEME["text_muted"],
        hoverlabel={"bgcolor": config.THEME["hover"], "font_color": config.THEME["text"]},
    )
    # Quiet grid lines, so the data stands out
    fig.update_xaxes(gridcolor=config.THEME["hover"], zerolinecolor=config.THEME["hover"])
    fig.update_yaxes(gridcolor=config.THEME["hover"], zerolinecolor=config.THEME["hover"])
    return fig


def _finish(fig, title, subtitle=""):
    """Last step of a chart: its title, a smaller line under it if there is one, and the dark theme."""
    fig.update_layout(title={"text": title, "subtitle": {"text": subtitle}})
    return apply_theme(fig)


def _empty_figure(title, subtitle=""):
    """A figure without any data or axes: only a title that explains why it is empty."""
    fig = go.Figure()
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _finish(fig, title, subtitle)


def _percent_bars(table, dimension, value_column, count_column, count_name, country):
    """Vertical bars of a percentage per category; the hover text also gives the number of accidents."""
    show_values = len(table) <= MAX_LABELLED_BARS
    fig = go.Figure(go.Bar(
        x=[_label(dimension, category) for category in table["category"]],
        y=table[value_column],
        customdata=table[count_column],
        marker_color=config.COLOURS[country],
        # .1f = one digit after the decimal point
        texttemplate="%{y:.1f}%" if show_values else None,
        textposition="outside" if show_values else None,
        cliponaxis=False,
        hovertemplate="%{x}: %{y:.1f}%<br>" + count_name + ": %{customdata:,}<extra></extra>",
    ))
    # type="category" keeps labels such as '09' as text; Plotly would read them as numbers
    fig.update_xaxes(title=DIMENSION_NAMES[dimension].capitalize(), type="category", showgrid=False)
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    return fig


def share_chart(share, dimension, country):
    """Bars with the share of accidents in each category, from analysis.share_by() or turkey_share()."""
    title = f"{config.DISPLAY_NAMES[country]}: accidents by {DIMENSION_NAMES[dimension]}"
    if share is None:
        return _empty_figure(f"{title} (data not available)")
    fig = _percent_bars(share, dimension, "share_pct", "count", "Accidents", country)
    fig.update_yaxes(title="% of accidents")
    return _finish(fig, title)


def severe_rate_chart(rates, dimension, country):
    """Bars with the percentage of severe accidents in each category, from analysis.severe_rate_by()."""
    title = f"{config.DISPLAY_NAMES[country]}: severe accidents by {DIMENSION_NAMES[dimension]}"
    if rates is None:
        return _empty_figure(f"{title} (data not available)")
    # The hover text shows how many accidents the rate is based on: a rate from few accidents is less certain
    fig = _percent_bars(rates, dimension, "severe_pct", "accidents", "Based on accidents", country)
    fig.update_yaxes(title="% fatal or serious")
    return _finish(fig, title)


def severity_mix_chart(mix, country):
    """One horizontal bar split into fatal, serious and slight accidents, from analysis.severity_mix()."""
    title = f"{config.DISPLAY_NAMES[country]}: how severe the accidents are"
    if mix is None:
        return _empty_figure(f"{title} (data not available)")
    fig = go.Figure()
    # index=False: each row is (severity, count, share_pct)
    for severity, count, share in mix.itertuples(index=False):
        fig.add_trace(go.Bar(
            # The name with its percentage appears in the legend, so the colour strength is not the only sign
            name=f"{severity.capitalize()} {share:.1f}%",
            x=[share], y=[""], orientation="h", customdata=[count],
            # The opacity is set for the whole trace, so the legend shows the weaker colours too
            opacity=config.SEVERITY_STRENGTH[severity],
            # A thin dark line separates the parts
            marker={"color": config.COLOURS[country], "line": {"color": config.THEME["surface"], "width": 2}},
            hovertemplate="%{x:.1f}%<br>Accidents: %{customdata:,}",
        ))
    fig.update_xaxes(title="% of accidents", ticksuffix="%", range=[0, 100])
    # traceorder="normal" keeps the legend in the order fatal, serious, slight
    fig.update_layout(barmode="stack", height=230, showlegend=True,
                      legend={"orientation": "h", "y": 1.35, "traceorder": "normal"})
    return _finish(fig, title)


def us_impact_chart(dist):
    """Bars with the share of each US traffic-impact level, from analysis.us_impact_distribution()."""
    title = f"{config.DISPLAY_NAMES['USA']}: traffic impact (not injury)"
    if dist is None:
        return _empty_figure(f"{title}: data not available")
    # The data only numbers the levels, so explain the two ends of the scale
    names = {1: "1 (least)", 2: "2", 3: "3", 4: "4 (most)"}
    fig = go.Figure(go.Bar(
        x=[names[level] for level in dist["level"]],
        y=dist["share_pct"],
        customdata=dist["count"],
        marker_color=config.COLOURS["USA"],
        texttemplate="%{y:.1f}%",
        textposition="outside",
        cliponaxis=False,
        hovertemplate="Level %{x}: %{y:.1f}%<br>Accidents: %{customdata:,}<extra></extra>",
    ))
    fig.update_xaxes(title="Impact level", type="category", showgrid=False)
    fig.update_yaxes(title="% of accidents", ticksuffix="%", rangemode="tozero")
    return _finish(fig, title, "How much the accident delayed traffic, not how badly people were hurt")


def density_map(df, country, max_points=50_000):
    """Map of where accidents happen most. Large tables are sampled so the browser stays fast."""
    title = f"{config.DISPLAY_NAMES[country]}: where accidents happen"
    places = df[["lat", "lon"]].dropna()
    if places.empty:
        return _empty_figure(f"{title} (locations not available)")

    subtitle = f"{len(places):,} accidents"
    if len(places) > max_points:
        subtitle = f"Random sample of {max_points:,} from {len(places):,} accidents"
        # A fixed seed draws the same sample every time
        places = places.sample(max_points, random_state=config.SEED)

    lat, lon, zoom = MAP_VIEWS[country]
    fig = go.Figure(go.Densitymap(
        lat=places["lat"], lon=places["lon"],
        # Each accident is a small blurred dot of weight 1; overlapping dots add up to a stronger colour.
        # zmax grows with the number of dots, otherwise a large table would fill the map with one colour
        z=[1] * len(places), zmin=0, zmax=max(1, len(places) / DENSITY_DIVISOR),
        radius=4, colorscale="Inferno", showscale=False, hoverinfo="skip",
    ))
    fig.update_layout(map={"style": "carto-darkmatter", "center": {"lat": lat, "lon": lon}, "zoom": zoom},
                      margin={"l": 0, "r": 0, "b": 0})
    return _finish(fig, title, subtitle)


def turkey_province_chart(turkey):
    """Horizontal bars of each Turkish province's share, largest at the top, for the latest year in the table."""
    rows = turkey[turkey["dimension"] == "province"]
    if rows.empty:
        return _empty_figure("Türkiye: accidents by province (data not available)")
    year = int(rows["year"].max())
    # Plotly draws the first bar at the bottom, so sort from small to large
    rows = rows[rows["year"] == year].sort_values("share_pct")
    fig = go.Figure(go.Bar(
        x=rows["share_pct"], y=rows["category"], orientation="h",
        customdata=rows["count"],
        marker_color=config.COLOURS["Turkey"],
        hovertemplate="%{y}: %{x:.2f}%<br>Accidents: %{customdata:,.0f}<extra></extra>",
    ))
    fig.update_xaxes(title="% of accidents", ticksuffix="%", side="top")
    # dtick=1 writes every province name; the height grows with the number of provinces
    fig.update_yaxes(dtick=1)
    fig.update_layout(height=160 + 18 * len(rows), margin={"t": 120})
    return _finish(fig, f"Türkiye: accidents by province, {year}")


def _map_trace(codes, names, texts, keys, colour, trace_name=None):
    """One group of countries on the world map, all in the same colour."""
    return go.Choropleth(
        locations=codes, z=[1] * len(codes), name=trace_name,
        # Both ends of the colour scale are the same, so every country in the group gets this colour
        colorscale=[[0, colour], [1, colour]], showscale=False,
        marker_line_color=config.THEME["page"], marker_line_width=0.5,
        hovertext=names, text=texts,
        # The key is sent to the app when the country is clicked; None means "not clickable"
        customdata=np.array([[key] for key in keys], dtype=object),
        hovertemplate="%{hovertext}<br>%{text}<extra></extra>",
    )


def world_map(available, year=None):
    """World map with the countries in 'available' in their own colour and all others in grey."""
    fig = go.Figure()

    # 1. Every country that is not part of the project
    project_codes = set(config.COUNTRIES.values())
    # Antarctica (ATA) has no accident data and would take a lot of space
    left_out = project_codes | {"ATA"}
    others = [c for c in pycountry.countries if c.alpha_3 not in left_out]
    fig.add_trace(_map_trace([c.alpha_3 for c in others], [c.name for c in others],
                             ["No data"] * len(others), [None] * len(others), DARK_GREY))
    # Nothing to see there, so no hover text; the app also uses this to know that no country is under the pointer
    fig.update_traces(hoverinfo="skip", hovertemplate=None)

    # 2. The four project countries: coloured and clickable, or grey with the reason
    for country, code in config.COUNTRIES.items():
        name = config.DISPLAY_NAMES[country]
        if country in available:
            text = MAP_NOTES.get(country, "Click to explore")
            trace = _map_trace([code], [name], [text], [country], config.COLOURS[country], country)
        else:
            reason = "No data" if year is None else f"No data for {year}"
            trace = _map_trace([code], [name], [reason], [None], GREY, country)
        fig.add_trace(trace)

    fig.update_geos(projection_type="natural earth", showframe=False, showcoastlines=False, showlakes=False,
                    # Plotly's own land would bring Antarctica back
                    showland=False, bgcolor="rgba(0,0,0,0)",
                    # Plotly cuts the zoomed map at this range, so use all of it; the centre is a little to the north
                    lataxis_range=[-90, 90], center={"lon": 0, "lat": 12})
    fig.update_layout(margin={"l": 0, "r": 0, "t": 0, "b": 0})
    # The map lies directly on the page, so it has no background of its own (0 = fully transparent)
    return apply_theme(fig).update_layout(paper_bgcolor="rgba(0,0,0,0)")


def _faded(hex_colour, strength):
    """The same colour, partly transparent: strength 0 is invisible, 1 is solid."""
    # '#RRGGBB' -> three numbers from 0 to 255
    red, green, blue = [int(hex_colour[i:i + 2], 16) for i in (1, 3, 5)]
    return f"rgba({red},{green},{blue},{strength})"


def trend_chart(counts, country, note="", selected=None):
    """Line of accidents per year with the COVID-19 years shaded, from analysis.yearly_counts() or turkey_yearly().

    The year 'selected' is drawn as a larger point with its number of accidents above it.
    """
    title = f"{config.DISPLAY_NAMES[country]}: accidents per year"
    if counts is None or counts.empty:
        return _empty_figure(f"{title} (data not available)", note)
    fig = go.Figure(go.Scatter(
        x=counts["year"], y=counts["count"], mode="lines+markers",
        line={"color": config.COLOURS[country], "width": 2}, marker={"size": 8},
        hovertemplate="%{x}: %{y:,} accidents<extra></extra>",
    ))
    chosen = counts[counts["year"] == selected]
    if not chosen.empty:
        fig.add_trace(go.Scatter(
            x=chosen["year"], y=chosen["count"], mode="markers+text",
            text=[f"{count:,}" for count in chosen["count"]], textposition="top center",
            textfont={"size": 14, "weight": 700}, cliponaxis=False,
            # A wide, half-transparent border around the point looks like a ring
            marker={"size": 20, "color": config.COLOURS[country],
                    "line": {"width": 5, "color": _faded(config.COLOURS[country], 0.35)}},
            # The normal point below it already has the hover text
            hoverinfo="skip",
        ))
    # Half a year on both sides, so the shaded area covers the two year marks completely
    fig.add_vrect(x0=min(config.COVID_YEARS) - 0.5, x1=max(config.COVID_YEARS) + 0.5,
                  fillcolor="grey", opacity=0.15, line_width=0,
                  layer="below",
                  # At the bottom there is always free space, because the lines start at zero
                  annotation_text="COVID-19", annotation_position="bottom left")
    # dtick=1: one label per year, never '2019.5'
    fig.update_xaxes(title="Year", dtick=1,
                     range=[counts["year"].min() - 0.5, counts["year"].max() + 0.5])
    # Start at zero, so a small change does not look like a big one.
    # The space above the highest point is for the number of the selected year
    fig.update_yaxes(title="Accidents", range=[0, counts["count"].max() * 1.35], tickformat=",")
    fig.update_layout(showlegend=False)
    return _finish(fig, title, note)


def comparison_chart(long, notes, dimension):
    """Bars side by side for each country, from analysis.compare(); its notes are shown under the title."""
    subtitle = " · ".join(notes)
    if long.empty:
        return _empty_figure("Select at least one country with data for this dimension", subtitle)
    fig = go.Figure()
    # unique() keeps the order in which the countries were selected
    for country in long["country"].unique():
        rows = long[long["country"] == country]
        fig.add_trace(go.Bar(
            name=config.DISPLAY_NAMES[country],
            x=[_label(dimension, category) for category in rows["category"]],
            y=rows["share_pct"],
            marker_color=config.COLOURS[country],
            hovertemplate="%{x}: %{y:.1f}%",
        ))
    # Countries may lack some categories, so set the order here instead of using the first country's order
    present = set(long["category"])
    order = [_label(dimension, category) for category in _all_categories(dimension) if category in present]
    fig.update_xaxes(title=DIMENSION_NAMES[dimension].capitalize(), type="category", showgrid=False,
                     categoryorder="array", categoryarray=order)
    fig.update_yaxes(title="% of the country's accidents", ticksuffix="%", rangemode="tozero")
    # One hover box with all countries, so they are easy to compare; the legend sits under the chart
    fig.update_layout(barmode="group", hovermode="x unified", showlegend=True,
                      legend={"orientation": "h", "y": -0.25})
    return _finish(fig, f"Accidents by {DIMENSION_NAMES[dimension]}", subtitle)


def save_png(fig, name):
    """Save a figure as images/<name>.png for the README and return the path, or None if it cannot be drawn."""
    path = config.IMAGES / f"{name}.png"
    try:
        # Import Kaleido only here: the app does not need it. It warns that Plotly's own fig.to_image()
        # does not work with this version. We call Kaleido directly instead, so the warning can be ignored
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            import kaleido
        image = kaleido.calc_fig_sync(fig, opts={"format": "png", "width": 900, "height": 500})
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(image)
    except Exception as error:
        # Usually Chrome is missing. An image is not essential, so report it and go on
        print(f"Could not save {path.name}: {type(error).__name__}: {error}")
        return None
    return path
