"""Explore logistic thresholds on out-of-fold training scores only."""
import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from .compare_models import score
from .schema import ROOT, cli, load_config
from .train import logistic_regression_pipeline, training_data


def experiment(seed):
    x, y = training_data()
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    probabilities = cross_val_predict(logistic_regression_pipeline(), x, y, cv=folds,
                                      method="predict_proba")[:, 1]
    table = pd.DataFrame([{"threshold": t, **score(y, probabilities >= t)}
                          for t in (.3, .4, .5, .6, .7)])
    table.to_csv(ROOT / "results/thresholds_oof.csv", index=False)
    print(table.to_string(index=False))
    print("Best training OOF F1 threshold:", table.loc[table.f1.idxmax(), "threshold"])


if __name__ == "__main__":
    experiment(load_config(cli(__doc__).parse_args().config)["seed"])
