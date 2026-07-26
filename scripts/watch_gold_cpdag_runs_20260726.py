#!/usr/bin/env python3
"""Read-only collection of the n=128 gold-CPDAG decomposition streams.

The collector deliberately has no Ray mutation path.  The UAT query is an HTTP
GET and, when explicitly enabled, the only remote command is ``tar -cf -`` in
the fixed output directory.  Archives are inspected before any member is
written locally and candidates are validated before an atomic publication.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import importlib.util
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
COLLECTED = ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected"
STATUS_PATH = COLLECTED / "live_gold_collection_status.json"
NEXTRON_TAR = Path("/private/tmp/nextron_gold_cpdag_decomposition_tp2_20260726T0625Z.tar")
NEXTRON_SEED62_TAR = Path("/private/tmp/nextron_gold_cpdag_decomposition_seed62_tp2_20260726.tar")
NEXTRON_SEED62_CONTROLLER_LOG = Path("/private/tmp/nextron_gold_cpdag_decomposition_seed62_tp2_20260726.controller.log")
NEXTRON_SEED62_RESCUE_TAR = Path("/private/tmp/nextron_gold_cpdag_decomposition_seed62_tp2_20260726.rescue.tar")
NEXTRON_SEED62_RESCUE_LOG = Path("/private/tmp/nextron_gold_cpdag_decomposition_seed62_tp2_20260726.rescue.controller.log")
UAT_DASHBOARD = "http://127.0.0.1:18265"
UAT_JOB_ID = "raysubmit_GoldA100S52V3"
UAT_KUBECONFIG = "/Users/wentsun/Downloads/nmlp-uat.yaml"
UAT_NAMESPACE = "uat-nmlp"
UAT_POD = "nmlp-uat-group1-worker-qw8rw"
UAT_OUTPUT_DIR = "experiments/rebuttal_20260726/gold_decomposition/gold-cpdag-decomposition-a100-seed52-20260726-v3/output"
ARTIFACTS = ("frozen_plan.json", "results.json", "summary.json", "tier_decision.json")
NEXTRON_SEED62_CONTRACT = {
    "seed": 62,
    "tensor_parallel_size": 2,
    "n": 128,
    "tier_id_hash": "993059e8bea620209446cd5ecf17ce114eb9db4df2334b438e1d8b80ee91fce5",
    "dataset_sha256": "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be",
    "oracle_sha256": "970fe2d254a71c727280989cd01b8697db43239c9e2e56a188fd25203f80319e",
    "model_revision": "fc05daec18b0a78c049392ed2e771dde82bdf654",
}
NEXTRON_SEED62_TRANSPORT_SALVAGE_MANIFEST = {
    "schema_version": 1,
    "kind": "orphaned_runner_transport_salvage",
    "runner_pid": 3852944,
    "runner_initial_parent_pid": 1,
    "direct_runner_exit_status_available": False,
    "direct_runner_exit_status_reason": "original_ssh_controller_transport_closed_after_runner_reparented_to_pid1",
    "runner_was_not_signaled_or_restarted": True,
}
NEXTRON_SEED62_TRANSPORT_SALVAGE_MANIFEST_NAME = "transport_salvage_manifest.json"


class IncompleteNextronSeed62Archive(ValueError):
    """The controller has started writing an archive but has not finished it."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def _load_validator() -> Any:
    path = ROOT / "analysis/validate_gold_cpdag_decomposition_20260726.py"
    spec = importlib.util.spec_from_file_location("gold_cpdag_validator_20260726", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load validator {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _validator_inputs(validator: Any) -> tuple[list[dict[str, str]], list[Any], dict[str, Any]]:
    with (ROOT / "datasets/corr2cause/test.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    oracle = json.loads((ROOT / "analysis/oracle_cpdag_id.json").read_text(encoding="utf-8"))
    audit = json.loads((ROOT / "analysis/label_audit_results.json").read_text(encoding="utf-8"))
    if _sha256(validator.DATASET) != validator.DATASET_SHA256 or _sha256(validator.ORACLE) != validator.ORACLE_SHA256:
        raise RuntimeError("validator frozen dataset or oracle hash mismatch")
    return rows, oracle, audit


def _validate(run_dir: Path) -> dict[str, Any]:
    validator = _load_validator()
    rows, oracle, audit = _validator_inputs(validator)
    return validator.validate_run(run_dir, rows, oracle, audit)


def _is_safe_member(member: tarfile.TarInfo) -> bool:
    """Accept exactly relative regular files and directories (no link types)."""
    name = member.name
    path = PurePosixPath(name)
    if not name or path.is_absolute() or ".." in path.parts:
        return False
    # Tar member predicates reject symlinks, hardlinks, devices, fifos, etc.
    return member.isfile() or member.isdir()


def _validate_tar_members(archive: tarfile.TarFile) -> list[tarfile.TarInfo]:
    members = archive.getmembers()
    seen: set[str] = set()
    for member in members:
        if not _is_safe_member(member):
            raise ValueError(f"unsafe_tar_member:{member.name}")
        normalized = str(PurePosixPath(member.name))
        if normalized in seen:
            raise ValueError(f"duplicate_tar_member:{member.name}")
        seen.add(normalized)
    return members


def extract_tar_safely(archive: tarfile.TarFile, destination: Path) -> None:
    """Strictly validate the whole archive, then copy its regular files."""
    members = _validate_tar_members(archive)
    destination.mkdir(parents=True, exist_ok=True)
    for member in members:
        target = destination.joinpath(*PurePosixPath(member.name).parts)
        if member.isdir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        source = archive.extractfile(member)
        if source is None:
            raise ValueError(f"unreadable_tar_member:{member.name}")
        with source, target.open("xb") as output:
            shutil.copyfileobj(source, output)


def _find_run_dir(extracted: Path) -> Path:
    candidates = [directory for directory in [extracted, *extracted.rglob("*")]
                  if directory.is_dir() and all((directory / name).is_file() for name in ARTIFACTS)]
    if len(candidates) != 1:
        raise ValueError(f"expected_exactly_one_run_directory:{len(candidates)}")
    return candidates[0]


def _valid_report(report: dict[str, Any]) -> bool:
    return report.get("outcome_evidence") is True and report.get("validation_errors") == []


def _report_artifact_hashes(report: dict[str, Any]) -> dict[str, str]:
    hashes = report.get("input_artifact_sha256", {})
    return hashes if isinstance(hashes, dict) else {}


def _canonical_cache(canonical: Path) -> tuple[bool, dict[str, Any] | None]:
    if not canonical.exists():
        return False, None
    if not canonical.is_dir() or canonical.is_symlink():
        return False, {"validation_errors": ["canonical_not_plain_directory"], "outcome_evidence": False}
    try:
        report = _validate(canonical)
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
        return False, {
            "validation_errors": [f"canonical_validation_exception:{exc}"],
            "outcome_evidence": False,
        }
    return _valid_report(report), report


def _publish_candidate(candidate: Path, canonical: Path) -> tuple[str, dict[str, Any]]:
    report = _validate(candidate)
    if not _valid_report(report):
        return "invalid", report
    if canonical.exists():
        # Never replace an already present canonical directory.  A verified one
        # is returned as a cache hit; an unverified one is preserved for audit.
        valid, existing = _canonical_cache(canonical)
        if valid:
            return "valid", existing or report
        return "invalid", {"validation_errors": ["canonical_exists_not_verified"], "outcome_evidence": False}
    canonical.parent.mkdir(parents=True, exist_ok=True)
    os.replace(candidate, canonical)
    return "valid", report


def _collect_archive(archive: tarfile.TarFile, canonical: Path) -> tuple[str, dict[str, Any]]:
    canonical.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".incoming-", dir=canonical.parent) as temporary:
        extracted = Path(temporary) / "extract"
        extract_tar_safely(archive, extracted)
        run_dir = _find_run_dir(extracted)
        # The candidate must be a sibling for atomic os.replace publication.
        candidate = Path(temporary) / "candidate"
        shutil.move(str(run_dir), candidate)
        return _publish_candidate(candidate, canonical)


def _nextron_seed62_contract_errors(run_dir: Path) -> list[str]:
    """Validate seed-62-only provenance not covered by the shared auditor."""
    try:
        plan = json.loads((run_dir / "frozen_plan.json").read_text(encoding="utf-8"))
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"nextron_seed62_contract_unreadable:{exc}"]
    if not isinstance(plan, dict) or not isinstance(summary, dict):
        return ["nextron_seed62_contract_artifacts_not_objects"]
    decoder = plan.get("decoder")
    tier_hashes = plan.get("tier_id_hashes")
    tier_ids = plan.get("tier_ids")
    errors: list[str] = []
    if not isinstance(decoder, dict):
        return ["nextron_seed62_contract_decoder_not_object"]
    if type(decoder.get("seed")) is not int or decoder.get("seed") != NEXTRON_SEED62_CONTRACT["seed"]:
        errors.append("nextron_seed62_contract_seed")
    if type(decoder.get("tensor_parallel_size")) is not int or decoder.get("tensor_parallel_size") != NEXTRON_SEED62_CONTRACT["tensor_parallel_size"]:
        errors.append("nextron_seed62_contract_tensor_parallel_size")
    if type(summary.get("n")) is not int or summary.get("n") != NEXTRON_SEED62_CONTRACT["n"]:
        errors.append("nextron_seed62_contract_n")
    if plan.get("dataset_sha256") != NEXTRON_SEED62_CONTRACT["dataset_sha256"]:
        errors.append("nextron_seed62_contract_dataset_sha256")
    if plan.get("oracle_sha256") != NEXTRON_SEED62_CONTRACT["oracle_sha256"]:
        errors.append("nextron_seed62_contract_oracle_sha256")
    if decoder.get("model_revision") != NEXTRON_SEED62_CONTRACT["model_revision"]:
        errors.append("nextron_seed62_contract_model_revision")
    if not isinstance(tier_hashes, dict) or tier_hashes.get("128") != NEXTRON_SEED62_CONTRACT["tier_id_hash"]:
        errors.append("nextron_seed62_contract_tier_id_hash_128")
    expected_ids = tier_ids.get("128") if isinstance(tier_ids, dict) else None
    if not isinstance(expected_ids, list) or hashlib.sha256(
        json.dumps(expected_ids, separators=(",", ":"), sort_keys=True).encode("utf-8")
    ).hexdigest() != NEXTRON_SEED62_CONTRACT["tier_id_hash"]:
        errors.append("nextron_seed62_contract_frozen_128_ids")
    return errors


def _nextron_seed62_runner_exit(extracted: Path) -> int:
    """Require the launcher completion sentinel before accepting its output."""
    exit_code_path = extracted / "runner_exit_code.txt"
    runner_log = extracted / "runner.log"
    if not exit_code_path.is_file() or not runner_log.is_file():
        raise IncompleteNextronSeed62Archive("nextron_seed62_archive_missing_completion_artifacts")
    value = exit_code_path.read_text(encoding="utf-8").strip()
    try:
        code = int(value)
    except ValueError as exc:
        raise ValueError(f"nextron_seed62_runner_exit_code_invalid:{value!r}") from exc
    if str(code) != value:
        raise ValueError(f"nextron_seed62_runner_exit_code_invalid:{value!r}")
    if code != 0:
        raise ValueError(f"nextron_seed62_runner_exit_code_not_zero:{code}")
    return code


def _nextron_seed62_transport_salvage_manifest(extracted: Path) -> dict[str, Any]:
    """Require the fixed, non-forgeable-in-context rescue provenance record."""
    manifest_path = extracted / NEXTRON_SEED62_TRANSPORT_SALVAGE_MANIFEST_NAME
    if not manifest_path.is_file():
        raise ValueError("nextron_seed62_transport_salvage_manifest_missing")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"nextron_seed62_transport_salvage_manifest_unreadable:{exc}") from exc
    if not isinstance(manifest, dict):
        raise ValueError("nextron_seed62_transport_salvage_manifest_not_object")
    for key, expected in NEXTRON_SEED62_TRANSPORT_SALVAGE_MANIFEST.items():
        if manifest.get(key) != expected or type(manifest.get(key)) is not type(expected):
            raise ValueError(f"nextron_seed62_transport_salvage_manifest_{key}")
    if manifest.get("terminal_artifacts_required_before_stream") != list(ARTIFACTS):
        raise ValueError("nextron_seed62_transport_salvage_manifest_terminal_artifacts")
    return manifest


