"""Evaluate frozen models on the same test rows, without threshold selection."""
import json

import joblib
import pandas as pd
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score)

from .evaluation_plots import NAMES, coefficient_plot, comparison_plots
from .prepare_data import sha
from .schema import ROOT, cli, load_config, save


def summarize(name, actual, prediction, scores):
    matrix = confusion_matrix(actual, prediction, labels=[0, 1])
    return dict(model=name, accuracy=accuracy_score(actual, prediction),
                precision=precision_score(actual, prediction, zero_division=0),
                recall=recall_score(actual, prediction), f1=f1_score(actual, prediction),
                precision_undefined=bool(matrix[:, 1].sum() == 0),
                fp=int(matrix[0, 1]), fn=int(matrix[1, 0]),
                roc_auc=roc_auc_score(actual, scores),
                average_precision=average_precision_score(actual, scores),
                matrix=matrix.tolist())


def by_label(output, labels):
    if labels.isna().any() or not labels.ne("BENIGN").astype(int).equals(output.actual):
        raise ValueError("Manifest labels do not match test rows")
    rows = []
    for label, group in output.groupby(labels):
        for name in NAMES:
            rows.append(dict(original_label=label, model=name, support=len(group),
                             predicted_attack=int(group[name].sum()),
                             measure="false_positive_rate" if label == "BENIGN" else "recall",
                             rate=float(group[name].mean())))
    return rows


def evaluate(config):
    metadata = json.loads((ROOT / "artifacts/run_metadata.json").read_text())
    for path, expected in metadata["hashes"].items():
        if sha(ROOT / path) != expected:
            raise ValueError(f"Stale experiment artifact: {path}")
    folder = ROOT / "results"
    data = pd.read_csv(ROOT / "data/processed/test.csv")
    actual = data.pop("label")
    output = pd.DataFrame({"actual": actual})
    manifest = pd.read_csv(ROOT / "data/processed/manifest.csv")
    manifest = manifest.loc[manifest.split == "test"].reset_index(drop=True)
    rows, scores = [], {}
    for name in NAMES:
        estimator = joblib.load(ROOT / f"artifacts/{name}.joblib")
        output[name] = estimator.predict(data)
        scores[name] = estimator.predict_proba(data)[:, list(estimator.classes_).index(1)]
        rows.append(summarize(name, actual, output[name], scores[name]))
        if name == "logistic_regression":
            coefficients = pd.DataFrame({"feature": estimator.feature_names_in_,
                                         "coefficient": estimator[-1].coef_[0]})
    diagnostics = by_label(output, manifest.original_label)
    errors, details = [], []
    for i in output.index[actual != output.model]:
        source = manifest.iloc[i]
        errors.append(dict(record_number=int(i+1), actual=int(actual[i]), prediction=int(output.model[i])))
        details.append(dict(record_number=int(i+1), kind="false positive" if actual[i] == 0 else "false negative",
                            original_label=source.original_label, source=source.source,
                            source_row=int(source.source_row), destination_port=float(data.iloc[i]["Destination Port"]),
                            flow_duration=float(data.iloc[i]["Flow Duration"])))
    forest = next(row for row in rows if row["model"] == "model")
    save("results/metrics.json", dict(comparison=rows, confusion_matrix=forest["matrix"],
         axes="rows actual [0,1]; columns predicted [0,1]",
         undefined_convention="Undefined precision stored as 0 and flagged.", errors=errors))
    save("results/error_analysis.json", details)
    save("results/attack_diagnostics.json", [dict(original_label=r["original_label"], support=r["support"],
         predicted_attack=r["predicted_attack"]) for r in diagnostics if r["model"] == "model"])
    pd.DataFrame(diagnostics).to_csv(folder / "by_label.csv", index=False)
    table = pd.DataFrame(rows).drop(columns="matrix")
    table.to_csv(folder / "comparison.csv", index=False)
    output.to_csv(folder / "predictions.csv", index=False)
    coefficients.to_csv(folder / "logistic_coefficients.csv", index=False)
    coefficient_plot(folder, coefficients)
    comparison_plots(folder, rows, actual, scores)
    summary = table.to_string(index=False) + "\nMatrices: actual rows, predicted columns (normal, attack)\n"
    summary += "".join(f'{NAMES[r["model"]]}: {r["matrix"]}\n' for r in rows)
    (folder / "evaluation_summary.txt").write_text(summary)
    print(summary)


if __name__ == "__main__":
    evaluate(load_config(cli(__doc__).parse_args().config))
