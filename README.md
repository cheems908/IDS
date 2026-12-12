# Offline intrusion detection coursework

Use Python 3.11 and the pinned dependencies for training, evaluation, tests and the local dashboard. The Windows verification used Python 3.11.9 and scikit-learn 1.9.1. Start in the extracted project root with saved, authorized CIC-IDS2017 flow CSVs.

### Windows PowerShell

```powershell
uv venv .venv --python 3.11
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\python.exe -m ids.train
.\.venv\Scripts\python.exe -m ids.compare_models
.\.venv\Scripts\python.exe -m ids.evaluate
.\.venv\Scripts\python.exe -m ids.predict --input data/demo/demo.csv
.\.venv\Scripts\python.exe -m pytest -q -W error
.\.venv\Scripts\python.exe scripts/http_smoke.py
.\.venv\Scripts\python.exe -m ids.app
```

### Linux and macOS

```bash
uv venv .venv --python 3.11
source .venv/bin/activate
uv pip install -r requirements.txt
python -m ids.train --config config.json
python -m ids.compare_models --config config.json
python -m ids.evaluate --config config.json
python -m ids.predict --config config.json --input data/demo/demo.csv
python -m pytest -q -W error
python scripts/http_smoke.py
python -m ids.app --config config.json
```

Open http://127.0.0.1:5000. The dashboard starts with the approved demo CSV and the saved random forest. To analyze another file, choose a UTF-8 CSV with the same feature columns as `data/demo/demo.csv` and no label column, select a model, and click **Analyze**. Use **Use demo CSV** to return to the configured demo. Requests are limited to 8 MB and the service binds to loopback.

The default training command rebuilds the majority baseline, random forest and logistic regression on the same training split. It records package versions and file hashes in `artifacts/run_metadata.json`. After setup, you can start the dashboard directly with the last command for your platform. For later commands on Windows, use `.\.venv\Scripts\python.exe` in place of `python`. If only the logistic regression artifact needs restoring and the recorded environment and other files still match, use `python -m ids.train --logistic-only`.

Stop the dashboard with Ctrl-C. The following command starts it with the fixed invalid-file example.

```bash
python -m ids.app --config config.json --demo invalid
```

Without uv, use `python3 -m venv .venv`, activate it, then `python -m pip install -r requirements.txt`. This pip alternative requires pip in the local Python installation. Exact tested versions, including transitive dependencies, are pinned in requirements.txt; model formats can be version-sensitive. Load only the trusted local joblib artifacts.

The ZIP includes small 8,000/2,000-row train/test splits, a source manifest and a 150-row label-free test-derived demo. Training uses only train.csv; evaluation uses only test.csv. These inputs suffice for reproduction without the large originals. Do not use the demo as evidence of independent external validation. Data redistribution/course approval must be confirmed before final submission; the package is local and has not been published.

