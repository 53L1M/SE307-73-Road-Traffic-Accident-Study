"""Analysis functions: shares, severe-accident rates, yearly counts and the country comparison.

Each function takes a cleaned table and returns a small result table that the charts can draw.
When a country lacks the data, the result is None (or an empty list), so the app can show a note instead of crashing.
"""

import calendar

import pandas as pd

from accidents import schema

# What accidents can be grouped by
DIMENSIONS = ["hour", "weekday", "month", "daytime", "weather", "light", "road_surface"]

# Dimensions whose categories are numbers (hour 0-23, weekday 0 = Monday, month 1-12)
NUMBER_DIMENSIONS = ["hour", "weekday", "month"]

# Display order of the derived 'daytime' groups
DAYTIME_ORDER = ["day", "twilight", "night"]


def _values(df, dimension):
    """One dimension as a column of usable values: anything unknown is missing."""
    if dimension == "daytime":
        # 'daytime' is not a column; it is worked out from the light condition
        return df["light"].astype("object").map(schema.LIGHT_TO_DAYTIME)
    values = df[dimension].astype("object")
    # 'unknown' says nothing about the accident, so treat it like a missing value
    return values.where(values != "unknown")


def _order(dimension, present):
    """The categories that occur in the data, in natural order (clock, calendar or schema order)."""
    if dimension in NUMBER_DIMENSIONS:
        return sorted(int(value) for value in present)
    order = DAYTIME_ORDER if dimension == "daytime" else schema.CATEGORIES[dimension]
    return [category for category in order if category in present]


def share_by(df, dimension):
    """Count the accidents in each category of a dimension and give each one's share in percent.

    Returns columns category, count, share_pct, or None if there are no usable values.
    """
    values = _values(df, dimension).dropna()
    if values.empty:
        return None
    counts = values.value_counts()
    order = _order(dimension, set(counts.index))
    table = pd.DataFrame({"category": order, "count": [int(counts[c]) for c in order]})
    # Shares, not counts, are compared between countries, because the countries differ a lot in size
    table["share_pct"] = table["count"] / table["count"].sum() * 100
    return table


def severe_rate_by(df, dimension):
    """For each category: how many accidents there were, and what percentage was severe (fatal or serious).

    Returns columns category, accidents, severe, severe_pct, or None if there is no severity data.
    """
    data = pd.DataFrame({"category": _values(df, dimension), "severity": df["severity"].astype("object")})
    # Use only accidents where both the category and the severity are known
    data = data.dropna()
    if data.empty:
        return None
    data["is_severe"] = data["severity"].isin(["fatal", "serious"])
    # is_severe is True/False, so its sum is the number of severe accidents
    groups = data.groupby("category")["is_severe"]
    accidents, severe = groups.size(), groups.sum()
    order = _order(dimension, set(accidents.index))
    table = pd.DataFrame({"category": order,
                          "accidents": [int(accidents[c]) for c in order],
                          "severe": [int(severe[c]) for c in order]})
    table["severe_pct"] = table["severe"] / table["accidents"] * 100
    return table


def us_impact_distribution(df):
    """Share of each US traffic-impact level (1-4). This is the effect on traffic, not how badly people were hurt.

    Returns columns level, count, share_pct, or None for a country without this column's data.
    """
    levels = df["us_traffic_impact"].dropna()
    if levels.empty:
        return None
    counts = levels.value_counts().sort_index()
    table = pd.DataFrame({"level": [int(level) for level in counts.index],
                          "count": [int(count) for count in counts]})
    table["share_pct"] = table["count"] / table["count"].sum() * 100
    return table


def filter_year(df, year):
    """Only the rows of one year. Works for the record tables and for the Turkey table."""
    return df[df["year"] == year]


def yearly_counts(df):
    """Number of accidents in each year of the data, oldest year first (columns year, count)."""
    counts = df["year"].value_counts().sort_index()
    return pd.DataFrame({"year": [int(year) for year in counts.index],
                         "count": [int(count) for count in counts]})


def turkey_yearly(turkey):
    """Turkey's accidents per year, added up from its monthly table; None if the counts are missing."""
    # Every table (month, weekday, ...) counts the same accidents, so add up only one of them
    months = turkey[turkey["dimension"] == "month"]
    if months.empty or months["count"].isna().any():
        return None
    totals = months.groupby("year")["count"].sum()
    return pd.DataFrame({"year": [int(year) for year in totals.index],
                         "count": [int(total) for total in totals]})


