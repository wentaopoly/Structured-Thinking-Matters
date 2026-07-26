"""L3: does the hard decoding constraint improve Turn-1 GRAPH QUALITY (not just
parse success)? Compares constrained (E5's kg_generation, seed 42) vs unconstrained
(L3's kg_generation, seed 42) emitted CPDAGs against the reference CPDAG
(analysis/oracle_cpdag_id.json). Answers Q9.

Downloads both kg_generation dirs from S3 if absent, then reports valid rate and
micro-averaged skeleton / v-structure / directed-edge F1.
"""
import json
import os
import re
import sys
import time
import pathlib
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

for line in open("/Users/wentsun/ray-jobs/.s3.env"):
    m = re.match(r'\s*export\s+(\w+)="?([^"]*)"?\s*$', line)
    if m:
        os.environ[m.group(1)] = m.group(2)
from src.s3_artifacts import load_s3_config_from_env, get_bytes, s3_key

CFG = load_s3_config_from_env(required=True)
RUNS = {
    "constrained (E5, s42)": "e5-oracle-cpdag-s42-h100",
    "unconstrained (L3, s42)": "l3-unconstrained-s42-h100",
}


def ensure_kg(name, n=1162):
    kg = ROOT / "experiments" / name / "kg_generation"
    kg.mkdir(parents=True, exist_ok=True)
    have = len(list(kg.glob("sample_*.json")))
    if have >= n - 5:
        return kg
    print(f"  downloading {name} kg_generation ({have} present) ...", flush=True)
    dl = fail = 0
    for i in range(n):
        f = kg / f"sample_{i}.json"
        if f.exists():
            continue
        key = s3_key(CFG, name, "experiments", name, "kg_generation", f"sample_{i}.json")
        for attempt in range(5):
            try:
                f.write_bytes(get_bytes(CFG, key, timeout_s=30)); dl += 1; break
            except Exception:
                if attempt == 4:
                    fail += 1
                else:
                    time.sleep(1)
        if dl and dl % 300 == 0:
            print(f"    ... {dl} downloaded", flush=True)
    print(f"  downloaded {dl}, missing/failed {fail}", flush=True)
    return kg


def edgeset_skel(a):
    out = set()
    for e in a.get("skeleton", []):
        p = re.split(r"[-]", e.strip())
        if len(p) == 2:
            out.add(tuple(sorted((p[0].strip(), p[1].strip()))))
    return out


def edgeset_dir(a):
    out = set()
    for e in a.get("directed", []):
        m = re.match(r"\s*(\w+)\s*->\s*(\w+)", e)
        if m:
            out.add((m.group(1), m.group(2)))
    return out


def vset(a):
    out = set()
    for e in a.get("v_structures", []):
        m = re.match(r"\s*(\w+)\s*->\s*(\w+)\s*<-\s*(\w+)", e)
        if m:
            a1, c, b1 = m.group(1), m.group(2), m.group(3)
            out.add((tuple(sorted((a1, b1))), c))
    return out


def micro_f1(preds_true):
    tp = fp = fn = 0
    for pred, true in preds_true:
        tp += len(pred & true)
        fp += len(pred - true)
        fn += len(true - pred)
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return (2 * p * r / (p + r) if p + r else 0.0)


def main():
    oracle = json.load(open(ROOT / "analysis" / "oracle_cpdag_id.json"))
    for label, name in RUNS.items():
        kg = ensure_kg(name)
        n = len(oracle)
        valid = 0
        skel_pairs, dir_pairs, v_pairs = [], [], []
        for i in range(n):
            f = kg / f"sample_{i}.json"
            if not f.exists():
                continue
            d = json.load(open(f))
            if not d.get("valid"):
                continue
            valid += 1
            a = d.get("parsed") or {}
            ref = oracle[i]
            skel_pairs.append((edgeset_skel(a), edgeset_skel(ref)))
            dir_pairs.append((edgeset_dir(a), edgeset_dir(ref)))
            v_pairs.append((vset(a), vset(ref)))
        print(f"\n=== {label} ===")
        print(f"  valid rate: {valid}/{n} = {100*valid/n:.1f}%")
        print(f"  skeleton  F1 (vs reference CPDAG): {micro_f1(skel_pairs):.4f}")
        print(f"  v-struct  F1: {micro_f1(v_pairs):.4f}")
        print(f"  directed  F1: {micro_f1(dir_pairs):.4f}")


if __name__ == "__main__":
    main()
