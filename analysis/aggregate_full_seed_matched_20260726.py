#!/usr/bin/env python3
"""Fail-closed, offline aggregation for the attested full-seed campaign.

This consumes only canonical artifacts already collected by the read-only
watcher.  A result is evidence only after every method/seed arm has all four
attested shards and its reconstructed IDs cover the frozen test split exactly.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import tempfile
import time
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
COLLECTED = ROOT / "experiments/rebuttal_20260726/full_seed_matched/collected"
LIVE_STATUS = COLLECTED / "live_collection_status.json"
DEFAULT_OUTPUT = COLLECTED / "full_seed_aggregate_status.json"
SHARDS = ROOT / "datasets/corr2cause_shards/attested_fullid_weighted4"
TEST_CSV = ROOT / "datasets/corr2cause/test.csv"
METHODS = ("baseline_enhanced", "structured_enhanced")
SEEDS = (42, 52, 62)
N_TOTAL = 1162
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
DATASET_SHA256 = "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
DATASET_NAME = "causal-nlp/corr2cause"

# This is intentionally duplicated from the watcher: accepting a merely
# plausible record from live_collection_status is not an attestation.
_RAW_JOBS = (
    ("blcr", 0, 42, "baseline_enhanced", "raysubmit_NWLgNz3gqNxEJHSA"),
    ("blcr", 0, 42, "structured_enhanced", "raysubmit_Q35H100REC42S00V10"),
    ("blcr", 0, 52, "baseline_enhanced", "raysubmit_Q35H100RECB52S00V13"),
    ("blcr", 0, 52, "structured_enhanced", "raysubmit_sWRGVKzbmd7ZVAfR"),
    ("blcr", 0, 62, "baseline_enhanced", "raysubmit_Q35H100RECB62S00V15"),
    ("blcr", 0, 62, "structured_enhanced", "raysubmit_6jAxq5K5sYfUW5fk"),
    *(("blcr", 3, seed, method, f"raysubmit_Q35H100S03V5C{arm}{seed}")
      for seed, method, arm in (
          (42, "baseline_enhanced", "B"),
          (42, "structured_enhanced", "S"),
          (62, "baseline_enhanced", "B"),
      )),
    ("uat", 3, 52, "baseline_enhanced", "raysubmit_Q35H100RECB52S03V12"),
    ("uat", 3, 52, "structured_enhanced", "raysubmit_Q35H100REC52S03V11"),
    ("uat", 3, 62, "structured_enhanced", "raysubmit_Q35H100REC62S03V16"),
    ("petko", 1, 42, "baseline_enhanced", "raysubmit_Qr2tMzcpzqfHLcLY"),
    ("petko", 1, 42, "structured_enhanced", "raysubmit_sfGqnahW7ssmGAuM"),
    ("petko", 1, 52, "baseline_enhanced", "raysubmit_26EVqVWDBw2xezSA"),
    ("petko", 1, 52, "structured_enhanced", "raysubmit_frHdBq6wFJCxTAcQ"),
    ("petko", 1, 62, "baseline_enhanced", "raysubmit_uBeiR87iVBqwEmPQ"),
    ("petko", 1, 62, "structured_enhanced", "raysubmit_MumCux2uXSmLP8TT"),
    ("uat", 2, 42, "baseline_enhanced", "raysubmit_syp6HBdE9n6Jz3LG"),
    ("uat", 2, 42, "structured_enhanced", "raysubmit_qmijcw6vv3A6X6XK"),
    ("uat", 2, 52, "baseline_enhanced", "raysubmit_bHk66ULZRw14wUDj"),
    ("uat", 2, 52, "structured_enhanced", "raysubmit_bah67x46QGw1gRYA"),
    ("uat", 2, 62, "baseline_enhanced", "raysubmit_brip1ACFQZ3F9vjD"),
    ("uat", 2, 62, "structured_enhanced", "raysubmit_ueQuJK5pTbq1x1fb"),
)
def _campaign_for(cluster: str, shard: int, seed: int, method: str) -> str:
    if (
        cluster == "blcr"
        and shard == 0
        and seed == 42
        and method == "structured_enhanced"
    ):
        return (
            "qwen35-attested-fullid-fc05daec-20260726-v10-"
            "blcr-h100-failed-recovery-s42s00"
        )
    if (
        cluster == "blcr"
        and shard == 0
        and seed == 62
        and method == "baseline_enhanced"
    ):
        return (
            "qwen35-attested-fullid-fc05daec-20260726-v15-"
            "blcr-h100-gccfix-b62s00"
        )
    if (
        cluster == "blcr"
        and shard == 0
        and seed == 52
        and method == "baseline_enhanced"
    ):
        return (
            "qwen35-attested-fullid-fc05daec-20260726-v13-"
            "blcr-h100-failed-recovery-b52s00"
        )
    if cluster == "blcr" and shard == 0:
        return "qwen35-attested-fullid-fc05daec-20260726-v3-blcr-head"
    if cluster == "blcr" and shard == 3:
        return "qwen35-attested-fullid-fc05daec-20260726-v5c-blcr-h100-shard03"
    if cluster == "uat" and shard == 3 and seed == 52 and method == "baseline_enhanced":
        return (
            "qwen35-attested-fullid-fc05daec-20260726-v12-"
            "uat-h100-failed-recovery-b52s03"
        )
    if cluster == "uat" and shard == 3 and seed == 52 and method == "structured_enhanced":
        return (
            "qwen35-attested-fullid-fc05daec-20260726-v11-"
            "uat-h100-failed-recovery-s52s03"
        )
    if cluster == "uat" and shard == 3 and seed == 62 and method == "structured_enhanced":
        return (
            "qwen35-attested-fullid-fc05daec-20260727-v16-"
            "uat-h100-recovery-s62s03"
        )
    if cluster == "petko":
        return "qwen35-attested-fullid-fc05daec-20260726-v4b-petko-h100"
    if cluster == "uat" and shard == 2 and seed == 42:
        return "qwen35-attested-fullid-fc05daec-20260726-v6-uat-h100-reclaim-s02s42"
    if cluster == "uat" and shard == 2 and seed in (52, 62):
        return "qwen35-attested-fullid-fc05daec-20260726-v7-uat-h100-reclaim-s02s5262"
    raise ValueError(
        f"no authoritative campaign for cluster={cluster!r}, shard={shard}, seed={seed}"
    )


JOBS = {
    row[4]: {
        "cluster": row[0],
        "shard": row[1],
        "seed": row[2],
        "method": row[3],
        "campaign": _campaign_for(row[0], row[1], row[2], row[3]),
    }
    for row in _RAW_JOBS
}


class ValidationError(ValueError):
    pass


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load_json(path: Path) -> Any:
    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(handle, object_pairs_hook=_no_duplicates)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValidationError) as exc:
        raise ValidationError(f"{path}: {exc}") from exc


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _as_int(value: Any, name: str) -> int:
    if isinstance(value, bool):
        raise ValidationError(f"{name} must be an integer")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{name} must be an integer") from exc
    if str(value).strip() not in {str(parsed), f"{parsed:02d}"}:
        raise ValidationError(f"{name} is not an exact integer representation")
    return parsed


def _require_object(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValidationError(f"{name} must be an object")
    return value


def _binary(values: Any, name: str) -> list[int]:
    if not isinstance(values, list) or any(type(value) is not int or value not in (0, 1) for value in values):
        raise ValidationError(f"{name} must contain only integer binary values")
    return values


def _load_frozen(root: Path) -> tuple[dict[int, list[dict[str, int]]], dict[int, int], dict[int, str]]:
    shards: dict[int, list[dict[str, int]]] = {}
    hashes: dict[int, str] = {}
    whole: dict[int, int] = {}
    for shard in range(4):
        path = root / "datasets/corr2cause_shards/attested_fullid_weighted4" / f"shard_{shard:02d}.csv"
        try:
            with path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
        except (OSError, csv.Error) as exc:
            raise ValidationError(f"cannot read frozen shard {path}: {exc}") from exc
        parsed: list[dict[str, int]] = []
        for position, row in enumerate(rows):
            try:
                parsed.append({"id": int(row["orig_index"]), "label": int(row["label"]), "num_variables": int(row["num_variables"])})
            except (KeyError, TypeError, ValueError) as exc:
                raise ValidationError(f"invalid frozen shard {shard} row {position}: {exc}") from exc
        if any(item["id"] < 0 or item["id"] >= N_TOTAL or item["label"] not in (0, 1) for item in parsed):
            raise ValidationError(f"invalid IDs or labels in frozen shard {shard}")
        shards[shard] = parsed
        hashes[shard] = _sha256(path)
        for item in parsed:
            if item["id"] in whole:
                raise ValidationError(f"frozen shard duplicate ID {item['id']}")
            whole[item["id"]] = item["label"]
    if set(whole) != set(range(N_TOTAL)):
        raise ValidationError("frozen shards do not exactly cover IDs 0..1161")
    test_path = root / "datasets/corr2cause/test.csv"
    if _sha256(test_path) != DATASET_SHA256:
        raise ValidationError("frozen test.csv SHA-256 mismatch")
    try:
        with test_path.open(newline="", encoding="utf-8") as handle:
            labels = [int(row["label"]) for row in csv.DictReader(handle)]
    except (OSError, KeyError, ValueError, csv.Error) as exc:
        raise ValidationError(f"cannot read frozen test.csv: {exc}") from exc
    if len(labels) != N_TOTAL or any(label not in (0, 1) for label in labels) or any(whole[key] != labels[key] for key in whole):
        raise ValidationError("frozen shards do not agree rowwise with test.csv")
    return shards, whole, hashes


def _metrics(rows: list[dict[str, int]]) -> dict[str, Any]:
    tn = fp = fn = tp = 0
    for row in rows:
        if row["label"] == 0 and row["prediction"] == 0: tn += 1
        elif row["label"] == 0: fp += 1
        elif row["prediction"] == 0: fn += 1
        else: tp += 1
    n = len(rows)
    precision_yes = tp / (tp + fp) if tp + fp else 0.0
    recall_yes = tp / (tp + fn) if tp + fn else 0.0
    f1_yes = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0
    precision_no = tn / (tn + fn) if tn + fn else 0.0
    recall_no = tn / (tn + fp) if tn + fp else 0.0
    f1_no = 2 * tn / (2 * tn + fp + fn) if 2 * tn + fp + fn else 0.0
    return {"n_samples": n, "accuracy": (tn + tp) / n if n else 0.0, "macro_f1": (f1_no + f1_yes) / 2,
            "yes_precision": precision_yes, "yes_recall": recall_yes, "yes_f1": f1_yes,
            "confusion": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
            "prediction_distribution": {"no": tn + fn, "yes": fp + tp}}


def _exact_mcnemar(baseline: list[dict[str, int]], structured: list[dict[str, int]]) -> dict[str, Any]:
    by_id = {row["id"]: row for row in baseline}
    structured_only = baseline_only = 0
    for srow in structured:
        brow = by_id[srow["id"]]
        b_ok, s_ok = brow["prediction"] == brow["label"], srow["prediction"] == srow["label"]
        structured_only += int(s_ok and not b_ok)
        baseline_only += int(b_ok and not s_ok)
    n = structured_only + baseline_only
    numerator = min(2 * sum(math.comb(n, i) for i in range(min(structured_only, baseline_only) + 1)), 2 ** n)
    denominator = 2 ** n
    with localcontext() as context:
        context.prec = 40
        decimal = str(Decimal(numerator) / Decimal(denominator))
    return {"structured_only_correct": structured_only, "baseline_only_correct": baseline_only,
            "mcnemar_exact_p": float(Decimal(numerator) / Decimal(denominator)),
            "mcnemar_exact_p_fraction": {"numerator": str(numerator), "denominator": str(denominator)},
            "mcnemar_exact_p_decimal": decimal}


def _check_attestation(job_id: str, record: dict[str, Any], root: Path, collected: Path,
                       frozen: dict[int, list[dict[str, int]]], hashes: dict[int, str]) -> list[dict[str, int]]:
    spec = JOBS[job_id]
    for field, expected in (
        ("cluster", spec["cluster"]),
        ("campaign", spec["campaign"]),
        ("method", spec["method"]),
        ("seed", spec["seed"]),
        ("shard", spec["shard"]),
        ("submission_id", job_id),
    ):
        actual = record.get(field)
        if field in {"seed", "shard"}:
            if _as_int(actual, f"live {job_id} {field}") != expected: raise ValidationError(f"live {job_id} {field} mismatch")
        elif actual != expected: raise ValidationError(f"live {job_id} {field} mismatch")
    job_dir = collected / spec["cluster"] / job_id
    try:
        job_dir.resolve().relative_to(collected.resolve())
    except ValueError as exc:
        raise ValidationError(f"unsafe canonical directory for {job_id}") from exc
    required = {name: job_dir / name for name in ("compact_predictions.json", "final_evaluation.json", "summary.json", "status.json", "status.txt")}
    if any(not path.is_file() for path in required.values()):
        raise ValidationError(f"{job_id} missing required canonical artifact")
    status, status_text, final, compact, summary = (
        load_json(required[name])
        for name in (
            "status.json",
            "status.txt",
            "final_evaluation.json",
            "compact_predictions.json",
            "summary.json",
        )
    )
    status = _require_object(status, "status"); final = _require_object(final, "final"); compact = _require_object(compact, "compact"); summary = _require_object(summary, "summary")
    if status_text != status:
        raise ValidationError(f"{job_id} status.txt/status.json mismatch")
    if status.get("status") != "SUCCEEDED" or _as_int(status.get("driver_exit_code"), "driver_exit_code") != 0 or status.get("submission_id") != job_id:
        raise ValidationError(f"{job_id} status attestation mismatch")
    metadata = _require_object(status.get("metadata"), "status.metadata")
    checks = {
        "campaign": spec["campaign"],
        "accelerator": "H100",
        "method": spec["method"],
        "seed": spec["seed"],
        "shard": spec["shard"],
        "model_revision": MODEL_REVISION,
        "dataset_sha256": DATASET_SHA256,
        "shard_sha256": hashes[spec["shard"]],
    }
    for field, expected in checks.items():
        actual = metadata.get(field)
        if field in {"seed", "shard"}:
            if _as_int(actual, f"status {field}") != expected: raise ValidationError(f"{job_id} status {field} mismatch")
        elif actual != expected: raise ValidationError(f"{job_id} status {field} mismatch")
    fmeta = _require_object(final.get("metadata"), "final.metadata")
    model = _require_object(fmeta.get("model"), "final.metadata.model")
    if fmeta.get("method") != spec["method"] or _as_int(fmeta.get("seed"), "final seed") != spec["seed"] or fmeta.get("dataset") != DATASET_NAME or fmeta.get("dataset_path") != f"datasets/corr2cause_shards/attested_fullid_weighted4/shard_{spec['shard']:02d}.csv" or model.get("model_revision") != MODEL_REVISION:
        raise ValidationError(f"{job_id} final-evaluation attestation mismatch")
    if summary.get("validation_state") != "valid" or summary.get("job_id") != job_id:
        raise ValidationError(f"{job_id} summary is not canonical valid evidence")
    labels = _binary(compact.get("labels"), "compact.labels"); predictions = _binary(compact.get("predictions"), "compact.predictions")
    variables = compact.get("num_variables")
    expected_rows = frozen[spec["shard"]]
    if not isinstance(variables, list) or len(labels) != len(predictions) or len(labels) != len(variables) or len(labels) != len(expected_rows):
        raise ValidationError(f"{job_id} compact payload length mismatch")
    rows = []
    for index, frozen_row in enumerate(expected_rows):
        if labels[index] != frozen_row["label"] or type(variables[index]) is not int or variables[index] != frozen_row["num_variables"]:
            raise ValidationError(f"{job_id} compact payload row {index} does not match frozen shard")
        rows.append({"id": frozen_row["id"], "label": labels[index], "prediction": predictions[index]})
    final_metrics = _require_object(final.get("evaluation"), "final.evaluation")
    recomputed = _metrics(rows)
    if _as_int(final_metrics.get("n_samples"), "final n_samples") != len(rows):
        raise ValidationError(f"{job_id} final n_samples mismatch")
    accuracy = final_metrics.get("accuracy")
    if (
        not isinstance(accuracy, (int, float))
        or isinstance(accuracy, bool)
        or not math.isclose(float(accuracy), recomputed["accuracy"], rel_tol=0, abs_tol=1e-12)
    ):
        raise ValidationError(f"{job_id} final accuracy mismatch")
    return rows


def _sample_summary(values: list[float]) -> dict[str, float]:
    mean = sum(values) / len(values)
    # The production gate always supplies three seeds.  Keeping the helper
    # defined for a one-seed synthetic test avoids inventing a standard error.
    return {"mean": mean, "sample_sd": math.sqrt(sum((value - mean) ** 2 for value in values) / (len(values) - 1)) if len(values) > 1 else None}


def build_aggregate(root: Path = ROOT, collected: Path | None = None, live_status: Path | None = None) -> dict[str, Any]:
    collected = collected or root / "experiments/rebuttal_20260726/full_seed_matched/collected"
    live_status = live_status or collected / "live_collection_status.json"
    arms: dict[tuple[str, int], dict[str, Any]] = {(method, seed): {"method": method, "seed": seed, "complete": False, "valid_shards": [], "missing_shards": [], "invalid_shards": []} for method in METHODS for seed in SEEDS}
    errors: list[str] = []
    all_rows: dict[tuple[str, int], list[dict[str, int]]] = {}
    try:
        frozen, _, hashes = _load_frozen(root)
        live = _require_object(load_json(live_status), "live status")
        expected = _require_object(live.get("expected"), "live expected")
        if expected.get("model_revision") != MODEL_REVISION or expected.get("dataset_sha256") != DATASET_SHA256 or _as_int(expected.get("unique_shard_records"), "live expected total") != N_TOTAL:
            raise ValidationError("live status frozen attestation mismatch")
        live_shards = _require_object(expected.get("shards"), "live expected shards")
        for shard in range(4):
            item = _require_object(live_shards.get(str(shard)), f"live expected shard {shard}")
            if _as_int(item.get("records"), f"live shard {shard} records") != len(frozen[shard]) or item.get("sha256") != hashes[shard]:
                raise ValidationError(f"live expected shard {shard} attestation mismatch")
        records = live.get("jobs")
        if not isinstance(records, list): raise ValidationError("live jobs must be a list")
        valid: dict[str, dict[str, Any]] = {}
        for record in records:
            if not isinstance(record, dict): raise ValidationError("live job record must be an object")
            job_id = record.get("submission_id")
            if record.get("validation_state") == "valid":
                if job_id not in JOBS: raise ValidationError(f"unknown valid live job {job_id!r}")
                if job_id in valid: raise ValidationError(f"duplicate valid live job {job_id}")
                if (
                    record.get("ray_status") != "SUCCEEDED"
                    or _as_int(record.get("driver_exit_code"), f"live {job_id} driver_exit_code") != 0
                    or record.get("validation_errors") != []
                ):
                    raise ValidationError(f"live valid job {job_id} has inconsistent completion state")
                valid[job_id] = record
        by_arm_shard: dict[tuple[str, int, int], list[dict[str, int]]] = {}
        for job_id, record in valid.items():
            spec = JOBS[job_id]; arm = (spec["method"], spec["seed"])
            try:
                by_arm_shard[(arm[0], arm[1], spec["shard"])] = _check_attestation(job_id, record, root, collected, frozen, hashes)
                arms[arm]["valid_shards"].append(spec["shard"])
            except ValidationError as exc:
                arms[arm]["invalid_shards"].append({"shard": spec["shard"], "job_id": job_id, "error": str(exc)})
        for arm, payload in arms.items():
            present = set(payload["valid_shards"])
            invalid = {item["shard"] for item in payload["invalid_shards"]}
            payload["valid_shards"].sort()
            payload["missing_shards"] = [shard for shard in range(4) if shard not in present and shard not in invalid]
            if not payload["missing_shards"] and not payload["invalid_shards"]:
                rows = [row for shard in range(4) for row in by_arm_shard[(arm[0], arm[1], shard)]]
                ids = [row["id"] for row in rows]
                if len(rows) != N_TOTAL or len(set(ids)) != N_TOTAL or set(ids) != set(range(N_TOTAL)):
                    payload["invalid_shards"].append({"shard": None, "job_id": None, "error": "full-arm IDs are not an exact 0..1161 partition"})
                else:
                    payload["complete"] = True; payload["metrics"] = _metrics(rows); all_rows[arm] = rows
    except ValidationError as exc:
        errors.append(str(exc))
    missing_keys = [f"{method}/seed={seed}/shard={shard}" for (method, seed), arm in arms.items() for shard in arm["missing_shards"]]
    invalid_keys = [
        f"{method}/seed={seed}/shard={item['shard']}"
        for (method, seed), arm in arms.items()
        for item in arm["invalid_shards"]
    ]
    matched: dict[str, Any] = {}
    for seed in SEEDS:
        if ("baseline_enhanced", seed) not in arms or ("structured_enhanced", seed) not in arms:
            continue
        baseline, structured = arms[("baseline_enhanced", seed)], arms[("structured_enhanced", seed)]
        if baseline["complete"] and structured["complete"]:
            result = _exact_mcnemar(all_rows[("baseline_enhanced", seed)], all_rows[("structured_enhanced", seed)])
            result["yes_f1_delta_structured_minus_baseline"] = structured["metrics"]["yes_f1"] - baseline["metrics"]["yes_f1"]
            matched[str(seed)] = result
    complete = all(arm["complete"] for arm in arms.values()) and not errors
    seed_summary: dict[str, Any] = {"complete": complete}
    if complete:
        for method in METHODS:
            seed_summary[method] = {metric: _sample_summary([arms[(method, seed)]["metrics"][metric] for seed in SEEDS]) for metric in ("accuracy", "macro_f1", "yes_precision", "yes_recall", "yes_f1")}
        if "baseline_enhanced" in METHODS and "structured_enhanced" in METHODS:
            seed_summary["structured_minus_baseline"] = {metric: _sample_summary([arms[("structured_enhanced", seed)]["metrics"][metric] - arms[("baseline_enhanced", seed)]["metrics"][metric] for seed in SEEDS]) for metric in ("accuracy", "macro_f1", "yes_precision", "yes_recall", "yes_f1")}
    return {"schema_version": 1, "generated_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"), "offline": True,
            "outcome_evidence": complete, "expected": {"methods": list(METHODS), "seeds": list(SEEDS), "shards": 4, "n_samples": N_TOTAL, "model_revision": MODEL_REVISION, "dataset_sha256": DATASET_SHA256},
            "missing_keys": missing_keys, "invalid_keys": invalid_keys, "validation_errors": errors, "arms": {f"{method}/seed={seed}": arm for (method, seed), arm in arms.items()}, "matched_by_seed": matched, "three_seed_summary": seed_summary,
            "interpretation_guard": "No full-arm, paired, or three-seed outcome is evidence unless outcome_evidence is true."}


def publish(candidate: dict[str, Any], output: Path) -> bool:
    """Atomically publish, but never replace known-good outcome evidence with a bad candidate."""
    if output.exists() and not candidate.get("outcome_evidence"):
        try:
            old = load_json(output)
        except ValidationError:
            old = None
        if isinstance(old, dict) and old.get("outcome_evidence") is True:
            return False
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=output.name + ".", suffix=".tmp", dir=output.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(candidate, handle, indent=2, sort_keys=True); handle.write("\n")
        os.replace(temporary, output)
    except BaseException:
        try: os.unlink(temporary)
        except FileNotFoundError: pass
        raise
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--once", action="store_true", help="aggregate once (the default)")
    mode.add_argument("--watch", action="store_true", help="repeat until the full six-arm matrix validates")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--live-status", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--interval", type=float, default=60.0)
    args = parser.parse_args()
    if args.interval < 10:
        parser.error("--interval must be at least 10 seconds")
    if args.dry_run and args.watch:
        parser.error("--dry-run and --watch are mutually exclusive")
    output = args.output or args.root / "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json"
    try:
        while True:
            candidate = build_aggregate(args.root, live_status=args.live_status)
            if args.dry_run:
                print(json.dumps(candidate, indent=2, sort_keys=True))
                return 0
            written = publish(candidate, output)
            print(json.dumps({"outcome_evidence": candidate["outcome_evidence"], "published": written, "output": str(output)}, sort_keys=True), flush=True)
            if candidate["outcome_evidence"] or not args.watch:
                return 0
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
