"""Downloads the raw data files into data/raw/. Run with: python -m accidents.download"""

import shutil
import zipfile

import pandas as pd
import requests

from accidents import config, io

# The {} is replaced by a year
UK_URL = ("https://data.dft.gov.uk/road-accidents-safety-data/"
          "dft-road-casualty-statistics-collision-{}.csv")
UK_ALL_YEARS_URL = UK_URL.format("1979-latest-published-year")
UK_OLD_YEARS = [2019, 2020]      # DfT publishes these only inside the 1.5 GB all-years file

# This address returns the list of all BAAC files with their titles and links
FRANCE_API = "https://www.data.gouv.fr/api/1/datasets/53698f4ca3a729239d2036df/"

# The author's own 500,000-row sample, linked from the dataset's Kaggle page ("Sampled Data")
USA_URL = ("https://drive.usercontent.google.com/download"
           "?id=1U3u8QYzLjnEaSurtZfSAS_oh9AT2Mn8X&export=download&confirm=t")
USA_FILE = "US_Accidents_March23_sampled_500k.csv"
USA_PAGE = "https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents"

TIMEOUT = (15, 120)              # seconds to connect, seconds to wait for data


def download_file(url, path):
    """Download one file; returns its path, or None (with a message) if it fails."""
    if path.exists():
        print(f"  {path.name}: already there")
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write to a temporary name first, so a broken download never looks complete
    part = path.with_name(path.name + ".part")
    try:
        # stream=True downloads piece by piece (1 MB here) instead of holding the whole file in memory
        with requests.get(url, stream=True, timeout=TIMEOUT) as response:
            response.raise_for_status()
            with open(part, "wb") as file:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    file.write(chunk)
    except requests.RequestException as error:
        print(f"  {path.name}: download failed ({error}). Manual download: {url}")
        return None
    # The download is complete, so give the file its real name
    part.replace(path)
    print(f"  {path.name}: {path.stat().st_size / 1e6:.1f} MB")
    return path


def download_uk(years, dest):
    """Download the single-year STATS19 collision files: {year: path}."""
    files = {}
    for year in years:
        path = download_file(UK_URL.format(year), dest / f"collisions-{year}.csv")
        if path:
            files[year] = path
    return files


def extract_uk_years(source, years, dest, chunksize=200_000):
    """Read the big all-years file in chunks and save only the wanted years: {year: path}.

    source is a path or an open file (such as a web response), so the whole file is never in memory or on disk.
    """
    # Each chunk is a small table: keep its 2019-2020 rows and forget the rest
    kept = []
    rows_read = 0
    wanted = [str(year) for year in years]
    for chunk in pd.read_csv(source, dtype=str, chunksize=chunksize):
        # dtype=str above keeps every value exactly as it is written in the source
        kept.append(chunk[chunk["collision_year"].isin(wanted)])
        rows_read += len(chunk)
        if rows_read % 1_000_000 == 0:
            print(f"  read {rows_read:,} rows")
    table = pd.concat(kept)

    # Save one file per year, named like the files DfT publishes for later years
    dest.mkdir(parents=True, exist_ok=True)
    files = {}
    for year in years:
        rows = table[table["collision_year"] == str(year)]
        if len(rows):
            files[year] = dest / f"collisions-{year}.csv"
            rows.to_csv(files[year], index=False)
            print(f"  collisions-{year}.csv: {len(rows):,} rows")
    return files


def download_uk_old_years(dest):
    """Get UK 2019-2020 from the all-years file, unless they are already here or committed."""
    if (config.DATA_UK / io.UK_COMMITTED_NAME).exists():
        print("  2019-2020: using the file committed in data/uk/")
        return {}
    files = {year: dest / f"collisions-{year}.csv" for year in UK_OLD_YEARS}
    if all(path.exists() for path in files.values()):
        print("  2019-2020: already there")
        return files
    print("  2019-2020: reading DfT's 1.5 GB all-years file once (this takes a while)")
    try:
        with requests.get(UK_ALL_YEARS_URL, stream=True, timeout=TIMEOUT) as response:
            response.raise_for_status()
            response.raw.decode_content = True       # undo gzip if the server used it
            # Give pandas the open connection, not the URL: with a URL it would load all 1.5 GB first
            return extract_uk_years(response.raw, UK_OLD_YEARS, dest)
    except Exception as error:                       # network errors come from several libraries here
        print(f"  2019-2020: failed ({error}). Manual download: {UK_ALL_YEARS_URL}")
        return {}


