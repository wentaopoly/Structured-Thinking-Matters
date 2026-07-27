#!/usr/bin/env python3
"""Outcome-blind contracts plus an opt-in, loopback-only Ray capture CLI.

The selector accepts only structural projections, never outcome-bearing trees.
The CLI is restricted to exact local Ray Job REST paths; it contains no
credentials and is not invoked during offline selection or finalization.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import tempfile
import tarfile
import urllib.request
import urllib.parse
import urllib.error
import re
import email.utils
import sys
from pathlib import Path
from typing import Any, Callable, Mapping

ROOT = Path(__file__).resolve().parents[1]
# Keep the documented ``python -m scripts...`` invocation preferred, while
# making this security-sensitive verifier behave identically when executed by
# its absolute path.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import rebuttal_terminal_evidence_20260727 as core
from scripts import capture_rebuttal_ray_terminal_20260727 as terminal_capture
from scripts.gold_cpdag_seed52_speculative_race_protocol_20260726 import (
    A100, H100, DATASET_SHA256, FROZEN_128_IDS_SHA256, MODEL_REVISION,
    ORACLE_SHA256, RACE_ID,
)

AMENDMENT = ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/GOLD_SEED52_SYMMETRIC_RACE_V4_PREQUERY_AMENDMENT_20260727.md"
POSTFREEZE = ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/gold_seed52_postfreeze_both_running_observation_20260727T072018Z.json"
AMENDMENT_SHA256 = "a1e4e0c6bf586ebc3bf6d208e8da298712480fd932e9af1cbc6282d11cae6242"
POSTFREEZE_SHA256 = "7011977f090574318c705739b0ee3210fc95493a49580c7dc15d14e5a26fcca2"
MAPPING_SHA256 = "a9979120f0c11ba0b64905965afa9a0eef68f1dfcfc0d7142d2e2068e7f97c34"
SCHEMA = "gold-seed52-symmetric-race/v4"
CERT_SCHEMA = "gold-seed52-symmetric-selector-certificate/v4"
PROOF_SCHEMA = "gold-seed52-symmetric-candidate-proof/v1"
CLOCK_SKEW_MS = 30_000
TERMINAL = frozenset(("SUCCEEDED", "FAILED", "STOPPED"))
LIVE = frozenset(("RUNNING", "PENDING"))
REQUIRED_FILES = frozenset(("frozen_plan.json", "results.json", "summary.json", "tier_decision.json", "runner_exit.json"))
FROZEN_LAUNCHES = {
    "a100": ("experiments/rebuttal_20260726/gold_decomposition/gold-cpdag-decomposition-a100-seed52-20260726-v3.launch.json", "d8322e4353deb1522733e13ecafe9183071d8f92c787c133d6d908130677b7e1"),
    "h100": ("experiments/rebuttal_20260726/gold_cpdag_decomposition/gold-cpdag-decomposition-h100-seed52-speculative-20260727-v4.launch.json", "bbab45314cb3d0cbca4f7416e9ef24b80d32576fc64e9df4532e2e48bc5d0d59"),
}
FROZEN_RUNNERS = {
    "a100": ("scripts/ray_gold_cpdag_decomposition_a100_seed52_20260726.py", "0bdd79875ddbfaa722799e464fd3fd0b22a9d75308c7395b80a1eaeaf2c82da5"),
    "h100": ("scripts/ray_gold_cpdag_decomposition_h100_seed52_speculative_20260726.py", "cd012ecd196070d9d112fdf5724d20da6b069ac2c931a6614e29c02a5bd8392f"),
}
FROZEN_LAUNCH_EVIDENCE = {
    "a100": ("experiments/rebuttal_20260726/terminal_evidence_20260727/gold_seed52_v4/a100_submission_receipt.json",
             "9843c5e616fa92f2ddb0ca18009262f289ba9cf58aa0f81084935bd64e4c85cc",
             "experiments/rebuttal_20260726/terminal_evidence_20260727/gold_seed52_v4/a100_job_details_capture.json",
             "479e16062e5be8cdddb1ac158db95233272288c4232404a809b71483a3937b81"),
    "h100": ("experiments/rebuttal_20260726/terminal_evidence_20260727/gold_seed52_v4/h100_submission_receipt.json",
             "6aaf00f806430667186badf003d0803b90d996d55e2194fb668da1883a6c7f48",
             "experiments/rebuttal_20260726/terminal_evidence_20260727/gold_seed52_v4/h100_job_details_capture.json",
             "7905a350361ad4076626b237e1a4d6ae417d6330b7782639c3eea3e6e885e954"),
}
DEFAULT_EVIDENCE_ROOT = ROOT / "experiments/rebuttal_20260726/terminal_evidence_20260727"


def _hash_bytes(data: bytes) -> str:
    return core.sha256_hex(data)


def _hash_file(path: Path) -> str:
    return _hash_bytes(path.read_bytes())


def _sha(value: Any, label: str) -> str:
    if not isinstance(value, str) or len(value) != 64:
        raise core.EvidenceError(label + " must be SHA256")
    try:
        int(value, 16)
    except ValueError as exc:
        raise core.EvidenceError(label + " must be SHA256") from exc
    return value


def _exact(value: Any, keys: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        raise core.EvidenceError(label + " schema mismatch")
    return dict(value)


def _contract(role: str) -> dict[str, Any]:
    if role == "a100": return A100
    if role == "h100": return H100
    raise core.EvidenceError("unknown race role")


def _canonical_immutable(path: Path, expected: str, label: str) -> str:
    if _hash_file(path) != expected:
        raise core.EvidenceError(label + " hash changed")
    return expected


def _metadata(role: str) -> dict[str, str]:
    c = _contract(role)
    base = {"campaign": c["campaign"], "accelerator": c["hardware"], "seed": "52",
            "model_revision": MODEL_REVISION, "dataset_sha256": DATASET_SHA256,
            "oracle_sha256": ORACLE_SHA256}
    if role == "a100":
        return base | {"sample_policy": "fixed_smoke16_then_tier128_no_outcome_selection"}
    return base | {"race_id": RACE_ID, "tensor_parallel_size": "1",
                   "source_campaign": A100["campaign"], "source_submission_id": A100["submission_id"],
                   "s3_run_prefix": H100["s3_prefix"]}


def _frozen_launch_inputs(role: str) -> tuple[dict[str, Any], dict[str, Any]]:
    receipt_path, receipt_hash, details_path, details_hash = FROZEN_LAUNCH_EVIDENCE[role]
    _canonical_immutable(ROOT / receipt_path, receipt_hash, "frozen receipt")
    _canonical_immutable(ROOT / details_path, details_hash, "frozen job-details capture")
    return (core.strict_json_load_path(ROOT / receipt_path, require_object=True),
            core.strict_json_load_path(ROOT / details_path, require_object=True))


def unwrap_job_details_capture(value: Mapping[str, Any]) -> dict[str, Any]:
    """Verify a CLI capture wrapper and return the authoritative raw details."""
    value = _exact(value, {"schema_version", "role", "submission_id", "mapping_sha256", "request_started_utc", "request_finished_utc", "server_date_utc", "nonce", "no_cache_headers", "response_headers", "raw_sha256", "raw_bytes_utf8"}, "job-details capture")
    if value["schema_version"] != "gold-seed52-job-details-capture/v2": raise core.EvidenceError("job-details capture schema")
    started, finished = core.utc_to_ms(value["request_started_utc"]), core.utc_to_ms(value["request_finished_utc"])
    if started > finished or value["mapping_sha256"] != MAPPING_SHA256: raise core.EvidenceError("job-details capture time/mapping")
    if value["server_date_utc"] is not None: core.utc_to_ms(value["server_date_utc"])
    if value["no_cache_headers"] != {"Cache-Control": "no-cache", "Pragma": "no-cache"} or not isinstance(value["nonce"], str): raise core.EvidenceError("job-details capture cache proof")
    raw_bytes = value["raw_bytes_utf8"].encode("utf-8")
    if _hash_bytes(raw_bytes) != value["raw_sha256"]: raise core.EvidenceError("job-details capture raw mismatch")
    raw = core.strict_json_loads(raw_bytes, require_object=True)
    if raw.get("submission_id") != value["submission_id"]: raise core.EvidenceError("job-details capture identity mismatch")
    if value["role"] not in ("a100", "h100") or value["submission_id"] != _contract(value["role"])["submission_id"]: raise core.EvidenceError("job-details capture role/submission")
    uri = raw.get("runtime_env", {}).get("working_dir") if isinstance(raw.get("runtime_env"), dict) else None
    if not isinstance(uri, str) or not re.fullmatch(r"gcs://_ray_pkg_[0-9a-f]{16,64}\.zip", uri):
        raise core.EvidenceError("unverifiable Ray code-package URI")
    package = re.fullmatch(r"gcs://_ray_pkg_([0-9a-f]{16,64})\.zip", uri)
    raw = dict(raw); raw["ray_package_id"] = package.group(1); raw["working_dir_uri_sha256"] = _hash_bytes(uri.encode())
    return raw


def normalize_terminal(raw: Mapping[str, Any], role: str) -> dict[str, Any]:
    """Normalize an exact raw Ray GET; no job-name inference is permitted."""
    c = _contract(role)
    if not isinstance(raw, dict) or raw.get("submission_id") != c["submission_id"]:
        raise core.EvidenceError("terminal exact submission identity mismatch")
    if raw.get("status") != "SUCCEEDED" or type(raw.get("driver_exit_code")) is not int or raw["driver_exit_code"] != 0:
        raise core.EvidenceError("terminal is not successful zero-exit")
    for name in ("start_time", "end_time"):
        if type(raw.get(name)) is not int or not core.MIN_EPOCH_MS <= raw[name] <= core.MAX_EPOCH_MS:
            raise core.EvidenceError("terminal authoritative time invalid")
    if raw["start_time"] > raw["end_time"]:
        raise core.EvidenceError("terminal times reversed")
    metadata = raw.get("metadata")
    wanted = _metadata(role)
    if not isinstance(metadata, dict) or any(metadata.get(k) != v for k, v in wanted.items()):
        raise core.EvidenceError("terminal metadata proof mismatch")
    return {"schema_version": "gold-seed52-terminal/v4", "role": role,
            "submission_id": c["submission_id"], "status": "SUCCEEDED", "driver_exit_code": 0,
            "start_time_ms": raw["start_time"], "end_time_ms": raw["end_time"],
            "raw_terminal_sha256": core.canonical_hash(raw)}


def terminal_from_capture(value: Mapping[str, Any], role: str, evidence_root: Path | None = None) -> dict[str, Any]:
    """Extract an exact raw terminal from a durable v4 terminal wrapper."""
    if isinstance(value, dict) and value.get("schema_version") == "gold-seed52-terminal-capture/v2":
        wrapped = _exact(value, {"schema_version", "role", "submission_id", "mapping_sha256", "raw_sha256", "raw_bytes_utf8"}, "terminal capture")
        if wrapped["role"] != role or wrapped["submission_id"] != _contract(role)["submission_id"] or wrapped["mapping_sha256"] != MAPPING_SHA256:
            raise core.EvidenceError("terminal capture identity mismatch")
        data = wrapped["raw_bytes_utf8"].encode()
        if _hash_bytes(data) != wrapped["raw_sha256"]: raise core.EvidenceError("terminal capture raw mismatch")
        return normalize_terminal(core.strict_json_loads(data, require_object=True), role)
    if isinstance(value, dict) and value.get("schema_version") == core.CAPTURE_SCHEMA_VERSION:
        if evidence_root is None: raise core.EvidenceError("terminal-capture/v1 requires evidence root")
        if value.get("mapping_sha256") != MAPPING_SHA256 or value.get("submission_id") != _contract(role)["submission_id"]:
            raise core.EvidenceError("terminal-capture/v1 identity mismatch")
        response_hash = value.get("response_sha256"); _sha(response_hash, "terminal capture response")
        response_path = value.get("response_path")
        if response_path != "raw/" + response_hash + ".json": raise core.EvidenceError("terminal-capture/v1 raw path mismatch")
        raw = core.verify_content_addressed_file(evidence_root / response_path, response_hash)
        normalized = normalize_terminal(core.strict_json_loads(raw, require_object=True), role)
        projected = value.get("projected_terminal")
        if not isinstance(projected, dict) or projected.get("submission_id") != normalized["submission_id"] or projected.get("end_time_ms") != normalized["end_time_ms"] or projected.get("native_driver_exit") != 0:
            raise core.EvidenceError("terminal-capture/v1 projected terminal mismatch")
        return normalized
    # ``capture-observation`` is also an exact, durable Ray response.  It is
    # admissible *only* when its authoritative body is a successful terminal;
    # normalize_observation performs the wrapper/cache/body checks and
    # normalize_terminal performs the independent terminal checks.
    if isinstance(value, dict) and value.get("schema_version") == "gold-seed52-exact-observation/v2":
        observed = normalize_observation(value, role)
        if observed["state"] in LIVE:
            raise core.EvidenceError("live observation cannot be terminal evidence")
        return normalize_terminal(core.strict_json_loads(observed["raw_bytes_utf8"].encode("utf-8"), require_object=True), role)
    return normalize_terminal(value, role)


def validate_launch_proof(role: str, launch: Mapping[str, Any], receipt: Mapping[str, Any],
                          job_details: Mapping[str, Any], mapping_sha256: str) -> dict[str, Any]:
    """Bind a receipt and authoritative details to one exact frozen identity."""
    c = _contract(role); _sha(mapping_sha256, "mapping_sha256")
    fixed_receipt, fixed_capture = _frozen_launch_inputs(role)
    fixed_details = unwrap_job_details_capture(fixed_capture)
    # The receipt/details are historical, role-specific evidence, never
    # caller-selected corroboration.  Accepting an equivalent self-made object
    # would let a forged package/entrypoint piggyback on a valid launch.
    if dict(receipt) != fixed_receipt or dict(job_details) != fixed_details:
        raise core.EvidenceError("receipt/job-details are not the frozen role evidence")
    if mapping_sha256 != MAPPING_SHA256: raise core.EvidenceError("wrong frozen UAT mapping")
    if not isinstance(launch, dict) or not isinstance(launch.get("job"), dict) or launch["job"].get("submission_id") != c["submission_id"]:
        raise core.EvidenceError("launch does not bind exact submission")
    job = launch.get("job", {})
    if job.get("hardware", job.get("accelerator")) != c["hardware"] or job.get("tensor_parallel_size") != 1:
        raise core.EvidenceError("launch hardware/TP mismatch")
    if role == "a100" and launch.get("sample_policy", {}).get("fixed_tier") != 128:
        raise core.EvidenceError("launch does not bind fixed n=128")
    if role == "a100" and job.get("seed") != 52:
        raise core.EvidenceError("A100 launch seed mismatch")
    if role == "h100" and (job.get("metadata", {}).get("seed") != "52" or job.get("metadata", {}).get("tensor_parallel_size") != "1"):
        raise core.EvidenceError("H100 launch seed/TP mismatch")
    receipt = _exact(receipt, {"schema_version", "submission_id", "mapping_sha256", "launch_path", "launch_file_sha256", "launch_sha256", "job_details_sha256"}, "submission receipt")
    if receipt["schema_version"] != "gold-seed52-submission-receipt/v1" or receipt["submission_id"] != c["submission_id"] or receipt["mapping_sha256"] != mapping_sha256:
        raise core.EvidenceError("receipt identity mismatch")
    for k in ("launch_file_sha256", "launch_sha256", "job_details_sha256"): _sha(receipt[k], k)
    expected_path, expected_file_hash = FROZEN_LAUNCHES[role]
    if receipt["launch_path"] != expected_path or receipt["launch_file_sha256"] != expected_file_hash or _hash_file(ROOT / expected_path) != expected_file_hash:
        raise core.EvidenceError("frozen launch file proof mismatch")
    runner_path, runner_hash = FROZEN_RUNNERS[role]
    if not isinstance(launch.get("source_hashes"), dict) or launch["source_hashes"].get(runner_path) != runner_hash or _hash_file(ROOT / runner_path) != runner_hash:
        raise core.EvidenceError("frozen runner source proof mismatch")
    if receipt["launch_sha256"] != core.canonical_hash(launch) or receipt["job_details_sha256"] != core.canonical_hash(job_details):
        raise core.EvidenceError("receipt content binding mismatch")
    if not isinstance(job_details, dict) or job_details.get("submission_id") != c["submission_id"]:
        raise core.EvidenceError("job details exact identity mismatch")
    if not isinstance(job_details.get("entrypoint"), str) or not job_details["entrypoint"]:
        raise core.EvidenceError("job details missing entrypoint")
    env, meta = job_details.get("runtime_env"), job_details.get("metadata")
    if not isinstance(env, dict) or not isinstance(env.get("working_dir"), str) or not env["working_dir"]:
        raise core.EvidenceError("job details missing immutable code package")
    _sha(job_details.get("working_dir_uri_sha256"), "job details working-dir URI")
    if job_details["working_dir_uri_sha256"] != _hash_bytes(env["working_dir"].encode()):
        raise core.EvidenceError("job details working-dir URI hash mismatch")
    if not isinstance(job_details.get("ray_package_id"), str) or not re.fullmatch(r"[0-9a-f]{16,64}", job_details["ray_package_id"]):
        raise core.EvidenceError("job details Ray package ID")
    if not isinstance(meta, dict) or any(meta.get(k) != v for k, v in _metadata(role).items()):
        raise core.EvidenceError("job details metadata mismatch")
    if runner_path not in job_details["entrypoint"]:
        raise core.EvidenceError("job details entrypoint does not execute frozen runner")
    if job_details.get("runtime_env") != fixed_details.get("runtime_env"):
        raise core.EvidenceError("job details runtime environment is not frozen")
    return {"role": role, "submission_id": c["submission_id"], "mapping_sha256": mapping_sha256,
            "launch_sha256": receipt["launch_sha256"], "receipt_sha256": core.canonical_hash(receipt),
            "job_details_sha256": receipt["job_details_sha256"]}


def structural_projection_from_manifest(role: str, manifest: list[Mapping[str, Any]], files: Mapping[str, bytes]) -> dict[str, Any]:
    """Build the only artifact input permitted to selection.

    Only ``frozen_plan`` and sparse ``runner_exit`` bytes may be supplied.
    The outcome-bearing result, summary, and tier-decision bytes are neither
    accepted nor opened before selection.
    """
    if not isinstance(manifest, list) or not isinstance(files, Mapping): raise core.EvidenceError("bad artifact inputs")
    entries = {str(x.get("path")): x for x in manifest if isinstance(x, Mapping)}
    names = {Path(k).name for k in entries}
    if not REQUIRED_FILES.issubset(names): raise core.EvidenceError("required artifact names absent")
    if set(files) - {p for p in files if Path(p).name in {"frozen_plan.json", "runner_exit.json"}}:
        raise core.EvidenceError("outcome-bearing artifact bytes are forbidden before selection")
    selected: dict[str, bytes] = {}
    for name in ("frozen_plan.json", "runner_exit.json"):
        hits = [p for p in entries if Path(p).name == name]
        if len(hits) != 1 or hits[0] not in files: raise core.EvidenceError("ambiguous required artifact")
        item = entries[hits[0]]; data = files[hits[0]]
        if item.get("type") != "file" or type(item.get("size")) is not int or item["size"] != len(data) or item.get("sha256") != _hash_bytes(data):
            raise core.EvidenceError("artifact manifest/file mismatch")
        selected[name] = data
    try:
        plan, exit_record = (json.loads(selected[n]) for n in ("frozen_plan.json", "runner_exit.json"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise core.EvidenceError("structural JSON parse failed") from exc
    if not all(isinstance(v, dict) for v in (plan, exit_record)): raise core.EvidenceError("structural JSON object required")
    ids = plan.get("tier_ids", {}).get("128") if isinstance(plan.get("tier_ids"), dict) else None
    if not isinstance(ids, list) or len(ids) != 128 or len(set(ids)) != 128 or core.canonical_hash(ids) != FROZEN_128_IDS_SHA256:
        raise core.EvidenceError("fixed ordered 128-ID projection mismatch")
    if type(exit_record.get("returncode")) is not int or exit_record["returncode"] != 0: raise core.EvidenceError("runner sparse exit mismatch")
    finished = exit_record.get("finished_utc")
    if finished is not None: core.utc_to_ms(finished)
    return {"schema_version": "gold-seed52-structural-projection/v4", "role": role,
            "artifact_root_sha256": core.canonical_hash(manifest), "required_files": sorted(REQUIRED_FILES),
            "file_sha256": {n: _hash_bytes(selected[n]) for n in sorted(selected)},
            "n": 128, "ordered_ids_sha256": FROZEN_128_IDS_SHA256,
            "runner_exit_returncode": 0, "finished_utc_format_only": finished}


def _script_sha256() -> str:
    return _hash_file(Path(__file__).resolve())


def candidate_projection(*, role: str, launch_proof: Mapping[str, Any], terminal: Mapping[str, Any], structural: Mapping[str, Any], source_sha256: str | None = None) -> dict[str, Any]:
    """Combine already-normalized typed projections; raw artifacts stay opaque."""
    c = _contract(role)
    # This is deliberately not a caller-controlled provenance declaration.
    # Retain the optional argument only to fail loudly for legacy callers.
    actual_source = _script_sha256()
    if source_sha256 is not None and source_sha256 != actual_source:
        raise core.EvidenceError("candidate source hash is not this verifier")
    if launch_proof.get("role") != role or terminal.get("role") != role or structural.get("role") != role:
        raise core.EvidenceError("candidate projection role mismatch")
    if terminal.get("submission_id") != c["submission_id"] or launch_proof.get("submission_id") != c["submission_id"]:
        raise core.EvidenceError("candidate projection submission mismatch")
    if (terminal.get("status") != "SUCCEEDED" or terminal.get("driver_exit_code") != 0
            or structural.get("schema_version") != "gold-seed52-structural-projection/v4"
            or structural.get("n") != 128 or structural.get("ordered_ids_sha256") != FROZEN_128_IDS_SHA256
            or structural.get("runner_exit_returncode") != 0):
        raise core.EvidenceError("candidate structural eligibility failed")
    value = {"schema_version": SCHEMA, "role": role, "submission_id": c["submission_id"],
             "mapping_sha256": launch_proof.get("mapping_sha256"), "end_time_ms": terminal.get("end_time_ms"),
             "launch_proof_sha256": core.canonical_hash(launch_proof), "terminal_sha256": core.canonical_hash(terminal),
             "structural_sha256": core.canonical_hash(structural), "artifact_root_sha256": structural.get("artifact_root_sha256"),
             "source_sha256": actual_source}
    if value["mapping_sha256"] != MAPPING_SHA256 or type(value["end_time_ms"]) is not int or not isinstance(value["artifact_root_sha256"], str): raise core.EvidenceError("candidate time/mapping mismatch")
    value["candidate_sha256"] = core.canonical_hash(value)
    return value


def _structural_bundle(role: str, manifest: list[Mapping[str, Any]], frozen_plan_bytes: bytes,
                       runner_exit_bytes: bytes) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return the public projection and opaque, outcome-blind proof input."""
    files: dict[str, bytes] = {}
    for entry in manifest:
        if not isinstance(entry, Mapping):
            continue
        path = entry.get("path")
        if isinstance(path, str) and Path(path).name == "frozen_plan.json":
            files[path] = frozen_plan_bytes
        if isinstance(path, str) and Path(path).name == "runner_exit.json":
            files[path] = runner_exit_bytes
    projection = structural_projection_from_manifest(role, manifest, files)
    # These are the only artifact bytes admitted to the proof bundle.  The
    # manifest can bind the other files by hash, but their contents never enter
    # the selector's trust boundary.
    return projection, {"manifest": manifest,
                        "frozen_plan_bytes_utf8": frozen_plan_bytes.decode("utf-8"),
                        "runner_exit_bytes_utf8": runner_exit_bytes.decode("utf-8")}


