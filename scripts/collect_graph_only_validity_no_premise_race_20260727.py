#!/usr/bin/env python3
"""Fail-closed, read-only terminal collector for the graph-only A100/H100 race.

This program deliberately does not authenticate to S3, invoke ``kubectl``, or
mutate Ray.  An authorized read-only observer supplies a *terminal capture*
for each job: ``<submission>.ray-terminal.json`` plus
``<submission>.tar`` (a tarred durable-prefix/Ray-log artifact).  This keeps
credentials out of the collector while retaining the safe-tar and
atomic-publication pattern used by the gold collectors.

Only a Ray terminal observation of ``SUCCEEDED`` and driver exit code zero is
eligible for extraction.  A valid shard is selected solely by terminal time,
then submission id as a deterministic tie breaker; no outcome field is read
by selection code.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import tarfile
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.watch_gold_cpdag_runs_20260726 import extract_tar_safely
from scripts import rebuttal_terminal_evidence_20260727 as evidence


RACE_DIR = ROOT / "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727"
COLLECTOR_PATH = Path(__file__).resolve()
EVIDENCE_ROOT = RACE_DIR / "terminal_evidence"
COLLECTED = RACE_DIR / "collected_terminal_candidates"
STATUS_PATH = RACE_DIR / "live_graph_only_race_status.json"
CERTIFICATE_PATH = RACE_DIR / "graph_only_race_winner_certificate.json"
H100_AMENDMENT = RACE_DIR / "H100_VALIDATOR_PRETERMINAL_AMENDMENT_20260727.md"
H100_AMENDMENT_SHA256 = "c67918169dbc452e299b25e187e23faab7fce64de73ac603934544b87deef7fd"
H100_VALIDATOR_SHA256 = "0443f28e67515b369613918874037a9dd492a04880e63510a0d6e1712b5ee9db"
A100_VALIDATOR_SHA256 = "daa82b0967b392af49a97ccae5fde7b9b243d62e6a64b74d43763f37c7943d4a"
H100_LAUNCH_HASHES = {
    "qwen35-graph-only-no-premise-h100-race-20260727-v1-blcr-source-shard1of2.launch.json": "a6e242c96c32c8b6fcef2d405cde89577d9c741d97cdf42ea2e08cb4ce3ab64d",
    "qwen35-graph-only-no-premise-h100-race-20260727-v1-uat-source-shard0of2.launch.json": "aefded03a991507dd2c0f912adce2154420e5dfc14059df3f689f27b1740c670",
}
POSTTERMINAL_POLICY = RACE_DIR / "GRAPH_ONLY_POSTTERMINAL_PORTABILITY_POLICY_V2.json"
PRIOR_PORTABILITY_AUDIT = RACE_DIR / "terminal_validation_portability_audit_20260727.json"
PRIOR_PORTABILITY_AUDIT_SHA256 = "3bed917b3d2f8cb3ba4a71063455717e6336d5143d647ca242079a95b944f6ff"
FROZEN_SOURCE_SUFFIX = Path("experiments/rebuttal_20260724/graph_only_validity_probe/pilot_192_frozen/frozen_manifest.json")
REFERENCE_PROBE_SUFFIX = Path("analysis/validity_preserving_probe_20260723.py")
FROZEN_SOURCE_SHA256 = "abfbb5e1ffee9dbd28241db71aa5b90ff9740b5356e38a8d44cb96d4f16249e9"
REFERENCE_PROBE_SHA256 = "4f4b6e2bfbda1d6a1e5c9a6dc37e1e87d7a22e2c7418e45ede1ba05ef3458eb2"


class Candidate:
    """Minimal immutable-looking identity record (importlib-safe for tests)."""
    def __init__(self, campaign: str, submission_id: str, s3_uri: str,
                 shard_index: int, accelerator: str, launch: Path) -> None:
        self.campaign = campaign
        self.submission_id = submission_id
        self.s3_uri = s3_uri
        self.shard_index = shard_index
        self.accelerator = accelerator
        self.launch = launch
        self.source_launch_sha256: str | None = None
        self.model_revision: str | None = None
        self.runner_sha256: str | None = None
        self.terminal_s3_prefix: str | None = None


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json_digest(value: Any) -> str:
    encoded = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, raw = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            # Status and certificates are also evidence inputs on later
            # passes.  Never emit JavaScript-only numeric constants that our
            # strict reader would reject.
            json.dump(value, handle, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
        os.replace(raw, path)
    except BaseException:
        try:
            os.unlink(raw)
        except FileNotFoundError:
            pass
        raise


def _plain_file(path: Path) -> bool:
    return path.is_file() and not path.is_symlink()


def _reject_nonstandard_json_constant(value: str) -> None:
    raise ValueError(f"nonstandard_json_constant:{value}")


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate_json_key:{key}")
        value[key] = item
    return value


def _load_json(path: Path, label: str) -> dict[str, Any]:
    if not _plain_file(path):
        raise ValueError(f"{label}_not_plain_file")
    value = json.loads(
        path.read_text(encoding="utf-8"),
        parse_constant=_reject_nonstandard_json_constant,
        object_pairs_hook=_reject_duplicate_json_keys,
    )
    if not isinstance(value, dict):
        raise ValueError(f"{label}_not_object")
    return value


def _postterminal_policy() -> dict[str, Any]:
    """Load the separately hash-bound, outcome-free portability policy."""
    policy = _load_json(POSTTERMINAL_POLICY, "postterminal_portability_policy")
    if (_sha256(PRIOR_PORTABILITY_AUDIT) != PRIOR_PORTABILITY_AUDIT_SHA256
            or policy.get("schema_version") != 2
            or policy.get("policy_id") != "graph_only_postterminal_portability_v2_20260727"
            or policy.get("prior_audit") != {
                "path": PRIOR_PORTABILITY_AUDIT.name,
                "sha256": PRIOR_PORTABILITY_AUDIT_SHA256,
            }
            or policy.get("outcome_metrics") != {
                "used_for_amendment": False,
                "used_for_selection": False,
            }):
        raise ValueError("postterminal_portability_policy_binding_failure")
    return policy


def _candidate_from_launch(path: Path, accelerator: str) -> Candidate:
    value = _load_json(path, "launch_manifest")
    request, job = value.get("request"), value.get("job")
    if not isinstance(request, dict) or not isinstance(job, dict):
        raise ValueError(f"launch_shape:{path.name}")
    metadata = job.get("metadata")
    if not isinstance(metadata, dict) or metadata.get("accelerator") != accelerator:
        raise ValueError(f"launch_accelerator:{path.name}")
    campaign = value.get("campaign")
    submission_id = request.get("submission_id")
    s3_uri = request.get("s3_uri")
    shard_index = request.get("shard_index")
    if accelerator == "A100":
        shard = request.get("shard")
        if not isinstance(shard, dict):
            raise ValueError(f"launch_shard:{path.name}")
        shard_index = shard.get("shard_index")
    if (not isinstance(campaign, str) or not isinstance(submission_id, str)
            or not isinstance(s3_uri, str) or type(shard_index) is not int
            or shard_index not in (0, 1) or f"shard{shard_index}of2" not in campaign
            or not s3_uri.rstrip("/").endswith("/" + campaign)
            or metadata.get("campaign") != campaign
            or job.get("submission_id") != submission_id):
        raise ValueError(f"launch_identity:{path.name}")
    model_revision, runner_sha256 = metadata.get("model_revision"), metadata.get("runner_sha256")
    if not isinstance(model_revision, str) or not isinstance(runner_sha256, str) or len(runner_sha256) != 64:
        raise ValueError(f"launch_model_or_runner_identity:{path.name}")
    if "s3_prefix" in metadata and metadata.get("s3_prefix") != s3_uri:
        raise ValueError(f"launch_s3_prefix_identity:{path.name}")
    candidate = Candidate(campaign, submission_id, s3_uri, shard_index, accelerator, path)
    candidate.model_revision = model_revision
    candidate.runner_sha256 = runner_sha256
    # The BLCR A100 v2 manifest predates this optional Ray metadata field;
    # compare only fields frozen by the authoritative launch.
    candidate.terminal_s3_prefix = s3_uri if "s3_prefix" in metadata else None
    return candidate


def load_candidates(race_dir: Path = RACE_DIR) -> tuple[Candidate, ...]:
    h100_launches = sorted(race_dir.glob("*.launch.json"))
    if {path.name for path in h100_launches} != set(H100_LAUNCH_HASHES):
        raise ValueError("h100_launch_filenames_not_exact")
    if any(_sha256(path) != H100_LAUNCH_HASHES[path.name] for path in h100_launches):
        raise ValueError("h100_launch_hash_mismatch")
    h100 = [_candidate_from_launch(path, "H100") for path in h100_launches]
    sources: list[Candidate] = []
    for path in h100_launches:
        launch = _load_json(path, "h100_launch")
        source = launch.get("request", {}).get("source")
        if not isinstance(source, dict) or not isinstance(source.get("path"), str):
            raise ValueError(f"h100_source_missing:{path.name}")
        relative = Path(source["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"h100_source_path_unsafe:{path.name}")
        source_path = ROOT / relative
        item = _candidate_from_launch(source_path, "A100")
        if (item.campaign != source.get("campaign") or item.submission_id != source.get("submission_id")
                or item.shard_index != source.get("shard_index") or item.shard_index != launch["request"].get("shard_index")):
            raise ValueError(f"h100_source_binding:{path.name}")
        expected_source_sha = source.get("sha256")
        if (not isinstance(expected_source_sha, str) or len(expected_source_sha) != 64
                or any(char not in "0123456789abcdef" for char in expected_source_sha)
                or _sha256(source_path) != expected_source_sha):
            raise ValueError(f"h100_source_launch_hash:{path.name}")
        item.source_launch_sha256 = expected_source_sha
        sources.append(item)
    all_candidates = tuple(sources + h100)
    if (len({item.shard_index for item in all_candidates}) != 2
            or any(sum(x.shard_index == shard for x in all_candidates) != 2 for shard in (0, 1))
            or len({item.campaign for item in all_candidates}) != 4
            or len({item.submission_id for item in all_candidates}) != 4
            or len({item.s3_uri for item in all_candidates}) != 4):
        raise ValueError("four_candidate_identity_or_shard_contract_failure")
    closed_sets = _postterminal_policy().get("candidates")
    expected = {
        (int(shard), accelerator): submission
        for shard, values in closed_sets.items()
        if isinstance(values, dict)
        for accelerator, submission in values.items()
    } if isinstance(closed_sets, dict) else {}
    observed = {(item.shard_index, item.accelerator): item.submission_id for item in all_candidates}
    if expected != observed or set(expected) != {(0, "A100"), (0, "H100"), (1, "A100"), (1, "H100")}:
        raise ValueError("closed_candidate_set_contract_failure")
    return all_candidates


def _validated_epoch_ms(raw: Any, label: str) -> int:
    if type(raw) is not int or raw < 1_000_000_000_000:
        raise ValueError(f"{label}_not_epoch_milliseconds")
    return raw


def _terminal_time(value: dict[str, Any]) -> int:
    """Return the exact Ray API ``end_time`` in Unix epoch milliseconds."""
    raw = _validated_epoch_ms(value.get("end_time"), "ray_end_time")
    started = _validated_epoch_ms(value.get("start_time"), "ray_start_time")
    # These clusters expose integer epoch-millisecond fields.  Accepting an
    # alias or a seconds-valued float would make cross-candidate ordering
    # ambiguous, so the winner contract is intentionally exact.
    if started > raw:
        raise ValueError("ray_start_time_after_end_time")
    return raw


def _terminal_errors(value: dict[str, Any], candidate: Candidate) -> list[str]:
    metadata = value.get("metadata")
    errors: list[str] = []
    if value.get("status") != "SUCCEEDED":
        errors.append("ray_not_succeeded")
    if value.get("driver_exit_code") != 0:
        errors.append("ray_driver_exit_not_zero")
    if value.get("submission_id") != candidate.submission_id:
        errors.append("ray_submission_id_mismatch")
    if not isinstance(metadata, dict):
        return errors + ["ray_metadata_not_object"]
    expected = {"campaign": candidate.campaign, "accelerator": candidate.accelerator,
                "logical_shard": f"shard{candidate.shard_index}of2", "tensor_parallel_size": "1",
                "model_revision": candidate.model_revision, "runner_sha256": candidate.runner_sha256}
    if candidate.terminal_s3_prefix is not None:
        expected["s3_prefix"] = candidate.terminal_s3_prefix
    errors.extend(f"ray_metadata_{key}_mismatch" for key, expected_value in expected.items()
                  if metadata.get(key) != expected_value)
    try:
        _terminal_time(value)
    except ValueError as exc:
        errors.append(str(exc))
    return errors


def _validator(accelerator: str) -> Any:
    base_path = ROOT / "analysis/validate_graph_only_validity_no_premise_a100_20260726.py"
    if _sha256(base_path) != A100_VALIDATOR_SHA256:
        raise RuntimeError("a100_validator_hash_mismatch")
    path = base_path if accelerator == "A100" else ROOT / "scripts/validate_graph_only_validity_no_premise_h100_20260727.py"
    expected_hash = A100_VALIDATOR_SHA256 if accelerator == "A100" else H100_VALIDATOR_SHA256
    if accelerator == "H100" and _sha256(H100_AMENDMENT) != H100_AMENDMENT_SHA256:
        raise RuntimeError("h100_validator_amendment_hash_mismatch")
    if _sha256(path) != expected_hash:
        raise RuntimeError(f"{accelerator.lower()}_validator_hash_mismatch")
    spec = importlib.util.spec_from_file_location(f"graph_only_{accelerator.lower()}_validator", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("validator_load_failure")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _tree_is_plain(root: Path) -> bool:
    return (root.is_dir() and not root.is_symlink()
            and all(not path.is_symlink() and (path.is_dir() or path.is_file()) for path in root.rglob("*")))


def _artifact_hashes(root: Path) -> dict[str, str]:
    if not _tree_is_plain(root):
        raise ValueError("artifact_tree_not_plain")
    return {path.relative_to(root).as_posix(): _sha256(path)
            for path in sorted(root.rglob("*")) if path.is_file()}


def _absolute_plain_with_suffix(value: Any, suffix: Path) -> Path | None:
    """Accept a literal absolute path only; do not resolve or normalize it."""
    if not isinstance(value, str) or not value.startswith("/"):
        return None
    path = Path(value)
    if any(part in {"", ".", ".."} for part in path.parts[1:]) or len(path.parts) <= len(suffix.parts):
        return None
    if path.parts[-len(suffix.parts):] != suffix.parts:
        return None
    return path


def _portable_manifest_errors(root: Path, candidate: Candidate, validator: Any) -> list[str]:
    """Permit only the two execution-root path substitutions approved by V2."""
    errors: list[str] = []
    try:
        policy = _postterminal_policy()["manifest_portability"]
        actual = _load_json(root / "frozen_manifest.json", "frozen_manifest")
        source = _absolute_plain_with_suffix(actual.get("frozen_source"), FROZEN_SOURCE_SUFFIX)
        probe = _absolute_plain_with_suffix(actual.get("reference_probe"), REFERENCE_PROBE_SUFFIX)
        if source is None:
            errors.append("portable_frozen_source_path")
        if probe is None:
            errors.append("portable_reference_probe_path")
        if source is not None and probe is not None:
            source_root = source.parents[len(FROZEN_SOURCE_SUFFIX.parts) - 1]
            probe_root = probe.parents[len(REFERENCE_PROBE_SUFFIX.parts) - 1]
            if source_root != probe_root:
                errors.append("portable_execution_root_mismatch")
        hashes = policy.get("required_content_sha256")
        if actual.get("frozen_source_sha256") != FROZEN_SOURCE_SHA256 or not isinstance(hashes, dict) or hashes.get("frozen_source_sha256") != FROZEN_SOURCE_SHA256:
            errors.append("portable_frozen_source_sha256")
        if actual.get("reference_probe_sha256") != REFERENCE_PROBE_SHA256 or not isinstance(hashes, dict) or hashes.get("reference_probe_sha256") != REFERENCE_PROBE_SHA256:
            errors.append("portable_reference_probe_sha256")
        if errors:
            return errors
        expected, _ = validator.runner.shard_manifest(2, candidate.shard_index)
        global_manifest, _ = validator.runner.build_manifest()
        expected = copy.deepcopy(expected)
        global_manifest = copy.deepcopy(global_manifest)
        # The policy permits no normalisation: mutate these two literal
        # strings and the one digest that semantically depends on them.
        expected["frozen_source"] = actual["frozen_source"]
        expected["reference_probe"] = actual["reference_probe"]
        global_manifest["frozen_source"] = actual["frozen_source"]
        global_manifest["reference_probe"] = actual["reference_probe"]
        expected["sharding"]["global_manifest_sha256"] = validator.runner.digest(global_manifest)
        if actual != expected:
            errors.append("portable_manifest_not_exact_after_allowed_substitution")
    except (OSError, ValueError, KeyError, AttributeError, json.JSONDecodeError) as exc:
        errors.append(f"portable_manifest_exception:{exc}")
    return errors


def _portable_model_attestation_errors(root: Path, candidate: Candidate, validator: Any) -> list[str]:
    """Validate the V2 recorded baseline without reading outcome summaries."""
    errors: list[str] = []
    try:
        policy = _postterminal_policy()["portable_model_attestation"]
        model = policy["model"]
        binding = policy.get("candidate_launch_bindings", {}).get(candidate.submission_id)
        if not isinstance(binding, dict):
            return ["portable_candidate_policy_binding_missing"]
        config = _load_json(root / "run_config.json", "run_config")
        required = policy["run_config_required"]
        if any(key not in config for key in required):
            errors.append("portable_run_config_required_key_missing")
        local_model = config.get("local_model")
        frozen = _load_json(root / "frozen_manifest.json", "frozen_manifest")
        launch = _load_json(candidate.launch, "candidate_launch")
        metadata = launch.get("job", {}).get("metadata")
        runner_path = ROOT / ("scripts/run_graph_only_validity_no_premise_a100_20260726.py"
                              if candidate.accelerator == "A100" else "scripts/run_graph_only_validity_no_premise_h100_20260727.py")
        if not isinstance(metadata, dict) or any(key not in metadata for key in policy["launch_metadata_required"]):
            errors.append("portable_launch_required_key_missing")
            metadata = {}
        if (metadata.get("accelerator") != candidate.accelerator or binding.get("accelerator") != candidate.accelerator
                or metadata.get("model_revision") != model["revision"]
                or metadata.get("runner_sha256") != _sha256(runner_path)
                or metadata.get("runner_sha256") != binding.get("runner_sha256")
                or metadata.get("tensor_parallel_size") != "1"):
            errors.append("portable_launch_identity")
        if candidate.source_launch_sha256 is not None and _sha256(candidate.launch) != candidate.source_launch_sha256:
            errors.append("portable_source_launch_sha256")
        frozen_model = {key: model[key] for key in ("id", "revision", "config_sha256", "weight_index_sha256")}
        # The wrapper campaign identifies this particular A100/H100 execution,
        # while run_config deliberately retains the frozen base-manifest
        # campaign. Candidate attribution is already bound independently by
        # Ray/launch metadata and the exact S3 URI; require the recorded
        # run_config campaign to equal its own frozen manifest, not the wrapper
        # launch campaign.
        if (frozen.get("model") != frozen_model or config.get("campaign") != frozen.get("campaign") or config.get("sharding") != frozen.get("sharding")
                or config.get("manifest_sha256") != _sha256(root / "frozen_manifest.json")
                or config.get("runner_sha256") != _sha256(runner_path) or config.get("model") != frozen.get("model")
                or config.get("decoder") != frozen.get("decoder") or config.get("runtime_gate") != policy["runtime_gate"]
                or config.get("s3_uri") != candidate.s3_uri):
            errors.append("portable_run_config_identity")
        if (not isinstance(local_model, dict) or set(local_model) != {"resolved_snapshot", "config_sha256", "weight_index_sha256", "download_dir"}
                or _absolute_plain_with_suffix(local_model.get("resolved_snapshot"), Path(model["revision"])) is None
                or local_model.get("config_sha256") != model["config_sha256"]
                or local_model.get("weight_index_sha256") != model["weight_index_sha256"]
                or local_model.get("download_dir") != model["download_dir"]):
            errors.append("portable_cache_snapshot_identity")
        cache_only = binding.get("cache_only_worker") is True
        source_key = "worker_sha256" if cache_only else "bootstrap_sha256"
        bootstrap_source = ROOT / (
            "scripts/ray_graph_only_validity_no_premise_a100_worker_20260726.py" if cache_only else
            "scripts/ray_graph_only_validity_no_premise_blcr_a100_bootstrap_20260726.py" if candidate.accelerator == "A100" else
            "scripts/ray_graph_only_validity_no_premise_blcr_h100_bootstrap_20260727.py"
        )
        if (metadata.get(source_key) != binding.get("bootstrap_source_sha256")
                or _sha256(bootstrap_source) != binding.get("bootstrap_source_sha256")):
            errors.append("portable_bootstrap_source_sha256")
        bootstrap_name = binding.get("bootstrap_attestation_file")
        if bootstrap_name is not None:
            bootstrap = _load_json(root / bootstrap_name, "portable_bootstrap_attestation")
            required_bootstrap = policy["bootstrap_attestation"]["required_keys"]
            if any(key not in bootstrap for key in required_bootstrap):
                errors.append("portable_bootstrap_required_key_missing")
            if (bootstrap.get("model_id") != model["id"] or bootstrap.get("model_revision") != model["revision"]
                    or bootstrap.get("config_sha256") != model["config_sha256"]
                    or bootstrap.get("weight_index_sha256") != model["weight_index_sha256"]
                    or _absolute_plain_with_suffix(bootstrap.get("resolved_snapshot"), Path(model["revision"])) is None
                    or bootstrap.get("download_performed") is not False or bootstrap.get("runner_sha256") != _sha256(runner_path)
                    or bootstrap.get("receipt_hook_sha256") != metadata.get("receipt_hook_sha256")):
                errors.append("portable_bootstrap_identity")
    except (OSError, ValueError, KeyError, AttributeError, json.JSONDecodeError) as exc:
        errors.append(f"portable_attestation_exception:{exc}")
    return errors


def _validate_artifacts(root: Path, candidate: Candidate) -> dict[str, Any]:
    if not _tree_is_plain(root):
        return {"shard_complete": False, "validation_errors": ["canonical_not_plain_directory"]}
    validator = _validator(candidate.accelerator)
    report = validator.validate_shard(root, require_complete=True)
    original_errors = report.get("validation_errors")
    if not isinstance(original_errors, list):
        return {"shard_complete": False, "validation_errors": ["validator_errors_not_list"]}
    # Both narrowly scoped V2 checks run after the ordinary validator, and
    # independently remove only their own named error.  This intentionally
    # preserves every unrelated failure even when both portable checks pass.
    remaining = list(original_errors)
    portability: dict[str, Any] = {}
    if "manifest_not_exact_pinned_shard_derivation" in remaining:
        manifest_errors = _portable_manifest_errors(root, candidate, validator)
        portability["manifest"] = {"accepted": not manifest_errors, "validation_errors": manifest_errors}
        if not manifest_errors:
            remaining.remove("manifest_not_exact_pinned_shard_derivation")
    if "resolved_local_model_attestation_failure" in remaining:
        portable_errors = _portable_model_attestation_errors(root, candidate, validator)
        portability["model"] = {"accepted": not portable_errors, "validation_errors": portable_errors}
        if not portable_errors:
            remaining.remove("resolved_local_model_attestation_failure")
    if portability:
        report = dict(report)
        report["portable_attestation"] = portability
        report["validation_errors"] = remaining
        report["shard_complete"] = not remaining
    if report.get("shard_complete") is not True or report.get("validation_errors") != []:
        return report
    try:
        frozen = _load_json(root / "frozen_manifest.json", "frozen_manifest")
        shard = frozen.get("sharding")
        config = _load_json(root / "run_config.json", "run_config")
        # Full sharding equality has already been established by the pinned
        # manifest validator above.  The identity join here checks only the
        # two candidate-key fields and must not reject the frozen assignment
        # and global-digest fields carried by the real manifest.
        if (not isinstance(shard, dict) or shard.get("num_shards") != 2
                or shard.get("shard_index") != candidate.shard_index
                or config.get("s3_uri") != candidate.s3_uri):
            return {"shard_complete": False, "validation_errors": ["artifact_candidate_identity_mismatch"]}
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return {"shard_complete": False, "validation_errors": [f"artifact_identity_exception:{exc}"]}
    return report


def _artifact_manifest(root: Path) -> list[dict[str, Any]]:
    """Return the shared-core tar-manifest shape for an extracted tree."""
    if not _tree_is_plain(root):
        raise ValueError("artifact_tree_not_plain")
    return [{"path": path.relative_to(root).as_posix(), "type": "file",
             "size": path.stat().st_size, "sha256": _sha256(path)}
            for path in sorted(root.rglob("*")) if path.is_file()]


def _project_admitted_manifest(admitted_manifest: list[dict[str, Any]], prefix: str) -> list[dict[str, Any]]:
    """Remove one known archive wrapper without accepting side members."""
    projected: list[dict[str, Any]] = []
    for member in admitted_manifest:
        name = member.get("path") if isinstance(member, dict) else None
        if not isinstance(name, str):
            raise ValueError("admitted_tar_manifest_shape")
        if prefix:
            marker = prefix + "/"
            if not name.startswith(marker):
                raise ValueError("admitted_tar_contains_outside_artifact_root")
            member = dict(member)
            member["path"] = name[len(marker):]
        projected.append(member)
    return projected


def _admitted_artifact_manifest(admitted_manifest: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Derive the sole artifact-root prefix from the admitted member list."""
    roots = []
    for member in admitted_manifest:
        name = member.get("path") if isinstance(member, dict) else None
        if isinstance(name, str) and name.endswith("frozen_manifest.json"):
            roots.append(name[:-len("frozen_manifest.json")].rstrip("/"))
    if len(roots) != 1:
        raise ValueError(f"admitted_tar_expected_exactly_one_artifact_root:{len(roots)}")
    return _project_admitted_manifest(admitted_manifest, roots[0])


