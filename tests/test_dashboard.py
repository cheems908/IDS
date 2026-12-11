import json
from io import BytesIO

from ids.app import create_app
from ids.predict import predict_file
from ids.schema import ROOT


DEMO = ROOT / "data/demo/demo.csv"
SCHEMA = ROOT / "artifacts/feature_schema.json"


def dashboard_records(response):
    marker = '<script id="record-data" type="application/json">'
    return json.loads(response.text.split(marker, 1)[1].split("</script>", 1)[0])


def test_dashboard_defaults_to_demo_and_random_forest():
    response = create_app().test_client().get("/")
    assert response.status_code == 200
    assert "Total: 150, Normal: 96, Attack: 54" in response.text
    assert dashboard_records(response) == predict_file(
        DEMO, ROOT / "artifacts/model.joblib", SCHEMA, with_flow_details=True
    )["records"]


def test_dashboard_runs_both_models_on_chosen_csv():
    content = b"\xef\xbb\xbf" + b"\n".join(DEMO.read_bytes().splitlines()[:101]) + b"\n"
    expected_records = []
    client = create_app().test_client()
    for model, artifact in (
        ("random_forest", "model.joblib"),
        ("logistic_regression", "logistic_regression.joblib"),
    ):
        response = client.post(
            "/", data={"model": model, "csv": (BytesIO(content), "local-test.csv")}
        )
        assert response.status_code == 200
        assert "local-test.csv" in response.text
        records = dashboard_records(response)
        assert len(records) == 100
        assert records == predict_file(
            DEMO, ROOT / "artifacts" / artifact, SCHEMA, with_flow_details=True
        )["records"][:100]
        expected_records.append(records)
    assert expected_records[0] != expected_records[1]


def test_dashboard_reports_invalid_uploaded_csv():
    response = create_app().test_client().post(
        "/", data={"model": "logistic_regression", "csv": (BytesIO(b"wrong\n1\n"), "bad.csv")}
    )
    assert response.status_code == 400
    assert "Input rejected" in response.text and "bad.csv" in response.text


def test_dashboard_rejects_unavailable_model_keys_and_oversized_requests():
    app = create_app()
    app.config["MAX_CONTENT_LENGTH"] = 1024
    with app.test_client() as client:
        assert client.post("/", data={"model": "unknown"}).status_code == 400
        oversized = client.post("/", data={"csv": (BytesIO(b"a" * 1024), "large.csv")})
        assert oversized.status_code == 413
        assert "request is too large" in oversized.text
