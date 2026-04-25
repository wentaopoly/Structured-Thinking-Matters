"""Generate Corr2Cause-style instances for arbitrary n.

Uses networkx d-separation oracle + causaldag CPDAG enumeration to
produce premises (corrs + conditional independencies) and hypotheses
(causal relation between every directed pair) with labels matching the
original Corr2Cause semantics: label=1 iff the causal property holds in
EVERY DAG of the Markov equivalence class (MEC).

Output: JSONL with rows
  {"premise": ..., "hypothesis": ..., "label": 0|1, "num_variables": n,
   "property": ..., "mec_id": ...}

The verbalization follows the official `data_verbalize.py` format so the
existing Corr2Cause loader / pipeline consumes it without changes.
"""

from __future__ import annotations

import argparse
import json
import random
from itertools import combinations, permutations
from pathlib import Path

import causaldag as cd
import networkx as nx


# ─────────────────────────── Helpers ──────────────────────────

def _node_name(i: int) -> str:
    """Map 1-based node ids to letters A, B, ..., Z, AA, AB, ..."""
    if i < 1:
        raise ValueError(i)
    out = ""
    n = i
    while n > 0:
        n -= 1
        out = chr(ord("A") + (n % 26)) + out
        n //= 26
    return out


def _list2text(items: list[str]) -> str:
    """A, B, C → 'A, B, and C'  (matches Corr2Cause data_verbalize)."""
    items = list(items)
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return f"{', '.join(items[:-1])}, and {items[-1]}"


def _sample_dag(n: int, edge_prob: float, rng: random.Random) -> cd.DAG:
    """Random DAG: random topological order, edges with probability `edge_prob`."""
    perm = list(range(1, n + 1))
    rng.shuffle(perm)
    arcs = set()
    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < edge_prob:
                arcs.add((perm[i], perm[j]))
    return cd.DAG(nodes=set(range(1, n + 1)), arcs=arcs)


def _to_nx(dag: cd.DAG) -> nx.DiGraph:
    g = nx.DiGraph()
    g.add_nodes_from(dag.nodes)
    g.add_edges_from(dag.arcs)
    return g


def _all_cis(dag: cd.DAG, max_cis_per_pair: int = 0) -> tuple[
        list[tuple[int, int]], list[tuple[int, int, list[int]]]]:
    """Return (correlations, conditional_independencies) for the DAG.

    correlations: pairs (X,Y) that are NOT marginally independent.
    cond_inds: list of (X, Y, conditioning_set) such that X ⊥ Y | Z holds.

    For larger n (>=10) enumerating ALL d-separation subsets explodes
    (e.g. n=11 has up to 28K CIs) and overflows the model context. The
    `max_cis_per_pair` parameter caps how many separators to record per
    pair, preferring shorter conditioning sets (smaller Z first). 0 means
    no cap (matches original Corr2Cause behaviour at n<=6).
    """
    g = _to_nx(dag)
    nodes = sorted(dag.nodes)
    corrs = []
    cond_inds = []
    for x, y in combinations(nodes, 2):
        is_marginal_indep = nx.is_d_separator(g, {x}, {y}, set())
        if not is_marginal_indep:
            corrs.append((x, y))
        # Enumerate conditioning subsets ordered by size (smallest first)
        others = [n for n in nodes if n != x and n != y]
        kept = 0
        for r in range(len(others) + 1):
            for z in combinations(others, r):
                if nx.is_d_separator(g, {x}, {y}, set(z)):
                    cond_inds.append((x, y, list(z)))
                    kept += 1
                    if max_cis_per_pair > 0 and kept >= max_cis_per_pair:
                        break
            if max_cis_per_pair > 0 and kept >= max_cis_per_pair:
                break
    return corrs, cond_inds


# ─────────────────── Causal property checks (across MEC) ──────────────

# Property templates copied/adapted from Corr2Cause `data_verbalize.py`.
# Each property has a pair-symmetric or pair-asymmetric variant; we use the
# canonical (i < j) ordering and reuse hypothesis text from the official set.

