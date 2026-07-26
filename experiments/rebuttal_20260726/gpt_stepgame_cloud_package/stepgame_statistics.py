"""Fixed-denominator statistics for durable StepGame campaign records."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path

from stepgame_freeze import FreezeError, verify_freeze
from stepgame_protocol import ProtocolFormatError, SPATIAL_ONTOLOGY, canonical_edge


class StatisticsError(ValueError):
    """Results cannot support the frozen fixed-denominator analysis."""


ARMS = ("Direct1", "Prose2", "StructuredLLM", "StructuredSolver", "GoldGraphLLM", "GoldSolver")
LIVE_MODELS = ("gpt-5.6-terra", "gpt-5.6-luna")
FROZEN_LADDER = (256, 128, 64)
DEFAULT_MANIFEST_PATH = Path(__file__).with_name("data") / "manifests" / "stepgame_test.json"
DEFAULT_FREEZE_PATH = Path(__file__).with_name("data") / "manifests" / "stepgame_freeze.json"
GRAPH_ARMS = frozenset({"Prose2", "StructuredLLM", "StructuredSolver", "GoldSolver"})
CONFIRMATORY_PAIRS = (("StructuredLLM", "Prose2"), ("StructuredSolver", "Direct1"))
SUPPORTING_PAIRS = (("StructuredSolver", "StructuredLLM"), ("GoldSolver", "StructuredSolver"))
DESCRIPTIVE_PAIRS = (("GoldGraphLLM", "StructuredLLM"),)
REQUIRED_FIELDS = frozenset({"item_id", "model", "arm", "answer", "expected", "label", "hop", "correct", "coverage", "status"})
RUN_IDENTITY_FIELDS = frozenset({
    "manifest_sha256", "freeze_sha256", "qualification_sha256", "models", "protocol_sha256",
    "campaign_sha256", "endpoint_snapshot", "concurrency",
})


def _records(rows: Sequence[object]) -> tuple[dict[str, object], ...]:
    values: list[dict[str, object]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            raise StatisticsError("stage=statistics: every record must be object")
        value = dict(row)
        missing = REQUIRED_FIELDS - set(value)
        if missing:
            raise StatisticsError(f"stage=statistics: missing fields {sorted(missing)}")
        if value["arm"] not in ARMS or value["expected"] not in SPATIAL_ONTOLOGY or value["label"] not in SPATIAL_ONTOLOGY:
            raise StatisticsError("stage=statistics: arm or label is invalid")
        if value["label"] != value["expected"] or type(value["hop"]) is not int or value["hop"] not in {4, 6, 8, 10}:
            raise StatisticsError("stage=statistics: label or hop is invalid")
        if not isinstance(value["item_id"], str) or not value["item_id"] or not isinstance(value["model"], str) or not value["model"]:
            raise StatisticsError("stage=statistics: item_id 或 model 非法")
        answer = value["answer"]
        if answer is not None and answer not in SPATIAL_ONTOLOGY:
            raise StatisticsError("stage=statistics: answer 不在闭集 ontology")
        if type(value["correct"]) is not bool or type(value["coverage"]) is not bool:
            raise StatisticsError("stage=statistics: correct/coverage 必须为 boolean")
        expected_correct = answer == value["expected"] if answer is not None else False
        if value["coverage"] != (answer is not None) or value["correct"] != expected_correct:
            raise StatisticsError("stage=statistics: answer/correct/coverage 不一致")
        if value["status"] not in {"complete", "protocol_failure"}:
            raise StatisticsError("stage=statistics: status 非法")
        if (value["status"] == "complete") != (answer is not None):
            raise StatisticsError("stage=statistics: status 与 answer 不一致")
        values.append(value)
    keys = tuple((row["item_id"], row["model"], row["arm"]) for row in values)
    if len(set(keys)) != len(keys):
        raise StatisticsError("stage=statistics: duplicate paired record")
    if not values:
        raise StatisticsError("stage=statistics: records cannot be empty")
    return tuple(values)


def _metric(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    n = len(rows)
    accuracy = sum(bool(row["correct"]) for row in rows) / n if n else 0.0
    coverage = sum(bool(row["coverage"]) for row in rows) / n if n else 0.0
    f1s: list[float] = []
    for label in sorted(SPATIAL_ONTOLOGY):
        tp = sum(row["answer"] == label and row["expected"] == label for row in rows)
        fp = sum(row["answer"] == label and row["expected"] != label for row in rows)
        fn = sum(row["answer"] != label and row["expected"] == label for row in rows)
        f1s.append(2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0)
    return {"n": n, "accuracy": accuracy, "coverage": coverage, "macro_f1": sum(f1s) / len(f1s)}


def _item_map(rows: Sequence[Mapping[str, object]]) -> dict[str, Mapping[str, object]]:
    return {str(row["item_id"]): row for row in rows}


def _validate_model(rows: Sequence[Mapping[str, object]], expected_n: int) -> dict[str, list[Mapping[str, object]]]:
    arms = {arm: [row for row in rows if row["arm"] == arm] for arm in ARMS}
    if any(len(arm_rows) != expected_n for arm_rows in arms.values()):
        raise StatisticsError("stage=statistics: 每个 arm 的数量必须等于 fixed denominator")
    reference = _item_map(arms[ARMS[0]])
    for arm in ARMS[1:]:
        compared = _item_map(arms[arm])
        if set(compared) != set(reference):
            raise StatisticsError("stage=statistics: item_id 集合不一致")
        for item_id, row in compared.items():
            base = reference[item_id]
            if any(row[field] != base[field] for field in ("expected", "label", "hop")):
                raise StatisticsError("stage=statistics: expected label 或 hop 不一致")
    return arms


def _mcnemar(one: Sequence[Mapping[str, object]], two: Sequence[Mapping[str, object]]) -> dict[str, object]:
    first, second = _item_map(one), _item_map(two)
    b = sum(bool(first[key]["correct"]) and not bool(second[key]["correct"]) for key in first)
    c = sum(not bool(first[key]["correct"]) and bool(second[key]["correct"]) for key in first)
    discordant = b + c
    probability = 1.0 if not discordant else min(1.0, 2 * sum(math.comb(discordant, value) for value in range(min(b, c) + 1)) / 2 ** discordant)
    return {"n": len(first), "first_only": b, "second_only": c, "exact_mcnemar_p": probability}


def _bootstrap(one: Sequence[Mapping[str, object]], two: Sequence[Mapping[str, object]], draws: int) -> list[float]:
    first, second = _item_map(one), _item_map(two)
    changes = [int(bool(first[item_id]["correct"])) - int(bool(second[item_id]["correct"])) for item_id in sorted(first)]
    generator = random.Random(20260726)
    samples = sorted(sum(changes[generator.randrange(len(changes))] for _ in changes) / len(changes) for _ in range(draws))
    return [samples[int((draws - 1) * 0.0125)], samples[int((draws - 1) * 0.9875)]]


def _comparison(one: Sequence[Mapping[str, object]], two: Sequence[Mapping[str, object]], draws: int) -> dict[str, object]:
    first = _metric(one)["accuracy"]
    second = _metric(two)["accuracy"]
    return {**_mcnemar(one, two), "observed_accuracy_delta": first - second, "bootstrap_97_5_ci": _bootstrap(one, two, draws)}


def _edge_set(value: object, field: str) -> set[tuple[tuple[str, object], ...]]:
    if not isinstance(value, list) or not value:
        raise StatisticsError(f"stage=statistics: {field} 非法")
    try:
        canonical = tuple(canonical_edge(edge) for edge in value)
        keys = tuple((edge["source"], edge["target"], edge["direction"], edge["evidence_sentence_id"]) for edge in canonical)
    except (ProtocolFormatError, TypeError, ValueError) as error:
        raise StatisticsError(f"stage=statistics: {field} edge 非法") from error
    if len(set(keys)) != len(keys):
        raise StatisticsError(f"stage=statistics: {field} edges 必须 unique")
    return {tuple(sorted(edge.items())) for edge in canonical}


def _graph_metrics(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    exact_all = graph_count = exact_present = tp = predicted = expected = 0
    for row in rows:
        if "gold_edges" not in row:
            raise StatisticsError("stage=statistics: graph arm 缺少 gold_edges")
        gold = _edge_set(row["gold_edges"], "gold_edges")
        graph = row.get("graph")
        if graph is None:
            if row["status"] == "complete":
                raise StatisticsError("stage=statistics: complete graph arm 缺少 graph")
            continue
        if not isinstance(graph, Mapping):
            raise StatisticsError("stage=statistics: graph 非法")
        actual = _edge_set(graph.get("edges"), "graph.edges")
        graph_count += 1; exact_all += actual == gold; exact_present += actual == gold
        tp += len(actual & gold); predicted += len(actual); expected += len(gold)
    precision = tp / predicted if predicted else 0.0
    recall = tp / expected if expected else 0.0
    conditional = exact_present / graph_count if graph_count else 0.0
    return {"graph_coverage": graph_count / len(rows), "exact_graph_match_all": exact_all / len(rows),
            "conditional_exact_graph_match": conditional, "conditional_edge_precision": precision,
            "conditional_edge_recall": recall, "conditional_edge_f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0}


def _arm_metrics(arms: Mapping[str, Sequence[Mapping[str, object]]]) -> dict[str, dict[str, object]]:
    return {arm: {**_metric(rows), **(_graph_metrics(rows) if arm in GRAPH_ARMS else {})} for arm, rows in arms.items()}


def _slices(arms: Mapping[str, Sequence[Mapping[str, object]]], field: str) -> dict[str, dict[str, dict[str, object]]]:
    values = sorted({str(row[field]) for rows in arms.values() for row in rows})
    return {value: {arm: _metric([row for row in rows if str(row[field]) == value]) for arm, rows in arms.items()} for value in values}


def _model_report(rows: Sequence[Mapping[str, object]], expected_n: int, draws: int) -> dict[str, object]:
    arms = _validate_model(rows, expected_n)
    comparisons = {f"{first}-{second}": _comparison(arms[first], arms[second], draws) for first, second in CONFIRMATORY_PAIRS + SUPPORTING_PAIRS}
    descriptive = {f"{first}-{second}": _comparison(arms[first], arms[second], draws) for first, second in DESCRIPTIVE_PAIRS}
    return {"arms": _arm_metrics(arms), "comparisons": comparisons,
            "descriptive_comparisons": descriptive, "descriptive": {"per_hop": _slices(arms, "hop"), "per_label": _slices(arms, "label")}}


def _passes(comparison: Mapping[str, object]) -> bool:
    interval = comparison["bootstrap_97_5_ci"]
    return bool(comparison["observed_accuracy_delta"] > 0 and comparison["exact_mcnemar_p"] < 0.025 and isinstance(interval, list) and interval[0] > 0)


def _estimands(models: Mapping[str, Mapping[str, object]]) -> dict[str, object]:
    values: dict[str, object] = {}
    for name, pair in (("primary", "StructuredLLM-Prose2"), ("secondary", "StructuredSolver-Direct1")):
        per_model = {model: {"comparison": pair, "pass": _passes(report["comparisons"][pair])} for model, report in models.items()}
        values[name] = {"per_model": per_model, "both_models_pass": len(per_model) == 2 and all(result["pass"] for result in per_model.values())}
    return values


def summarize_results(rows: Sequence[object], *, bootstrap_draws: int = 20000, expected_n: int = 360, expected_models: Sequence[str] = LIVE_MODELS) -> dict[str, object]:
    """Summarize only complete six-arm, item-paired fixed-denominator results."""
    if bootstrap_draws < 1 or expected_n < 1:
        raise StatisticsError("stage=statistics: bootstrap_draws and expected_n must be positive")
    if not expected_models or len(set(expected_models)) != len(expected_models):
        raise StatisticsError("stage=statistics: expected_models 非法")
    records = _records(rows)
    models = sorted({str(row["model"]) for row in records})
    if set(models) != set(expected_models):
        raise StatisticsError("stage=statistics: models 不符合冻结集合")
    reports = {model: _model_report([row for row in records if row["model"] == model], expected_n, bootstrap_draws) for model in models}
    return {"bootstrap_draws": bootstrap_draws, "expected_n": expected_n, "seed": 20260726, "models": reports, "estimands": _estimands(reports)}


def _official_items(path: Path) -> dict[str, dict[str, object]]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise StatisticsError(f"stage=statistics: cannot read official manifest {path}") from error
    if not isinstance(value, list) or len(value) != 360:
        raise StatisticsError("stage=statistics: official manifest 必须恰有360项")
    items: dict[str, dict[str, object]] = {}
    for raw in value:
        if not isinstance(raw, Mapping) or not {"id", "answer", "label", "hop"}.issubset(raw):
            raise StatisticsError("stage=statistics: official manifest item 非法")
        item = dict(raw); item_id = item["id"]
        if not isinstance(item_id, str) or not item_id or item_id in items:
            raise StatisticsError("stage=statistics: official manifest ID 非法或重复")
        if item["answer"] != item["label"] or item["answer"] not in SPATIAL_ONTOLOGY or type(item["hop"]) is not int or item["hop"] not in {4, 6, 8, 10}:
            raise StatisticsError("stage=statistics: official manifest metadata 非法")
        items[item_id] = item
    return items


def summarize_frozen_results(rows: Sequence[object], manifest_path: Path = DEFAULT_MANIFEST_PATH, *, bootstrap_draws: int = 20000) -> dict[str, object]:
    """Produce confirmatory statistics only for the exact frozen 360-item test manifest."""
    if _sha256(manifest_path) != _sha256(DEFAULT_MANIFEST_PATH):
        raise StatisticsError("stage=statistics: manifest_path does not match package official manifest")
    items = _official_items(manifest_path)
    records = _records(rows)
    if {str(row["item_id"]) for row in records} != set(items):
        raise StatisticsError("stage=statistics: record IDs do not equal official manifest")
    for row in records:
        item = items[str(row["item_id"])]
        if any(row[field] != item[source] for field, source in (("expected", "answer"), ("label", "label"), ("hop", "hop"))):
            raise StatisticsError("stage=statistics: record metadata differs from official manifest")
    report = summarize_results(records, bootstrap_draws=bootstrap_draws, expected_n=360, expected_models=LIVE_MODELS)
    return {**report, "manifest_sha256": _sha256(manifest_path)}


def _atomic_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(value, handle, ensure_ascii=False, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush(); os.fsync(handle.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


def _load_rows(path: Path) -> Sequence[object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise StatisticsError(f"stage=statistics: cannot read {path}") from error
    rows = value.get("records") if isinstance(value, Mapping) else value
    if not isinstance(rows, list):
        raise StatisticsError("stage=statistics: results must be list or object.records")
    return rows


def _sha256(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        raise StatisticsError(f"stage=statistics: cannot hash {path}") from error


def _is_sha256(value: object) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(character in "0123456789abcdef" for character in value)


def _canonical_identity_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _validate_run_identity(results_path: Path, manifest_path: Path, freeze_path: Path) -> str:
    identity_path = results_path.parent / "run_identity.json"
    try:
        raw = identity_path.read_bytes()
        identity = json.loads(raw)
    except (OSError, json.JSONDecodeError) as error:
        raise StatisticsError("stage=statistics: missing or invalid run_identity.json") from error
    if not isinstance(identity, Mapping) or set(identity) != RUN_IDENTITY_FIELDS:
        raise StatisticsError("stage=statistics: run_identity schema mismatch")
    if raw != _canonical_identity_bytes(identity):
        raise StatisticsError("stage=statistics: run_identity must be canonical JSON")
    qualification_path = results_path.parent / "qualification_artifact.json"
    checks = {
        "manifest_sha256": _sha256(manifest_path), "freeze_sha256": _sha256(freeze_path),
        "qualification_sha256": _sha256(qualification_path), "models": list(LIVE_MODELS),
        "protocol_sha256": _sha256(Path(__file__).with_name("stepgame_protocol.py")),
        "campaign_sha256": _sha256(Path(__file__).with_name("stepgame_campaign.py")),
    }
    for field, expected in checks.items():
        if identity.get(field) != expected:
            raise StatisticsError(f"stage=statistics: run identity {field} mismatch")
    endpoint = identity.get("endpoint_snapshot"); concurrency = identity.get("concurrency")
    if not isinstance(endpoint, str) or not endpoint.strip() or endpoint != endpoint.strip():
        raise StatisticsError("stage=statistics: run identity endpoint_snapshot 非法")
    if type(concurrency) is not int or concurrency not in FROZEN_LADDER:
        raise StatisticsError("stage=statistics: run identity concurrency 非法")
    if any(not _is_sha256(identity[field]) for field in checks if field != "models"):
        raise StatisticsError("stage=statistics: run identity SHA-256 非法")
    return endpoint


def main() -> None:
    parser = argparse.ArgumentParser(description="生成官方 StepGame confirmatory statistics.json。")
    parser.add_argument("results", type=Path, help="campaign results.json 或 records 列表")
    parser.add_argument("--output", type=Path, help="默认写入 results 同目录的 statistics.json")
    parser.add_argument("--freeze-path", type=Path, default=DEFAULT_FREEZE_PATH)
    args = parser.parse_args()
    output = args.output or args.results.with_name("statistics.json")
    endpoint = _validate_run_identity(args.results, DEFAULT_MANIFEST_PATH, args.freeze_path)
    try:
        verify_freeze(Path(__file__).parent, args.freeze_path, endpoint, LIVE_MODELS, FROZEN_LADDER)
    except FreezeError as error:
        raise StatisticsError("stage=statistics: freeze verification failed") from error
    report = summarize_frozen_results(_load_rows(args.results), DEFAULT_MANIFEST_PATH)
    _atomic_json(output, report)
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
