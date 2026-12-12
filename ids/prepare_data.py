"""Deterministic, fixed-rule cleaning before stratified sampling."""
import csv, hashlib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from .schema import ROOT, cli, load_config, save, constraint_violations, field_constraints

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024*1024), b""): h.update(b)
    return h.hexdigest()
def counts(s): return {str(k): int(v) for k,v in s.value_counts().items()}
def prepare(c):
    pieces=[]; audit={"files":[], "negative_rule":"Reject negatives in packet/byte counts, lengths and duration. Ports must be integers in 0..65535; packet and flag counts are nonnegative integers. Window fields allow -1 sentinel. Other negative statistics audited only."}
    features=None
    for name in c["raw_files"]:
        path=ROOT/name
        with path.open(newline="") as f: raw=next(csv.reader(f))
        names=[s.strip() for s in raw]
        unique=list(dict.fromkeys(names)); duplicates={n:[i for i,v in enumerate(names) if v==n] for n in unique if names.count(n)>1}
        entry={"file":name,"sha256":sha(path),"raw_rows":0,"original_labels":{},"invalid_rows":0,"negative_rows":0,"constraint_rows":0,"constraint_values_by_column":{},"negative_values_by_column":{},"duplicate_columns":duplicates}
        for chunk in pd.read_csv(path,header=0,names=[f"c{i}" for i in range(len(names))],chunksize=50000):
            entry["raw_rows"]+=len(chunk)
            for n,idx in duplicates.items():
                a=pd.to_numeric(chunk.iloc[:,idx[0]],errors="coerce")
                for i in idx[1:]:
                    b=pd.to_numeric(chunk.iloc[:,i],errors="coerce")
                    if not ((a==b)|(a.isna()&b.isna())).all(): raise ValueError(f"Unequal duplicate column {n}")
            d=chunk.iloc[:,[names.index(n) for n in unique]].copy(); d.columns=unique
                        label = d.pop("Label").astype("string").str.strip()
            allowed_labels = {"BENIGN", "DDoS", "PortScan", "Bot"}
            invalid_labels = ~label.isin(allowed_labels)

            if invalid_labels.any():
                first_bad_row = label[invalid_labels].index[0]
                bad_label = label.loc[first_bad_row]
                label_text = (
                    "<empty>" if pd.isna(bad_label) or bad_label == ""
                    else repr(bad_label)
                )
                raise ValueError(
                    f"{name}: invalid Label {label_text} at CSV row {first_bad_row + 2}"
                )
            for k,v in counts(label).items(): entry["original_labels"][k]=entry["original_labels"].get(k,0)+v
            # These inputs have aggregate statistics and destination port; exclude explicit identities if present.
            d=d.drop(columns=[n for n in ["Flow ID","Source IP","Destination IP","Source Port","Timestamp"] if n in d])
            if features is None: features=list(d.columns)
            if list(d.columns)!=features: raise ValueError("Inconsistent input feature headers")
            d=d.apply(pd.to_numeric,errors="coerce").astype(float)
            valid=np.isfinite(d.to_numpy()).all(axis=1)
            entry["invalid_rows"]+=int((~valid).sum())
            for col in features:
                n=int((d[col]<0).sum())
                if n: entry["negative_values_by_column"][col]=entry["negative_values_by_column"].get(col,0)+n
            nonnegative=[n for n in features if any(t in n.lower() for t in ["length","total fwd packets","total backward packets","flow duration"])]
            negative=(d[nonnegative]<0).any(axis=1)
            entry["negative_rows"]+=int((valid&negative).sum())
            violations=constraint_violations(d)
            outside=violations.any(axis=1)
            entry["constraint_rows"]+=int((valid&~negative&outside).sum())
            for col in violations:
                entry["constraint_values_by_column"][col]=entry["constraint_values_by_column"].get(col,0)+int(violations[col].sum())
            keep=valid&~negative&~outside
            d=d.loc[keep].copy(); d["original_label"]=label.loc[keep]; d["source"]=name; d["source_row"]=chunk.index[keep]+2
            pieces.append(d)
        entry["binary_counts"]={"0":entry["original_labels"].get("BENIGN",0),"1":sum(v for k,v in entry["original_labels"].items() if k!="BENIGN")}
        audit["files"].append(entry)
    d=pd.concat(pieces,ignore_index=True)
    audit["after_invalid_and_negative"]=sum(e["raw_rows"]-e["invalid_rows"]-e["negative_rows"] for e in audit["files"])
    audit["after_constraints"]=len(d)
    audit["preparation_config"]=c
    # Full feature equality, not label equality, determines conflicting groups.
    conflict=d.groupby(features,dropna=False,sort=False)["original_label"].transform("nunique")>1
    audit["conflicting_rows_removed"]=int(conflict.sum()); d=d.loc[~conflict]
    before=len(d); d=d.drop_duplicates(features)
    audit["duplicate_rows_removed"]=before-len(d); audit["clean_rows"]=len(d); audit["clean_labels"]=counts(d.original_label)
    n=min(c["sample_size"],len(d))
    if n<len(d): _,sample=train_test_split(d,test_size=n,stratify=d.original_label,random_state=c["seed"])
    else: sample=d
    train,test=train_test_split(sample,test_size=c["test_size"],stratify=sample.original_label,random_state=c["seed"])
        for split, frame in [("train", train), ("test", test)]:
        binary_labels = (frame["original_label"] != "BENIGN").astype(int)
        if set(binary_labels) != {0, 1}:
            raise ValueError(f"{split} split must contain both normal and attack records")

    train_hashes = set(pd.util.hash_pandas_object(train[features], index=False))
    test_hashes = set(pd.util.hash_pandas_object(test[features], index=False))
    if train_hashes & test_hashes:
        raise ValueError("Train and test splits contain matching feature rows")
    manifest=[]
    for split,frame in [("train",train),("test",test)]:
        frame=frame.copy(); frame["label"]=(frame.original_label!="BENIGN").astype(int)
        frame[features+["label"]].to_csv(ROOT/f"data/processed/{split}.csv",index=False,lineterminator="\n")
        for _,r in frame.iterrows(): manifest.append(dict(split=split,source=r.source,source_row=int(r.source_row),original_label=r.original_label))
        audit[split]={"rows":len(frame),"original_labels":counts(frame.original_label),"binary":counts(frame.label)}
    pd.DataFrame(manifest).to_csv(ROOT/"data/processed/manifest.csv",index=False)
    test[features].head(150).to_csv(ROOT/"data/demo/demo.csv",index=False)
    test[features].head(3).drop(columns=features[0]).to_csv(ROOT/"tests/fixtures/missing.csv",index=False)
    save("artifacts/feature_schema.json",dict(version=2,constraints=field_constraints(features),features=features,dtype="float64",label_mapping={"BENIGN":0,"attack":1}))
    audit["sample_requested"]=c["sample_size"]; audit["sample_actual"]=n
    audit["demo"]={"split":"test","rows":150,"selection":"first rows in persisted test order"}
    audit["split_limitation"]="No reliable flow association key in supplied aggregate CSVs; stratified random split may contain correlated flows."
    save("results/data_audit.json",audit)
    print({k:audit[k] for k in ["clean_rows","conflicting_rows_removed","duplicate_rows_removed","train","test"]})
if __name__=="__main__": prepare(load_config(cli(__doc__).parse_args().config))
