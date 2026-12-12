"""Fit the Task B models or the optional dashboard model on training data."""
import json, platform, importlib.metadata
import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.feature_selection import VarianceThreshold
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from .schema import ROOT, cli, load_config, save
from .prepare_data import sha

def random_forest_pipeline(seed):
    return make_pipeline(
        VarianceThreshold(),
        RandomForestClassifier(n_estimators=100, random_state=seed, n_jobs=-1),
    )


def logistic_regression_pipeline():
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))


def training_data():
    data = pd.read_csv(ROOT / "data/processed/train.csv")
    labels = data.pop("label")
    schema = json.loads((ROOT / "artifacts/feature_schema.json").read_text())
    return data[schema["features"]], labels


def fit_and_save(name, model, x, y):
    path = ROOT / f"artifacts/{name}.joblib"
    model.fit(x, y)
    joblib.dump(model, path)
    sample = x.head(10)
    np.testing.assert_array_equal(model.predict(sample), joblib.load(path).predict(sample))
    print(f"Saved {path.relative_to(ROOT).as_posix()} ({len(y)} training rows)")


def versions():
    return {p: importlib.metadata.version(p) for p in
            ("pandas", "numpy", "scikit-learn", "flask", "joblib", "pytest", "scipy")}


def train_logistic_regression():
    metadata = json.loads((ROOT / "artifacts/run_metadata.json").read_text())
    hashes = metadata["hashes"]
    if (metadata["python"] != platform.python_version() or metadata["versions"] != versions()
            or any(sha(ROOT / p) != digest for p, digest in hashes.items()
                   if p != "artifacts/logistic_regression.joblib")):
        raise SystemExit("Environment or inputs changed. Run python -m ids.train to rebuild all models.")
    fit_and_save("logistic_regression", logistic_regression_pipeline(), *training_data())
    path = "artifacts/logistic_regression.joblib"
    hashes[path] = sha(ROOT / path)
    save("artifacts/run_metadata.json", metadata)


def train(c):
    x, y = training_data()
    models = {
        "baseline": DummyClassifier(strategy="most_frequent"),
        "model": random_forest_pipeline(c["seed"]),
        "logistic_regression": logistic_regression_pipeline(),
    }
    for name, model in models.items():
        fit_and_save(name, model, x, y)
    audit = json.loads((ROOT / "results/data_audit.json").read_text())
    files = [f"artifacts/{name}.joblib" for name in models]
    files.extend(["artifacts/feature_schema.json", "data/processed/train.csv", "data/processed/test.csv"])
    save("artifacts/run_metadata.json", {
        "config": c, "python": platform.python_version(), "versions": versions(),
        "inputs": audit["files"],
        "model_parameters": models["model"].steps[-1][1].get_params(),
        "logistic_parameters": models["logistic_regression"].steps[-1][1].get_params(),
        "split": {s: audit[s] for s in ["train", "test"]},
        "hashes": {p: sha(ROOT / p) for p in files},
    })


if __name__ == "__main__":
    parser = cli(__doc__)
    parser.add_argument("--logistic-only", action="store_true", help="fit the dashboard's logistic regression model")
    args = parser.parse_args()
    if args.logistic_only:
        train_logistic_regression()
    else:
        train(load_config(args.config))
