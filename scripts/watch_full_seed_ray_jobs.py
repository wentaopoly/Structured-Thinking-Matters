#!/usr/bin/env python3
"""Read-only collector for the authoritative 24-job full-seed Ray campaign.

This program deliberately makes only HTTP GET requests to local Ray dashboard
APIs.  It never calls the Ray CLI and has no submit, stop, delete, or other
job-mutating code path.  Successful jobs are copied from their final log
markers into the local ``collected`` directory after strict validation.
"""

from __future__ import annotations

import argparse
import base64
import csv
import gzip
import hashlib
import json
import math
import os
import tempfile
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN_DIR = ROOT / "experiments/rebuttal_20260726/full_seed_matched"
COLLECTED_DIR = CAMPAIGN_DIR / "collected"
SHARD_DIR = ROOT / "datasets/corr2cause_shards/attested_fullid_weighted4"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
FULL_DATASET_SHA256 = "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
DATASET_NAME = "causal-nlp/corr2cause"
EXPECTED_TOTAL_RECORDS = 1162


@dataclass(frozen=True)
class JobSpec:
    cluster: str
    dashboard: str
    campaign: str
    shard: int
    method: str
    seed: int
    submission_id: str


def _jobs_for(
    cluster: str,
    dashboard: str,
    campaign: str,
    shard: int,
    pairs: tuple[tuple[int, str, str], ...],
) -> tuple[JobSpec, ...]:
    """Build baseline/structured specifications in seed order."""
    return tuple(
        JobSpec(cluster, dashboard, campaign, shard, method, seed, submission_id)
        for seed, baseline_id, structured_id in pairs
        for method, submission_id in (
            ("baseline_enhanced", baseline_id),
            ("structured_enhanced", structured_id),
        )
    )


