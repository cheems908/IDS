"""Compare random forest and logistic regression on shared training folds."""
import platform
from importlib.metadata import version

import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score, recall_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from .prepare_data import sha
from .schema import ROOT, cli, load_config, save
from .train import logistic_regression_pipeline, random_forest_pipeline, training_data


def score(actual, predicted):
    tn, fp, fn, tp = confusion_matrix(actual, predicted, labels=[0, 1]).ravel()
    return {
        "f1": float(f1_score(actual, predicted, pos_label=1, zero_division=0)),
        "recall": float(recall_score(actual, predicted, pos_label=1, zero_division=0)),
        "false_positives": int(fp),
        "true_negatives": int(tn),
        "false_negatives": int(fn),
        "true_positives": int(tp),
    }


def compare(config):
    train_path = ROOT / "data/processed/train.csv"
    x, y = training_data()

    seed = config["seed"]
    split = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    folds = list(split.split(x, y))
    models = {
        "Random Forest": random_forest_pipeline(seed),
        "Logistic Regression": logistic_regression_pipeline(),
    }

    models_results = []
    for name, model in models.items():
        predicted = cross_val_predict(model, x, y, cv=folds)
        fold_results = [
            {"fold": number, **score(y.iloc[validation], predicted[validation])}
            for number, (_, validation) in enumerate(folds, 1)
        ]
        models_results.append(
            {
                "model": name,
                "out_of_fold": score(y, predicted),
                "folds": fold_results,
            }
        )

    save(
        "results/cross_validation.json",
        {
            "data": "data/processed/train.csv",
            "data_sha256": sha(train_path),
            "training_rows": len(y),
            "normal_rows": int(y.eq(0).sum()),
            "attack_rows": int(y.eq(1).sum()),
            "positive_label": 1,
            "folds": split.n_splits,
            "seed": seed,
            "python": platform.python_version(),
            "versions": {p: version(p) for p in ("pandas", "scikit-learn", "numpy")},
            "models": models_results,
        },
    )
    summary = [
        {"model": result["model"], **result["out_of_fold"]} for result in models_results
    ]
    print(pd.DataFrame(summary).to_string(index=False))


if __name__ == "__main__":
    compare(load_config(cli(__doc__).parse_args().config))
