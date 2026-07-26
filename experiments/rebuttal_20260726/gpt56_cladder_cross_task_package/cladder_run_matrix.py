#!/usr/bin/env python3
"""Run and validate every preregistered cell for one stage; never filters by outcome."""
from __future__ import annotations
import argparse
import subprocess
import sys
from pathlib import Path
from cladder_common import MODELS, SPLITS

ROOT = Path(__file__).resolve().parent
def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--stage", required=True, choices=("smoke", "full")); parser.add_argument("--results-root", default=str(ROOT / "results")); parser.add_argument("--max-pairs-in-flight", type=int, default=1); parser.add_argument("--retry-errors", action="store_true")
    args = parser.parse_args(); results_root = Path(args.results_root)
    if args.stage == "full":
        absent = [str(results_root / "smoke" / model / split / "metrics.json") for model in MODELS for split in SPLITS if not (results_root / "smoke" / model / split / "metrics.json").is_file()]
        if absent:
            raise SystemExit("full stage is gated on completed smoke validation for every model/split:\n" + "\n".join(absent))
    for model in MODELS:
        for split in SPLITS:
            manifest = ROOT / "manifests" / f"{split}_{args.stage}.jsonl"
            output = results_root / args.stage / model / split
            command = [sys.executable, str(ROOT / "cladder_runner.py"), "--manifest", str(manifest), "--model", model, "--output", str(output), "--max-pairs-in-flight", str(args.max_pairs_in_flight)]
            if args.retry_errors: command.append("--retry-errors")
            subprocess.run(command, check=True)
            subprocess.run([sys.executable, str(ROOT / "cladder_validate.py"), "--manifest", str(manifest), "--results", str(output), "--output", str(output / "metrics.json")], check=True)
if __name__ == "__main__": main()
