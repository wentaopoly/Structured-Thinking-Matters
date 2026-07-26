#!/usr/bin/env python3
"""Fail-closed aggregation: requires both GPT-5.6 models and every cell."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from cladder_common import MODELS, SPLITS, atomic_json

def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--stage", required=True, choices=("smoke", "full")); parser.add_argument("--results-root", default="results"); parser.add_argument("--output", required=True)
    args = parser.parse_args(); root, cells = Path(args.results_root), []
    missing = []
    for model in MODELS:
        for split in SPLITS:
            path = root / args.stage / model / split / "metrics.json"
            if not path.is_file(): missing.append(str(path)); continue
            metric = json.loads(path.read_text())
            expected_n = 30 if args.stage == "smoke" else 300
            if metric.get("n_valid_pairs") != expected_n or metric.get("split") != split or metric.get("stage") != args.stage or metric.get("run", {}).get("model") != model:
                missing.append(str(path) + " (invalid or wrong cell)"); continue
            cells.append({"model": model, "split": split, "baseline": metric["baseline"], "structured": metric["structured"], "paired_contingency": metric["paired_contingency"], "mcnemar_exact_two_sided_p": metric["mcnemar_exact_two_sided_p"], "bootstrap": metric["bootstrap"], "response_model_ids": metric["response_model_ids"]})
    if missing: raise SystemExit("matrix incomplete; no selective reporting permitted:\n" + "\n".join(missing))
    atomic_json(args.output, {"stage": args.stage, "all_preregistered_cells_present": True, "n_cells": len(cells), "reporting_rule": "all model × split × arm cells are present regardless of sign", "cells": cells})
if __name__ == "__main__": main()
