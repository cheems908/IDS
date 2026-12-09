"""Serve the fixed local demo; never trains or accepts uploads."""
from flask import Flask, render_template
from .schema import ROOT, cli, load_config, InputError
from .predict import predict_file

def create_app(config=None, predictor=None):
    c=config or load_config(); app=Flask(__name__)
    demo=(ROOT/c["demo"]).resolve()
    if not demo.is_relative_to(ROOT): raise ValueError("Demo must be inside project")
    @app.get("/")
    def index():
        try:
            r=(predictor or predict_file)(demo,ROOT/"artifacts/model.joblib",ROOT/"artifacts/feature_schema.json")
            return render_template("index.html",result=r,error=None)
        except (InputError, OSError, ValueError):
            return render_template("index.html",result=None,error="Input rejected: check CSV row widths, required columns, finite numbers and field range/integer constraints in the configured local CSV."),400
    return app
if __name__=="__main__":
    p=cli(__doc__); p.add_argument("--demo",choices=["valid","invalid"],default="valid"); p.add_argument("--port",type=int,default=5000); a=p.parse_args(); c=load_config(a.config)
    if a.demo=="invalid": c["demo"]="tests/fixtures/missing.csv"
    create_app(c).run(host="127.0.0.1",port=a.port,debug=False)
