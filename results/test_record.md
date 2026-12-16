# Task D regression test record

**13 December 2026 | 44 passed | 0 failed | 0 errors | 0 skipped | 0 warnings | 30.04 s**

Windows, Python 3.11.9, pytest 9.2.0, pandas 3.1.2, NumPy 2.4.6 and scikit-learn 1.9.1.
See [pytest output](pytest.log), [JUnit results](pytest.xml) and [HTTP checks](http_smoke.log). The JUnit hostname has been normalized.

**Version mismatch resolved.** The previous run reported 45 warnings when scikit-learn 1.7.2 loaded models saved with 1.9.1. We rebuilt the baseline, random forest and logistic regression in the same pinned environment, repeated five-fold cross-validation and evaluated the fixed test split. All checks passed with warnings treated as errors.

Run `python -m pytest -q -W error -p no:cacheprovider --junitxml=results/pytest.xml --tb=short` in the project virtual environment. This run also set `PYTHONWARNINGS=error` for child processes.

## Required coursework checks

| Requirement | Evidence | Observed outcome |
| --- | --- | --- |
| Valid input produces one prediction per row | T01, T35 | 150 demo rows produced 150 records. |
| Invalid input is rejected safely | T02, T12, T37 | Missing columns raised `InputError`. Invalid dashboard inputs returned HTTP 400. |
| Predictions are binary | T01, T16, T42 | The forest and logistic regression each returned 150 binary predictions for the demo. Both 0 and 1 occurred. |
| Counts and alerts match a known example | T11 | Predictions [0, 1, 1] gave 3 total, 1 normal and 2 attacks. Only records 2 and 3 appeared as alerts. |


## Baseline and logistic regression

Member 2 module, 13 December 2026. Codex ran the [automated checks](../tests/test_baseline_logistic.py) in the pinned Windows environment. The [run output](baseline_logistic.log) and [metadata](../artifacts/run_metadata.json) record the results.

Run `python -m ids.train --baseline-logistic` followed by `python -m pytest -q -s -W error tests/test_baseline_logistic.py`. The training input is `data/processed/train.csv`, with feature order from `artifacts/feature_schema.json`. T42 uses `data/demo/demo.csv` for inference only.

| ID | Test case | Expected result | Actual result | Status |
| --- | --- | --- | --- | --- |
| T39 | `test_baseline_learns_the_training_majority` | Predict the most frequent training class on every row. Reverse the labels and fit again to check that the output changes. | Class 0 on all 8,000 rows with 5,131 normal and 2,869 attack labels. Class 1 on every row after reversal. | PASS |
| T40 | `test_scaler_uses_only_training_rows_in_every_fold` | Recompute all 77 feature means and population variances on each fold's fitting rows and compare with the fitted scaler. | All five sets matched. Each scaler saw 6,400 rows with 1,600 excluded. The solver used 60, 53, 60, 56 and 61 iterations. | PASS |
| T41 | `test_training_only_handoff` | Train with just the training CSV and schema in a clean directory. Reload both models and verify feature order and predictions. | Only the two requested models were created. Both preserved feature order and matched the saved models on all 8,000 rows. | PASS |
| T42 | `test_saved_logistic_predictions_are_binary` | Return one binary prediction per unlabelled demo row through the prediction backend. | 150 outputs, 93 normal and 57 attack. Both labels occurred. | PASS |
| T43 | `test_nonconvergence_stops_training` | A deliberately insufficient one-iteration budget must stop training before saving. | The fitting function raised the expected `ConvergenceWarning` as an exception. | PASS |
| T44 | `test_saved_training_details_match_models` | Verify the recorded baseline strategy, majority label, solver iterations and full-training scaler against the saved models and training data. | The baseline used the most frequent label, 0. L-BFGS took 63 iterations. The scaler matched all 8,000 training rows. | PASS |

The training data and feature schema regenerated with Task A commit `1ea225a` matched the repository copies byte for byte. In a fresh ZIP extraction, the pair, logistic-only and full training commands reproduced the saved model hashes. The five-fold comparison matched `cross_validation.json` and all 44 tests passed in 21.38 seconds. No issues remain open for these six checks.

## Four added dashboard tests

Source: [test_dashboard.py](../tests/test_dashboard.py)

