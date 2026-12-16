
import json

import pytest

from ids.predict import predict_file
from ids.schema import ROOT


@pytest.mark.parametrize(
    "model_filename",
    ["model.joblib", "logistic_regression.joblib"],
)
def test_predict_rejects_model_schema_mismatch(tmp_path, model_filename):
    original_schema_path = ROOT / "artifacts" / "feature_schema.json"
    schema = json.loads(original_schema_path.read_text(encoding="utf-8"))

    # Keep the same feature names, but reverse their expected order.
    schema["features"] = list(reversed(schema["features"]))
    mismatched_schema_path = tmp_path / "mismatched_schema.json"
    mismatched_schema_path.write_text(
        json.dumps(schema, indent=2),
        encoding="utf-8",
    )

    # The exact message confirms that the model/schema guard rejected it.
    with pytest.raises(ValueError, match="^Model/schema mismatch$"):
        predict_file(
            ROOT / "data" / "demo" / "demo.csv",
            ROOT / "artifacts" / model_filename,
            mismatched_schema_path,
        )

    print(f"{model_filename}: mismatched schema rejected")
