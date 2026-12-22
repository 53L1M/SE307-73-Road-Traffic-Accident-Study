# UK 2019-2020 collision data

`uk_2019_2020.csv.gz` is derived from the **STATS19 Road Safety Data (Collisions)** published by the UK
Department for Transport (DfT).

- Dataset page: https://www.data.gov.uk/dataset/cb7ae6f0-4be6-4935-9277-47e5ce24a11f/road-accidents-safety-data
- Source file: `dft-road-casualty-statistics-collision-1979-latest-published-year.csv`
- Licence: [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)

Contains public sector information licensed under the Open Government Licence v3.0.

**Changes made:** only the 2019 and 2020 rows of the all-years file are kept, the source codes are mapped to this
project's harmonised categories, and only the harmonised columns are kept (see `accidents/schema.py`). The file has no
information about individual people.

**Why it is here:** DfT does not publish 2019 and 2020 as single-year files, and the all-years file is about 1.5 GB.
