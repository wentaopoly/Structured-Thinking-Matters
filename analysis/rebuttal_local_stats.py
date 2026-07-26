"""Paired significance stats for rebuttal: McNemar + bootstrap CIs for all
secondary comparisons, per-seed tests, and a k=3 self-consistency control
assembled from existing full-split baseline runs (no GPU needed).

Outputs analysis/rebuttal_local_stats.json.
"""
import json
import math
import os
import random
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = 10_000


def load(path):
    d = json.load(open(os.path.join(ROOT, path)))
    return d["labels"], d["predictions"]


def f1_yes(labels, preds):
    tp = sum(1 for l, p in zip(labels, preds) if l == 1 and p == 1)
    fp = sum(1 for l, p in zip(labels, preds) if l == 0 and p == 1)
    fn = sum(1 for l, p in zip(labels, preds) if l == 1 and p == 0)
    if tp == 0:
        return 0.0
    prec, rec = tp / (tp + fp), tp / (tp + fn)
    return 2 * prec * rec / (prec + rec)


def mcnemar_exact(worse, better):
    n = worse + better
    if n == 0:
        return 1.0
    k = min(worse, better)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n * 2
    return min(1.0, p)


def paired(name, base_path, struct_path, base_preds=None):
    lb, pb = load(base_path) if base_preds is None else base_preds
    ls, ps = load(struct_path)
    assert lb == ls, f"label order mismatch in {name}"
    n = len(lb)
    f1b, f1s = f1_yes(lb, pb), f1_yes(ls, ps)
    cb = [int(x == y) for x, y in zip(lb, pb)]
    cs = [int(x == y) for x, y in zip(ls, ps)]
    s_better = sum(1 for a, b in zip(cb, cs) if b == 1 and a == 0)
    b_better = sum(1 for a, b in zip(cb, cs) if a == 1 and b == 0)
    p = mcnemar_exact(b_better, s_better)
    rng = random.Random(0)
    idx = list(range(n))
    deltas = []
    for _ in range(B):
        s = [rng.choice(idx) for _ in range(n)]
        deltas.append(
            f1_yes([ls[i] for i in s], [ps[i] for i in s])
            - f1_yes([lb[i] for i in s], [pb[i] for i in s])
        )
    deltas.sort()
    out = {
        "n": n,
        "f1_base": round(100 * f1b, 2),
        "f1_struct": round(100 * f1s, 2),
        "delta_pp": round(100 * (f1s - f1b), 2),
        "mcnemar": {"struct_better": s_better, "base_better": b_better, "p": p},
        "bootstrap_ci95_pp": [round(100 * deltas[int(0.025 * B) - 1], 2),
                              round(100 * deltas[int(0.975 * B) - 1], 2)],
        "frac_delta_pos": round(sum(1 for d in deltas if d > 0) / B, 4),
    }
    print(f"{name:55s} {out['f1_base']:6.2f} -> {out['f1_struct']:6.2f}  "
          f"Δ{out['delta_pp']:+6.2f}  p={p:.3g}  CI[{out['bootstrap_ci95_pp'][0]:+.2f},"
          f"{out['bootstrap_ci95_pp'][1]:+.2f}]")
    return out


results = {}

RAY = "experiments/ray_results/qwen35_fullid"
PAIRS = {
    # per-seed full-ID tests (seed 42 = primary; seed 62 from Ray artifacts)
    "qwen35_27b_id_seed42": ("experiments/baseline-enhanced-full/results.json",
                             "experiments/structured-v2-full/results.json"),
    "qwen35_27b_id_seed62": (f"{RAY}/qwen35-fullid-baseline-s62-gdntriton-20260506003301/compact_predictions.json",
                             f"{RAY}/qwen35-fullid-structured-s62-rerun-s3-20260506135115/compact_predictions.json"),
    # secondary comparisons reported single-seed in the paper
    "qwen35_27b_refactor_ood": ("experiments/qwen-baseline-refactor/results.json",
                                "experiments/qwen-structured-refactor/results.json"),
    "qwen36_27b_id": ("experiments/qwen36-baseline-full-aligned/results.json",
                      "experiments/qwen36-structured-full-aligned-stopfix/results.json"),
    "qwen35_9b_id": ("experiments/qwen9b-baseline-standard/results.json",
                     "experiments/qwen9b-structured-standard/results.json"),
    "gpt54mini_id": ("experiments/gpt54mini-baseline-enhanced-20260417-0621/results.json",
                     "experiments/gpt54mini-structured-full-v3/results.json"),
    "gemma4_31b_id_unconstrained": ("experiments/gemma4-baseline-standard/results.json",
                                    "experiments/gemma4-full/results.json"),
    "twoturn_prose_vs_structured": ("experiments/qwen35-baseline-two-turn-free-full/results.json",
                                    "experiments/structured-v2-full/results.json"),
    # probes: reference is full structured; "base" = probe condition, so Δ>0 means
    # the intact graph beats the corrupted one.
    "probe_full_scramble_vs_full": ("experiments/probe-scrambled-full-qwen27b/results.json",
                                    "experiments/structured-v2-full/results.json"),
    "probe_no_premise_vs_full": ("experiments/probe-no-premise-full-qwen27b/results.json",
                                 "experiments/structured-v2-full/results.json"),
}

for name, (b, s) in PAIRS.items():
    try:
        results[name] = paired(name, b, s)
    except (FileNotFoundError, AssertionError) as e:
        print(f"{name}: SKIP ({e})")
        results[name] = {"error": str(e)}

# --- k=3 self-consistency: majority vote over three full-split baseline seeds ---
try:
    l42, p42 = load("experiments/baseline-enhanced-full/results.json")
    l52, p52 = load(f"{RAY}/qwen35-fullid-baseline-s52-gdntriton-20260506003301/compact_predictions.json")
    l62, p62 = load(f"{RAY}/qwen35-fullid-baseline-s62-gdntriton-20260506003301/compact_predictions.json")
    assert l42 == l52 == l62
    maj = [int(a + b + c >= 2) for a, b, c in zip(p42, p52, p62)]
    results["baseline_sc_k3_majority"] = paired(
        "baseline_SC_k3_vs_structured",
        None, "experiments/structured-v2-full/results.json", base_preds=(l42, maj))
    results["baseline_sc_k3_majority"]["note"] = (
        "majority vote over full-ID baseline seeds 42/52/62; compare with "
        "single-seed baselines 73.01/80.94/78.53 and structured 86.36")
except (FileNotFoundError, AssertionError) as e:
    print("SC k=3: SKIP", e)

with open(os.path.join(ROOT, "analysis/rebuttal_local_stats.json"), "w") as f:
    json.dump(results, f, indent=2)
print("\nwrote analysis/rebuttal_local_stats.json")
