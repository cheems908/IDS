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

DummyClassifier(strategy="most_frequent") learns the majority label from 8,000 training rows. The forest Pipeline fits VarianceThreshold on training data only, then RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1). No scaling, parameter search or test-driven tuning is used [2].

Both models use the same 2,000-row fixed test set; attack is the positive label [3]. Parameters come from the saved model and metadata; counts and cases below come from saved predictions joined to the manifest. The generator rejects mismatched model/data hashes or inconsistent metrics.

| Model | Accuracy | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
| baseline | 0.6415 | 0.0000 | 0.0000 | 0.0000 |
| model | 0.9975 | 0.9972 | 0.9958 | 0.9965 |

For a model predicting no positives, precision is undefined and displayed as 0 by the documented convention. The comparison flags this condition in metrics.json. All metrics are recomputed from predictions in tests.

| Actual / predicted | 0 normal | 1 attack |
| --- | --- | --- |
| 0 normal | 1281 | 2 |
| 1 attack | 3 | 714 |

False positives (normal flagged as attack): 2. False negatives (missed attacks): 3. The following are actual errors, up to eight cases; complete source details and statistics are in results/error_analysis.json.

| Test record | Actual type | Predicted | Source CSV line |
| --- | --- | --- | --- |
| 88 | Bot | 0 | 111121 |
| 265 | Bot | 0 | 111384 |
| 1397 | BENIGN | 1 | 70872 |
| 1614 | Bot | 0 | 111467 |
| 1890 | BENIGN | 1 | 238476 |

Test record numbers are one-based. A label identifies the observed error type; feature values alone do not establish its cause. These same-source test results do not establish real-network performance.


## 3. Dashboard, validation and limits

The fixed demo contains 150 test-derived records saved without labels or provenance. Flask calls the shared predict_file and persisted pipeline, showing total, predicted normal, predicted attack and the first 20 alerts in input order. Predictions are not confirmed incidents.

CSV is parsed once with strict quoting and exact row width, preventing pandas from shifting an over-wide row into an index. Validation rejects empty inputs, duplicate/missing/extra columns, nonnumeric/nonfinite values, invalid ports and noninteger/negative packet or flag counts. Valid reordered columns are restored to schema order. Preparation and inference share the same field rules and -1 window exception.

The page rejects invalid input with HTTP 400 and a readable message. It offers no uploads or HTTP-selected paths. Binding is 127.0.0.1, debug is off, and requests never train. Jinja escapes rendered values [4].

Regression tests cover row-width/quoting failures, range boundaries and sentinel exceptions, real model inference, column reordering, new-process reload, train/test separation, independently computed metrics, fresh extraction without dist, and alternate training seed report generation. An independent [0,1,1] stub verifies total 3, normal 1, attack 2 and alerts 2 and 3. Results and commands are in results/test_record.md and pytest.xml.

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
| 1 | Data preparation, cleaning and train/test split | Actual file/commit/issue |
| 2 | Baseline and classifier training | Actual file/commit/issue |
| 3 | Model evaluation and error analysis | Actual file/commit/issue |
| 4 | Flask dashboard and prediction display | Actual file/commit/issue |
| 5 | Input validation and testing | Actual file/commit/issue |
| 6 | System integration and reproduction testing | Actual file/commit/issue |
| 7 | Technical documentation and setup verification | Actual file/commit/issue |

Each member must write an individual statement of at most 200 words, explain a decision and their learning, and complete a separate AI declaration. Templates are supplied. Codex generated and revised code/tests/documentation and executed local experiments; students must review and understand the work. Personal reflection and human contribution are not inferred.

The team must rehearse and record an 8-10 minute demo with all five members, follow tutor submission instructions, and verify the Moodle upload. The brief conflicts on module weighting (20% versus 30%) and omits a specific deadline; confirm both. Public GitHub push was explicitly authorized by the user; course approval and data redistribution conditions remain student responsibilities.

References: [1] CIC-IDS2017 dataset, https://www.unb.ca/cic/datasets/ids-2017.html. [2] scikit-learn common pitfalls, https://scikit-learn.org/stable/common_pitfalls.html. [3] Model evaluation, https://scikit-learn.org/stable/modules/model_evaluation.html. [4] Flask security, https://flask.palletsprojects.com/en/stable/web-security/. Official references were consulted in the initial implementation. Review the institutional AI/integrity resources in the assignment. No external project code was copied.
