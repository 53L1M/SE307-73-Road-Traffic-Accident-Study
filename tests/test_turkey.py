"""Tests for the Turkish loader, using the real TÜİK tables stored in data/turkey/source/."""

import unicodedata
from accidents.sources.turkey import load_turkey, find_table

COLUMNS = ["year", "dimension", "category", "share_pct", "count", "source_url"]

def test_turkey_structure():
    """Every year has 12 months, 7 weekdays, 3 day parts and 81 provinces, and shares add up to 100%."""
    t = load_turkey()
    assert list(t.columns) == COLUMNS
    assert sorted(t.year.unique()) == list(range(2019, 2026))
    for year, g in t.groupby("year"):
        sizes = g.groupby("dimension").size()
        assert (sizes["month"], sizes["weekday"], sizes["daytime"], sizes["province"]) == (12, 7, 3, 81), year
        for dim in ["month", "weekday", "daytime", "province"]:
            assert abs(g[g.dimension == dim].share_pct.sum() - 100) < 0.6, (year, dim)
    assert t.source_url.notna().all()

def test_turkey_categories():
    """Category names are the expected ones, and provinces are spelled the same every year."""
    t = load_turkey()
    one = t[t.year == 2025]
    assert sorted(one[one.dimension == "month"].category, key=int) == [str(m) for m in range(1, 13)]
    assert sorted(one[one.dimension == "weekday"].category) == [str(d) for d in range(7)]
    assert set(one[one.dimension == "daytime"].category) == {"day", "night", "twilight"}
    provinces = {year: set(g[g.dimension == "province"].category) for year, g in t.groupby("year")}
    assert all(names == provinces[2025] for names in provinces.values())   # same 81 names every year

def test_turkey_spot_check_2025():
    """Two 2025 shares match the numbers printed in TÜİK's own bulletin."""
    t = load_turkey()          # bulletin 58133: August is 10.4% of fatal-and-injury accidents
    row = t[(t.year == 2025) & (t.dimension == "month") & (t.category == "8")]
    assert abs(row.share_pct.iloc[0] - 10.4) < 0.05
    day = t[(t.year == 2025) & (t.dimension == "daytime") & (t.category == "day")]
    assert abs(day.share_pct.iloc[0] - 65.0) < 0.05              # bulletin: 65.0% in daytime

def test_turkey_spot_check_2019():
    """The 2019 August share and yearly total match TÜİK's own bulletin."""
    t = load_turkey()          # bulletin 33628: August is 10.5% of fatal-and-injury accidents
    row = t[(t.year == 2019) & (t.dimension == "month") & (t.category == "8")]
    assert abs(row.share_pct.iloc[0] - 10.5) < 0.05
    assert t[(t.year == 2019) & (t.dimension == "month")]["count"].sum() == 174896

def test_find_table_matches_decomposed_names(tmp_path):
    """A file is found even if its Turkish letters are stored in the other Unicode form."""
    # NFD stores letters such as 'ü' as 'u' plus a mark, as some systems do in file names
    name = unicodedata.normalize("NFD", "Günışığı durumuna göre.xls")
    (tmp_path / name).write_bytes(b"")
    assert find_table(tmp_path, "Günışığı") is not None
    assert find_table(tmp_path, "İllere") is None

def test_missing_folder_gives_empty_frame(tmp_path):
    """A missing year gives an empty table, not an error."""
    t = load_turkey(tmp_path, years=[2019])
    assert t.empty and list(t.columns) == COLUMNS
