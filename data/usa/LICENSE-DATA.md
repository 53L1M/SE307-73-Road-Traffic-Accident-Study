# US accident data, 2019-2022

`usa_2019_2022.csv.gz` is derived from **US Accidents (2016 - 2023)** by Sobhan Moosavi and co-authors.

- Dataset page: https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents
- Source file: `US_Accidents_March23_sampled_500k.csv`, the authors' own 500,000-row sample, linked from the dataset
  page under "Sampled Data"
- Licence: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). This derived file is shared under
  the same licence, for non-commercial, academic use only.

**Changes made:** only accidents from 2019 to 2022 are kept, free-text weather and day/night values are mapped to this
project's harmonised categories, and only the harmonised columns are kept (see `accidents/schema.py`).

**Limits:** this is a sample, not a total. The data sources behind it changed over the years and some periods are thin
(for example July and August 2020), so the number of rows per year or month is not a real accident trend.

Papers to cite, as the dataset page asks:

- Moosavi, S., Samavatian, M. H., Parthasarathy, S., & Ramnath, R. (2019). *A Countrywide Traffic Accident Dataset.*
  https://arxiv.org/abs/1906.05409
- Moosavi, S., Samavatian, M. H., Parthasarathy, S., Teodorescu, R., & Ramnath, R. (2019). *Accident Risk Prediction
  based on Heterogeneous Sparse Data: New Dataset and Insights.* 27th ACM SIGSPATIAL International Conference on
  Advances in Geographic Information Systems. https://arxiv.org/abs/1909.09638
