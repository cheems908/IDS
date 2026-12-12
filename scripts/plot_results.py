# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib==3.10.6"]
# ///
"""Build the four FlowLens figures from saved evaluation and validation results."""
import csv
import json
from collections import Counter
from math import ceil, isclose
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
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


def main():
    _, pooled, matrix, attacks, folds = read_results()
    OUT.mkdir(exist_ok=True)
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["Times New Roman", "STIXGeneral"],
        "font.size": 9, "axes.labelsize": 10, "legend.fontsize": 8.5,
        "axes.linewidth": .65, "hatch.linewidth": .45, "pdf.fonttype": 42,
        "xtick.major.width": .6, "ytick.major.width": .6, "ytick.major.size": 3,
        "savefig.dpi": 600, "savefig.facecolor": "white",
    })
    panels = [
        ("confusion_matrix", confusion, (matrix,)),
        ("model_performance", performance, (pooled, folds)),
        ("error_comparison", errors, (pooled,)),
        ("attack_detection_rates", detection, (attacks,)),
    ]
    meta = {"CreationDate": None, "Title": "Intrusion detection results"}
    summary = plt.figure(figsize=(8, 6))
    with PdfPages(OUT / "experiment_results.pdf", metadata=meta) as pdf:
        for i, (stem, draw, args) in enumerate(panels):
            fig = plt.figure(figsize=(4, 3))
            draw(fig, (0, 0, 1, 1), *args)
            fig.savefig(OUT / f"{stem}.png")
            fig.savefig(OUT / f"{stem}.pdf", metadata=meta)
            pdf.savefig(fig)
            plt.close(fig)
            x, y = (i % 2) / 2, (1 - i // 2) / 2
            draw(summary, (x, y, .5, .5), *args)
            summary.text(x + .014, y + .473, f"({chr(97+i)})", fontsize=11,
                         fontweight="bold", va="center")
    summary.savefig(OUT / "combined.pdf", metadata=meta)
    summary.savefig(OUT / "combined.png")
    plt.close(summary)
    print(f"Saved four plots and combined panels in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
