import json, subprocess, sys
import joblib
import numpy as np
import pandas as pd
import pytest
from ids.schema import ROOT, InputError, read_input
from ids.predict import predict_file
from ids.app import create_app

@pytest.fixture
def schema(): return json.loads((ROOT/'artifacts/feature_schema.json').read_text())
@pytest.fixture
def demo(): return pd.read_csv(ROOT/'data/demo/demo.csv')
def predict(p): return predict_file(p,ROOT/'artifacts/model.joblib',ROOT/'artifacts/feature_schema.json')
def test_real_model(demo):
    r=predict(ROOT/'data/demo/demo.csv')
    assert r['total']==len(demo)==r['normal']+r['attack']
    assert {v['prediction'] for v in r['records']} <= {0,1}
@pytest.mark.parametrize('kind',['missing','extra','text','nan','inf','empty','duplicate','absent'])
def test_reject(kind,demo,tmp_path,schema):
    p=tmp_path/'bad.csv'; d=demo.head(3).copy()
    if kind=='missing': d=d.iloc[:,1:]
    elif kind=='extra': d['Label']=1
    elif kind in ['text','nan','inf']:
        d=d.astype(object); d.iloc[0,0]={'text':'oops','nan':np.nan,'inf':np.inf}[kind]
    elif kind=='empty': d=d.iloc[:0]
    elif kind=='duplicate': d.columns=[d.columns[0]]*len(d.columns)
    if kind!='absent': d.to_csv(p,index=False)
    with pytest.raises(InputError): read_input(p,schema)
def test_reorder(demo,tmp_path):
    p=tmp_path/'reorder.csv'; demo[demo.columns[::-1]].to_csv(p,index=False)
    assert predict(p)==predict(ROOT/'data/demo/demo.csv')
def test_known_dashboard():
    def fixed(*args): return dict(total=3,normal=1,attack=2,records=[dict(record_number=i+1,prediction=p) for i,p in enumerate([0,1,1])])
    page=create_app(predictor=fixed).test_client().get('/')
    assert page.status_code==200
    for text in ['Total: 3','Normal: 1','Attack: 2','<td>2</td><td>1</td>','<td>3</td><td>1</td>']: assert text in page.text
    assert '<td>1</td><td>0</td>' not in page.text
def test_real_dashboard():
    assert create_app().test_client().get('/').status_code==200
    assert create_app({'demo':'tests/fixtures/missing.csv'}).test_client().get('/').status_code==400
def test_isolation():
    a=pd.read_csv(ROOT/'data/processed/train.csv').drop(columns='label'); b=pd.read_csv(ROOT/'data/processed/test.csv').drop(columns='label')
    assert not set(pd.util.hash_pandas_object(a,index=False)) & set(pd.util.hash_pandas_object(b,index=False))
    assert not {'label','original_label','source','source_row'} & set(a.columns)
def test_metrics():
    from sklearn.metrics import accuracy_score,precision_score,recall_score,f1_score,confusion_matrix
    p=pd.read_csv(ROOT/'results/predictions.csv'); m=json.loads((ROOT/'results/metrics.json').read_text())
    for row in m['comparison']:
        for key,f in [('accuracy',accuracy_score),('precision',precision_score),('recall',recall_score),('f1',f1_score)]:
            kw={} if key=='accuracy' else {'zero_division':0}
            assert row[key]==pytest.approx(f(p.actual,p[row['model']],**kw))
    assert confusion_matrix(p.actual,p.model).tolist()==m['confusion_matrix']
def test_reload_new_process(tmp_path):
    p=tmp_path/'pred.json'
    subprocess.run([sys.executable,'-c',"from ids.predict import *; import json; from pathlib import Path; Path("+repr(str(p))+").write_text(json.dumps(predict_file(ROOT/'data/demo/demo.csv',ROOT/'artifacts/model.joblib',ROOT/'artifacts/feature_schema.json')))"],check=True)
    assert json.loads(p.read_text())==predict(ROOT/'data/demo/demo.csv')
def test_model_responds_to_inputs(demo):
    r=predict(ROOT/'data/demo/demo.csv')
    assert len({v['prediction'] for v in r['records']})==2
    for name in ['baseline','model']:
        model=joblib.load(ROOT/f'artifacts/{name}.joblib')
        assert len(model.predict(demo.head(2)))==2