JOBS = (
    JobSpec(
        "blcr",
        "http://127.0.0.1:18268",
        "qwen35-attested-fullid-fc05daec-20260726-v3-blcr-head",
        0,
        "baseline_enhanced",
        42,
        "raysubmit_NWLgNz3gqNxEJHSA",
    ),
    JobSpec(
        "blcr",
        "http://127.0.0.1:18268",
        "qwen35-attested-fullid-fc05daec-20260726-v10-blcr-h100-failed-recovery-s42s00",
        0,
        "structured_enhanced",
        42,
        "raysubmit_Q35H100REC42S00V10",
    ),
    JobSpec(
        "blcr",
        "http://127.0.0.1:18268",
        "qwen35-attested-fullid-fc05daec-20260726-v13-blcr-h100-failed-recovery-b52s00",
        0,
        "baseline_enhanced",
        52,
        "raysubmit_Q35H100RECB52S00V13",
    ),
    JobSpec(
        "blcr",
        "http://127.0.0.1:18268",
        "qwen35-attested-fullid-fc05daec-20260726-v3-blcr-head",
        0,
        "structured_enhanced",
        52,
        "raysubmit_sWRGVKzbmd7ZVAfR",
    ),
    JobSpec(
        "blcr",
        "http://127.0.0.1:18268",
        "qwen35-attested-fullid-fc05daec-20260726-v15-blcr-h100-gccfix-b62s00",
        0,
        "baseline_enhanced",
        62,
        "raysubmit_Q35H100RECB62S00V15",
    ),
    JobSpec(
        "blcr",
        "http://127.0.0.1:18268",
        "qwen35-attested-fullid-fc05daec-20260726-v3-blcr-head",
        0,
        "structured_enhanced",
        62,
        "raysubmit_6jAxq5K5sYfUW5fk",
    ),
    *_jobs_for(
        "blcr",
        "http://127.0.0.1:18268",
        "qwen35-attested-fullid-fc05daec-20260726-v5c-blcr-h100-shard03",
        3,
        ((42, "raysubmit_Q35H100S03V5CB42", "raysubmit_Q35H100S03V5CS42"),),
    ),
    JobSpec(
        "uat",
        "http://127.0.0.1:18265",
        "qwen35-attested-fullid-fc05daec-20260726-v12-uat-h100-failed-recovery-b52s03",
        3,
        "baseline_enhanced",
        52,
        "raysubmit_Q35H100RECB52S03V12",
    ),
    JobSpec(
        "uat",
        "http://127.0.0.1:18265",
        "qwen35-attested-fullid-fc05daec-20260726-v11-uat-h100-failed-recovery-s52s03",
        3,
        "structured_enhanced",
        52,
        "raysubmit_Q35H100REC52S03V11",
    ),
    JobSpec(
        "blcr",
        "http://127.0.0.1:18268",
        "qwen35-attested-fullid-fc05daec-20260726-v5c-blcr-h100-shard03",
        3,
        "baseline_enhanced",
        62,
        "raysubmit_Q35H100S03V5CB62",
    ),
    JobSpec(
        "uat",
        "http://127.0.0.1:18265",
        "qwen35-attested-fullid-fc05daec-20260727-v16-uat-h100-recovery-s62s03",
        3,
        "structured_enhanced",
        62,
        "raysubmit_Q35H100REC62S03V16",
    ),
    *_jobs_for(
        "petko",
        "http://127.0.0.1:18267",
        "qwen35-attested-fullid-fc05daec-20260726-v4b-petko-h100",
        1,
        ((42, "raysubmit_Qr2tMzcpzqfHLcLY", "raysubmit_sfGqnahW7ssmGAuM"),
         (52, "raysubmit_26EVqVWDBw2xezSA", "raysubmit_frHdBq6wFJCxTAcQ"),
         (62, "raysubmit_uBeiR87iVBqwEmPQ", "raysubmit_MumCux2uXSmLP8TT")),
    ),
    *_jobs_for(
        "uat",
        "http://127.0.0.1:18265",
        "qwen35-attested-fullid-fc05daec-20260726-v6-uat-h100-reclaim-s02s42",
        2,
        ((42, "raysubmit_syp6HBdE9n6Jz3LG", "raysubmit_qmijcw6vv3A6X6XK"),),
    ),
    *_jobs_for(
        "uat",
        "http://127.0.0.1:18265",
        "qwen35-attested-fullid-fc05daec-20260726-v7-uat-h100-reclaim-s02s5262",
        2,
        ((52, "raysubmit_bHk66ULZRw14wUDj", "raysubmit_bah67x46QGw1gRYA"),
         (62, "raysubmit_brip1ACFQZ3F9vjD", "raysubmit_ueQuJK5pTbq1x1fb")),
    ),
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _atomic_json(path: Path, payload: Any) -> None:
    """Atomically replace a local JSON status/artifact file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def _atomic_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_shards(shard_dir: Path = SHARD_DIR) -> dict[int, dict[str, Any]]:
    """Read the frozen rowwise labels and complexity values from all shards."""
    shards: dict[int, dict[str, Any]] = {}
    for shard in range(4):
        path = shard_dir / f"shard_{shard:02d}.csv"
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        try:
            labels = [int(row["label"]) for row in rows]
            num_variables = [int(row["num_variables"]) for row in rows]
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid frozen shard {path}: {exc}") from exc
        shards[shard] = {
            "path": path,
            "records": len(rows),
            "labels": labels,
            "num_variables": num_variables,
            "sha256": _sha256(path),
        }
    total = sum(item["records"] for item in shards.values())
    if total != EXPECTED_TOTAL_RECORDS:
        raise ValueError(f"frozen shard total {total} != {EXPECTED_TOTAL_RECORDS}")
    return shards


def _extract_between(text: str, begin: str, end: str) -> str | None:
    start = text.find(begin)
    if start < 0:
        return None
    start += len(begin)
    finish = text.find(end, start)
    return text[start:finish].strip() if finish >= 0 else None


def _extract_last_between(text: str, begin: str, end: str) -> str | None:
    """Return the final complete marker block (S3 also emits periodic blocks)."""
    latest: str | None = None
    start = 0
    while True:
        start = text.find(begin, start)
        if start < 0:
            return latest
        content_start = start + len(begin)
        finish = text.find(end, content_start)
        if finish < 0:
            return latest
        latest = text[content_start:finish].strip()
        start = finish + len(end)


def _decode_predictions(payload: str) -> dict[str, Any]:
    raw = gzip.decompress(base64.b64decode(payload, validate=True))
    decoded = json.loads(raw.decode("utf-8"))
    if not isinstance(decoded, dict):
        raise ValueError("compact predictions payload is not a JSON object")
    return decoded


def _json_value(value: Any, field: str, errors: list[str]) -> Any:
    if not isinstance(value, dict):
        errors.append(f"{field} must be an object")
        return {}
    return value


def _same_int(value: Any, expected: int) -> bool:
    try:
        return int(value) == expected and not isinstance(value, bool)
    except (TypeError, ValueError):
        return False


def _validate_completed_job(
    spec: JobSpec, job: dict[str, Any], logs: str, shard: dict[str, Any]
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, list[str], dict[str, Any] | None]:
    """Validate a completed job's immutable final log payloads and metadata."""
    errors: list[str] = []
    if job.get("status") != "SUCCEEDED":
        errors.append(f"Ray status is {job.get('status')!r}, not 'SUCCEEDED'")
    if job.get("submission_id") != spec.submission_id:
        errors.append(
            f"Ray response submission_id is {job.get('submission_id')!r}, expected {spec.submission_id!r}"
        )
    if not _same_int(job.get("driver_exit_code"), 0):
        errors.append(f"driver_exit_code is {job.get('driver_exit_code')!r}, not 0")

    job_metadata = _json_value(job.get("metadata"), "job.metadata", errors)
    checks = {
        "campaign": (job_metadata.get("campaign"), spec.campaign),
        "accelerator": (job_metadata.get("accelerator"), "H100"),
        "method": (job_metadata.get("method"), spec.method),
        "seed": (job_metadata.get("seed"), spec.seed),
        "shard": (job_metadata.get("shard"), spec.shard),
        "model_revision": (job_metadata.get("model_revision"), MODEL_REVISION),
        "dataset_sha256": (job_metadata.get("dataset_sha256"), FULL_DATASET_SHA256),
        "shard_sha256": (job_metadata.get("shard_sha256"), shard["sha256"]),
    }
    for name, (actual, expected) in checks.items():
        matched = _same_int(actual, expected) if name in {"seed", "shard"} else actual == expected
        if not matched:
            errors.append(f"job metadata {name} is {actual!r}, expected {expected!r}")

    evaluation_text = _extract_between(logs, "FINAL_EVALUATION_JSON_BEGIN", "FINAL_EVALUATION_JSON_END")
    predictions_text = _extract_between(
        logs, "FINAL_COMPACT_PREDICTIONS_GZ_B64_BEGIN", "FINAL_COMPACT_PREDICTIONS_GZ_B64_END"
    )
    s3_text = _extract_last_between(logs, "S3_SYNC_SUMMARY_BEGIN", "S3_SYNC_SUMMARY_END")
    evaluation: dict[str, Any] | None = None
    predictions: dict[str, Any] | None = None
    if evaluation_text is None:
        errors.append("missing final evaluation marker")
    else:
        try:
            parsed = json.loads(evaluation_text)
            if not isinstance(parsed, dict):
                raise ValueError("not an object")
            evaluation = parsed
        except (json.JSONDecodeError, ValueError) as exc:
            errors.append(f"invalid final evaluation JSON: {exc}")
    if predictions_text is None:
        errors.append("missing compact predictions marker")
    else:
        try:
            predictions = _decode_predictions(predictions_text)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"invalid compact predictions payload: {exc}")
    if s3_text is None:
        errors.append("missing final S3 summary marker")
    else:
        try:
            receipt = json.loads(s3_text)
            if not isinstance(receipt, dict):
                raise ValueError("not an object")
            if receipt.get("reason") != "success_final":
                errors.append(f"final S3 reason is {receipt.get('reason')!r}, not 'success_final'")
            if not _same_int(receipt.get("error_count"), 0):
                errors.append(f"final S3 error_count is {receipt.get('error_count')!r}, not 0")
        except (json.JSONDecodeError, ValueError) as exc:
            errors.append(f"invalid final S3 summary: {exc}")

    if evaluation is not None:
        final_metadata = _json_value(evaluation.get("metadata"), "evaluation.metadata", errors)
        final_model = _json_value(final_metadata.get("model"), "evaluation.metadata.model", errors)
        final_checks = {
            "method": (final_metadata.get("method"), spec.method),
            "seed": (final_metadata.get("seed"), spec.seed),
            "dataset": (final_metadata.get("dataset"), DATASET_NAME),
            "dataset_path": (final_metadata.get("dataset_path"), f"datasets/corr2cause_shards/attested_fullid_weighted4/shard_{spec.shard:02d}.csv"),
            "model_revision": (final_model.get("model_revision"), MODEL_REVISION),
        }
        for name, (actual, expected) in final_checks.items():
            matched = _same_int(actual, expected) if name == "seed" else actual == expected
            if not matched:
                errors.append(f"evaluation metadata {name} is {actual!r}, expected {expected!r}")

    if evaluation is not None and predictions is not None:
        metrics = _json_value(evaluation.get("evaluation"), "evaluation.evaluation", errors)
        labels = predictions.get("labels")
        predicted = predictions.get("predictions")
        num_variables = predictions.get("num_variables")
        for name, values in (("labels", labels), ("predictions", predicted), ("num_variables", num_variables)):
            if not isinstance(values, list):
                errors.append(f"compact {name} must be a list")
        if all(isinstance(values, list) for values in (labels, predicted, num_variables)):
            expected_n = shard["records"]
            if not (len(labels) == len(predicted) == len(num_variables) == expected_n):
                errors.append(
                    f"compact payload lengths labels={len(labels)}, predictions={len(predicted)}, "
                    f"num_variables={len(num_variables)}; expected {expected_n} each"
                )
            if labels != shard["labels"]:
                errors.append("compact labels do not match frozen shard rowwise")
            if num_variables != shard["num_variables"]:
                errors.append("compact num_variables do not match frozen shard rowwise")
            if any(type(value) is not int or value not in (0, 1) for value in predicted):
                errors.append("compact predictions contain values other than integer 0 or 1")
            if len(labels) == len(predicted) and labels:
                recomputed_accuracy = sum(a == b for a, b in zip(labels, predicted)) / len(labels)
                reported_accuracy = metrics.get("accuracy")
                if not isinstance(reported_accuracy, (int, float)) or isinstance(reported_accuracy, bool):
                    errors.append(f"reported accuracy is invalid: {reported_accuracy!r}")
                elif not math.isclose(recomputed_accuracy, float(reported_accuracy), rel_tol=0, abs_tol=1e-12):
                    errors.append(
                        f"recomputed accuracy {recomputed_accuracy} != reported accuracy {reported_accuracy}"
                    )
        expected_n = shard["records"]
        if not _same_int(metrics.get("n_samples"), expected_n):
            errors.append(f"evaluation n_samples is {metrics.get('n_samples')!r}, expected {expected_n}")
        final_metadata = evaluation.get("metadata") if isinstance(evaluation.get("metadata"), dict) else {}
        if not _same_int(final_metadata.get("n_samples"), expected_n):
            errors.append(f"evaluation metadata n_samples is {final_metadata.get('n_samples')!r}, expected {expected_n}")
    return evaluation, predictions, errors, job_metadata


