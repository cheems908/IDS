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


def train_logistic_regression():
    features, labels = training_data()
    model = logistic_regression_pipeline().fit(features, labels)
    path = ROOT / "artifacts/logistic_regression.joblib"
    joblib.dump(model, path)
    print(f"Saved {path.relative_to(ROOT)}")


def train(c):
    x, y = training_data()
    for name,model in [("baseline",DummyClassifier(strategy="most_frequent")),("model",random_forest_pipeline(c["seed"]))]:
        model.fit(x,y); path=ROOT/f"artifacts/{name}.joblib"; joblib.dump(model,path)
        assert np.array_equal(model.predict(x.head(10)),joblib.load(path).predict(x.head(10)))
    audit=json.loads((ROOT/"results/data_audit.json").read_text())
    save("artifacts/run_metadata.json",dict(config=c,python=platform.python_version(),versions={p:importlib.metadata.version(p) for p in ["pandas","numpy","scikit-learn","flask","joblib","pytest"]},inputs=audit["files"],model_parameters=joblib.load(ROOT/"artifacts/model.joblib").steps[-1][1].get_params(),split={s:audit[s] for s in ["train","test"]},hashes={p:sha(ROOT/p) for p in ["artifacts/model.joblib","artifacts/baseline.joblib","artifacts/feature_schema.json","data/processed/train.csv","data/processed/test.csv"]}))
    print("Saved fitted baseline, pipeline and linked metadata")
if __name__ == "__main__":
    parser = cli(__doc__)
    parser.add_argument("--logistic-only", action="store_true", help="fit the dashboard's logistic regression model")
    args = parser.parse_args()
    if args.logistic_only:
        train_logistic_regression()
    else:
        train(load_config(args.config))
