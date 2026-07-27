"""Offline contracts for the one-shot A100/H100 gold-CPDAG seed-52 race.

This module deliberately has no network, Ray, Kubernetes, or subprocess
calls.  Live state is supplied as a short-lived human-produced attestation to
the submitter; an absent or malformed attestation is never treated as a pass.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
DATASET_SHA256 = "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
ORACLE_SHA256 = "970fe2d254a71c727280989cd01b8697db43239c9e2e56a188fd25203f80319e"
MODEL_CONFIG_SHA256 = "f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c"
MODEL_WEIGHT_INDEX_SHA256 = "b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6"
FROZEN_128_IDS_SHA256 = "993059e8bea620209446cd5ecf17ce114eb9db4df2334b438e1d8b80ee91fce5"
TOOLCHAIN_ROOT = "/tmp/cornetto-conda-gcc-1140"
CC = f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-cc"
CXX = f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-g++"
SEED = 52
SMOKE_N = 16
FIXED_TIER = 128
DECODER = {
    "seed": SEED, "temperature": 0.6, "top_p": 0.95, "top_k": 0,
    "min_p": 0, "max_tokens_kg": 16384, "max_tokens_answer": 16384,
    "max_model_len": 32768, "batch_size": 4, "tensor_parallel_size": 1,
    "gpu_memory_utilization": 0.80, "enforce_eager": True,
    "vllm_use_v1": False, "gdn_prefill_backend": "triton",
    "vllm_engine_provenance": (
        "legacy VLLM_USE_V1=0 request is ignored by vLLM 0.19.1; "
        "related live logs initialize the V1 engine"
    ),
}
A100 = {
    "role": "a100", "hardware": "A100", "tensor_parallel_size": 1,
    "campaign": "gold-cpdag-decomposition-a100-seed52-20260726-v3",
    "submission_id": "raysubmit_GoldA100S52V3",
    "s3_prefix": "gold-cpdag-decomposition-a100-seed52-20260726-v3",
    "declaration_name": "frozen_a100_seed52_declaration.json",
}
H100 = {
    "role": "h100", "hardware": "H100", "tensor_parallel_size": 1,
    "cluster": "uat", "namespace": "uat-nmlp",
    "ray_address": "http://127.0.0.1:18265",
    "campaign": "gold-cpdag-decomposition-h100-seed52-speculative-20260727-v4",
    "submission_id": "raysubmit_GoldH100SpecS52V4",
    "s3_prefix": "gold-cpdag-decomposition-h100-seed52-speculative-20260727-v4",
    "declaration_name": "frozen_h100_seed52_speculative_declaration.json",
}
RACE_ID = "gold-cpdag-seed52-a100-h100-speculative-race-20260727-v4"
REQUIRED_GATE_KEYS = 24


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def json_digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def load_object(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{label}_unreadable:{exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label}_not_object")
    return value


def parse_utc(value: object, label: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"{label}_not_timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{label}_invalid_timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{label}_timezone_required")
    return parsed.astimezone(timezone.utc)


def validate_submission_gate(value: dict[str, Any], *, now: datetime, max_age_seconds: int) -> list[str]:
    """Return all failed gates.  The caller must reject any nonempty result."""
    errors: list[str] = []
    if value.get("schema_version") != 1:
        errors.append("gate.schema_version")
    if value.get("kind") != "gold_cpdag_h100_speculative_submission_gate":
        errors.append("gate.kind")
    try:
        observed = parse_utc(value.get("observed_utc"), "gate.observed_utc")
        age = (now - observed).total_seconds()
        if age < -30 or age > max_age_seconds:
            errors.append("gate.observed_utc_outside_allowed_window")
    except ValueError as exc:
        errors.append(str(exc))
    full_seed = value.get("full_seed")
    if not isinstance(full_seed, dict):
        errors.append("gate.full_seed_not_object")
    else:
        if full_seed.get("authoritative") is not True:
            errors.append("gate.full_seed_not_authoritative")
        if full_seed.get("required_keys") != REQUIRED_GATE_KEYS:
            errors.append("gate.full_seed.required_keys_not_24")
        missing = full_seed.get("higher_priority_missing_keys")
        valid_keys = full_seed.get("valid_keys")
        if (
            not isinstance(valid_keys, int)
            or isinstance(valid_keys, bool)
            or not 0 <= valid_keys <= REQUIRED_GATE_KEYS
        ):
            errors.append("gate.full_seed.valid_keys_invalid")
        if not isinstance(missing, list) or any(
            not isinstance(key, str) or not key for key in missing
        ):
            errors.append("gate.full_seed.higher_priority_missing_keys_invalid")
        elif isinstance(valid_keys, int) and valid_keys + len(missing) != REQUIRED_GATE_KEYS:
            errors.append("gate.full_seed.valid_plus_missing_not_24")

        # A free H100 may serve the independent gold race once every
        # not-yet-validated full-seed key is already assigned to exactly one
        # RUNNING H100. This amendment was frozen before the first H100 race
        # request; it never permits an invalid, failed, unreachable,
        # duplicated, or unassigned higher-priority key.
        if isinstance(valid_keys, int) and valid_keys < REQUIRED_GATE_KEYS:
            for field in (
                "invalid_keys",
                "unreachable_keys",
                "unassigned_keys",
                "duplicate_active_keys",
            ):
                field_value = full_seed.get(field)
                if not isinstance(field_value, list) or field_value:
                    errors.append(f"gate.full_seed.{field}_not_empty")
            if full_seed.get("all_missing_keys_uniquely_running") is not True:
                errors.append("gate.full_seed.missing_not_uniquely_running")
            assignments = full_seed.get("active_assignments")
            if not isinstance(assignments, list):
                errors.append("gate.full_seed.active_assignments_not_list")
            else:
                assignment_keys: list[str] = []
                for assignment in assignments:
                    if not isinstance(assignment, dict):
                        errors.append("gate.full_seed.active_assignment_not_object")
                        continue
                    key = assignment.get("logical_key")
                    submission_id = assignment.get("submission_id")
                    if (
                        not isinstance(key, str)
                        or not key
                        or assignment.get("status") != "RUNNING"
                        or not isinstance(submission_id, str)
                        or not submission_id.startswith("raysubmit_")
                    ):
                        errors.append("gate.full_seed.active_assignment_invalid")
                        continue
                    assignment_keys.append(key)
                if (
                    isinstance(missing, list)
                    and (
                        len(assignment_keys) != len(set(assignment_keys))
                        or set(assignment_keys) != set(missing)
                    )
                ):
                    errors.append("gate.full_seed.active_assignments_do_not_match_missing")
        elif isinstance(valid_keys, int):
            if missing != []:
                errors.append("gate.full_seed.complete_but_missing_nonempty")
    capacity = value.get("h100_capacity")
    if not isinstance(capacity, dict):
        errors.append("gate.h100_capacity_not_object")
    else:
        if (
            capacity.get("hardware") != "H100"
            or capacity.get("idle") is not True
            or capacity.get("unreserved_count") != 1
        ):
            errors.append("gate.h100_not_exactly_one_idle_unreserved_h100")
        if capacity.get("cluster") != H100["cluster"]:
            errors.append("gate.h100_wrong_cluster")
        if capacity.get("namespace") != H100["namespace"]:
            errors.append("gate.h100_wrong_namespace")
    a100 = value.get("a100_source")
    if not isinstance(a100, dict):
        errors.append("gate.a100_source_not_object")
    else:
        for field, expected in (("campaign", A100["campaign"]), ("submission_id", A100["submission_id"]),
                                ("hardware", "A100"), ("tensor_parallel_size", 1), ("status", "RUNNING")):
            if a100.get(field) != expected:
                errors.append(f"gate.a100_source.{field}")
    if value.get("remote_state_read_by_submitter") is not False:
        errors.append("gate.submitter_must_not_read_dynamic_remote_state")
    return errors


def contract_for(role: str) -> dict[str, Any]:
    if role == "a100":
        return dict(A100)
    if role == "h100":
        return dict(H100)
    raise ValueError("role must be a100 or h100")


def assert_distinct_race_identities() -> None:
    """Hard fail if a future edit could make the duplicate overwrite A100."""
    for key in ("campaign", "submission_id", "s3_prefix"):
        if A100[key] == H100[key]:
            raise RuntimeError(f"A100/H100 race identity collision: {key}")
    if H100["hardware"] != "H100" or H100["tensor_parallel_size"] != 1:
        raise RuntimeError("H100 speculative contract must remain H100/TP1")