def _publish_from_tar(archive_path: Path, canonical: Path, candidate: Candidate,
                      admitted_manifest: list[dict[str, Any]]) -> tuple[str, dict[str, Any]]:
    if not _plain_file(archive_path):
        return "invalid", {"validation_errors": ["archive_not_plain_file"]}
    canonical.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".incoming-", dir=canonical.parent) as temporary:
        extracted = Path(temporary) / "extract"
        try:
            with tarfile.open(archive_path, mode="r:*") as archive:
                extract_tar_safely(archive, extracted)
        except (OSError, ValueError, tarfile.TarError) as exc:
            return "invalid", {"validation_errors": [f"unsafe_or_unreadable_archive:{exc}"]}
        options = [path for path in [extracted, *extracted.rglob("*")]
                   if path.is_dir() and (path / "frozen_manifest.json").is_file()]
        if len(options) != 1:
            return "invalid", {"validation_errors": [f"expected_exactly_one_artifact_root:{len(options)}"]}
        # The canonical tree must be exactly the tree whose member manifest was
        # admitted with this content-addressed tar.  A wrapping directory is
        # tolerated, but no side files may be silently discarded.
        artifact_root = options[0]
        prefix = artifact_root.relative_to(extracted).as_posix()
        if prefix == ".":
            prefix = ""
        try:
            projected_manifest = _project_admitted_manifest(admitted_manifest, prefix)
            if _artifact_manifest(artifact_root) != projected_manifest:
                return "invalid", {"validation_errors": ["extracted_tree_not_admitted_tar_manifest"]}
        except (OSError, ValueError) as exc:
            return "invalid", {"validation_errors": [f"artifact_manifest_exception:{exc}"]}
        report = _validate_artifacts(artifact_root, candidate)
        if report.get("shard_complete") is not True or report.get("validation_errors") != []:
            return "invalid", report
        if canonical.exists():
            return "invalid", {"validation_errors": ["canonical_exists_not_verified"]}
        shutil.move(str(artifact_root), canonical)
        return "valid", report