def _get(url: str, timeout: float) -> str:
    """Perform the only network operation used by this script: an HTTP GET."""
    request = Request(url, method="GET", headers={"Accept": "application/json, text/plain;q=0.9"})
    with urlopen(request, timeout=timeout) as response:  # nosec B310: fixed local dashboard URLs
        return response.read().decode("utf-8")


def _fetch_json(url: str, timeout: float) -> dict[str, Any]:
    payload = json.loads(_get(url, timeout))
    if not isinstance(payload, dict):
        raise ValueError("response is not a JSON object")
    return payload


def _fetch_logs(url: str, timeout: float) -> str:
    """Accept both text/plain Ray logs and Ray versions that wrap them in JSON."""
    body = _get(url, timeout)
    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        return body
    if isinstance(payload, dict) and isinstance(payload.get("logs"), str):
        return payload["logs"]
    return body


def _status_record(spec: JobSpec) -> dict[str, Any]:
    return {**asdict(spec), "checked_utc": _utc_now(), "ray_status": None, "validation_state": "pending", "validation_errors": []}


def _completed_summary(
    spec: JobSpec,
    job: dict[str, Any],
    evaluation: dict[str, Any] | None,
    predictions: dict[str, Any] | None,
    errors: list[str],
    *,
    collection_source: str,
) -> dict[str, Any]:
    metrics = (
        evaluation.get("evaluation", {})
        if isinstance(evaluation, dict) and isinstance(evaluation.get("evaluation"), dict)
        else {}
    )
    return {
        "job_id": spec.submission_id,
        "cluster": spec.cluster,
        "ray_status": job.get("status"),
        "driver_exit_code": job.get("driver_exit_code"),
        "has_final_evaluation": evaluation is not None,
        "has_compact_predictions": predictions is not None,
        "validation_state": "valid" if not errors else "invalid",
        "validation_errors": errors,
        "n_samples": metrics.get("n_samples"),
        "accuracy": metrics.get("accuracy"),
        "f1_yes": metrics.get("f1_yes"),
        "collection_source": collection_source,
    }


