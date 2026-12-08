"""Validate local CSV and predict using the persisted pipeline."""
import json
import joblib
from .schema import ROOT, cli, load_config, read_input

def predict_file(csv_path, model_path, schema_path):
    schema=json.loads(open(schema_path).read()); x=read_input(csv_path,schema)
    model=joblib.load(model_path)
    if list(model.feature_names_in_)!=schema["features"]: raise ValueError("Model/schema mismatch")
    predictions=model.predict(x)
    rows=[dict(record_number=i+1,prediction=int(p)) for i,p in enumerate(predictions)]
    return dict(records=rows,total=len(rows),normal=sum(p==0 for p in predictions).item(),attack=sum(p==1 for p in predictions).item())
if __name__=="__main__":
    p=cli(__doc__); p.add_argument("--input",required=True); a=p.parse_args(); load_config(a.config)
    print(json.dumps(predict_file(ROOT/a.input,ROOT/"artifacts/model.joblib",ROOT/"artifacts/feature_schema.json"),indent=2))
