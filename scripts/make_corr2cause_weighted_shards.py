"""Create weighted Corr2Cause CSV shards for parallel Ray jobs.

The full-ID split is dominated by n=5/n=6 examples, which are materially
slower. This script uses longest-processing-time bin packing with a configurable
weight per ``num_variables`` so each shard has similar estimated cost rather
than merely similar row count.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


DEFAULT_WEIGHTS = {
    2: 1.0,
    3: 1.5,
    4: 2.3,
    5: 3.4,
    6: 4.6,
}


def _parse_weights(raw: str) -> dict[int, float]:
    if not raw:
        return dict(DEFAULT_WEIGHTS)
    weights: dict[int, float] = {}
    for item in raw.split(","):
        key, value = item.split("=", 1)
        weights[int(key.strip())] = float(value.strip())
    return weights


def _row_weight(row: dict[str, str], weights: dict[int, float]) -> float:
    nvars = int(row["num_variables"])
    return weights.get(nvars, float(nvars * nvars))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        default="datasets/corr2cause_test_var_rename.csv",
        help="Full Corr2Cause CSV with input,label,num_variables columns.",
    )
    parser.add_argument("--out-dir", default="datasets/corr2cause_shards/full_id_weighted4")
    parser.add_argument("--shards", type=int, default=4)
    parser.add_argument(
        "--weights",
        default="",
        help="Comma-separated num_variables weights, e.g. '2=1,3=1.5,4=2.3,5=3.4,6=4.6'.",
    )
    args = parser.parse_args()

    in_path = Path(args.input)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    weights = _parse_weights(args.weights)

    with in_path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    for idx, row in enumerate(rows):
        row["orig_index"] = str(idx)

    bins: list[list[dict[str, str]]] = [[] for _ in range(args.shards)]
    loads = [0.0 for _ in range(args.shards)]
    sorted_rows = sorted(
        rows,
        key=lambda row: (_row_weight(row, weights), int(row["orig_index"])),
        reverse=True,
    )
    for row in sorted_rows:
        shard = min(range(args.shards), key=lambda i: (loads[i], len(bins[i]), i))
        bins[shard].append(row)
        loads[shard] += _row_weight(row, weights)

    summary = {
        "input": str(in_path),
        "out_dir": str(out_dir),
        "shards": args.shards,
        "weights": weights,
        "total_rows": len(rows),
        "total_weight": sum(loads),
        "shard_summaries": [],
    }
    fieldnames = ["input", "label", "num_variables", "orig_index"]
    for shard, shard_rows in enumerate(bins):
        shard_rows = sorted(shard_rows, key=lambda row: int(row["orig_index"]))
        out_path = out_dir / f"shard_{shard:02d}.csv"
        with out_path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows({key: row[key] for key in fieldnames} for row in shard_rows)

        n_by_vars: dict[str, int] = {}
        label_dist: dict[str, int] = {}
        for row in shard_rows:
            n_by_vars[row["num_variables"]] = n_by_vars.get(row["num_variables"], 0) + 1
            label_dist[row["label"]] = label_dist.get(row["label"], 0) + 1
        summary["shard_summaries"].append(
            {
                "shard": shard,
                "path": str(out_path),
                "rows": len(shard_rows),
                "weight": loads[shard],
                "num_variables": dict(sorted(n_by_vars.items(), key=lambda item: int(item[0]))),
                "label_dist": dict(sorted(label_dist.items())),
                "first_orig_index": int(shard_rows[0]["orig_index"]) if shard_rows else None,
                "last_orig_index": int(shard_rows[-1]["orig_index"]) if shard_rows else None,
            }
        )

    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True))
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