def _proof_path(evidence_root: Path, proof_sha256: str) -> Path:
    _sha(proof_sha256, "candidate proof sha256")
    return evidence_root / "candidate_proofs" / (proof_sha256 + ".json")


def _admission_path(evidence_root: Path, category: str, submission_id: str) -> Path:
    return evidence_root / category / (_hash_bytes(submission_id.encode("utf-8")) + ".json")


def _admitted_tar_bytes(raw_tar: bytes, manifest: list[Mapping[str, Any]]) -> tuple[bytes, bytes]:
    """Read only the two permitted structural files from an already-hashed tar."""
    wanted: dict[str, bytes] = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:*") as archive:
            for member in archive.getmembers():
                if not member.isfile() or Path(member.name).name not in {"frozen_plan.json", "runner_exit.json"}:
                    continue
                if Path(member.name).name in wanted:
                    raise core.EvidenceError("duplicate structural tar member")
                stream = archive.extractfile(member)
                if stream is None:
                    raise core.EvidenceError("cannot read structural tar member")
                wanted[Path(member.name).name] = stream.read()
    except (tarfile.TarError, EOFError) as exc:
        raise core.EvidenceError("invalid admitted raw tar") from exc
    entries = {str(x.get("path")): x for x in manifest if isinstance(x, Mapping)}
    selected: list[bytes] = []
    for name in ("frozen_plan.json", "runner_exit.json"):
        paths = [p for p in entries if Path(p).name == name]
        if len(paths) != 1 or name not in wanted:
            raise core.EvidenceError("admitted tar structural member missing/ambiguous")
        item, data = entries[paths[0]], wanted[name]
        if item.get("type") != "file" or item.get("size") != len(data) or item.get("sha256") != _hash_bytes(data):
            raise core.EvidenceError("admitted tar structural member hash mismatch")
        selected.append(data)
    return selected[0], selected[1]


