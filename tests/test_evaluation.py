import json

import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.model_selection import StratifiedKFold

from ids.evaluate import by_label, ranking_counts, summarize
from ids.prepare_data import sha
from ids.schema import ROOT


def test_constant_baseline_ranking():
    result = summarize("baseline", [0, 0, 1], [0, 0, 0], [0, 0, 0])
    assert result["precision_undefined"]
    assert result["matrix"] == [[2, 0], [1, 0]]
    assert result["roc_auc"] == .5
    assert result["average_precision"] == pytest.approx(1/3)


def test_ranking_keeps_ties_together_in_descending_order():
    actual = pd.Series([0, 1, 0, 1])
    scores = {"model": np.array([.5, .9, .1, .5]), "baseline": np.zeros(4)}
    counts = ranking_counts(actual, scores)
    assert counts.model.tolist() == ["model"] * 3
    assert counts[["tp", "fp"]].values.tolist() == [[1, 0], [2, 1], [2, 2]]


def test_mismatched_manifest():
    with pytest.raises(ValueError, match="Manifest"):
        by_label(pd.DataFrame({"actual": [0, 1]}), pd.Series(["Bot", "BENIGN"]))


def check_oof_scores(rows, model_name, saved):
    attack = rows["actual"] == 1
    alert = rows[model_name] == 1
    tp = int((attack & alert).sum())
    fp = int((~attack & alert).sum())
    fn = int((attack & ~alert).sum())
    tn = int((~attack & ~alert).sum())

    assert (tn, fp, fn, tp) == (saved["true_negatives"], saved["false_positives"],
                                saved["false_negatives"], saved["true_positives"])
    assert saved["recall"] == pytest.approx(tp / (tp + fn))
    assert saved["f1"] == pytest.approx(2 * tp / (2 * tp + fp + fn))


def test_oof_rows_match_folds_and_scores():
    results = ROOT / "results"
    report = json.loads((results / "cross_validation.json").read_text())
    train_path = ROOT / "data/processed/train.csv"
    assert report["data_sha256"] == sha(train_path)
    labels = pd.read_csv(train_path, usecols=["label"])["label"]
    rows = pd.read_csv(results / "oof_predictions.csv")
    np.testing.assert_array_equal(rows["train_row"], range(1, len(labels) + 1))
    np.testing.assert_array_equal(rows["actual"], labels)

    # 从 seed 重建五折，两个模型都要使用同一批 validation rows
    split = StratifiedKFold(n_splits=5, shuffle=True, random_state=report["seed"])
    for number, (_, valid) in enumerate(split.split(rows, labels), 1):
        np.testing.assert_array_equal(np.flatnonzero(rows["fold"] == number), valid)

    assert {entry["model"] for entry in report["models"]} == {"Random Forest", "Logistic Regression"}
    for entry in report["models"]:
        name = entry["model"]
        assert rows[name].isin([0, 1]).all()
        check_oof_scores(rows, name, entry["out_of_fold"])
        assert [fold["fold"] for fold in entry["folds"]] == list(range(1, 6))
        for fold in entry["folds"]:
            check_oof_scores(rows[rows["fold"] == fold["fold"]], name, fold)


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
