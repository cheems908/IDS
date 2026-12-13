# Offline IDS report

Technical results generated from artifacts; named human contributions await confirmation.

## 1. Data and reproducible preparation

This binary offline IDS uses saved CIC-IDS2017 Friday DDoS, PortScan and Morning flow CSVs [1]. BENIGN is 0; every attack is 1. It does not capture or block network traffic. Raw file hashes and per-file counts are recorded in results/data_audit.json.

| Stage | Rows |
| --- | --- |
| Raw | 703245 |
| Invalid numeric rows removed | 527 |
| Negative physical values removed | 47 |
| Additional range/integer violations removed | 0 |
| Conflicting-label group rows removed | 2 |
| Duplicate feature rows removed | 87284 |
| Clean candidates | 615385 |
| Sampled | 10000 |

| Original label | Raw | Clean | Train | Test |
| --- | --- | --- | --- | --- |
| BENIGN | 414322 | 394730 | 5131 | 1283 |
| Bot | 1966 | 1948 | 26 | 6 |
| DDoS | 128027 | 128013 | 1664 | 416 |
| PortScan | 158930 | 90694 | 1179 | 295 |

Preparation seed 42 requested 10,000 records and selected 10,000; test fraction 20%. Split sizes are 8,000 train and 2,000 test. Both stages stratify by original attack label. Full feature rows are deduplicated before sampling and no identical feature row crosses the split.

Raw headers are checked before normalization. Equal duplicated Fwd Header Length columns are verified and merged; unequal duplicates stop preparation. Labels, provenance and explicit flow identities are excluded from X. Destination port remains a service feature. Counts and ports use shared fixed physical constraints; means and rates are not forced to integers. Initialization-window fields permit the -1 unavailable sentinel. Other negative timing measurements are audited and retained.

No reliable flow association key is available: stratification cannot prevent related flows across splits. The manifest maps test order to source file, original CSV line and original label; none are model features.


## 2. Models and test results

The majority baseline always predicts normal, the most frequent training class (5,131 of 8,000). It ignores the features. We chose a random forest because trees can capture interactions between flow measurements without scaling. We kept the default 100 trees, fixed random_state=42 for repeatability and used n_jobs=-1 for parallel fitting.

The forest removes constant columns. An additional logistic regression model uses standardized features. Both pipelines fit preprocessing only on training rows, including within each validation fold [2]. All three models predict the same held-out rows with their default decision rules. No test data were used to tune settings.

Comparison on 2,000 test records. Attack (1) is the positive class [3].

| Model | Accuracy | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
| Majority baseline | 64.15% | Undefined | 0.00% | 0.00% |
| Logistic regression | 97.65% | 94.79% | 98.88% | 96.79% |
| Random forest | 99.75% | 99.72% | 99.58% | 99.65% |

The baseline predicts no attacks, so precision has a zero denominator (0/0). It misses all 717 attacks. Recall and F1 are both zero. The machine-readable results store zero for undefined precision and flag it explicitly.

Random forest confusion matrix. Rows show the actual class and columns show the prediction.

| Actual / predicted | 0 normal | 1 attack |
| --- | --- | --- |
| 0 normal | 1281 | 2 |
| 1 attack | 3 | 714 |

The forest raised 2 false alarms among 1,283 normal records (0.16%). Reviewing these benign flows takes time away from real incidents. It missed 3 of 717 attacks (0.42%), so those records would not appear in the alert list. All 3 missed attacks were labelled Bot.

| Test record | Actual type | Predicted | Source CSV line |
| --- | --- | --- | --- |
| 88 | Bot | 0 | 111121 |
| 265 | Bot | 0 | 111384 |
| 1397 | BENIGN | 1 | 70872 |
| 1614 | Bot | 0 | 111467 |
| 1890 | BENIGN | 1 | 238476 |

The table lists up to eight forest errors by test record number (starting at 1). See results/error_analysis.json for the full list. The labels identify the errors but do not explain their causes.


## 3. Dashboard, validation and limits

