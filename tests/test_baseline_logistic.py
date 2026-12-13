"""Training-only checks for the two models supplied by team member 2."""
import json
import shutil

import joblib
import numpy as np
import pytest
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import StratifiedKFold, cross_validate

from ids import baseline_logistic, train
from ids.predict import predict_file
from ids.schema import ROOT, load_config


def test_baseline_learns_the_training_majority():
    x, y = train.training_data()
    majority = y.value_counts().idxmax()
    saved = joblib.load(ROOT / "artifacts/baseline.joblib")
    np.testing.assert_array_equal(saved.predict(x), np.full(len(y), majority))

    # The real split alone cannot distinguish a learned baseline from hard-coded 0.
    reversed_model = baseline_logistic.majority_baseline().fit(x, 1 - y)
    np.testing.assert_array_equal(reversed_model.predict(x), np.full(len(y), 1 - majority))


def test_scaler_uses_only_training_rows_in_every_fold():
    x, y = train.training_data()
    split = StratifiedKFold(n_splits=5, shuffle=True, random_state=load_config()["seed"])
    folds = list(split.split(x, y))
    result = cross_validate(
        train.logistic_regression_pipeline(), x, y, cv=folds,
        return_estimator=True, error_score="raise",
    )
    for i, ((fit, valid), pipeline) in enumerate(zip(folds, result["estimator"], strict=True), 1):
        scaler, classifier = pipeline[0], pipeline[-1]
        raw = x.iloc[fit].to_numpy()
        assert scaler.with_mean and scaler.with_std
        assert scaler.n_samples_seen_ == len(fit)
        np.testing.assert_allclose(scaler.mean_, raw.mean(axis=0), atol=1e-10)
        np.testing.assert_allclose(scaler.var_, raw.var(axis=0), atol=1e-10)
        assert classifier.n_iter_[0] < classifier.max_iter
        print(f"Fold {i}: {len(fit)} fit, {len(valid)} validation, "
              f"{len(scaler.mean_)} means and variances verified, "
              f"{classifier.n_iter_[0]} iterations")


def test_training_only_handoff(tmp_path, monkeypatch):
    # Deliberately omit test.csv, the forest, the audit and previous run metadata.
    for path in [train.SCHEMA_PATH, train.TRAIN_PATH]:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, target)
    monkeypatch.setattr(train, "ROOT", tmp_path)
    train.train_subset()
    x, _ = train.training_data()
    outputs = sorted(p.name for p in (tmp_path / "artifacts").glob("*.joblib"))
    assert outputs == ["baseline.joblib", "logistic_regression.joblib"]
    for name in outputs:
        restored = joblib.load(tmp_path / "artifacts" / name)
        assert list(restored.feature_names_in_) == list(x.columns)
        saved = joblib.load(ROOT / "artifacts" / name)
        np.testing.assert_array_equal(restored.predict(x), saved.predict(x))


def test_saved_logistic_predictions_are_binary():
    result = predict_file(
        ROOT / "data/demo/demo.csv", ROOT / "artifacts/logistic_regression.joblib",
        ROOT / train.SCHEMA_PATH,
    )
    predictions = [row["prediction"] for row in result["records"]]
    assert len(predictions) == result["total"] == 150
    assert set(predictions) == {0, 1}
    print(f"Demo: {result['normal']} normal, {result['attack']} attack")


def test_nonconvergence_stops_training(monkeypatch):
    x, y = train.training_data()
    pipeline = baseline_logistic.logistic_regression_pipeline()
    pipeline[-1].set_params(max_iter=1)
    monkeypatch.setattr(baseline_logistic, "logistic_regression_pipeline", lambda: pipeline)
    with pytest.raises(ConvergenceWarning):
        baseline_logistic.fit_baseline_logistic(x, y)


def test_saved_training_details_match_models():
    metadata = json.loads((ROOT / train.METADATA_PATH).read_text())
    logistic = joblib.load(ROOT / "artifacts/logistic_regression.joblib")
    x, y = train.training_data()
    assert metadata["baseline_majority_class"] == y.value_counts().idxmax()
    assert metadata["baseline_parameters"]["strategy"] == "most_frequent"
    assert metadata["logistic_iterations"] == logistic[-1].n_iter_[0]
    assert logistic[0].n_samples_seen_ == len(x)
    np.testing.assert_allclose(logistic[0].mean_, x.mean(axis=0), atol=1e-10)
