"""Refittable Task B estimators and checks for the final training run."""
import warnings

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def majority_baseline():
    """Learn the most common label from the rows supplied to fit()."""
    return DummyClassifier(strategy="most_frequent")


def logistic_regression_pipeline():
    """Return a fresh scaler and classifier so each fold learns its own scale."""
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(solver="lbfgs", max_iter=1000),
    )


def fit_baseline_logistic(x, y, *, logistic_only=False):
    """Fit on the supplied training split. Never save an unconverged model."""
    y = np.asarray(y)
    if set(y) != {0, 1}:
        raise ValueError("Training labels must contain both 0 (normal) and 1 (attack)")

    models = {}
    if not logistic_only:
        baseline = majority_baseline().fit(x, y)
        # In a tie, most_frequent chooses the first class in sorted order.
        normal, attack = np.count_nonzero(y == 0), np.count_nonzero(y == 1)
        majority = int(attack > normal)
        if not np.all(baseline.predict(x) == majority):
            raise RuntimeError("Baseline predictions disagree with the training majority")
        print(f"Baseline: {normal} normal, {attack} attack, majority class {majority}")
        models["baseline"] = baseline

    pipeline = logistic_regression_pipeline()
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        pipeline.fit(x, y)
    classifier = pipeline[-1]
    print(f"Logistic regression: {classifier.solver} converged in "
          f"{classifier.n_iter_[0]} iterations (limit {classifier.max_iter})")
    models["logistic_regression"] = pipeline
    return models