def _candidate_selected_metadata(candidate: Candidate) -> dict[str, str]:
    """The exact whitelist frozen into the shared-core terminal projection."""
    selected = {
        "campaign": candidate.campaign,
        "accelerator": candidate.accelerator,
        "logical_shard": f"shard{candidate.shard_index}of2",
        "tensor_parallel_size": "1",
        "model_revision": candidate.model_revision,
        "runner_sha256": candidate.runner_sha256,
    }
    if candidate.terminal_s3_prefix is not None:
        selected["s3_prefix"] = candidate.terminal_s3_prefix
    if not all(isinstance(value, str) for value in selected.values()):
        raise ValueError("candidate_selected_metadata_not_strings")
    return selected


def _admission_paths(evidence_root: Path, submission_id: str) -> tuple[Path, Path]:
    name = evidence.sha256_hex(submission_id.encode("utf-8")) + ".json"
    return evidence_root / "admissions" / name, evidence_root / "tar_admissions" / name


def _canonical_admission(path: Path, label: str) -> tuple[bytes, dict[str, Any]]:
    if not _plain_file(path):
        raise ValueError(f"{label}_not_plain_file")
    raw = path.read_bytes()
    value = evidence.strict_json_loads(raw, require_object=True)
    if raw != evidence.canonical_json_bytes(value):
        raise ValueError(f"{label}_not_canonical_immutable_json")
    return raw, value