def collect_one(spec: JobSpec, shards: dict[int, dict[str, Any]], timeout: float) -> dict[str, Any]:
    """Inspect one job and, only when SUCCEEDED, download and validate its logs."""
    record = _status_record(spec)
    job_url = f"{spec.dashboard}/api/jobs/{spec.submission_id}"
    try:
        job = _fetch_json(job_url, timeout)
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        record.update(validation_state="unreachable", validation_errors=[f"GET {job_url}: {exc}"])
        return record
    record["ray_status"] = job.get("status")
    record["driver_exit_code"] = job.get("driver_exit_code")
    if job.get("status") != "SUCCEEDED":
        record["validation_state"] = "not_collectable"
        return record

    job_dir = COLLECTED_DIR / spec.cluster / spec.submission_id
    canonical_log = job_dir / "job.log"
    if canonical_log.is_file():
        try:
            cached_logs = canonical_log.read_text(encoding="utf-8")
            evaluation, predictions, errors, _ = _validate_completed_job(
                spec, job, cached_logs, shards[spec.shard]
            )
        except (OSError, UnicodeError) as exc:
            errors = [f"could not read cached canonical log: {exc}"]
        else:
            if not errors:
                summary = _completed_summary(
                    spec,
                    job,
                    evaluation,
                    predictions,
                    errors,
                    collection_source="cached_canonical",
                )
                record.update(summary)
                return record

    log_url = f"{job_url}/logs"
    try:
        logs = _fetch_logs(log_url, timeout)
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
        record.update(validation_state="unreachable", validation_errors=[f"GET {log_url}: {exc}"])
        return record
    evaluation, predictions, errors, _ = _validate_completed_job(spec, job, logs, shards[spec.shard])
    summary = _completed_summary(
        spec,
        job,
        evaluation,
        predictions,
        errors,
        collection_source="dashboard",
    )
    if not errors:
        # Never replace canonical evidence with an invalid or truncated fetch.
        job_dir = COLLECTED_DIR / spec.cluster / spec.submission_id
        _atomic_json(job_dir / "status.json", job)
        _atomic_text(job_dir / "job.log", logs)
        _atomic_text(job_dir / "status.txt", json.dumps(job, sort_keys=True))
        _atomic_json(job_dir / "final_evaluation.json", evaluation)
        _atomic_json(job_dir / "compact_predictions.json", predictions)
        _atomic_json(job_dir / "summary.json", summary)
    record.update(summary)
    return record