def available_years(country, data, turkey):
    """List of the years with data for a country; an empty list if it has none."""
    # Turkey has its own table; the other countries are in the 'data' dictionary
    table = turkey if country == "Turkey" else data.get(country)
    if table is None:
        return []
    return sorted(int(year) for year in table["year"].dropna().unique())


def turkey_share(turkey, dimension, year):
    """Turkey's shares for one dimension and year, in the same form as share_by(); None if TÜİK has no such table."""
    rows = filter_year(turkey, year)
    rows = rows[rows["dimension"] == dimension]
    if rows.empty:
        return None
    table = rows[["category", "count", "share_pct"]].copy()
    if dimension in NUMBER_DIMENSIONS:
        # The Turkey table stores every category as text; '10' would come before '2' if it stayed text
        table["category"] = table["category"].astype(int)
        table = table.sort_values("category")
    elif dimension == "daytime":
        # key: sort by the position in DAYTIME_ORDER and not by the alphabet
        table = table.sort_values("category", key=lambda column: column.map(DAYTIME_ORDER.index))
    return table.reset_index(drop=True)


def compare(frames, turkey, countries, dimension, year):
    """Put the shares of the selected countries for one year into one long table.

    Returns (table, notes): the table has columns country, category, share_pct,
    and notes says which selected countries were left out and why.
    """
    parts = []
    notes = []
    for country in countries:
        if year not in available_years(country, frames, turkey):
            notes.append(f"{country}: no data for {year}")
            continue
        if country == "Turkey":
            shares = turkey_share(turkey, dimension, year)
        else:
            shares = share_by(filter_year(frames[country], year), dimension)
        if shares is None:
            notes.append(f"{country}: no {dimension.replace('_', ' ')} data")
            continue
        shares["country"] = country
        parts.append(shares[["country", "category", "share_pct"]])

    if not parts:
        return pd.DataFrame(columns=["country", "category", "share_pct"]), notes
    return pd.concat(parts, ignore_index=True), notes


def accident_count(country, data, turkey, year=None):
    """Number of accidents of a country in one year, or in all its years together when no year is given."""
    if country == "Turkey":
        counts = None if turkey is None else turkey_yearly(turkey)
    else:
        counts = yearly_counts(data[country]) if country in data else None
    if counts is None:
        return 0
    if year is not None:
        counts = filter_year(counts, year)
    return int(counts["count"].sum())


def _shares_of_year(country, frame, dimension, year):
    """Shares of one dimension and year, from the Turkey table or from the accident records."""
    if country == "Turkey":
        return turkey_share(frame, dimension, year)
    return share_by(filter_year(frame, year), dimension)


def busiest_month(country, frame, year):
    """Full name of the month with the most accidents, or None if there is no monthly data for the year."""
    months = _shares_of_year(country, frame, "month", year)
    if months is None:
        return None
    # idxmax gives the row with the largest share
    return calendar.month_name[int(months.loc[months["share_pct"].idxmax(), "category"])]


def headline_figures(country, frame, year):
    """The large figures at the top of the country panel, as a list of {label, value} texts.

    A figure that the country has no data for is left out.
    """
    is_turkey = country == "Turkey"
    figures = []
    # The same function counts both kinds of tables; 'frame' goes in as the one that fits the country
    count = accident_count(country, {} if is_turkey else {country: frame}, frame if is_turkey else None, year)
    if count:
        label = f"Accidents in {year}" + (" (sample)" if country == "USA" else "")
        figures.append({"label": label, "value": f"{count:,}"})
    month = busiest_month(country, frame, year)
    if month is not None:
        figures.append({"label": "Busiest month", "value": month})
    daytime = _shares_of_year(country, frame, "daytime", year)
    if daytime is not None:
        # sum() gives 0 when there is no night row
        night = daytime.loc[daytime["category"] == "night", "share_pct"].sum()
        figures.append({"label": "Share at night", "value": f"{night:.0f}%"})
    return figures


def severity_mix(df):
    """Share of fatal, serious and slight accidents (columns severity, count, share_pct), or None without severity data."""
    known = df["severity"].dropna()
    if known.empty:
        return None
    order = schema.CATEGORIES["severity"]
    # reindex keeps all three levels in this order, with 0 for a level that never occurs
    counts = known.astype("object").value_counts().reindex(order, fill_value=0)
    return pd.DataFrame({"severity": order, "count": counts.tolist(),
                         "share_pct": (counts / counts.sum() * 100).tolist()})