def _load_admitted_evidence_unchecked(evidence_root: Path, role: str) -> dict[str, Any]:
    """Load the immutable admission chain by fixed submission-derived names."""
    submission = _contract(role)["submission_id"]
    terminal_path = _admission_path(evidence_root, "admissions", submission)
    tar_path = _admission_path(evidence_root, "tar_admissions", submission)
    terminal_bytes, tar_bytes = terminal_path.read_bytes(), tar_path.read_bytes()
    terminal = core.strict_json_loads(terminal_bytes, require_object=True)
    tar = core.strict_json_loads(tar_bytes, require_object=True)
    if terminal_bytes != core.canonical_json_bytes(terminal) or tar_bytes != core.canonical_json_bytes(tar):
        raise core.EvidenceError("admission files must be canonical immutable JSON")
    terminal = _exact(terminal, {"schema_version", "mapping_sha256", "submission_id", "raw_sha256", "projected_terminal", "capture_sha256"}, "terminal admission")
    if terminal["schema_version"] != "terminal-admission/v1" or terminal["mapping_sha256"] != MAPPING_SHA256 or terminal["submission_id"] != submission:
        raise core.EvidenceError("terminal admission identity mismatch")
    capture_sha, raw_sha = _sha(terminal["capture_sha256"], "terminal capture sha"), _sha(terminal["raw_sha256"], "terminal raw sha")
    projected = core.validate_projected_terminal(terminal["projected_terminal"])
    if projected["submission_id"] != submission or projected["selected_metadata"] != _metadata(role):
        raise core.EvidenceError("terminal admission projected identity/metadata mismatch")
    capture_bytes = core.verify_content_addressed_file(evidence_root / "captures" / (capture_sha + ".json"), capture_sha)
    capture = core.strict_json_loads(capture_bytes, require_object=True)
    capture = _exact(capture, {"schema_version", "mapping_sha256", "submission_id", "endpoint", "capture_utc", "pre_observation_sha256", "post_observation_sha256", "response_sha256", "response_length", "response_path", "projected_terminal"}, "admitted terminal capture")
    mapping = core.validate_control_plane_mapping(core.strict_json_load_path(
        evidence_root / "mappings" / (MAPPING_SHA256 + ".json"), require_object=True))
    if core.canonical_hash(mapping) != MAPPING_SHA256:
        raise core.EvidenceError("frozen mapping CAS mismatch")
    try:
        endpoint = urllib.parse.urlsplit(capture["endpoint"]) if isinstance(capture["endpoint"], str) else None
        endpoint_port = endpoint.port if endpoint is not None else None
    except ValueError:
        endpoint, endpoint_port = None, None
    if (endpoint is None or endpoint.scheme != "http" or endpoint.hostname != "127.0.0.1" or
            endpoint_port != mapping["local_dashboard_port"] or endpoint.path != "/api/jobs/" + submission or
            endpoint.query or endpoint.fragment or endpoint.username or endpoint.password):
        raise core.EvidenceError("terminal capture endpoint is not the exact frozen job endpoint")
    if capture["schema_version"] != core.CAPTURE_SCHEMA_VERSION or capture["mapping_sha256"] != MAPPING_SHA256 or capture["submission_id"] != submission or capture["response_sha256"] != raw_sha or capture["projected_terminal"] != projected or capture["response_path"] != "raw/" + raw_sha + ".json":
        raise core.EvidenceError("admitted capture provenance mismatch")
    raw_bytes = core.verify_content_addressed_file(evidence_root / "raw" / (raw_sha + ".json"), raw_sha)
    if capture["response_length"] != len(raw_bytes):
        raise core.EvidenceError("admitted capture response length mismatch")
    core.validate_projected_terminal(projected, capture["capture_utc"])
    if capture["pre_observation_sha256"] != MAPPING_SHA256 or capture["post_observation_sha256"] != MAPPING_SHA256:
        raise core.EvidenceError("terminal capture pre/post mapping observations are not frozen mapping")
    terminal_projection = terminal_from_capture(capture, role, evidence_root)
    if terminal_projection["end_time_ms"] != projected["end_time_ms"]:
        raise core.EvidenceError("admitted terminal projection mismatch")
    tar = _exact(tar, {"schema_version", "mapping_sha256", "submission_id", "terminal_capture_sha256", "source", "tar_sha256", "manifest", "manifest_root_sha256"}, "tar admission")
    if tar["schema_version"] != core.TAR_SCHEMA_VERSION or tar["mapping_sha256"] != MAPPING_SHA256 or tar["submission_id"] != submission or tar["terminal_capture_sha256"] != capture_sha:
        raise core.EvidenceError("tar admission identity mismatch")
    source = core.validate_tar_source(tar["source"])
    tar_sha = _sha(tar["tar_sha256"], "raw tar sha")
    if not isinstance(tar["manifest"], list) or tar["manifest_root_sha256"] != core.canonical_hash(tar["manifest"]):
        raise core.EvidenceError("tar admission manifest root mismatch")
    raw_tar = core.verify_content_addressed_file(evidence_root / "raw_tar" / (tar_sha + ".tar"), tar_sha)
    manifest, manifest_root = core.tar_member_manifest(raw_tar)
    if manifest != tar["manifest"] or manifest_root != tar["manifest_root_sha256"]:
        raise core.EvidenceError("admitted raw tar manifest mismatch")
    if source.get("kind") != "kubectl" or not isinstance(source.get("command_identity"), str) or not source["command_identity"].startswith("sha256:"):
        raise core.EvidenceError("tar admission lacks a verifiable kubectl source proof")
    proof_sha = _sha(source["command_identity"].removeprefix("sha256:"), "source proof sha")
    proof_bytes = core.verify_content_addressed_file(evidence_root / "source_proofs" / (proof_sha + ".json"), proof_sha)
    source_proof = core.strict_json_loads(proof_bytes, require_object=True)
    source_proof = _exact(source_proof, {"schema_version", "submission_id", "mapping_sha256", "terminal_capture_sha256", "pod", "pod_uid", "remote_directory", "archive_root", "command_sha256", "staged_tar_sha256", "remote_stream_sha256", "manifest_root_sha256", "pre_mapping_sha256", "post_mapping_sha256"}, "kubectl tar source proof")
    if (source_proof["schema_version"] != "kubectl-tar-source-proof/v1" or source_proof["submission_id"] != submission or
            source_proof["mapping_sha256"] != MAPPING_SHA256 or source_proof["terminal_capture_sha256"] != capture_sha or
            source_proof["pod_uid"] != source["pod_uid"] or source_proof["remote_directory"] != source["immutable_path"] or
            source_proof["staged_tar_sha256"] != tar_sha or source_proof["manifest_root_sha256"] != manifest_root or
            source_proof["pre_mapping_sha256"] != MAPPING_SHA256 or source_proof["post_mapping_sha256"] != MAPPING_SHA256):
        raise core.EvidenceError("kubectl tar source proof does not bind admitted tar")
    for key in ("command_sha256", "remote_stream_sha256"):
        _sha(source_proof[key], "source proof " + key)
    plan_bytes, exit_bytes = _admitted_tar_bytes(raw_tar, manifest)
    structural, structural_input = _structural_bundle(role, manifest, plan_bytes, exit_bytes)
    return {"terminal_admission": terminal, "tar_admission": tar, "capture": capture,
            "terminal_admission_sha256": _hash_bytes(terminal_bytes), "tar_admission_sha256": _hash_bytes(tar_bytes),
            "capture_sha256": capture_sha, "raw_tar_sha256": tar_sha, "terminal": terminal_projection,
            "structural": structural, "structural_input": structural_input}


