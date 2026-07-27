#!/usr/bin/env python3
"""Integrity-only eligibility attestation checker used by liveness v3."""
from __future__ import annotations

import re
from typing import Any

SHA = re.compile(r"^[0-9a-f]{64}$")


def validate_attestation(value: Any, submission_id: str) -> bool:
    if not isinstance(value, dict):
        return False
    allowed = {
        "schema_version", "submission_id", "structurally_eligible",
        "terminal_projection", "terminal_admission_sha256",
        "terminal_capture_sha256", "raw_terminal_sha256",
        "tar_admission_sha256", "raw_tar_sha256",
        "tar_manifest_root_sha256", "artifact_tree_sha256",
        "contract_sha256", "producer_sha256", "validator_sha256",
    }
    if (
        set(value) != allowed
        or value.get("schema_version") != "graph-only-structural-eligibility/v3"
        or value.get("submission_id") != submission_id
        or value.get("structurally_eligible") is not True
    ):
        return False
    projection = value.get("terminal_projection")
    if (
        not isinstance(projection, dict)
        or set(projection) != {"submission_id", "status", "driver_exit_code", "start_time", "end_time"}
        or projection.get("submission_id") != submission_id
        or projection.get("status") != "SUCCEEDED"
        or projection.get("driver_exit_code") != 0
        or type(projection.get("start_time")) is not int
        or type(projection.get("end_time")) is not int
        or projection["start_time"] < 1_000_000_000_000
        or projection["end_time"] < projection["start_time"]
    ):
        return False
    hashes = allowed - {
        "schema_version", "submission_id", "structurally_eligible",
        "terminal_projection",
    }
    return all(isinstance(value.get(key), str) and SHA.fullmatch(value[key]) for key in hashes)
