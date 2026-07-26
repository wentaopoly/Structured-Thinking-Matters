"""Create the pre-live, machine-readable StepGame freeze artifact."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path


PROTOCOL_VERSION = "stepgame-frozen-protocol-v2"
MODELS = ("gpt-5.6-terra", "gpt-5.6-luna")
PLANNED_LADDER = (256, 128, 64)
STATIC_PATHS = (
    "FROZEN_PLAN.md", "PRELIVE_AMENDMENT.md", "PROTOCOL.md", "SOURCE.md", "README.md", "requirements-live.txt",
    "data/manifests/stepgame_dev.json", "data/manifests/stepgame_test.json",
    "data/manifests/stepgame_gold_gate.json", "data/manifests/stepgame_provenance.json",
    "data/source/data.zip", "data/source/correct.py", "data/source/README_Fangjun-etal_2024.txt",
    "data/source/qa4_valid.txt", "data/source/qa4_test.txt", "data/source/qa6_valid.txt",
    "data/source/qa6_test.txt", "data/source/qa8_valid.txt", "data/source/qa8_test.txt",
    "data/source/qa10_valid.txt", "data/source/qa10_test.txt",
)
ARTIFACT_KEYS = frozenset({
    "artifact_version", "binding_algorithm", "bindings", "endpoint_snapshot", "estimands", "frozen_at",
    "models", "planned_ladder", "protocol_version", "thresholds",
})


class FreezeError(ValueError):
    """Raised when the pre-live freeze cannot bind every required input."""


def required_paths(_root: Path) -> tuple[str, ...]:
    """Return non-code freeze bindings relative to the package root."""
    return STATIC_PATHS


def _relative_files(root: Path, pattern: str) -> tuple[str, ...]:
    return tuple(sorted(path.relative_to(root).as_posix() for path in root.glob(pattern) if path.is_file()))


def _all_binding_paths(root: Path) -> tuple[str, ...]:
    scripts = _relative_files(root, "stepgame_*.py")
    tests = _relative_files(root, "tests/test_stepgame_*.py")
    if not scripts or not tests:
        raise FreezeError("缺少 StepGame 代码或测试绑定")
    return tuple(sorted(set(required_paths(root) + scripts + tests)))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _bindings(root: Path) -> dict[str, str]:
    bindings: dict[str, str] = {}
    for relative in _all_binding_paths(root):
        path = root / relative
        if not path.is_file():
            raise FreezeError(f"缺少冻结绑定: {relative}")
        bindings[relative] = _sha256(path)
    return bindings


def canonical_json_bytes(value: object) -> bytes:
    """Encode deterministic canonical JSON suitable for reproducible SHA bindings."""
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def _estimands() -> dict[str, object]:
    return {
        "primary": {"contrast": "StructuredLLM - Prose2", "unit": "per_model", "models": list(MODELS)},
        "secondary": {"contrast": "StructuredSolver - Direct1", "unit": "per_model", "models": list(MODELS)},
    }


def _thresholds() -> dict[str, object]:
    return {
        "gold_solver": {"development_accuracy": 1.0, "test_accuracy": 1.0},
        "cross_model": {"mcnemar_p_lt": 0.025, "bootstrap_confidence": 0.975, "interval_lower_gt": 0.0},
        "qualification": {
            "retry_rate_lte": 0.15,
            "required_zero_counts": ["transport", "http", "model_identity", "completion", "unknown"],
            "task_protocol_failures_gate_capacity": False,
        },
    }


def _validate_inputs(root: Path, endpoint_snapshot: str, frozen_at: str) -> None:
    if not root.is_dir():
        raise FreezeError(f"package root 不存在: {root}")
    if not endpoint_snapshot or not frozen_at:
        raise FreezeError("endpoint_snapshot 和 frozen_at 均不能为空")
    _validate_frozen_at(frozen_at)


def _validate_frozen_at(value: object) -> None:
    if not isinstance(value, str):
        raise FreezeError("frozen_at 必须为 UTC ISO-8601 时间")
    try:
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as error:
        raise FreezeError("frozen_at 必须为 UTC ISO-8601 时间") from error
    if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
        raise FreezeError("frozen_at 必须为 UTC ISO-8601 时间")


def build_freeze(root: Path, output: Path, endpoint_snapshot: str, frozen_at: str) -> dict[str, object]:
    """Bind every pre-live input and atomically write the self-contained artifact."""
    _validate_inputs(root, endpoint_snapshot, frozen_at)
    artifact = {
        "artifact_version": 1, "binding_algorithm": "sha256", "bindings": _bindings(root),
        "endpoint_snapshot": endpoint_snapshot, "estimands": _estimands(), "frozen_at": frozen_at,
        "models": list(MODELS), "planned_ladder": list(PLANNED_LADDER), "protocol_version": PROTOCOL_VERSION,
        "thresholds": _thresholds(),
    }
    _atomic_write(output, canonical_json_bytes(artifact))
    return artifact


def _read_canonical_artifact(path: Path) -> dict[str, object]:
    try:
        raw = path.read_bytes()
        artifact = json.loads(raw)
    except (OSError, json.JSONDecodeError) as error:
        raise FreezeError(f"无法读取 freeze artifact: {path}") from error
    if not isinstance(artifact, dict) or set(artifact) != ARTIFACT_KEYS:
        raise FreezeError("freeze artifact 字段不完整或包含未知字段")
    if raw != canonical_json_bytes(artifact):
        raise FreezeError("freeze artifact 不是 canonical JSON")
    return artifact


def _validate_artifact_metadata(artifact: dict[str, object], endpoint_snapshot: str, models: tuple[str, ...], ladder: tuple[int, ...]) -> None:
    expected = {
        "artifact_version": 1, "binding_algorithm": "sha256", "endpoint_snapshot": endpoint_snapshot,
        "models": list(models), "planned_ladder": list(ladder), "protocol_version": PROTOCOL_VERSION,
        "estimands": _estimands(), "thresholds": _thresholds(),
    }
    for field, value in expected.items():
        if artifact[field] != value:
            raise FreezeError(f"freeze artifact {field} 不匹配")
    if models != MODELS or ladder != PLANNED_LADDER:
        raise FreezeError("models 或 ladder 不符合冻结协议")
    _validate_frozen_at(artifact["frozen_at"])


def _validate_bindings(root: Path, artifact_path: Path, artifact: dict[str, object]) -> None:
    recorded = artifact["bindings"]
    if not isinstance(recorded, dict) or not all(isinstance(key, str) and isinstance(value, str) for key, value in recorded.items()):
        raise FreezeError("freeze artifact bindings 类型非法")
    try:
        artifact_relative = artifact_path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        artifact_relative = ""
    if artifact_relative in recorded or "data/manifests/stepgame_freeze.json" in recorded:
        raise FreezeError("freeze artifact 不得自绑定")
    current = _bindings(root)
    if set(recorded) != set(current):
        raise FreezeError("freeze artifact binding 集合不匹配")
    for relative, digest in current.items():
        if recorded[relative] != digest:
            raise FreezeError(f"freeze artifact SHA-256 不匹配: {relative}")


def verify_freeze(root: Path, artifact_path: Path, endpoint_snapshot: str, models: tuple[str, ...], ladder: tuple[int, ...]) -> bool:
    """Strictly verify the current package remains exactly bound by a freeze artifact."""
    if not root.is_dir() or not endpoint_snapshot:
        raise FreezeError("package root 与 endpoint_snapshot 均必须有效")
    artifact = _read_canonical_artifact(artifact_path)
    _validate_artifact_metadata(artifact, endpoint_snapshot, models, ladder)
    _validate_bindings(root, artifact_path, artifact)
    return True


def _atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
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


def _default_frozen_at() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def main() -> None:
    parser = argparse.ArgumentParser(description="在首个 live API 请求前生成 StepGame 冻结绑定。")
    parser.add_argument("--endpoint-snapshot", required=True, help="拟用于资格与全量的 endpoint 快照标识")
    parser.add_argument("--frozen-at", default=_default_frozen_at(), help="冻结时间（UTC ISO-8601）")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("data") / "manifests" / "stepgame_freeze.json")
    args = parser.parse_args()
    artifact = build_freeze(Path(__file__).parent, args.output, args.endpoint_snapshot, args.frozen_at)
    print(canonical_json_bytes(artifact).decode("utf-8"), end="")


if __name__ == "__main__":
    main()