def _load_admitted_evidence(evidence_root: Path, role: str) -> dict[str, Any]:
    try:
        return _load_admitted_evidence_unchecked(evidence_root, role)
    except OSError as exc:
        raise core.EvidenceError("admitted evidence file is absent or unreadable") from exc


def write_candidate_proof(evidence_root: Path, *, role: str, launch: Mapping[str, Any],
                          receipt: Mapping[str, Any], job_details_capture: Mapping[str, Any],
                          launch_proof: Mapping[str, Any]) -> tuple[dict[str, Any], str]:
    """Write a CAS proof that lets a later authority re-run every admission.

    It intentionally contains no results/summary/tier-decision bytes.
    """
    fixed_receipt, fixed_capture = _frozen_launch_inputs(role)
    if dict(receipt) != fixed_receipt or dict(job_details_capture) != fixed_capture:
        raise core.EvidenceError("candidate must use the fixed receipt and job-details capture")
    details = unwrap_job_details_capture(job_details_capture)
    expected_launch = validate_launch_proof(role, launch, receipt, details, MAPPING_SHA256)
    if dict(launch_proof) != expected_launch:
        raise core.EvidenceError("launch proof is not independently reproducible")
    admitted = _load_admitted_evidence(evidence_root, role)
    proof = {"schema_version": PROOF_SCHEMA, "role": role,
             "launch": dict(launch), "receipt": dict(receipt),
             "job_details_capture": dict(job_details_capture), "launch_proof": expected_launch,
             "terminal_admission": admitted["terminal_admission"], "tar_admission": admitted["tar_admission"],
             "terminal_admission_sha256": admitted["terminal_admission_sha256"],
             "tar_admission_sha256": admitted["tar_admission_sha256"], "capture_sha256": admitted["capture_sha256"],
             "raw_tar_sha256": admitted["raw_tar_sha256"], "terminal": admitted["terminal"],
             "structural": admitted["structural"],
             "source_sha256": _script_sha256()}
    digest = core.canonical_hash(proof)
    path = _proof_path(evidence_root, digest)
    if path.exists() and path.read_bytes() != core.canonical_json_bytes(proof):
        raise core.ConflictError("candidate proof collision")
    if not path.exists():
        _atomic_json(path, proof)
    return proof, digest


def validate_candidate(evidence_root: Path, candidate: Mapping[str, Any], role: str | None = None) -> dict[str, Any]:
    """Reload and rederive a candidate; a self-hash is never authority."""
    if not isinstance(candidate, Mapping):
        raise core.EvidenceError("candidate must be object")
    c = dict(candidate)
    required = {"schema_version", "role", "submission_id", "mapping_sha256", "end_time_ms",
                "launch_proof_sha256", "terminal_sha256", "structural_sha256", "artifact_root_sha256",
                "source_sha256", "candidate_proof_sha256", "candidate_sha256"}
    _exact(c, required, "candidate")
    proof_sha = _sha(c["candidate_proof_sha256"], "candidate proof sha256")
    if role is not None and c["role"] != role:
        raise core.EvidenceError("candidate role mismatch")
    actual_role = c["role"]
    if actual_role not in ("a100", "h100") or c["source_sha256"] != _script_sha256():
        raise core.EvidenceError("candidate role/source mismatch")
    path = _proof_path(evidence_root, proof_sha)
    raw = path.read_bytes()
    proof = core.strict_json_loads(raw, require_object=True)
    if raw != core.canonical_json_bytes(proof) or _hash_bytes(raw) != proof_sha:
        raise core.EvidenceError("candidate proof CAS mismatch")
    proof = _exact(proof, {"schema_version", "role", "launch", "receipt", "job_details_capture", "launch_proof",
                           "terminal_admission", "tar_admission", "terminal_admission_sha256", "tar_admission_sha256",
                           "capture_sha256", "raw_tar_sha256", "terminal", "structural", "source_sha256"}, "candidate proof")
    if proof["schema_version"] != PROOF_SCHEMA or proof["role"] != actual_role or proof["source_sha256"] != _script_sha256():
        raise core.EvidenceError("candidate proof identity/source mismatch")
    # Re-run all three proofs from raw admissible inputs.
    fixed_receipt, fixed_capture = _frozen_launch_inputs(actual_role)
    if proof["receipt"] != fixed_receipt or proof["job_details_capture"] != fixed_capture:
        raise core.EvidenceError("candidate proof does not contain fixed launch evidence")
    details = unwrap_job_details_capture(proof["job_details_capture"])
    launch = validate_launch_proof(actual_role, proof["launch"], proof["receipt"], details, MAPPING_SHA256)
    if proof["launch_proof"] != launch:
        raise core.EvidenceError("stored launch projection mismatch")
    admitted = _load_admitted_evidence(evidence_root, actual_role)
    for key in ("terminal_admission", "tar_admission", "terminal_admission_sha256", "tar_admission_sha256", "capture_sha256", "raw_tar_sha256", "terminal", "structural"):
        if proof[key] != admitted[key]:
            raise core.EvidenceError("candidate proof admission chain mismatch: " + key)
    terminal, structural = admitted["terminal"], admitted["structural"]
    expected = candidate_projection(role=actual_role, launch_proof=launch, terminal=terminal, structural=structural)
    expected["candidate_proof_sha256"] = proof_sha
    expected["candidate_sha256"] = core.canonical_hash({k: v for k, v in expected.items() if k != "candidate_sha256"})
    if c != expected:
        raise core.EvidenceError("candidate does not match independently rederived proof")
    return expected


