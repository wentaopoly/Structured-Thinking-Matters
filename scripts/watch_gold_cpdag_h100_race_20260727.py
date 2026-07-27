#!/usr/bin/env python3
"""Superseded H100-only watcher -- deliberately non-authoritative.

This module used to be able to turn one H100 observation into a winner.  It is
retained solely as an inert audit surface: it makes no network, scheduler,
tar, canonicalisation, certificate, pointer, or stop call.  The paired
seed-52 selector is the only authority and requires shared terminal evidence
for *both* candidates.
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import json
import subprocess
import sys
import tarfile
import time
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.gold_cpdag_seed52_speculative_race_protocol_20260726 import (
    H100,
    RACE_ID,
    load_object,
)
from scripts.watch_gold_cpdag_runs_20260726 import (
    ROOT,
    _atomic_json,
    _canonical_cache,
    _collect_archive,
    _report_artifact_hashes,
    _utc_now,
)

COLLECTED = ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected"
CANONICAL = COLLECTED / "uat_h100_seed52_v4"
CERTIFICATE = COLLECTED / "uat_h100_seed52_v4_winner_validation.json"
STATUS_PATH = COLLECTED / "live_h100_race_collection_status.json"
UAT_DASHBOARD = "http://127.0.0.1:18265"
UAT_KUBECONFIG = "/Users/wentsun/Downloads/nmlp-uat.yaml"
UAT_NAMESPACE = "uat-nmlp"
UAT_POD = "nmlp-uat-group1-worker-ck5dk"
RAY_PACKAGE_ID = "_ray_pkg_b00d818dfaff9e419f2fd56d0896665fc03b0cb1"
UAT_OUTPUT_DIR = (
    "/tmp/ray/session_latest/runtime_resources/working_dir_files/"
    f"{RAY_PACKAGE_ID}/experiments/rebuttal_20260726/gold_decomposition/"
    f"{H100['campaign']}/output"
)
REQUIRED_RACE_ARTIFACTS = (
    "frozen_h100_seed52_speculative_declaration.json",
    "runner_exit.json",
    "s3_preflight_receipt.json",
    "s3_final_receipt.json",
)


def _race_validator() -> Any:
    path = ROOT / "scripts/validate_gold_cpdag_seed52_speculative_race_20260726.py"
    spec = importlib.util.spec_from_file_location("gold_h100_race_validator_v4", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load race validator {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _get_job(timeout: float = 10.0) -> dict[str, Any]:
    request = Request(
        f"{UAT_DASHBOARD}/api/jobs/{H100['submission_id']}", method="GET"
    )
    with urlopen(request, timeout=timeout) as response:  # nosec B310: fixed localhost GET
        value = json.loads(response.read().decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("H100 Ray job response is not an object")
    return value


def _job_contract_errors(job: dict[str, Any]) -> list[str]:
    metadata = job.get("metadata")
    if not isinstance(metadata, dict):
        return ["job_metadata_not_object"]
    expected = {
        "campaign": H100["campaign"],
        "race_id": RACE_ID,
        "accelerator": "H100",
        "tensor_parallel_size": "1",
    }
    return [
        f"job_metadata_{key}"
        for key, value in expected.items()
        if metadata.get(key) != value
    ]


def _tar_stream(timeout: float = 180.0) -> bytes:
    command = [
        "kubectl",
        "--kubeconfig",
        UAT_KUBECONFIG,
        "--namespace",
        UAT_NAMESPACE,
        "exec",
        UAT_POD,
        "--",
        "tar",
        "-C",
        UAT_OUTPUT_DIR,
        "-cf",
        "-",
        ".",
    ]
    completed = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=timeout,
    )
    if completed.returncode != 0:
        detail = completed.stderr.decode(errors="replace")[-500:]
        raise RuntimeError(
            f"kubectl_h100_read_tar_failed:{completed.returncode}:{detail}"
        )
    return completed.stdout


def _certificate_from_canonical(canonical: Path, certificate: Path) -> dict[str, Any]:
    for name in REQUIRED_RACE_ARTIFACTS:
        path = canonical / name
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"required_h100_race_artifact_missing:{name}")
    if certificate.exists():
        value = load_object(certificate, "winner_certificate")
        if (
            value.get("race_id") != RACE_ID
            or value.get("stop_authorized") is not True
            or value.get("validation_errors") != []
            or value.get("winner", {}).get("submission_id")
            != H100["submission_id"]
        ):
            raise ValueError("cached_winner_certificate_invalid")
        return value
    validator = _race_validator()
    value = validator.build_certificate(
        "h100",
        canonical,
        canonical / H100["declaration_name"],
        canonical / "runner_exit.json",
    )
    validator.atomic_json(certificate, value)
    return value


def collect_once(
    *,
    canonical: Path = CANONICAL,
    certificate: Path = CERTIFICATE,
) -> dict[str, Any]:
    # This guard is intentionally first and unconditional.  Do not "improve"
    # it by looking at a cache or a terminal state: that would reintroduce an
    # H100-only authorization path.
    return {
        "schema_version": "legacy-h100-watcher-disabled/v1",
        "state": "disabled",
        "canonical": False,
        "winner_authority": False,
        "stop_authorized": False,
        "reason": "superseded_by_gold_seed52_shared_selector_v2",
    }

    # Historical implementation below is intentionally unreachable and kept
    # only to preserve the old artifact vocabulary for forensic readers.
    cached, report = _canonical_cache(canonical)
    if cached:
        try:
            winner = _certificate_from_canonical(canonical, certificate)
        except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
            return {
                "state": "invalid",
                "source": "canonical_cache",
                "error": str(exc),
                "artifact_hashes": _report_artifact_hashes(report or {}),
            }
        return {
            "state": "valid",
            "source": "canonical_cache",
            "artifact_hashes": _report_artifact_hashes(report or {}),
            "winner_certificate": str(certificate),
            "stop_authorized": winner.get("stop_authorized") is True,
        }
    try:
        job = _get_job()
    except (OSError, URLError, ValueError, json.JSONDecodeError) as exc:
        return {"state": "unreachable", "error": str(exc), "artifact_hashes": {}}
    contract_errors = _job_contract_errors(job)
    if contract_errors:
        return {
            "state": "invalid",
            "job_status": job.get("status"),
            "contract_errors": contract_errors,
            "artifact_hashes": {},
        }
    status, exit_code = job.get("status"), job.get("driver_exit_code")
    if status != "SUCCEEDED" or exit_code != 0:
        state = "invalid" if status in {"FAILED", "STOPPED", "SUCCEEDED"} else "pending"
        return {
            "state": state,
            "job_status": status,
            "driver_exit_code": exit_code,
            "artifact_hashes": {},
        }
    try:
        stream = _tar_stream()
        with tarfile.open(fileobj=io.BytesIO(stream), mode="r:") as archive:
            state, report = _collect_archive(archive, canonical)
        if state != "valid":
            return {
                "state": "invalid",
                "source": "uat_h100_tar",
                "validation_errors": report.get("validation_errors", []),
                "artifact_hashes": _report_artifact_hashes(report),
            }
        winner = _certificate_from_canonical(canonical, certificate)
        if winner.get("stop_authorized") is not True:
            return {
                "state": "invalid",
                "source": "uat_h100_tar",
                "validation_errors": winner.get("validation_errors", []),
                "artifact_hashes": _report_artifact_hashes(report),
            }
        return {
            "state": "valid",
            "source": "uat_h100_tar",
            "artifact_hashes": _report_artifact_hashes(report),
            "winner_certificate": str(certificate),
            "stop_authorized": True,
        }
    except (
        OSError,
        RuntimeError,
        ValueError,
        tarfile.TarError,
        subprocess.TimeoutExpired,
        json.JSONDecodeError,
    ) as exc:
        return {
            "state": "invalid",
            "source": "uat_h100_tar",
            "error": str(exc),
            "artifact_hashes": {},
        }


def run_once() -> dict[str, Any]:
    # No status file is written: legacy status paths are evidence to preserve,
    # not an authorization/canonicalization channel.
    return {"schema_version": "legacy-h100-watcher-disabled/v1",
            "race_id": RACE_ID, "automatic_loser_stop": False,
            "h100": collect_once()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--interval-seconds",
        type=float,
        help="repeat at this interval; values below 10 seconds are rejected",
    )
    args = parser.parse_args(argv)
    if args.interval_seconds is not None and args.interval_seconds < 10:
        parser.error("--interval-seconds must be at least 10")
    while True:
        status = run_once()
        print(json.dumps(status, sort_keys=True), flush=True)
        if args.interval_seconds is None:
            break
        try:
            time.sleep(args.interval_seconds)
        except KeyboardInterrupt:
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
