"""冻结 ToolChoice checkpoint 的离线确认性统计与机制审计。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Mapping, Sequence

from toolchoice_cpdag import CPDAG, PremiseContract, Query, canonical_graph, evaluate_query, validate_cpdag
from toolchoice_freeze import CONCURRENCY, FROZEN_IDS, MANIFEST_SHA256, MODELS, PAIR_SLOTS, FreezeError, canonical_json_bytes, verify_freeze
from toolchoice_protocol import build_turn1_request, build_turn2_request, final_answer, parse_turn1_response, tool_result_v2
from toolchoice_runner import LIVE_HTTPX_SDK, LIVE_OPENAI_SDK, MAX_ATTEMPTS, MAX_UNKNOWN_CONSECUTIVE, MAX_UNKNOWN_TOTAL, _expected_transport_audit, stable_idempotency_key
from toolchoice_statistics import PairedRecord, PairedSummary, paired_summary, unknown_sensitivity


ARMS = ("Auto", "Forced")
TEMPLATES = frozenset(("parent", "child", "non-parent ancestor", "non-child descendant", "has_collider", "has_confounder"))
SENSITIVE_KEYS = frozenset(("authorization", "api_key", "apikey", "api-key", "secret", "access_token", "refresh_token"))
_SYSTEM = re.compile(r"^Premise: Suppose there is a closed system of ([2-6]) variables, (.+?)\. All the statistical relations among these \1 variables are as follows: (.+?)\s+Hypothesis: (.+)$", re.DOTALL)
_INDEPENDENCE = re.compile(r"([A-Z]) and ([A-Z]) (?:are|is) independent(?: given ([A-Z](?:, [A-Z])*(?: and [A-Z])?))?\.")
_INDEPENDENCE_REVERSED = re.compile(r"([A-Z]) is independent of ([A-Z])(?: given ([A-Z](?:, [A-Z])*(?: and [A-Z])?))?\.")
_CORRELATION = re.compile(r"[A-Z] correlates with [A-Z]\.")
_DIRECT = re.compile(r"^([A-Z]) directly causes ([A-Z])\.$")
_NON_DIRECT = re.compile(r"^([A-Z]) (?:causes something else which causes|is a cause for) ([A-Z])(?:, but not a direct one)?\.$")
_COMMON = re.compile(r"^There exists at least one (collider \(i\.e\., common effect\)|confounder \(i\.e\., common cause\)) of ([A-Z]) and ([A-Z])\.$")
_REQUEST_HASH = re.compile(r"^toolchoice-[0-9a-f]{64}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_IDENTITY_KEYS = frozenset(("snapshot", "freeze_sha256", "qualification_sha256", "manifest_sha256", "model", "openai_sdk", "httpx", "audit_config", "concurrency", "pair_slots", "max_attempts", "max_unknown_total", "max_unknown_consecutive"))
_PACKAGE_ROOT = Path(__file__).resolve().parent
_FROZEN_MANIFEST = (_PACKAGE_ROOT / "manifests" / "corr2cause_full.jsonl").resolve()


class AnalysisError(RuntimeError):
    """带 stage 锚点的 fail-closed 离线分析错误。"""


@dataclass(frozen=True)
class Premise:
    variables: tuple[str, ...]
    contract: PremiseContract
    separating_sets: Mapping[frozenset[str], tuple[frozenset[str], ...]]


@dataclass(frozen=True)
class ParsedQuery:
    kind: str
    source: str
    target: str


@dataclass(frozen=True)
class ArmOutcome:
    prediction: int | None
    correct: bool
    materialization_reason: str
    graph_reason: str
    turn2_reason: str
    graph: CPDAG | None
    symbolic_truth: int | None
    answer: int | None
    transport_unknown: bool


def _pair(left: str, right: str) -> frozenset[str]:
    return frozenset((left, right))


def _stage(stage: str, message: str) -> AnalysisError:
    return AnalysisError("stage=analysis." + stage + ": " + message)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as error:
        raise _stage("identity", "无法读取 " + str(path)) from error
    return digest.hexdigest()


def _require_absolute_file(path: Path, stage: str, name: str) -> Path:
    if not path.is_absolute() or not path.is_file():
        raise _stage(stage, name + " 必须为存在的绝对文件")
    try:
        return path.resolve(strict=True)
    except OSError as error:
        raise _stage(stage, "无法解析 " + name) from error


def _load_object(path: Path, stage: str, name: str) -> Mapping[str, object]:
    resolved = _require_absolute_file(path, stage, name)
    try:
        raw = resolved.read_bytes()
        value = json.loads(raw)
    except (OSError, json.JSONDecodeError) as error:
        raise _stage(stage, "无法读取 " + name) from error
    if not isinstance(value, Mapping) or raw != canonical_json_bytes(value):
        raise _stage(stage, name + " 必须是 canonical JSON 对象")
    return value


def _frozen_manifest(path: Path) -> Path:
    resolved = _require_absolute_file(path, "manifest", "--manifest")
    if path != resolved or resolved != _FROZEN_MANIFEST:
        raise _stage("manifest", "只接受 package 冻结 manifest 的 resolved path")
    if _sha256(resolved) != MANIFEST_SHA256:
        raise _stage("manifest", "冻结 manifest SHA-256 不匹配")
    return resolved


def _load_run_identity(path: Path) -> Mapping[str, object]:
    identity = _load_object(path, "identity", "--run-identity")
    if set(identity) != _IDENTITY_KEYS:
        raise _stage("identity", "run identity schema drift")
    hashes = (identity["freeze_sha256"], identity["qualification_sha256"], identity["manifest_sha256"])
    if not isinstance(identity["snapshot"], str) or not identity["snapshot"] or not all(isinstance(value, str) and _SHA256.fullmatch(value) for value in hashes):
        raise _stage("identity", "snapshot 或 SHA-256 字段非法")
    expected = {"manifest_sha256": MANIFEST_SHA256, "model": MODELS[0], "openai_sdk": LIVE_OPENAI_SDK, "httpx": LIVE_HTTPX_SDK, "concurrency": CONCURRENCY, "pair_slots": PAIR_SLOTS, "max_attempts": MAX_ATTEMPTS, "max_unknown_total": MAX_UNKNOWN_TOTAL, "max_unknown_consecutive": MAX_UNKNOWN_CONSECUTIVE}
    if any(identity[key] != value for key, value in expected.items()):
        raise _stage("identity", "manifest/model/sdk/schedule identity 不匹配")
    if identity.get("audit_config") != _expected_transport_audit():
        raise _stage("identity", "transport audit_config 与 frozen lock 不匹配")
    return identity


def _verify_freeze(path: Path, identity: Mapping[str, object]) -> None:
    resolved = _require_absolute_file(path, "freeze", "--freeze")
    if _sha256(resolved) != identity["freeze_sha256"]:
        raise _stage("freeze", "freeze SHA-256 与 run identity 不匹配")
    try:
        freeze = verify_freeze(_PACKAGE_ROOT, resolved, str(identity["snapshot"]))
    except FreezeError as error:
        raise _stage("freeze", "freeze 校验失败") from error
    if tuple(freeze["ids"]) != tuple(_item_id(row) for row in load_manifest(_FROZEN_MANIFEST)):
        raise _stage("freeze", "freeze IDs 与冻结 manifest 不匹配")


def _load_results(path: Path, identity: Mapping[str, object], expected_ids: Sequence[str]) -> Mapping[str, object]:
    results = _load_object(path, "results", "--results")
    records = results.get("records")
    ids = tuple(record.get("item_id") for record in records) if isinstance(records, list) and all(isinstance(record, Mapping) for record in records) else ()
    if results.get("ok") is not True or results.get("smoke") is not False or results.get("identity") != identity:
        raise _stage("results", "仅接受 ok=true、非 smoke 且 identity 精确匹配的 campaign")
    if results.get("snapshot") != identity["snapshot"] or ids != tuple(expected_ids):
        raise _stage("results", "results snapshot 或 1162 records 与冻结 manifest 不匹配")
    return results


def _result_record(checkpoint: Mapping[str, object]) -> Mapping[str, object]:
    return MappingProxyType({key: checkpoint[key] for key in ("item_id", "submission_order", "arms")})


def _validate_results_records(results: Mapping[str, object], checkpoints: Mapping[str, Mapping[str, object]], expected_ids: Sequence[str]) -> None:
    records = results.get("records")
    if not isinstance(records, list) or len(records) != FROZEN_IDS:
        raise _stage("results", "ok=true campaign 必须包含 1162 records")
    actual = {record.get("item_id"): record for record in records if isinstance(record, Mapping)}
    if len(actual) != FROZEN_IDS or tuple(record.get("item_id") for record in records if isinstance(record, Mapping)) != tuple(expected_ids):
        raise _stage("results", "records ID 必须唯一且保持冻结顺序")
    if any(actual[identifier] != _result_record(checkpoints[identifier]) for identifier in expected_ids):
        raise _stage("results", "results records 与 item artifacts 不一致")


def _read_jsonl(path: Path) -> tuple[Mapping[str, object], ...]:
    try:
        rows = tuple(json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line)
    except (OSError, json.JSONDecodeError) as error:
        raise _stage("manifest", "无法读取 " + str(path)) from error
    if not all(isinstance(row, Mapping) for row in rows):
        raise _stage("manifest", "JSONL 行必须为对象")
    return tuple(row for row in rows if isinstance(row, Mapping))


def _item_id(item: Mapping[str, object]) -> str:
    identifier = item.get("example_id")
    if not isinstance(identifier, str) or not identifier:
        raise _stage("manifest", "example_id 非法")
    return identifier


def load_manifest(path: Path) -> tuple[Mapping[str, object], ...]:
    if not path.is_absolute():
        raise _stage("manifest", "--manifest 必须为绝对路径")
    rows = _read_jsonl(path)
    identifiers = tuple(_item_id(row) for row in rows)
    if len(rows) != FROZEN_IDS or len(set(identifiers)) != FROZEN_IDS:
        raise _stage("manifest", "必须恰有 1162 个唯一 example_id")
    for row in rows:
        if not isinstance(row.get("gold_label"), int) or row["gold_label"] not in (0, 1):
            raise _stage("manifest", "gold_label 必须为 0 或 1")
        if not isinstance(row.get("num_variables"), int) or row["num_variables"] not in range(2, 7):
            raise _stage("manifest", "num_variables 必须为 2--6")
        if row.get("template") not in TEMPLATES or not isinstance(row.get("question"), str):
            raise _stage("manifest", "template 或 question 非法")
        if row.get("interleaving_order") not in {"SB", "BS"}:
            raise _stage("manifest", "interleaving_order 必须为 SB 或 BS")
    if sum(row["interleaving_order"] == "SB" for row in rows) != 581 or sum(row["interleaving_order"] == "BS" for row in rows) != 581:
        raise _stage("manifest", "interleaving_order 必须 581/581 平衡")
    return rows


def _variables(text: str, count: int) -> tuple[str, ...]:
    values = tuple(re.findall(r"[A-Z]", text))
    if len(values) != count or len(set(values)) != count:
        raise _stage("premise", "变量列表与声明数量不一致")
    return values


def _separators(text: str | None, variables: frozenset[str], pair: frozenset[str]) -> frozenset[str]:
    values = frozenset() if text is None else frozenset(re.findall(r"[A-Z]", text))
    if values & pair or not values <= variables:
        raise _stage("premise", "separating set 含非法变量")
    return values


def parse_premise(question: object) -> Premise:
    if not isinstance(question, str):
        raise _stage("premise", "question 必须为字符串")
    matched = _SYSTEM.fullmatch(question)
    if not matched:
        raise _stage("premise", "不符合 Corr2Cause 标准化 premise")
    variables = _variables(matched.group(2), int(matched.group(1)))
    names, source = frozenset(variables), matched.group(3)
    stripped = _CORRELATION.sub("", source)
    stripped = _INDEPENDENCE.sub("", stripped)
    stripped = _INDEPENDENCE_REVERSED.sub("", stripped)
    if stripped.replace("However,", "").strip():
        raise _stage("premise", "统计 relation 不是标准化 Corr2Cause 句式")
    found: dict[frozenset[str], list[frozenset[str]]] = {}
    matches = tuple(_INDEPENDENCE.finditer(source)) + tuple(_INDEPENDENCE_REVERSED.finditer(source))
    for independence in matches:
        pair = _pair(independence.group(1), independence.group(2))
        if len(pair) != 2 or not pair <= names:
            raise _stage("premise", "independence pair 含非法变量")
        separator = _separators(independence.group(3), names, pair)
        found.setdefault(pair, []).append(separator)
    if "independent" in source and not found:
        raise _stage("premise", "无法解析 independence")
    if any(len(values) != len(set(values)) for values in found.values()):
        raise _stage("premise", "重复 separating set")
    all_pairs = frozenset(_pair(left, right) for index, left in enumerate(variables) for right in variables[index + 1:])
    absent = tuple(sorted(found, key=lambda pair: tuple(sorted(pair))))
    present = tuple(sorted(all_pairs - frozenset(found), key=lambda pair: tuple(sorted(pair))))
    normalized = {pair: tuple(sorted(values, key=lambda value: tuple(sorted(value)))) for pair, values in found.items()}
    return Premise(variables, PremiseContract(absent, present), MappingProxyType(normalized))


def _hypothesis(item: Mapping[str, object]) -> str:
    question = item.get("question")
    marker = re.search(r"\s+Hypothesis: (.+)$", question, re.DOTALL) if isinstance(question, str) else None
    if marker is None:
        raise _stage("query", "question 缺少 Hypothesis")
    return marker.group(1)


def parse_query(item: Mapping[str, object]) -> ParsedQuery:
    template, hypothesis = item.get("template"), _hypothesis(item)
    if template not in TEMPLATES:
        raise _stage("query", "unsupported template")
    direct = _DIRECT.fullmatch(hypothesis)
    non_direct = _NON_DIRECT.fullmatch(hypothesis)
    common = _COMMON.fullmatch(hypothesis)
    if template in {"parent", "child"} and direct:
        return ParsedQuery("direct_edge", direct.group(1), direct.group(2))
    if template in {"non-parent ancestor", "non-child descendant"} and non_direct:
        return ParsedQuery("non_directed_path", non_direct.group(1), non_direct.group(2))
    if template == "has_collider" and common and common.group(1).startswith("collider"):
        return ParsedQuery("common_effect", common.group(2), common.group(3))
    if template == "has_confounder" and common and common.group(1).startswith("confounder"):
        return ParsedQuery("common_cause", common.group(2), common.group(3))
    raise _stage("query", "template 与 hypothesis 不一致")


def validate_manifest_coverage(path: Path) -> Mapping[str, int]:
    rows = load_manifest(path) if path.is_absolute() else _read_jsonl(path)
    premise, query = 0, 0
    for item in rows:
        parse_premise(item.get("question")); premise += 1
        parse_query(item); query += 1
    if len(rows) != FROZEN_IDS or premise != FROZEN_IDS or query != FROZEN_IDS:
        raise _stage("coverage", "premise/query parser 必须覆盖 1162/1162")
    return MappingProxyType({"manifest_records": len(rows), "premise_parsed": premise, "query_parsed": query, "unsupported_template": 0})


def _checkpoint_files(directory: Path, expected: tuple[str, ...]) -> Mapping[str, Path]:
    if not directory.is_absolute() or not directory.is_dir():
        raise _stage("checkpoints", "--checkpoints 必须为存在的绝对目录")
    files = tuple(directory.glob("*.json"))
    names = {path.stem for path in files}
    if names != set(expected) or len(files) != len(expected):
        raise _stage("checkpoints", "checkpoint 存在 missing 或 foreign 文件")
    return MappingProxyType({path.stem: path for path in files})


def _checkpoint(path: Path, expected_id: str, identity: Mapping[str, object] | None = None) -> Mapping[str, object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise _stage("checkpoints", "无法读取 " + path.name) from error
    required = {"identity", "status", "item_id", "submission_order", "arms"}
    if not isinstance(value, Mapping) or set(value) != required:
        raise _stage("checkpoints", "checkpoint schema drift: " + path.name)
    if value.get("status") != "complete" or value.get("item_id") != expected_id:
        raise _stage("checkpoints", "status 或 item_id 不匹配: " + path.name)
    if not isinstance(value["identity"], Mapping) or value.get("submission_order") not in (["Auto", "Forced"], ["Forced", "Auto"]):
        raise _stage("checkpoints", "identity 或 submission_order 非法")
    if identity is not None and value["identity"] != identity:
        raise _stage("identity", "item artifact identity 与 run identity 不匹配: " + path.name)
    arms = value.get("arms")
    if not isinstance(arms, Mapping) or set(arms) != set(ARMS):
        raise _stage("checkpoints", "arms schema drift")
    return value


def load_checkpoints(directory: Path, expected_ids: Sequence[str], *, identity: Mapping[str, object] | None = None) -> Mapping[str, Mapping[str, object]]:
    expected = tuple(expected_ids)
    if not expected or len(set(expected)) != len(expected):
        raise _stage("checkpoints", "expected IDs 必须唯一且非空")
    files = _checkpoint_files(directory, expected)
    records = {identifier: _checkpoint(files[identifier], identifier, identity) for identifier in expected}
    actual = tuple(record["item_id"] for record in records.values())
    if len(set(actual)) != len(actual) or set(actual) != set(expected):
        raise _stage("checkpoints", "duplicate/missing/foreign item_id")
    ordinals: list[int] = []
    for record in records.values():
        for arm in ARMS:
            arm_record = _arm_record(record, arm)
            for name, turn_number, optional in (("turn1", 1, False), ("turn2", 2, True)):
                turn = _turn(arm_record, name, optional=optional, expected_logical=f"{record['item_id']}:{arm}:T{turn_number}", strict_request_hash=identity is not None)
                if turn is not None:
                    ordinals.append(turn["transport_terminal"]["ordinal"])
    if sorted(ordinals) != list(range(1, len(ordinals) + 1)):
        raise _stage("checkpoints", "transport terminal ordinal 必须全局连续且唯一")
    return MappingProxyType(records)


def _arm_record(checkpoint: Mapping[str, object], arm: str) -> Mapping[str, object]:
    arms = checkpoint["arms"]
    if not isinstance(arms, Mapping) or not isinstance(arms.get(arm), Mapping):
        raise _stage("checkpoints", "arm schema drift")
    record = arms[arm]
    if set(record) != {"turn1", "turn2", "pair_start_delta_seconds"}:
        raise _stage("checkpoints", "arm record schema drift")
    return record


def _turn(record: Mapping[str, object], name: str, optional: bool = False, *, expected_logical: str | None = None, strict_request_hash: bool = False) -> Mapping[str, object] | None:
    value = record.get(name)
    if value is None and optional:
        return None
    required = {"logical_request_id", "request_hash", "attempts", "response", "protocol_error", "transport_terminal"}
    allowed = required | {"request", "validation", "unknown", "global_hard_stop"}
    if not isinstance(value, Mapping) or not required <= set(value) or set(value) - allowed:
        raise _stage("checkpoints", name + " schema drift")
    if not isinstance(value.get("logical_request_id"), str) or not isinstance(value.get("request_hash"), str) or not isinstance(value.get("attempts"), list):
        raise _stage("checkpoints", name + " identity 或 attempts schema drift")
    if expected_logical is not None and value["logical_request_id"] != expected_logical:
        raise _stage("checkpoints", name + " logical_request_id 必须为 " + expected_logical)
    if strict_request_hash and _REQUEST_HASH.fullmatch(value["request_hash"]) is None:
        raise _stage("checkpoints", name + " request_hash 不是 runner canonical idempotency key")
    if strict_request_hash and not isinstance(value.get("request"), Mapping):
        raise _stage("checkpoints", name + " 缺少 canonical request audit")
    error = value.get("protocol_error")
    if error is not None and not isinstance(error, str):
        raise _stage("checkpoints", name + " protocol_error schema drift")
    response = value.get("response")
    if response is not None and not isinstance(response, Mapping):
        raise _stage("checkpoints", name + " response schema drift")
    terminal = value.get("transport_terminal")
    if not isinstance(terminal, Mapping) or set(terminal) != {"ordinal", "outcome"} or type(terminal.get("ordinal")) is not int or terminal["ordinal"] < 1 or terminal.get("outcome") not in {"success", "unknown", "known_failure"}:
        raise _stage("checkpoints", name + " transport_terminal schema drift")
    if not value["attempts"] or not isinstance(value["attempts"][-1], Mapping) or value["attempts"][-1].get("transport_terminal") != terminal:
        raise _stage("checkpoints", name + " transport_terminal 必须绑定最后 attempt")
    expected_outcome = {"complete": "success", "unknown": "unknown", "retryable_http": "known_failure"}.get(value["attempts"][-1].get("status"))
    if expected_outcome != terminal["outcome"]:
        raise _stage("checkpoints", name + " attempt status 与 transport_terminal outcome 不一致")
    is_unknown = terminal["outcome"] == "unknown"
    if is_unknown != (value.get("unknown") is True) or (is_unknown and (not isinstance(error, str) or response is not None)):
        raise _stage("checkpoints", name + " unknown/protocol_error/transport_terminal 不一致")
    return value


def _verify_request(
    turn: Mapping[str, object],
    expected: Mapping[str, object],
    snapshot: str,
    item_id: str,
    arm: str,
    turn_number: int,
) -> None:
    if turn.get("request") != expected:
        raise _stage("identity", f"{item_id}:{arm}:T{turn_number} request 与 frozen builder 不一致")
    observed = stable_idempotency_key(snapshot, item_id, arm, turn_number, expected)
    if turn.get("request_hash") != observed:
        raise _stage("identity", f"{item_id}:{arm}:T{turn_number} request_hash 无法重算")


def _verify_arm_requests(
    item: Mapping[str, object],
    arm: str,
    record: Mapping[str, object],
    snapshot: str,
) -> None:
    item_id = _item_id(item)
    t1 = _turn(record, "turn1")
    if t1 is None:
        raise _stage("identity", item_id + ":" + arm + " 缺少 Turn1")
    expected_t1 = build_turn1_request(item, arm, MODELS[0])
    _verify_request(t1, expected_t1, snapshot, item_id, arm, 1)
    t2 = _turn(record, "turn2", optional=True)
    if t1.get("protocol_error") is not None:
        if t2 is not None:
            raise _stage("identity", item_id + ":" + arm + " Turn1 protocol_error 不得存在 Turn2")
        return
    parsed = parse_turn1_response(t1.get("response"), MODELS[0])
    if not parsed.ok:
        if t2 is not None:
            raise _stage("identity", item_id + ":" + arm + " 非法 Turn1 不得存在 Turn2")
        return
    if t2 is None:
        raise _stage("identity", item_id + ":" + arm + " 合法 Turn1 必须存在 Turn2")
    call = parsed.value.raw_call
    expected_t2 = build_turn2_request(item, arm, MODELS[0], call, tool_result_v2(call))
    _verify_request(t2, expected_t2, snapshot, item_id, arm, 2)


def _verify_request_bindings(
    rows: Sequence[Mapping[str, object]],
    checkpoints: Mapping[str, Mapping[str, object]],
    identity: Mapping[str, object],
) -> None:
    snapshot = str(identity["snapshot"])
    for item in rows:
        record = checkpoints[_item_id(item)]
        for arm in ARMS:
            _verify_arm_requests(item, arm, _arm_record(record, arm), snapshot)


def _separating_sets_match(cpdag: CPDAG, premise: Premise) -> bool:
    return all(cpdag.separating_sets[pair] in premise.separating_sets[pair] for pair in premise.separating_sets)


def _turn1_materialization(turn1: Mapping[str, object]) -> tuple[Mapping[str, tuple[str, ...]] | None, str]:
    error, response = turn1.get("protocol_error"), turn1.get("response")
    if error is not None:
        return None, "turn1.protocol_error"
    parsed = parse_turn1_response(response, expected_model=MODELS[0])
    if not parsed.ok:
        return None, parsed.code
    try:
        tool_result_v2(parsed.value.raw_call)
    except ValueError:
        return None, "materialization"
    return parsed.value.analysis, "ok"


def _graph_audit(analysis: Mapping[str, tuple[str, ...]], premise: Premise) -> tuple[CPDAG | None, str]:
    raw = {field: list(values) for field, values in analysis.items()}
    cpdag = validate_cpdag(raw, premise.contract)
    if not cpdag.ok:
        return None, "cpdag." + cpdag.code
    if not _separating_sets_match(cpdag.value, premise):
        return None, "premise.separating_sets"
    return cpdag.value, "ok"


def _turn2_answer(turn2: Mapping[str, object] | None) -> tuple[int | None, str]:
    if turn2 is None:
        return None, "turn2.missing"
    if turn2.get("protocol_error") is not None:
        return None, "turn2.protocol_error"
    response = turn2.get("response")
    if not isinstance(response, Mapping) or response.get("status") != "completed":
        return None, "turn2.status"
    if response.get("model") != MODELS[0]:
        return None, "turn2.model"
    answer = final_answer(response.get("output_text"))
    return (int(answer.value), "ok") if answer.ok else (None, answer.code)


def _transport_unknown(turn: Mapping[str, object] | None) -> bool:
    return bool(turn is not None and turn["transport_terminal"]["outcome"] == "unknown")


def _path_with_intermediate(dag: frozenset[tuple[str, str]], source: str, target: str) -> bool:
    pending, seen = [(source, 0)], set()
    while pending:
        node, depth = pending.pop()
        if node == target and depth >= 2:
            return True
        if (node, depth) not in seen:
            seen.add((node, depth))
            pending.extend((child, depth + 1) for parent, child in dag if parent == node)
    return False


def _holds(dag: frozenset[tuple[str, str]], query: ParsedQuery) -> bool:
    if query.kind == "non_directed_path":
        return _path_with_intermediate(dag, query.source, query.target)
    if query.kind == "common_effect":
        return any((query.source, node) in dag and (query.target, node) in dag for node in {right for _, right in dag})
    if query.kind == "common_cause":
        return any((node, query.source) in dag and (node, query.target) in dag for node in {left for left, _ in dag})
    return False


def symbolic_truth(cpdag: CPDAG, query: ParsedQuery) -> int:
    if query.kind == "direct_edge":
        result = evaluate_query(cpdag, Query("direct_edge", query.source, query.target))
        if not result.ok:
            raise _stage("query", result.code)
        return int(result.value)
    return int(all(_holds(dag, query) for dag in cpdag.dags))


def _outcome(item: Mapping[str, object], checkpoint: Mapping[str, object], arm: str) -> ArmOutcome:
    premise, query, gold = parse_premise(item.get("question")), parse_query(item), item["gold_label"]
    if not isinstance(gold, int):
        raise _stage("manifest", "gold_label schema drift")
    record = _arm_record(checkpoint, arm)
    turn1 = _turn(record, "turn1")
    analysis, materialization_reason = _turn1_materialization(turn1) if turn1 is not None else (None, "turn1.missing")
    if analysis is None:
        return ArmOutcome(None, False, materialization_reason, "not_attempted", "not_attempted", None, None, None, _transport_unknown(turn1))
    graph, graph_reason = _graph_audit(analysis, premise)
    turn2 = _turn(record, "turn2", optional=True)
    answer, answer_reason = _turn2_answer(turn2)
    if answer is None:
        truth = symbolic_truth(graph, query) if graph is not None else None
        return ArmOutcome(None, False, materialization_reason, graph_reason, answer_reason, graph, truth, None, _transport_unknown(turn1) or _transport_unknown(turn2))
    truth = symbolic_truth(graph, query) if graph is not None else None
    return ArmOutcome(answer, answer == gold, materialization_reason, graph_reason, "ok", graph, truth, answer, _transport_unknown(turn1) or _transport_unknown(turn2))


def _paired_payload(value: PairedSummary) -> Mapping[str, object]:
    return {"n": value.n, "auto_accuracy": value.auto_accuracy, "forced_accuracy": value.forced_accuracy,
            "accuracy_difference": value.accuracy_difference, "bootstrap_ci": list(value.bootstrap_ci),
            "mcnemar_p_value": value.mcnemar_p_value, "equivalent_0_5pp": value.equivalent_0_5pp,
            "sensitivity": {str(key): item for key, item in value.sensitivity.items()}}


def _correctness_summary(outcomes: Sequence[tuple[str, ArmOutcome, ArmOutcome]], bootstrap_samples: int) -> Mapping[str, object]:
    records = tuple(PairedRecord(identifier, int(auto.correct), int(forced.correct), 1, "all") for identifier, auto, forced in outcomes)
    result = paired_summary(records, tuple(row.example_id for row in records), bootstrap_samples=bootstrap_samples)
    if not result.ok:
        raise _stage("statistics", result.code)
    return _paired_payload(result.value)


def _unknown_sensitivity_summary(
    outcomes: Sequence[tuple[str, ArmOutcome, ArmOutcome]], bootstrap_samples: int,
) -> Mapping[str, object]:
    records = tuple(PairedRecord(identifier, int(auto.correct), int(forced.correct), 1, "all") for identifier, auto, forced in outcomes)
    auto_unknown = tuple(identifier for identifier, auto, _ in outcomes if auto.transport_unknown)
    forced_unknown = tuple(identifier for identifier, _, forced in outcomes if forced.transport_unknown)
    result = unknown_sensitivity(records, tuple(row.example_id for row in records), auto_unknown_ids=auto_unknown, forced_unknown_ids=forced_unknown, bootstrap_samples=bootstrap_samples)
    if not result.ok:
        raise _stage("statistics", result.code)
    value = result.value
    return {"unknown_logical_requests": {"auto": value.auto_unknown_items, "forced": value.forced_unknown_items, "total": value.unknown_logical_requests},
            "affected_items": {"auto": value.auto_unknown_items, "forced": value.forced_unknown_items, "either": value.affected_items},
            "paired_patterns": dict(value.patterns), "scenarios": {"lower": _paired_payload(value.lower), "upper": _paired_payload(value.upper)},
            "sensitivity_interval": list(value.interval), "equivalent_0_5pp": value.equivalent_0_5pp}


def _yes_metrics(outcomes: Sequence[tuple[int, ArmOutcome]], arm: str) -> Mapping[str, object]:
    total, positives = len(outcomes), sum(gold for gold, _ in outcomes)
    parsed = tuple((gold, outcome.prediction) for gold, outcome in outcomes if outcome.prediction is not None)
    tp = sum(gold == prediction == 1 for gold, prediction in parsed)
    predicted_yes = sum(prediction == 1 for _, prediction in parsed)
    precision = tp / predicted_yes if predicted_yes else 0.0
    recall = tp / positives if positives else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"arm": arm, "denominator": total, "parsed": len(parsed), "coverage": len(parsed) / total,
            "precision": precision, "recall": recall, "f1": f1, "recall_denominator_gold_yes": positives}


def _count(name: str, eligible: Sequence[bool], positive: Sequence[bool]) -> Mapping[str, int | str]:
    return {"definition": name, "eligible": sum(eligible), "count": sum(value and ok for value, ok in zip(positive, eligible))}


def _mechanism(outcomes: Sequence[tuple[str, ArmOutcome, ArmOutcome]]) -> Mapping[str, Mapping[str, int | str]]:
    pairs = tuple((auto, forced) for _, auto, forced in outcomes)
    graph_ok = tuple(auto.graph is not None and forced.graph is not None for auto, forced in pairs)
    graph_same = tuple(ok and canonical_graph(auto.graph) == canonical_graph(forced.graph) for ok, (auto, forced) in zip(graph_ok, pairs))
    truth_ok = tuple(auto.symbolic_truth is not None and forced.symbolic_truth is not None for auto, forced in pairs)
    truth_same = tuple(ok and auto.symbolic_truth == forced.symbolic_truth for ok, (auto, forced) in zip(truth_ok, pairs))
    answer_ok = tuple(auto.answer is not None and forced.answer is not None for auto, forced in pairs)
    answer_diff = tuple(ok and auto.answer != forced.answer for ok, (auto, forced) in zip(answer_ok, pairs))
    legal = tuple((auto.correct, forced.correct) for ok, (auto, forced) in zip(graph_ok, pairs) if ok)
    legal_count = len(legal)
    return {"canonical_graph_equal": _count("both valid CPDAGs; canonical graph equal", graph_ok, graph_same),
            "symbolic_truth_equal": _count("both valid symbolic queries; truth equal", truth_ok, truth_same),
            "same_graph_different_answer": _count("canonical graph equal and both Turn2 parsed; answer differs", tuple(left and right for left, right in zip(graph_same, answer_ok)), answer_diff),
            "different_graph_same_truth": _count("both valid CPDAGs with unequal graph and equal symbolic truth", tuple(left and right for left, right in zip(graph_ok, truth_ok)), tuple(not same and truth for same, truth in zip(graph_same, truth_same))),
            "different_truth": _count("both valid symbolic queries; truth differs", truth_ok, tuple(not value for value in truth_same)),
            "legal_subset_accuracy": {"definition": "secondary selection-conditioned subset: both CPDAGs valid; answer failures remain incorrect", "denominator": legal_count, "auto_accuracy": sum(auto for auto, _ in legal) / legal_count if legal_count else None, "forced_accuracy": sum(forced for _, forced in legal) / legal_count if legal_count else None}}


def _symbolic_decomposition(rows: Sequence[Mapping[str, object]], outcomes: Mapping[str, tuple[ArmOutcome, ArmOutcome]]) -> Mapping[str, object]:
    result: dict[str, object] = {}
    for index, arm in enumerate(ARMS):
        values = tuple((int(row["gold_label"]), outcomes[_item_id(row)][index]) for row in rows)
        symbolic = tuple((gold, outcome.symbolic_truth) for gold, outcome in values if outcome.symbolic_truth is not None)
        answer = tuple((gold, outcome.answer) for gold, outcome in values if outcome.answer is not None)
        joint = tuple((outcome.symbolic_truth, outcome.answer) for _, outcome in values if outcome.symbolic_truth is not None and outcome.answer is not None)
        result[arm.lower()] = {"symbolic_vs_gold": {"eligible": len(symbolic), "correct": sum(gold == truth for gold, truth in symbolic)},
                               "turn2_vs_gold": {"eligible": len(answer), "correct": sum(gold == prediction for gold, prediction in answer)},
                               "turn2_vs_symbolic": {"eligible": len(joint), "agree": sum(truth == prediction for truth, prediction in joint)}}
    return result


def _strata(rows: Sequence[Mapping[str, object]], outcomes: Mapping[str, tuple[ArmOutcome, ArmOutcome]], bootstrap_samples: int) -> Mapping[str, object]:
    result: dict[str, object] = {}
    for field in ("gold_label", "num_variables", "template"):
        groups: dict[str, list[tuple[str, ArmOutcome, ArmOutcome]]] = {}
        for row in rows:
            identifier = _item_id(row)
            groups.setdefault(str(row[field]), []).append((identifier, *outcomes[identifier]))
        result[field] = {key: _correctness_summary(value, bootstrap_samples) for key, value in sorted(groups.items())}
    return result


def analyze_records(rows: Sequence[Mapping[str, object]], checkpoints: Mapping[str, Mapping[str, object]], *, bootstrap_samples: int = 10000) -> Mapping[str, object]:
    identifiers = tuple(_item_id(row) for row in rows)
    if len(identifiers) != len(set(identifiers)) or set(identifiers) != set(checkpoints):
        raise _stage("identity", "duplicate/missing/foreign records")
    for row in rows:
        expected_order = ["Auto", "Forced"] if row.get("interleaving_order") == "SB" else ["Forced", "Auto"]
        if checkpoints[_item_id(row)].get("submission_order") != expected_order:
            raise _stage("checkpoints", "submission_order 与 frozen manifest 不匹配")
    parsed = {identifier: (_outcome(row, checkpoints[identifier], "Auto"), _outcome(row, checkpoints[identifier], "Forced")) for identifier, row in zip(identifiers, rows)}
    paired = tuple((identifier, *parsed[identifier]) for identifier in identifiers)
    coverage = {arm.lower(): {"t1_materialization": dict(sorted(Counter(outcome.materialization_reason for _, auto, forced in paired for outcome in ((auto,) if arm == "Auto" else (forced,))).items())),
                              "graph_audit": dict(sorted(Counter(outcome.graph_reason for _, auto, forced in paired for outcome in ((auto,) if arm == "Auto" else (forced,))).items())),
                              "turn2_parse": dict(sorted(Counter(outcome.turn2_reason for _, auto, forced in paired for outcome in ((auto,) if arm == "Auto" else (forced,))).items()))} for arm in ARMS}
    arm_values = {"Auto": tuple((int(row["gold_label"]), parsed[_item_id(row)][0]) for row in rows), "Forced": tuple((int(row["gold_label"]), parsed[_item_id(row)][1]) for row in rows)}
    primary = _correctness_summary(paired, bootstrap_samples)
    sensitivity = _unknown_sensitivity_summary(paired, bootstrap_samples)
    primary = {**primary, "observed_equivalent_0_5pp": primary["equivalent_0_5pp"], "equivalent_0_5pp": sensitivity["equivalent_0_5pp"]}
    return {"artifact_version": 1, "analysis": {"records": len(rows), "primary_estimand": "accuracy(Auto) - accuracy(Forced)", "failure_policy": "protocol/materialization/answer failure is incorrect; no synthetic No prediction", "equivalence_gate": "transport-unknown sensitivity interval strictly inside [-0.005,+0.005]"},
            "primary": primary, "transport_unknown_sensitivity": sensitivity, "coverage": coverage,
            "turn2_yes": {"auto": _yes_metrics(arm_values["Auto"], "Auto"), "forced": _yes_metrics(arm_values["Forced"], "Forced")},
            "mechanism": _mechanism(paired), "symbolic_decomposition": _symbolic_decomposition(rows, parsed), "strata": _strata(rows, parsed, bootstrap_samples)}


def _atomic(path: Path, value: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(value); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


def _results_markdown(report: Mapping[str, object]) -> str:
    primary = report["primary"]
    sensitivity = report.get("transport_unknown_sensitivity")
    if not isinstance(primary, Mapping) or not isinstance(sensitivity, Mapping) or not isinstance(sensitivity.get("scenarios"), Mapping):
        raise _stage("output", "primary 或 transport_unknown_sensitivity schema drift")
    scenarios = sensitivity["scenarios"]
    lower, upper = scenarios.get("lower"), scenarios.get("upper")
    if not isinstance(lower, Mapping) or not isinstance(upper, Mapping):
        raise _stage("output", "transport_unknown_sensitivity scenarios schema drift")
    return "# ToolChoice confirmatory results\n\n" + "- N: " + str(primary["n"]) + "\n" + "- Auto accuracy: " + str(primary["auto_accuracy"]) + "\n" + "- Forced accuracy: " + str(primary["forced_accuracy"]) + "\n" + "- Difference (Auto - Forced): " + str(primary["accuracy_difference"]) + "\n" + "- Paired bootstrap 95% CI: " + str(primary["bootstrap_ci"]) + "\n" + "- Exact McNemar p: " + str(primary["mcnemar_p_value"]) + "\n" + "- Transport-unknown lower scenario diff / CI: " + str(lower["accuracy_difference"]) + " / " + str(lower["bootstrap_ci"]) + "\n" + "- Transport-unknown upper scenario diff / CI: " + str(upper["accuracy_difference"]) + " / " + str(upper["bootstrap_ci"]) + "\n" + "- Transport-unknown sensitivity interval: " + str(sensitivity["sensitivity_interval"]) + "\n" + "- Equivalence gate (strict ±0.5pp): " + str(sensitivity["equivalent_0_5pp"]) + "\n\nAll protocol, materialization, and answer failures remain incorrect in the all-record primary denominator. The externally reported equivalence conclusion is controlled by the transport-unknown sensitivity gate. Parsed Turn2 YES metrics and coverage are recorded in `statistics.json`.\n"


def _has_sensitive_key(value: object) -> bool:
    if isinstance(value, Mapping):
        return any(str(key).lower() in SENSITIVE_KEYS or _has_sensitive_key(item) for key, item in value.items())
    if isinstance(value, (list, tuple)):
        return any(_has_sensitive_key(item) for item in value)
    return False


def write_artifacts(output: Path, report: Mapping[str, object]) -> None:
    if not output.is_absolute():
        raise _stage("output", "--output 必须为绝对目录")
    if _has_sensitive_key(report):
        raise _stage("output", "artifact 包含敏感字段")
    encoded = canonical_json_bytes(report)
    _atomic(output / "statistics.json", encoded)
    _atomic(output / "RESULTS.md", _results_markdown(report).encode("utf-8"))


def run_analysis(manifest: Path, checkpoints: Path, output: Path, *, freeze: Path, run_identity: Path, results: Path, bootstrap_samples: int = 10000) -> Mapping[str, object]:
    frozen_manifest = _frozen_manifest(manifest)
    rows = load_manifest(frozen_manifest)
    identifiers = tuple(_item_id(row) for row in rows)
    identity = _load_run_identity(run_identity)
    _verify_freeze(freeze, identity)
    campaign = _load_results(results, identity, identifiers)
    coverage = validate_manifest_coverage(frozen_manifest)
    loaded = load_checkpoints(checkpoints, identifiers, identity=identity)
    _verify_request_bindings(rows, loaded, identity)
    _validate_results_records(campaign, loaded, identifiers)
    report = dict(analyze_records(rows, loaded, bootstrap_samples=bootstrap_samples))
    report["input"] = {"identity": dict(identity), "manifest": str(frozen_manifest), "checkpoint_directory": str(checkpoints), "results": str(_require_absolute_file(results, "results", "--results")), "parser_coverage": dict(coverage)}
    report["analysis"] = {**report["analysis"], "request_hash_binding": {"status": "fully_recomputed", "scope": "Turn1/Turn2 canonical request, frozen builder, snapshot, item, arm, and turn"}}
    write_artifacts(output, report)
    return MappingProxyType(report)


def main() -> None:
    parser = argparse.ArgumentParser(description="离线生成 ToolChoice confirmatory statistics；所有输入输出路径必须绝对且失败 fail closed。")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--checkpoints", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--run-identity", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap-samples", type=int, default=10000)
    args = parser.parse_args()
    paths = (args.manifest, args.checkpoints, args.freeze, args.run_identity, args.results, args.output)
    if not all(path.is_absolute() for path in paths):
        parser.error("stage=analysis.cli: --manifest、--checkpoints、--freeze、--run-identity、--results、--output 必须为绝对路径")
    run_analysis(args.manifest, args.checkpoints, args.output, freeze=args.freeze, run_identity=args.run_identity, results=args.results, bootstrap_samples=args.bootstrap_samples)


if __name__ == "__main__":
    main()