def normalize_observation(value: Mapping[str, Any], role: str) -> dict[str, Any]:
    c = _contract(role)
    value = _exact(value, {"schema_version", "submission_id", "mapping_sha256", "request_started_utc", "request_finished_utc", "server_date_utc", "nonce", "no_cache_headers", "state", "raw_sha256", "raw_bytes_utf8"}, "exact observation")
    if value["schema_version"] != "gold-seed52-exact-observation/v2" or value["submission_id"] != c["submission_id"] or value["mapping_sha256"] != MAPPING_SHA256 or value["state"] not in LIVE | TERMINAL:
        raise core.EvidenceError("observation identity/cache/state mismatch")
    if not isinstance(value["nonce"], str) or len(value["nonce"]) < 16 or value["no_cache_headers"] != {"Cache-Control": "no-cache", "Pragma": "no-cache"}:
        raise core.EvidenceError("observation nonce/cache proof mismatch")
    start, finish, server = (core.utc_to_ms(value[k]) for k in ("request_started_utc", "request_finished_utc", "server_date_utc"))
    if start > finish or server < start - CLOCK_SKEW_MS or server > finish + CLOCK_SKEW_MS:
        raise core.EvidenceError("observation clock proof mismatch")
    _sha(value["raw_sha256"], "raw_sha256")
    if not isinstance(value["raw_bytes_utf8"], str):
        raise core.EvidenceError("observation raw bytes missing")
    raw_bytes = value["raw_bytes_utf8"].encode("utf-8")
    if _hash_bytes(raw_bytes) != value["raw_sha256"]:
        raise core.EvidenceError("observation raw hash mismatch")
    raw_response = core.strict_json_loads(raw_bytes, require_object=True)
    if raw_response.get("submission_id") != c["submission_id"] or raw_response.get("status") != value["state"]:
        raise core.EvidenceError("observation raw identity/state mismatch")
    metadata = raw_response.get("metadata")
    if not isinstance(metadata, dict) or any(metadata.get(k) != v for k, v in _metadata(role).items()):
        raise core.EvidenceError("observation raw metadata mismatch")
    if value["state"] in LIVE:
        if raw_response.get("driver_exit_code") is not None:
            raise core.EvidenceError("live observation has non-null driver exit")
        for key in ("start_time",):
            if type(raw_response.get(key)) is not int or not core.MIN_EPOCH_MS <= raw_response[key] <= core.MAX_EPOCH_MS:
                raise core.EvidenceError("live observation authoritative time invalid")
        if raw_response.get("end_time") not in (None, 0):
            raise core.EvidenceError("live observation has terminal end time")
    else:
        normalize_terminal(raw_response, role)
    return value


def select(candidates: Mapping[str, Mapping[str, Any]], evidence_root: Path | None = None,
           observations: Mapping[str, list[Mapping[str, Any]]] | None = None) -> dict[str, Any] | None:
    """Choose only by terminal time/submission ID; all other cases fail closed."""
    if evidence_root is None or not isinstance(candidates, Mapping) or set(candidates) - {"a100", "h100"}: return None
    valid: dict[str, dict[str, Any]] = {}
    for role, candidate in candidates.items():
        try:
            c = validate_candidate(evidence_root, candidate, role)
            valid[role] = c
        except (core.EvidenceError, OSError, TypeError, ValueError): continue
    if len(valid) == 2:
        winner = min(valid.values(), key=lambda v: (v["end_time_ms"], v["submission_id"]))
        return {"winner": winner, "reason": "terminal_terminal_min_end_time_submission_id", "cutoff": "two_terminal"}
    if len(valid) != 1: return None
    winner = next(iter(valid.values())); loser = "h100" if winner["role"] == "a100" else "a100"
    checks = observations.get(loser, []) if isinstance(observations, Mapping) else []
    try:
        normalized = [normalize_observation(v, loser) for v in checks]
    except core.EvidenceError:
        return None
    fresh = [v for v in normalized if core.utc_to_ms(v["request_started_utc"]) >= winner["end_time_ms"] + CLOCK_SKEW_MS]
    captures = [core.canonical_hash(v) for v in fresh]
    if len(fresh) < 2 or len({v["nonce"] for v in fresh}) < 2 or len(set(captures)) < 2: return None
    if any(v["state"] in TERMINAL for v in fresh):
        # The raw terminal is durably captured but this branch must be fed
        # through normal terminal/artifact admission before terminal/terminal selection.
        return None
    return {"winner": winner, "reason": "one_terminal_two_fresh_exact_live_observations", "cutoff": captures[-2:]}


def _atomic_json(path: Path, value: Mapping[str, Any]) -> str:
    body = core.canonical_json_bytes(value); path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".v4-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(body); handle.flush(); os.fsync(handle.fileno())
        os.replace(temp, path)
        directory = os.open(path.parent, os.O_RDONLY); os.fsync(directory); os.close(directory)
        if path.read_bytes() != body or _hash_bytes(body) != _hash_file(path): raise core.EvidenceError("atomic publication readback mismatch")
        return _hash_bytes(body)
    finally:
        if os.path.exists(temp): os.unlink(temp)


def publish_certificate(evidence_root: Path, selection: Mapping[str, Any], candidates: Mapping[str, Mapping[str, Any]], *, collector_sha256: str, validator_sha256: str, parser_sha256: str, source_sha256: str, observations: Mapping[str, list[Mapping[str, Any]]] | None = None) -> dict[str, Any]:
    # Recompute immediately from immutable typed inputs; publication never
    # accepts a caller-supplied winner or a stale cache as authority.
    if select(candidates, evidence_root, observations) != dict(selection):
        raise core.EvidenceError("selection is not reproducible from current immutable inputs")
    for digest in (collector_sha256, validator_sha256, parser_sha256, source_sha256): _sha(digest, "implementation hash")
    if source_sha256 != _script_sha256():
        raise core.EvidenceError("certificate source hash is not this verifier")
    _canonical_immutable(AMENDMENT, AMENDMENT_SHA256, "amendment"); _canonical_immutable(POSTFREEZE, POSTFREEZE_SHA256, "postfreeze")
    value = {"schema_version": CERT_SCHEMA, "race_id": RACE_ID, "complete": True, "revoked": False,
             "amendment_sha256": AMENDMENT_SHA256, "postfreeze_sha256": POSTFREEZE_SHA256,
             "mapping_sha256": MAPPING_SHA256, "selection": dict(selection),
             "candidate_sha256": {r: c.get("candidate_sha256") for r, c in sorted(candidates.items())},
             "candidates": {r: dict(c) for r, c in sorted(candidates.items())},
             "observations": {r: [normalize_observation(x, r) for x in values]
                              for r, values in sorted((observations or {}).items())},
             "collector_sha256": collector_sha256, "validator_sha256": validator_sha256,
             "parser_sha256": parser_sha256, "source_sha256": source_sha256,
             "terminal_core_sha256": _hash_file(ROOT / "scripts/rebuttal_terminal_evidence_20260727.py")}
    digest = core.canonical_hash(value); path = evidence_root / "certificates" / (digest + ".json")
    if path.exists() and path.read_bytes() != core.canonical_json_bytes(value): raise core.ConflictError("certificate collision")
    if not path.exists(): _atomic_json(path, value)
    return {"certificate": value, "certificate_sha256": digest, "path": str(path)}


def revoke(evidence_root: Path, certificate_sha256: str, reason: str) -> Path:
    _sha(certificate_sha256, "certificate_sha256")
    if not isinstance(reason, str) or not reason: raise core.EvidenceError("revocation reason required")
    value = {"schema_version": "gold-seed52-revocation/v1", "certificate_sha256": certificate_sha256, "reason": reason}
    path = evidence_root / "revocations" / (certificate_sha256 + "." + core.canonical_hash(value) + ".json")
    if not path.exists(): _atomic_json(path, value)
    return path


