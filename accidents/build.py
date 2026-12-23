"""Cleans the raw files of every country and saves the results. Run with: python -m accidents.build"""

import argparse

from accidents import config, io, schema
from accidents.download import UK_OLD_YEARS, USA_FILE
from accidents.sources.france import clean_france, read_baac_csv
from accidents.sources.uk import clean_uk, load_uk_raw
from accidents.sources.usa import clean_usa, load_usa_raw


def _committed_part(path):
    """Load a committed file (already cleaned) as one (table, report) pair."""
    print(f"  using committed file {path.name}")
    # The file is already clean, so its report only counts the rows
    df = io.read_processed(path)
    return df, schema.new_report(len(df))


def _uk_parts():
    """Clean each UK year; 2019-2020 come from the committed file when the raw ones are absent."""
    parts = []
    years_done = []
    for year in config.YEARS:
        path = config.DATA_RAW / "uk" / f"collisions-{year}.csv"
        if path.exists():
            parts.append(clean_uk(load_uk_raw(path)))
            years_done.append(year)
    # A fresh copy of the project has no raw 2019-2020 files, but it has the committed one
    committed = config.DATA_UK / io.UK_COMMITTED_NAME
    if committed.exists() and not any(year in years_done for year in UK_OLD_YEARS):
        parts.insert(0, _committed_part(committed))
    return parts


def _france_parts():
    """Clean each French year that has all three files."""
    parts = []
    for year in config.YEARS:
        folder = config.DATA_RAW / "france" / str(year)
        files = [folder / f"{name}.csv" for name in ["caract", "lieux", "usagers"]]
        if all(path.exists() for path in files):
            # The * passes the three tables as three separate arguments
            parts.append(clean_france(*[read_baac_csv(path) for path in files]))
    return parts


def _usa_parts():
    """Clean the US sample, or use the committed file when the raw one is absent."""
    path = config.DATA_RAW / "usa" / USA_FILE
    committed = config.DATA_USA / io.USA_COMMITTED_NAME
    if path.exists():
        return [clean_usa(load_usa_raw(path))]
    if committed.exists():
        return [_committed_part(committed)]
    return []


# Which function prepares which country. The values are the functions themselves, without ()
PARTS = {"UK": _uk_parts, "France": _france_parts, "USA": _usa_parts}


def build_country(country):
    """Clean and save one country; returns its cleaning report, or None if there is no input."""
    # Look up the country's function and call it
    parts = PARTS[country]()
    if not parts:
        return None
    df, report = schema.combine(parts)
    io.write_processed(df, config.DATA_PROCESSED / f"{country.lower()}.csv.gz")
    return report


def export_committed():
    """Save the years that are hard to download again as files that go into the repository."""
    exports = [("USA", config.USA_YEARS, config.DATA_USA / io.USA_COMMITTED_NAME),
               ("UK", UK_OLD_YEARS, config.DATA_UK / io.UK_COMMITTED_NAME)]
    for country, years, target in exports:
        source = config.DATA_PROCESSED / f"{country.lower()}.csv.gz"
        if not source.exists():
            print(f"{country}: nothing to export")
            continue
        df = io.read_processed(source)
        io.write_processed(df[df["year"].isin(years)], target)
        print(f"{country}: {target.name}, {target.stat().st_size / 1e6:.1f} MB")


def main(argv=None):
    """Build every country and print its cleaning report."""
    # argparse reads the options typed after the command and also provides --help
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-committed", action="store_true",
                        help="also save the US 2019-2022 and UK 2019-2020 files that are kept in the repository")
    args = parser.parse_args(argv)

    for country in config.RECORD_COUNTRIES:
        report = build_country(country)
        if report is None:
            print(f"{country}: no input files, skipped. Run: python -m accidents.download")
        else:
            print(schema.format_report(report, country))
            # Say so clearly if a year could not be built
            expected = config.country_years(country)
            missing_years = [year for year in expected if year not in report["years"]]
            if missing_years:
                print(f"  years without data: {missing_years}")
    if args.export_committed:
        export_committed()


if __name__ == "__main__":
    main()
