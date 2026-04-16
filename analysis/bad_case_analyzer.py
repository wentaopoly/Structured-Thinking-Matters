"""Analyze 32 both-wrong cases to classify failure modes.

For each bad case:
1. Parse hypothesis to get (template, X, Y)
2. Extract model's CausalAnalysis JSON (skeleton, v_structures, directed, undirected)
3. Apply the *correct* semantic interpretation of the hypothesis
4. Classify failure:
   - CPDAG_WRONG: model's CPDAG doesn't match premises
   - SEMANTIC_ERROR: CPDAG correct, but model evaluated hypothesis with wrong semantics
   - LABEL_AMBIGUOUS: even correct interpretation doesn't resolve
"""
import json
import re
from datasets import load_dataset
from collections import defaultdict, Counter


# ───────── Hypothesis template parsing ─────────

HYPOTHESIS_PATTERNS = [
    # (template_name, regex, extracts_vars)
    ('has_collider',   r'collider.*?of\s+(\w+)\s+and\s+(\w+)',           True),
    ('has_collider',   r'common effect.*?of\s+(\w+)\s+and\s+(\w+)',      True),
    ('has_confounder', r'confounder.*?of\s+(\w+)\s+and\s+(\w+)',         True),
    ('has_confounder', r'common cause.*?of\s+(\w+)\s+and\s+(\w+)',       True),
    ('parent',         r'(\w+)\s+directly\s+causes?\s+(\w+)',            True),
    ('parent',         r'(\w+)\s+is\s+a\s+direct cause of\s+(\w+)',      True),
    ('child',          r'(\w+)\s+is\s+directly caused by\s+(\w+)',       True),
    ('non-parent ancestor', r'(\w+)\s+causes?\s+something.*?which.*?causes?\s+(\w+)', True),
    ('non-parent ancestor', r'(\w+)\s+is an indirect cause of\s+(\w+)', True),
    ('non-child descendant', r'(\w+)\s+is indirectly caused by\s+(\w+)', True),
    # "A is a cause for D, but not a direct one" → non-parent ancestor (A cause D)
    ('non-parent ancestor', r'(\w+)\s+is a cause for\s+(\w+),?\s+but not a direct one', True),
    # "A causes something else which causes B" already handled above
]


def parse_hypothesis(hypothesis):
    """Return (template, X, Y) or None."""
    for template, pattern, _ in HYPOTHESIS_PATTERNS:
        m = re.search(pattern, hypothesis, re.IGNORECASE)
        if m:
            return template, m.group(1), m.group(2)
    return None


# ───────── CPDAG graph operations ─────────

def parse_cpdag(analysis):
    """Build graph structures from CausalAnalysis dict."""
    variables = set(analysis.get('variables', []))
    directed = set()  # (src, tgt) tuples
    undirected = set()  # frozenset({u, v})
    for e in analysis.get('directed', []):
        if '->' in e:
            s, t = e.split('->')
            directed.add((s.strip(), t.strip()))
    for e in analysis.get('undirected', []):
        if '-' in e and '->' not in e:
            u, v = e.split('-')
            undirected.add(frozenset({u.strip(), v.strip()}))
    return variables, directed, undirected


def descendants(x, directed):
    """All descendants of x via directed path (excluding x itself)."""
    visited = set()
    stack = [x]
    while stack:
        node = stack.pop()
        for (s, t) in directed:
            if s == node and t not in visited:
                visited.add(t)
                stack.append(t)
    visited.discard(x)
    return visited


def ancestors(x, directed):
    """All ancestors of x via directed path."""
    visited = set()
    stack = [x]
    while stack:
        node = stack.pop()
        for (s, t) in directed:
            if t == node and s not in visited:
                visited.add(s)
                stack.append(s)
    visited.discard(x)
    return visited


# ───────── Hypothesis evaluation under correct semantics ─────────