def _claim_stop_intent(evidence_root: Path, certificate_sha256: str, submission_id: str,
                       preflight: Mapping[str, Any]) -> tuple[dict[str, Any], Path, bool]:
    """Atomically establish the one no-retry fence for certificate+loser."""
    with core.submission_lock(evidence_root, certificate_sha256, submission_id):
        for existing_path in (evidence_root / "stop_intents").glob("*.json"):
            try:
                existing = core.strict_json_load_path(existing_path, require_object=True)
                existing = _exact(existing, {"schema_version", "certificate_sha256", "submission_id", "preflight_sha256"}, "stop intent")
            except (core.EvidenceError, OSError) as exc:
                raise core.EvidenceError("malformed existing stop intent; fail closed") from exc
            if existing["schema_version"] != "gold-seed52-stop-intent/v1":
                raise core.EvidenceError("existing stop intent schema mismatch")
            if existing["certificate_sha256"] == certificate_sha256 and existing["submission_id"] == submission_id:
                return existing, existing_path, True
        intent = {"schema_version": "gold-seed52-stop-intent/v1", "certificate_sha256": certificate_sha256,
                  "submission_id": submission_id, "preflight_sha256": core.canonical_hash(preflight)}
        path = evidence_root / "stop_intents" / (core.canonical_hash(intent) + ".json")
        if path.exists():
            return core.strict_json_load_path(path, require_object=True), path, True
        _atomic_json(path, intent)
        return intent, path, False


def require_unrevoked(evidence_root: Path, certificate_sha256: str) -> dict[str, Any]:
    _sha(certificate_sha256, "certificate_sha256")
    if list((evidence_root / "revocations").glob(certificate_sha256 + ".*.json")):
        raise core.EvidenceError("certificate revoked")
    path = evidence_root / "certificates" / (certificate_sha256 + ".json")
    value = core.strict_json_load_path(path, require_object=True)
    if value.get("schema_version") != CERT_SCHEMA or value.get("complete") is not True or value.get("revoked") is not False or core.canonical_hash(value) != certificate_sha256:
        raise core.EvidenceError("certificate incomplete or malformed")
    if value.get("source_sha256") != _script_sha256():
        raise core.EvidenceError("certificate source hash is not this verifier")
    if (value.get("amendment_sha256") != AMENDMENT_SHA256 or value.get("postfreeze_sha256") != POSTFREEZE_SHA256 or
            value.get("terminal_core_sha256") != _hash_file(ROOT / "scripts/rebuttal_terminal_evidence_20260727.py")):
        raise core.EvidenceError("certificate static evidence anchors changed")
    _canonical_immutable(AMENDMENT, AMENDMENT_SHA256, "amendment")
    _canonical_immutable(POSTFREEZE, POSTFREEZE_SHA256, "postfreeze")
    candidates = value.get("candidates")
    observations = value.get("observations")
    selection = value.get("selection")
    if not isinstance(candidates, dict) or not isinstance(selection, dict):
        raise core.EvidenceError("certificate candidates/selection malformed")
    # Re-open the proof files now, rather than trusting the embedded candidate
    # copy.  This check is deliberately repeated by actuation through this API.
    for role, candidate in candidates.items():
        if role not in ("a100", "h100") or validate_candidate(evidence_root, candidate, role) != candidate:
            raise core.EvidenceError("certificate candidate proof mismatch")
    if value.get("candidate_sha256") != {r: c.get("candidate_sha256") for r, c in sorted(candidates.items())}:
        raise core.EvidenceError("certificate candidate digest index mismatch")
    if select(candidates, evidence_root, observations if isinstance(observations, dict) else None) != selection:
        raise core.EvidenceError("certificate selection no longer reproducible")
    return value


def actuate_exact_loser(evidence_root: Path, certificate_sha256: str,
                        transport: Callable[[str, str, Mapping[str, str]], tuple[int, Mapping[str, str], bytes]], *, execute: bool = False) -> dict[str, Any]:
    """Use only the certificate-derived loser and exact Ray REST paths.

    ``transport`` is intentionally shaped as method/path/headers, so broad
    stop helpers cannot be passed in accidentally.  Calling after a crash
    always starts with the exact no-cache GET below.
    """
    if not isinstance(transport, FrozenRayTransport):
        raise core.EvidenceError("actuation requires a frozen-mapping transport")
    cert = require_unrevoked(evidence_root, certificate_sha256)
    winner = cert.get("selection", {}).get("winner", {})
    if not isinstance(winner, dict) or winner.get("role") not in ("a100", "h100"):
        raise core.EvidenceError("certificate winner unavailable")
    loser_role = "h100" if winner["role"] == "a100" else "a100"
    loser = _contract(loser_role)["submission_id"]
    headers = {"Cache-Control": "no-cache", "Pragma": "no-cache"}
    get_path = "/api/jobs/" + loser
    def transport_failure(error: TransportMappingError | TransportRequestError, *, intent: Mapping[str, Any] | None = None) -> None:
        body = error.body
        record = {"schema_version": "gold-seed52-stop-record/v2",
                  "outcome": ("post_mapping_failure_uncertain" if isinstance(error, TransportMappingError) else "post_transport_failure_uncertain") if error.method == "POST" and error.request_completed else "transport_failure",
                  "certificate_sha256": certificate_sha256, "intent_sha256": core.canonical_hash(intent) if intent is not None else None,
                  "method": error.method, "path": error.path, "phase": error.phase,
                  "request_completed": error.request_completed, "response_status": error.status,
                  "response_headers": error.headers,
                  "response_raw_sha256": _hash_bytes(body) if isinstance(body, bytes) else None,
                  "error_class": type(error.cause).__name__ if error.cause is not None else None}
        if isinstance(body, bytes):
            raw_path = evidence_root / "stop_raw" / (_hash_bytes(body) + ".json")
            if not raw_path.exists():
                raw_path.parent.mkdir(parents=True, exist_ok=True); core.create_if_absent(raw_path, body)
        record_path = evidence_root / "stop_records" / (core.canonical_hash(record) + ".json")
        if not record_path.exists(): _atomic_json(record_path, record)
        revoke(evidence_root, certificate_sha256, "frozen mapping verification failure during stop protocol")
        raise core.EvidenceError("stop transport verification failure; certificate revoked") from error
    try:
        status, response_headers, raw = transport("GET", get_path, headers)
    except (TransportMappingError, TransportRequestError) as exc:
        transport_failure(exc)
    if status != 200 or not isinstance(raw, bytes): raise core.EvidenceError("exact preflight HTTP failure")
    pre = {"submission_id": loser, "mapping_sha256": MAPPING_SHA256, "no_cache": True,
           "path": get_path, "raw_sha256": _hash_bytes(raw), "raw_response": core.strict_json_loads(raw, require_object=True),
           "response_headers": dict(response_headers)}
    pre["state"] = pre["raw_response"].get("status")
    pre_path = evidence_root / "stop_preflights" / (core.canonical_hash(pre) + ".json")
    if not pre_path.exists(): _atomic_json(pre_path, pre)
    if pre["raw_response"].get("submission_id") != loser or pre["state"] not in LIVE | TERMINAL:
        revoke(evidence_root, certificate_sha256, "preflight exact identity/state mismatch"); raise core.EvidenceError("exact preflight mismatch; certificate revoked")
    if pre.get("state") in TERMINAL:
        # A terminal preflight is never a stop authorization.  When the exact
        # GET carries its native Ray body, retain a normalized supplemental
        # terminal projection; otherwise make the missing capture explicit.
        supplemental = normalize_terminal(pre["raw_response"], loser_role) if pre["state"] == "SUCCEEDED" else None
        return {"state": "terminal_no_stop", "preflight": pre,
                "supplemental_terminal": supplemental,
                "supplemental_terminal_required": supplemental is None}
    if pre.get("state") not in LIVE: raise core.EvidenceError("preflight state invalid")
    if not execute:
        return {"state": "dry_run_preflight_only", "preflight": str(pre_path), "submission_id": loser}
    intent, intent_path, preexisted = _claim_stop_intent(evidence_root, certificate_sha256, loser, pre)
    if preexisted:
        return {"state": "stop_pending_unconfirmed", "intent": str(intent_path), "record": None,
                "submission_id": loser, "reason": "existing_submission_intent_no_retry"}
    stop_path = get_path + "/stop"
    try:
        stop_status, stop_headers, stop_raw = transport("POST", stop_path, headers)
    except (TransportMappingError, TransportRequestError) as exc:
        transport_failure(exc, intent=intent)
    if not isinstance(stop_raw, bytes):
        raise core.EvidenceError("stop POST did not return bytes")
    # A failed POST is not an attempted stop.  Preserve a durable record first
    # so a human can distinguish this from an unconfirmed asynchronous stop.
    if not 200 <= stop_status < 300:
        raw_path = evidence_root / "stop_raw" / (_hash_bytes(stop_raw) + ".json")
        if not raw_path.exists():
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            core.create_if_absent(raw_path, stop_raw)
        failed = {"schema_version": "gold-seed52-stop-record/v2", "outcome": "post_http_failure",
                  "intent_sha256": core.canonical_hash(intent), "stop_path": stop_path,
                  "stop_status": stop_status, "stop_headers": dict(stop_headers),
                  "stop_raw_sha256": _hash_bytes(stop_raw)}
        failed_path = evidence_root / "stop_records" / (core.canonical_hash(failed) + ".json")
        if not failed_path.exists(): _atomic_json(failed_path, failed)
        revoke(evidence_root, certificate_sha256, "stop POST HTTP failure")
        raise core.EvidenceError("stop POST HTTP failure; certificate revoked")
    accepted = {"schema_version": "gold-seed52-stop-record/v2", "outcome": "post_accepted_pending_confirmation",
                "intent_sha256": core.canonical_hash(intent), "stop_path": stop_path, "stop_status": stop_status,
                "stop_headers": dict(stop_headers), "stop_raw_sha256": _hash_bytes(stop_raw)}
    raw_path = evidence_root / "stop_raw" / (_hash_bytes(stop_raw) + ".json")
    if not raw_path.exists():
        raw_path.parent.mkdir(parents=True, exist_ok=True); core.create_if_absent(raw_path, stop_raw)
    accepted_path = evidence_root / "stop_records" / (core.canonical_hash(accepted) + ".json")
    if not accepted_path.exists(): _atomic_json(accepted_path, accepted)
    try:
        post_status, post_headers, post_raw = transport("GET", get_path, headers)
    except (TransportMappingError, TransportRequestError) as exc:
        transport_failure(exc, intent=intent)
    post_raw_sha256 = _hash_bytes(post_raw) if isinstance(post_raw, bytes) else None
    if post_raw_sha256 is not None:
        # Confirmation bytes are evidence even when their HTTP status, JSON,
        # identity, or state is invalid.  Persist them before any record that
        # refers to the failed confirmation.
        post_raw_path = evidence_root / "stop_raw" / (post_raw_sha256 + ".json")
        if not post_raw_path.exists():
            post_raw_path.parent.mkdir(parents=True, exist_ok=True)
            core.create_if_absent(post_raw_path, post_raw)
    def confirmation_failure(reason: str) -> None:
        failure = {"schema_version": "gold-seed52-stop-record/v2", "outcome": "post_confirmation_failure_uncertain",
                   "intent_sha256": core.canonical_hash(intent), "stop_path": stop_path, "reason": reason,
                   "accepted_record_sha256": core.canonical_hash(accepted),
                   "post_path": get_path, "post_status": post_status,
                   "post_headers": dict(post_headers) if isinstance(post_headers, Mapping) else None,
                   "post_raw_sha256": post_raw_sha256}
        path = evidence_root / "stop_records" / (core.canonical_hash(failure) + ".json")
        if not path.exists(): _atomic_json(path, failure)
        revoke(evidence_root, certificate_sha256, "post-stop confirmation failure: " + reason)
        raise core.EvidenceError("post-stop confirmation failure; certificate revoked")
    if post_status != 200 or not isinstance(post_raw, bytes): confirmation_failure("post_get_http_or_bytes")
    try:
        post = core.strict_json_loads(post_raw, require_object=True)
    except core.EvidenceError:
        confirmation_failure("post_get_malformed_json")
    if post.get("submission_id") != loser:
        confirmation_failure("post_get_identity_mismatch")
    for name, body in (("stop", stop_raw), ("post", post_raw)):
        raw_path = evidence_root / "stop_raw" / (_hash_bytes(body) + ".json")
        if not raw_path.exists():
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            # content-addressed bytes are immutable; this is not a JSON rewrite.
            core.create_if_absent(raw_path, body)
    if not isinstance(post_raw, bytes):
        revoke(evidence_root, certificate_sha256, "post-stop exact GET non-bytes"); raise core.EvidenceError("post-stop GET failure; certificate revoked")
    record = {"schema_version": "gold-seed52-stop-record/v2", "intent_sha256": core.canonical_hash(intent), "stop_path": stop_path,
              "stop_status": stop_status, "stop_headers": dict(stop_headers), "stop_raw_sha256": _hash_bytes(stop_raw),
              "post_path": get_path, "post_headers": dict(post_headers), "post_raw_sha256": _hash_bytes(post_raw)}
    post_state = post.get("status")
    if post_state in LIVE:
        record["outcome"] = "pending_unconfirmed"
    elif post_state in TERMINAL:
        record["outcome"] = "confirmed_terminal"
    else:
        confirmation_failure("post_get_state_mismatch")
    record_path = evidence_root / "stop_records" / (core.canonical_hash(record) + ".json")
    if not record_path.exists(): _atomic_json(record_path, record)
    if post_state in LIVE:
        return {"state": "stop_pending_unconfirmed", "intent": str(intent_path), "record": str(record_path), "submission_id": loser}
    return {"state": "stop_confirmed", "intent": str(intent_path), "record": str(record_path), "submission_id": loser}


