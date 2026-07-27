#!/usr/bin/env python3
"""Strict offline binding for one collected seed62 factorial shard."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_SHA256 = "581c11a44b6e99bf34a83607a4b3bf45765fde53df9d194210e238e6a40870b0"
CLADDER_SHA256 = "87f3947f19db509cb5b492decefbb7c37f6a3d9d916acbadedcc82041a05b1ad"
REQUIRED_ARTIFACTS = {
    "frozen_manifest.json",
    "results.json",
    "summary.json",
    "blcr_bootstrap_attestation.json",
}
EXPECTED_FROZEN = {
    "protocol_version": "seed62-turn2-factorial-h100-tp1-v1",
    "dataset_sha256": "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be",
    "oracle_sha256": "970fe2d254a71c727280989cd01b8697db43239c9e2e56a188fd25203f80319e",
    "global_ordered_ids_sha256": "993059e8bea620209446cd5ecf17ce114eb9db4df2334b438e1d8b80ee91fce5",
    "model_revision": "fc05daec18b0a78c049392ed2e771dde82bdf654",
    "model_config_sha256": "f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c",
    "model_weight_index_sha256": "b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6",
}
EXPECTED_SOURCE_HASHES = {
    "results_sha256": "f3eb2a5427cf6c768a058d4f9a2aed352053db9ce8ea8fed75f248093d8a8ae4",
    "plan_sha256": "e311077f59d08ed9232394261d479caad717de658fe661d054301cdf92d8db90",
    "validation_sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98",
}
EXPECTED_DECODER = {
    "seed": 62,
    "batch_size": 4,
    "tensor_parallel_size": 1,
    "temperature": 0.6,
    "top_p": 0.95,
    "top_k": 0,
    "min_p": 0,
    "max_tokens_answer": 16384,
}
EXPECTED_RUNTIME_SOURCE_HASHES = {
    "scripts/ray_seed62_turn2_factorial_h100_20260727.py":
        "7be03e8143b3ca1b46d9b4337cf9fab256d8a90e9b9be6c783cc48228e1c18b9",
    "analysis/validate_seed62_turn2_factorial_h100_20260727.py":
        "a22a0bf67895459789238e48d409b9bc40f7a4a71a9802e09161277048863624",
    "scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py":
        "b407dec4db7dee25334232bfb58e20e9739b93db5a3f9a7f312a0faca2044fb3",
}
RUNTIME_ATTESTATION_FIELDS = {
    "scripts/ray_seed62_turn2_factorial_h100_20260727.py": "runner_sha256",
    "analysis/validate_seed62_turn2_factorial_h100_20260727.py":
        "validator_sha256",
    "scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py":
        "receipt_hook_sha256",
}


def _module(name: str, relative: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


validator = _module(
    "seed62_factorial_shard_validator",
    "analysis/validate_seed62_turn2_factorial_h100_20260727.py",
)


def _load(path: Path) -> Any:
    return json.loads(path.read_text())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _valid_utc_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    offset = parsed.utcoffset()
    return offset is not None and offset.total_seconds() == 0


def frozen_contract_errors(
    frozen: dict[str, Any], expected_shard_index: int
) -> list[str]:
    """Bind a self-consistent shard to the predeclared experiment identity."""
    errors: list[str] = []
    for field in (
        "protocol_version",
        "dataset_sha256",
        "oracle_sha256",
        "global_ordered_ids_sha256",
    ):
        if frozen.get(field) != EXPECTED_FROZEN[field]:
            errors.append(f"frozen_{field}_mismatch")
    if frozen.get("turn1_called") is not False:
        errors.append("frozen_turn1_called")
    source = frozen.get("source", {})
    for field, expected in EXPECTED_SOURCE_HASHES.items():
        if source.get(field) != expected:
            errors.append(f"frozen_source_{field}_mismatch")
    if source.get("validation_outcome_evidence") is not True:
        errors.append("frozen_source_validation_outcome_gate_invalid")
    model = frozen.get("model", {})
    for field, expected_key in (
        ("revision", "model_revision"),
        ("config_sha256", "model_config_sha256"),
        ("weight_index_sha256", "model_weight_index_sha256"),
    ):
        if model.get(field) != EXPECTED_FROZEN[expected_key]:
            errors.append(f"frozen_model_{field}_mismatch")
    if frozen.get("decoder") != EXPECTED_DECODER:
        errors.append("frozen_decoder_mismatch")
    shard = frozen.get("shard", {})
    expected_slice = {
        "num_shards": 2,
        "shard_index": expected_shard_index,
        "assignment": "contiguous_ordered_id_slice",
        "start": expected_shard_index * 64,
        "stop_exclusive": (expected_shard_index + 1) * 64,
        "all_four_arms_per_item_same_h100": True,
    }
    if shard != expected_slice:
        errors.append("frozen_shard_assignment_mismatch")
    return errors


def portable_validate_shard(
    out: Path, dataset: Path, oracle: Path
) -> dict[str, Any]:
    """Revalidate a worker shard using trusted local inputs, not worker paths."""
    errors: list[str] = []
    try:
        frozen = _load(out / "frozen_manifest.json")
        shard_index = frozen["shard"]["shard_index"]
        errors.extend(frozen_contract_errors(frozen, shard_index))
        source = frozen["source"]
        trusted = (
            ROOT
            / "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62"
        )
        expected, messages = validator.runner.preflight(
            trusted / "results.json",
            trusted / "frozen_plan.json",
            dataset,
            oracle,
            expected_source_sha256=EXPECTED_SOURCE_HASHES["results_sha256"],
            expected_plan_sha256=EXPECTED_SOURCE_HASHES["plan_sha256"],
            expected_source_validation_sha256=EXPECTED_SOURCE_HASHES[
                "validation_sha256"
            ],
            source_validation=(
                ROOT
                / "experiments/rebuttal_20260726/gold_cpdag_decomposition/"
                "collected/nextron_seed62_validation.json"
            ),
            model_path=frozen["model"]["path"],
            model_revision=EXPECTED_FROZEN["model_revision"],
            decoder=EXPECTED_DECODER,
            runtime_fingerprint=frozen.get("runtime_fingerprint", ""),
        )
        # Worker-local paths are descriptive provenance. Content identities are
        # fixed above and separately checked; restore only the recorded strings
        # and fixed model identity before deterministic shard materialization.
        for field in ("results", "plan", "validation"):
            expected["source"][field] = source[field]
        expected["model"] = frozen["model"]
        expected, messages = validator.runner.materialize_shard(
            expected,
            messages,
            shard_index,
            frozen["shard"]["num_shards"],
        )
        if expected != frozen:
            errors.append("manifest_not_deterministic_from_trusted_inputs")
    except Exception as exc:
        return {
            "outcome_evidence": False,
            "shard_valid": False,
            "validation_errors": ["trusted_source_preflight_failed:" + str(exc)],
        }
    if not (out / "results.json").is_file() or not (out / "summary.json").is_file():
        return {
            "outcome_evidence": False,
            "shard_valid": False,
            "reason": "no_results",
            "validation_errors": errors,
            "shard_index": shard_index,
        }
    try:
        records = _load(out / "results.json")["records"]
        if (
            len(records) != 64
            or [record.get("idx") for record in records] != frozen["ordered_ids"]
        ):
            errors.append("results_ids_mismatch")
        answers = {arm: [] for arm in validator.runner.ARMS}
        attempts = {arm: [] for arm in validator.runner.ARMS}
        labels: list[Any] = []
        available: list[Any] = []
        for record, selected in zip(records, frozen["selected"]):
            labels.append(record.get("label"))
            available.append(record.get("predicted_graph_prompt_available"))
            if (
                record.get("idx") != selected.get("idx")
                or record.get("message_sha256") != selected.get("message_sha256")
                or record.get("predicted_graph_prompt_available")
                != selected.get("predicted_available")
            ):
                errors.append("record_manifest_mismatch")
            for arm in validator.runner.ARMS:
                raw = record.get("raw", {}).get(arm)
                answer = record.get("answers", {}).get(arm)
                attempt = record.get("attempts", {}).get(arm)
                if (
                    raw is not None
                    and validator.runner.base.extract_answer(raw) != answer
                ):
                    errors.append("raw_answer_mismatch")
                legal = (
                    (0,)
                    if arm.startswith("predicted_graph")
                    and not selected["predicted_available"]
                    else (1, 2)
                )
                if attempt not in legal:
                    errors.append("retry_accounting_invalid")
                answers[arm].append(answer)
                attempts[arm].append(attempt)
        expected_summary = validator.runner.report(
            labels, available, answers, attempts
        )
        observed = _load(out / "summary.json")
        for key, value in expected_summary.items():
            if observed.get(key) != value:
                errors.append("summary_recompute_mismatch:" + key)
                break
    except Exception as exc:
        errors.append("results_or_summary_invalid:" + str(exc))
    return {
        "outcome_evidence": False,
        "shard_valid": not errors,
        "validation_errors": errors,
        "shard_index": shard_index,
        "ordered_ids_sha256": frozen["ordered_ids_sha256"],
        "n": frozen["n"],
        "validation_mode": "portable_trusted_local_inputs",
    }


def validate(
    *,
    launch_manifest: Path,
    ray_terminal_json: Path,
    receipt_path: Path,
    runtime_observation_path: Path,
    remote_receipt_capture_path: Path,
    artifact_dir: Path,
    expected_submission_id: str,
    expected_s3_uri: str,
    expected_shard_index: int,
) -> dict[str, Any]:
    errors: list[str] = []
    launch = _load(launch_manifest)
    ray = _load(ray_terminal_json)
    receipt = _load(receipt_path)
    runtime_observation = _load(runtime_observation_path)
    remote_receipt_capture = _load(remote_receipt_capture_path)
    package = launch.get("package", {})
    request = launch.get("request", {})
    request_index = request.get("shard_index")
    if request_index is None:
        request_index = request.get("shard", {}).get("shard_index")
    if (
        launch.get("status") != "SUBMITTED"
        or request.get("submission_id") != expected_submission_id
        or request.get("s3_uri") != expected_s3_uri
        or request_index != expected_shard_index
    ):
        errors.append("launch_manifest_binding_invalid")
    members = package.get("members", package.get("verified_members", {}))
    if (
        package.get("sha256") != PACKAGE_SHA256
        or members.get("src/cladder.py") != CLADDER_SHA256
    ):
        errors.append("repaired_launch_package_binding_invalid")
    launch_source_hashes = launch.get("source_hashes", {})
    for source_name, expected_hash in EXPECTED_RUNTIME_SOURCE_HASHES.items():
        if (
            launch_source_hashes.get(source_name) != expected_hash
            or members.get(source_name) != expected_hash
        ):
            errors.append("launch_source_hash_mismatch:" + source_name)
    ray_exit_code = (
        ray.get("exit_code")
        if "exit_code" in ray
        else ray.get("driver_exit_code")
    )
    if (
        ray.get("submission_id") != expected_submission_id
        or ray.get("status") != "SUCCEEDED"
        or ray_exit_code != 0
    ):
        errors.append("ray_not_succeeded_exit0")
    if (
        receipt.get("status") != "SUCCESS"
        or receipt.get("stage") != "final"
        or receipt.get("s3_uri") != expected_s3_uri
    ):
        errors.append("final_receipt_invalid")
    effective = runtime_observation.get("effective_runtime", {})
    observed_submission = runtime_observation.get("ray_log_source", {}).get(
        "submission_id"
    )
    if (
        observed_submission != expected_submission_id
        or effective.get("engine") != "V1"
        or effective.get("execution_mode") != "eager"
        or effective.get("vllm_version") != "0.19.1"
        or effective.get("cuda_graphs_enabled") is not False
        or effective.get("tensor_parallel_size") != 1
        or not _valid_utc_timestamp(runtime_observation.get("observed_utc"))
        or runtime_observation.get("evidence_scope", {}).get("outcome_evidence")
        is not False
        or runtime_observation.get("evidence_scope", {}).get(
            "outcome_metrics_inspected"
        )
        is not False
    ):
        errors.append("effective_runtime_observation_invalid")
    expected_receipt_object = (
        expected_s3_uri.rstrip("/") + "/s3_receipts/final.json"
    )
    if (
        remote_receipt_capture.get("transport") != "s3_get"
        or remote_receipt_capture.get("s3_uri") != expected_s3_uri
        or remote_receipt_capture.get("object_uri") != expected_receipt_object
        or remote_receipt_capture.get("downloaded_receipt_sha256")
        != _sha256(receipt_path)
        or not _valid_utc_timestamp(
            remote_receipt_capture.get("retrieved_utc")
        )
    ):
        errors.append("remote_final_receipt_capture_invalid")
    manifest_relative = receipt.get("artifact_manifest_path")
    try:
        relative = PurePosixPath(manifest_relative)
        if (
            relative.is_absolute()
            or any(part in ("", ".", "..") for part in relative.parts)
        ):
            raise ValueError("unsafe artifact manifest path")
        artifact_manifest_path = artifact_dir.joinpath(*relative.parts)
        artifact_manifest = _load(artifact_manifest_path)
    except Exception as exc:
        artifact_manifest = {}
        artifact_manifest_path = artifact_dir / "__invalid__"
        errors.append(f"artifact_manifest_unreadable:{exc}")
    if not isinstance(artifact_manifest, dict) or not artifact_manifest:
        errors.append("artifact_manifest_not_nonempty_object")
        artifacts: list[Any] = []
    else:
        if (
            _sha256(artifact_manifest_path)
            != receipt.get("artifact_manifest_sha256")
            or receipt.get("uploaded_artifact_manifest_sha256")
            != receipt.get("artifact_manifest_sha256")
        ):
            errors.append("artifact_manifest_receipt_hash_mismatch")
        artifacts = artifact_manifest.get("artifacts")
        if (
            artifact_manifest.get("stage") != "final"
            or not isinstance(artifacts, list)
            or artifact_manifest.get("root_sha256") != _digest(artifacts)
            or receipt.get("artifact_root_sha256") != _digest(artifacts)
            or receipt.get("artifact_count") != len(artifacts)
        ):
            errors.append("artifact_root_or_count_mismatch")
            artifacts = artifacts if isinstance(artifacts, list) else []
        seen: set[str] = set()
        for artifact in artifacts:
            raw = artifact.get("path")
            try:
                path = PurePosixPath(raw)
                if (
                    path.is_absolute()
                    or any(part in ("", ".", "..") for part in path.parts)
                    or raw in seen
                ):
                    raise ValueError("unsafe or duplicate path")
                seen.add(raw)
                local = artifact_dir.joinpath(*path.parts)
                if (
                    local.is_symlink()
                    or not local.is_file()
                    or artifact_dir.resolve() not in local.resolve().parents
                    or local.stat().st_size != artifact.get("size_bytes")
                    or _sha256(local) != artifact.get("sha256")
                ):
                    errors.append(f"artifact_content_mismatch:{raw}")
            except Exception:
                errors.append("artifact_path_invalid")
        if not REQUIRED_ARTIFACTS.issubset(seen):
            errors.append("required_terminal_artifacts_missing")
    local_receipt = artifact_dir / "s3_receipts" / "final.json"
    try:
        local_receipt_equal = (
            local_receipt.is_file()
            and not local_receipt.is_symlink()
            and _load(local_receipt) == receipt
        )
    except (OSError, json.JSONDecodeError):
        local_receipt_equal = False
    if not local_receipt_equal:
        errors.append("collected_receipt_not_equal_local_final_receipt")
    try:
        frozen = _load(artifact_dir / "frozen_manifest.json")
        runtime = _load(artifact_dir / "blcr_bootstrap_attestation.json")
        errors.extend(frozen_contract_errors(frozen, expected_shard_index))
        if runtime.get("runtime_fingerprint") != frozen.get("runtime_fingerprint"):
            errors.append("runtime_fingerprint_not_bound_to_frozen_manifest")
        for source_name, expected in EXPECTED_RUNTIME_SOURCE_HASHES.items():
            field = RUNTIME_ATTESTATION_FIELDS[source_name]
            if runtime.get(field) != expected:
                errors.append(f"runtime_{field}_not_pinned")
    except Exception as exc:
        errors.append(f"frozen_or_runtime_binding_invalid:{exc}")
    shard_check = portable_validate_shard(
        artifact_dir,
        ROOT / "datasets/corr2cause/test.csv",
        ROOT / "analysis/oracle_cpdag_id.json",
    )
    if not shard_check.get("shard_valid"):
        errors.append("independent_local_revalidation_failed")
    return {
        "schema_version": 1,
        "shard_valid": not errors,
        "outcome_evidence": False,
        "validation_errors": errors,
        "binding": {
            "launch_manifest_sha256": _sha256(launch_manifest),
            "ray_terminal_sha256": _sha256(ray_terminal_json),
            "receipt_sha256": _sha256(receipt_path),
            "runtime_observation_sha256": _sha256(runtime_observation_path),
            "remote_receipt_capture_sha256": _sha256(
                remote_receipt_capture_path
            ),
            "artifact_manifest_sha256": (
                _sha256(artifact_manifest_path)
                if artifact_manifest_path.is_file()
                else None
            ),
            "artifact_root_sha256": receipt.get("artifact_root_sha256"),
            "submission_id": expected_submission_id,
            "s3_uri": expected_s3_uri,
            "shard_index": expected_shard_index,
            "package_sha256": package.get("sha256"),
        },
        "independent_shard_validation": shard_check,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    for name in (
        "launch-manifest",
        "ray-terminal-json",
        "receipt",
        "runtime-observation",
        "remote-receipt-capture",
        "artifact-dir",
        "report",
        "expected-submission-id",
        "expected-s3-uri",
    ):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--expected-shard-index", type=int, choices=(0, 1), required=True)
    args = parser.parse_args()
    value = validate(
        launch_manifest=Path(args.launch_manifest),
        ray_terminal_json=Path(args.ray_terminal_json),
        receipt_path=Path(args.receipt),
        runtime_observation_path=Path(args.runtime_observation),
        remote_receipt_capture_path=Path(args.remote_receipt_capture),
        artifact_dir=Path(args.artifact_dir),
        expected_submission_id=args.expected_submission_id,
        expected_s3_uri=args.expected_s3_uri,
        expected_shard_index=args.expected_shard_index,
    )
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    print(json.dumps(value, sort_keys=True))
    return 0 if value["shard_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