def enumerate_mec_dags(variables, directed, undirected, max_dags=64):
    """Enumerate all DAG orientations of undirected edges that don't create
    new v-structures and remain acyclic. Returns list of directed edge sets."""
    from itertools import product
    undirected_list = [tuple(sorted(list(e))) for e in undirected]
    existing_directed = set(directed)

    def has_cycle(edges):
        # DFS cycle detection
        graph = defaultdict_local(edges)
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {v: WHITE for v in variables}
        def dfs(u):
            color[u] = GRAY
            for v in graph.get(u, []):
                if color[v] == GRAY: return True
                if color[v] == WHITE and dfs(v): return True
            color[u] = BLACK
            return False
        for v in variables:
            if color[v] == WHITE and dfs(v): return True
        return False

    def creates_new_vstructure(new_edges):
        """Check if combined graph has a v-structure that wasn't in original
        (induced by an undirected edge being oriented)."""
        all_edges = existing_directed | new_edges
        for z in variables:
            parents = [s for (s, t) in all_edges if t == z]
            if len(parents) < 2:
                continue
            for i in range(len(parents)):
                for j in range(i+1, len(parents)):
                    x, y = parents[i], parents[j]
                    # New v-structure at z: X→Z←Y, X and Y non-adjacent
                    adj = False
                    for e in all_edges:
                        if e == (x, y) or e == (y, x):
                            adj = True; break
                    if adj: continue
                    # Check also in undirected
                    for e in undirected:
                        if frozenset({x, y}) == e:
                            adj = True; break
                    if adj: continue
                    # This is a v-structure
                    # Must be orientations from undirected — check if both edges
                    # came from undirected (if so it's "new")
                    xz = (x, z) in new_edges
                    yz = (y, z) in new_edges
                    if xz or yz:  # at least one from new orientation
                        return True
        return False

    results = []
    count = 0
    for orient in product([0, 1], repeat=len(undirected_list)):
        if count >= max_dags:
            break
        new_edges = set()
        for k, (u, v) in enumerate(undirected_list):
            if orient[k] == 0:
                new_edges.add((u, v))
            else:
                new_edges.add((v, u))
        all_edges = existing_directed | new_edges
        if has_cycle(all_edges):
            continue
        if creates_new_vstructure(new_edges):
            continue
        results.append(all_edges)
        count += 1
    return results


def defaultdict_local(edges):
    d = {}
    for s, t in edges:
        d.setdefault(s, []).append(t)
    return d


def check_hypothesis_on_dag(template, X, Y, variables, directed):
    """Return True/False for hypothesis on a single DAG."""
    if template == 'has_collider':
        for z in variables - {X, Y}:
            if X in ancestors(z, directed) and Y in ancestors(z, directed):
                return True
        return False
    if template == 'has_confounder':
        for z in variables - {X, Y}:
            if z in ancestors(X, directed) and z in ancestors(Y, directed):
                return True
        return False
    if template == 'parent':
        return (X, Y) in directed
    if template == 'child':
        return (Y, X) in directed
    if template == 'non-parent ancestor':
        return X in ancestors(Y, directed) and (X, Y) not in directed
    if template == 'non-child descendant':
        return Y in ancestors(X, directed) and (Y, X) not in directed
    return None


def evaluate_correct(template, X, Y, analysis):
    """Return True/False for the hypothesis given CPDAG, using correct semantics.

    For CPDAGs with undirected edges, enumerates all DAGs in MEC and uses
    "deducible = holds in ALL DAGs of MEC".
    """
    variables, directed, undirected = parse_cpdag(analysis)

    if undirected:
        dags = enumerate_mec_dags(variables, directed, undirected)
        if not dags:
            return None  # No valid DAGs — shouldn't happen
        evals = [check_hypothesis_on_dag(template, X, Y, variables, d) for d in dags]
        if all(e is True for e in evals):
            return True   # Holds in all DAGs → deducible
        if all(e is False for e in evals):
            return False  # Holds in none → definitely not deducible
        return False  # Holds in some but not all → not deducible (Corr2Cause semantic)

    if template == 'has_collider':
        # ∃ Z ≠ X,Y such that X ∈ ancestors(Z) AND Y ∈ ancestors(Z)
        for z in variables - {X, Y}:
            if X in ancestors(z, directed) and Y in ancestors(z, directed):
                return True
        return False

    if template == 'has_confounder':
        # ∃ Z ≠ X,Y such that Z is ancestor of both
        for z in variables - {X, Y}:
            if z in ancestors(X, directed) and z in ancestors(Y, directed):
                return True
        return False

    if template == 'parent':
        # X → Y directly
        return (X, Y) in directed

    if template == 'child':
        # Y → X directly (X is child of Y)
        return (Y, X) in directed

    if template == 'non-parent ancestor':
        # X is ancestor of Y but not direct parent
        return X in ancestors(Y, directed) and (X, Y) not in directed

    if template == 'non-child descendant':
        # X is descendant of Y but not direct child
        return Y in ancestors(X, directed) and (Y, X) not in directed

    return None


