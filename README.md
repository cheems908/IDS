# Offline intrusion detection coursework

Python 3.11 was tested. Uses only saved, authorized CIC-IDS2017 flow CSVs. No capture, scans, uploads, blocking or live analysis. Start from the extracted project root.

```bash
uv venv .venv --python 3.11
source .venv/bin/activate
uv pip install -r requirements.txt
python -m ids.train --config config.json
python -m ids.evaluate --config config.json
python -m ids.predict --config config.json --input data/demo/demo.csv
python -m pytest -q
python scripts/http_smoke.py
python -m ids.app --config config.json
```

Open http://127.0.0.1:5000. Stop with Ctrl-C. To show the fixed invalid-file example:

```bash
python -m ids.app --config config.json --demo invalid
```

Without uv, use `python3 -m venv .venv`, activate it, then `python -m pip install -r requirements.txt`. This pip alternative requires pip in the local Python installation. Exact tested versions, including transitive dependencies, are pinned in requirements.txt; model formats can be version-sensitive. Load only the trusted local joblib artifacts.

The ZIP includes small 8,000/2,000-row train/test splits, a source manifest and a 150-row label-free test-derived demo. Training uses only train.csv; evaluation uses only test.csv. These inputs suffice for reproduction without the large originals. Do not use the demo as evidence of independent external validation. Data redistribution/course approval must be confirmed before final submission; the package is local and has not been published.

To repeat full data preparation, obtain the three Friday CSVs named in config.json from the [official CIC-IDS2017 source](https://www.unb.ca/cic/datasets/ids-2017.html), following its access/citation conditions, and place them in the project root. Existing supplied raw files are read only. Then run:

```bash
python -m ids.prepare_data --config config.json
python -m ids.train --config config.json
python -m ids.evaluate --config config.json
python -m pytest -q
python scripts/build_docs.py
python scripts/package.py
```

Full preparation is optional for the extracted package and requires the raw files. It reads in chunks, verifies equal duplicate headers, normalizes whitespace, rejects invalid numeric/physical values, removes conflicting feature groups then deduplicates, samples by original attack type and stratifies the split (seed 42). Schema inputs exclude answers/provenance and direct flow identities. Variance filtering is fitted within the forest pipeline on training data only. No test tuning. Repeating full preparation produced byte-identical train/test/manifest/audit outputs. Destination port remains a service feature. Other negative timing values and unavailable-window sentinels are audited but retained; see data_audit.json.

The shared `predict_file(csv_path, model_path, schema_path)` validates exact columns and finite numbers, then returns records and totals. Reordered valid headers are accepted. Missing/extra/duplicate columns, labels, nonnumeric or nonfinite values, empty or absent files fail clearly. The app uses fixed local configuration only and never trains. CLI paths resolve relative to the project root. Model/schema mismatch is rejected. Debug is off and binding is localhost.

Actual evaluation: see results/comparison.csv, metrics.json, predictions.csv and docs/report.pdf. Precision/F1 zero for the baseline is a flagged convention because it predicts no positives. Test XML, test_record.md, reproduction.log and docs/PROGRESS.md contain validation evidence and limits. The 2017 sample has limited attack coverage and correlated flows may cross splits despite exact deduplication. High metrics do not establish production performance.

If dependencies cannot install, check registry access and Python version. A missing artifact requires the training command; a schema error requires a CSV with exactly the saved schema's features, not silent dropping of columns. Raw-data preparation requires all three original files and enough memory for global deduplication after chunk reading. Permission-denied binding is an environment restriction; run on an approved local machine. Browser visual review was unavailable in the execution environment; HTTP/template checks were used. PDF was rendered and inspected on all four pages.

Source references and human tasks are in docs/report.md, demo_script.md, contribution_template.md and ai_use.md. Confirm the deadline, contradictory 20%/30% weighting, actual five-member contributions, institutional AI rules, individual declarations, recorded/live demo and nominated Moodle uploader. No commits, pushes or uploads were performed.

Rebuild the local ZIP with `python scripts/package.py`; it excludes originals, assignment, Git, environment and caches. A new-directory/new-environment reproduction was performed using the included splits; results/reproduction.log records the actual commands and exits.
