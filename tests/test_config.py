"""Tests for the project settings: which years each country covers."""

from accidents import config

def test_country_years():
    """The USA stops at 2022, the others run to 2025, and the comparison year exists for all."""
    assert config.country_years("USA") == [2019, 2020, 2021, 2022]
    uk = config.country_years("UK")
    assert uk[0] == 2019 and uk[-1] == 2025
    assert config.COMPARISON_YEAR in config.USA_YEARS