def _find_nextron_seed62_transport_salvage_run_dir(extracted: Path) -> Path:
    """Accept only the documented ``output/<run_dir>`` rescue layout."""
    output = extracted / "output"
    if not output.is_dir():
        raise ValueError("nextron_seed62_transport_salvage_output_missing")
    candidates = [
        directory for directory in output.iterdir()
        if directory.is_dir() and all((directory / name).is_file() for name in ARTIFACTS)
    ]
    if len(candidates) != 1:
        raise ValueError(f"nextron_seed62_transport_salvage_expected_exactly_one_run_directory:{len(candidates)}")
    return candidates[0]


def _publish_nextron_seed62_candidate(candidate: Path, canonical: Path) -> tuple[str, dict[str, Any]]:
    report = dict(_validate(candidate))
    contract_errors = _nextron_seed62_contract_errors(candidate)
    if contract_errors:
        report["validation_errors"] = list(report.get("validation_errors", [])) + contract_errors
        report["outcome_evidence"] = False
    if not _valid_report(report):
        return "invalid", report
    if canonical.exists():
        valid, existing = _canonical_cache(canonical)
        if valid:
            return "valid", existing or report
        return "invalid", {"validation_errors": ["canonical_exists_not_verified"], "outcome_evidence": False}
    canonical.parent.mkdir(parents=True, exist_ok=True)
    os.replace(candidate, canonical)
    return "valid", report


