"""2--6 个变量的严格 CPDAG 穷举 oracle。"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, product
from types import MappingProxyType
from typing import Mapping

from toolchoice_protocol import Result, canonical_analysis


Pair = tuple[str, str]
Arc = tuple[str, str]


@dataclass(frozen=True)
class PremiseContract:
    """外部 premise 解析器必须显式提供的骨架约束；本模块不猜测自然语言 premise。"""
    required_absent: tuple[frozenset[str], ...]
    required_present: tuple[frozenset[str], ...]


@dataclass(frozen=True)
class Query:
    kind: str
    source: str
    target: str


@dataclass(frozen=True)
class CPDAG:
    variables: tuple[str, ...]
    skeleton: frozenset[Pair]
    separating_sets: Mapping[Pair, frozenset[str]]
    colliders: frozenset[tuple[str, str, str]]
    directed: frozenset[Arc]
    undirected: frozenset[Pair]
    dags: tuple[frozenset[Arc], ...]


def canonical_graph(cpdag: CPDAG) -> tuple[tuple[str, ...], tuple[Pair, ...], tuple[tuple[Pair, tuple[str, ...]], ...], tuple[tuple[str, str, str], ...], tuple[Arc, ...], tuple[Pair, ...]]:
    """图相等性的唯一可审计表示，不依赖模型输出的列表顺序。"""
    separating = tuple(sorted((pair, tuple(sorted(values))) for pair, values in cpdag.separating_sets.items()))
    return (cpdag.variables, tuple(sorted(cpdag.skeleton)), separating, tuple(sorted(cpdag.colliders)), tuple(sorted(cpdag.directed)), tuple(sorted(cpdag.undirected)))


def _fail(code: str, message: str) -> Result[CPDAG]:
    return Result(False, code, message)


def _pair(first: str, second: str) -> Pair:
    return tuple(sorted((first, second)))


def _valid_variables(values: tuple[str, ...]) -> Result[tuple[str, ...]]:
    if not 2 <= len(values) <= 6 or len(set(values)) != len(values):
        return Result(False, "variables", "variables 必须是 2--6 个不重复变量")
    if any(any(token in value for token in "-|,>") for value in values):
        return Result(False, "variables", "变量名不得包含图编码分隔符")
    return Result(True, "ok", "", values)


def _parse_pair(text: str, variables: frozenset[str], anchor: str) -> Result[Pair]:
    pieces = text.split("-")
    if len(pieces) != 2 or any(piece not in variables for piece in pieces) or pieces[0] == pieces[1]:
        return Result(False, anchor, anchor + " 不是合法的 X-Y")
    return Result(True, "ok", "", _pair(pieces[0], pieces[1]))


def _parse_nonadjacent(entries: tuple[str, ...], variables: frozenset[str]) -> Result[Mapping[Pair, frozenset[str]]]:
    output: dict[Pair, frozenset[str]] = {}
    for text in entries:
        pieces = text.split("|")
        if len(pieces) != 2:
            return Result(False, "non_adjacent.format", "non_adjacent 必须为 X-Y|S")
        pair = _parse_pair(pieces[0], variables, "non_adjacent.pair")
        names = frozenset(filter(None, pieces[1].split(",")))
        if not pair.ok or not names <= variables or set(pair.value) & names or pair.value in output:
            return Result(False, "non_adjacent", "non_adjacent 存在非法 pair 或 separating set")
        output[pair.value] = names
    return Result(True, "ok", "", MappingProxyType(output))


def _parse_directed(entries: tuple[str, ...], variables: frozenset[str]) -> Result[frozenset[Arc]]:
    arcs: set[Arc] = set()
    for text in entries:
        pieces = text.split("->")
        if len(pieces) != 2 or any(piece not in variables for piece in pieces) or pieces[0] == pieces[1]:
            return Result(False, "directed.format", "directed 必须为合法 X->Y")
        if tuple(pieces) in arcs:
            return Result(False, "directed.duplicate", "directed 有重复边")
        arcs.add(tuple(pieces))
    return Result(True, "ok", "", frozenset(arcs))


def _parse_colliders(entries: tuple[str, ...], variables: frozenset[str]) -> Result[frozenset[tuple[str, str, str]]]:
    colliders: set[tuple[str, str, str]] = set()
    for text in entries:
        initial = text.split("->")
        parts = initial[:1] + initial[1].split("<-") if len(initial) == 2 else []
        if len(parts) != 3 or any(part not in variables for part in parts) or len(set(parts)) != 3:
            return Result(False, "v_structures.format", "v_structures 必须为 X->Z<-Y")
        collider = (min(parts[0], parts[2]), parts[1], max(parts[0], parts[2]))
        if collider in colliders:
            return Result(False, "v_structures.duplicate", "v_structures 有重复 collider")
        colliders.add(collider)
    return Result(True, "ok", "", frozenset(colliders))


def _all_pairs(variables: tuple[str, ...]) -> frozenset[Pair]:
    return frozenset(_pair(first, second) for first, second in combinations(variables, 2))


def _is_dag(arcs: frozenset[Arc], variables: tuple[str, ...]) -> bool:
    children = {name: set() for name in variables}
    for left, right in arcs:
        children[left].add(right)
    pending = set(variables)
    while pending:
        roots = {node for node in pending if not children[node] & pending}
        if not roots:
            return False
        pending -= roots
    return True


def _dag_colliders(arcs: frozenset[Arc], skeleton: frozenset[Pair]) -> frozenset[tuple[str, str, str]]:
    output: set[tuple[str, str, str]] = set()
    for left, middle in arcs:
        for right, target in arcs:
            if target == middle and left != right and _pair(left, right) not in skeleton:
                output.add((min(left, right), middle, max(left, right)))
    return frozenset(output)


def _expected_colliders(
    variables: tuple[str, ...], skeleton: frozenset[Pair], separating_sets: Mapping[Pair, frozenset[str]]
) -> frozenset[tuple[str, str, str]]:
    """按 PC 的 unshielded triple 规则重建必须声明的 v-structures。"""
    colliders: set[tuple[str, str, str]] = set()
    for left, right in combinations(variables, 2):
        endpoints = _pair(left, right)
        if endpoints in skeleton:
            continue
        for middle in set(variables) - {left, right}:
            if _pair(left, middle) in skeleton and _pair(middle, right) in skeleton and middle not in separating_sets[endpoints]:
                colliders.add((min(left, right), middle, max(left, right)))
    return frozenset(colliders)


def _equivalence_class(skeleton: frozenset[Pair], colliders: frozenset[tuple[str, str, str]],
                       variables: tuple[str, ...]) -> tuple[frozenset[Arc], ...]:
    candidates: list[frozenset[Arc]] = []
    for bits in product((0, 1), repeat=len(skeleton)):
        arcs = frozenset((edge if bit else (edge[1], edge[0])) for edge, bit in zip(sorted(skeleton), bits))
        if _is_dag(arcs, variables) and _dag_colliders(arcs, skeleton) == colliders:
            candidates.append(arcs)
    return tuple(candidates)


def _completed_edges(dags: tuple[frozenset[Arc], ...], skeleton: frozenset[Pair]) -> tuple[frozenset[Arc], frozenset[Pair]]:
    directed = frozenset(arc for edge in skeleton for arc in ((edge[0], edge[1]), (edge[1], edge[0])) if all(arc in dag for dag in dags))
    undirected = frozenset(edge for edge in skeleton if not any(arc in directed for arc in ((edge[0], edge[1]), (edge[1], edge[0]))))
    return directed, undirected


def _contract_ok(contract: PremiseContract | None, skeleton: frozenset[Pair], variables: frozenset[str]) -> bool:
    if contract is None:
        return True
    for pairs, required in ((contract.required_absent, False), (contract.required_present, True)):
        for value in pairs:
            if len(value) != 2 or not value <= variables or (_pair(*tuple(value)) in skeleton) != required:
                return False
    return True


def validate_cpdag(raw: Mapping[str, object], premise: PremiseContract | None = None) -> Result[CPDAG]:
    normalized = canonical_analysis(raw)
    if not normalized.ok:
        return _fail(normalized.code, normalized.message)
    variables = _valid_variables(normalized.value["variables"])
    if not variables.ok:
        return _fail(variables.code, variables.message)
    names = frozenset(variables.value)
    skeleton_items = [_parse_pair(value, names, "skeleton.format") for value in normalized.value["skeleton"]]
    if any(not item.ok for item in skeleton_items) or len({item.value for item in skeleton_items}) != len(skeleton_items):
        return _fail("skeleton", "skeleton 有非法或重复边")
    skeleton = frozenset(item.value for item in skeleton_items)
    nonadjacent = _parse_nonadjacent(normalized.value["non_adjacent"], names)
    if not nonadjacent.ok or skeleton | frozenset(nonadjacent.value) != _all_pairs(variables.value) or skeleton & frozenset(nonadjacent.value):
        return _fail("pair_partition", "skeleton 与 non_adjacent 必须完整且互斥地覆盖所有 pair")
    directed = _parse_directed(normalized.value["directed"], names)
    undirected_items = [_parse_pair(value, names, "undirected.format") for value in normalized.value["undirected"]]
    if not directed.ok or any(not item.ok for item in undirected_items):
        return _fail("edge_partition", "directed 或 undirected 格式非法")
    undirected = frozenset(item.value for item in undirected_items)
    if len(undirected) != len(undirected_items) or {_pair(*arc) for arc in directed.value} | undirected != skeleton or {_pair(*arc) for arc in directed.value} & undirected:
        return _fail("edge_partition", "directed 与 undirected 必须完整且互斥地覆盖 skeleton")
    colliders = _parse_colliders(normalized.value["v_structures"], names)
    if not colliders.ok:
        return _fail(colliders.code, colliders.message)
    expected_colliders = _expected_colliders(variables.value, skeleton, nonadjacent.value)
    if colliders.value != expected_colliders:
        return _fail("v_structures", "v_structures 必须精确列出 separating set 确定的全部 collider")
    dags = _equivalence_class(skeleton, colliders.value, variables.value)
    if not dags or not _is_dag(directed.value, variables.value) or not any(directed.value <= dag for dag in dags):
        return _fail("pdag_extension", "PDAG 没有一致的 DAG extension")
    expected_directed, expected_undirected = _completed_edges(dags, skeleton)
    if directed.value != expected_directed or undirected != expected_undirected:
        return _fail("completed_cpdag", "directed 必须 compelled，undirected 必须在等价类中可逆")
    if not _contract_ok(premise, skeleton, names):
        return _fail("premise_contract", "显式 premise contract 与图不相容")
    cpdag = CPDAG(variables.value, skeleton, nonadjacent.value, colliders.value, directed.value, undirected, dags)
    return Result(True, "ok", "", cpdag)


def _query_holds(dag: frozenset[Arc], query: Query) -> bool:
    if query.kind == "direct_edge":
        return (query.source, query.target) in dag
    if query.kind not in {"directed_path", "ancestor"}:
        raise ValueError("query.kind must be direct_edge, directed_path, or ancestor")
    pending, seen = [query.source], set()
    while pending:
        node = pending.pop()
        if node == query.target:
            return True
        if node not in seen:
            seen.add(node)
            pending.extend(target for source, target in dag if source == node)
    return False


def evaluate_query(cpdag: CPDAG, query: Query) -> Result[bool]:
    if query.source not in cpdag.variables or query.target not in cpdag.variables or query.source == query.target:
        return Result(False, "query.variables", "query 变量必须是不同的图变量")
    try:
        return Result(True, "ok", "", all(_query_holds(dag, query) for dag in cpdag.dags))
    except ValueError as error:
        return Result(False, "query.kind", str(error))
