#!/usr/bin/env python3
"""Fail-closed guard for exact superseded full-seed Ray submissions.

Ray 2.39 can keep a resource-pending job displayed as PENDING after the stop
endpoint has accepted the request.  This guard only observes the immutable
superseded IDs below and reissues stop requests while any of them remains
PENDING or becomes RUNNING.  It never discovers or acts on arbitrary jobs.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable


SUPERSEDED_JOBS: tuple[dict[str, str], ...] = (
    # Original BLCR shard-01/02 submissions, superseded before inference.
    {"cluster": "blcr", "dashboard": "http://127.0.0.1:18268", "submission_id": "raysubmit_yTzLqAbw4KnSxTfT"},
    {"cluster": "blcr", "dashboard": "http://127.0.0.1:18268", "submission_id": "raysubmit_CkizEjiEEk9VpmSu"},
    {"cluster": "blcr", "dashboard": "http://127.0.0.1:18268", "submission_id": "raysubmit_wn46a3nCdbKjrMP5"},
    {"cluster": "blcr", "dashboard": "http://127.0.0.1:18268", "submission_id": "raysubmit_Dn4VYznErvKNK97p"},
    {"cluster": "blcr", "dashboard": "http://127.0.0.1:18268", "submission_id": "raysubmit_yXaEYT7iheFcuyx9"},
    {"cluster": "blcr", "dashboard": "http://127.0.0.1:18268", "submission_id": "raysubmit_TmkjZsj52rFm1MAL"},
    {"cluster": "blcr", "dashboard": "http://127.0.0.1:18268", "submission_id": "raysubmit_bmEMUdhXQ9dXkxTG"},
    {"cluster": "blcr", "dashboard": "http://127.0.0.1:18268", "submission_id": "raysubmit_xjPLKPmV3jmag3Sq"},
    {"cluster": "blcr", "dashboard": "http://127.0.0.1:18268", "submission_id": "raysubmit_FUvwxLVGGq6nyz6R"},
    {"cluster": "blcr", "dashboard": "http://127.0.0.1:18268", "submission_id": "raysubmit_36ayAi8uMxNMfT3p"},
    {"cluster": "blcr", "dashboard": "http://127.0.0.1:18268", "submission_id": "raysubmit_Fc5pxsBcLHp7XPig"},
    {"cluster": "blcr", "dashboard": "http://127.0.0.1:18268", "submission_id": "raysubmit_S3ZtQjcBMveJw8bt"},
    # Petko shard-02 submissions, superseded by the matched UAT H100 block.
    {"cluster": "petko", "dashboard": "http://127.0.0.1:18267", "submission_id": "raysubmit_jG8gqHyd1NBp52NC"},
    {"cluster": "petko", "dashboard": "http://127.0.0.1:18267", "submission_id": "raysubmit_GAYa7zxB8wtUzdg7"},
    {"cluster": "petko", "dashboard": "http://127.0.0.1:18267", "submission_id": "raysubmit_6hwtVTawAchxg9m4"},
    {"cluster": "petko", "dashboard": "http://127.0.0.1:18267", "submission_id": "raysubmit_dJueXmdw4UGBUHTD"},
    {"cluster": "petko", "dashboard": "http://127.0.0.1:18267", "submission_id": "raysubmit_vqNmd7TMdnuZu9Qr"},
    {"cluster": "petko", "dashboard": "http://127.0.0.1:18267", "submission_id": "raysubmit_LJpCv3ZcRQbRnY69"},
)

STOPPABLE_STATUSES = frozenset({"PENDING", "RUNNING"})


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def http_json(url: str, method: str, timeout: float) -> dict[str, Any]:
    request = urllib.request.Request(url, method=method)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected JSON object from {url}")
    return payload


def inspect_once(
    *,
    enforce: bool,
    timeout: float,
    requester: Callable[[str, str, float], dict[str, Any]] = http_json,
) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    for spec in SUPERSEDED_JOBS:
        submission_id = spec["submission_id"]
        job_url = f"{spec['dashboard']}/api/jobs/{submission_id}"
        record: dict[str, Any] = {
            "cluster": spec["cluster"],
            "submission_id": submission_id,
            "checked_utc": utc_now(),
            "status": "UNREACHABLE",
            "driver_id": None,
            "stop_attempted": False,
            "stop_accepted": None,
            "errors": [],
        }
        try:
            job = requester(job_url, "GET", timeout)
            record["status"] = str(job.get("status", "UNKNOWN"))
            driver = job.get("driver_info")
            if isinstance(driver, dict):
                record["driver_id"] = driver.get("id")
            if enforce and record["status"] in STOPPABLE_STATUSES:
                record["stop_attempted"] = True
                receipt = requester(f"{job_url}/stop", "POST", timeout)
                record["stop_accepted"] = receipt.get("stopped") is True
                record["stop_receipt"] = receipt
        except (OSError, ValueError, urllib.error.URLError, json.JSONDecodeError) as exc:
            record["errors"].append(f"{type(exc).__name__}: {exc}")
        records.append(record)

    statuses: dict[str, int] = {}
    for record in records:
        statuses[record["status"]] = statuses.get(record["status"], 0) + 1
    stop_attempts = [record for record in records if record["stop_attempted"]]
    return {
        "schema_version": 1,
        "generated_utc": utc_now(),
        "scope": "exact_18_superseded_full_seed_submission_ids_only",
        "enforce": enforce,
        "counts": {
            "jobs": len(records),
            "by_status": statuses,
            "stop_attempted": len(stop_attempts),
            "stop_accepted": sum(record["stop_accepted"] is True for record in stop_attempts),
            "errors": sum(bool(record["errors"]) for record in records),
            "drivers_present": sum(record["driver_id"] is not None for record in records),
        },
        "records": records,
    }


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--enforce", action="store_true", help="Reissue stop for exact PENDING/RUNNING IDs.")
    parser.add_argument("--watch", action="store_true")
    parser.add_argument("--interval", type=float, default=30.0)
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "experiments/rebuttal_20260726/full_seed_matched/collected/"
            "superseded_guard_status.json"
        ),
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    while True:
        result = inspect_once(enforce=args.enforce, timeout=args.timeout)
        atomic_json(args.output, result)
        print(json.dumps({"output": str(args.output), **result["counts"]}, sort_keys=True), flush=True)
        if not args.watch:
            return 0 if result["counts"]["errors"] == 0 else 1
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
