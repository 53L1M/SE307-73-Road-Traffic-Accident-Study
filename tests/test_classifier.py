"""Tests for the severity classifier, using made-up accidents where the right answer is known."""

import numpy as np
import pandas as pd
import pytest

from accidents import classifier, schema


@pytest.fixture
def synthetic():
    """400 made-up accidents: serious on every dark road without lights, slight everywhere else."""
    # A fixed seed gives the same random table in every test run
    rng = np.random.default_rng(0)
    n = 400
    # A random minute of 2025 for each accident; finalize() works out hour, weekday and month from it
    minutes = rng.integers(0, 365 * 24 * 60, n)
    light = rng.choice(["daylight", "dark_lit", "dark_unlit"], n)
    df = pd.DataFrame({
        "accident_id": [f"T{i}" for i in range(n)],
        "datetime": pd.Timestamp("2025-01-01") + pd.to_timedelta(minutes, unit="min"),
        "weather": rng.choice(["clear", "rain"], n),
        "light": light,
        "road_surface": rng.choice(["dry", "wet"], n),
        "urban_rural": rng.choice(["urban", "rural"], n),
        "speed_limit": rng.choice([30, 60], n),
        "severity": np.where(light == "dark_unlit", "serious", "slight"),
        "lat": 52.0, "lon": -1.0,
    })
    return schema.finalize(df, "UK")


def test_models_beat_baseline_on_obvious_signal(synthetic):
    """The Random Forest finds the hidden rule; the baseline only guesses, which gives exactly 0.5."""
    X, y = classifier.make_dataset(synthetic)
    metrics, cms = classifier.evaluate(classifier.build_models(), X, y)
    m = metrics.set_index("model")
    assert m.loc["Random forest", "balanced_accuracy"] > 0.9
    assert abs(m.loc["Baseline (most frequent)", "balanced_accuracy"] - 0.5) < 1e-9
    assert all(cm.shape == (2, 2) for cm in cms.values())


def test_make_dataset_drops_unknown_severity(synthetic):
    """Accidents without a severity cannot be used for training, so they are left out."""
    s = synthetic.copy()
    s.loc[:9, "severity"] = pd.NA
    X, y = classifier.make_dataset(s)
    assert len(X) == len(s) - 10 and set(y.unique()) <= {0, 1}


def test_make_dataset_has_no_answer_in_the_features(synthetic):
    """The severity itself must never be one of the inputs, or the model could simply copy it."""
    X, _ = classifier.make_dataset(synthetic)
    assert set(X.columns) == set(classifier.FEATURES_CATEGORICAL + classifier.FEATURES_NUMERIC)


def test_missing_values_do_not_stop_the_models(synthetic):
    """A feature the country never records is dropped; single gaps are filled in, not dropped."""
    s = synthetic.copy()
    s["road_surface"] = pd.NA
    s.loc[:49, ["hour", "speed_limit", "weather"]] = pd.NA
    X, y = classifier.make_dataset(s)
    assert "road_surface" not in X.columns and len(X) == len(s)
    metrics, _ = classifier.evaluate(classifier.build_models(), X, y)
    assert metrics.set_index("model").loc["Random forest", "balanced_accuracy"] > 0.9


def test_top_features_finds_the_signal(synthetic):
    """The light condition decides the severity here, so it must be the most important feature."""
    X, y = classifier.make_dataset(synthetic)
    models = classifier.build_models()
    classifier.evaluate(models, X, y)
    top = classifier.top_features(models["Random forest"], n=3)
    assert len(top) == 3 and top.feature.iloc[0] == "light_dark_unlit"
    assert top.importance.is_monotonic_decreasing


def test_main_without_data(monkeypatch, capsys):
    """Without the processed files the command prints a note for each country instead of failing."""
    monkeypatch.setattr(classifier, "load_all", lambda: {})
    classifier.main()
    out = capsys.readouterr().out
    assert "UK: no data" in out and "France: no data" in out