The fixed demo contains 150 test-derived records saved without labels or provenance. Flask calls the shared predict_file and persisted pipeline, showing total, predicted normal, predicted attack and a searchable, paginated list of alerts. Predictions are not confirmed incidents.

CSV is parsed once with strict quoting and exact row width, preventing pandas from shifting an over-wide row into an index. Validation rejects empty inputs, duplicate/missing/extra columns, nonnumeric/nonfinite values, invalid ports and noninteger/negative packet or flag counts. Valid reordered columns are restored to schema order. Preparation and inference share the same field rules and -1 window exception.

The page rejects invalid input with HTTP 400 and a readable message. Users may select a local CSV within the 8 MiB request limit. The server processes it locally and accepts no client-specified server paths. Binding is 127.0.0.1, debug is off, and requests never train. Jinja escapes rendered values [4].

Regression tests cover row-width/quoting failures, range boundaries and sentinel exceptions, real model inference, column reordering, new-process reload, train/test separation, independently computed metrics, fresh extraction without dist, and alternate training seed report generation. An independent [0,1,1] stub verifies total 3, normal 1, attack 2 and alerts 2 and 3. Results and commands are in results/test_record.md and pytest.xml.

Random forest predictions by original test label. For BENIGN, the last column counts false alarms.

| Original test label | Support | Predicted attack |
| --- | --- | --- |
| BENIGN | 1283 | 2 |
| Bot | 6 | 3 |
| DDoS | 416 | 416 |
| PortScan | 295 | 295 |

Limitation 1: 2017 traffic and only three Friday files give limited attack coverage. Bot detections are 3/6. Rare-attack support is small; strong aggregate performance can obscure misses.

Limitation 2: exact deduplication does not isolate sessions, hosts or time periods. Correlated flows may remain across splits. A future authorized evaluation needs reliable group keys and independent data, rather than additional tuning on this test set.


## 4. Reproduction and team handover

README describes a Python 3.11 virtual environment and exact dependencies. Packaged small splits suffice for training, evaluation, inference and tests. Optional full preparation needs the three original CSVs. Raw data and the assignment stay unchanged. Models, schema and input hashes are linked by run_metadata.json.

scripts/package.py creates dist when missing, uses an explicit directory allowlist, excludes originals/environment/caches and checks archive CRC and paths. The fresh-extraction test rebuilds the ZIP without a preexisting dist directory. See results/reproduction.log for isolated-environment command outcomes and PROGRESS.md for current evidence and limitations.

The team must confirm actual names and technical contributions. Suggested responsibilities below are assignments for review, not claims that students completed them:

| Member (confirm name) | Suggested review area | Evidence required |
| --- | --- | --- |
| 1 | Data and cleaning | Actual file/commit/issue |
| 2 | Model and evaluation | Actual file/commit/issue |
| 3 | Dashboard | Actual file/commit/issue |
| 4 | Tests and input safety | Actual file/commit/issue |
| 5 | Integration and documentation | Actual file/commit/issue |

Each member must write an individual statement of at most 200 words, explain a decision and their learning, and complete a separate AI declaration. Templates are supplied. Codex generated and revised code/tests/documentation and executed local experiments; students must review and understand the work. Personal reflection and human contribution are not inferred.

The team must rehearse and record an 8-10 minute demo with all five members, follow tutor submission instructions, and verify the Moodle upload. The brief conflicts on module weighting (20% versus 30%) and omits a specific deadline; confirm both. Public GitHub push was explicitly authorized by the user; course approval and data redistribution conditions remain student responsibilities.

References: [1] CIC-IDS2017 dataset, https://www.unb.ca/cic/datasets/ids-2017.html. [2] scikit-learn common pitfalls, https://scikit-learn.org/stable/common_pitfalls.html. [3] Model evaluation, https://scikit-learn.org/stable/modules/model_evaluation.html. [4] Flask security, https://flask.palletsprojects.com/en/stable/web-security/. Official references were consulted in the initial implementation. Review the institutional AI/integrity resources in the assignment. No external project code was copied.