| ID | Test case | Expected result | Actual result | Status |
| --- | --- | --- | --- | --- |
| T35 | `test_dashboard_defaults_to_demo_and_random_forest` | GET / should use demo.csv and the random forest. Expect HTTP 200 and counts matching direct inference. | HTTP 200. All 150 records matched direct inference, with 96 normal and 54 attack predictions. | PASS |
| T36 | `test_dashboard_runs_both_models_on_chosen_csv` | Submit the first 100 demo rows as a UTF-8 CSV with BOM to each classifier. Expect the filename and 100 records matching each selected model. | Both returned HTTP 200 and displayed local-test.csv. Each set of 100 records matched its own model. The two sets differed. | PASS |
| T37 | `test_dashboard_reports_invalid_uploaded_csv` | Submit bad.csv with an invalid header to logistic regression. Expect HTTP 400 with an error and filename. | HTTP 400. The page displayed "Input rejected" and "bad.csv". | PASS |
| T38 | `test_dashboard_rejects_unavailable_model_keys_and_oversized_requests` | Reject an unknown model with HTTP 400 and a multipart request over the test limit of 1,024 bytes with HTTP 413. | Unknown model returned 400. Oversized request returned 413 and displayed "request is too large". | PASS |

T38 lowers the request limit for this test only. The application default is 8 MiB.

## Prediction and input validation

Source: [test_ids.py](../tests/test_ids.py)

| ID | Test case | Expected result | Actual result | Status |
| --- | --- | --- | --- | --- |
| T01 | `test_real_model` | Accept 150 demo rows. Counts must sum to 150 and predictions must be binary. | Normal and attack counts summed to 150. All predictions were 0 or 1. | PASS |
| T02 | `test_reject[missing]` | Reject a missing feature. | The CSV reader raised `InputError`. | PASS |
| T03 | `test_reject[extra]` | Reject an extra Label column. | The CSV reader raised `InputError`. | PASS |
| T04 | `test_reject[text]` | Reject a text value in a numeric field. | The CSV reader raised `InputError`. | PASS |
| T05 | `test_reject[nan]` | Reject a missing numeric value. | The CSV reader raised `InputError`. | PASS |
| T06 | `test_reject[inf]` | Reject an infinite value. | The CSV reader raised `InputError`. | PASS |
| T07 | `test_reject[empty]` | Reject an empty file. | The CSV reader raised `InputError`. | PASS |
| T08 | `test_reject[duplicate]` | Reject a duplicate header. | The CSV reader raised `InputError`. | PASS |
| T09 | `test_reject[absent]` | Reject a nonexistent file. | The CSV reader raised `InputError`. | PASS |
| T10 | `test_reorder` | Reversing feature columns must preserve predictions. | The full result matched the original column order. | PASS |
| T11 | `test_known_dashboard` | For [0, 1, 1], show 3 total, 1 normal, 2 attacks and alerts for records 2 and 3 only. | HTTP 200. Counts were 3, 1 and 2. Alert links included 2 and 3 and excluded 1. | PASS |
| T12 | `test_real_dashboard` | Serve the valid demo and reject the missing-column fixture. | The demo returned HTTP 200 and the invalid fixture returned HTTP 400. | PASS |

## Model and evaluation checks

Source: [test_ids.py](../tests/test_ids.py)

| ID | Test case | Expected result | Actual result | Status |
| --- | --- | --- | --- | --- |
| T13 | `test_isolation` | Keep identical feature rows out of opposite splits and exclude label and provenance fields. | No shared feature hashes. Training features excluded label, original_label, source and source_row. | PASS |
| T14 | `test_metrics` | Recompute four metrics for both models and the forest confusion matrix. Expect agreement with metrics.json. | All eight metrics agreed within tolerance. The matrix matched exactly, [[1281, 2], [3, 714]]. | PASS |
| T15 | `test_reload_new_process` | Reload the model in a new process and reproduce demo output. | The decoded result matched the original process exactly. | PASS |
| T16 | `test_model_responds_to_inputs` | Expect both forest classes on the demo and two predictions per model for two rows. | The forest produced two classes. Baseline and forest each returned two predictions for two rows. | PASS |

## CSV syntax and field constraints

Source: [test_ids.py](../tests/test_ids.py)

