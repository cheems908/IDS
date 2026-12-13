"""Evaluate frozen models on the same test rows, without threshold selection."""
import json

import joblib
import pandas as pd
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score)

from .evaluation_plots import NAMES, coefficient_plot, comparison_plots
from .prepare_data import sha
from .schema import ROOT, cli, load_config, save


def ranking_counts(actual, scores):
    """Keep tied scores together so the plotting script needs no model dependencies."""
    tables = []
    for name, probabilities in scores.items():
        if name == "baseline":
            continue
        labels = pd.DataFrame({"tp": actual, "fp": 1 - actual})
        counts = labels.groupby(probabilities).sum().sort_index(ascending=False).cumsum()
        tables.append(counts.assign(model=name))
    return pd.concat(tables, ignore_index=True)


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


def format_summary(rows, n):
    """Keep the four coursework measures together in the terminal and saved text."""
    metrics = ("accuracy", "precision", "recall", "f1")
    lines = [f"Held-out test set ({n:,} rows, attack = 1)",
             f"{'Classifier':<22}{'Accuracy':>11}{'Precision':>11}{'Recall':>11}{'F1':>11}"]
    for row in rows:
        values = ["undefined" if key == "precision" and row["precision_undefined"]
                  else f"{row[key]:.2%}" for key in metrics]
        lines.append(f"{NAMES[row['model']]:<22}" + "".join(f"{v:>11}" for v in values))
    if any(r["precision_undefined"] for r in rows):
        lines.append("Precision is undefined when there are no predicted attacks.")
    forest = next(row for row in rows if row["model"] == "model")
    baseline = next(row for row in rows if row["model"] == "baseline")
    # 用 percentage points 比较两个分数，基线的 F1 可以为 0
    accuracy_gain = 100 * (forest["accuracy"] - baseline["accuracy"])
    f1_gain = 100 * (forest["f1"] - baseline["f1"])
    lines.append(f"Random forest minus baseline (percentage points): "
                 f"accuracy {accuracy_gain:+.2f}, F1 {f1_gain:+.2f}")
    (tn, fp), (fn, tp) = forest["matrix"]
    lines.extend(["", "Random forest (chosen classifier)",
                  f"{'Actual / predicted':<22}{'Normal':>11}{'Attack':>11}",
                  f"{'Normal':<22}{tn:>11,}{fp:>11,}",
                  f"{'Attack':<22}{fn:>11,}{tp:>11,}",
                  f"False alarms: {fp} of {tn+fp:,} normal records. "
                  f"Missed attacks: {fn} of {fn+tp:,} attacks."])
    return "\n".join(lines) + "\n"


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
    ranking_counts(actual, scores).to_csv(folder / "ranking_counts.csv", index=False)
    coefficients.to_csv(folder / "logistic_coefficients.csv", index=False)
    coefficient_plot(folder, coefficients)
    comparison_plots(folder, rows, actual, scores)
    summary = format_summary(rows, len(actual))
    (folder / "evaluation_summary.txt").write_text(summary)
    print(summary)


if __name__ == "__main__":
    evaluate(load_config(cli(__doc__).parse_args().config))