def _load_frozen_mapping(evidence_root: Path) -> dict[str, Any]:
    mapping = core.validate_control_plane_mapping(core.strict_json_load_path(
        evidence_root / "mappings" / (MAPPING_SHA256 + ".json"), require_object=True))
    if core.canonical_hash(mapping) != MAPPING_SHA256:
        raise core.EvidenceError("frozen mapping CAS mismatch")
    return mapping


def _production_mapping_observer(mapping: Mapping[str, Any], kubeconfig: Path) -> Callable[[], Mapping[str, Any]]:
    def observe() -> Mapping[str, Any]:
        return terminal_capture.observe_mapping(
            logical_cluster=mapping["logical_cluster"], kubeconfig=kubeconfig,
            namespace=mapping["k8s_namespace"], head_kind=mapping["head_target"]["kind"],
            head_name=mapping["head_target"]["name"], local_port=mapping["local_dashboard_port"],
            port_forward_pid=mapping["port_forward_pid"], observed_utc=mapping["observed_utc"])
    return observe


class FrozenRayTransport:
    """Exact Ray transport with fresh pre/post frozen-head identity checks."""
    def __init__(self, base_url: str, *, evidence_root: Path, mapping_observer: Callable[[], Mapping[str, Any]]):
        self.mapping = _load_frozen_mapping(evidence_root)
        self.mapping_observer = mapping_observer
        parsed = urllib.parse.urlsplit(base_url)
        if (parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or parsed.username or parsed.password or
                parsed.query or parsed.fragment or parsed.path not in ("", "/") or parsed.port != self.mapping["local_dashboard_port"]):
            raise core.EvidenceError("transport must use the frozen loopback Ray dashboard port")
        self.base_url = base_url.rstrip("/")

    def verify_frozen_mapping(self) -> None:
        observed = core.validate_control_plane_mapping(dict(self.mapping_observer()))
        if core.canonical_hash(observed) != MAPPING_SHA256:
            raise core.EvidenceError("live Ray head/session differs from frozen mapping")

    def __call__(self, method: str, path: str, headers: Mapping[str, str]) -> tuple[int, Mapping[str, str], bytes]:
        if method not in ("GET", "POST") or not re.fullmatch(r"/api/jobs/raysubmit_[A-Za-z0-9]+(?:/stop)?", path):
            raise core.EvidenceError("transport path is not exact Ray job endpoint")
        try:
            self.verify_frozen_mapping()
        except Exception as exc:
            raise TransportMappingError(method, path, False, None, {}, None, "pre_request", exc) from exc
        completed = False; result: tuple[int, Mapping[str, str], bytes] | None = None
        try:
            request = urllib.request.Request(self.base_url + path, method=method, headers=dict(headers))
            try:
                with urllib.request.urlopen(request, timeout=30) as response:  # nosec B310: frozen loopback endpoint
                    result = (response.status, dict(response.headers.items()), response.read())
            except urllib.error.HTTPError as exc:
                result = (exc.code, dict(exc.headers.items()), exc.read())
            completed = True
        except Exception as exc:
            # No HTTP response was received, but the caller must still treat a
            # POST connection failure as uncertain rather than retryable.
            raise TransportRequestError(method, path, method == "POST", "request_exception", None, {}, None, exc) from exc
        try:
            self.verify_frozen_mapping()
        except Exception as exc:
            status, response_headers, body = result if result is not None else (None, {}, None)
            raise TransportMappingError(method, path, completed, status, response_headers, body, "post_request", exc) from exc
        assert result is not None
        return result


class TransportMappingError(core.EvidenceError):
    """A request whose frozen-head verification failed, retaining audit facts."""
    def __init__(self, method: str, path: str, request_completed: bool, status: int | None,
                 headers: Mapping[str, str], body: bytes | None, phase: str, cause: Exception):
        super().__init__("frozen mapping verification failed " + phase)
        self.method, self.path, self.request_completed, self.status = method, path, request_completed, status
        self.headers, self.body, self.phase, self.cause = dict(headers), body, phase, cause


class TransportRequestError(core.EvidenceError):
    """A request transport failure; POST may already have reached Ray."""
    def __init__(self, method: str, path: str, request_may_have_been_sent: bool, phase: str,
                 status: int | None, headers: Mapping[str, str], body: bytes | None, cause: Exception | None):
        super().__init__("Ray transport request failed " + phase)
        self.method, self.path, self.request_completed, self.phase = method, path, request_may_have_been_sent, phase
        self.status, self.headers, self.body, self.cause = status, dict(headers), body, cause


def _http_transport(base_url: str, *, evidence_root: Path = DEFAULT_EVIDENCE_ROOT,
                    mapping_observer: Callable[[], Mapping[str, Any]] | None = None) -> FrozenRayTransport:
    """Create production transport; a fresh frozen-mapping observer is mandatory."""
    if mapping_observer is None:
        raise core.EvidenceError("transport requires a fresh frozen-mapping observer")
    return FrozenRayTransport(base_url, evidence_root=evidence_root, mapping_observer=mapping_observer)