def _aggregate(records: list[dict[str, Any]], shards: dict[int, dict[str, Any]]) -> dict[str, int]:
    return {
        "jobs_expected": len(JOBS),
        "jobs_succeeded": sum(record["ray_status"] == "SUCCEEDED" for record in records),
        "jobs_valid": sum(record["validation_state"] == "valid" for record in records),
        "jobs_invalid": sum(record["validation_state"] == "invalid" for record in records),
        "jobs_pending_or_running": sum(record["validation_state"] == "not_collectable" for record in records),
        "jobs_unreachable": sum(record["validation_state"] == "unreachable" for record in records),
        "unique_shard_records_expected": sum(item["records"] for item in shards.values()),
        "all_valid_job_records_expected": sum(shards[spec.shard]["records"] for spec in JOBS),
    }


def collection_pass(shards: dict[int, dict[str, Any]], timeout: float) -> dict[str, Any]:
    records = [collect_one(spec, shards, timeout) for spec in JOBS]
    payload = {
        "schema_version": 1,
        "updated_utc": _utc_now(),
        "read_only": True,
        "dashboards": {
            "blcr": "http://127.0.0.1:18268",
            "petko": "http://127.0.0.1:18267",
            "uat": "http://127.0.0.1:18265",
        },
        "expected": {
            "jobs": len(JOBS),
            "unique_shard_records": EXPECTED_TOTAL_RECORDS,
            "model_revision": MODEL_REVISION,
            "dataset_sha256": FULL_DATASET_SHA256,
            "shards": {str(key): {"records": value["records"], "sha256": value["sha256"]} for key, value in shards.items()},
        },
        "aggregate": _aggregate(records, shards),
        "jobs": records,
    }
    _atomic_json(COLLECTED_DIR / "live_collection_status.json", payload)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--once", action="store_true", help="Inspect every authoritative job once (the default).")
    mode.add_argument("--watch", action="store_true", help="Poll until all 24 jobs validate successfully.")
    parser.add_argument("--interval", type=float, default=60.0, help="Seconds between --watch passes (default: 60).")
    parser.add_argument("--timeout", type=float, default=15.0, help="HTTP GET timeout in seconds (default: 15).")
    args = parser.parse_args()
    if args.interval <= 0 or args.timeout <= 0:
        parser.error("--interval and --timeout must be positive")
    shards = load_shards()
    watching = args.watch
    try:
        while True:
            payload = collection_pass(shards, args.timeout)
            aggregate = payload["aggregate"]
            print(json.dumps(aggregate, sort_keys=True), flush=True)
            if aggregate["jobs_valid"] == len(JOBS):
                return 0
            if not watching:
                return 2
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
