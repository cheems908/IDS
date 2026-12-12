"""Validate local CSV and predict using the persisted pipeline."""
import json
from pathlib import Path
import joblib
from .schema import ROOT, cli, load_config, read_input

def predict_file(csv_path, model_path, schema_path, *, with_flow_details=False):
    schema=json.loads(Path(schema_path).read_text()); x=read_input(csv_path,schema)
    model=joblib.load(model_path)
    if list(model.feature_names_in_)!=schema["features"]: raise ValueError("Model/schema mismatch")
    predictions=model.predict(x)
    rows=[dict(record_number=i+1,prediction=int(p)) for i,p in enumerate(predictions)]
    if with_flow_details:
        columns = ["Destination Port", "Flow Duration", "Total Fwd Packets", "Total Backward Packets"]
        if all(column in x for column in columns):
            for row, (port, duration, forward, backward) in zip(rows, x[columns].itertuples(index=False, name=None)):
                row.update(port=int(port), duration_us=duration, packets=int(forward + backward))
    return dict(records=rows,total=len(rows),normal=sum(p==0 for p in predictions).item(),attack=sum(p==1 for p in predictions).item())
if __name__=="__main__":
    p=cli(__doc__); p.add_argument("--input",required=True); a=p.parse_args(); load_config(a.config)
    print(json.dumps(predict_file(ROOT/a.input,ROOT/"artifacts/model.joblib",ROOT/"artifacts/feature_schema.json"),indent=2))