def _content_addressed_bytes(evidence_root: Path, relative: Path, expected_hash: str,
                             label: str) -> bytes:
    path = evidence_root / relative
    if not _plain_file(path):
        raise ValueError(f"{label}_not_plain_file")
    return evidence.verify_content_addressed_file(path, expected_hash)


def _admitted_inputs(candidate: Candidate, evidence_root: Path) -> dict[str, Any]:
    """Verify one terminal admission and its single tar admission end to end."""
    terminal_path, tar_path = _admission_paths(evidence_root, candidate.submission_id)
    admission_name = evidence.sha256_hex(candidate.submission_id.encode("utf-8"))
    # The core records an immutable marker when a later capture/tar conflicts
    # with a first admission.  Do not turn an equivocal evidence root into a
    # race winner merely because its original admission still parses.
    for category in ("terminal", "tar"):
        conflict_dir = evidence_root / "conflicts" / category
        if conflict_dir.exists():
            if not conflict_dir.is_dir() or conflict_dir.is_symlink():
                raise ValueError(f"{category}_conflict_directory_not_plain")
            if any(path.name.startswith(admission_name + ".") for path in conflict_dir.iterdir()):
                raise ValueError(f"{category}_admission_conflict_present")
    if not terminal_path.exists():
        raise FileNotFoundError("terminal_admission_missing")
    terminal_bytes, terminal = _canonical_admission(terminal_path, "terminal_admission")
    terminal_keys = {"schema_version", "mapping_sha256", "submission_id", "raw_sha256",
                     "projected_terminal", "capture_sha256"}
    if set(terminal) != terminal_keys or terminal.get("schema_version") != "terminal-admission/v1":
        raise ValueError("terminal_admission_schema")
    mapping_hash = terminal.get("mapping_sha256")
    raw_hash = terminal.get("raw_sha256")
    capture_hash = terminal.get("capture_sha256")
    if (not _is_sha256(mapping_hash) or not _is_sha256(raw_hash) or not _is_sha256(capture_hash)
            or terminal.get("submission_id") != candidate.submission_id):
        raise ValueError("terminal_admission_identity")
    projected = evidence.validate_projected_terminal(terminal.get("projected_terminal"))
    expected_metadata = _candidate_selected_metadata(candidate)
    if projected.get("submission_id") != candidate.submission_id or projected.get("selected_metadata") != expected_metadata:
        raise ValueError("projected_terminal_candidate_identity")
    capture_bytes = _content_addressed_bytes(evidence_root, Path("captures") / (capture_hash + ".json"),
                                             capture_hash, "terminal_capture")
    capture = evidence.strict_json_loads(capture_bytes, require_object=True)
    capture_keys = {"schema_version", "mapping_sha256", "submission_id", "endpoint", "capture_utc",
                    "pre_observation_sha256", "post_observation_sha256", "response_sha256",
                    "response_length", "response_path", "projected_terminal"}
    if set(capture) != capture_keys or capture.get("schema_version") != evidence.CAPTURE_SCHEMA_VERSION:
        raise ValueError("terminal_capture_schema")
    if (capture.get("mapping_sha256") != mapping_hash or capture.get("submission_id") != candidate.submission_id
            or capture.get("response_sha256") != raw_hash or capture.get("projected_terminal") != projected
            or not isinstance(capture.get("endpoint"), str) or not capture["endpoint"]
            or not isinstance(capture.get("response_path"), str)
            or capture["response_path"] != f"raw/{raw_hash}.json"):
        raise ValueError("terminal_capture_provenance")
    for name in ("pre_observation_sha256", "post_observation_sha256"):
        if not _is_sha256(capture.get(name)):
            raise ValueError("terminal_capture_observation_hash")
    evidence.validate_projected_terminal(projected, capture.get("capture_utc"))
    raw = _content_addressed_bytes(evidence_root, Path("raw") / (raw_hash + ".json"), raw_hash, "raw_terminal")
    if capture.get("response_length") != len(raw):
        raise ValueError("raw_terminal_length_mismatch")
    raw_terminal = evidence.strict_json_loads(raw, require_object=True)
    if evidence.projected_terminal(raw_terminal, candidate.submission_id, expected_metadata) != projected:
        raise ValueError("raw_terminal_projection_mismatch")
    if not tar_path.exists():
        raise FileNotFoundError("tar_admission_missing")
    tar_bytes, tar = _canonical_admission(tar_path, "tar_admission")
    tar_keys = {"schema_version", "mapping_sha256", "submission_id", "terminal_capture_sha256",
                "source", "tar_sha256", "manifest", "manifest_root_sha256"}
    if set(tar) != tar_keys or tar.get("schema_version") != evidence.TAR_SCHEMA_VERSION:
        raise ValueError("tar_admission_schema")
    tar_hash = tar.get("tar_sha256")
    manifest_root = tar.get("manifest_root_sha256")
    if (tar.get("mapping_sha256") != mapping_hash or tar.get("submission_id") != candidate.submission_id
            or tar.get("terminal_capture_sha256") != capture_hash or not _is_sha256(tar_hash)
            or not _is_sha256(manifest_root)):
        raise ValueError("tar_admission_identity")
    source = evidence.validate_tar_source(tar.get("source"))
    raw_tar = _content_addressed_bytes(evidence_root, Path("raw_tar") / (tar_hash + ".tar"), tar_hash, "raw_tar")
    manifest, computed_manifest_root = evidence.tar_member_manifest(raw_tar)
    if tar.get("manifest") != manifest or manifest_root != computed_manifest_root:
        raise ValueError("raw_tar_manifest_mismatch")
    return {"terminal_time": projected["end_time_ms"], "archive_path": evidence_root / "raw_tar" / (tar_hash + ".tar"),
            "manifest": manifest, "staging_hashes": {
                "mapping_sha256": mapping_hash,
                "terminal_admission_sha256": evidence.sha256_hex(terminal_bytes),
                "terminal_capture_sha256": capture_hash,
                "raw_terminal_sha256": raw_hash,
                "tar_admission_sha256": evidence.sha256_hex(tar_bytes),
                "raw_tar_sha256": tar_hash,
                # Retained as an unambiguous compatibility alias for reports
                # written by the prior collector version.
                "input_tar_sha256": tar_hash,
                "tar_manifest_root_sha256": manifest_root,
                "tar_source_sha256": evidence.canonical_hash(source),
            }}


