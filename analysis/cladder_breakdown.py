"""Per-query-type breakdown for CLadder experiment results.

Usage: python analysis/cladder_breakdown.py experiments/<run-name>

Joins the saved predictions/labels with the CLadder metadata via the
question_id / desc_id so we can see accuracy for correlation / marginal /
explaining-away separately (and by graph_id if desired).
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.cladder import load_cladder_rung1  # noqa: E402


def main(exp_dir: str, ids_file: str | None = None) -> None:
    exp = Path(exp_dir)
    results = json.loads((exp / "results.json").read_text())
    preds = results["predictions"]
    labels = results["labels"]

    # Try to auto-detect the ID file from the run log. Caller can override.
    if ids_file is None:
        log = exp.parent / f"{exp.name}.log"
        if log.exists():
            import re
            m = re.search(r"--dataset-path\s+(\S+\.json)", log.read_text())
            if m:
                ids_file = m.group(1)

    # Infer rung from the experiment name (e.g. cladder-pilot-9b-rung2-*).
    rung = 1
    ename = exp.name
    for part in ename.split("-"):
        if part.startswith("rung") and part[4:].isdigit():
            rung = int(part[4:])
            break

    if ids_file and Path(ids_file).exists():
        question_ids = json.loads(Path(ids_file).read_text())
        df = load_cladder_rung1("datasets/cladder/", question_ids=question_ids,
                                  rung=rung)
    else:
        df = load_cladder_rung1("datasets/cladder/", rung=rung)

    if len(df) != len(preds):
        print(f"WARNING: loaded {len(df)} rows vs {len(preds)} predictions — "
              "dataset subset may differ. Truncating to min.")
        n = min(len(df), len(preds))
        df = df.iloc[:n].reset_index(drop=True)
        preds = preds[:n]
        labels = labels[:n]

    df["pred"] = preds
    df["label"] = labels
    df["correct"] = (df["pred"] == df["label"]).astype(int)

    print(f"\n=== {exp.name} ===")
    print(f"Overall: n={len(df)}, acc={df['correct'].mean():.4f}")
    print("\nBy query_type:")
    by_qt = df.groupby("query_type").agg(
        n=("correct", "size"),
        acc=("correct", "mean"),
    ).round(4)
    print(by_qt.to_string())

    print("\nBy graph_id:")
    by_g = df.groupby("graph_id").agg(
        n=("correct", "size"),
        acc=("correct", "mean"),
    ).round(4)
    print(by_g.to_string())

    print("\nBy (query_type, label) [yes/no balance check]:")
    by_ql = df.groupby(["query_type", "label"]).agg(
        n=("correct", "size"),
        acc=("correct", "mean"),
    ).round(4)
    print(by_ql.to_string())

    out = {
        "overall_acc": float(df["correct"].mean()),
        "by_query_type": {
            k: {"n": int(v["n"]), "acc": float(v["acc"])}
            for k, v in by_qt.to_dict("index").items()
        },
        "by_graph_id": {
            k: {"n": int(v["n"]), "acc": float(v["acc"])}
            for k, v in by_g.to_dict("index").items()
        },
    }
    (exp / "cladder_breakdown.json").write_text(json.dumps(out, indent=2))
    print(f"\nWrote {exp / 'cladder_breakdown.json'}")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        print("Usage: python analysis/cladder_breakdown.py "
              "experiments/<run-name> [ids_file.json]")
        sys.exit(1)
    main(*sys.argv[1:])