# ───────── Main analysis ─────────

def analyze_bad_cases():
    ds = load_dataset('causal-nlp/corr2cause', split='test')
    bad_cases = json.load(open('analysis/bad_case_indices.json'))['both_wrong']

    v2 = json.load(open('experiments/structured-v2-full/results.json'))
    predictions = v2['predictions']

    results = []
    for i in bad_cases:
        ex = ds[i]
        hyp = ex['input'].split('Hypothesis:')[1].strip()
        parsed_hyp = parse_hypothesis(hyp)
        if not parsed_hyp:
            results.append({
                'idx': i, 'template': ex['template'],
                'hypothesis': hyp[:100],
                'failure_type': 'HYP_PARSE_FAILED',
            })
            continue

        template, X, Y = parsed_hyp
        label = ex['label']
        model_pred = predictions[i]

        kg = json.load(open(f'experiments/structured-v2-full/kg_generation/sample_{i}.json'))
        if not kg.get('valid') or not kg.get('parsed'):
            results.append({
                'idx': i, 'template': ex['template'],
                'failure_type': 'KG_INVALID',
            })
            continue

        correct_eval = evaluate_correct(template, X, Y, kg['parsed'])

        # Classify
        if correct_eval is None:
            ft = 'UNDIRECTED_MEC' if kg['parsed'].get('undirected') else 'UNKNOWN_TEMPLATE'
        elif correct_eval == bool(label):
            # With correct semantics, CPDAG gives the right answer
            # → Model got CPDAG right but used wrong evaluation
            ft = 'SEMANTIC_ERROR'
        else:
            # Even with correct semantics, CPDAG gives wrong answer
            # → CPDAG itself is wrong
            ft = 'CPDAG_WRONG'

        results.append({
            'idx': i,
            'template': ex['template'],
            'hypothesis_template': template,
            'vars': (X, Y),
            'label': label,
            'model_pred': model_pred,
            'correct_eval_from_cpdag': correct_eval,
            'failure_type': ft,
            'num_vars': ex['num_variables'],
        })

    # Print summary
    print("=" * 75)
    print(f"  Bad case failure analysis ({len(results)} cases)")
    print("=" * 75)

    ft_counts = Counter(r['failure_type'] for r in results)
    print(f"\nFailure mode distribution:")
    for ft, n in ft_counts.most_common():
        print(f"  {ft:25s}: {n:2d} ({100*n/len(results):.1f}%)")

    # Break down by template
    print(f"\nFailure mode by template:")
    by_tmpl = defaultdict(Counter)
    for r in results:
        by_tmpl[r.get('template', '?')][r['failure_type']] += 1
    for tmpl in sorted(by_tmpl):
        print(f"  {tmpl:30s}: {dict(by_tmpl[tmpl])}")

    # Show each case
    print(f"\nPer-case detail:")
    for r in results:
        if 'vars' in r:
            print(f"  sample_{r['idx']:4d} [{r['template']:25s}] "
                  f"vars={r['num_vars']} label={r['label']} pred={r['model_pred']} "
                  f"cpdag-eval={r['correct_eval_from_cpdag']} → {r['failure_type']}")
        else:
            print(f"  sample_{r['idx']:4d} → {r['failure_type']}")

    with open('analysis/failure_modes.json', 'w') as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved to analysis/failure_modes.json")


if __name__ == '__main__':
    analyze_bad_cases()
