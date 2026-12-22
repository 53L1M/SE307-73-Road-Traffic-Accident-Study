import zipfile
from pathlib import Path

import pandas as pd

from accidents.download import USA_FILE, extract_uk_years, pick_france_resources, unpack_usa

FIX = Path(__file__).parent / "fixtures"


def test_extract_uk_years(tmp_path):
    out = extract_uk_years(FIX / "uk_all_years.csv", [2019, 2020], tmp_path, chunksize=2)
    assert set(out) == {2019, 2020}
    assert len(pd.read_csv(out[2019])) == 2 and len(pd.read_csv(out[2020])) == 1


def test_pick_france_resources():
    res = [{"title": t, "url": f"https://x/{t}"} for t in
           ["carcteristiques-2022.csv", "lieux-2022.csv", "usagers-2022.csv",
            "vehicules-2022.csv", "vehicules-immatricule-baac-2022.csv", "caract-2023.csv"]]
    picked = pick_france_resources(res, 2022)
    assert picked == {"caract": "https://x/carcteristiques-2022.csv",
                      "lieux": "https://x/lieux-2022.csv", "usagers": "https://x/usagers-2022.csv"}
    assert pick_france_resources(res, 2023) is None      # lieux/usagers missing


def test_unpack_usa_takes_only_the_csv(tmp_path):
    archive = tmp_path / "sample.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.write(FIX / "us_accidents.csv", USA_FILE)
        z.writestr("readme.txt", "not needed")
    path = unpack_usa(archive, tmp_path / "usa")
    assert path.name == USA_FILE and len(pd.read_csv(path)) == 5
    assert [p.name for p in (tmp_path / "usa").iterdir()] == [USA_FILE]


def test_unpack_usa_rejects_a_web_page(tmp_path):
    page = tmp_path / "sample.zip"
    page.write_text("<html>Quota exceeded</html>")       # Google Drive can answer with a page
    assert unpack_usa(page, tmp_path / "usa") is None
