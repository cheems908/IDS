# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib==3.10.6"]
# ///
"""Build both four-panel FlowLens figures from saved evaluation and validation results."""
import csv
import json
from collections import Counter
from math import ceil, isclose
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUT = RESULTS / "figures"
MODELS = {"Random Forest": "#3776A6", "Logistic Regression": "#B85810"}
COUNTS = ("true_negatives", "false_positives", "false_negatives", "true_positives")


def scores(counts):
    tn, fp, fn, tp = (counts[key] for key in COUNTS)
    return {
        "Accuracy": (tn + tp) / (tn + fp + fn + tp),
        "Precision": tp / (tp + fp) if tp + fp else 0,
        "Recall": tp / (tp + fn),
        "F1 score": 2 * tp / (2 * tp + fp + fn),
    }


def read_results():
    def read(name):
        return json.loads((RESULTS / name).read_text(encoding="utf-8"))

    cv = read("cross_validation.json")
    pooled = {}
    for entry in cv["models"]:
        counts = entry["out_of_fold"]
        if len(entry["folds"]) != cv["folds"] or any(
            sum(fold[k] for fold in entry["folds"]) != counts[k] for k in COUNTS
        ):
            raise ValueError("Fold totals disagree with pooled counts")
        rates = scores(counts)
        if (counts["true_negatives"] + counts["false_positives"] != cv["normal_rows"]
                or counts["true_positives"] + counts["false_negatives"] != cv["attack_rows"]
                or not isclose(rates["F1 score"], counts["f1"])
                or not isclose(rates["Recall"], counts["recall"])):
            raise ValueError("Cross-validation scores or class totals disagree")
        pooled[entry["model"]] = counts
    if (pooled.keys() != MODELS.keys() or cv["positive_label"] != 1
            or cv["normal_rows"] + cv["attack_rows"] != cv["training_rows"]):
        raise ValueError("Unexpected cross-validation setup")

    matrix = read("metrics.json")["confusion_matrix"]
    diagnostics = read("attack_diagnostics.json")
    with (RESULTS / "predictions.csv").open(newline="", encoding="utf-8") as f:
        pairs = [(int(r["actual"]), int(r["model"])) for r in csv.DictReader(f)]
    with (ROOT / "data/processed/manifest.csv").open(newline="", encoding="utf-8") as f:
        labels = [r["original_label"] for r in csv.DictReader(f) if r["split"] == "test"]
    observed = Counter(pairs)
    if matrix != [[observed[i, j] for j in range(2)] for i in range(2)]:
        raise ValueError("Confusion matrix disagrees with held-out predictions")
    by_type = Counter()
    for label, (actual, prediction) in zip(labels, pairs, strict=True):
        if actual != int(label != "BENIGN") or prediction not in (0, 1):
            raise ValueError("Invalid prediction or test manifest order")
        by_type[label, prediction] += 1
    if set(labels) != {d["original_label"] for d in diagnostics}:
        raise ValueError("Missing class diagnostics")
    for d in diagnostics:
        name = d["original_label"]
        if (d["support"] != by_type[name, 0] + by_type[name, 1]
                or d["predicted_attack"] != by_type[name, 1]):
            raise ValueError(f"Check held-out counts for {name}")
    attacks = [d for d in diagnostics if d["original_label"] != "BENIGN"]
    folds = {m["model"]: m["folds"] for m in cv["models"]}
    return cv, pooled, matrix, attacks, folds


