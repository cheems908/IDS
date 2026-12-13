# FlowLens | Offline intrusion detection

FlowLens classifies saved network flows as **normal (0)** or **attack (1)** and displays the predictions in a local Flask dashboard. The project includes trained models, a label-free demo and the data splits used for evaluation. You can run the demo without downloading the raw dataset or retraining a model.

[Quick start](#quick-start) · [Project structure](#project-structure) · [Data](#data-and-split) · [Training](#model-training) · [Cross-validation](#five-fold-cross-validation-training-only) · [Evaluation](#held-out-test-results) · [Tests](#tests-and-verification) · [Reproduction](#reproduce-the-project)

## Quick start

Open a terminal in the project root, where [requirements.txt](requirements.txt) and [config.json](config.json) are located. Use **Python 3.11** and the pinned packages. The verified Windows environment used Python 3.11.9, scikit-learn 1.9.1, pandas 3.1.2, NumPy 2.4.6 and Flask 3.1.3.

### Windows PowerShell

With `uv` installed, run the first two commands once. On subsequent visits, run only the last command.

```powershell
uv venv .venv --python 3.11
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\python.exe -m ids.app
```

### Linux and macOS

```bash
uv venv .venv --python 3.11
source .venv/bin/activate
uv pip install -r requirements.txt
python -m ids.app
```

**Without uv**, create the environment with `py -3.11 -m venv .venv` on Windows or `python3.11 -m venv .venv` on Linux and macOS. Install packages with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` on Windows or `.venv/bin/python -m pip install -r requirements.txt` on Linux and macOS. The clean-environment verification script requires uv.

### Check the dashboard

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) and keep the terminal open. The default view uses [demo.csv](data/demo/demo.csv) and the saved random forest.

| Records | Predicted normal | Predicted attack |
| ---: | ---: | ---: |
| 150 | 96 | 54 |

1. Select a record in the map or search the alert table by record number. Record numbers start at 1.
2. To compare predictions, choose **Logistic regression** under **Classifier** and click **Analyze**.
3. To try another approved local CSV, click **Choose file**, select the file and click **Analyze**. Click **Use demo CSV** to restore the demo.
4. Stop the server with **Ctrl+C**. To change the port, append `--port 5001` to the launch command and open [http://127.0.0.1:5001](http://127.0.0.1:5001).

The server binds to `127.0.0.1` with debug mode off. It processes prerecorded files locally. It never captures traffic, blocks connections or retrains a model during a request. An alert means the model flagged a record for review.

**CSV requirements.** Use UTF-8 and the 77 feature columns in [feature_schema.json](artifacts/feature_schema.json). Column order may vary. Omit labels and identifiers. Each row must match the header width and contain finite numeric values. Ports must be integers from 0 to 65,535. Packet and flag counts must be nonnegative integers. The 8 MiB request limit includes form data. The labelled training and test CSVs are unsuitable as dashboard inputs.

## Project structure

| Path | Purpose |
| --- | --- |
| [config.json](config.json) | Raw filenames, sample size, test fraction, seed and demo path |
| [data/processed/](data/processed/) | Labelled train and test splits plus a manifest linking rows to source files and original labels |
| [data/demo/](data/demo/) | Label-free sample for the dashboard and command-line prediction |
| [ids/prepare_data.py](ids/prepare_data.py) and [ids/schema.py](ids/schema.py) | Task A · Cleaning, sampling, splitting and shared input checks |
| [ids/baseline_logistic.py](ids/baseline_logistic.py) | Task B · Majority baseline, logistic regression pipeline and convergence checks |
| [ids/train.py](ids/train.py), [ids/compare_models.py](ids/compare_models.py) and [ids/evaluate.py](ids/evaluate.py) | Task B · Fitting, five-fold comparison and held-out evaluation |
| [artifacts/](artifacts/) | Saved models, feature schema, package versions and file hashes |
| [ids/app.py](ids/app.py) and [ids/predict.py](ids/predict.py) | Task C · Local Flask server and prediction logic |
| [ids/templates/](ids/templates/) and [ids/static/](ids/static/) | Dashboard HTML, CSS and JavaScript |
| [tests/](tests/) and [scripts/](scripts/) | Task D · Automated checks, HTTP verification, report generation and packaging |
| [results/](results/) | Data audit, metrics, predictions, error analysis and test evidence |
| [docs/](docs/) | [Report](docs/report.pdf), [demo script](docs/demo_script.md), contribution template and AI-use notes |

## Data and split

The project uses three Friday files from [CIC-IDS2017](https://www.unb.ca/cic/datasets/ids-2017.html). Cleaning removed invalid rows, conflicting labels and duplicate feature records, leaving 615,385 candidates from 703,245 original rows. Sampling and splitting used the original traffic categories for stratification and seed **42**. BENIGN maps to 0. Bot, DDoS and PortScan map to 1.

| Split | Normal | Attack | Total | Use |
| --- | ---: | ---: | ---: | --- |
| Training | 5,131 | 2,869 | 8,000 | Fit models and compare classifiers |
| Test | 1,283 | 717 | 2,000 | Evaluate all three saved models on identical rows |
| Total | 6,414 | 3,586 | 10,000 | 80/20 split |

The demo contains the first 150 test rows with labels removed. It adds no independent evaluation data. The [data audit](results/data_audit.json) records the source hashes, cleaning counts and class distribution.

## Model training

**Use the project virtual environment for all remaining commands.** In PowerShell, replace `python` with `.\.venv\Scripts\python.exe` or activate the environment with `.\.venv\Scripts\Activate.ps1`. On Linux and macOS, run `source .venv/bin/activate` in each new terminal.

```bash
python -m ids.train
```

This command fits all three models on the 8,000 training rows, overwrites their saved files and records versions and SHA-256 hashes in [run_metadata.json](artifacts/run_metadata.json).

| Model | Training method | Saved file in `artifacts/` |
| --- | --- | --- |
| Majority baseline | Predicts the most frequent training class, normal | `baseline.joblib` |
| Random forest | Removes constant features, then fits 100 trees with seed 42 | `model.joblib` |
| Logistic regression | Standardizes features, then fits logistic regression with a 1,000-iteration limit | `logistic_regression.joblib` |

To restore only the logistic regression model, run `python -m ids.train --logistic-only`. If the recorded environment or other tracked inputs have changed, rebuild all three models. Load only trusted joblib files.

### Majority baseline and logistic regression

To train just these two models and run their six checks, use the following commands.

```bash
python -m ids.train --baseline-logistic
python -m pytest -q -s -W error tests/test_baseline_logistic.py
```

The pair needs only the [training CSV](data/processed/train.csv) and [feature schema](artifacts/feature_schema.json) as data inputs. It leaves the random forest untouched. If a full run already exists, the command checks the recorded environment and training input hashes before updating the two model entries. The tests also use the saved models, run metadata and unlabelled demo.

**Majority baseline.** A classifier that ignores features can still score well on imbalanced data. The baseline learns the most frequent training label, here 0 with 5,131 of 8,000 rows. It therefore misses every attack. This gives the team a reference point for accuracy and attack recall.

**Logistic regression.** Durations, packet counts and byte rates differ greatly in scale. Standardizing each feature makes the coefficient penalty comparable across units and helps the solver converge. The pipeline fits `StandardScaler` and `LogisticRegression` together. Each fold learns its own means and variances from the 6,400 fitting rows. The final pipeline learns them again from all 8,000 training rows. L-BFGS converged in **63 of 1,000 allowed iterations**. A convergence warning stops the training command before it replaces either model.

For a new comparison, call `majority_baseline()` or `logistic_regression_pipeline()` from [ids.baseline_logistic](ids/baseline_logistic.py) to get a fresh estimator. For prediction, load the fitted models and pass the **unscaled** features in schema order. Run this example from the project root.

```python
import json
import joblib
from ids.schema import ROOT, read_input

schema = json.loads((ROOT / "artifacts/feature_schema.json").read_text())
flows = read_input(ROOT / "data/demo/demo.csv", schema)
for name in ("baseline", "logistic_regression"):
    model = joblib.load(ROOT / f"artifacts/{name}.joblib")
    predictions = model.predict(flows)
    print(name, len(predictions), int((predictions == 1).sum()))
```

The columns printed are the model name, number of flows and number flagged as attacks. See [the training checks](results/test_record.md#baseline-and-logistic-regression) for the observed counts and per-fold checks.

## Five-fold cross-validation (training only)

```bash
python -m ids.compare_models
```

Both classifiers use the same five shuffled, stratified folds of **train.csv only**, with seed 42. Each fold fits preprocessing and the classifier on 6,400 rows and predicts the remaining 1,600. The table pools one out-of-fold prediction per training row for each model. Attack is the positive class.

| Classifier | F1 | Recall | False positives | False negatives |
| --- | ---: | ---: | ---: | ---: |
| Random forest | 99.56% | 99.34% | 6 | 19 |
| Logistic regression | 96.38% | 98.43% | 167 | 45 |

The random forest produced **161 fewer false alarms and 26 fewer missed attacks** on the same folds. This supports its use as the default classifier. The command writes [pooled and per-fold results](results/cross_validation.json) and leaves the saved dashboard models unchanged.

The [out-of-fold predictions](results/oof_predictions.csv) show the validation fold, true label and both predictions for each training row. `train_row` starts at 1 and excludes the CSV header. Run `python -m pytest -q tests/test_evaluation.py` to check the fold assignments and recalculate the scores from these rows.

## Held-out test results

```bash
python -m ids.evaluate
```

**Task B compares the majority baseline with the random forest.** Logistic regression is an additional comparison. A forest can capture interactions between features without scaling. We kept the default 100 trees, set seed 42 for repeatability and used all available cores for fitting. No settings or decision thresholds were tuned on the test set.

All three models use the same 2,000 test rows, with attack (1) as the positive class. The [terminal summary](results/evaluation_summary.txt) shows the four measures and the chosen model's confusion matrix. In the [comparison CSV](results/comparison.csv), `model` means random forest.

| Model | Accuracy | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| Majority baseline | 64.15% | Undefined | 0.00% | 0.00% |
| Logistic regression | 97.65% | 94.79% | 98.88% | 96.79% |
| Random forest | 99.75% | 99.72% | 99.58% | 99.65% |

The baseline learned that 5,131 of 8,000 training records were normal. Predicting normal every time gets 1,283 test records right but misses all 717 attacks. Precision is undefined because there are no predicted positives (0/0). The CSV and [JSON](results/metrics.json) store zero with `precision_undefined=true`. Recall and F1 are both zero.

### Random forest confusion matrix

| Actual class | Predicted normal | Predicted attack |
| --- | ---: | ---: |
| Normal | 1,281 | 2 |
| Attack | 3 | 714 |

**False alarms.** The forest flagged 2 of 1,283 normal flows (0.16%). For example, record 1,397 was benign but would require manual review. Excess false alarms can divert attention from real incidents.

**Missed attacks.** The forest marked 3 of 717 attacks (0.42%) as normal. Record 88, for example, was a Bot flow that would never appear in the alert list. All three misses were Bot records.

**Two limitations.** First, three Friday files from 2017 cover a narrow range of traffic. The forest detected only 3 of 6 Bot records, so high overall recall says little about this rare category or newer attacks. Second, related flows may still occur in both splits after exact deduplication. Performance could be lower on independent hosts or later time periods.

See [row-level predictions](results/predictions.csv), [misclassified records](results/error_analysis.json) and [counts by original class](results/attack_diagnostics.json).

## Experiment figures

[![Confusion matrix, cross-validation scores, error counts and detection rates by attack type](results/figures/combined.png)](results/figures/combined.png)

**Figure 1. Classification results on the CIC-IDS2017 subset.** Panels (a) and (d) use the 2,000 held-out records. Panels (b) and (c) use the same five stratified folds of the 8,000 training records.

- **(a)** [Random forest confusion matrix](results/figures/confusion_matrix.png). Each cell gives a count and its percentage of the actual class. Shading encodes the row percentage.
- **(b)** [Classifier performance](results/figures/model_performance.png). Markers show scores pooled across all out-of-fold predictions. Whiskers span the minimum and maximum scores observed across the five folds.
- **(c)** [Classification errors](results/figures/error_comparison.png). Bars show false positives and false negatives summed over the five folds.
- **(d)** [Detection rate by attack type](results/figures/attack_detection_rates.png). Labels give the number detected divided by the number of labelled attacks in each category. Only six Bot records were available.

[![ROC and precision-recall curves, logistic regression coefficients and threshold scores](results/figures/combined_task_b.png)](results/figures/combined_task_b.png)

**Figure 2. Model discrimination and logistic regression on the CIC-IDS2017 subset.** Panels (a) and (b) compare attack probabilities on the same 2,000 held-out records. Insets magnify the regions where the curves nearly overlap. Panels (c) and (d) use training data only.

- **(a)** [Receiver operating characteristic](results/figures/roc_curve.png). The inset shows false positive rates up to 10% and true positive rates above 90%. AUC covers the full curve.
- **(b)** [Precision–recall curve](results/figures/precision_recall_curve.png). The inset shows the high-recall region. Average precision (AP) uses all score thresholds, with tied scores grouped together.
- **(c)** [Standardized logistic coefficients](results/figures/logistic_coefficients.png). The four largest positive and four most negative [coefficients](results/logistic_coefficients.csv) describe changes in attack log-odds per training standard deviation, holding other features fixed. Correlated features can share weight. These associations do not establish causality.
- **(d)** [Decision thresholds](results/figures/threshold_scores.png). On [pooled out-of-fold predictions](results/thresholds_oof.csv), moving from 0.5 to 0.6 reduced false positives from 167 to 92 but increased missed attacks from 45 to 83. These exploratory scores do not change the dashboard threshold.

[Figure 1](results/figures/combined.png) | [Figure 2](results/figures/combined_task_b.png) | [All panels at 600 dpi](results/figures/)

The [per-class counts](results/by_label.csv) show that logistic regression detected none of the six Bot records. The constant baseline has ROC AUC 0.5 and average precision equal to attack prevalence. The threshold comparison uses the same folds to explore and score candidate thresholds, so it is not an independent estimate of a tuned classifier's performance.

To redraw both figures from the saved results, run `uv run --script scripts/plot_results.py`. To refresh the inputs after training, run the full sequence below. The plotting script uses Matplotlib in an isolated environment.

```bash
python -m ids.evaluate
python -m ids.compare_models
python -m ids.thresholds
uv run --script scripts/plot_results.py
```

## Tests and verification

```bash
python -m pytest -q -W error
python scripts/http_smoke.py
```

The verified Windows run passed **44 tests with 0 failures, 0 skips and 0 warnings** in 30.04 seconds. A fresh ZIP extraction passed the same 44 tests in 21.38 seconds using the pinned environment. The `-W error` flag turns warnings into errors.

| Required check | Expected result | Observed result | Status |
| --- | --- | --- | --- |
| Valid CSV | One prediction per row | 150 predictions for 150 rows | PASS |
| Missing column | Reject the input safely | HTTP 400 with an input error | PASS |
| Binary output | Every prediction is 0 or 1 | Both values occurred and no others appeared | PASS |
| Known dashboard example | For `[0, 1, 1]`, show 1 normal and 2 attacks | 3 total, 1 normal, 2 attacks and alerts for records 2 and 3 only | PASS |

The suite also checks the training majority, fold-specific scaling, convergence, model switching, malformed files, request limits, split isolation, metrics, reloads and packaging. See the [44-case test record](results/test_record.md), [pytest log](results/pytest.log), [JUnit XML](results/pytest.xml) and [HTTP checks](results/http_smoke.log).

For a manual error demonstration, stop the running server and start `python -m ids.app --demo invalid`. Open the same local URL. The page should show **Input rejected** for [missing.csv](tests/fixtures/missing.csv). Restart without the flag to restore the normal demo.

## Reproduce the project

### From the supplied splits

Run these commands in order to rebuild the experiment. The prediction command prints the random forest's record-level JSON and totals to the terminal.

```bash
python -m ids.train
python -m ids.compare_models
python -m ids.evaluate
python -m ids.predict --input data/demo/demo.csv
python -m pytest -q -W error
python scripts/http_smoke.py
```

### Optional preparation from raw data

To regenerate the splits, obtain the approved source data under the dataset's access and citation terms. Put these files in the project root with the exact names in [config.json](config.json).

```text
Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv
Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv
Friday-WorkingHours-Morning.pcap_ISCX.csv
```

Run `python -m ids.prepare_data --config config.json` **before** the reproduction commands above. This replaces the processed splits, manifest, demo, invalid fixture, schema and audit. The original CSVs remain unchanged.

### Report, ZIP and isolated verification

| Command | Effect |
| --- | --- |
| `python scripts/build_docs.py` | Checks saved hashes and metrics, then overwrites `docs/report.md` and `docs/report.pdf`. Preserve any manual edits first. |
| `python scripts/package.py` | Builds `dist/SCC252_IDS_submission.zip` from the project files and verifies the archive. Keep raw CSVs in the project root, outside `data/`. |
| `python scripts/reproduce.py` | Uses uv to create a fresh environment from a temporary ZIP extraction, reruns training, cross-validation, evaluation, prediction and tests, then rebuilds the report and ZIP in that copy. |

The isolated run requires permission to bind a local port. Add `--offline` to the reproduction command if all required packages are cached. Review [reproduction.log](results/reproduction.log) for commands, exit codes and the final archive check. Confirm course approval and data redistribution terms before sharing the archive.
