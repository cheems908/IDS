"""Fit baseline and forest using training data only."""
import json, platform, importlib.metadata
import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.feature_selection import VarianceThreshold
from .schema import ROOT, cli, load_config, save
from .prepare_data import sha

def random_forest_pipeline(seed):
    return make_pipeline(
        VarianceThreshold(),
        RandomForestClassifier(n_estimators=100, random_state=seed, n_jobs=-1),
    )

def train(c):
    d=pd.read_csv(ROOT/"data/processed/train.csv"); y=d.pop("label")
    schema=json.loads((ROOT/"artifacts/feature_schema.json").read_text()); x=d[schema["features"]]
    for name,model in [("baseline",DummyClassifier(strategy="most_frequent")),("model",random_forest_pipeline(c["seed"]))]:
        model.fit(x,y); path=ROOT/f"artifacts/{name}.joblib"; joblib.dump(model,path)
        assert np.array_equal(model.predict(x.head(10)),joblib.load(path).predict(x.head(10)))
    audit=json.loads((ROOT/"results/data_audit.json").read_text())
    save("artifacts/run_metadata.json",dict(config=c,python=platform.python_version(),versions={p:importlib.metadata.version(p) for p in ["pandas","numpy","scikit-learn","flask","joblib","pytest"]},inputs=audit["files"],model_parameters=joblib.load(ROOT/"artifacts/model.joblib").steps[-1][1].get_params(),split={s:audit[s] for s in ["train","test"]},hashes={p:sha(ROOT/p) for p in ["artifacts/model.joblib","artifacts/baseline.joblib","artifacts/feature_schema.json","data/processed/train.csv","data/processed/test.csv"]}))
    print("Saved fitted baseline, pipeline and linked metadata")
if __name__=="__main__": train(load_config(cli(__doc__).parse_args().config))