def confusion(fig, rect, matrix):
    x, y, w, h = rect
    # The two classes have different support. Encode row percentages, not counts.
    fractions = [[n / sum(row) for n in row] for row in matrix]
    ax = fig.add_axes([x + .208*w, y + .192*h, .56*w, .758*h])
    mesh = ax.pcolormesh([0, 1, 2], [0, 1, 2], fractions, cmap="Blues",
                         vmin=0, vmax=1, edgecolors="white", linewidth=.6)
    ax.invert_yaxis()
    ax.set_aspect("equal")
    ax.set_xticks([.5, 1.5], ["Normal", "Attack"])
    ax.set_yticks([.5, 1.5], ["Normal", "Attack"])
    ax.tick_params(length=0)
    ax.set_xlabel("Predicted class")
    ax.set_ylabel("Actual class")
    for i, row in enumerate(matrix):
        for j, n in enumerate(row):
            rate = fractions[i][j]
            ax.text(j + .5, i + .5, f"{n:,}\n({rate:.2%})", ha="center", va="center",
                    fontsize=10, color="white" if rate > .55 else "black")
    cax = fig.add_axes([x + .802*w, y + .192*h, .03*w, .758*h])
    cb = fig.colorbar(mesh, cax=cax, ticks=[0, .25, .5, .75, 1], format=PercentFormatter(1, 0))
    cb.ax.tick_params(labelsize=8, length=2.5)


def axes(fig, rect, *, legend=False):
    x, y, w, h = rect
    ax = fig.add_axes([x + .158*w, y + .148*h, .80*w, (.682 if legend else .784)*h])
    ax.tick_params(axis="x", length=0, pad=5)
    ax.spines[["top", "right"]].set_visible(False)
    return ax


def model_legend(ax):
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.025), ncol=2, frameon=False,
              handlelength=1.4, handletextpad=.45, columnspacing=1.4, borderaxespad=0)


def performance(fig, rect, pooled, folds):
    ax = axes(fig, rect, legend=True)
    keys = list(scores(pooled["Random Forest"]))
    low = 100
    for (name, color), marker, offset in zip(MODELS.items(), ("o", "s"), (-.145, .145)):
        rates = scores(pooled[name])
        runs = [scores(row) for row in folds[name]]
        xx = [i + offset for i in range(len(keys))]
        yy = [rates[k] * 100 for k in keys]
        # Each point is a pooled score. Whiskers extend to the observed fold extrema.
        minima = [100 * min(r[k] for r in runs) for k in keys]
        maxima = [100 * max(r[k] for r in runs) for k in keys]
        low = min(low, *minima)
        ax.errorbar(xx, yy, yerr=[[p - a for p, a in zip(yy, minima)],
                                  [b - p for p, b in zip(yy, maxima)]],
                    fmt=marker, ms=4.7, color=color, capsize=3, elinewidth=.95,
                    mfc=color if marker == "o" else "white", mew=1, label=name)
    ax.set_xlim(-.52, len(keys) - .48)
    ax.set_xticks(range(len(keys)), keys)
    step = max(1, ceil((100 - low) / 5))
    ax.set_yticks(range(100 - step * 5, 101, step))
    ax.set_ylim(100 - step * 5, 100 + .32 * step)
    ax.set_ylabel("Score (%)")
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=".87", linewidth=.4, linestyle="--")
    model_legend(ax)


def errors(fig, rect, pooled):
    ax = axes(fig, rect, legend=True)
    peak = 0
    for (name, color), offset, hatch in zip(MODELS.items(), (-.165, .165), ("", "///")):
        row = pooled[name]
        counts = [row["false_positives"], row["false_negatives"]]
        peak = max(peak, *counts)
        bars = ax.bar([offset, 1 + offset], counts, width=.30, label=name,
                      color=color if not hatch else "#F6D8BB", hatch=hatch,
                      edgecolor="#202020", linewidth=.6)
        ax.bar_label(bars, padding=2, fontsize=8.5)
    ax.set_xticks([0, 1], ["False positives", "False negatives"])
    ax.set_xlim(-.56, 1.56)
    ax.set_ylim(0, max(5, peak * 1.18))
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(nbins=5, integer=True))
    ax.set_ylabel("Number of errors")
    model_legend(ax)


def detection(fig, rect, attacks):
    ax = axes(fig, rect)
    rows = sorted(attacks, key=lambda d: -d["support"])
    rates = [100 * d["predicted_attack"] / d["support"] for d in rows]
    x = range(len(rows))
    bars = ax.bar(x, rates, width=.56, facecolor=MODELS["Random Forest"],
                  edgecolor="#202020", linewidth=.6)
    ax.bar_label(bars, labels=[f"{d['predicted_attack']}/{d['support']}" for d in rows],
                 padding=2.5, fontsize=9)
    ax.set_ylim(0, 115)
    ax.set_yticks(range(0, 101, 25))
    ax.set_xlim(-.6, len(rows) - .4)
    ax.set_xticks(x, [d["original_label"] for d in rows])
    ax.set_ylabel("Detection rate (%)")


