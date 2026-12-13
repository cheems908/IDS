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
    for text in ['Total: 3','Normal: 1','Attack: 2','View record 2','View record 3']: assert text in page.text
    assert 'View record 1' not in page.text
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

@pytest.mark.parametrize('kind',['wide','short','blank','bad_quote'])
def test_csv_row_width_and_syntax(kind,demo,tmp_path,schema):
    import csv
    p=tmp_path/'malformed.csv'
    with p.open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(demo.columns)
        row=demo.iloc[0].tolist()
        if kind=='wide': writer.writerow(row+['999'])
        elif kind=='short': writer.writerow(row[:-1])
        elif kind=='blank': writer.writerow([])
        else: f.write('"unterminated')
    with pytest.raises(InputError): read_input(p,schema)

@pytest.mark.parametrize('field,value',[
    ('Total Fwd Packets',-1),('Total Backward Packets',0.5),
    ('Subflow Fwd Packets',-1),('SYN Flag Count',0.5),
    ('Destination Port',70000),('Destination Port',-1),('Destination Port',53.5),
    ('Flow Duration',-1),('Fwd Packet Length Mean',-0.1),
    ('Init_Win_bytes_forward',-2),('Init_Win_bytes_backward',0.5)])
def test_physical_constraints(field,value,demo,tmp_path,schema):
    p=tmp_path/'physical.csv';d=demo.head(1).copy().astype(float);d.loc[0,field]=value;d.to_csv(p,index=False)
    with pytest.raises(InputError,match='constraints'):read_input(p,schema)

def test_constraint_boundaries_and_exceptions(demo,tmp_path,schema):
    from ids.schema import constraint_violations
    d=demo.head(2).copy().astype(float)
    d['Destination Port']=[0,65535];d['Total Fwd Packets']=[0,1]
    d['Init_Win_bytes_forward']=[-1,0];d['Init_Win_bytes_backward']=[-1,65535]
    d['Flow IAT Min']=-1;d['Fwd Packet Length Mean']=0.5
    assert not constraint_violations(d).any().any()
    p=tmp_path/'boundaries.csv';d.to_csv(p,index=False)
    assert len(read_input(p,schema))==2

def copy_project(target):
    import shutil
    target.mkdir(exist_ok=True)
    for name in ['ids','tests','scripts','docs','artifacts','results','data']:
        shutil.copytree(ROOT/name,target/name,ignore=shutil.ignore_patterns('__pycache__'))
    for name in ['README.md','requirements.txt','config.json','.gitignore']:
        shutil.copy2(ROOT/name,target/name)

def test_fresh_zip_rebuild_without_dist(tmp_path):
    import zipfile
    project=tmp_path/'project';copy_project(project)
    assert not (project/'dist').exists()
    subprocess.run([sys.executable,'scripts/package.py'],cwd=project,check=True,capture_output=True)
    extracted=tmp_path/'extracted'
    with zipfile.ZipFile(project/'dist/SCC252_IDS_submission.zip') as z:z.extractall(extracted)
    assert not (extracted/'dist').exists()
    subprocess.run([sys.executable,'scripts/package.py'],cwd=extracted,check=True,capture_output=True)
    with zipfile.ZipFile(extracted/'dist/SCC252_IDS_submission.zip') as z:
        assert z.testzip() is None
        assert 'ids/schema.py' in z.namelist()
        assert not any('pcap_ISCX.csv' in p or '.venv' in p for p in z.namelist())

def test_report_uses_actual_run_and_errors(tmp_path):
    project=tmp_path/'alternate';copy_project(project)
    config=json.loads((project/'config.json').read_text());config['seed']=43
    (project/'config.json').write_text(json.dumps(config))
    for args in [['-m','ids.train'],['-m','ids.evaluate'],['scripts/build_docs.py']]:
        subprocess.run([sys.executable]+args,cwd=project,check=True,capture_output=True)
    text=(project/'docs/report.md').read_text()
    assert 'random_state=43' in text and 'random_state=42' not in text
    meta=json.loads((project/'artifacts/run_metadata.json').read_text())
    # Preparation seed remains distinct: changing only the training seed must not rewrite data history.
    assert f'Preparation seed {meta["config"]["seed"]}' not in text
    preds=pd.read_csv(project/'results/predictions.csv')
    manifest=pd.read_csv(project/'data/processed/manifest.csv');manifest=manifest[manifest.split=='test'].reset_index(drop=True)
    errors=preds.index[preds.actual!=preds.model]
    for i in errors[:8]:
        assert f'| {i+1} | {manifest.iloc[i].original_label} | {preds.model[i]} | {manifest.iloc[i].source_row} |' in text
    # Swapping two same-class predictions preserves all four scores but changes the error evidence.
    predicted_path = project/'results/predictions.csv'
    original = predicted_path.read_bytes()
    wrong = errors[0]
    correct = preds.index[(preds.actual == preds.actual[wrong]) & (preds.actual == preds.model)][0]
    preds.loc[[wrong, correct], 'model'] = preds.loc[[correct, wrong], 'model'].to_numpy()
    preds.to_csv(predicted_path, index=False)
    r=subprocess.run([sys.executable,'scripts/build_docs.py'],cwd=project,capture_output=True,text=True)
    assert r.returncode != 0 and 'Stale predictions for model' in r.stderr
    predicted_path.write_bytes(original)
    # Stale data cannot silently produce a seemingly valid report.
    with (project/'data/processed/test.csv').open('a') as f:f.write('\n')
    r=subprocess.run([sys.executable,'scripts/build_docs.py'],cwd=project,capture_output=True,text=True)
    assert r.returncode!=0 and 'Stale experiment artifact' in r.stderr
