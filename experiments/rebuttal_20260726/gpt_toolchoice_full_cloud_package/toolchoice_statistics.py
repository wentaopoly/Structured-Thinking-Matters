"""成对 Auto-vs-Forced 的纯离线统计；所有输入身份绑定均 fail closed。"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterable, Mapping

from toolchoice_protocol import Result


@dataclass(frozen=True)
class PairedRecord:
    example_id: str
    auto_prediction: int
    forced_prediction: int
    gold_label: int
    stratum: str


@dataclass(frozen=True)
class PairedSummary:
    n: int
    auto_accuracy: float
    forced_accuracy: float
    accuracy_difference: float
    mcnemar_p_value: float
    bootstrap_ci: tuple[float, float]
    equivalent_0_5pp: bool
    sensitivity: Mapping[float, bool]
    yes_metrics: Mapping[str, Mapping[str, float]]
    strata: Mapping[str, "PairedSummary"]


@dataclass(frozen=True)
class UnknownSensitivity:
    auto_unknown_items: int
    forced_unknown_items: int
    unknown_logical_requests: int
    affected_items: int
    patterns: Mapping[str, int]
    lower: PairedSummary
    upper: PairedSummary
    interval: tuple[float, float]
    equivalent_0_5pp: bool


def _valid_binary(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value in (0, 1)


def validate_records(records: Iterable[PairedRecord], expected_ids: Iterable[str]) -> Result[tuple[PairedRecord, ...]]:
    rows, identifiers = tuple(records), tuple(expected_ids)
    if not rows or len(set(identifiers)) != len(identifiers):
        return Result(False, "records.expected_ids", "expected IDs 必须非空且唯一")
    actual = tuple(row.example_id for row in rows)
    if len(set(actual)) != len(actual) or set(actual) != set(identifiers) or len(actual) != len(identifiers):
        return Result(False, "records.identity", "记录存在重复、缺失或未知 example_id")
    if any(not isinstance(row.example_id, str) or not row.example_id or not isinstance(row.stratum, str) or not row.stratum or not all(_valid_binary(value) for value in (row.auto_prediction, row.forced_prediction, row.gold_label)) for row in rows):
        return Result(False, "records.schema", "记录字段或二元标签非法")
    return Result(True, "ok", "", tuple(sorted(rows, key=lambda row: row.example_id)))


def exact_mcnemar(auto_correct: tuple[bool, ...], forced_correct: tuple[bool, ...]) -> float:
    discordant = sum(left != right for left, right in zip(auto_correct, forced_correct))
    if not discordant:
        return 1.0
    smaller = min(sum(left and not right for left, right in zip(auto_correct, forced_correct)), sum(right and not left for left, right in zip(auto_correct, forced_correct)))
    return min(1.0, 2.0 * sum(math.comb(discordant, index) for index in range(smaller + 1)) / 2 ** discordant)


def _quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower, upper = math.floor(position), math.ceil(position)
    return ordered[lower] if lower == upper else ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def bootstrap_ci(records: tuple[PairedRecord, ...], samples: int, seed: int) -> tuple[float, float]:
    if samples < 1:
        raise ValueError("bootstrap_samples 必须至少为 1")
    rng, count, values = random.Random(seed), len(records), []
    for _ in range(samples):
        draw = [records[rng.randrange(count)] for _ in range(count)]
        values.append(sum(row.auto_prediction == row.gold_label for row in draw) / count - sum(row.forced_prediction == row.gold_label for row in draw) / count)
    return (_quantile(values, 0.025), _quantile(values, 0.975))


def _yes_metrics(predictions: tuple[int, ...], gold: tuple[int, ...]) -> Mapping[str, float]:
    tp = sum(prediction == label == 1 for prediction, label in zip(predictions, gold))
    fp, fn = sum(prediction == 1 and label == 0 for prediction, label in zip(predictions, gold)), sum(prediction == 0 and label == 1 for prediction, label in zip(predictions, gold))
    precision, recall = (tp / (tp + fp) if tp + fp else 0.0), (tp / (tp + fn) if tp + fn else 0.0)
    return {"precision": precision, "recall": recall, "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0}


def _summary(rows: tuple[PairedRecord, ...], samples: int, seed: int, include_strata: bool) -> PairedSummary:
    count, gold = len(rows), tuple(row.gold_label for row in rows)
    auto_correct, forced_correct = tuple(row.auto_prediction == row.gold_label for row in rows), tuple(row.forced_prediction == row.gold_label for row in rows)
    difference = sum(auto_correct) / count - sum(forced_correct) / count
    ci = bootstrap_ci(rows, samples, seed)
    strata = _stratified(rows, samples, seed) if include_strata else {}
    return PairedSummary(count, sum(auto_correct) / count, sum(forced_correct) / count, difference, exact_mcnemar(auto_correct, forced_correct), ci, -0.005 < ci[0] and ci[1] < 0.005, {margin: -margin < ci[0] and ci[1] < margin for margin in (0.01, 0.02)}, {"auto": _yes_metrics(tuple(row.auto_prediction for row in rows), gold), "forced": _yes_metrics(tuple(row.forced_prediction for row in rows), gold)}, strata)


def _stratified(rows: tuple[PairedRecord, ...], samples: int, seed: int) -> Mapping[str, PairedSummary]:
    groups: dict[str, list[PairedRecord]] = {}
    for row in rows:
        groups.setdefault(row.stratum, []).append(row)
    return {name: _summary(tuple(group), samples, seed + index + 1, False) for index, (name, group) in enumerate(sorted(groups.items()))}


def paired_summary(records: Iterable[PairedRecord], expected_ids: Iterable[str], *, bootstrap_samples: int = 10000, seed: int = 20260726) -> Result[PairedSummary]:
    validated = validate_records(records, expected_ids)
    if not validated.ok:
        return Result(False, validated.code, validated.message)
    if not isinstance(bootstrap_samples, int) or isinstance(bootstrap_samples, bool) or not isinstance(seed, int) or isinstance(seed, bool):
        return Result(False, "statistics.parameters", "bootstrap_samples 与 seed 必须是整数")
    try:
        return Result(True, "ok", "", _summary(validated.value, bootstrap_samples, seed, True))
    except ValueError as error:
        return Result(False, "statistics.parameters", str(error))


def _unknown_id_sets(
    expected_ids: tuple[str, ...], auto_unknown_ids: Iterable[str], forced_unknown_ids: Iterable[str]
) -> tuple[frozenset[str], frozenset[str]] | None:
    auto, forced = tuple(auto_unknown_ids), tuple(forced_unknown_ids)
    if any(not isinstance(value, str) or not value for value in auto + forced):
        return None
    if len(auto) != len(set(auto)) or len(forced) != len(set(forced)):
        return None
    if not set(auto) <= set(expected_ids) or not set(forced) <= set(expected_ids):
        return None
    return frozenset(auto), frozenset(forced)


def _extreme_records(
    rows: tuple[PairedRecord, ...], auto_unknown: frozenset[str], forced_unknown: frozenset[str], *, lower: bool
) -> tuple[PairedRecord, ...]:
    return tuple(PairedRecord(
        row.example_id,
        (1 - row.gold_label if lower else row.gold_label)
        if row.example_id in auto_unknown else row.auto_prediction,
        (row.gold_label if lower else 1 - row.gold_label)
        if row.example_id in forced_unknown else row.forced_prediction,
        row.gold_label,
        row.stratum,
    ) for row in rows)


def _unknown_patterns(
    expected_ids: tuple[str, ...], auto_unknown: frozenset[str], forced_unknown: frozenset[str]
) -> Mapping[str, int]:
    counts = {"neither": 0, "auto_only": 0, "forced_only": 0, "both": 0}
    for identifier in expected_ids:
        key = "both" if identifier in auto_unknown & forced_unknown else "auto_only" if identifier in auto_unknown else "forced_only" if identifier in forced_unknown else "neither"
        counts[key] += 1
    return MappingProxyType(counts)


def unknown_sensitivity(
    records: Iterable[PairedRecord], expected_ids: Iterable[str], *, auto_unknown_ids: Iterable[str],
    forced_unknown_ids: Iterable[str], bootstrap_samples: int = 10000, seed: int = 20260726,
) -> Result[UnknownSensitivity]:
    rows, identifiers = tuple(records), tuple(expected_ids)
    unknown_ids = _unknown_id_sets(identifiers, auto_unknown_ids, forced_unknown_ids)
    if unknown_ids is None:
        return Result(False, "statistics.unknown_ids", "unknown IDs 必须唯一、非空字符串且属于 expected IDs")
    auto_unknown, forced_unknown = unknown_ids
    lower = paired_summary(_extreme_records(rows, auto_unknown, forced_unknown, lower=True), identifiers, bootstrap_samples=bootstrap_samples, seed=seed)
    upper = paired_summary(_extreme_records(rows, auto_unknown, forced_unknown, lower=False), identifiers, bootstrap_samples=bootstrap_samples, seed=seed)
    if not lower.ok:
        return Result(False, lower.code, lower.message)
    if not upper.ok:
        return Result(False, upper.code, upper.message)
    interval = (lower.value.bootstrap_ci[0], upper.value.bootstrap_ci[1])
    return Result(True, "ok", "", UnknownSensitivity(
        len(auto_unknown), len(forced_unknown), len(auto_unknown) + len(forced_unknown),
        len(auto_unknown | forced_unknown), _unknown_patterns(identifiers, auto_unknown, forced_unknown),
        lower.value, upper.value, interval, -0.005 < interval[0] and interval[1] < 0.005,
    ))


def precision_grid(summary: PairedSummary, decimals: tuple[int, ...] = (3, 4, 6)) -> Mapping[int, Mapping[str, float]]:
    if any(not isinstance(decimal, int) or decimal < 0 for decimal in decimals):
        raise ValueError("decimals 必须为非负整数")
    values = {"auto_accuracy": summary.auto_accuracy, "forced_accuracy": summary.forced_accuracy, "difference": summary.accuracy_difference, "mcnemar_p": summary.mcnemar_p_value, "ci_low": summary.bootstrap_ci[0], "ci_high": summary.bootstrap_ci[1]}
    return {decimal: {name: round(value, decimal) for name, value in values.items()} for decimal in decimals}