def pick_france_resources(resources, year):
    """Find the accident, place and user files of one year by title; None if one is missing."""
    picked = {}
    for resource in resources:
        # File names change between years, so match on words in the title
        title = resource["title"].lower()
        if str(year) not in title or "vehicules" in title:
            continue
        if title.startswith("car"):                  # caracteristiques, carcteristiques (sic), caract
            picked["caract"] = resource["url"]
        elif "lieux" in title:
            picked["lieux"] = resource["url"]
        elif "usagers" in title:
            picked["usagers"] = resource["url"]
    # A year is usable only with all three files, because the cleaner joins them
    return picked if len(picked) == 3 else None


def download_france(years, dest):
    """Download the three BAAC files of each year: {year: {"caract": path, "lieux": path, "usagers": path}}."""
    try:
        response = requests.get(FRANCE_API, timeout=TIMEOUT)
        response.raise_for_status()
        resources = response.json()["resources"]
    except requests.RequestException as error:
        print(f"  file list not available ({error})")
        return {}

    files = {}
    for year in years:
        urls = pick_france_resources(resources, year)
        if urls is None:
            titles = [r["title"] for r in resources if str(year) in r["title"]]
            print(f"  {year}: not all three files found, skipped. Titles: {titles}")
            continue
        print(f"  {year}:")
        paths = {name: download_file(url, dest / str(year) / f"{name}.csv") for name, url in urls.items()}
        # download_file returns None on failure, so all() is true only when every file arrived
        if all(paths.values()):
            files[year] = paths
    return files


def unpack_usa(archive, dest):
    """Take the CSV out of the downloaded zip; None if the download is not the expected zip."""
    if not zipfile.is_zipfile(archive):              # Google Drive sometimes answers with a web page
        return None
    with zipfile.ZipFile(archive) as z:
        # The CSV may be inside a folder in the zip, so compare only the last part of each name
        members = [name for name in z.namelist() if name.split("/")[-1] == USA_FILE]
        if not members:
            return None
        dest.mkdir(parents=True, exist_ok=True)
        path = dest / USA_FILE
        with z.open(members[0]) as source, open(path, "wb") as target:
            shutil.copyfileobj(source, target)
    return path


def download_usa(dest):
    """Get the US Accidents 500k sample; returns its path, or None if it is not needed or fails."""
    path = dest / USA_FILE
    if path.exists():
        print("  already there")
        return path
    if (config.DATA_USA / io.USA_COMMITTED_NAME).exists():
        print("  using the file committed in data/usa/")
        return None
    archive = download_file(USA_URL, dest / "sample.zip")
    path = unpack_usa(archive, dest) if archive else None
    if archive:
        archive.unlink()                             # keep only the CSV
    if path is None:
        print(f"  not downloaded. Follow the 'Sampled Data' link on {USA_PAGE}, "
              f"unzip it and put {USA_FILE} in {dest}")
    return path


def main():
    """Download everything; a source that fails is reported and the others continue."""
    print("UK (DfT STATS19)")
    direct_years = [year for year in config.YEARS if year not in UK_OLD_YEARS]
    download_uk(direct_years, config.DATA_RAW / "uk")
    download_uk_old_years(config.DATA_RAW / "uk")
    print("France (BAAC)")
    download_france(config.YEARS, config.DATA_RAW / "france")
    print("USA (US Accidents sample)")
    download_usa(config.DATA_RAW / "usa")
    print("Turkey: no download needed, the tables are in data/turkey/source/")


if __name__ == "__main__":
    main()