| ID | Test case | Expected result | Actual result | Status |
| --- | --- | --- | --- | --- |
| T17 | `test_csv_row_width_and_syntax[wide]` | Reject an extra field. | The CSV reader raised `InputError`. | PASS |
| T18 | `test_csv_row_width_and_syntax[short]` | Reject a missing field in a row. | The CSV reader raised `InputError`. | PASS |
| T19 | `test_csv_row_width_and_syntax[blank]` | Reject a blank row. | The CSV reader raised `InputError`. | PASS |
| T20 | `test_csv_row_width_and_syntax[bad_quote]` | Reject an unterminated quoted field. | The CSV reader raised `InputError`. | PASS |
| T21 | `test_physical_constraints[Total Fwd Packets--1]` | Reject Total Fwd Packets = -1. | Raised `InputError` with a constraints message. | PASS |
| T22 | `test_physical_constraints[Total Backward Packets-0.5]` | Reject Total Backward Packets = 0.5. | Raised `InputError` with a constraints message. | PASS |
| T23 | `test_physical_constraints[Subflow Fwd Packets--1]` | Reject Subflow Fwd Packets = -1. | Raised `InputError` with a constraints message. | PASS |
| T24 | `test_physical_constraints[SYN Flag Count-0.5]` | Reject SYN Flag Count = 0.5. | Raised `InputError` with a constraints message. | PASS |
| T25 | `test_physical_constraints[Destination Port-70000]` | Reject Destination Port = 70000. | Raised `InputError` with a constraints message. | PASS |
| T26 | `test_physical_constraints[Destination Port--1]` | Reject Destination Port = -1. | Raised `InputError` with a constraints message. | PASS |
| T27 | `test_physical_constraints[Destination Port-53.5]` | Reject Destination Port = 53.5. | Raised `InputError` with a constraints message. | PASS |
| T28 | `test_physical_constraints[Flow Duration--1]` | Reject Flow Duration = -1. | Raised `InputError` with a constraints message. | PASS |
| T29 | `test_physical_constraints[Fwd Packet Length Mean--0.1]` | Reject Fwd Packet Length Mean = -0.1. | Raised `InputError` with a constraints message. | PASS |
| T30 | `test_physical_constraints[Init_Win_bytes_forward--2]` | Reject Init_Win_bytes_forward = -2. | Raised `InputError` with a constraints message. | PASS |
| T31 | `test_physical_constraints[Init_Win_bytes_backward-0.5]` | Reject Init_Win_bytes_backward = 0.5. | Raised `InputError` with a constraints message. | PASS |
| T32 | `test_constraint_boundaries_and_exceptions` | Accept ports 0 and 65535, packet counts 0 and 1, window sentinel -1, Flow IAT Min -1 and mean length 0.5. | No constraint violations. Both rows loaded. | PASS |

## Packaging and report integrity

Source: [test_ids.py](../tests/test_ids.py)

| ID | Test case | Expected result | Actual result | Status |
| --- | --- | --- | --- | --- |
| T33 | `test_fresh_zip_rebuild_without_dist` | Package and rebuild after extraction without an existing dist directory. Check CRC, schema and exclusions. | Both builds succeeded. CRC passed, ids/schema.py was present and no .venv or pcap_ISCX.csv entries were found. | PASS |
| T34 | `test_report_uses_actual_run_and_errors` | Retrain with seed 43, preserve preparation history, match up to eight errors and reject changed test data. | The report used training seed 43 separately from preparation. Checked errors matched predictions and manifest. Changing test.csv stopped generation with "Stale experiment artifact". | PASS |
## Prediction backend checks

Sources: [prediction backend](../ids/predict.py), [input checks](../tests/test_ids.py), [logistic check](../tests/test_baseline_logistic.py) and [mismatch tests](../tests/test_prediction.py).

Run `python -m ids.predict --input data/demo/demo.csv` for random forest inference. For input validation, run `python -m pytest -p no:cacheprovider -q tests/test_ids.py -k "real_model or reject or reorder or csv_row_width or physical_constraints"`.

Run `python -m pytest -q -s tests/test_baseline_logistic.py::test_saved_logistic_predictions_are_binary` for logistic regression and `python -m pytest -p no:cacheprovider -q -s tests/test_prediction.py` for model/schema mismatch checks. Use the project virtual environment.

The full-suite command was `python -m pytest -p no:cacheprovider -q --junitxml=results/member5_full_suite.xml`.

| ID | Test case | Expected result | Actual result | Status |
| --- | --- | --- | --- | --- |
| M5-01 | Random forest demo inference | Return 150 binary predictions with consistent counts. | 150 records, 96 normal and 54 attack. [Output](member5_prediction.txt), [screenshot](screenshots/member5_random_forest_prediction.png). | PASS |
| M5-02 | Selected input validation checks | Accept valid and reordered columns. Reject invalid columns, numbers, rows and ranges. | 25 passed, 9 deselected in 2.42 s. [Output](member5_validation.txt), [screenshot](screenshots/member5_input_validation.png). | PASS |
| M5-03 | `test_saved_logistic_predictions_are_binary` | Return 150 predictions, all 0 or 1. | 150 records, 93 normal and 57 attack. 1 passed in 1.73 s. [Output](member5_logistic.txt), [screenshot](screenshots/member5_logistic_prediction.png). | PASS |
| M5-04 | `test_predict_rejects_model_schema_mismatch` | Both models reject a temporary schema with reversed feature order. | Both raised `Model/schema mismatch`. 2 passed in 1.75 s. [Output](member5_schema_mismatch.txt), [screenshot](screenshots/member5_model_schema_mismatch.png). | PASS |
| M5-05 | Full regression suite | All collected tests pass after the prediction test addition. | 51 passed in 51.32 s. No failures, errors or skipped cases. Exit code 0. [Output](member5_full_suite.txt), [JUnit](member5_full_suite.xml). | PASS |

The initial pytest cache permission warning was avoided with `-p no:cacheprovider`. Page integration with members 6 and 7 remains to be recorded.
