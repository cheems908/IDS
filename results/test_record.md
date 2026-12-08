# Test record
Command: `python -m pytest -q --junitxml=results/pytest.xml`
Known page expectation uses independent [0,1,1]; real inference is also tested.
|Test / expected behavior|Actual|Status|
|---|---|---|
|test_real_model (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_reject[missing] (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_reject[extra] (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_reject[text] (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_reject[nan] (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_reject[inf] (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_reject[empty] (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_reject[duplicate] (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_reject[absent] (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_reorder (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_known_dashboard (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_real_dashboard (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_isolation (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_metrics (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_reload_new_process (assertions in tests/test_ids.py)|Assertions satisfied|PASS|
|test_model_responds_to_inputs (assertions in tests/test_ids.py)|Assertions satisfied|PASS|