def read_task_b(cv, matrix):
    def read_csv(name):
        with (RESULTS / name).open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    metrics = {r["model"]: r for r in read_csv("comparison.csv")}
    negatives, positives = map(sum, matrix)
    counts = read_csv("ranking_counts.csv")
    curves = {}
    for name, key in zip(MODELS, ("model", "logistic_regression")):
        # One point per distinct score, in descending score order.
        points = [(int(r["fp"]), int(r["tp"])) for r in counts if r["model"] == key]
        if not points or points[-1] != (negatives, positives):
            raise ValueError(f"Check test class totals for {name}")
        roc, pr = [(0, 0)], [(0, 100)]
        auc = ap = 0.
        last_fp = last_tp = 0
        for fp, tp in points:
            if fp < last_fp or tp < last_tp or (fp, tp) == (last_fp, last_tp):
                raise ValueError(f"Invalid rank order for {name}")
            precision = tp / (tp + fp)
            recall = tp / positives
            roc.append((100 * fp / negatives, 100 * recall))
            pr.append((100 * recall, 100 * precision))
            auc += (fp - last_fp) * (tp + last_tp) / (2 * positives * negatives)
            ap += (tp - last_tp) * precision / positives
            last_fp, last_tp = fp, tp
        if not (isclose(auc, float(metrics[key]["roc_auc"])) and
                isclose(ap, float(metrics[key]["average_precision"]))):
            raise ValueError(f"Ranking metrics disagree for {name}")
        curves[name] = {"ROC": (roc, auc), "PR": (pr, ap)}

    weights = [(r["feature"], float(r["coefficient"])) for r in read_csv("logistic_coefficients.csv")]
    trials = []
    for row in read_csv("thresholds_oof.csv"):
        counts = {k: int(row[k]) for k in COUNTS}
        rates = scores(counts)
        if (counts["true_positives"] + counts["false_negatives"] != cv["attack_rows"]
                or counts["true_negatives"] + counts["false_positives"] != cv["normal_rows"]
                or not isclose(rates["F1 score"], float(row["f1"]))
                or not isclose(rates["Recall"], float(row["recall"]))):
            raise ValueError("Check training threshold totals and scores")
        trials.append((float(row["threshold"]), rates))
    return curves, weights, sorted(trials)


def ranking(fig, rect, curves, kind):
    ax = axes(fig, rect, legend=True)
    roc = kind == "ROC"
    zoom = ax.inset_axes([.32, .28, .48, .47])
    for name, color in MODELS.items():
        points, _ = curves[name][kind]
        style = "-" if name == "Random Forest" else "--"
        for target in (ax, zoom):
            target.plot(*zip(*points), color=color, ls=style, lw=1.15, label=name,
                        drawstyle="default" if roc else "steps-pre")
    ticks = range(0, 101, 20)
    ax.set(xticks=ticks, yticks=ticks, xlim=(0, 101), ylim=(0, 102),
           xlabel="False positive rate (%)" if roc else "Recall (%)",
           ylabel="True positive rate (%)" if roc else "Precision (%)")
    ax.grid(color=".87", lw=.4, ls="--")
    ax.set_axisbelow(True)
    zoom.set_xticks([0, 5, 10] if roc else [90, 95, 100])
    zoom.set_yticks([90, 95, 100])
    zoom.set(xlim=(0, 10) if roc else (90, 100), ylim=(90, 100.6))
    zoom.tick_params(labelsize=7.5, length=2, pad=2)
    zoom.grid(color=".87", lw=.4, ls="--")
    for spine in zoom.spines.values():
        spine.set_color(".5")
        spine.set_linewidth(.45)
    for i, (name, color) in enumerate(MODELS.items()):
        metric = "AUC" if roc else "AP"
        ax.text(.06 + i * .50, .055, f"{metric} = {curves[name][kind][1]:.5f}",
                color=color, transform=ax.transAxes, fontsize=9)
    model_legend(ax)