def capture_observation(role: str, transport: Callable[[str, str, Mapping[str, str]], tuple[int, Mapping[str, str], bytes]]) -> dict[str, Any]:
    """Perform one exact, no-cache live observation and validate before use."""
    if not isinstance(transport, FrozenRayTransport):
        raise core.EvidenceError("observation requires a frozen-mapping transport")
    submission = _contract(role)["submission_id"]
    nonce = os.urandom(16).hex()
    headers = {"Cache-Control": "no-cache", "Pragma": "no-cache", "X-Race-Nonce": nonce}
    started = core.canonical_utc()
    status, response_headers, body = transport("GET", "/api/jobs/" + submission, headers)
    finished = core.canonical_utc()
    if status != 200 or not isinstance(body, bytes): raise core.EvidenceError("observation exact GET failed")
    date_text = response_headers.get("Date")
    if not isinstance(date_text, str): raise core.EvidenceError("observation requires server Date")
    try: server = core.canonical_utc(email.utils.parsedate_to_datetime(date_text))
    except (TypeError, ValueError, IndexError): raise core.EvidenceError("observation invalid server Date")
    server_ms = core.utc_to_ms(server); start_ms, finish_ms = core.utc_to_ms(started), core.utc_to_ms(finished)
    if server_ms < start_ms - CLOCK_SKEW_MS or server_ms > finish_ms + CLOCK_SKEW_MS:
        raise core.EvidenceError("observation server Date outside clock skew")
    raw = core.strict_json_loads(body, require_object=True)
    value = {"schema_version": "gold-seed52-exact-observation/v2", "submission_id": submission,
             "mapping_sha256": MAPPING_SHA256, "request_started_utc": started, "request_finished_utc": finished,
             "server_date_utc": server, "nonce": nonce, "no_cache_headers": {"Cache-Control": "no-cache", "Pragma": "no-cache"},
             "state": raw.get("status"), "raw_sha256": _hash_bytes(body), "raw_bytes_utf8": body.decode("utf-8")}
    return normalize_observation(value, role)


def cli(argv: list[str] | None = None) -> int:
    """Minimal executable interface; live operations are explicit opt-ins."""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    capture = sub.add_parser("capture-job-details")
    capture.add_argument("--base-url", required=True); capture.add_argument("--evidence-root", type=Path, required=True); capture.add_argument("--kubeconfig", type=Path, required=True); capture.add_argument("--role", choices=("a100", "h100"), required=True); capture.add_argument("--out", type=Path, required=True)
    observation = sub.add_parser("capture-observation")
    observation.add_argument("--base-url", required=True); observation.add_argument("--evidence-root", type=Path, required=True); observation.add_argument("--kubeconfig", type=Path, required=True); observation.add_argument("--role", choices=("a100", "h100"), required=True); observation.add_argument("--out", type=Path, required=True)
    act = sub.add_parser("actuate-loser")
    act.add_argument("--evidence-root", type=Path, required=True); act.add_argument("--certificate-sha256", required=True); act.add_argument("--base-url", required=True); act.add_argument("--kubeconfig", type=Path, required=True); act.add_argument("--execute", action="store_true")
    structural = sub.add_parser("structural")
    structural.add_argument("--role", choices=("a100", "h100"), required=True); structural.add_argument("--manifest", type=Path, required=True); structural.add_argument("--artifact-dir", type=Path, required=True); structural.add_argument("--out", type=Path, required=True)
    candidate = sub.add_parser("candidate")
    candidate.add_argument("--role", choices=("a100", "h100"), required=True); candidate.add_argument("--launch-proof", type=Path, required=True); candidate.add_argument("--receipt", type=Path, required=True); candidate.add_argument("--job-details", type=Path, required=True); candidate.add_argument("--evidence-root", type=Path, required=True); candidate.add_argument("--out", type=Path, required=True)
    receipt = sub.add_parser("receipt")
    receipt.add_argument("--role", choices=("a100", "h100"), required=True); receipt.add_argument("--job-details", type=Path, required=True); receipt.add_argument("--out", type=Path, required=True)
    choose = sub.add_parser("select")
    choose.add_argument("--candidates", type=Path, required=True); choose.add_argument("--evidence-root", type=Path, required=True); choose.add_argument("--observations", type=Path); choose.add_argument("--out", type=Path, required=True)
    launch_proof = sub.add_parser("launch-proof")
    launch_proof.add_argument("--role", choices=("a100", "h100"), required=True); launch_proof.add_argument("--receipt", type=Path, required=True); launch_proof.add_argument("--job-details", type=Path, required=True); launch_proof.add_argument("--out", type=Path, required=True)
    publish = sub.add_parser("publish")
    publish.add_argument("--evidence-root", type=Path, required=True); publish.add_argument("--selection", type=Path, required=True); publish.add_argument("--candidates", type=Path, required=True); publish.add_argument("--observations", type=Path); publish.add_argument("--collector-sha256", required=True); publish.add_argument("--validator-sha256", required=True); publish.add_argument("--parser-sha256", required=True); publish.add_argument("--source-sha256", required=True)
    args = parser.parse_args(argv)
    def load(path: Path) -> Any: return core.strict_json_load_path(path)
    def live_transport(evidence_root: Path, kubeconfig: Path) -> FrozenRayTransport:
        mapping = _load_frozen_mapping(evidence_root)
        return _http_transport(args.base_url, evidence_root=evidence_root,
                               mapping_observer=_production_mapping_observer(mapping, kubeconfig))
    if args.command == "capture-job-details":
        submission = _contract(args.role)["submission_id"]; transport = live_transport(args.evidence_root, args.kubeconfig)
        started = core.canonical_utc()
        status, headers, body = transport("GET", "/api/jobs/" + submission, {"Cache-Control": "no-cache", "Pragma": "no-cache"})
        finished = core.canonical_utc()
        if status != 200: raise core.EvidenceError("job-details exact GET failed")
        raw = core.strict_json_loads(body, require_object=True)
        if raw.get("submission_id") != submission: raise core.EvidenceError("job-details exact ID mismatch")
        date = None
        if headers.get("Date"):
            try: date = core.canonical_utc(email.utils.parsedate_to_datetime(headers["Date"]))
            except (TypeError, ValueError, IndexError): raise core.EvidenceError("invalid HTTP Date header")
        value = {"schema_version": "gold-seed52-job-details-capture/v2", "role": args.role, "submission_id": submission,
                 "mapping_sha256": MAPPING_SHA256, "request_started_utc": started, "request_finished_utc": finished, "server_date_utc": date,
                 "nonce": os.urandom(16).hex(), "no_cache_headers": {"Cache-Control": "no-cache", "Pragma": "no-cache"}, "response_headers": dict(headers),
                 "raw_sha256": _hash_bytes(body), "raw_bytes_utf8": body.decode("utf-8")}
        unwrap_job_details_capture(value)
        _atomic_json(args.out, value); print(json.dumps({"out": str(args.out), "sha256": _hash_file(args.out)}, sort_keys=True)); return 0
    if args.command == "capture-observation":
        value = capture_observation(args.role, live_transport(args.evidence_root, args.kubeconfig))
        _atomic_json(args.out, value); print(json.dumps({"out": str(args.out), "sha256": _hash_file(args.out)}, sort_keys=True)); return 0
    if args.command == "structural":
        manifest = load(args.manifest)
        if not isinstance(manifest, list): raise core.EvidenceError("manifest must be list")
        files: dict[str, bytes] = {}
        for entry in manifest:
            if isinstance(entry, dict) and Path(str(entry.get("path", ""))).name in {"frozen_plan.json", "runner_exit.json"}:
                files[str(entry["path"])] = (args.artifact_dir / str(entry["path"])).read_bytes()
        value = structural_projection_from_manifest(args.role, manifest, files); _atomic_json(args.out, value); return 0
    if args.command == "launch-proof":
        launch_path, _ = FROZEN_LAUNCHES[args.role]
        value = validate_launch_proof(args.role, load(ROOT / launch_path), load(args.receipt),
                                      unwrap_job_details_capture(load(args.job_details)), MAPPING_SHA256)
        _atomic_json(args.out, value); print(json.dumps({"out": str(args.out), "sha256": _hash_file(args.out)}, sort_keys=True)); return 0
    if args.command == "candidate":
        launch_path, _ = FROZEN_LAUNCHES[args.role]
        proof, proof_sha = write_candidate_proof(args.evidence_root, role=args.role, launch=load(ROOT / launch_path),
            receipt=load(args.receipt), job_details_capture=load(args.job_details), launch_proof=load(args.launch_proof))
        value = candidate_projection(role=args.role, launch_proof=proof["launch_proof"], terminal=proof["terminal"], structural=proof["structural"])
        value["candidate_proof_sha256"] = proof_sha
        value["candidate_sha256"] = core.canonical_hash({k: v for k, v in value.items() if k != "candidate_sha256"})
        _atomic_json(args.out, value); return 0
    if args.command == "receipt":
        details = unwrap_job_details_capture(load(args.job_details)); path, file_hash = FROZEN_LAUNCHES[args.role]
        launch = load(ROOT / path)
        value = {"schema_version": "gold-seed52-submission-receipt/v1", "submission_id": _contract(args.role)["submission_id"],
                 "mapping_sha256": MAPPING_SHA256, "launch_path": path, "launch_file_sha256": file_hash,
                 "launch_sha256": core.canonical_hash(launch), "job_details_sha256": core.canonical_hash(details)}
        _atomic_json(args.out, value); return 0
    if args.command == "select":
        value = select(load(args.candidates), args.evidence_root, load(args.observations) if args.observations else None)
        if value is None: raise core.EvidenceError("selection incomplete")
        _atomic_json(args.out, value); return 0
    if args.command == "publish":
        value = publish_certificate(args.evidence_root, load(args.selection), load(args.candidates), collector_sha256=args.collector_sha256, validator_sha256=args.validator_sha256, parser_sha256=args.parser_sha256, source_sha256=args.source_sha256, observations=load(args.observations) if args.observations else None)
        print(json.dumps(value, sort_keys=True)); return 0
    result = actuate_exact_loser(args.evidence_root, args.certificate_sha256, live_transport(args.evidence_root, args.kubeconfig), execute=args.execute)
    print(json.dumps(result, sort_keys=True)); return 0


if __name__ == "__main__":
    raise SystemExit(cli())
