# Turkey data sources (TÜİK)

All figures for Turkey come from the Turkish Statistical Institute (TÜİK / TURKSTAT) bulletin
**"Karayolu Trafik Kaza İstatistikleri"** (Road Traffic Accident Statistics), one bulletin per year,
on the TÜİK Data Portal. The data are compiled by TÜİK from police and gendarmerie administrative records.

| Year | Bulletin page |
|---|---|
| 2019 | https://veriportali.tuik.gov.tr/tr/press/33628 |
| 2020 | https://veriportali.tuik.gov.tr/tr/press/37436 |
| 2021 | https://veriportali.tuik.gov.tr/tr/press/45658 |
| 2022 | https://veriportali.tuik.gov.tr/tr/press/49513 |
| 2023 | https://veriportali.tuik.gov.tr/tr/press/53479 |
| 2024 | https://veriportali.tuik.gov.tr/tr/press/54056 |
| 2025 | https://veriportali.tuik.gov.tr/tr/press/58133 |

## Tables used

From each bulletin page, section **"Tablolar"** (click **"Daha Fazla"** to see all tables), these four
tables were downloaded as `.xls` and saved with their original file names in `source/<year>/`:

| Table (Turkish title) | Used for |
|---|---|
| Aylara göre ölümlü yaralanmalı kaza, ölü ve yaralı sayısı | accidents by month |
| Haftanın günlerine göre ölümlü yaralanmalı trafik kaza, ölü ve yaralı sayısı | accidents by day of the week |
| Günışığı durumuna göre ölümlü ve yaralanmalı trafik kaza, ölü ve yaralı sayısı | accidents by daylight / night / twilight |
| İllere göre trafik kaza, ölü ve yaralı sayısı | accidents by province |

Only **fatal-and-injury accidents** (ölümlü yaralanmalı kaza) are used. TÜİK publishes no breakdown by hour.

The files are unchanged copies of the official tables. The code in `accidents/sources/turkey.py` reads
them directly, so no number is typed by hand.

## Terms of use

Source: TÜİK (Turkish Statistical Institute). TÜİK data may be used provided the source is cited;
see the terms of use on https://www.tuik.gov.tr before reusing the files.