_PROPERTY_TEMPLATES = {
    "is_parent":          "{X} directly affects {Y}.",
    "is_child":           "{Y} directly affects {X}.",
    "is_ancestor":        "{X} causes {Y}.",
    "is_descendant":      "{Y} causes {X}.",
    "has_collider":       "There exists at least one collider (i.e., common effect) of {X} and {Y}.",
    "has_confounder":     "There exists at least one confounder (i.e., common cause) of {X} and {Y}.",
}


def _ancestors(g: nx.DiGraph, node: int) -> set[int]:
    return nx.ancestors(g, node)


def _descendants(g: nx.DiGraph, node: int) -> set[int]:
    return nx.descendants(g, node)


def _check_property(g: nx.DiGraph, x: int, y: int, prop: str) -> bool:
    if prop == "is_parent":
        return g.has_edge(x, y)
    if prop == "is_child":
        return g.has_edge(y, x)
    if prop == "is_ancestor":
        return y in _descendants(g, x)
    if prop == "is_descendant":
        return x in _descendants(g, y)
    if prop == "has_collider":
        # Any common child (collider) of x and y
        return bool(set(g.successors(x)) & set(g.successors(y)))
    if prop == "has_confounder":
        # Any common ancestor that is a parent of both via different paths
        return bool(_ancestors(g, x) & _ancestors(g, y))
    raise ValueError(prop)


def _check_property_in_mec(cpdag: cd.PDAG, x: int, y: int, prop: str) -> int:
    """Return label: 1 iff property holds in EVERY DAG of the equivalence class.

    Otherwise 0 (matches Corr2Cause's binary semantics: entailment vs not).
    """
    holds_in_all = True
    for dag in cpdag.all_dags():
        # `dag` is a frozenset of arcs; rebuild a nx graph
        g = nx.DiGraph()
        g.add_nodes_from(cpdag.nodes)
        g.add_edges_from(dag)
        if not _check_property(g, x, y, prop):
            holds_in_all = False
            break
    return 1 if holds_in_all else 0


# ─────────────────────────── Verbalizer ────────────────────────

def _verbalize(dag: cd.DAG,
               corrs: list[tuple[int, int]],
               cond_inds: list[tuple[int, int, list[int]]],
               n: int) -> str:
    name = _node_name
    var_list = _list2text([name(i) for i in range(1, n + 1)])
    corr_strs = [f"{name(a)} correlates with {name(b)}." for a, b in corrs]
    ci_strs = [
        (f"{name(a)} is independent of {name(b)}." if not z else
         f"{name(a)} and {name(b)} are independent given {_list2text([name(i) for i in z])}.")
        for a, b, z in cond_inds
    ]
    premise = (f"Suppose there is a closed system of {n} variables, {var_list}. "
               f"All the statistical relations among these {n} variables are as follows: ")
    if corr_strs:
        premise += " ".join(corr_strs)
        if ci_strs:
            premise += " However, "
    if ci_strs:
        premise += " ".join(ci_strs)
    return premise


def _build_instances(dag: cd.DAG, mec_id: int,
                      max_cis_per_pair: int = 0) -> list[dict]:
    n = len(dag.nodes)
    corrs, cond_inds = _all_cis(dag, max_cis_per_pair=max_cis_per_pair)
    premise = _verbalize(dag, corrs, cond_inds, n)

    cpdag = dag.cpdag()
    out = []
    nodes = sorted(dag.nodes)
    for x, y in permutations(nodes, 2):
        if y < x:
            continue  # canonical ordering, skip duplicates handled by template
        for prop, template in _PROPERTY_TEMPLATES.items():
            label = _check_property_in_mec(cpdag, x, y, prop)
            hyp = template.format(X=_node_name(x), Y=_node_name(y))
            out.append({
                "premise": premise,
                "hypothesis": hyp,
                "input": f"Premise: {premise}\nHypothesis: {hyp}",
                "label": label,
                "num_variables": n,
                "property": prop,
                "mec_id": mec_id,
                "x": x,
                "y": y,
            })
    return out


# ───────────────────────────── Main ───────────────────────────

