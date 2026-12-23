"""Tests for saving, loading and building the processed files, all in temporary folders."""

from pathlib import Path

import pandas as pd

from accidents import build, config, io, schema
from accidents.sources.uk import clean_uk, load_uk_raw

FIX = Path(__file__).parent / "fixtures"


def _use_temp_folders(tmp_path, monkeypatch):
    """Point every data folder at an empty temporary one."""
    for name in ["DATA_RAW", "DATA_PROCESSED", "DATA_UK", "DATA_USA"]:
        # monkeypatch changes the setting only during one test and restores it afterwards
        monkeypatch.setattr(config, name, tmp_path / name)


def test_roundtrip(tmp_path):
    """A table that is saved and loaded again is the same, including its column types."""
    df, _ = clean_uk(load_uk_raw(FIX / "uk_collisions.csv"))
    p = tmp_path / "uk.csv.gz"
    io.write_processed(df, p)
    back = io.read_processed(p)
    assert schema.validate(back) == [] and len(back) == len(df)
    pd.testing.assert_frame_equal(back, df, check_dtype=False)
    assert str(back.weather.dtype) == "category" and str(back.hour.dtype) == "Int64"


def test_load_all_skips_missing(tmp_path, monkeypatch):
    """Countries without a file are left out instead of causing an error."""
    _use_temp_folders(tmp_path, monkeypatch)
    df, _ = clean_uk(load_uk_raw(FIX / "uk_collisions.csv"))
    io.write_processed(df, config.DATA_PROCESSED / "uk.csv.gz")
    assert set(io.load_all()) == {"UK"}


def test_build_uses_committed_uk_years_when_raw_is_absent(tmp_path, monkeypatch):
    """Without raw 2019-2020 files, those years come from the committed file."""
    _use_temp_folders(tmp_path, monkeypatch)
    old, _ = clean_uk(load_uk_raw(FIX / "uk_all_years.csv"))
    io.write_processed(old[old.year.isin([2019, 2020])], config.DATA_UK / "uk_2019_2020.csv.gz")
    raw_dir = config.DATA_RAW / "uk"
    raw_dir.mkdir(parents=True)
    (raw_dir / "collisions-2025.csv").write_bytes((FIX / "uk_collisions.csv").read_bytes())

    report = build.build_country("UK")
    assert report["years"] == {2019: 2, 2020: 1, 2025: 3}
    assert schema.validate(io.load_all()["UK"]) == []


def test_build_without_input_returns_none(tmp_path, monkeypatch):
    """With no input files at all, building returns None and nothing breaks."""
    _use_temp_folders(tmp_path, monkeypatch)
    for country in config.RECORD_COUNTRIES:
        assert build.build_country(country) is None
    assert io.load_all() == {}


def test_export_committed_keeps_only_the_right_years(tmp_path, monkeypatch):
    """The UK file for the repository holds 2019 and 2020 only."""
    _use_temp_folders(tmp_path, monkeypatch)
    df, _ = clean_uk(load_uk_raw(FIX / "uk_all_years.csv"))
    io.write_processed(df, config.DATA_PROCESSED / "uk.csv.gz")
    build.export_committed()
    committed = io.read_processed(config.DATA_UK / "uk_2019_2020.csv.gz")
    assert sorted(committed.year.unique()) == [2019, 2020]