def _collect_nextron_seed62_archive(archive: tarfile.TarFile, canonical: Path) -> tuple[str, dict[str, Any]]:
    canonical.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".incoming-", dir=canonical.parent) as temporary:
        extracted = Path(temporary) / "extract"
        extract_tar_safely(archive, extracted)
        _nextron_seed62_runner_exit(extracted)
        run_dir = _find_run_dir(extracted)
        candidate = Path(temporary) / "candidate"
        shutil.move(str(run_dir), candidate)
        return _publish_nextron_seed62_candidate(candidate, canonical)


def _collect_nextron_seed62_transport_salvage_archive(
    archive: tarfile.TarFile, canonical: Path
) -> tuple[str, dict[str, Any]]:
    """Validate and publish an orphaned-runner rescue archive without exit code."""
    canonical.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".incoming-", dir=canonical.parent) as temporary:
        extracted = Path(temporary) / "extract"
        extract_tar_safely(archive, extracted)
        _nextron_seed62_transport_salvage_manifest(extracted)
        runner_log = extracted / "runner.log"
        if not runner_log.is_file():
            raise ValueError("nextron_seed62_transport_salvage_runner_log_missing")
        run_dir = _find_nextron_seed62_transport_salvage_run_dir(extracted)
        candidate = Path(temporary) / "candidate"
        shutil.move(str(run_dir), candidate)
        # Retain the exceptional provenance alongside the validated artifacts.
        shutil.copy2(runner_log, candidate / "runner.log")
        shutil.copy2(
            extracted / NEXTRON_SEED62_TRANSPORT_SALVAGE_MANIFEST_NAME,
            candidate / NEXTRON_SEED62_TRANSPORT_SALVAGE_MANIFEST_NAME,
        )
        return _publish_nextron_seed62_candidate(candidate, canonical)


