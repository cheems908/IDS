"""Train all Task B models or rebuild the baseline and logistic regression."""
import importlib.metadata
import json
import platform
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import VarianceThreshold
from sklearn.pipeline import make_pipeline

# Keep the factory available to the shared cross-validation entry point.
from .baseline_logistic import fit_baseline_logistic, logistic_regression_pipeline
from .prepare_data import sha
from .schema import ROOT, cli, load_config, save


TRAIN_PATH = "data/processed/train.csv"
SCHEMA_PATH = "artifacts/feature_schema.json"
METADATA_PATH = "artifacts/run_metadata.json"


def random_forest_pipeline(seed):
    return make_pipeline(
        VarianceThreshold(),
        RandomForestClassifier(n_estimators=100, random_state=seed, n_jobs=-1),
    )


def training_data():
    data = pd.read_csv(ROOT / TRAIN_PATH)
    labels = data.pop("label")
    schema = json.loads((ROOT / SCHEMA_PATH).read_text())
    return data[schema["features"]], labels


def save_models(models, x):
    """Check every training prediction before replacing any saved model."""
    with TemporaryDirectory(dir=ROOT / "artifacts") as staging:
        for name, model in models.items():
            path = Path(staging) / f"{name}.joblib"
            joblib.dump(model, path)
            predictions = joblib.load(path).predict(x)
            if predictions.shape != (len(x),) or not np.isin(predictions, [0, 1]).all():
                raise ValueError(f"{name} did not return one binary prediction per row")
            np.testing.assert_array_equal(predictions, model.predict(x))
        for name in models:
            filename = f"{name}.joblib"
            (Path(staging) / filename).replace(ROOT / "artifacts" / filename)
            print(f"Saved artifacts/{filename} ({len(x)} training rows, reload verified)")


def versions():
    return {p: importlib.metadata.version(p) for p in
            ("pandas", "numpy", "scikit-learn", "flask", "joblib", "pytest", "scipy")}


def record_models(metadata, models):
    logistic = models["logistic_regression"][-1]
    metadata["logistic_parameters"] = logistic.get_params()
    metadata["logistic_iterations"] = int(logistic.n_iter_[0])
    if "baseline" in models:
        baseline = models["baseline"]
        metadata["baseline_parameters"] = baseline.get_params()
        metadata["baseline_majority_class"] = int(baseline.classes_[baseline.class_prior_.argmax()])
    for name in models:
        path = f"artifacts/{name}.joblib"
        metadata["hashes"][path] = sha(ROOT / path)
    save(METADATA_PATH, metadata)


def train_subset(*, logistic_only=False):
    """Support a training-only handoff without requiring the forest or test CSV."""
    metadata = None
    if logistic_only or (ROOT / METADATA_PATH).exists():
        metadata = json.loads((ROOT / METADATA_PATH).read_text())
        hashes = metadata["hashes"]
        paths = [SCHEMA_PATH, TRAIN_PATH]
        if logistic_only:
            paths = [p for p in hashes if p != "artifacts/logistic_regression.joblib"]
        if (metadata["python"] != platform.python_version() or metadata["versions"] != versions()
                or any(sha(ROOT / p) != hashes[p] for p in paths)):
            raise SystemExit("Environment or inputs changed. Run python -m ids.train to rebuild all models.")
    x, y = training_data()
    models = fit_baseline_logistic(x, y, logistic_only=logistic_only)
    save_models(models, x)
    if metadata is not None:
        record_models(metadata, models)


def train(c):
    x, y = training_data()
    models = fit_baseline_logistic(x, y)
    models["model"] = random_forest_pipeline(c["seed"]).fit(x, y)
    save_models(models, x)
    audit = json.loads((ROOT / "results/data_audit.json").read_text())
    files = [SCHEMA_PATH, TRAIN_PATH, "data/processed/test.csv"]
    record_models({
        "config": c, "python": platform.python_version(), "versions": versions(),
        "inputs": audit["files"],
        "model_parameters": models["model"].steps[-1][1].get_params(),
        "split": {s: audit[s] for s in ["train", "test"]},
        "hashes": {p: sha(ROOT / p) for p in files},
    }, models)


if __name__ == "__main__":
    parser = cli(__doc__)
    subset = parser.add_mutually_exclusive_group()
    subset.add_argument("--baseline-logistic", action="store_true",
                        help="fit the majority baseline and logistic regression only")
    subset.add_argument("--logistic-only", action="store_true",
                        help="fit only the dashboard's logistic regression model")
    args = parser.parse_args()
    if args.baseline_logistic or args.logistic_only:
        train_subset(logistic_only=args.logistic_only)
    else:
        train(load_config(args.config))