def collect_candidate(candidate: Candidate, evidence_root: Path, collected: Path) -> dict[str, Any]:
    canonical = collected / candidate.campaign
    try:
        admitted = _admitted_inputs(candidate, evidence_root)
    except FileNotFoundError as exc:
        return {"state": "pending", "source": "immutable_admissions", "error": str(exc),
                "artifact_hashes": {}, "staging_hashes": {}}
    except (OSError, ValueError, evidence.EvidenceError, json.JSONDecodeError) as exc:
        return {"state": "invalid", "source": "immutable_admissions", "error": str(exc),
                "artifact_hashes": {}, "staging_hashes": {}}
    staging_hashes = admitted["staging_hashes"]
    if canonical.exists():
        report = _validate_artifacts(canonical, candidate)
        if report.get("shard_complete") is True and report.get("validation_errors") == []:
            # Cached canonical trees must still have a current, immutable
            # terminal and tar admission; `_admitted_inputs` above is never
            # bypassed on this branch.
            try:
                if _artifact_manifest(canonical) != _admitted_artifact_manifest(admitted["manifest"]):
                    return {"state": "invalid", "source": "canonical_cache", "report": report,
                            "artifact_hashes": {}, "staging_hashes": staging_hashes,
                            "error": "canonical_tree_not_current_admitted_tar"}
                return {"state": "valid", "source": "canonical_cache", "report": report,
                        "terminal_time": admitted["terminal_time"], "artifact_hashes": _artifact_hashes(canonical),
                        "staging_hashes": staging_hashes}
            except (OSError, ValueError) as exc:
                return {"state": "invalid", "source": "canonical_cache", "report": report,
                        "artifact_hashes": {}, "staging_hashes": staging_hashes,
                        "error": f"canonical_admitted_tar_comparison:{exc}"}
        return {"state": "invalid", "source": "canonical_cache", "report": report, "artifact_hashes": {}, "staging_hashes": staging_hashes}
    state, report = _publish_from_tar(admitted["archive_path"], canonical, candidate, admitted["manifest"])
    result = {"state": state, "source": "immutable_admissions", "report": report,
              "terminal_time": admitted["terminal_time"], "artifact_hashes": {}, "staging_hashes": staging_hashes}
    if state == "valid":
        result["artifact_hashes"] = _artifact_hashes(canonical)
    return result


