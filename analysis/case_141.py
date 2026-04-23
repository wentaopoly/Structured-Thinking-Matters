"""Case study for sample 141: the 'universally hard' positive that all
five ablations fail on but the full structured method gets right.

Pulls the premise/hypothesis/label, the generated CPDAG, the model's
final answer trace, and a brief structural characterization.
"""

import json
from pathlib import Path

import pandas as pd
from datasets import load_dataset

ROOT = Path(__file__).resolve().parents[1]
import sys
IDX = int(sys.argv[1]) if len(sys.argv) > 1 else 141


def main():
    # 1. Original input
    ds = load_dataset("causal-nlp/corr2cause", split="test")
    row = ds[IDX]
    print("=" * 70)
    print(f"  CASE STUDY: sample_{IDX}")
    print("=" * 70)
    print(f"\n  Label: {row['label']}  ({'Yes' if row['label']==1 else 'No'} — deducible)")
    print(f"  num_variables: {row['num_variables']}")
    print(f"\n  RAW INPUT:")
    print("  " + "─" * 66)
    for line in row["input"].split("\n"):
        print(f"  | {line}")
    print()

    # 2. Generated CPDAG (from structured-v2-full)
    kg_path = ROOT / f"experiments/structured-v2-full/kg_generation/sample_{IDX}.json"
    if kg_path.exists():
        kg = json.load(open(kg_path))
        print(f"  GENERATED CPDAG (Qwen 27B, valid={kg['valid']}):")
        print("  " + "─" * 66)
        if kg["parsed"]:
            for k, v in kg["parsed"].items():
                print(f"  | {k:<14}: {v}")
    print()

    # 3. Final answer trace (truncated)
    ans_path = ROOT / f"experiments/structured-v2-full/final_answers/sample_{IDX}.txt"
    if ans_path.exists():
        text = ans_path.read_text()
        # Strip <think> blocks for readability; keep the conclusion
        import re
        thinking = re.findall(r"<think>(.*?)</think>", text, re.DOTALL)
        cleaned  = re.sub(r"<think>.*?</think>", "[…thinking trace omitted…]", text, flags=re.DOTALL)
        print(f"  MODEL FINAL ANSWER (Qwen 27B structured-v2-full):")
        print("  " + "─" * 66)
        for line in cleaned.strip().split("\n")[:30]:
            print(f"  | {line[:90]}")
        print(f"\n  (Thinking trace: {len(thinking)} block(s), "
              f"~{sum(len(t) for t in thinking)} chars total)")
    print()

    # 4. What did each ablation predict?
    print(f"  ABLATION PREDICTIONS for sample_{IDX} (label=1):")
    print("  " + "─" * 66)
    for name in ["structured-v2-full",
                 "probe-no-premise", "probe-scrambled",
                 "ablation-drop-v_structures",
                 "ablation-drop-undirected", "ablation-drop-non_adjacent"]:
        p = ROOT / f"experiments/{name}/results.json"
        if p.exists():
            data = json.load(open(p))
            if IDX < len(data["predictions"]):
                pred = data["predictions"][IDX]
                tag = "✓" if pred == 1 else "✗"
                print(f"  | {tag} {name:<33}  pred={pred}")
            else:
                print(f"  | ? {name:<33}  (idx {IDX} out of range, n={len(data['predictions'])})")
    print()

    # 5. Quick structural characterization
    if kg_path.exists() and kg["parsed"]:
        cpdag = kg["parsed"]
        print(f"  STRUCTURAL FEATURES OF THE CPDAG:")
        print("  " + "─" * 66)
        n_vars = len(cpdag.get("variables", []))
        n_skel = len(cpdag.get("skeleton", []))
        n_dir  = len(cpdag.get("directed", []))
        n_und  = len(cpdag.get("undirected", []))
        n_vstr = len(cpdag.get("v_structures", []))
        n_nadj = len(cpdag.get("non_adjacent", []))
        print(f"  | variables={n_vars}  skeleton edges={n_skel}  "
              f"directed={n_dir}  undirected={n_und}")
        print(f"  | v-structures={n_vstr}  non-adjacent (with sep-set)={n_nadj}")
        density = n_skel / (n_vars * (n_vars - 1) / 2) if n_vars >= 2 else 0
        print(f"  | skeleton density: {density:.2f}  ({n_skel}/{int(n_vars*(n_vars-1)/2)} possible edges)")
        ambiguity = n_und / max(n_skel, 1)
        print(f"  | direction ambiguity: {ambiguity:.2f}  ({n_und} undirected / {n_skel} skeleton)")
    print()


if __name__ == "__main__":
    main()
