"""Severity classifier: can we tell a severe accident from a slight one by its time, weather and road?

Compares two models with a baseline that only guesses. Run it with: python -m accidents.classifier
Only the UK and France are used, because the USA and Turkey have no injury severity per accident.
"""

import pandas as pd
from sklearn.compose import ColumnTransformer, make_column_selector
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from accidents.analysis import filter_year
from accidents.config import DISPLAY_NAMES, LATEST_YEAR, SEED
from accidents.io import load_all

# Weekday and month are numbers, but they are used as categories: Sunday (6) is not "more" than Monday (0)
FEATURES_CATEGORICAL = ["weather", "light", "road_surface", "urban_rural", "weekday", "month"]
FEATURES_NUMERIC = ["hour", "speed_limit"]

# Countries with an injury severity for every accident
CLASSIFIER_COUNTRIES = ["UK", "France"]


def make_dataset(df):
    """Split a cleaned table into the inputs X and the answer y (1 = fatal or serious, 0 = slight)."""
    # Without a known severity there is no answer to learn from
    known = df[df["severity"].notna()]
    y = known["severity"].isin(["fatal", "serious"]).astype(int)

    X = pd.DataFrame(index=known.index)
    for col in FEATURES_CATEGORICAL:
        # Skip a column the country never records
        if known[col].notna().any():
            # A missing value becomes the category 'unknown'; text tells the pipeline that this is a category
            X[col] = known[col].astype("object").where(known[col].notna(), "unknown").astype(str).astype("object")
    for col in FEATURES_NUMERIC:
        if known[col].notna().any():
            # Gaps stay missing here; the pipeline fills them in
            X[col] = known[col].astype("float64")
    return X, y


def build_models(seed=SEED):
    """The baseline and the two real models, each as a pipeline that prepares the data and then predicts."""
    models = {
        # Always answers with the most common class. A useful model must be better than this
        "Baseline (most frequent)": DummyClassifier(strategy="most_frequent"),
        # Severe accidents are the minority. 'balanced' gives them more weight, so the model cannot ignore them
        "Logistic regression": LogisticRegression(max_iter=1000, class_weight="balanced"),
        "Random forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=20, class_weight="balanced",
                                                n_jobs=-1, random_state=seed),
    }
    pipelines = {}
    for name, model in models.items():
        prepare = ColumnTransformer([
            # One-hot: each category becomes its own 0/1 column, because models only work with numbers.
            # The selectors pick the columns by type, so a dropped column is not a problem
            ("categories", OneHotEncoder(handle_unknown="ignore"), make_column_selector(dtype_include=object)),
            # Fill gaps with the median. The pipeline learns it from the training part only
            ("numbers", SimpleImputer(strategy="median"), make_column_selector(dtype_include="number")),
        ], verbose_feature_names_out=False)
        pipelines[name] = Pipeline([("prepare", prepare), ("model", model)])
    return pipelines


def evaluate(models, X, y, seed=SEED, test_size=0.25):
    """Train every model on one part of the data and test it on the rest, which it has never seen.

    Returns a table with the scores and a dictionary with each model's confusion matrix.
    The models in the dictionary passed in are trained afterwards.
    """
    # stratify=y keeps the share of severe accidents the same in both parts
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, stratify=y, random_state=seed)

    rows = []
    matrices = {}
    for name, pipeline in models.items():
        pipeline.fit(X_train, y_train)
        predicted = pipeline.predict(X_test)
        rows.append({
            "model": name,
            # Average of the correct share in both classes: guessing gives 0.5, perfect is 1.0
            "balanced_accuracy": balanced_accuracy_score(y_test, predicted),
            # Of the really severe accidents, how many did the model find?
            "recall_severe": recall_score(y_test, predicted, zero_division=0),
            # Of the accidents the model called severe, how many really were?
            "precision_severe": precision_score(y_test, predicted, zero_division=0),
        })
        # Rows are the true class, columns the predicted class, both in the order slight, severe
        matrices[name] = confusion_matrix(y_test, predicted, labels=[0, 1])
    return pd.DataFrame(rows), matrices


def top_features(pipeline, n=10):
    """The n features a trained Random Forest used most (columns feature, importance; all importances add up to 1)."""
    names = pipeline.named_steps["prepare"].get_feature_names_out()
    importances = pipeline.named_steps["model"].feature_importances_
    table = pd.DataFrame({"feature": names, "importance": importances})
    return table.sort_values("importance", ascending=False).head(n).reset_index(drop=True)


def main():
    """Train and test the models for the UK and France on the latest year, and print the results."""
    data = load_all()
    for country in CLASSIFIER_COUNTRIES:
        # One year only: the COVID years had unusual traffic and would mix two situations in one model
        rows = filter_year(data[country], LATEST_YEAR) if country in data else pd.DataFrame()
        if rows.empty:
            print(f"{country}: no data for {LATEST_YEAR}, skipped")
            continue
        X, y = make_dataset(rows)
        models = build_models()
        metrics, matrices = evaluate(models, X, y)

        print(f"\n=== {DISPLAY_NAMES[country]}, {LATEST_YEAR} ===")
        print(f"{len(X):,} accidents, {y.mean():.1%} of them severe (fatal or serious)\n")
        print(metrics.round(3).to_string(index=False))
        for name, matrix in matrices.items():
            print(f"\nConfusion matrix: {name}")
            print(pd.DataFrame(matrix, index=["really slight", "really severe"],
                               columns=["predicted slight", "predicted severe"]).to_string())
        print("\nTop 10 features (Random forest)")
        print(top_features(models["Random forest"]).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
