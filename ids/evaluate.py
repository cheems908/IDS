"""Evaluate saved models on the fixed test set, without tuning."""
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
    print(pd.DataFrame(rows).to_string(index=False)); print(cm)
if __name__=="__main__": evaluate(load_config(cli(__doc__).parse_args().config))
