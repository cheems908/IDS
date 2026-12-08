import argparse, csv, json
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
class InputError(ValueError): pass
def load_config(path="config.json"):
    p = Path(path)
    if not p.is_absolute(): p = ROOT / p
    return json.loads(p.read_text())
def cli(description):
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--config", default="config.json")
    return p
def save(path, obj):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, allow_nan=False))
def read_input(path, schema):
    p = Path(path)
    if not p.is_file(): raise InputError("Input file does not exist")
    try:
        with p.open(newline="") as f: header = next(csv.reader(f), [])
        if not header: raise InputError("Empty input file")
        if len(header) != len(set(header)): raise InputError("Duplicate columns")
        expected = schema["features"]
        if set(header) != set(expected):
            raise InputError(f"Column mismatch: missing={sorted(set(expected)-set(header))}; unexpected={sorted(set(header)-set(expected))}")
        x = pd.read_csv(p).loc[:, expected]
        if x.empty: raise InputError("No records in input")
        x = x.apply(pd.to_numeric, errors="raise").astype(float)
        if not np.isfinite(x.to_numpy()).all(): raise InputError("Values must be numeric and finite (no NaN or Infinity)")
        return x
    except InputError: raise
    except (ValueError, OSError, pd.errors.ParserError) as e: raise InputError("Invalid CSV or nonnumeric value") from e
