#!/usr/bin/env python3
"""Pre-outcome cross-cluster merger for the frozen seed62 H100 factorial.

The shard validator shipped to both workers remains immutable. This merger
preserves each worker's full runtime fingerprint while comparing a declared
compatibility contract instead of requiring byte-identical driver strings
from two different H100 clusters.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _module(name: str, relative: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


base_validator = _module(
    "seed62_factorial_base_validator",
    "analysis/validate_seed62_turn2_factorial_h100_20260727.py",
)
runner = base_validator.runner
strict_collector = _module(
    "seed62_factorial_strict_collector",
    "analysis/validate_seed62_factorial_collected_shard_20260727.py",
)

EXPECTED = {
    "accelerator": "H100",
    "model_revision": "fc05daec18b0a78c049392ed2e771dde82bdf654",
    "runner_sha256": "7be03e8143b3ca1b46d9b4337cf9fab256d8a90e9b9be6c783cc48228e1c18b9",
    "validator_sha256": "a22a0bf67895459789238e48d409b9bc40f7a4a71a9802e09161277048863624",
    "receipt_hook_sha256": "b407dec4db7dee25334232bfb58e20e9739b93db5a3f9a7f312a0faca2044fb3",
    "vllm": "0.19.1",
    "transformers": "5.8.0",
    "cuda": "12.8",
    "python_major_minor": "3.11",
    "compiler_series": "11.4",
}
INVARIANT_MANIFEST_KEYS = (
    "protocol_version",
    "global_ordered_ids",
    "global_ordered_ids_sha256",
    "dataset_sha256",
    "oracle_sha256",
    "model",
    "decoder",
    "source",
)


def _load(path: Path) -> Any:
    return json.loads(path.read_text())


def _digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _runtime_contract(
    out: Path, manifest: dict[str, Any]
) -> tuple[dict[str, Any], list[str]]:
    errors: list[str] = []
    try:
        attestation = _load(out / "blcr_bootstrap_attestation.json")
        runtime = attestation["runtime"]
        hardware = runtime["hardware"]
        toolchain = runtime["toolchain"]
    except Exception as exc:
        return {}, [f"runtime_attestation_invalid:{exc}"]
    if attestation.get("runtime_fingerprint") != manifest.get("runtime_fingerprint"):
        errors.append("runtime_fingerprint_not_bound_to_manifest")
    for field in (
        "accelerator",
        "model_revision",
        "runner_sha256",
        "validator_sha256",
        "receipt_hook_sha256",
    ):
        if attestation.get(field) != EXPECTED[field]:
            errors.append(f"runtime_attestation_{field}_mismatch")
    if runtime.get("vllm") != EXPECTED["vllm"]:
        errors.append("vllm_version_mismatch")
    if runtime.get("transformers") != EXPECTED["transformers"]:
        errors.append("transformers_version_mismatch")
    if runtime.get("cuda") != EXPECTED["cuda"]:
        errors.append("cuda_version_mismatch")
    python_version = str(runtime.get("python", "")).split()[0]
    if not python_version.startswith(EXPECTED["python_major_minor"] + "."):
        errors.append("python_major_minor_mismatch")
    if not isinstance(hardware, list) or len(hardware) != 1:
        errors.append("exactly_one_visible_h100_not_proven")
        hardware_name = ""
        memory_mib = 0
    else:
        fields = [part.strip() for part in str(hardware[0]).split(",")]
        hardware_name = fields[0] if fields else ""
        memory_match = re.search(r"(\d+)", fields[-1]) if fields else None
        memory_mib = int(memory_match.group(1)) if memory_match else 0
        if "H100" not in hardware_name.upper() or memory_mib < 80_000:
            errors.append("h100_hardware_contract_mismatch")
    compiler_pattern = re.compile(
        r"(?<![0-9])"
        + re.escape(EXPECTED["compiler_series"])
        + r"(?:\.[0-9]+)?(?![0-9])"
    )
    compiler_valid = (
        isinstance(toolchain, dict)
        and toolchain.get("CC") == "/usr/bin/gcc"
        and toolchain.get("CXX") == "/usr/bin/g++"
        and bool(compiler_pattern.search(str(toolchain.get("cc_version", ""))))
        and bool(compiler_pattern.search(str(toolchain.get("cxx_version", ""))))
    )
    if not compiler_valid:
        errors.append("compiler_series_mismatch")
    normalized = {
        "accelerator_family": (
            "H100" if "H100" in hardware_name.upper() else hardware_name
        ),
        "memory_class": "H100_80GB_PLUS" if memory_mib >= 80_000 else None,
        "model_revision": attestation.get("model_revision"),
        "runner_sha256": attestation.get("runner_sha256"),
        "validator_sha256": attestation.get("validator_sha256"),
        "receipt_hook_sha256": attestation.get("receipt_hook_sha256"),
        "vllm": runtime.get("vllm"),
        "transformers": runtime.get("transformers"),
        "cuda": runtime.get("cuda"),
        "python_major_minor": ".".join(python_version.split(".")[:2]),
        "compiler_series": (
            EXPECTED["compiler_series"]
            if compiler_valid
            else None
        ),
        "tensor_parallel_size": manifest.get("decoder", {}).get(
            "tensor_parallel_size"
        ),
        "decoder": manifest.get("decoder"),
        "model_identity": {
            key: manifest.get("model", {}).get(key)
            for key in ("revision", "config_sha256", "weight_index_sha256")
        },
    }
    return {
        "full_runtime_fingerprint": attestation.get("runtime_fingerprint"),
        "full_runtime": runtime,
        "normalized_contract": normalized,
        "normalized_contract_sha256": _digest(normalized),
    }, errors


def merge(
    shard_dirs: list[Path],
    dataset: Path,
    oracle: Path,
    collection_specs: list[dict[str, Any]],
) -> dict[str, Any]:
    if len(shard_dirs) != 2 or len(collection_specs) != 2:
        return {
            "outcome_evidence": False,
            "validation_errors": [
                "exactly_two_shards_and_collection_specs_required"
            ],
        }
    checks: list[dict[str, Any]] = []
    for directory, spec in zip(shard_dirs, collection_specs):
        try:
            check = strict_collector.validate(
                launch_manifest=Path(spec["launch_manifest"]),
                ray_terminal_json=Path(spec["ray_terminal_json"]),
                receipt_path=Path(spec["receipt"]),
                runtime_observation_path=Path(spec["runtime_observation"]),
                remote_receipt_capture_path=Path(
                    spec["remote_receipt_capture"]
                ),
                artifact_dir=directory,
                expected_submission_id=spec["expected_submission_id"],
                expected_s3_uri=spec["expected_s3_uri"],
                expected_shard_index=int(spec["expected_shard_index"]),
            )
        except Exception as exc:
            check = {
                "shard_valid": False,
                "outcome_evidence": False,
                "validation_errors": [
                    "strict_collection_validation_exception:" + str(exc)
                ],
            }
        checks.append(check)
    errors = [
        f"shard_{index}_invalid"
        for index, check in enumerate(checks)
        if not check.get("shard_valid")
    ]
    if errors:
        return {
            "schema_version": 1,
            "protocol": "seed62-factorial-crosscluster-merger-pre-outcome-20260727",
            "outcome_evidence": False,
            "merge_valid": False,
            "validation_errors": errors,
            "strict_collection_validations": checks,
        }
    try:
        manifests = [_load(path / "frozen_manifest.json") for path in shard_dirs]
    except Exception as exc:
        return {
            "schema_version": 1,
            "protocol": "seed62-factorial-crosscluster-merger-pre-outcome-20260727",
            "outcome_evidence": False,
            "merge_valid": False,
            "validation_errors": ["frozen_manifest_load_failed:" + str(exc)],
            "strict_collection_validations": checks,
        }
    indexed = sorted(
        zip(manifests, shard_dirs),
        key=lambda item: item[0]["shard"]["shard_index"],
    )
    manifests = [item[0] for item in indexed]
    shard_dirs = [item[1] for item in indexed]
    if {manifest["shard"]["shard_index"] for manifest in manifests} != {0, 1}:
        errors.append("shard_indices_not_exactly_0_1")
    base_manifest = manifests[0]
    if any(
        any(
            manifest.get(key) != base_manifest.get(key)
            for key in INVARIANT_MANIFEST_KEYS
        )
        for manifest in manifests[1:]
    ):
        errors.append("cross_shard_frozen_identity_mismatch")
    runtimes = []
    for manifest, directory in zip(manifests, shard_dirs):
        observed, runtime_errors = _runtime_contract(directory, manifest)
        runtimes.append(observed)
        errors.extend(
            f"shard_{manifest['shard']['shard_index']}:{error}"
            for error in runtime_errors
        )
    if (
        len(runtimes) == 2
        and runtimes[0].get("normalized_contract")
        != runtimes[1].get("normalized_contract")
    ):
        errors.append("cross_shard_normalized_runtime_contract_mismatch")
    union = manifests[0]["ordered_ids"] + manifests[1]["ordered_ids"]
    if (
        len(union) != 128
        or len(set(union)) != 128
        or union != base_manifest.get("global_ordered_ids")
    ):
        errors.append("shard_union_not_exact_global_ordered_128")
    if set(manifests[0]["ordered_ids"]) & set(manifests[1]["ordered_ids"]):
        errors.append("shard_intersection_not_empty")
    all_records = []
    for directory in shard_dirs:
        all_records.extend(_load(directory / "results.json")["records"])
    if [record["idx"] for record in all_records] != union:
        errors.append("merged_records_order_mismatch")
    labels = [record["label"] for record in all_records]
    available = [
        record["predicted_graph_prompt_available"] for record in all_records
    ]
    answers = {
        arm: [record["answers"][arm] for record in all_records]
        for arm in runner.ARMS
    }
    attempts = {
        arm: [record["attempts"][arm] for record in all_records]
        for arm in runner.ARMS
    }
    summary = runner.report(labels, available, answers, attempts)
    return {
        "schema_version": 1,
        "protocol": "seed62-factorial-crosscluster-merger-pre-outcome-20260727",
        "outcome_evidence": not errors,
        "merge_valid": not errors,
        "validation_errors": errors,
        "strict_collection_validations": checks,
        "per_shard_runtime_attestations": runtimes,
        "runtime_policy": (
            "preserve full fingerprints; compare normalized predeclared "
            "H100 software/model/decoder contract"
        ),
        "n": 128,
        "ordered_ids_sha256": runner.base.digest(union),
        "merged_summary": summary,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", action="append", required=True)
    parser.add_argument(
        "--collection-spec",
        action="append",
        required=True,
        help="JSON binding launch/Ray/S3/runtime evidence for one --out",
    )
    parser.add_argument(
        "--dataset", default=str(ROOT / "datasets/corr2cause/test.csv")
    )
    parser.add_argument(
        "--oracle", default=str(ROOT / "analysis/oracle_cpdag_id.json")
    )
    parser.add_argument("--merged-report")
    args = parser.parse_args()
    try:
        collection_specs = [_load(Path(path)) for path in args.collection_spec]
    except Exception as exc:
        print(
            json.dumps(
                {
                    "outcome_evidence": False,
                    "validation_errors": [
                        "collection_spec_load_failed:" + str(exc)
                    ],
                },
                sort_keys=True,
            )
        )
        return 1
    value = merge(
        [Path(path) for path in args.out],
        Path(args.dataset),
        Path(args.oracle),
        collection_specs,
    )
    if args.merged_report:
        runner.base.write(Path(args.merged_report), value)
    print(json.dumps(value, sort_keys=True))
    return 0 if value["outcome_evidence"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
