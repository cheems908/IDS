"""Serve the fixed local demo; never trains or accepts uploads."""
from functools import partial

from flask import Flask, render_template
from .schema import ROOT, cli, load_config, InputError
from .predict import predict_file

def create_app(config=None, predictor=None):
    c=config or load_config(); app=Flask(__name__)
    demo=(ROOT/c["demo"]).resolve()
    if not demo.is_relative_to(ROOT): raise ValueError("Demo must be inside project")
    predict = predictor or partial(predict_file, with_flow_details=True)
    @app.get("/")
    def index():
        try:
            result = predict(demo, ROOT/"artifacts/model.joblib", ROOT/"artifacts/feature_schema.json")
            return render_template("index.html", result=result, error=None, filename=demo.name)
        except (InputError, OSError, ValueError):
            return render_template(
                "index.html", result=None, filename=demo.name,
                error="Input rejected. Check the column names, row lengths and numeric values in the local CSV.",
            ), 400
    return app
if __name__=="__main__":
    p=cli(__doc__); p.add_argument("--demo",choices=["valid","invalid"],default="valid"); p.add_argument("--port",type=int,default=5000); a=p.parse_args(); c=load_config(a.config)
    if a.demo=="invalid": c["demo"]="tests/fixtures/missing.csv"
    create_app(c).run(host="127.0.0.1",port=a.port,debug=False)