To repeat full data preparation, obtain the three Friday CSVs named in config.json from the [official CIC-IDS2017 source](https://www.unb.ca/cic/datasets/ids-2017.html), following its access/citation conditions, and place them in the project root. Existing supplied raw files are read only. Then run:

```bash
python -m ids.prepare_data --config config.json
python -m ids.train --config config.json
python -m ids.compare_models --config config.json
python -m ids.evaluate --config config.json
python -m pytest -q -W error
python scripts/build_docs.py
python scripts/package.py
```

Full preparation is optional for the extracted package and requires the raw files. It reads in chunks, verifies equal duplicate headers, normalizes whitespace, rejects invalid numeric/physical values using shared port ranges and integer count constraints, removes conflicting feature groups then deduplicates, samples by original attack type and stratifies the split (seed 42). Schema inputs exclude answers/provenance and direct flow identities. Variance filtering is fitted within the forest pipeline on training data only. No test tuning. Repeating full preparation produced byte-identical train/test/manifest/audit outputs. Destination port remains a service feature. Other negative timing values and unavailable-window sentinels are audited but retained; see data_audit.json.

The shared `predict_file(csv_path, model_path, schema_path)` validates exact columns and finite numbers, then returns records and totals. Reordered valid headers are accepted. Missing/extra/duplicate columns, labels, nonnumeric or nonfinite values, empty or absent files fail clearly. Every CSV row must have exactly the header width, with valid quoting; over-wide rows cannot shift into an implicit index. Ports must be integers in 0..65535. Packet/flag counts must be nonnegative integers. Length/duration rules match training; initialization-window values permit the -1 unavailable sentinel. Means and rates are not treated as counts. The app uses fixed local configuration only and never trains. CLI paths resolve relative to the project root. Model/schema mismatch is rejected. Debug is off and binding is localhost.

Actual evaluation: see results/comparison.csv, metrics.json, predictions.csv and docs/report.pdf. Precision/F1 zero for the baseline is a flagged convention because it predicts no positives. Test XML, test_record.md, reproduction.log and docs/PROGRESS.md contain validation evidence and limits. The 2017 sample has limited attack coverage and correlated flows may cross splits despite exact deduplication. High metrics do not establish production performance.

If dependencies cannot install, check registry access and Python version. A missing artifact requires the training command; a schema error requires a CSV with exactly the saved schema's features, not silent dropping of columns. Raw-data preparation requires all three original files and enough memory for global deduplication after chunk reading. Permission-denied binding is an environment restriction; run on an approved local machine. Browser visual review was unavailable in the initial execution environment; HTTP/template checks were used. The subsequent user-supplied audit confirmed the valid dashboard (150/96/54) and invalid-file HTTP 400. PDF was rendered and inspected on all four pages.

Source references and human tasks are in docs/report.md, demo_script.md, contribution_template.md and ai_use.md. Confirm the deadline, contradictory 20%/30% weighting, actual five-member contributions, institutional AI rules, individual declarations, recorded/live demo and nominated Moodle uploader. No commits, pushes or uploads were performed.

Rebuild the local ZIP with `python scripts/package.py`; it excludes originals, assignment, Git, environment and caches. A new-directory/new-environment reproduction was performed using the included splits; results/reproduction.log records the actual commands and exits.

## Review fixes and delivery verification

Regression tests now include malformed row widths and quoting, physical constraints and valid boundaries/sentinels, rebuilding from a ZIP extraction without dist, and retraining with seed 43 to verify dynamic report parameters and actual error rows. Report data tables and cases are generated from audit, metadata, saved predictions and manifest; stale hashes or inconsistent metrics stop generation. Preparation seed is recorded separately from training seed. `python -m ids.evaluate` also regenerates error analysis and per-original-label diagnostics.

After regenerating models/evaluation, rebuild the report with `python scripts/build_docs.py`. It preserves four pages and generates proper Markdown tables. Named human contributions still require confirmation; the report does not invent them.

To rebuild and verify the packaged project in a temporary directory and a new environment, run `python scripts/reproduce.py` (requires uv). Add `--offline` if all pinned wheels are already cached, and optionally `--cache-dir /path/to/cache`. It trains all three models, repeats five-fold cross-validation, evaluates, predicts, runs all tests, checks real local HTTP, rebuilds the report and repackages with no preexisting dist. This requires permission to bind localhost ports. Its actual outcomes are saved to results/reproduction.log. Final ZIPs are local artifacts; the script does not push or upload.

## Optional comparison on the training set

```bash
python -m ids.compare_models --config config.json
```

The two classifiers use the same five stratified folds from `data/processed/train.csv`, with the configured seed. Random forest uses the existing training pipeline. Logistic regression fits its standardization within each fold. Each training row contributes one out-of-fold prediction per model. Attack is the positive class. A false positive is a normal row predicted as an attack.

The command prints the pooled F1, recall and total false positives and writes pooled and per-fold results to `results/cross_validation.json`, with the input hash and package versions. This comparison uses only the training split. The dashboard's logistic regression is fitted separately on the complete training split using the same pipeline.
