"""Balance-sample a generated JSONL pool into a pipeline-ready CSV.

Mirrors the n7_pilot300.csv format (columns: input,label,num_variables).
Stratified 50/50 label sample with a fixed seed; spreads picks across
MECs (round-robin by mec_id) so no single graph dominates.

Usage:
  python make_balanced_csv.py n9_raw.jsonl n9_pilot300.csv --per-class 150
"""
import argparse
import csv
import json
import random
from collections import defaultdict


def load_pool(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def round_robin_by_mec(rows, k, rng):
    by_mec = defaultdict(list)
    for r in rows:
        by_mec[r["mec_id"]].append(r)
    for bucket in by_mec.values():
        rng.shuffle(bucket)
    order = sorted(by_mec)
    rng.shuffle(order)
    picked = []
    i = 0
    while len(picked) < k and any(by_mec[m] for m in order):
        m = order[i % len(order)]
        if by_mec[m]:
            picked.append(by_mec[m].pop())
        i += 1
    if len(picked) < k:
        raise SystemExit(f"pool exhausted: wanted {k}, got {len(picked)}")
    return picked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonl_in")
    ap.add_argument("csv_out")
    ap.add_argument("--per-class", type=int, default=150)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    pool = load_pool(args.jsonl_in)
    pos = [r for r in pool if r["label"] == 1]
    neg = [r for r in pool if r["label"] == 0]
    print(f"pool: {len(pool)} rows, {len(pos)} pos / {len(neg)} neg")

    rows = round_robin_by_mec(pos, args.per_class, rng) + \
        round_robin_by_mec(neg, args.per_class, rng)
    rng.shuffle(rows)

    with open(args.csv_out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["input", "label", "num_variables"])
        w.writeheader()
        for r in rows:
            w.writerow({"input": r["input"], "label": r["label"],
                        "num_variables": r["num_variables"]})

    lens = sorted(len(r["input"]) for r in rows)
    est = [c // 4 for c in lens]  # rough token estimate
    print(f"wrote {len(rows)} rows to {args.csv_out}")
    print(f"input length (chars): min={lens[0]} med={lens[len(lens)//2]} max={lens[-1]}")
    print(f"approx tokens:        min={est[0]} med={est[len(est)//2]} max={est[-1]}")


if __name__ == "__main__":
    main()
