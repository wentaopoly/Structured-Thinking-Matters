"""Label audit + gain-vs-ambiguity stratification.

1. For every instance, verify the premise is *exactly* the set of conditional
   independence statements entailed (via d-separation) by the reconstructed
   MEC. A verified instance whose official label disagrees with the solver is
   a provable label inconsistency (for parent-type, unconditionally; for other
   types, modulo the generator's relation semantics).
2. Overlap analysis: on solver-label disagreements, how often does each
   model's prediction side with the solver rather than the official label?
3. Stratify the structured-vs-baseline gain by reference-CPDAG ambiguity
   (number of undirected edges / MEC size).

Usage: python analysis/label_audit_and_stratification.py <test.csv>
"""
import csv
import itertools
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reference_cpdag_solver as S

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def paths_avoiding(edges, src, dst, avoid):
    ch = defaultdict(set)
    for u, v in edges:
        ch[u].add(v)
    seen, stack = set(), [src]
    while stack:
        u = stack.pop()
        for w in ch[u]:
            if w == avoid:
                continue
            if w == dst:
                return True
            if w not in seen:
                seen.add(w)
                stack.append(w)
    return False


def eval_final(kind, a, b, variables, dags):
    """Generator-aligned hypothesis semantics (validated at 98.45% agreement)."""
    def holds(edges):
        eset = set(edges)
        desc = S.descendants_map(edges)

        def indirect(x, y):
            return any(m not in (x, y) and m in desc(x) and y in desc(m)
                       for m in variables)
        if kind == "parent":
            return (a, b) in eset
        if kind in ("ancestor_indirect", "cause_not_direct"):
            return indirect(a, b)
        if kind == "collider":
            return any(paths_avoiding(edges, a, z, b) and paths_avoiding(edges, b, z, a)
                       for z in variables if z not in (a, b))
        if kind == "confounder":
            return any(paths_avoiding(edges, z, a, b) and paths_avoiding(edges, z, b, a)
                       for z in variables if z not in (a, b))
        raise ValueError(kind)

    return int(bool(dags) and all(holds(d) for d in dags))


def d_separated(edges, x, y, s, variables):
    """Exact d-separation on a small DAG by simple-path enumeration."""
    nbr = defaultdict(set)
    dirset = set(edges)
    for u, v in edges:
        nbr[u].add(v)
        nbr[v].add(u)
    desc = S.descendants_map(edges)

    def active(path):
        for i in range(1, len(path) - 1):
            a, m, b = path[i - 1], path[i], path[i + 1]
            is_collider = (a, m) in dirset and (b, m) in dirset
            if is_collider:
                if m not in s and not (desc(m) & s):
                    return False
            else:
                if m in s:
                    return False
        return True

    stack = [(x, [x])]
    while stack:
        u, path = stack.pop()
        for w in nbr[u]:
            if w in path:
                continue
            if w == y:
                if active(path + [w]):
                    return False
            else:
                stack.append((u_w := w, path + [w]))
    return True


def entailed_ci(edges, variables):
    """All (pair, sepset) CI statements entailed by the DAG."""
    out = defaultdict(set)
    for x, y in itertools.combinations(variables, 2):
        rest = [v for v in variables if v not in (x, y)]
        for r in range(len(rest) + 1):
            for s in itertools.combinations(rest, r):
                if d_separated(edges, x, y, frozenset(s), variables):
                    out[frozenset((x, y))].add(frozenset(s))
    return out


