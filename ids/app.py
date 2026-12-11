"""Run CSV predictions with saved models on the local machine."""
from functools import partial
from io import TextIOWrapper
from pathlib import PureWindowsPath

from flask import Flask, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from .predict import predict_file
from .schema import ROOT, cli, load_config, InputError


DEFAULT_MODEL = "random_forest"
MODELS = {
    DEFAULT_MODEL: ("Random forest", "model.joblib"),
    "logistic_regression": ("Logistic regression", "logistic_regression.joblib"),
}
MAX_REQUEST_BYTES = 8 * 1024 * 1024


def create_app(config=None, predictor=None):
    config = config or load_config()
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
    demo = (ROOT / config["demo"]).resolve()
    if not demo.is_relative_to(ROOT):
        raise ValueError("Demo must be inside project")

    predict = predictor or partial(predict_file, with_flow_details=True)
    schema = ROOT / "artifacts/feature_schema.json"
    labels = {key: label for key, (label, _) in MODELS.items()}

    def dashboard(model, filename, *, result=None, error=None, status=200):
        return render_template(
            "index.html",
            result=result,
            error=error,
            filename=filename,
            models=labels,
            selected_model=model or DEFAULT_MODEL,
            model_label=labels.get(model),
            demo_filename=demo.name,
        ), status

    @app.errorhandler(RequestEntityTooLarge)
    def input_too_large(_):
        return dashboard(
            None, None,
            error="The request is too large. Choose a CSV smaller than 8 MB.",
            status=413,
        )

    @app.route("/", methods=["GET", "POST"])
    def index():
        model = request.form.get("model", DEFAULT_MODEL)
        if model not in MODELS:
            return dashboard(
                DEFAULT_MODEL, demo.name, error="Select a supported model.", status=400
            )
        upload = request.files.get("csv")
        filename = PureWindowsPath(upload.filename).name if upload else demo.name
        model_path = ROOT / "artifacts" / MODELS[model][1]

        try:
            if upload:
                with TextIOWrapper(upload.stream, encoding="utf-8-sig", newline="") as source:
                    result = predict(source, model_path, schema)
            else:
                result = predict(demo, model_path, schema)
        except InputError as exc:
            return dashboard(model, filename, error=f"Input rejected. {exc}", status=400)
        except FileNotFoundError:
            command = "python -m ids.train" + (" --logistic-only" if model == "logistic_regression" else "")
            return dashboard(
                model, filename,
                error=f"The saved model or its feature schema is missing. Restore the project files or run {command}.",
                status=503,
            )
        except OSError:
            app.logger.exception("Failed to load the saved %s model", model)
            return dashboard(
                model, filename, error="The saved model could not be read.", status=503
            )
        except ValueError:
            app.logger.exception("Prediction failed with %s", model)
            return dashboard(
                model, filename,
                error="Prediction failed. Check the CSV values and the saved model's feature schema.",
                status=400,
            )
        return dashboard(model, filename, result=result)

    return app


if __name__ == "__main__":
    parser = cli(__doc__)
    parser.add_argument("--demo", choices=["valid", "invalid"], default="valid")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    config = load_config(args.config)
    if args.demo == "invalid":
        config["demo"] = "tests/fixtures/missing.csv"
    create_app(config).run(host="127.0.0.1", port=args.port, debug=False)