def coefficients(fig, rect, weights):
    x, y, w, h = rect
    ax = fig.add_axes([x + .381*w, y + .148*h, .577*w, .784*h])
    ranked = sorted(weights, key=lambda pair: pair[1], reverse=True)
    selected = ranked[:4] + ranked[-4:]
    for i, (_, value) in enumerate(selected):
        ax.barh(i, value, height=.61, color="#F6D8BB" if value > 0 else "#3776A6",
                hatch="///" if value > 0 else "", edgecolor="#202020", linewidth=.6)
        ax.annotate(f"{value:+.2f}", (value, i), xytext=(3 if value > 0 else -3, 0),
                    textcoords="offset points", ha="left" if value > 0 else "right",
                    va="center", fontsize=8)
    ax.set_yticks(range(len(selected)), [name for name, _ in selected], fontsize=8.5)
    ax.tick_params(axis="y", length=0)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.axvline(0, color="black", lw=.65)
    ax.invert_yaxis()
    ax.margins(x=.26, y=.045)
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(nbins=6, integer=True))
    ax.set_xlabel("Standardized coefficient")


def thresholds(fig, rect, trials):
    ax = axes(fig, rect, legend=True)
    for key, color, marker, style in [("Precision", "#3776A6", "o", "-"),
                                      ("Recall", "#B85810", "s", "--"),
                                      ("F1 score", "#333333", "^", ":")]:
        ax.plot([t for t, _ in trials], [100 * row[key] for _, row in trials],
                ls=style, lw=1, marker=marker, ms=4.5, color=color,
                mfc="white" if marker == "s" else color, label=key)
    ax.set_xticks([t for t, _ in trials])
    ax.set(xlabel="Decision threshold", ylabel="Score (%)")
    ax.margins(y=.12)
    ax.grid(axis="y", color=".87", linewidth=.4, linestyle="--")
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.025), ncol=3, frameon=False,
              handlelength=1.6, handletextpad=.45, columnspacing=1.4, borderaxespad=0)


def render(panels, filename):
    summary = plt.figure(figsize=(8, 6))
    for i, (stem, draw, args) in enumerate(panels):
        fig = plt.figure(figsize=(4, 3))
        draw(fig, (0, 0, 1, 1), *args)
        fig.savefig(OUT / f"{stem}.png")
        plt.close(fig)
        x, y = (i % 2) / 2, (1 - i // 2) / 2
        draw(summary, (x, y, .5, .5), *args)
        summary.text(x + .014, y + .473, f"({chr(97+i)})", fontsize=11,
                     fontweight="bold", va="center")
    summary.savefig(OUT / filename)
    plt.close(summary)


def main():
    cv, pooled, matrix, attacks, folds = read_results()
    curves, weights, trials = read_task_b(cv, matrix)
    OUT.mkdir(exist_ok=True)
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["STIXGeneral"],
        "font.size": 9, "axes.labelsize": 10, "legend.fontsize": 8.5,
        "axes.linewidth": .65, "hatch.linewidth": .45,
        "xtick.major.width": .6, "ytick.major.width": .6, "ytick.major.size": 3,
        "savefig.dpi": 600, "savefig.facecolor": "white",
    })
    panels = [
        ("confusion_matrix", confusion, (matrix,)),
        ("model_performance", performance, (pooled, folds)),
        ("error_comparison", errors, (pooled,)),
        ("attack_detection_rates", detection, (attacks,)),
    ]
    render(panels, "combined.png")
    render([
        ("roc_curve", ranking, (curves, "ROC")),
        ("precision_recall_curve", ranking, (curves, "PR")),
        ("logistic_coefficients", coefficients, (weights,)),
        ("threshold_scores", thresholds, (trials,)),
    ], "combined_task_b.png")
    print(f"Saved both figures and their individual panels in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
