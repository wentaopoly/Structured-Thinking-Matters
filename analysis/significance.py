"""Significance tests for key pairwise method comparisons.

Reports for each pair (A vs B):
  - Δ F1_yes (B − A) on the shared n=1162 test set
  - McNemar p-value on pairwise 0/1 predictions (exact, binomial test)
  - Bootstrap 95% CI for F1 difference (10k resamples)
  - Agreement rate

Usage:
    python analysis/significance.py

Writes analysis/significance.json and prints a human-readable summary.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Sequence

import numpy as np
from scipy import stats
from sklearn.metrics import f1_score


REPO = Path(__file__).resolve().parent.parent
EXP = REPO / "experiments"


def load_results(name: str) -> tuple[np.ndarray, np.ndarray]:
    with open(EXP / name / "results.json") as f:
        d = json.load(f)
    return np.array(d["labels"]), np.array(d["predictions"])


def mcnemar(a: np.ndarray, b: np.ndarray, labels: np.ndarray) -> dict:
    """Exact McNemar test comparing whether B is correct when A is wrong,
    vs A is correct when B is wrong."""
    a_right = (a == labels)
    b_right = (b == labels)
    b_better = int(np.sum((~a_right) & b_right))
    a_better = int(np.sum(a_right & (~b_right)))
    n_discordant = b_better + a_better
    if n_discordant == 0:
        return dict(b_better=0, a_better=0, p=1.0, n_discordant=0)
    p = stats.binomtest(b_better, n=n_discordant, p=0.5).pvalue
    return dict(b_better=b_better, a_better=a_better, p=float(p),
                n_discordant=n_discordant)


def bootstrap_delta_f1(
    preds_a: np.ndarray, preds_b: np.ndarray, labels: np.ndarray,
    n_boot: int = 10_000, rng_seed: int = 0,
) -> dict:
    rng = np.random.default_rng(rng_seed)
    n = len(labels)
    deltas = np.empty(n_boot, dtype=np.float32)
    for i in range(n_boot):
        idx = rng.integers(0, n, size=n)
        f1_a = f1_score(labels[idx], preds_a[idx], pos_label=1, zero_division=0)
        f1_b = f1_score(labels[idx], preds_b[idx], pos_label=1, zero_division=0)
        deltas[i] = f1_b - f1_a
    return dict(
        delta_mean=float(deltas.mean()),
        ci_lo=float(np.percentile(deltas, 2.5)),
        ci_hi=float(np.percentile(deltas, 97.5)),
        frac_b_better=float((deltas > 0).mean()),
    )


def compare(name_a: str, name_b: str) -> dict:
    la, pa = load_results(name_a)
    lb, pb = load_results(name_b)
    assert np.array_equal(la, lb), \
        f"Labels differ between {name_a} and {name_b}; are they the same split?"
    labels = la
    f1_a = f1_score(labels, pa, pos_label=1, zero_division=0)
    f1_b = f1_score(labels, pb, pos_label=1, zero_division=0)
    return dict(
        a=name_a, b=name_b, n=len(labels),
        f1_a=float(f1_a), f1_b=float(f1_b),
        delta=float(f1_b - f1_a),
        agreement=float((pa == pb).mean()),
        mcnemar=mcnemar(pa, pb, labels),
        bootstrap=bootstrap_delta_f1(pa, pb, labels),
    )


def _fmt(d: dict) -> str:
    m, bs = d["mcnemar"], d["bootstrap"]
    return (
        f"  {d['a']:<45s} → {d['b']}\n"
        f"    n={d['n']}, F1 {d['f1_a']:.4f} → {d['f1_b']:.4f}  Δ={d['delta']:+.4f}\n"
        f"    bootstrap 95% CI for Δ: [{bs['ci_lo']:+.4f}, {bs['ci_hi']:+.4f}]  "
        f"P(B>A) = {bs['frac_b_better']:.3f}\n"
        f"    McNemar: B>A={m['b_better']}, A>B={m['a_better']}, n_disc={m['n_discordant']}, "
        f"p={m['p']:.2e}\n"
        f"    agreement: {d['agreement']:.3f}\n"
    )


def main() -> None:
    PAIRS = [
        # Main comparisons the paper relies on
        ("baseline-enhanced-full",              "structured-v2-full"),
        ("baseline-enhanced-full",              "baseline-struct-prompt-qwen27b-full"),
        ("baseline-struct-prompt-qwen27b-full", "structured-v2-full"),
        # Generic two-turn free-text control (no PC/CPDAG scaffold)
        ("baseline-enhanced-full",              "qwen35-baseline-two-turn-free-full"),
        ("qwen35-baseline-two-turn-free-full",  "structured-v2-full"),
        # Probe grounding tests
        ("structured-v2-full",                  "probe-no-premise-full-qwen27b"),
        ("structured-v2-full",                  "probe-scrambled-full-qwen27b"),
        ("probe-no-premise-full-qwen27b",       "probe-scrambled-full-qwen27b"),
        # Is scrambled CPDAG worse than simply no structure (PC-prompted single turn)?
        ("probe-scrambled-full-qwen27b",        "baseline-struct-prompt-qwen27b-full"),
        # Partial-scramble localisation (P1-10)
        ("structured-v2-full",                  "probe-scrambled-vstruct-qwen27b"),
        ("structured-v2-full",                  "probe-scrambled-skeleton-qwen27b"),
        ("structured-v2-full",                  "probe-scrambled-directed-qwen27b"),
        # Qwen3.6 two-turn/direct controls
        ("qwen36-baseline-full-aligned",        "qwen36-baseline-struct-prompt-full"),
        ("qwen36-baseline-full-aligned",        "qwen36-baseline-two-turn-full"),
        ("qwen36-baseline-two-turn-full",       "qwen36-structured-full-aligned-stopfix"),
    ]

    results = []
    for a, b in PAIRS:
        if not (EXP / a / "results.json").exists() or \
           not (EXP / b / "results.json").exists():
            print(f"[SKIP] {a} vs {b} (results.json missing)")
            continue
        r = compare(a, b)
        results.append(r)
        print(_fmt(r))

    out = REPO / "analysis" / "significance.json"
    with open(out, "w") as f:
        json.dump(results, f, indent=2)
    print(f"[Wrote] {out}")


if __name__ == "__main__":
    main()
