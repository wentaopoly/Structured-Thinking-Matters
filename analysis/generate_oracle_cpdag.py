"""Generate oracle CPDAG summaries (one per Corr2Cause test instance) in the
CausalAnalysis schema, for the E5 oracle-CPDAG upper-bound experiment.

The reconstructed reference CPDAG comes from analysis/reference_cpdag_solver.py:
skeleton + separating sets -> v-structures -> MEC enumeration. An edge is
DIRECTED in the CPDAG iff every DAG in the MEC orients it the same way;
otherwise it is UNDIRECTED (genuine equivalence-class ambiguity).

Output: analysis/oracle_cpdag_id.json — a list aligned to test.csv row order,
each element a dict with the CausalAnalysis fields
(variables, skeleton, non_adjacent, v_structures, directed, undirected).

Usage: python analysis/generate_oracle_cpdag.py <test.csv> [out.json]
"""
import csv
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reference_cpdag_solver as S


def oracle_for(premise: str) -> dict:
    variables, ci = S.parse_premise(premise)
    variables, adj, skeleton, vstructs, forced, free, conflict = S.build_instance(premise)
    dags = S.enumerate_mec(variables, adj, skeleton, vstructs, forced, free)

    orient = defaultdict(set)
    for d in dags:
        for (u, v) in d:
            orient[frozenset((u, v))].add((u, v))

    directed, undirected, skel = [], [], []
    for e in skeleton:
        a, b = tuple(sorted(e))
        skel.append(f"{a}-{b}")
        os_ = orient.get(e, set())
        if len(os_) == 1:
            u, v = next(iter(os_))
            directed.append(f"{u}->{v}")
        else:
            undirected.append(f"{a}-{b}")

    non_adjacent = []
    for p, seps in ci.items():
        a, b = tuple(sorted(p))
        # smallest separating set, deterministic
        sep = sorted(min(seps, key=lambda s: (len(s), sorted(s)))) if seps else []
        non_adjacent.append(f"{a}-{b}|{''.join(sep)}" if sep else f"{a}-{b}")

    v_structures = [f"{a}->{c}<-{b}" for (a, c, b) in sorted(vstructs)]

    return {
        "variables": sorted(variables),
        "skeleton": sorted(skel),
        "non_adjacent": sorted(non_adjacent),
        "v_structures": sorted(v_structures),
        "directed": sorted(directed),
        "undirected": sorted(undirected),
    }


def main():
    test_csv = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "oracle_cpdag_id.json")
    rows = list(csv.DictReader(open(test_csv)))
    oracle = []
    empty_mec = 0
    for r in rows:
        premise = r["input"].split("Hypothesis:")[0]
        o = oracle_for(premise)
        oracle.append(o)
        if not o["skeleton"] and not o["directed"] and not o["undirected"]:
            empty_mec += 1
    json.dump(oracle, open(out, "w"))
    print(f"wrote {len(oracle)} oracle CPDAGs -> {out}")
    print(f"  (empty-graph instances: {empty_mec})")
    # spot check
    for i in (0, 321, 700):
        if i < len(oracle):
            print(f"  idx {i}: {json.dumps(oracle[i])[:180]}")


if __name__ == "__main__":
    main()