def _is_sha256(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


def _winner_evidence(candidate: Candidate, result: dict[str, Any]) -> dict[str, Any]:
    staging = result.get("staging_hashes")
    artifacts = result.get("artifact_hashes")
    report = result.get("report")
    if (
        not isinstance(staging, dict)
        or any(not _is_sha256(staging.get(key)) for key in (
            "mapping_sha256", "terminal_admission_sha256", "terminal_capture_sha256",
            "raw_terminal_sha256", "tar_admission_sha256", "raw_tar_sha256",
            "tar_manifest_root_sha256", "tar_source_sha256"))
        or not isinstance(artifacts, dict)
        or not artifacts
        or not all(isinstance(path, str) and _is_sha256(digest) for path, digest in artifacts.items())
        or not isinstance(report, dict)
        or report.get("validation_errors") != []
        or report.get("shard_complete") is not True
    ):
        raise ValueError(f"winner_evidence_incomplete:{candidate.submission_id}")
    launch = _load_json(candidate.launch, "winner_launch")
    source_launch_sha256 = None
    if candidate.accelerator == "H100":
        source = launch.get("request", {}).get("source")
        if not isinstance(source, dict) or not _is_sha256(source.get("sha256")):
            raise ValueError(f"winner_source_launch_missing:{candidate.submission_id}")
        source_launch_sha256 = source["sha256"]
    launch_sha256 = _sha256(candidate.launch)
    return {
        "launch_sha256": launch_sha256,
        "source_launch_sha256": source_launch_sha256,
        "mapping_sha256": staging["mapping_sha256"],
        "terminal_admission_sha256": staging["terminal_admission_sha256"],
        "terminal_capture_sha256": staging["terminal_capture_sha256"],
        "raw_terminal_sha256": staging["raw_terminal_sha256"],
        "tar_admission_sha256": staging["tar_admission_sha256"],
        "raw_tar_sha256": staging["raw_tar_sha256"],
        "input_tar_sha256": staging["raw_tar_sha256"],
        "tar_manifest_root_sha256": staging["tar_manifest_root_sha256"],
        "tar_source_sha256": staging["tar_source_sha256"],
        "artifact_file_count": len(artifacts),
        "artifact_tree_sha256": _json_digest(artifacts),
        "validation_report_sha256": _json_digest(report),
        # These hashes are recorded in every winner record, including an
        # A100 winner, so a complete all-A100 certificate still binds the
        # H100 amendment that governed the race's alternate validator.
        "base_validator_sha256": A100_VALIDATOR_SHA256,
        "applied_validator_sha256": (
            A100_VALIDATOR_SHA256
            if candidate.accelerator == "A100"
            else H100_VALIDATOR_SHA256
        ),
        "h100_preterminal_amendment_sha256": H100_AMENDMENT_SHA256,
    }


def _winner_certificate(candidates: tuple[Candidate, ...], results: dict[str, dict[str, Any]], certificate: Path) -> dict[str, Any]:
    by_id = {item.submission_id: item for item in candidates}
    rule = "closed exact A100/H100 pair per shard; both independently valid terminal captures required; native Ray end_time then submission id; no outcome metrics"
    collector_sha256 = _sha256(COLLECTOR_PATH)
    policy = _postterminal_policy()
    policy_sha256 = _sha256(POSTTERMINAL_POLICY)
    closed_sets = policy["candidates"]
    selected: dict[str, dict[str, Any]] = {}
    for shard in (0, 1):
        pair = [item for item in candidates if item.shard_index == shard]
        expected_ids = {closed_sets[str(shard)]["A100"], closed_sets[str(shard)]["H100"]}
        if {item.submission_id for item in pair} != expected_ids:
            return {"state": "invalid", "validation_errors": [f"closed_candidate_set_mismatch:shard{shard}"]}
        # A terminal capture that is pending, malformed, or invalid blocks
        # this shard: selection may never use a provisional one-sided winner.
        if all(results.get(item.submission_id, {}).get("state") == "valid" for item in pair):
            try:
                terminal_times = {
                    item.submission_id: _validated_epoch_ms(
                        results[item.submission_id].get("terminal_time"),
                        f"result_terminal_time:{item.submission_id}",
                    )
                    for item in pair
                }
            except ValueError as exc:
                return {"state": "invalid", "validation_errors": [str(exc)]}
            item = min(pair, key=lambda candidate: (terminal_times[candidate.submission_id], candidate.submission_id))
            try:
                evidence = _winner_evidence(item, results[item.submission_id])
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                return {"state": "invalid", "validation_errors": [str(exc)]}
            selected[str(shard)] = {"campaign": item.campaign, "submission_id": item.submission_id,
                                    "accelerator": item.accelerator,
                                    "terminal_time": terminal_times[item.submission_id],
                                    "evidence": evidence}
    all_evidence: dict[str, Any] = {}
    if set(selected) == {"0", "1"}:
        try:
            all_evidence = {item.submission_id: _winner_evidence(item, results[item.submission_id]) for item in candidates}
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            return {"state": "invalid", "validation_errors": [str(exc)]}
    if certificate.exists():
        try:
            prior = _load_json(certificate, "winner_certificate")
            winners = prior.get("winners")
            if (prior.get("schema_version") != 4
                    or prior.get("race") != "graph_only_no_premise_a100_h100_20260727"
                    or prior.get("collector_sha256") != collector_sha256
                    or prior.get("postterminal_portability_policy_sha256") != policy_sha256
                    or prior.get("prior_portability_audit_sha256") != PRIOR_PORTABILITY_AUDIT_SHA256
                    or prior.get("complete") is not True
                    or prior.get("automatic_loser_stop") is not False
                    or prior.get("selection_rule") != rule
                    or not isinstance(winners, dict) or set(winners) != {"0", "1"}
                    or winners != selected or prior.get("candidate_evidence") != all_evidence):
                raise ValueError("winner_certificate_shape")
            for shard, winner in winners.items():
                candidate = by_id.get(winner.get("submission_id") if isinstance(winner, dict) else None)
                if (candidate is None or candidate.shard_index != int(shard)
                        or results[candidate.submission_id].get("state") != "valid"
                        or winner != selected[shard]):
                    raise ValueError("cached_winner_not_currently_revalidated")
            return prior
        except (OSError, ValueError, json.JSONDecodeError):
            return {"state": "invalid", "validation_errors": ["cached_winner_certificate_invalid"]}
    certificate_value = {"schema_version": 4, "race": "graph_only_no_premise_a100_h100_20260727",
                         "collector_sha256": collector_sha256, "selection_rule": rule,
                         "postterminal_portability_policy_sha256": policy_sha256,
                         "prior_portability_audit_sha256": PRIOR_PORTABILITY_AUDIT_SHA256,
                         "automatic_loser_stop": False, "winners": selected,
                         "candidate_evidence": all_evidence,
                         "complete": set(selected) == {"0", "1"}}
    if certificate_value["complete"]:
        _atomic_json(certificate, certificate_value)
    return certificate_value


def run_once(*, evidence_root: Path = EVIDENCE_ROOT, collected: Path = COLLECTED,
             status_path: Path = STATUS_PATH, certificate_path: Path = CERTIFICATE_PATH) -> dict[str, Any]:
    candidates = load_candidates()
    results = {item.submission_id: collect_candidate(item, evidence_root, collected) for item in candidates}
    winner = _winner_certificate(candidates, results, certificate_path)
    status = {"schema_version": 1, "updated_utc": _utc_now(), "automatic_loser_stop": False,
              "collector_sha256": _sha256(COLLECTOR_PATH), "credentials_accessed": False,
              "postterminal_portability_policy_sha256": _sha256(POSTTERMINAL_POLICY),
              "prior_portability_audit_sha256": PRIOR_PORTABILITY_AUDIT_SHA256,
              "candidates": [{"campaign": item.campaign, "submission_id": item.submission_id,
              "s3_uri": item.s3_uri, "logical_shard": item.shard_index, "accelerator": item.accelerator,
              "collection": results[item.submission_id]} for item in candidates], "winner_certificate": winner}
    _atomic_json(status_path, status)
    return status


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root", type=Path, default=EVIDENCE_ROOT)
    parser.add_argument("--collected", type=Path, default=COLLECTED)
    parser.add_argument("--status", type=Path, default=STATUS_PATH)
    parser.add_argument("--certificate", type=Path, default=CERTIFICATE_PATH)
    parser.add_argument("--interval-seconds", type=float)
    parser.add_argument("--compact", action="store_true")
    args = parser.parse_args(argv)
    if args.interval_seconds is not None and args.interval_seconds < 10:
        parser.error("--interval-seconds must be at least 10")
    while True:
        status = run_once(
            evidence_root=args.evidence_root, collected=args.collected,
            status_path=args.status, certificate_path=args.certificate,
        )
        output = status
        if args.compact:
            output = {
                "updated_utc": status["updated_utc"],
                "candidate_states": {
                    item["submission_id"]: item["collection"]["state"]
                    for item in status["candidates"]
                },
                "winner_complete": status["winner_certificate"].get("complete"),
                "winner_submission_ids": {
                    shard: value["submission_id"]
                    for shard, value in status["winner_certificate"].get("winners", {}).items()
                },
            }
        print(json.dumps(output, sort_keys=True), flush=True)
        if args.interval_seconds is None:
            return 0
        try:
            time.sleep(args.interval_seconds)
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
