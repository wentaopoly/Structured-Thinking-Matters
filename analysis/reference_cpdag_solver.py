"""Symbolic reference solver for Corr2Cause.

Parses the templated premise into independence statements, reconstructs the
reference CPDAG (skeleton + sepsets -> v-structures -> MEC via consistent-
extension enumeration), evaluates the hypothesis under the all-DAGs semantics,
and validates against the official labels.

Produces:
  - solver skyline agreement (the "just parse and run PC" reference point)
  - per-instance reference-CPDAG stats (undirected-edge count, MEC size)
    for gain-vs-ambiguity stratification (analysis/mec_stratification.json)

Usage: python analysis/reference_cpdag_solver.py <test.csv path>
"""
import csv
import itertools
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ---------------- parsing ----------------

def parse_premise(premise):
    m = re.search(r"closed system of (\d+) variables?, ([A-F, and]+?)\.", premise)
    vars_txt = m.group(2)
    variables = re.findall(r"\b([A-F])\b", vars_txt)
    ci = defaultdict(list)  # frozenset({x,y}) -> list of sepsets (frozensets)
    for x, y in re.findall(r"\b([A-F]) is independent of ([A-F])\b", premise):
        ci[frozenset((x, y))].append(frozenset())
    for x, y, s in re.findall(
            r"\b([A-F]) and ([A-F]) are independent given ([A-F, and]+?)\.", premise):
        sep = frozenset(re.findall(r"\b([A-F])\b", s))
        ci[frozenset((x, y))].append(sep)
    return variables, ci


HYP_PATTERNS = [
    ("parent", re.compile(r"\b([A-F]) directly causes ([A-F])\.")),
    ("ancestor_indirect", re.compile(r"\b([A-F]) causes something else which causes ([A-F])\.")),
    ("cause_not_direct", re.compile(r"\b([A-F]) is a cause for ([A-F]), but not a direct one\.")),
    ("collider", re.compile(r"collider \(i\.e\., common effect\) of ([A-F]) and ([A-F])\.")),
    ("confounder", re.compile(r"confounder \(i\.e\., common cause\) of ([A-F]) and ([A-F])\.")),
]


def parse_hypothesis(hyp):
    for kind, pat in HYP_PATTERNS:
        m = pat.search(hyp)
        if m:
            return kind, m.group(1), m.group(2)
    raise ValueError(f"unrecognized hypothesis: {hyp!r}")


# ---------------- graph machinery ----------------

def v_structures_of(edges_dir, adj):
    """Set of (a, c, b) with a->c<-b, a<b lexicographically, a,b non-adjacent."""
    parents = defaultdict(set)
    for (u, v) in edges_dir:
        parents[v].add(u)
    vs = set()
    for c, ps in parents.items():
        for a, b in itertools.combinations(sorted(ps), 2):
            if frozenset((a, b)) not in adj:
                vs.add((a, c, b))
    return vs


def is_acyclic(edges_dir, variables):
    children = defaultdict(set)
    for (u, v) in edges_dir:
        children[u].add(v)
    color = {}

    def dfs(u):
        color[u] = 1
        for w in children[u]:
            if color.get(w) == 1:
                return False
            if color.get(w, 0) == 0 and not dfs(w):
                return False
        color[u] = 2
        return True

    return all(color.get(v, 0) != 0 or dfs(v) for v in variables)


def build_instance(premise):
    variables, ci = parse_premise(premise)
    all_pairs = [frozenset(p) for p in itertools.combinations(variables, 2)]
    skeleton = [p for p in all_pairs if p not in ci]
    adj = set(skeleton)
    neighbors = defaultdict(set)
    for p in skeleton:
        x, y = tuple(p)
        neighbors[x].add(y)
        neighbors[y].add(x)
    # v-structures: non-adjacent x,y with common neighbor z, z in NO stated sepset
    vstructs = set()
    for p, seps in ci.items():
        x, y = tuple(sorted(p))
        for z in neighbors[x] & neighbors[y]:
            if all(z not in s for s in seps):
                vstructs.add((x, z, y))
    # forced orientations from v-structures
    forced = {}
    conflict = False
    for (a, c, b) in vstructs:
        for (u, v) in ((a, c), (b, c)):
            e = frozenset((u, v))
            if forced.get(e, (u, v)) != (u, v):
                conflict = True
            forced[e] = (u, v)
    free = [e for e in skeleton if e not in forced]
    return variables, adj, skeleton, vstructs, forced, free, conflict


def enumerate_mec(variables, adj, skeleton, vstructs, forced, free):
    """All DAGs with this skeleton and exactly these v-structures."""
    base = list(forced.values())
    dags = []
    for bits in itertools.product((0, 1), repeat=len(free)):
        edges = list(base)
        for e, bit in zip(free, bits):
            x, y = tuple(sorted(e))
            edges.append((x, y) if bit == 0 else (y, x))
        if not is_acyclic(edges, variables):
            continue
        if v_structures_of(edges, adj) != vstructs:
            continue
        dags.append(edges)
    return dags