def main(test_csv):
    rows = list(csv.DictReader(open(test_csv)))
    solver_preds, records = [], []
    disagreements = []
    for i, r in enumerate(rows):
        text = r["input"]
        premise, hyp = text.split("Hypothesis:")
        label = int(float(r["label"]))
        variables, ci = S.parse_premise(premise)
        (variables, adj, skeleton, vstructs, forced, free,
         conflict) = S.build_instance(premise)
        dags = S.enumerate_mec(variables, adj, skeleton, vstructs, forced, free)
        kind, a, b = S.parse_hypothesis(hyp)
        pred = eval_final(kind, a, b, variables, dags)
        solver_preds.append(pred)
        orient = defaultdict(set)
        for d in dags:
            for (u, v) in d:
                orient[frozenset((u, v))].add((u, v))
        n_und = sum(1 for os_ in orient.values() if len(os_) == 2)
        rec = {"idx": i, "n_vars": len(variables), "n_edges": len(skeleton),
               "n_undirected": n_und, "mec_size": len(dags),
               "hyp_type": kind, "label": label, "solver": pred}
        records.append(rec)
        if pred != label:
            stated = {p: set(ss) for p, ss in ci.items()}
            entailed = {p: ss for p, ss in entailed_ci(dags[0], variables).items() if ss}
            rec["premise_exactly_matches_mec"] = (stated == entailed)
            disagreements.append(rec)

    n = len(rows)
    agree = sum(1 for rec in records if rec["label"] == rec["solver"])
    print(f"solver-label agreement: {agree}/{n} = {100*agree/n:.2f}%")
    certified = [d for d in disagreements if d["premise_exactly_matches_mec"]]
    print(f"disagreements: {len(disagreements)}; premise-consistency certificate "
          f"passed on {len(certified)} of them")
    for d in disagreements:
        print(f"  idx {d['idx']:4d} type={d['hyp_type']:18s} label={d['label']} "
              f"solver={d['solver']} certified={d['premise_exactly_matches_mec']}")

    # ---- model overlap on disagreement instances ----
    def load(path):
        d = json.load(open(os.path.join(ROOT, path)))
        return d["predictions"]

    models = {
        "structured_27b": "experiments/structured-v2-full/results.json",
        "baseline_27b": "experiments/baseline-enhanced-full/results.json",
        "structured_gpt54mini": "experiments/gpt54mini-structured-full-v3/results.json",
        "baseline_gpt54mini": "experiments/gpt54mini-baseline-enhanced-20260417-0621/results.json",
    }
    dis_idx = [d["idx"] for d in disagreements]
    print("\nOn the", len(dis_idx), "disagreement instances, model prediction sides with:")
    overlap = {}
    for name, path in models.items():
        try:
            p = load(path)
        except FileNotFoundError:
            continue
        with_solver = sum(1 for i in dis_idx if p[i] == solver_preds[i])
        overlap[name] = with_solver
        print(f"  {name:22s} solver {with_solver:2d} / label {len(dis_idx)-with_solver:2d}")

    # accuracy against official vs solver-corrected labels
    labels = [rec["label"] for rec in records]
    corrected = [rec["solver"] for rec in records]  # solver as corrected label
    print("\naccuracy official -> solver-corrected:")
    acc_shift = {}
    for name, path in models.items():
        try:
            p = load(path)
        except FileNotFoundError:
            continue
        a1 = sum(1 for x, y in zip(p, labels) if x == y) / n
        a2 = sum(1 for x, y in zip(p, corrected) if x == y) / n
        acc_shift[name] = (round(100 * a1, 2), round(100 * a2, 2))
        print(f"  {name:22s} {100*a1:.2f} -> {100*a2:.2f}")

    # ---- gain vs ambiguity stratification (official labels) ----
    ps = load(models["structured_27b"])
    pb = load(models["baseline_27b"])
    print("\ngain stratified by reference-CPDAG ambiguity (n undirected edges):")
    bins = [(0, 0), (1, 1), (2, 3), (4, 99)]
    strat = []
    for lo, hi in bins:
        sel = [i for i, rec in enumerate(records) if lo <= rec["n_undirected"] <= hi]
        if not sel:
            continue
        acc_s = sum(1 for i in sel if ps[i] == labels[i]) / len(sel)
        acc_b = sum(1 for i in sel if pb[i] == labels[i]) / len(sel)
        pos = sum(1 for i in sel if labels[i] == 1)
        row = {"undirected_bin": f"{lo}-{hi}", "n": len(sel), "positives": pos,
               "acc_baseline": round(100 * acc_b, 2), "acc_structured": round(100 * acc_s, 2),
               "delta_acc": round(100 * (acc_s - acc_b), 2)}
        strat.append(row)
        print(f"  undirected {lo}-{hi:2d}: n={len(sel):4d} (pos {pos:3d})  "
              f"base {row['acc_baseline']:5.2f}  struct {row['acc_structured']:5.2f}  "
              f"Δ {row['delta_acc']:+5.2f}")

    json.dump({
        "solver_label_agreement": agree / n,
        "disagreements": disagreements,
        "model_sides_with_solver": overlap,
        "accuracy_official_vs_corrected": acc_shift,
        "gain_by_ambiguity": strat,
        "records": records,
    }, open(os.path.join(ROOT, "analysis/label_audit_results.json"), "w"), indent=1)
    print("\nwrote analysis/label_audit_results.json")


if __name__ == "__main__":
    main(sys.argv[1])
