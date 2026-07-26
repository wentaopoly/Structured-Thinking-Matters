#!/usr/bin/env python3
"""Offline winner validation for the A100/H100 seed-52 speculative race.

This script validates one completed candidate only.  It has no collector,
network client, or stop capability.  A successful certificate is a necessary
input to the separate manual loser-stop authorization script; it is not a
stop request itself.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.gold_cpdag_seed52_speculative_race_protocol_20260726 import (
    DATASET_SHA256, DECODER, FROZEN_128_IDS_SHA256, MODEL_REVISION, ORACLE_SHA256,
    RACE_ID, contract_for, json_digest, load_object, sha256,
)

ROOT = Path(__file__).resolve().parents[1]


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def validator_module() -> Any:
    path = ROOT / "analysis/validate_gold_cpdag_decomposition_20260726.py"
    spec = importlib.util.spec_from_file_location("gold_cpdag_race_validator", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("unable to load gold validator")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate_exit(value: dict[str, Any], contract: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if value.get("exit_code", value.get("returncode")) != 0:
        errors.append("exit_code_not_zero")
    for key in ("campaign", "submission_id", "hardware", "tensor_parallel_size", "finished_utc"):
        if key not in value:
            errors.append(f"exit_missing_{key}")
    if value.get("campaign") != contract["campaign"]:
        errors.append("exit_campaign")
    if value.get("submission_id") != contract["submission_id"]:
        errors.append("exit_submission_id")
    if value.get("hardware") != contract["hardware"]:
        errors.append("exit_hardware")
    if value.get("tensor_parallel_size") != contract["tensor_parallel_size"]:
        errors.append("exit_tensor_parallel_size")
    return errors


def validate_contract(run_dir: Path, declaration: dict[str, Any], contract: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    try:
        plan = load_object(run_dir / "frozen_plan.json", "frozen_plan")
    except ValueError as exc:
        return [str(exc)]
    decoder = plan.get("decoder")
    ids = plan.get("tier_ids", {}).get("128") if isinstance(plan.get("tier_ids"), dict) else None
    if plan.get("dataset_sha256") != DATASET_SHA256: errors.append("plan_dataset_sha256")
    if plan.get("oracle_sha256") != ORACLE_SHA256: errors.append("plan_oracle_sha256")
    if not isinstance(decoder, dict):
        errors.append("plan_decoder_not_object")
    else:
        for key in ("seed", "temperature", "top_p", "top_k", "min_p", "max_tokens_kg", "max_tokens_answer", "max_model_len", "batch_size", "tensor_parallel_size"):
            if decoder.get(key) != DECODER[key]:
                errors.append(f"plan_decoder_{key}")
        revision = decoder.get("model_revision")
        if not isinstance(revision, str) or not MODEL_REVISION.startswith(revision):
            errors.append("plan_decoder_model_revision")
    if not isinstance(ids, list) or len(ids) != 128 or json_digest(ids) != FROZEN_128_IDS_SHA256:
        errors.append("plan_frozen_128_ids")
    if declaration.get("campaign") != contract["campaign"]:
        errors.append("declaration_campaign")
    model = declaration.get("model")
    if not isinstance(model, dict) or model.get("revision") != MODEL_REVISION:
        errors.append("declaration_model_revision")
    sample = declaration.get("sample_policy")
    if not isinstance(sample, dict) or sample.get("fixed_tier") != 128:
        errors.append("declaration_fixed_tier")
    if contract["role"] == "h100":
        hardware = declaration.get("hardware")
        if not isinstance(hardware, dict) or hardware.get("accelerator") != "H100" or hardware.get("tensor_parallel_size") != 1:
            errors.append("h100_declaration_hardware")
        if not isinstance(sample, dict) or sample.get("tier_ids_sha256") != FROZEN_128_IDS_SHA256:
            errors.append("h100_declaration_frozen_ids")
    return errors


def build_certificate(role: str, run_dir: Path, declaration_path: Path, exit_path: Path) -> dict[str, Any]:
    contract = contract_for(role)
    declaration = load_object(declaration_path, "declaration")
    exit_record = load_object(exit_path, "exit_attestation")
    validator = validator_module()
    with (ROOT / "datasets/corr2cause/test.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    oracle = json.loads((ROOT / "analysis/oracle_cpdag_id.json").read_text(encoding="utf-8"))
    audit = json.loads((ROOT / "analysis/label_audit_results.json").read_text(encoding="utf-8"))
    errors = validate_exit(exit_record, contract) + validate_contract(run_dir, declaration, contract)
    report = validator.validate_run(run_dir, rows, oracle, audit)
    errors.extend(f"gold_validator:{error}" for error in report.get("validation_errors", []))
    if report.get("outcome_evidence") is not True:
        errors.append("gold_validator_outcome_evidence_not_true")
    winner = {
        "role": role, "campaign": contract["campaign"], "submission_id": contract["submission_id"],
        "hardware": contract["hardware"], "tensor_parallel_size": contract["tensor_parallel_size"],
        "frozen_128_ids_sha256": report.get("frozen_128_ids_sha256"),
        "validator_artifact_sha256": report.get("input_artifact_sha256", {}),
        "declaration_sha256": sha256(declaration_path), "exit_attestation_sha256": sha256(exit_path),
    }
    loser = contract_for("h100" if role == "a100" else "a100")
    return {
        "schema_version": 1, "kind": "gold_cpdag_seed52_speculative_winner_validation", "race_id": RACE_ID,
        "created_utc": datetime.now(timezone.utc).isoformat(), "offline_only": True, "automatic_loser_stop": False,
        "winner": winner, "loser": loser, "validation_errors": errors,
        "gold_validator_outcome_evidence": report.get("outcome_evidence") is True,
        "exit_code_zero": not any(error.startswith("exit_") for error in errors),
        "complete_artifact_validated": not any(error.startswith(("gold_validator:", "plan_", "declaration_", "h100_")) for error in errors),
        "stop_authorized": not errors,
        "stop_authorization_note": "No stop was issued. A separate explicit script must also verify a live loser attestation.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", choices=("a100", "h100"), required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--declaration", type=Path, required=True)
    parser.add_argument("--exit-attestation", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    certificate = build_certificate(args.candidate, args.run_dir.resolve(), args.declaration.resolve(), args.exit_attestation.resolve())
    atomic_json(args.out, certificate)
    print(json.dumps({"out": str(args.out.resolve()), "winner": certificate["winner"], "stop_authorized": certificate["stop_authorized"], "validation_errors": certificate["validation_errors"]}, sort_keys=True))
    return 0 if certificate["stop_authorized"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