def descendants_map(edges):
    children = defaultdict(set)
    for u, v in edges:
        children[u].add(v)
    memo = {}

    def desc(u):
        if u in memo:
            return memo[u]
        out = set()
        for w in children[u]:
            out.add(w)
            out |= desc(w)
        memo[u] = out
        return out

    return desc


def _paths_avoiding(edges, src, dst, avoid):
    children = defaultdict(set)
    for u, v in edges:
        children[u].add(v)
    seen, stack = set(), [src]
    while stack:
        u = stack.pop()
        for w in children[u]:
            if w == avoid:
                continue
            if w == dst:
                return True
            if w not in seen:
                seen.add(w)
                stack.append(w)
    return False


def eval_hypothesis(kind, a, b, dags, variables):
    """Generator-aligned semantics, validated at 1144/1162 label agreement with
    a premise-consistency certificate passing on all 1162 instances (the 18
    residual disagreements are certified label inconsistencies; see
    analysis/label_audit_and_stratification.py).

    - parent: edge a->b
    - ancestor_indirect / cause_not_direct (synonymous surface templates):
      exists intermediate m with a ~> m ~> b
    - collider: exists z with a ~> z avoiding b, and b ~> z avoiding a
    - confounder: exists z with z ~> a avoiding b, and z ~> b avoiding a
    Label semantics: hypothesis must hold in every DAG of the MEC.
    """
    def holds(edges):
        eset = set(edges)
        desc = descendants_map(edges)
        if kind == "parent":
            return (a, b) in eset
        if kind in ("ancestor_indirect", "cause_not_direct"):
            return any(m not in (a, b) and m in desc(a) and b in desc(m)
                       for m in variables)
        if kind == "collider":
            return any(_paths_avoiding(edges, a, z, b) and _paths_avoiding(edges, b, z, a)
                       for z in variables if z not in (a, b))
        if kind == "confounder":
            return any(_paths_avoiding(edges, z, a, b) and _paths_avoiding(edges, z, b, a)
                       for z in variables if z not in (a, b))
        raise ValueError(kind)

    return all(holds(d) for d in dags) if dags else False


# ---------------- main ----------------

def main(test_csv):
    rows = list(csv.DictReader(open(test_csv)))
    per_type = defaultdict(lambda: [0, 0])
    records = []
    mismatch_examples = defaultdict(list)
    for i, r in enumerate(rows):
        text = r["input"]
        premise = text.split("Hypothesis:")[0]
        hyp = text.split("Hypothesis:")[1]
        label = int(float(r["label"]))
        variables, adj, skeleton, vstructs, forced, free, conflict = build_instance(premise)
        dags = enumerate_mec(variables, adj, skeleton, vstructs, forced, free)
        kind, a, b = parse_hypothesis(hyp)
        pred = int(eval_hypothesis(kind, a, b, dags, variables))
        # CPDAG stats: an edge is undirected iff both orientations occur in MEC
        orient_sets = defaultdict(set)
        for d in dags:
            for (u, v) in d:
                orient_sets[frozenset((u, v))].add((u, v))
        n_undirected = sum(1 for e, os_ in orient_sets.items() if len(os_) == 2)
        records.append({
            "idx": i, "n_vars": len(variables), "n_edges": len(skeleton),
            "n_vstructs": len(vstructs), "n_undirected": n_undirected,
            "mec_size": len(dags), "hyp_type": kind,
            "label": label, "solver": pred, "vstruct_conflict": conflict,
        })
        per_type[kind][pred == label] += 1
        if pred != label and len(mismatch_examples[kind]) < 3:
            mismatch_examples[kind].append(i)

    total = len(records)
    agree = sum(1 for rec in records if rec["label"] == rec["solver"])
    print(f"solver-label agreement: {agree}/{total} = {100*agree/total:.2f}%")
    for kind, (bad, good) in sorted(per_type.items()):
        n = bad + good
        print(f"  {kind:20s} {good}/{n} = {100*good/n:.1f}%   mismatches e.g. {mismatch_examples[kind]}")
    empty = [rec["idx"] for rec in records if rec["mec_size"] == 0]
    if empty:
        print(f"  WARNING: {len(empty)} instances with empty MEC, e.g. {empty[:5]}")
    with open(os.path.join(ROOT, "analysis/reference_cpdag_stats.json"), "w") as f:
        json.dump(records, f)
    print("wrote analysis/reference_cpdag_stats.json")


if __name__ == "__main__":
    main(sys.argv[1])