def _from_graphml(path: str, subgraph_size: int = 0,
                   num_subgraphs: int = 1, seed: int = 0) -> list[cd.DAG]:
    """Load a DAG from a GraphML file (e.g. NovoGraphs Alzheimer / COVID-19).

    Variables are renumbered 1..k so that the surface form is A, B, C, ...
    (defeats name-based memorisation of the source DAG).
    """
    rng = random.Random(seed)
    g = nx.read_graphml(path)
    if not nx.is_directed_acyclic_graph(g):
        raise ValueError(f"{path} is not a DAG")
    nodes = list(g.nodes())
    name2id = {n: i + 1 for i, n in enumerate(nodes)}
    full_arcs = [(name2id[u], name2id[v]) for u, v in g.edges()]
    if subgraph_size <= 0 or subgraph_size >= len(nodes):
        return [cd.DAG(nodes=set(name2id.values()), arcs=set(full_arcs))]
    # Subgraph sampling for large graphs (e.g. covid19-large 63-node)
    g_un = nx.Graph()
    g_un.add_nodes_from(name2id.values())
    g_un.add_edges_from(full_arcs)
    out: list[cd.DAG] = []
    seen: set[tuple] = set()
    attempts = 0
    while len(out) < num_subgraphs and attempts < 50 * num_subgraphs:
        attempts += 1
        root = rng.choice(list(g_un.nodes))
        bfs = list(nx.bfs_tree(g_un, root).nodes())[:subgraph_size]
        if len(bfs) < subgraph_size:
            continue
        node_set = set(bfs)
        sub_arcs = [(u, v) for u, v in full_arcs if u in node_set and v in node_set]
        remap = {old: i + 1 for i, old in enumerate(sorted(node_set))}
        sub_arcs_remap = sorted([(remap[u], remap[v]) for u, v in sub_arcs])
        sig = tuple(sub_arcs_remap)
        if sig in seen:
            continue
        seen.add(sig)
        out.append(cd.DAG(nodes=set(range(1, subgraph_size + 1)),
                           arcs=set(sub_arcs_remap)))
    return out