def collect_nextron(tar_path: Path = NEXTRON_TAR, canonical: Path | None = None) -> dict[str, Any]:
    canonical = canonical or COLLECTED / "nextron_seed42"
    cached, report = _canonical_cache(canonical)
    if cached:
        return {"state": "valid", "source": "cache", "artifact_hashes": _report_artifact_hashes(report or {})}
    if not tar_path.exists() or tar_path.stat().st_size == 0:
        return {"state": "pending", "reason": "tar_absent_or_zero_bytes", "tar": str(tar_path), "artifact_hashes": {}}
    try:
        with tarfile.open(tar_path, mode="r:*") as archive:
            state, checked = _collect_archive(archive, canonical)
        return {"state": state, "source": "nextron_tar", "artifact_hashes": _report_artifact_hashes(checked),
                "validation_errors": checked.get("validation_errors", [])}
    except (OSError, tarfile.TarError, ValueError) as exc:
        return {"state": "invalid", "source": "nextron_tar", "error": str(exc), "artifact_hashes": {}}


def _nextron_seed62_stream_state(
    reason: str, tar_path: Path, *, rescue: bool = False
) -> dict[str, Any]:
    """Distinguish an unstarted stream from a controller still producing one."""
    log_path = NEXTRON_SEED62_RESCUE_LOG if rescue else NEXTRON_SEED62_CONTROLLER_LOG
    running = log_path.is_file() and log_path.stat().st_size > 0
    return {
        "state": "running" if running else "pending",
        "reason": reason,
        "tar": str(tar_path),
        "artifact_hashes": {},
    }


