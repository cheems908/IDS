The prediction backend is maintained by team member 5. It reads unlabelled network flow CSV files, validates the data and uses saved models to predict normal traffic as 0 or suspected attacks as 1. Input checks are implemented in ids/schema.py, and prediction is implemented in ids/predict.py.

The main function is predict_file. Its arguments are csv_path, model_path and schema_path. It accepts a local CSV path or a decoded text stream. The optional keyword argument with_flow_details defaults to False. The random forest model is artifacts/model.joblib, the logistic regression model is artifacts/logistic_regression.joblib, and both use artifacts/feature_schema.json.

The CSV must use UTF-8, contain a header and at least one record, and match all 77 schema features. UTF-8 BOM is supported. Missing, extra or duplicate columns, malformed rows, text values, NaN and Infinity are rejected. Valid columns are reordered to match the schema. Ports must be integers from 0 to 65535, packet and flag counts must satisfy the nonnegative integer rules, and length and duration fields follow the shared range checks. Initial window fields accept the -1 unavailable sentinel. The saved logistic regression pipeline applies its own fitted standardization to raw input features.

The function returns records, total, normal and attack. Each record contains a record_number starting at 1 and a prediction of 0 or 1. Record order follows the CSV. The number of records must equal total, and normal plus attack must equal total. When with_flow_details is True and the required columns exist, records also include port, duration_us and packets.

Invalid CSV input raises InputError. A feature-order mismatch raises ValueError with the message Model/schema mismatch. Missing model or schema files raise FileNotFoundError. The Flask application handles input and mismatch errors with HTTP 400 and missing model or schema files with HTTP 503. InputError should be caught before ValueError because it inherits from ValueError.

From the project root, run .\.venv\Scripts\python.exe -m ids.predict --input data/demo/demo.csv to predict with the random forest. Run .\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q -s tests/test_prediction.py to check model/schema mismatch handling.

The evidence saved on 14 December 2026 shows 150 predictions for each classifier. Random forest predicted 96 normal and 54 attack records. Logistic regression predicted 93 normal and 57 attack records, with its binary-output test passing. Input validation recorded 25 passed and 9 deselected. Both model/schema mismatch cases passed by rejecting a temporary schema with reversed feature order.

Full outputs are saved in results/member5_prediction.txt, results/member5_validation.txt, results/member5_logistic.txt and results/member5_schema_mismatch.txt. Supporting screenshots are in results/screenshots. The executing member for these runs is Yu Chengyu.

For handover, members 5 and 6 should verify returned results and error handling together. Member 7 should check the page display. A known example with predictions 0, 1 and 1 should produce total 3, normal 1 and attack 2, with alerts for records 2 and 3. Page integration results remain to be recorded.