def _from_bnlearn(name: str, subgraph_size: int = 0,
                  num_subgraphs: int = 1, seed: int = 0) -> list[cd.DAG]:
    """Load a real BN from bnlearn and return one or more DAGs.

    If subgraph_size>0, sample `num_subgraphs` connected subgraphs of that
    size from the parent DAG (useful for large networks like ALARM:37).
    Variable names are renumbered 1..k to avoid memorisation of network
    identity (we map back to letters in `_node_name`).
    """
    import bnlearn
    rng = random.Random(seed)
    bn = bnlearn.import_DAG(name, verbose=0)
    parent_edges = list(bn["model"].edges())
    parent_nodes = list(bn["model"].nodes())
    # Map original names to integer ids 1..k (renaming defeats name memorisation)
    name2id_full = {n: i + 1 for i, n in enumerate(parent_nodes)}
    full_arcs = [(name2id_full[u], name2id_full[v]) for u, v in parent_edges]
    if subgraph_size <= 0 or subgraph_size >= len(parent_nodes):
        return [cd.DAG(nodes=set(name2id_full.values()), arcs=set(full_arcs))]
    # Sample connected subgraphs (BFS from random root, take first k nodes)
    g = nx.Graph()
    g.add_nodes_from(name2id_full.values())
    g.add_edges_from(full_arcs)
    out: list[cd.DAG] = []
    seen_signatures: set[tuple] = set()
    attempts = 0
    while len(out) < num_subgraphs and attempts < 50 * num_subgraphs:
        attempts += 1
        root = rng.choice(list(g.nodes))
        bfs = list(nx.bfs_tree(g, root).nodes())[:subgraph_size]
        if len(bfs) < subgraph_size:
            continue
        node_set = set(bfs)
        sub_arcs = [(u, v) for u, v in full_arcs if u in node_set and v in node_set]
        # Renumber subgraph nodes 1..k
        remap = {old: i + 1 for i, old in enumerate(sorted(node_set))}
        sub_arcs_remap = sorted([(remap[u], remap[v]) for u, v in sub_arcs])
        sig = tuple(sub_arcs_remap)
        if sig in seen_signatures:
            continue
        seen_signatures.add(sig)
        out.append(cd.DAG(nodes=set(range(1, subgraph_size + 1)), arcs=set(sub_arcs_remap)))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["random", "bnlearn", "graphml"], default="random")
    ap.add_argument("--graphml-path", type=str, default="",
                    help="graphml mode: path to a .graphml DAG file")
    ap.add_argument("--n", type=int, default=0,
                    help="Random mode: number of nodes per DAG")
    ap.add_argument("--num-graphs", type=int, default=200,
                    help="Number of unique CPDAGs to sample (random mode)")
    ap.add_argument("--edge-prob", type=float, default=0.35)
    ap.add_argument("--bn-name", type=str, default="asia",
                    help="bnlearn DAG name: asia | sachs | alarm | ...")
    ap.add_argument("--bn-subgraph-size", type=int, default=0,
                    help="bnlearn mode: if >0, sample connected subgraphs of this size")
    ap.add_argument("--bn-num-subgraphs", type=int, default=1)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=str, required=True)
    ap.add_argument("--max-attempts", type=int, default=0,
                    help="Max DAG samples before giving up; 0 = 20 * num_graphs")
    ap.add_argument("--max-cis-per-pair", type=int, default=0,
                    help="Cap CIs per (X,Y) pair to keep premise short for "
                         "larger n. 0 = no cap (matches Corr2Cause n<=6 behaviour). "
                         "For n>=10, set to e.g. 4 to avoid 16K-token premises.")
    args = ap.parse_args()

    instances: list[dict] = []

    if args.mode == "graphml":
        if not args.graphml_path:
            raise SystemExit("--graphml-path required for graphml mode")
        dags = _from_graphml(args.graphml_path, args.bn_subgraph_size,
                              args.bn_num_subgraphs, args.seed)
        print(f"[gen] loaded {len(dags)} DAG(s) from graphml:{args.graphml_path} "
              f"(subgraph_size={args.bn_subgraph_size})")
        for mec_id, dag in enumerate(dags):
            instances.extend(_build_instances(dag, mec_id, max_cis_per_pair=args.max_cis_per_pair))
            if (mec_id + 1) % 5 == 0:
                print(f"[gen] processed {mec_id+1}/{len(dags)} DAGs — "
                      f"{len(instances)} instances")
    elif args.mode == "bnlearn":
        dags = _from_bnlearn(args.bn_name, args.bn_subgraph_size,
                              args.bn_num_subgraphs, args.seed)
        print(f"[gen] loaded {len(dags)} DAG(s) from bnlearn:{args.bn_name} "
              f"(subgraph_size={args.bn_subgraph_size})")
        for mec_id, dag in enumerate(dags):
            instances.extend(_build_instances(dag, mec_id, max_cis_per_pair=args.max_cis_per_pair))
            if (mec_id + 1) % 5 == 0:
                print(f"[gen] processed {mec_id+1}/{len(dags)} DAGs — "
                      f"{len(instances)} instances")
    else:
        if args.n <= 0:
            raise SystemExit("--n required for random mode")
        rng = random.Random(args.seed)
        seen_cpdags: set[str] = set()
        max_attempts = args.max_attempts or 20 * args.num_graphs
        attempts = 0
        while len(seen_cpdags) < args.num_graphs and attempts < max_attempts:
            attempts += 1
            dag = _sample_dag(args.n, args.edge_prob, rng)
            cpdag = dag.cpdag()
            sig = json.dumps([sorted(cpdag.arcs), sorted(map(sorted, cpdag.edges))])
            if sig in seen_cpdags:
                continue
            seen_cpdags.add(sig)
            mec_id = len(seen_cpdags) - 1
            instances.extend(_build_instances(dag, mec_id, max_cis_per_pair=args.max_cis_per_pair))
            if mec_id % 25 == 0:
                print(f"[gen] sampled {mec_id+1}/{args.num_graphs} unique CPDAGs "
                      f"({attempts} attempts) — {len(instances)} instances so far")

    # Stratified write: also save a balanced subset
    with open(args.out, "w") as f:
        for row in instances:
            f.write(json.dumps(row) + "\n")
    print(f"[gen] wrote {len(instances)} instances to {args.out}")
    pos = sum(1 for r in instances if r["label"] == 1)
    print(f"[gen] label balance: {pos} positive / {len(instances) - pos} negative "
          f"({pos/len(instances):.1%} positive)")
    by_n = {}
    for r in instances:
        by_n.setdefault(r["num_variables"], 0)
        by_n[r["num_variables"]] += 1
    print(f"[gen] by num_variables: {by_n}")


if __name__ == "__main__":
    main()
