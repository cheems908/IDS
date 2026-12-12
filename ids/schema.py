import argparse, csv, json
from contextlib import nullcontext
from io import TextIOBase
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
    p.write_text(json.dumps(obj, indent=2, allow_nan=False), newline="\n")
# Raw totals and flag counts are integers; means/rates/ratios are not.
COUNT_FIELDS = frozenset([
    "Total Fwd Packets", "Total Backward Packets", "Subflow Fwd Packets",
    "Subflow Bwd Packets", "act_data_pkt_fwd", "Fwd PSH Flags", "Bwd PSH Flags",
    "Fwd URG Flags", "Bwd URG Flags", "FIN Flag Count", "SYN Flag Count",
    "RST Flag Count", "PSH Flag Count", "ACK Flag Count", "URG Flag Count",
    "CWE Flag Count", "ECE Flag Count",
])
SENTINEL_FIELDS = frozenset(["Init_Win_bytes_forward", "Init_Win_bytes_backward"])

def field_constraints(features):
    """Fixed physical rules shared by preparation and inference, never fitted."""
    rules = {}
    for name in features:
        rule = {}
        if any(t in name.lower() for t in ["length", "total fwd packets", "total backward packets", "flow duration"]):
            rule["min"] = 0
        if name in COUNT_FIELDS:
            rule.update(min=0, integer=True)
        if name in {"Destination Port", "Source Port"}:
            rule.update(min=0, max=65535, integer=True)
        # CICFlowMeter uses -1 when an initialization window is unavailable.
        if name in SENTINEL_FIELDS:
            rule.update(min=-1, integer=True)
        if rule: rules[name] = rule
    return rules

def constraint_violations(x):
    violations = {}
    for name, rule in field_constraints(x.columns).items():
        values = x[name]
        bad = pd.Series(False, index=x.index)
        if "min" in rule: bad |= values < rule["min"]
        if "max" in rule: bad |= values > rule["max"]
        if rule.get("integer"): bad |= values != np.floor(values)
        violations[name] = bad
    return pd.DataFrame(violations, index=x.index)

def read_input(path, schema):
    """Validate a CSV supplied as a local path or a text stream."""
    try:
        if isinstance(path, TextIOBase):
            source = nullcontext(path)
        else:
            local_path = Path(path)
            if not local_path.is_file():
                raise InputError("Input file does not exist")
            source = local_path.open(newline="", encoding="utf-8-sig")
        # Parse once with csv so pandas cannot reinterpret an over-wide row as an index.
        with source as f:
            reader = csv.reader(f, strict=True)
            header = next(reader, [])
            if not header: raise InputError("Empty input file")
            if len(header) != len(set(header)): raise InputError("Duplicate columns")
            expected = schema["features"]
            if set(header) != set(expected):
                raise InputError(f"Column mismatch: missing={sorted(set(expected)-set(header))}; unexpected={sorted(set(header)-set(expected))}")
            rows = []
            for row in reader:
                if len(row) != len(header):
                    raise InputError(f"CSV row ending at line {reader.line_num}: expected {len(header)} fields, got {len(row)}")
                rows.append(row)
        if not rows: raise InputError("No records in input")
        x = pd.DataFrame(rows, columns=header).loc[:, expected]
        x = x.apply(pd.to_numeric, errors="raise").astype(float)
        if not np.isfinite(x.to_numpy()).all(): raise InputError("Values must be numeric and finite (no NaN or Infinity)")
        violations = constraint_violations(x)
        bad_columns = violations.columns[violations.any()].tolist()
        if bad_columns: raise InputError(f"Values violate field range/integer constraints: {bad_columns}")
        return x
    except InputError: raise
    except UnicodeError as e:
        raise InputError("The CSV must use UTF-8 encoding") from e
    except (ValueError, OSError, csv.Error, pd.errors.ParserError) as e:
        raise InputError("Invalid CSV or nonnumeric value") from e