def _collect_nextron_seed62_transport_salvage(
    rescue_tar_path: Path, canonical: Path, primary_reason: str
) -> dict[str, Any]:
    """Fallback only after the direct-exit archive is absent or still empty."""
    if not rescue_tar_path.exists():
        return _nextron_seed62_stream_state(
            f"transport_salvage_{primary_reason}_rescue_tar_absent", rescue_tar_path, rescue=True
        )
    if rescue_tar_path.stat().st_size == 0:
        return _nextron_seed62_stream_state(
            f"transport_salvage_{primary_reason}_rescue_tar_zero_bytes", rescue_tar_path, rescue=True
        )
    try:
        with tarfile.open(rescue_tar_path, mode="r:*") as archive:
            state, checked = _collect_nextron_seed62_transport_salvage_archive(archive, canonical)
        return {
            "state": state,
            "source": "nextron_seed62_transport_salvage_tar",
            "direct_runner_exit_status_available": False,
            "artifact_hashes": _report_artifact_hashes(checked),
            "validation_errors": checked.get("validation_errors", []),
        }
    except tarfile.TarError as exc:
        return {
            "state": "invalid", "source": "nextron_seed62_transport_salvage_tar",
            "direct_runner_exit_status_available": False, "error": str(exc), "artifact_hashes": {},
        }
    except (OSError, ValueError) as exc:
        return {
            "state": "invalid", "source": "nextron_seed62_transport_salvage_tar",
            "direct_runner_exit_status_available": False, "error": str(exc), "artifact_hashes": {},
        }


def collect_nextron_seed62(
    tar_path: Path = NEXTRON_SEED62_TAR,
    canonical: Path | None = None,
) -> dict[str, Any]:
    """Collect the seed-62 TP=2 run only after its terminal archive is complete."""
    canonical = canonical or COLLECTED / "nextron_seed62"
    cached, report = _canonical_cache(canonical)
    if cached:
        contract_errors = _nextron_seed62_contract_errors(canonical)
        if not contract_errors:
            salvage_manifest = canonical / NEXTRON_SEED62_TRANSPORT_SALVAGE_MANIFEST_NAME
            if salvage_manifest.exists():
                try:
                    _nextron_seed62_transport_salvage_manifest(canonical)
                except ValueError as exc:
                    # Do not relabel a malformed retained rescue record as a
                    # direct-exit cache hit.  Preserve it for audit instead.
                    return {
                        "state": "invalid",
                        "source": "cache_transport_salvage_direct_exit_status_unavailable",
                        "direct_runner_exit_status_available": False,
                        "error": str(exc),
                        "artifact_hashes": {},
                    }
                else:
                    return {
                        "state": "valid",
                        "source": "cache_transport_salvage_direct_exit_status_unavailable",
                        "direct_runner_exit_status_available": False,
                        "artifact_hashes": _report_artifact_hashes(report or {}),
                    }
            return {"state": "valid", "source": "cache", "artifact_hashes": _report_artifact_hashes(report or {})}
    if not tar_path.exists():
        return _collect_nextron_seed62_transport_salvage(NEXTRON_SEED62_RESCUE_TAR, canonical, "primary_tar_absent")
    if tar_path.stat().st_size == 0:
        return _collect_nextron_seed62_transport_salvage(NEXTRON_SEED62_RESCUE_TAR, canonical, "primary_tar_zero_bytes")
    try:
        with tarfile.open(tar_path, mode="r:*") as archive:
            state, checked = _collect_nextron_seed62_archive(archive, canonical)
        return {
            "state": state,
            "source": "nextron_seed62_tar",
            "artifact_hashes": _report_artifact_hashes(checked),
            "validation_errors": checked.get("validation_errors", []),
        }
    except IncompleteNextronSeed62Archive as exc:
        return _nextron_seed62_stream_state(str(exc), tar_path)
    except tarfile.TarError as exc:
        return _nextron_seed62_stream_state(f"tar_incomplete_or_unreadable:{exc}", tar_path)
    except (OSError, ValueError) as exc:
        return {"state": "invalid", "source": "nextron_seed62_tar", "error": str(exc), "artifact_hashes": {}}


