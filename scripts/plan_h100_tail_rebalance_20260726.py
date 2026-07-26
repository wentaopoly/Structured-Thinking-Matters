#!/usr/bin/env python3
"""Produce a read-only, fail-closed plan for H100 full-seed tail migration.

The planner reads only locally collected campaign state.  It has no HTTP
client, Ray CLI, Kubernetes client, or job-mutation code.  A recommendation is
therefore not an authorization to submit: the emitted gates document the
additional live checks that must pass immediately before a stop-before-submit
migration.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN_DIR = ROOT / "experiments/rebuttal_20260726/full_seed_matched"
DEFAULT_LIVE = CAMPAIGN_DIR / "collected/live_collection_status.json"
DEFAULT_AGGREGATE = CAMPAIGN_DIR / "collected/full_seed_aggregate_status.json"
METHODS = ("baseline_enhanced", "structured_enhanced")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def logical_key(job: dict[str, Any]) -> str:
    return (
        f"{job['method']}/seed={int(job['seed'])}/"
        f"shard={int(job['shard'])}"
    )


def _arm_key(method: str, seed: int) -> str:
    return f"{method}/seed={seed}"


def _other_method(method: str) -> str:
    if method == METHODS[0]:
        return METHODS[1]
    if method == METHODS[1]:
        return METHODS[0]
    raise ValueError(f"unexpected method: {method}")


def candidate_rows(
    live: dict[str, Any], aggregate: dict[str, Any]
) -> list[dict[str, Any]]:
    missing_keys = set(aggregate.get("missing_keys", []))
    arms = aggregate.get("arms", {})
    rows: list[dict[str, Any]] = []

    for job in live.get("jobs", []):
        if job.get("cluster") != "blcr":
            continue
        if job.get("ray_status") != "PENDING":
            continue
        if int(job.get("shard", -1)) not in (0, 3):
            continue
        if job.get("validation_state") != "not_collectable":
            continue
        key = logical_key(job)
        if key not in missing_keys:
            continue

        method = str(job["method"])
        seed = int(job["seed"])
        shard = int(job["shard"])
        arm = arms.get(_arm_key(method, seed), {})
        other_arm = arms.get(_arm_key(_other_method(method), seed), {})
        missing_shards = [int(value) for value in arm.get("missing_shards", [])]
        other_missing = [
            int(value) for value in other_arm.get("missing_shards", [])
        ]
        completes_arm = missing_shards == [shard]
        paired_seed_one_shard_each = (
            len(missing_shards) == 1 and len(other_missing) == 1
        )

        rows.append(
            {
                "logical_key": key,
                "submission_id": job["submission_id"],
                "campaign": job["campaign"],
                "cluster": job["cluster"],
                "method": method,
                "seed": seed,
                "shard": shard,
                "ray_status": job["ray_status"],
                "driver_exit_code": job.get("driver_exit_code"),
                "validation_state": job["validation_state"],
                "completes_arm": completes_arm,
                "paired_seed_one_shard_each": paired_seed_one_shard_each,
                "arm_missing_shards_before": missing_shards,
                "other_method_missing_shards_before": other_missing,
                "rank_reason": [],
            }
        )

    rows.sort(
        key=lambda row: (
            -int(row["completes_arm"]),
            -int(row["paired_seed_one_shard_each"]),
            -int(row["shard"] == 3),
            row["seed"],
            row["method"],
        )
    )
    for index, row in enumerate(rows, start=1):
        reasons: list[str] = []
        if row["completes_arm"]:
            reasons.append("completes_one_method_seed_arm")
        if row["paired_seed_one_shard_each"]:
            reasons.append("both_methods_for_seed_are_one_shard_from_complete")
        if row["shard"] == 3:
            reasons.append("parallelizes_the_explicit_shard03_tail")
        if not reasons:
            reasons.append("remaining_blcr_pending_key")
        row["rank"] = index
        row["rank_reason"] = reasons
    return rows


def build_plan(
    live: dict[str, Any],
    aggregate: dict[str, Any],
    *,
    target_cluster: str,
    target_free_h100: int,
) -> dict[str, Any]:
    candidates = candidate_rows(live, aggregate)
    selected = candidates[0] if candidates else None
    gates = {
        "local_authoritative_state": {
            "passed": bool(selected),
            "requires": [
                "source logical key is in aggregate missing_keys",
                "source cluster is BLCR",
                "source Ray status is PENDING",
                "source validation_state is not_collectable",
                "source shard is 00 or 03",
            ],
        },
        "target_capacity": {
            "passed": target_free_h100 >= 1,
            "observed_free_h100": target_free_h100,
            "requires": [
                "target worker is physically H100",
                "Ray reports at least one unreserved H100",
                "no external placement group owns the GPU",
                "target canonical queue will not start a duplicate key",
            ],
        },
        "mandatory_live_pre_stop_checks": {
            "passed": False,
            "requires": [
                "GET source job immediately before stop: status PENDING",
                "source driver_info is absent and no live task/actor exists",
                "source log has no inference, evaluation, or prediction markers",
                "source campaign/key S3 prefix has no restorable output",
                "new target campaign/key S3 prefix does not exist",
            ],
        },
        "mandatory_stop_before_submit": {
            "passed": False,
            "requires": [
                "stop only the exact selected source submission_id",
                "stop response is accepted",
                "post-stop GET reports STOPPED and no driver/task/actor",
                "add stopped source ID to immutable duplicate guard",
                "submit exactly one replacement after all prior gates pass",
            ],
        },
        "mandatory_post_submit_checks": {
            "passed": False,
            "requires": [
                "replacement requests GPU=1 and accelerator_type:H100",
                "replacement frozen model/dataset/shard hashes match source",
                "replacement has a unique campaign and S3 prefix",
                "authoritative watcher maps the logical key to only replacement",
                "24-key uniqueness audit passes",
            ],
        },
    }
    ready = all(
        gate["passed"]
        for gate in (
            gates["local_authoritative_state"],
            gates["target_capacity"],
            gates["mandatory_live_pre_stop_checks"],
            gates["mandatory_stop_before_submit"],
            gates["mandatory_post_submit_checks"],
        )
    )
    return {
        "schema_version": 1,
        "generated_utc": utc_now(),
        "read_only": True,
        "mutating_capabilities": [],
        "target_cluster": target_cluster,
        "target_free_h100": target_free_h100,
        "selected_candidate": selected,
        "candidates": candidates,
        "gates": gates,
        "ready_to_submit": ready,
        "decision": (
            "WAIT_FOR_TARGET_H100_AND_RUN_ALL_LIVE_GATES"
            if selected and target_free_h100 < 1
            else (
                "RUN_LIVE_GATES_BEFORE_ANY_STOP"
                if selected
                else "NO_ELIGIBLE_BLCR_PENDING_CANDIDATE"
            )
        ),
        "interpretation_guard": (
            "This plan never stops or submits jobs. Even with free target "
            "capacity, ready_to_submit remains false until every live "
            "stop-before-submit and post-submit gate is independently proven."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live-status", type=Path, default=DEFAULT_LIVE)
    parser.add_argument("--aggregate-status", type=Path, default=DEFAULT_AGGREGATE)
    parser.add_argument("--target-cluster", default="UAT")
    parser.add_argument("--target-free-h100", type=int, default=0)
    args = parser.parse_args()
    if args.target_free_h100 < 0:
        raise SystemExit("--target-free-h100 must be non-negative")

    live = json.loads(args.live_status.read_text())
    aggregate = json.loads(args.aggregate_status.read_text())
    plan = build_plan(
        live,
        aggregate,
        target_cluster=args.target_cluster,
        target_free_h100=args.target_free_h100,
    )
    print(json.dumps(plan, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
