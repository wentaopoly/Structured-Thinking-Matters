"""F1 breakdown by problem complexity (num_variables) across experiments.

Tests the hypothesis: as the number of variables grows, the relative
benefit of structured CPDAG over enhanced-prompt baseline should grow,
because naked LLMs degrade faster on more complex graphs.

Output: prints a comparison table and writes analysis/by_complexity_table.json
"""

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.metrics import f1_score, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[1]

# (display_name, results.json path, group)
EXPERIMENTS = [
    ("Qwen baseline_enhanced (std)",   "experiments/baseline-enhanced-full/results.json",   "STD"),
    ("Qwen structured-v2 (std)",       "experiments/structured-v2-full/results.json",       "STD"),
    ("Gemma structured-v2 (std)",      "experiments/gemma4-full/results.json",              "STD"),
    ("Qwen baseline_enhanced (refac)", "experiments/qwen-baseline-refactor/results.json",   "OOD-refac"),
    ("Qwen structured-v2 (refac)",     "experiments/qwen-structured-refactor/results.json", "OOD-refac"),
    ("Qwen baseline_enhanced (paraph, partial 1000)", "experiments/qwen-baseline-paraph/results.json", "OOD-paraph"),
    # Ablations
    ("Ablation: no thinking",          "experiments/ablation-no-thinking/results.json",     "ABL"),
    ("Ablation: no constrained dec.",  "experiments/ablation-no-constrained/results.json",  "ABL"),
    ("Ablation: simple prompt (no PC)","experiments/ablation-simple-prompt/results.json",   "ABL"),
]


def load(path: Path) -> tuple[list, list, list]:
    with open(path) as f:
        d = json.load(f)
    return d["labels"], d["predictions"], d.get("num_variables", [])


def f1_by_nv(labels: list, preds: list, nvs: list) -> dict[int, dict]:
    out = {}
    for nv in sorted(set(nvs)):
        idx = [i for i, n in enumerate(nvs) if n == nv]
        if not idx:
            continue
        y_true = np.array([labels[i] for i in idx])
        y_pred = np.array([preds[i]  for i in idx])
        n_pos = int(y_true.sum())
        out[nv] = {
            "n":   len(idx),
            "n_pos": n_pos,
            "f1":  float(f1_score(y_true, y_pred, pos_label=1, zero_division=0)),
            "prec": float(precision_score(y_true, y_pred, pos_label=1, zero_division=0)),
            "rec":  float(recall_score(y_true, y_pred, pos_label=1, zero_division=0)),
        }
    return out


def fmt_pct(x: float) -> str:
    return f"{x*100:>5.1f}"


def main():
    table: dict[str, dict[int, dict]] = {}
    all_nvs: set[int] = set()
    for name, rel, _ in EXPERIMENTS:
        path = ROOT / rel
        if not path.exists():
            print(f"  ⚠️  skip {name}: {rel} not found")
            continue
        labels, preds, nvs = load(path)
        if not nvs:
            print(f"  ⚠️  skip {name}: no num_variables in results.json")
            continue
        per_nv = f1_by_nv(labels, preds, nvs)
        table[name] = per_nv
        all_nvs.update(per_nv.keys())

    nv_cols = sorted(all_nvs)
    print(f"\n{'=' * 110}")
    print(f"  F1 (Yes-class) BY NUMBER OF VARIABLES")
    print(f"{'=' * 110}")
    head = f"{'Experiment':<48}" + "".join(f"  nv={nv:<3}" for nv in nv_cols) + "   ALL"
    print(head)
    print("-" * len(head))
    for name, per_nv in table.items():
        row = f"{name:<48}"
        f1_total_w, n_total = 0.0, 0
        for nv in nv_cols:
            if nv in per_nv:
                row += f"  {fmt_pct(per_nv[nv]['f1'])}({per_nv[nv]['n']:>3})"
                f1_total_w += per_nv[nv]['f1'] * per_nv[nv]['n']
                n_total += per_nv[nv]['n']
            else:
                row += f"   --      "
        avg = f1_total_w / n_total if n_total else 0
        row += f"   {fmt_pct(avg)}"
        print(row)
    print(f"{'=' * 110}\n")

    # ── Δ structured-vs-baseline at each complexity ──
    print(f"{'=' * 80}")
    print(f"  Δ (structured − baseline_enhanced) BY COMPLEXITY  — same model, same data")
    print(f"{'=' * 80}")
    pairs = [
        ("STD",       "Qwen baseline_enhanced (std)",   "Qwen structured-v2 (std)",       "Qwen on std test"),
        ("OOD-refac", "Qwen baseline_enhanced (refac)", "Qwen structured-v2 (refac)",     "Qwen on refactor OOD"),
    ]
    for _, base_name, struct_name, label in pairs:
        if base_name not in table or struct_name not in table:
            continue
        print(f"\n  {label}:")
        print(f"    {'nv':<6} {'baseline':>10} {'structured':>12} {'Δ':>8}  {'n':>5}")
        print(f"    {'-' * 50}")
        for nv in nv_cols:
            b = table[base_name].get(nv)
            s = table[struct_name].get(nv)
            if not b or not s:
                continue
            delta = (s["f1"] - b["f1"]) * 100
            print(f"    {nv:<6} {b['f1']*100:>9.2f}  {s['f1']*100:>11.2f}  {delta:>+7.2f}  {b['n']:>5}")

    # ── Save raw table ──
    out = {
        "by_experiment": table,
        "nv_columns": nv_cols,
    }
    out_path = ROOT / "analysis/by_complexity_table.json"
    out_path.write_text(json.dumps(out, indent=2))
    print(f"\nSaved: {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
