#!/usr/bin/env python3
"""Validate a secret-free external H100 attestation before preparing a launch.

This tool deliberately performs no network, Ray, S3, SSH, or Kubernetes call.
An authorized operator must create the attestation immediately before launch.
"""
from __future__ import annotations
import argparse, hashlib, json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("scripts/ray_seed62_turn2_factorial_h100_20260727.py", "analysis/validate_seed62_turn2_factorial_h100_20260727.py", "scripts/ray_seed62_turn2_factorial_blcr_h100_bootstrap_20260727.py", "scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py", "scripts/ray_gold_cpdag_turn2_no_premise_20260726.py", "scripts/ray_gold_cpdag_decomposition_20260724.py", "scripts/ray_graph_only_validity_no_premise_blcr_a100_bootstrap_20260726.py", "scripts/ray_run_qwen35_full_id_one.py", "datasets/corr2cause/test.csv", "analysis/oracle_cpdag_id.json", "pyproject.toml", "run.py", "src/__init__.py", "src/cladder.py", "src/config.py", "src/evaluate.py", "src/pipeline.py", "src/prompts.py", "src/s3_artifacts.py", "src/schema.py", "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/results.json", "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/frozen_plan.json", "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json")
EXPECTED_INPUTS = {"datasets/corr2cause/test.csv": "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be", "analysis/oracle_cpdag_id.json": "970fe2d254a71c727280989cd01b8697db43239c9e2e56a188fd25203f80319e", "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/results.json": "f3eb2a5427cf6c768a058d4f9a2aed352053db9ce8ea8fed75f248093d8a8ae4", "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/frozen_plan.json": "e311077f59d08ed9232394261d479caad717de658fe661d054301cdf92d8db90", "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"}

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()

def validate(attestation: dict, campaign: str, job_id: str, output_prefix: str, *, now: datetime | None = None, max_age_seconds: int = 300) -> list[str]:
    errors = []
    now = now or datetime.now(timezone.utc)
    try:
        created = datetime.fromisoformat(attestation["created_utc"].replace("Z", "+00:00"))
        age = (now - created).total_seconds()
        if age < -30 or age > max_age_seconds:
            errors.append("operational_attestation_not_fresh")
    except (KeyError, TypeError, ValueError):
        errors.append("operational_attestation_time_invalid")
    mode = attestation.get("submission_mode", "immediate")
    physical = attestation.get("physical_h100", {})
    logical = attestation.get("logical_ray", {})
    if mode == "immediate":
        if not (physical.get("idle_count") in (1, 2) and physical.get("all_target_gpus_h100") is True): errors.append("physical_h100_idle_not_proven")
        if logical.get("idle_gpu_count", 0) < 1: errors.append("logical_ray_idle_not_proven")
    elif mode == "queue_for_next_h100":
        if physical.get("capacity_count", 0) < 1 or physical.get("all_target_gpus_h100") is not True: errors.append("physical_h100_capacity_not_proven")
        if logical.get("gpu_total", 0) < 1: errors.append("logical_ray_queue_not_proven")
    else:
        errors.append("submission_mode_invalid")
    runtime = attestation.get("runtime", {})
    if runtime.get("model_revision") != "fc05daec18b0a78c049392ed2e771dde82bdf654" or runtime.get("model_config_sha256") != "f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c" or runtime.get("model_weight_index_sha256") != "b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6" or runtime.get("tp") != 1 or runtime.get("compiler") not in ("gcc", "clang") or not runtime.get("compiler_version") or not runtime.get("vllm_version") or not runtime.get("cuda_version") or not runtime.get("fingerprint"): errors.append("compiler_or_runtime_not_attested")
    identity = attestation.get("candidate", {})
    if (identity.get("campaign"), identity.get("job_id"), identity.get("output_prefix")) != (campaign, job_id, output_prefix): errors.append("candidate_identity_mismatch")
    if identity.get("ray_job_absent") is not True: errors.append("ray_job_id_not_absent")
    if identity.get("output_prefix_empty") is not True: errors.append("output_prefix_not_empty")
    if any("outcome" in str(key).lower() or "metric" in str(key).lower() for key in attestation): errors.append("outcome_fields_forbidden_in_scheduling_attestation")
    return errors

def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--attestation", required=True); parser.add_argument("--campaign", required=True); parser.add_argument("--job-id", required=True); parser.add_argument("--output-prefix", required=True); parser.add_argument("--out", required=True); parser.add_argument("--max-age-seconds", type=int, default=300)
    args = parser.parse_args(); value = json.loads(Path(args.attestation).read_text()); errors = validate(value, args.campaign, args.job_id, args.output_prefix, max_age_seconds=args.max_age_seconds)
    hashes = {item: sha256(ROOT / item) for item in REQUIRED if (ROOT / item).is_file()}
    if len(hashes) != len(REQUIRED): errors.append("required_local_package_member_missing")
    if any(hashes.get(path) != expected for path, expected in EXPECTED_INPUTS.items()): errors.append("model_data_oracle_or_source_hash_drift")
    mode = value.get("submission_mode", "immediate")
    result = {"created_utc": value.get("created_utc"), "submission_mode": mode, "passed": not errors, "gate": {"operational_attestation_fresh": not any(x in ("operational_attestation_not_fresh", "operational_attestation_time_invalid") for x in errors), "physical_h100_idle": mode == "immediate" and not any(x == "physical_h100_idle_not_proven" for x in errors), "logical_ray_idle": mode == "immediate" and not any(x == "logical_ray_idle_not_proven" for x in errors), "queue_admissible": mode == "queue_for_next_h100" and not any(x in ("physical_h100_capacity_not_proven", "logical_ray_queue_not_proven") for x in errors), "compiler_runtime": not any(x == "compiler_or_runtime_not_attested" for x in errors), "ray_job_id_absent": not any(x == "ray_job_id_not_absent" for x in errors), "output_prefix_empty": not any(x == "output_prefix_not_empty" for x in errors)}, "candidate": {"campaign": args.campaign, "job_id": args.job_id, "output_prefix": args.output_prefix}, "target": value.get("target"), "remote_zip": value.get("remote_zip"), "code_and_input_sha256": hashes, "validation_errors": errors, "scheduling_outcome_metrics_used": False}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True); Path(args.out).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True)); return 0 if result["passed"] else 1
if __name__ == "__main__": raise SystemExit(main())