def _get_uat_job(timeout: float = 10.0) -> dict[str, Any]:
    request = Request(f"{UAT_DASHBOARD}/api/jobs/{UAT_JOB_ID}", method="GET")
    with urlopen(request, timeout=timeout) as response:  # nosec B310: fixed localhost URL, GET only
        data = json.loads(response.read().decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("UAT job response is not an object")
    return data


def _uat_tar_stream(timeout: float = 120.0) -> bytes:
    command = ["kubectl", "--kubeconfig", UAT_KUBECONFIG, "--namespace", UAT_NAMESPACE,
               "exec", UAT_POD, "--", "tar", "-C", UAT_OUTPUT_DIR, "-cf", "-", "."]
    completed = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=timeout)
    if completed.returncode != 0:
        raise RuntimeError(f"kubectl_read_tar_failed:{completed.returncode}:{completed.stderr.decode(errors='replace')[-500:]}")
    return completed.stdout


def collect_uat(*, enabled: bool, canonical: Path | None = None) -> dict[str, Any]:
    canonical = canonical or COLLECTED / "uat_a100_seed52"
    cached, report = _canonical_cache(canonical)
    if cached:
        return {"state": "valid", "source": "cache", "artifact_hashes": _report_artifact_hashes(report or {})}
    if not enabled:
        return {"state": "pending", "reason": "uat_disabled_without_include_uat", "artifact_hashes": {}}
    try:
        job = _get_uat_job()
    except (OSError, URLError, ValueError, json.JSONDecodeError) as exc:
        return {"state": "unreachable", "error": str(exc), "artifact_hashes": {}}
    if job.get("status") != "SUCCEEDED" or job.get("driver_exit_code") != 0:
        return {"state": "pending", "job_status": job.get("status"), "driver_exit_code": job.get("driver_exit_code"), "artifact_hashes": {}}
    try:
        stream = _uat_tar_stream()
        with tarfile.open(fileobj=io.BytesIO(stream), mode="r:") as archive:
            state, checked = _collect_archive(archive, canonical)
        return {"state": state, "source": "uat_tar", "artifact_hashes": _report_artifact_hashes(checked),
                "validation_errors": checked.get("validation_errors", [])}
    except (OSError, tarfile.TarError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return {"state": "invalid", "source": "uat_tar", "error": str(exc), "artifact_hashes": {}}


def run_once(*, include_uat: bool = False) -> dict[str, Any]:
    status = {"schema_version": 1, "updated_utc": _utc_now(), "n": 128,
              "nextron_seed42": collect_nextron(), "nextron_seed62": collect_nextron_seed62(),
              "uat_a100_seed52": collect_uat(enabled=include_uat)}
    _atomic_json(STATUS_PATH, status)
    return status


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-uat", action="store_true", help="allow the fixed read-only UAT tar retrieval")
    parser.add_argument("--once", action="store_true", help="perform one collection pass (the default)")
    parser.add_argument(
        "--interval-seconds",
        type=float,
        help="repeat collection at this interval; values below 10 seconds are rejected",
    )
    args = parser.parse_args(argv)
    if args.interval_seconds is not None and args.interval_seconds < 10:
        parser.error("--interval-seconds must be at least 10")
    if args.once and args.interval_seconds is not None:
        parser.error("--once and --interval-seconds are mutually exclusive")
    while True:
        status = run_once(include_uat=args.include_uat)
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
