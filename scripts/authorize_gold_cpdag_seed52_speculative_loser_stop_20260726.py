#!/usr/bin/env python3
"""Superseded loser-stop authorizer retained as an inert audit surface.

The old one-sided certificate format is no longer authoritative.  Every
invocation fails closed and emits no command; the paired shared selector never
automatically stops either completed racer.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.gold_cpdag_seed52_speculative_race_protocol_20260726 import RACE_ID, contract_for, load_object, sha256


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def authorize(certificate: dict[str, Any], live: dict[str, Any], loser_role: str) -> dict[str, Any]:
    # Unconditional and first: no legacy certificate or live attestation can
    # recreate a stop path after the paired shared selector was introduced.
    return {
        "schema_version": "legacy-gold-stop-authorizer-disabled/v1",
        "kind": "gold_cpdag_seed52_speculative_manual_loser_stop_authorization",
        "race_id": RACE_ID,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "offline_only": True,
        "executed": False,
        "authorization_errors": ["superseded_by_gold_seed52_shared_selector_v2"],
        "authorized": False,
        "winner": None,
        "loser": contract_for(loser_role),
        "winner_validation_sha256": None,
        "loser_live_attestation": None,
        "manual_command_argv": None,
        "operator_instruction": "Disabled: do not stop either paired racer through the legacy path.",
    }

    # Historical implementation below is intentionally unreachable and kept
    # only for forensic comparison with already-persisted legacy artifacts.
    errors: list[str] = []
    expected_loser = contract_for(loser_role)
    winner = certificate.get("winner")
    loser = certificate.get("loser")
    if certificate.get("kind") != "gold_cpdag_seed52_speculative_winner_validation" or certificate.get("race_id") != RACE_ID:
        errors.append("winner_certificate_identity")
    if certificate.get("stop_authorized") is not True or certificate.get("validation_errors") != []:
        errors.append("winner_not_fully_validated")
    if not isinstance(winner, dict) or winner.get("role") == loser_role:
        errors.append("winner_loser_role")
    if not isinstance(loser, dict) or any(loser.get(key) != expected_loser[key] for key in ("role", "campaign", "submission_id", "hardware", "tensor_parallel_size")):
        errors.append("loser_contract")
    for key in ("campaign", "submission_id", "hardware", "tensor_parallel_size"):
        if live.get(key) != expected_loser[key]:
            errors.append(f"loser_live_{key}")
    if live.get("status") != "RUNNING":
        errors.append("loser_not_running")
    if live.get("observed_after_winner_validation") is not True:
        errors.append("loser_live_not_observed_after_winner_validation")
    command = [
        "/Users/wentsun/ray-jobs/venv/bin/ray", "job", "stop",
        "--address", "http://127.0.0.1:18265",
        expected_loser["submission_id"],
    ]
    return {
        "schema_version": 1, "kind": "gold_cpdag_seed52_speculative_manual_loser_stop_authorization", "race_id": RACE_ID,
        "created_utc": datetime.now(timezone.utc).isoformat(), "offline_only": True, "executed": False,
        "authorization_errors": errors, "authorized": not errors, "winner": winner, "loser": expected_loser,
        "winner_validation_sha256": None, "loser_live_attestation": live,
        "manual_command_argv": command if not errors else None,
        "operator_instruction": "Only if authorized=true, run exactly manual_command_argv as a separate operator action; this script never executes it.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--winner-validation", type=Path, required=True)
    parser.add_argument("--loser-live-attestation", type=Path, required=True)
    parser.add_argument("--loser", choices=("a100", "h100"), required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    certificate = load_object(args.winner_validation, "winner_validation")
    live = load_object(args.loser_live_attestation, "loser_live_attestation")
    authorization = authorize(certificate, live, args.loser)
    authorization["winner_validation_sha256"] = sha256(args.winner_validation)
    atomic_json(args.out, authorization)
    print(json.dumps({"out": str(args.out.resolve()), "authorized": authorization["authorized"], "manual_command_argv": authorization["manual_command_argv"], "errors": authorization["authorization_errors"]}, sort_keys=True))
    return 0 if authorization["authorized"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
