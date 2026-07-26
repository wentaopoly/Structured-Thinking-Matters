"""Deterministic coordinate solver for frozen StepGame graph items."""
from __future__ import annotations

import argparse
import json
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


DIRECTION_VECTORS = {
    "left": (-1, 0), "right": (1, 0), "above": (0, 1), "below": (0, -1),
    "upper-left": (-1, 1), "upper-right": (1, 1),
    "lower-left": (-1, -1), "lower-right": (1, -1),
}
VALID_DIRECTIONS = frozenset(DIRECTION_VECTORS)


class GraphError(ValueError):
    """Raised when a purported spatial graph is not well-defined."""


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    direction: str
    evidence_sentence_id: int

    def __post_init__(self) -> None:
        if not self.source or not self.target or self.source == self.target:
            raise GraphError("边的端点必须是两个不同的非空实体")
        if self.direction not in VALID_DIRECTIONS:
            raise GraphError(f"非法方向: {self.direction}")
        if self.evidence_sentence_id < 1:
            raise GraphError("evidence_sentence_id 必须为正整数")


def _inverse(vector: tuple[int, int]) -> tuple[int, int]:
    return (-vector[0], -vector[1])


def _adjacency(edges: Iterable[Edge]) -> dict[str, tuple[tuple[str, tuple[int, int]], ...]]:
    adjacency: dict[str, list[tuple[str, tuple[int, int]]]] = {}
    for edge in edges:
        vector = DIRECTION_VECTORS[edge.direction]
        adjacency.setdefault(edge.target, []).append((edge.source, vector))
        adjacency.setdefault(edge.source, []).append((edge.target, _inverse(vector)))
    return {node: tuple(neighbors) for node, neighbors in adjacency.items()}


def _coordinates(edges: Iterable[Edge], start: str) -> dict[str, tuple[int, int]]:
    adjacency = _adjacency(edges)
    if start not in adjacency:
        raise GraphError(f"断开查询：实体 {start} 未出现")
    coordinates = {start: (0, 0)}
    pending = deque([start])
    while pending:
        node = pending.popleft()
        for neighbor, vector in adjacency[node]:
            point = (coordinates[node][0] + vector[0], coordinates[node][1] + vector[1])
            known = coordinates.get(neighbor)
            if known is None:
                coordinates[neighbor] = point
                pending.append(neighbor)
            elif known != point:
                raise GraphError(f"矛盾图：实体 {neighbor} 的坐标不一致")
    return coordinates


def _classify(vector: tuple[int, int]) -> str:
    x, y = vector
    if x == 0 and y == 0:
        return "overlap"
    return {(-1, 0): "left", (1, 0): "right", (0, 1): "above", (0, -1): "below",
            (-1, 1): "upper-left", (1, 1): "upper-right", (-1, -1): "lower-left",
            (1, -1): "lower-right"}[(0 if x == 0 else (1 if x > 0 else -1),
                                      0 if y == 0 else (1 if y > 0 else -1))]


def solve_edges(edges: Iterable[Edge], source: str, target: str) -> str:
    """Return the qualitative relation of ``source`` to ``target``."""
    if not source or not target:
        raise GraphError("查询实体不能为空")
    coordinates = _coordinates(tuple(edges), source)
    if target not in coordinates:
        raise GraphError(f"断开查询：{source} 与 {target} 不连通")
    source_point, target_point = coordinates[source], coordinates[target]
    return _classify((source_point[0] - target_point[0], source_point[1] - target_point[1]))


def verify_manifest(path: Path) -> dict[str, object]:
    """Verify every manifest answer with the local gold solver."""
    items = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise GraphError("manifest 根节点必须为列表")
    failures: list[dict[str, str]] = []
    for item in items:
        story = tuple(Edge(**edge) for edge in item["story"])
        question = item["question"]
        predicted = solve_edges(story, question["source"], question["target"])
        if predicted != item["answer"]:
            failures.append({"id": item["id"], "expected": item["answer"], "actual": predicted})
    return {"manifest": path.name, "total": len(items), "passed": len(items) - len(failures),
            "failed": len(failures), "failures": failures, "ok": not failures}


def main() -> None:
    parser = argparse.ArgumentParser(description="验证 StepGame manifest 的图求解器 gold 标签。")
    parser.add_argument("manifest", type=Path, help="待验证的 manifest JSON 文件路径")
    args = parser.parse_args()
    print(json.dumps(verify_manifest(args.manifest), ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
