"""Evaluate saved models on the fixed test set, without tuning."""
import json
import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from .schema import ROOT, cli, load_config, save

def evaluate(c):
    d=pd.read_csv(ROOT/"data/processed/test.csv"); y=d.pop("label"); rows=[]; output=pd.DataFrame({"actual":y})
    for name in ["baseline","model"]:
        pred=joblib.load(ROOT/f"artifacts/{name}.joblib").predict(d); output[name]=pred
        rows.append(dict(model=name,accuracy=accuracy_score(y,pred),precision=precision_score(y,pred,zero_division=0),recall=recall_score(y,pred,zero_division=0),f1=f1_score(y,pred,zero_division=0),precision_undefined=bool(sum(pred)==0)))
    cm=confusion_matrix(y,output.model,labels=[0,1]); assert cm.sum()==len(y)
    save("results/metrics.json",dict(comparison=rows,confusion_matrix=cm.tolist(),axes="rows actual [0,1]; columns predicted [0,1]",undefined_convention="Precision/F1 displayed as 0 when no positive predictions; flagged explicitly.",errors=[dict(record_number=int(i+1),actual=int(y[i]),prediction=int(output.model[i])) for i in output.index[y!=output.model]]))
    pd.DataFrame(rows).to_csv(ROOT/"results/comparison.csv",index=False); output.to_csv(ROOT/"results/predictions.csv",index=False)
    manifest=pd.read_csv(ROOT/"data/processed/manifest.csv")
    manifest=manifest.loc[manifest.split=="test"].reset_index(drop=True)
    assert len(manifest)==len(y)
    errors=[]
    for i in output.index[y!=output.model]:
        source=manifest.iloc[i]
        errors.append(dict(record_number=int(i+1),kind="false positive" if y[i]==0 else "false negative",original_label=source.original_label,source=source.source,source_row=int(source.source_row),destination_port=float(d.iloc[i]["Destination Port"]),flow_duration=float(d.iloc[i]["Flow Duration"])))
    save("results/error_analysis.json",errors)
    diagnostics=[]
    for label in sorted(manifest.original_label.unique()):
        mask=manifest.original_label==label
        diagnostics.append(dict(original_label=label,support=int(mask.sum()),predicted_attack=int(output.loc[mask,"model"].sum())))
    save("results/attack_diagnostics.json",diagnostics)
    (ROOT/"results/evaluation_summary.txt").write_text(pd.DataFrame(rows).to_string(index=False)+"\nConfusion matrix (actual rows / predicted columns, 0 then 1):\n"+str(cm)+"\nActual errors and original-label support are saved in error_analysis.json and attack_diagnostics.json. No causal explanation inferred from feature values alone.\n")
    print(pd.DataFrame(rows).to_string(index=False)); print(cm)
if __name__=="__main__": evaluate(load_config(cli(__doc__).parse_args().config))
