# Regression test record
Command: `python -m pytest -q --junitxml=results/pytest.xml`
34 passed in 11.39s (latest local run); clean-environment reproduction also passed all 34. Each named test below checks an independent assertion; see tests/test_ids.py for expected values.
|Test / expected behavior|Actual|Status|
|---|---|---|
|test_real_model|Assertions satisfied|PASS|
|test_reject[missing]|Assertions satisfied|PASS|
|test_reject[extra]|Assertions satisfied|PASS|
|test_reject[text]|Assertions satisfied|PASS|
|test_reject[nan]|Assertions satisfied|PASS|
|test_reject[inf]|Assertions satisfied|PASS|
|test_reject[empty]|Assertions satisfied|PASS|
|test_reject[duplicate]|Assertions satisfied|PASS|
|test_reject[absent]|Assertions satisfied|PASS|
|test_reorder|Assertions satisfied|PASS|
|test_known_dashboard|Assertions satisfied|PASS|
|test_real_dashboard|Assertions satisfied|PASS|
|test_isolation|Assertions satisfied|PASS|
|test_metrics|Assertions satisfied|PASS|
|test_reload_new_process|Assertions satisfied|PASS|
|test_model_responds_to_inputs|Assertions satisfied|PASS|
|test_csv_row_width_and_syntax[wide]|Assertions satisfied|PASS|
|test_csv_row_width_and_syntax[short]|Assertions satisfied|PASS|
|test_csv_row_width_and_syntax[blank]|Assertions satisfied|PASS|
|test_csv_row_width_and_syntax[bad_quote]|Assertions satisfied|PASS|
|test_physical_constraints[Total Fwd Packets--1]|Assertions satisfied|PASS|
|test_physical_constraints[Total Backward Packets-0.5]|Assertions satisfied|PASS|
|test_physical_constraints[Subflow Fwd Packets--1]|Assertions satisfied|PASS|
|test_physical_constraints[SYN Flag Count-0.5]|Assertions satisfied|PASS|
|test_physical_constraints[Destination Port-70000]|Assertions satisfied|PASS|
|test_physical_constraints[Destination Port--1]|Assertions satisfied|PASS|
|test_physical_constraints[Destination Port-53.5]|Assertions satisfied|PASS|
|test_physical_constraints[Flow Duration--1]|Assertions satisfied|PASS|
|test_physical_constraints[Fwd Packet Length Mean--0.1]|Assertions satisfied|PASS|
|test_physical_constraints[Init_Win_bytes_forward--2]|Assertions satisfied|PASS|
|test_physical_constraints[Init_Win_bytes_backward-0.5]|Assertions satisfied|PASS|
|test_constraint_boundaries_and_exceptions|Assertions satisfied|PASS|
|test_fresh_zip_rebuild_without_dist|Assertions satisfied|PASS|
|test_report_uses_actual_run_and_errors|Assertions satisfied|PASS|