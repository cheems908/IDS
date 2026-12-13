import json

import joblib
import numpy as np
import pandas as pd
import pytest

from ids.evaluate import by_label, summarize
from ids.schema import ROOT


def test_constant_baseline_ranking():
    result = summarize("baseline", [0, 0, 1], [0, 0, 0], [0, 0, 0])
    assert result["precision_undefined"]
    assert result["matrix"] == [[2, 0], [1, 0]]
    assert result["roc_auc"] == .5
    assert result["average_precision"] == pytest.approx(1/3)


def test_mismatched_manifest():
    with pytest.raises(ValueError, match="Manifest"):
        by_label(pd.DataFrame({"actual": [0, 1]}), pd.Series(["Bot", "BENIGN"]))


def test_saved_comparison_and_groups():
    results = ROOT / "results"
    rows = json.loads((results / "metrics.json").read_text())["comparison"]
    assert {r["model"] for r in rows} == {"baseline", "logistic_regression", "model"}
    groups = pd.read_csv(results / "by_label.csv")
    data = pd.read_csv(ROOT / "data/processed/test.csv")
    actual = data.pop("label")
    for row in rows:
        model = joblib.load(ROOT / "artifacts" / (row["model"] + ".joblib"))
        predicted = model.predict(data)
        subset = groups[groups.model == row["model"]]
        attacks = subset[subset.original_label != "BENIGN"]
        assert subset.support.sum() == len(actual)
        assert row["fn"] == (attacks.support - attacks.predicted_attack).sum() == sum(predicted < actual)
        assert row["fp"] == sum(predicted > actual)
        np.testing.assert_allclose(subset.rate, subset.predicted_attack / subset.support)
        if row["model"] == "logistic_regression":
            weights = pd.read_csv(results / "logistic_coefficients.csv").set_index("feature")
            logits = model[0].transform(data) @ weights.loc[data.columns, "coefficient"].values
            np.testing.assert_allclose(logits + model[-1].intercept_, model.decision_function(data))
