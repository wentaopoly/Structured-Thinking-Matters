"""Cross-experiment failure overlap analysis.

For each probe/ablation experiment on the 200-sample subset, identify
which positive samples (label=1) were missed (predicted 0). Then check:
  - Are the missed positives the SAME across experiments?
  - What's the union of "hard positives" across all ablations?
  - Does this reveal a structurally challenging subset?

If the same positives are repeatedly missed, it suggests they share
a structural property the ablations all break — a deep mechanism finding.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EXPERIMENTS = [
    ("structured-v2-full",        "experiments/structured-v2-full/results.json", "REFERENCE"),
    ("probe-no-premise",          "experiments/probe-no-premise/results.json",   "probe"),
    ("probe-scrambled",           "experiments/probe-scrambled/results.json",    "probe"),
    ("drop-v_structures",         "experiments/ablation-drop-v_structures/results.json", "ablation"),
    ("drop-undirected",           "experiments/ablation-drop-undirected/results.json",   "ablation"),
    ("drop-non_adjacent",         "experiments/ablation-drop-non_adjacent/results.json", "ablation"),
]
N_SUBSET = 200


def load(path: Path) -> tuple[list[int], list[int]]:
    with open(path) as f:
        d = json.load(f)
    # Reference uses full 1162 — clip to subset for fair compare
    return d["labels"][:N_SUBSET], d["predictions"][:N_SUBSET]


def positive_indices(labels: list[int]) -> list[int]:
    return [i for i, y in enumerate(labels) if y == 1]


def main():
    # Load all
    runs = {}
    pos_idx = None
    for name, rel, _ in EXPERIMENTS:
        labels, preds = load(ROOT / rel)
        if pos_idx is None:
            pos_idx = positive_indices(labels)
        else:
            # Sanity: same labels across experiments (same dataset)
            cur = positive_indices(labels)
            assert cur == pos_idx, f"{name} has different positive indices!"
        runs[name] = preds
    print(f"Subset has {len(pos_idx)} positives at indices: {pos_idx}\n")

    # Per-experiment: which positives were MISSED (FN)?
    missed = {}
    for name, preds in runs.items():
        missed[name] = [i for i in pos_idx if preds[i] == 0]

    # Print missed-positives table
    print(f"{'Experiment':<22}  {'TP/Total':<10}  Missed positive indices")
    print("-" * 80)
    for name, _ in [(n, _) for n, _, _ in EXPERIMENTS]:
        m = missed[name]
        tp = len(pos_idx) - len(m)
        print(f"{name:<22}  {tp}/{len(pos_idx):<8}  {m if m else '(none — all caught)'}")

    # Cross-experiment overlap: how often is each positive missed?
    print(f"\n{'=' * 65}")
    print(f"  Per-positive miss frequency (across {len(EXPERIMENTS)-1} ablations)")
    print(f"{'=' * 65}")
    print(f"{'idx':<6} {'#missed':<10} {'by which experiments':<50}")
    print("-" * 70)
    ablation_names = [n for n, _, kind in EXPERIMENTS if kind != "REFERENCE"]
    for i in pos_idx:
        which = [n for n in ablation_names if i in missed[n]]
        marker = "🔴" if len(which) >= 4 else ("🟠" if len(which) >= 2 else "🟢")
        print(f"{i:<6} {len(which):<10} {marker} " + ", ".join(which))

    # Union & intersection across the "5-TP" cluster (probe + drop-v_structures)
    five_tp_cluster = ["probe-no-premise", "probe-scrambled", "drop-v_structures"]
    sets = [set(missed[n]) for n in five_tp_cluster]
    inter = sorted(set.intersection(*sets))
    union = sorted(set.union(*sets))
    print(f"\n{'=' * 65}")
    print(f"  CRITICAL CHECK: do the 3 experiments at F1=76.92 fail the SAME 2 positives?")
    print(f"{'=' * 65}")
    for n in five_tp_cluster:
        print(f"  {n:<22}  missed = {sorted(missed[n])}")
    print(f"\n  Intersection (all 3 missed):  {inter}  (size {len(inter)})")
    print(f"  Union (any of 3 missed):      {union}  (size {len(union)})")
    if len(inter) == len(union):
        print(f"\n  ✅ ALL 3 ABLATIONS MISS THE EXACT SAME POSITIVES — strong evidence")
        print(f"     these positives share a structural property requiring v-structure")
        print(f"     orientation reasoning AND grounded premise context.")
    else:
        print(f"\n  ⚠️  Different positives missed → ablations break different mechanisms.")

    # Save detailed JSON
    out = {
        "n_subset": N_SUBSET,
        "positive_indices": pos_idx,
        "missed_per_experiment": {n: missed[n] for n in [e[0] for e in EXPERIMENTS]},
        "five_tp_cluster_intersection": inter,
        "five_tp_cluster_union": union,
        "all_ablations_intersection": sorted(set.intersection(*[set(missed[n]) for n in ablation_names])),
    }
    out_path = ROOT / "analysis/probe_overlap.json"
    out_path.write_text(json.dumps(out, indent=2))
    print(f"\nSaved: {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
