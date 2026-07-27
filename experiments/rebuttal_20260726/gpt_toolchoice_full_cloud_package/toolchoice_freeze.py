"""生成并验证 ToolChoice 实验的不可变 freeze 绑定。"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping, Sequence

from toolchoice_locking import RunLockError, exclusive_run_lock
from toolchoice_no_clobber import NoClobberError, write_new_files
from toolchoice_unknown_policy import MAX_UNKNOWN_CONSECUTIVE, MAX_UNKNOWN_TOTAL

PROTOCOL_VERSION = "toolchoice-full-64-local-unknown-v1"
MODELS = ("gpt-5.6-terra",)
FROZEN_IDS = 1162
CONCURRENCY = 64
PAIR_SLOTS = 32
DATASET_SHA256 = "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
MANIFEST_SHA256 = "f29051b9acc61b8bdbfaa002ecb11908ddf430e902dd0fc9ba85bfe80ccab7bf"
META_SHA256 = "0911935c617f54893cceee2ba41212325dc105da2bde51441d36afffba3097b9"
DEPENDENCY_LOCK_SHA256 = "fa31ee42d4ce43060af4bee5f8ce32d47fca3ed4a85bbdbdc0d0386c9ce9796b"
ARTIFACT_KEYS = frozenset({"artifact_version", "bindings", "endpoint_snapshot", "frozen_at", "ids", "models", "protocol_version", "schedule"})
STATIC_PATHS = ("FROZEN_PLAN.md", "PROTOCOL.md", "COST_PLAN.md", "README.md", "requirements-live.txt", "requirements-live-lock.txt", "data/corr2cause_test.csv", "manifests/corr2cause_full.jsonl", "manifests/corr2cause_full.jsonl.meta.json", "manifests/qualification_64.json")


class FreezeError(ValueError):
    """冻结绑定无效或已被篡改。"""


def canonical_json_bytes(value: object) -> bytes:
    try:
        return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
    except (TypeError, ValueError) as error:
        raise FreezeError("freeze JSON 含 NaN 或不可序列化值") from error


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def required_paths(_root: Path) -> tuple[str, ...]:
    return STATIC_PATHS


def _binding_paths(root: Path) -> tuple[str, ...]:
    code = tuple(sorted(path.relative_to(root).as_posix() for path in root.glob("toolchoice_*.py") if path.is_file()))
    tests = tuple(sorted(path.relative_to(root).as_posix() for path in root.glob("tests/test_toolchoice_*.py") if path.is_file()))
    paths = tuple(sorted(set(STATIC_PATHS + code + tests)))
    if not code or not tests:
        raise FreezeError("缺少 ToolChoice 代码或测试绑定")
    return paths


def _load_rows(path: Path) -> tuple[dict[str, object], ...]:
    try:
        rows = tuple(json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line)
    except (OSError, json.JSONDecodeError) as error:
        raise FreezeError(f"无法读取 frozen manifest: {path}") from error
    if not all(isinstance(row, dict) for row in rows):
        raise FreezeError("frozen manifest 必须为对象 JSONL")
    return tuple(row for row in rows if isinstance(row, dict))


def _validate_frozen_dataset(root: Path) -> tuple[str, ...]:
    csv_path, manifest_path, meta_path = (root / "data/corr2cause_test.csv", root / "manifests/corr2cause_full.jsonl", root / "manifests/corr2cause_full.jsonl.meta.json")
    if _sha256(root / "requirements-live-lock.txt") != DEPENDENCY_LOCK_SHA256:
        raise FreezeError("pre-freeze 完整依赖 lock SHA-256 漂移")
    if (_sha256(csv_path), _sha256(manifest_path), _sha256(meta_path)) != (DATASET_SHA256, MANIFEST_SHA256, META_SHA256):
        raise FreezeError("pre-freeze dataset、manifest 或 meta SHA-256 漂移")
    try:
        with csv_path.open(encoding="utf-8", newline="") as stream:
            source = tuple(csv.DictReader(stream))
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, csv.Error, json.JSONDecodeError) as error:
        raise FreezeError("无法读取冻结 dataset 或 meta") from error
    rows = _load_rows(manifest_path)
    if len(source) != FROZEN_IDS or len(rows) != FROZEN_IDS:
        raise FreezeError("冻结 dataset 与 manifest 必须恰为 1162 行")
    if not isinstance(meta, dict) or meta.get("dataset_rows") != FROZEN_IDS or meta.get("n_examples") != FROZEN_IDS or meta.get("dataset_sha256") != DATASET_SHA256 or meta.get("manifest_sha256") != MANIFEST_SHA256:
        raise FreezeError("冻结 meta 与硬编码数据绑定不一致")
    ids: list[str] = []
    orders = {"SB": 0, "BS": 0}
    expected_keys = {"example_id", "gold_label", "interleaving_order", "num_variables", "question", "question_sha256", "source_row", "template"}
    for index, (csv_row, row) in enumerate(zip(source, rows), start=1):
        if set(row) != expected_keys or row.get("source_row") != index:
            raise FreezeError("manifest source_row 或字段漂移")
        identifier = row.get("example_id")
        question = row.get("question")
        if not isinstance(identifier, str) or not identifier or not isinstance(question, str) or not question:
            raise FreezeError("manifest example_id 或 question 非法")
        if row.get("question_sha256") != hashlib.sha256(question.encode()).hexdigest():
            raise FreezeError("manifest question_sha256 不匹配")
        if question != csv_row.get("input") or row.get("gold_label") != int(csv_row.get("label", "")) or row.get("num_variables") != int(csv_row.get("num_variables", "")) or row.get("template") != csv_row.get("template"):
            raise FreezeError("manifest 与 CSV input/label/num_variables/template 不一致")
        order = row.get("interleaving_order")
        if order not in orders:
            raise FreezeError("manifest interleaving_order 非法")
        orders[order] += 1
        ids.append(identifier)
    if len(set(ids)) != FROZEN_IDS or orders != {"SB": 581, "BS": 581}:
        raise FreezeError("frozen IDs 必须唯一且 SB/BS 必须为 581/581")
    return tuple(ids)


def _validate_timestamp(value: object) -> None:
    if not isinstance(value, str):
        raise FreezeError("frozen_at 必须为 UTC ISO-8601")
    try:
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as error:
        raise FreezeError("frozen_at 必须为 UTC ISO-8601") from error
    if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
        raise FreezeError("frozen_at 必须为 UTC ISO-8601")


def _bindings(root: Path) -> dict[str, str]:
    return {relative: _sha256(root / relative) for relative in _binding_paths(root)}


def validate_calibration_items(rows: object, confirmatory: Sequence[str]) -> tuple[Mapping[str, object], ...]:
    """资格集是冻结协议的一部分，必须能独立构造有效的 T2。"""
    from toolchoice_cpdag import validate_cpdag
    from toolchoice_protocol import TOOL_NAME, tool_result_v2
    if not isinstance(rows, list) or len(rows) != 64 or not all(isinstance(row, Mapping) for row in rows):
        raise FreezeError("qualification calibration 必须恰有64个对象")
    typed = tuple(rows)
    ids = tuple(row.get("id") for row in typed)
    if any(not isinstance(identifier, str) or not identifier for identifier in ids) or len(set(ids)) != 64 or set(ids) & set(confirmatory):
        raise FreezeError("qualification calibration ID 非法或与 confirmatory 重叠")
    for row in typed:
        question = row.get("question")
        predecessor = row.get("qualification_predecessor")
        call = predecessor.get("function_call") if isinstance(predecessor, Mapping) else None
        output = predecessor.get("function_call_output") if isinstance(predecessor, Mapping) else None
        if not isinstance(question, str) or "\nHypothesis:" not in question or not isinstance(call, Mapping) or not isinstance(output, Mapping):
            raise FreezeError("qualification calibration question 或 predecessor 非法")
        if call.get("type") != "function_call" or call.get("name") != TOOL_NAME or call.get("status") != "completed" or not isinstance(call.get("call_id"), str) or not call.get("call_id"):
            raise FreezeError("qualification calibration 必须为 completed CausalAnalysis call")
        arguments = call.get("arguments")
        try:
            graph = json.loads(arguments) if isinstance(arguments, str) else None
        except json.JSONDecodeError as error:
            raise FreezeError("qualification calibration arguments 非法") from error
        if not isinstance(graph, Mapping) or not validate_cpdag(graph).ok:
            raise FreezeError("qualification calibration 必须为 strict completed-CPDAG")
        if output.get("type") != "function_call_output" or output.get("call_id") != call.get("call_id") or output.get("output") != tool_result_v2(call):
            raise FreezeError("qualification calibration function_call_output 必须精确匹配 tool_result_v2")
    return typed


def _validate_calibration(root: Path, confirmatory: tuple[str, ...]) -> None:
    try:
        rows = json.loads((root / "manifests/qualification_64.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise FreezeError("qualification calibration 无法读取") from error
    validate_calibration_items(rows, confirmatory)


def _schedule() -> dict[str, object]:
    return {
        "arms": ["Auto", "Forced"],
        "rounds": 2,
        "order_mapping": {"SB": "Auto,Forced", "BS": "Forced,Auto"},
        "qualification_shapes": {
            "Auto-T1": 64,
            "Forced-T1": 64,
            "Auto-T2": 64,
            "Forced-T2": 64,
        },
        "real_http_in_flight": CONCURRENCY,
        "pair_slots": PAIR_SLOTS,
        "max_unknown_total": MAX_UNKNOWN_TOTAL,
        "max_unknown_consecutive": MAX_UNKNOWN_CONSECUTIVE,
    }


def build_freeze(root: Path, output: Path, endpoint_snapshot: str, frozen_at: str) -> dict[str, object]:
    if not root.is_dir() or not output.is_absolute() or not isinstance(endpoint_snapshot, str) or not endpoint_snapshot:
        raise FreezeError("package root 与 endpoint_snapshot 必须有效")
    output.parent.mkdir(parents=True, exist_ok=True)
    sums_path = output.with_name("SHA256SUMS")
    try:
        with exclusive_run_lock(output.parent / ".toolchoice-freeze.lock"):
            if os.path.lexists(output) or os.path.lexists(sums_path):
                raise FreezeError("freeze 或 SHA256SUMS 已存在，禁止覆盖")
            _validate_timestamp(frozen_at)
            ids = _validate_frozen_dataset(root)
            _validate_calibration(root, ids)
            artifact = {"artifact_version": 1, "bindings": _bindings(root), "endpoint_snapshot": endpoint_snapshot, "frozen_at": frozen_at, "ids": list(ids), "models": list(MODELS), "protocol_version": PROTOCOL_VERSION, "schedule": _schedule()}
            artifact_bytes = canonical_json_bytes(artifact)
            sums = "".join(f"{digest}  {relative}\n" for relative, digest in sorted(artifact["bindings"].items())) + f"{hashlib.sha256(artifact_bytes).hexdigest()}  {output.name}\n"
            write_new_files({output: artifact_bytes, sums_path: sums.encode()})
            return artifact
    except (NoClobberError, RunLockError) as error:
        raise FreezeError("freeze no-clobber 提交失败") from error


def _artifact(path: Path) -> dict[str, object]:
    try:
        raw = path.read_bytes()
        value = json.loads(raw)
    except (OSError, json.JSONDecodeError) as error:
        raise FreezeError(f"无法读取 freeze artifact: {path}") from error
    if not isinstance(value, dict) or set(value) != ARTIFACT_KEYS or raw != canonical_json_bytes(value):
        raise FreezeError("freeze artifact 字段或 canonical JSON 非法")
    return value


def verify_freeze(root: Path, artifact_path: Path, endpoint_snapshot: str) -> Mapping[str, object]:
    artifact = _artifact(artifact_path)
    if artifact["endpoint_snapshot"] != endpoint_snapshot or artifact["models"] != list(MODELS) or artifact["protocol_version"] != PROTOCOL_VERSION:
        raise FreezeError("freeze endpoint、模型或协议不匹配")
    _validate_timestamp(artifact["frozen_at"])
    ids = _validate_frozen_dataset(root)
    if artifact["ids"] != list(ids):
        raise FreezeError("freeze frozen IDs 不匹配")
    _validate_calibration(root, ids)
    if artifact["schedule"] != _schedule():
        raise FreezeError("freeze 调度参数不匹配")
    bindings = artifact["bindings"]
    if not isinstance(bindings, dict) or any(not isinstance(key, str) or not isinstance(value, str) for key, value in bindings.items()) or set(bindings) != set(_bindings(root)) or dict(bindings) != _bindings(root):
        raise FreezeError("freeze bindings 已篡改")
    return artifact


def main() -> None:
    parser = argparse.ArgumentParser(description="在 live 前冻结 ToolChoice；默认输出路径必须是绝对路径。")
    parser.add_argument("--endpoint-snapshot", required=True, help="资格与全量共用的 endpoint 快照")
    parser.add_argument("--output", type=Path, required=True, help="冻结 artifact 的绝对输出路径")
    parser.add_argument("--frozen-at", default=datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ"))
    args = parser.parse_args()
    if not args.output.is_absolute():
        parser.error("stage=freeze: --output 必须为绝对路径")
    print(canonical_json_bytes(build_freeze(Path(__file__).parent, args.output, args.endpoint_snapshot, args.frozen_at)).decode(), end="")


if __name__ == "__main__":
    main()
