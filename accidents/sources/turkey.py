"""Loader for the Turkish TÜİK accident tables: reads the official .xls files of each year into one long table of shares."""

import unicodedata
from pathlib import Path

import pandas as pd

from accidents.config import DATA_TURKEY, YEARS

# Each table is found by a word in its file name (inside data/turkey/source/<year>/)
# Aylara = by month, Haftanın = of the week, Günışığı = daylight, İllere = by province
TABLE_KEYWORDS = {
    "month": "Aylara",
    "weekday": "Haftanın",
    "daytime": "Günışığı",
    "province": "İllere",
}

# Bulletin page for each year (see data/turkey/SOURCES.md)
SOURCE_URLS = {
    2019: "https://veriportali.tuik.gov.tr/tr/press/33628",
    2020: "https://veriportali.tuik.gov.tr/tr/press/37436",
    2021: "https://veriportali.tuik.gov.tr/tr/press/45658",
    2022: "https://veriportali.tuik.gov.tr/tr/press/49513",
    2023: "https://veriportali.tuik.gov.tr/tr/press/53479",
    2024: "https://veriportali.tuik.gov.tr/tr/press/54056",
    2025: "https://veriportali.tuik.gov.tr/tr/press/58133",
}

COLUMNS = ["year", "dimension", "category", "share_pct", "count", "source_url"]

# Words in the column header of the fatal-and-injury accident count
# ("Number of accidents involving death or injury")
ACCIDENT_HEADER = "death or injury"

# Row labels are written "Turkish - English" (e.g. "Ağustos - August"); we read the English part
MONTHS = {"january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
          "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12}
WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
            "friday": 4, "saturday": 5, "sunday": 6}
DAYTIME = {"daytime": "day", "night": "night", "twilight": "twilight"}
# Which dictionary belongs to which table
LABELS = {"month": MONTHS, "weekday": WEEKDAYS, "daytime": DAYTIME}

# Some years abbreviate two province names; use the full name every year
PROVINCE_NAMES = {"K.Maraş": "Kahramanmaraş", "Ş.Urfa": "Şanlıurfa"}


def _nfc(text):
    """Write Turkish letters in one standard Unicode form, so 'ğ' always compares equal to 'ğ'."""
    # 'ğ' can be stored as one character or as 'g' plus a mark; both look the same but are not equal
    return unicodedata.normalize("NFC", str(text))


def find_table(year_dir, keyword):
    """Return the file in year_dir whose name contains keyword, or None."""
    year_dir = Path(year_dir)
    if not year_dir.is_dir():
        return None
    matches = [path for path in sorted(year_dir.iterdir()) if _nfc(keyword) in _nfc(path.name)]
    return matches[0] if matches else None


def _first_data_row(table):
    """Index of the 'Toplam - Total' row: everything above it is the table header."""
    first_column = table[0].astype(str).str.strip()
    return first_column.index[first_column.str.startswith("Toplam")][0]


def _header_text(table, column, first_data_row):
    """All header cells of one column joined into one lower-case string."""
    cells = table.iloc[:first_data_row, column].dropna().astype(str)
    return " ".join(cells).replace("\n", " ").lower()


def _read_labelled(path, labels):
    """Read a month, weekday or daytime table into (category, count) rows."""
    table = pd.read_excel(path, header=None)
    first = _first_data_row(table)
    # Find the count column by its header text, because its position is different in some years
    count_column = next(c for c in table.columns[1:]
                        if ACCIDENT_HEADER in _header_text(table, c, first))
    # Go through the rows as (label, count) pairs and keep only those with a known label
    rows = []
    for label, count in zip(table[0], pd.to_numeric(table[count_column], errors="coerce")):
        # 'Ağustos - August' -> 'august'
        english = str(label).split("-")[-1].strip().lower()
        if english in labels and pd.notna(count):
            rows.append((str(labels[english]), float(count)))
    return pd.DataFrame(rows, columns=["category", "count"])


def _read_provinces(path):
    """Read the province table. Provinces sit in two blocks side by side, each with its own 'Province' column."""
    table = pd.read_excel(path, header=None)
    first = _first_data_row(table)
    blocks = []
    for name_column in table.columns:
        if "province" not in _header_text(table, name_column, first):
            continue
        # The block's count column is the first matching one to the right of its names
        count_column = next(c for c in table.columns
                            if c > name_column and ACCIDENT_HEADER in _header_text(table, c, first))
        block = pd.DataFrame({
            "category": table.loc[first:, name_column],
            "count": pd.to_numeric(table.loc[first:, count_column], errors="coerce"),
        })
        # Keep real province rows: a name and a number, and not the 'Toplam' (total) row.
        # Footnote rows have no number, so they drop out here.
        block = block.dropna()
        block["category"] = block["category"].map(_nfc).str.strip().replace(PROVINCE_NAMES)
        block = block[~block["category"].str.startswith("Toplam")]
        blocks.append(block)
    return pd.concat(blocks, ignore_index=True)


def load_turkey(source_dir=DATA_TURKEY / "source", years=YEARS):
    """Read all TÜİK tables for the given years into one long table (year, dimension, category, share_pct, count, source_url)."""
    parts = []
    for year in years:
        for dimension, keyword in TABLE_KEYWORDS.items():
            path = find_table(Path(source_dir) / str(year), keyword)
            if path is None:
                print(f"Turkey {year}: no '{keyword}' table found, skipped")
                continue
            if dimension == "province":
                table = _read_provinces(path)
            else:
                table = _read_labelled(path, LABELS[dimension])
            # TÜİK gives counts; the share is each count as a percentage of the table's total
            table["share_pct"] = table["count"] / table["count"].sum() * 100
            table["year"] = year
            table["dimension"] = dimension
            table["source_url"] = SOURCE_URLS.get(year)
            # Every table now has the same columns, so all of them can be stacked into one
            parts.append(table[COLUMNS])

    if not parts:
        return pd.DataFrame(columns=COLUMNS)
    return pd.concat(parts, ignore_index=True)
