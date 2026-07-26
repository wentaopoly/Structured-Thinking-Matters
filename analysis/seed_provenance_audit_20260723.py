#!/usr/bin/env python3
"""Auditable, conservative provenance check for the Qwen3.5 seed claims.

This tool deliberately treats a prediction vector without an immutable manifest
and an expected-ID mapping as *quarantined*, even when it is numerically
complete.  It creates a machine-readable audit plus frozen descriptive and
paired statistics from only the exact positional alignment that is present.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import statistics
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_hash(value: Any) -> str:
    return sha256_bytes(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def git_text(root: Path, args: list[str]) -> str:
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def load_predictions(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text())
    if not isinstance(raw, dict) or not isinstance(raw.get("predictions"), list):
        raise ValueError("not a prediction payload")
    labels = raw.get("labels")
    return {
        "path": str(path),
        "sha256": sha256_file(path),
        "labels": labels if isinstance(labels, list) else None,
        "predictions": raw["predictions"],
        "ids": raw.get("orig_indices") or raw.get("ids") or raw.get("example_ids"),
        "keys": sorted(raw),
    }


def metric(labels: list[int], predictions: list[int]) -> dict[str, Any]:
    tn = sum(y == 0 and p == 0 for y, p in zip(labels, predictions))
    fp = sum(y == 0 and p == 1 for y, p in zip(labels, predictions))
    fn = sum(y == 1 and p == 0 for y, p in zip(labels, predictions))
    tp = sum(y == 1 and p == 1 for y, p in zip(labels, predictions))
    n = len(labels)
    def div(a: int, b: int) -> float: return a / b if b else 0.0
    p0, r0 = div(tn, tn + fn), div(tn, tn + fp)
    p1, r1 = div(tp, tp + fp), div(tp, tp + fn)
    f0 = div(2 * p0 * r0, p0 + r0)
    f1 = div(2 * p1 * r1, p1 + r1)
    return {
        "n": n, "accuracy": div(tp + tn, n), "macro_f1": (f0 + f1) / 2,
        "yes_precision": p1, "yes_recall": r1, "yes_f1": f1,
        "yes_prediction_prevalence": div(tp + fp, n),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }


def exact_mcnemar(b: int, c: int) -> dict[str, Any]:
    """Two-sided exact binomial McNemar p value; b/c are discordant wins."""
    n = b + c
    if not n:
        return {"b_baseline_only_correct": b, "c_structured_only_correct": c, "p_two_sided": 1.0}
    lo = min(b, c)
    tail = sum(math.comb(n, k) for k in range(lo + 1)) / (2**n)
    return {"b_baseline_only_correct": b, "c_structured_only_correct": c,
            "discordant_n": n, "p_two_sided": min(1.0, 2 * tail)}


def paired_bootstrap(labels: list[int], base: list[int], struct: list[int], reps: int = 20000) -> dict[str, Any]:
    rng = random.Random(20260723)
    n = len(labels)
    deltas: list[float] = []
    for _ in range(reps):
        correct_b = correct_s = 0
        for _ in range(n):
            i = rng.randrange(n)
            correct_b += labels[i] == base[i]
            correct_s += labels[i] == struct[i]
        deltas.append((correct_s - correct_b) / n)
    deltas.sort()
    return {"estimand": "structured_accuracy_minus_baseline_accuracy", "reps": reps,
            "seed": 20260723, "ci_95_percentile": [deltas[int(.025 * reps)], deltas[int(.975 * reps) - 1]]}


def finding(artifact: dict[str, Any], *, root: Path, dataset_hash: str | None) -> dict[str, Any]:
    path = Path(artifact["path"])
    sidecars = {x.name: sha256_file(x) for x in path.parent.glob("*manifest*") if x.is_file()}
    ids = artifact["ids"]
    labels = artifact["labels"]
    preds = artifact["predictions"]
    all_binary = all(x in (0, 1) for x in preds) and (labels is None or all(x in (0, 1) for x in labels))
    complete = labels is not None and len(labels) == len(preds) == 1162
    ids_complete = isinstance(ids, list) and len(ids) == 1162 and len(set(map(str, ids))) == 1162
    required = {
        "code_sha_and_dirty_diff_hash": False,
        "dataset_hash_order_split": False,
        "exact_expected_id_set": ids_complete,
        "prompt_config_hash": False,
        "model_revision": False,
        "inference_settings": False,
        "runtime_image": False,
        "predictions_complete_unique": complete and all_binary and (ids_complete or ids is None),
        "output_checksum": True,
    }


def metric_from_counts(tn: int, fp: int, fn: int, tp: int) -> dict[str, float]:
    """Metrics from a binary confusion matrix (with zero-denominator=0 policy)."""
    n = tn + fp + fn + tp
    def div(a: int, b: int) -> float:
        return a / b if b else 0.0
    p0, r0 = div(tn, tn + fn), div(tn, tn + fp)
    p1, r1 = div(tp, tp + fp), div(tp, tp + fn)
    f0 = div(2 * p0 * r0, p0 + r0)
    f1 = div(2 * p1 * r1, p1 + r1)
    return {
        "accuracy": div(tn + tp, n), "macro_f1": (f0 + f1) / 2,
        "yes_precision": p1, "yes_recall": r1, "yes_f1": f1,
        "yes_prediction_prevalence": div(tp + fp, n),
        "false_positive_rate": div(fp, tn + fp), "false_negative_rate": div(fn, tp + fn),
    }


def bootstrap_metrics_descriptive(
    labels: list[int], predictions: list[int], *, seed: int, reps: int = 5000,
) -> dict[str, Any]:
    """Nonparametric item bootstrap; never an inferential substitute for provenance."""
    rng = random.Random(seed)
    n = len(labels)
    metrics = {key: [] for key in (
        "accuracy", "macro_f1", "yes_precision", "yes_recall", "yes_f1",
        "yes_prediction_prevalence", "false_positive_rate", "false_negative_rate",
    )}
    for _ in range(reps):
        tn = fp = fn = tp = 0
        for _ in range(n):
            # Resample an example index once: label/prediction pairing is the
            # estimand.  Sampling those indices independently destroys the
            # observed joint correctness distribution.
            i = rng.randrange(n)
            y, p = labels[i], predictions[i]
            if y == 0 and p == 0:
                tn += 1
            elif y == 0:
                fp += 1
            elif p == 0:
                fn += 1
            else:
                tp += 1
        for key, value in metric_from_counts(tn, fp, fn, tp).items():
            metrics[key].append(value)
    return {
        "method": "item_nonparametric_bootstrap_DESCRIPTIVE_UNATTESTED",
        "reps": reps,
        "seed": seed,
        "ci_95_percentile": {
            key: [sorted(values)[int(.025 * reps)], sorted(values)[int(.975 * reps) - 1]]
            for key, values in metrics.items()
        },
    }


def validate_bootstrap_regression(
    *, candidate: str, point_metrics: dict[str, float], bootstrap: dict[str, Any],
) -> dict[str, Any]:
    """Fail closed if a paired-bootstrap implementation regresses.

    A percentile interval from an aligned bootstrap should contain its
    corresponding full-vector point estimate for these non-degenerate full
    vectors.  The s52 accuracy range also catches the historical independent
    label/prediction-index sampling bug (which yielded a CI near .75 instead
    of the observed .944 accuracy).
    """
    intervals = bootstrap["ci_95_percentile"]
    checked: dict[str, list[float]] = {}
    for key, point in point_metrics.items():
        lo, hi = intervals[key]
        if not lo <= point <= hi:
            raise AssertionError(
                f"bootstrap regression for {candidate}/{key}: point={point}, ci={[lo, hi]}"
            )
        checked[key] = [lo, hi]
    if candidate == "baseline_s52":
        lo, hi = intervals["accuracy"]
        if not (0.90 < lo < point_metrics["accuracy"] < hi < 0.98):
            raise AssertionError(
                f"baseline_s52 accuracy CI is not near .944: point={point_metrics['accuracy']}, ci={[lo, hi]}"
            )
    return {"candidate": candidate, "point_estimates_within_percentile_ci": True, "checked_ci": checked}


def summary(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"n": 0, "mean": None, "sample_sd": None, "min": None, "max": None}
    return {
        "n": len(values), "mean": sum(values) / len(values),
        "sample_sd": statistics.stdev(values) if len(values) > 1 else None,
        "min": min(values), "max": max(values),
    }


def pairwise_comparison(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    labels, lp, rp = left["labels"], left["predictions"], right["predictions"]
    transitions = {"0_to_0": 0, "0_to_1": 0, "1_to_0": 0, "1_to_1": 0}
    correctness = {
        "both_correct": 0, "left_only_correct": 0,
        "right_only_correct": 0, "both_incorrect": 0,
    }
    for y, a, b in zip(labels, lp, rp):
        transitions[f"{a}_to_{b}"] += 1
        ac, bc = y == a, y == b
        if ac and bc:
            correctness["both_correct"] += 1
        elif ac:
            correctness["left_only_correct"] += 1
        elif bc:
            correctness["right_only_correct"] += 1
        else:
            correctness["both_incorrect"] += 1
    n = len(labels)
    return {
        "left": left["candidate"], "right": right["candidate"], "n": n,
        "prediction_transitions": transitions,
        "prediction_disagreement_n": transitions["0_to_1"] + transitions["1_to_0"],
        "prediction_disagreement_rate": (transitions["0_to_1"] + transitions["1_to_0"]) / n,
        "correctness_transitions": correctness,
        "accuracy_delta_right_minus_left": (
            (correctness["right_only_correct"] - correctness["left_only_correct"]) / n
        ),
    }


def stratified_variance(
    records: list[dict[str, Any]], strata: list[str], *, name: str,
) -> dict[str, Any]:
    """Decompose available-seed correctness variability by an aligned stratum.

    The per-item variance is population variance over the available local seed
    vectors, not a population estimate over model executions.
    """
    groups: dict[str, list[int]] = {}
    for i, value in enumerate(strata):
        groups.setdefault(str(value), []).append(i)
    all_item_variance: dict[int, float] = {}
    for i in range(len(strata)):
        p = sum(r["predictions"][i] == r["labels"][i] for r in records) / len(records)
        all_item_variance[i] = p * (1 - p)
    total = sum(all_item_variance.values())
    output: dict[str, Any] = {}
    for group, indices in sorted(groups.items(), key=lambda x: x[0]):
        per_seed_accuracy = {
            r["candidate"]: sum(r["predictions"][i] == r["labels"][i] for i in indices) / len(indices)
            for r in records
        }
        contribution = sum(all_item_variance[i] for i in indices)
        output[group] = {
            "n": len(indices), "sample_share": len(indices) / len(strata),
            "per_seed_accuracy": per_seed_accuracy,
            "accuracy_across_seed_summary": summary(list(per_seed_accuracy.values())),
            "item_seed_population_variance_sum": contribution,
            "variance_contribution_share": contribution / total if total else 0.0,
            "excess_contribution_share": (contribution / total if total else 0.0) - len(indices) / len(strata),
        }
    return {
        "stratum": name, "n_vectors": len(records),
        "definition": "per-item p(1-p) over locally available un-attested seed vectors",
        "total_item_seed_population_variance": total,
        "groups": output,
    }


def variance_decomposition(
    root: Path, dataset_rows: list[dict[str, str]], candidates: dict[str, Path], out: Path,
) -> dict[str, Any]:
    """Produce a strictly descriptive analysis from all declared legacy full vectors."""
    expected_labels = [int(row["label"]) for row in dataset_rows]
    expected_nvars = [int(row["num_variables"]) for row in dataset_rows]
    candidate_status: dict[str, Any] = {}
    records_by_arm: dict[str, list[dict[str, Any]]] = {"baseline": [], "structured": []}
    bootstrap_regression_checks: list[dict[str, Any]] = []
    for candidate, path in candidates.items():
        arm, seed_text = candidate.split("_s")
        seed = int(seed_text)
        if not path.exists():
            candidate_status[candidate] = {
                "arm": arm, "seed": seed, "source": str(path),
                "decision": "QUARANTINE_MISSING_VECTOR", "eligible_for_descriptive_analysis": False,
                "reason": "no local complete 1162-prediction vector at the declared legacy location",
            }
            continue
        try:
            artifact = load_predictions(path)
            labels, predictions = artifact["labels"], artifact["predictions"]
            raw = json.loads(path.read_text())
            nvars = raw.get("num_variables")
            checks = {
                "n_is_1162": len(predictions) == len(labels or []) == 1162,
                "binary_labels_and_predictions": labels is not None and all(x in (0, 1) for x in labels + predictions),
                "exact_positional_label_agreement": labels == expected_labels,
                "exact_positional_num_variables_agreement": nvars == expected_nvars,
            }
            if not all(checks.values()):
                candidate_status[candidate] = {
                    "arm": arm, "seed": seed, "source": str(path), "source_checksum_sha256": artifact["sha256"],
                    "checks": checks, "decision": "QUARANTINE_FAILED_POSITIONAL_GATE",
                    "eligible_for_descriptive_analysis": False,
                    "reason": "failed the exact 1162-row positional label/complexity gate",
                }
                continue
            base_metric = metric(labels, predictions)
            record = {
                "candidate": candidate, "arm": arm, "seed": seed, "source": str(path),
                "source_checksum_sha256": artifact["sha256"], "labels_checksum_sha256": canonical_hash(labels),
                "predictions_checksum_sha256": canonical_hash(predictions), "num_variables_checksum_sha256": canonical_hash(nvars),
                "labels": labels, "predictions": predictions, "metrics": base_metric,
            }
            record["bootstrap_descriptive_unattested"] = bootstrap_metrics_descriptive(
                labels, predictions, seed=20260723 + seed,
            )
            bootstrap_regression_checks.append(validate_bootstrap_regression(
                candidate=candidate,
                point_metrics=metric_from_counts(**base_metric["confusion_matrix"]),
                bootstrap=record["bootstrap_descriptive_unattested"],
            ))
            records_by_arm[arm].append(record)
            candidate_status[candidate] = {
                "arm": arm, "seed": seed, "source": str(path), "source_checksum_sha256": artifact["sha256"],
                "checks": checks, "decision": "QUARANTINE_UNATTESTED_BUT_POSITIONALLY_ALIGNED",
                "eligible_for_descriptive_analysis": True,
                "reason": "numerically aligned but missing immutable provenance required for evidentiary reuse",
            }
        except Exception as exc:
            candidate_status[candidate] = {
                "arm": arm, "seed": seed, "source": str(path),
                "decision": "QUARANTINE_UNREADABLE_VECTOR", "eligible_for_descriptive_analysis": False,
                "reason": repr(exc),
            }

    arms: dict[str, Any] = {}
    for arm, records in records_by_arm.items():
        records.sort(key=lambda r: r["seed"])
        visible = [{k: v for k, v in r.items() if k not in {"labels", "predictions"}} for r in records]
        metric_keys = [
            "accuracy", "macro_f1", "yes_precision", "yes_recall", "yes_f1",
            "yes_prediction_prevalence",
        ]
        variability_keys = metric_keys + ["false_positive_rate", "false_negative_rate"]
        distributions: dict[str, Any] = {}
        for key in variability_keys:
            values = [
                (r["metrics"].get(key) if key in r["metrics"] else metric_from_counts(**r["metrics"]["confusion_matrix"])[key])
                for r in records
            ]
            distributions[key] = {"per_seed": dict(zip([str(r["seed"]) for r in records], values)), **summary(values)}
        pairs = [pairwise_comparison(records[i], records[j]) for i in range(len(records)) for j in range(i + 1, len(records))]
        arm_payload: dict[str, Any] = {
            "per_seed": visible, "metric_across_seed_descriptive_summary": distributions,
            "pairwise_disagreement_and_correctness_transitions": pairs,
        }
        if len(records) >= 2:
            label_strata = ["YES" if x else "NO" for x in expected_labels]
            arm_payload["variance_contribution_stratified"] = {
                "true_label": stratified_variance(records, label_strata, name="true_label"),
                "num_variables": stratified_variance(records, [row["num_variables"] for row in dataset_rows], name="num_variables"),
                "hypothesis_kind_template": stratified_variance(records, [row["template"] for row in dataset_rows], name="template"),
            }
            fpr_sd = distributions["false_positive_rate"]["sample_sd"]
            recall_sd = distributions["yes_recall"]["sample_sd"]
            driver = "YES recall" if recall_sd is not None and recall_sd > (fpr_sd or 0.0) else "false-positive rate"
            nvar_groups = arm_payload["variance_contribution_stratified"]["num_variables"]["groups"]
            largest = max(nvar_groups.items(), key=lambda kv: kv[1]["excess_contribution_share"])
            broad = largest[1]["excess_contribution_share"] <= 0.10
            arm_payload["descriptive_driver_assessment"] = {
                "error_component_with_larger_across_seed_sample_sd": driver,
                "yes_recall_sample_sd": recall_sd,
                "false_positive_rate_sample_sd": fpr_sd,
                "largest_num_variables_excess_variance_contribution": {
                    "num_variables": largest[0], **largest[1],
                },
                "complexity_pattern": "broad_across_num_variables" if broad else "concentrated_in_reported_num_variables_stratum",
                "qualification": "DESCRIPTIVE_UNATTESTED: local legacy vectors are quarantined; this is not evidence of a model-level stochastic distribution.",
            }
        arms[arm] = arm_payload

    payload = {
        "status": "DESCRIPTIVE_UNATTESTED_QUARANTINED_LEGACY_VECTORS",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "required_exact_positional_gate": "1162 binary predictions; labels and num_variables exactly equal datasets/corr2cause/test.csv by position",
            "provenance_rule": "every vector remains quarantined for evidentiary reuse because immutable run provenance is absent",
            "bootstrap_rule": "all bootstrap intervals are descriptive only, conditioned on each local vector and not inferential evidence",
            "seed42": "no local complete legacy full vector found; recorded as quarantined missing rather than substituted",
        },
        "dataset": {
            "path": str(root / "datasets/corr2cause/test.csv"), "sha256": sha256_file(root / "datasets/corr2cause/test.csv"),
            "n": len(dataset_rows), "labels_checksum_sha256": canonical_hash(expected_labels),
            "num_variables_checksum_sha256": canonical_hash(expected_nvars),
            "templates_checksum_sha256": canonical_hash([row["template"] for row in dataset_rows]),
        },
        "candidate_gate_results": candidate_status,
        "bootstrap_regression_checks": bootstrap_regression_checks,
        "arms": arms,
    }
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return payload
    # Local legacy logs carry settings for these candidates but not a model
    # revision, image digest, source state, or immutable dataset identity.
    log = path.parent / "job.log"
    if log.exists() and "\"metadata\"" in log.read_text(errors="replace"):
        required["inference_settings"] = True
    if path.name == "results.json" and (path.parent / "evaluation.json").exists():
        required["inference_settings"] = True
    return {
        "source": artifact["path"], "source_checksum_sha256": artifact["sha256"],
        "sidecar_checksums": sidecars, "payload_keys": artifact["keys"],
        "n_predictions": len(preds), "n_labels": len(labels) if labels is not None else None,
        "labels_hash": canonical_hash(labels) if labels is not None else None,
        "prediction_hash": canonical_hash(preds), "id_hash": canonical_hash(ids) if ids_complete else None,
        "dataset_current_test_csv_sha256": dataset_hash, "fields": required,
        "decision": "REUSE" if all(required.values()) else "QUARANTINE_RERUN_OR_RECOVER",
        "reason": "all required immutable provenance fields attested" if all(required.values()) else
                  "one or more required provenance fields are absent; numerical completeness is not provenance",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--variance-out", type=Path, default=None,
                    help="machine-readable descriptive/unattested seed-variance output")
    args = ap.parse_args()
    root = args.root.resolve()
    out = args.out or root / "experiments/rebuttal_20260723/seed_robustness/provenance_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    variance_out = args.variance_out or out.parent / "seed_variance_decomposition_descriptive_unattested.json"
    candidates = {
        "seed52_baseline": root / "experiments/ray_results/qwen35_fullid/qwen35-fullid-baseline-s52-gdntriton-20260506003301/compact_predictions.json",
        "seed52_structured": root / "experiments/ray_results/qwen35_fullid/qwen35-fullid-structured-s52-gdntriton-20260506003301/compact_predictions.json",
        "seed72_baseline": root / "experiments/ray_results/qwen35_fullid/raysubmit_KxJebczAHjidG23X/compact_predictions.json",
        "seed72_structured": root / "experiments/qwen35-structured-full-s72-h100/results.json",
    }
    dataset = root / "datasets/corr2cause/test.csv"
    dataset_hash = sha256_file(dataset) if dataset.exists() else None
    with dataset.open(newline="") as handle:
        dataset_rows = list(csv.DictReader(handle))
    loaded: dict[str, dict[str, Any] | None] = {}
    for name, path in candidates.items():
        try: loaded[name] = load_predictions(path) if path.exists() else None
        except Exception as exc: loaded[name] = {"load_error": repr(exc), "path": str(path)}
    audits = {name: (finding(x, root=root, dataset_hash=dataset_hash) if x and "predictions" in x else {
        "source": str(candidates[name]), "decision": "QUARANTINE_RERUN_OR_RECOVER",
        "reason": "prediction payload absent or unreadable; aggregate metrics are not predictions"}) for name, x in loaded.items()}
    paired: dict[str, Any] = {}
    b, s = loaded.get("seed72_baseline"), loaded.get("seed72_structured")
    if b and s and "predictions" in b and "predictions" in s and b["labels"] == s["labels"] and len(b["predictions"]) == len(s["predictions"]) == 1162:
        labels, bp, sp = b["labels"], b["predictions"], s["predictions"]
        bw = sum(y == x and y != z for y, x, z in zip(labels, bp, sp))
        sw = sum(y == z and y != x for y, x, z in zip(labels, bp, sp))
        paired = {"alignment": "positional labels match exactly; no explicit expected IDs in either payload",
                  "baseline": metric(labels, bp), "structured": metric(labels, sp),
                  "accuracy_delta": metric(labels, sp)["accuracy"] - metric(labels, bp)["accuracy"],
                  "yes_f1_delta": metric(labels, sp)["yes_f1"] - metric(labels, bp)["yes_f1"],
                  "mcnemar_exact": exact_mcnemar(bw, sw), "paired_bootstrap": paired_bootstrap(labels, bp, sp)}
    payload = {
        "audit_created_utc": datetime.now(timezone.utc).isoformat(),
        "code_state": {"sha": git_text(root, ["rev-parse", "HEAD"]), "dirty_diff_sha256": sha256_bytes(git_text(root, ["diff", "--binary"]).encode())},
        "expected_dataset": {"path": str(dataset), "sha256": dataset_hash, "expected_n": 1162,
                             "expected_ids": "NOT recoverable from legacy positional payloads"},
        "arms": audits, "seed72_recomputed_descriptive_only": paired,
        "frozen_statistics_protocol": {"per_seed": ["accuracy", "macro_f1", "yes_precision", "yes_recall", "yes_f1", "yes_prediction_prevalence"],
            "cross_seed": "mean and sample SD only for fully attested paired seeds", "paired": "exact McNemar and 20,000-replicate paired bootstrap 95% CI; denominators recorded"},
    }
    variance_candidates = {
        # Seed 42 is deliberately represented as missing rather than inferred
        # from a short pilot or a differently configured full run.
        "baseline_s42": root / "experiments/ray_results/qwen35_fullid/qwen35-fullid-baseline-s42-gdntriton-20260506003301/compact_predictions.json",
        "baseline_s52": candidates["seed52_baseline"],
        "baseline_s62": root / "experiments/ray_results/qwen35_fullid/qwen35-fullid-baseline-s62-gdntriton-20260506003301/compact_predictions.json",
        "baseline_s72": candidates["seed72_baseline"],
        "structured_s42": root / "experiments/ray_results/qwen35_fullid/qwen35-fullid-structured-s42-gdntriton-20260506003301/compact_predictions.json",
        "structured_s52": candidates["seed52_structured"],
        "structured_s62": root / "experiments/ray_results/qwen35_fullid/qwen35-fullid-structured-s62-rerun-s3-20260506135115/compact_predictions.json",
        "structured_s72": candidates["seed72_structured"],
    }
    variance_payload = variance_decomposition(root, dataset_rows, variance_candidates, variance_out)
    payload["seed_variance_decomposition"] = {
        "status": variance_payload["status"], "path": str(variance_out),
        "sha256": sha256_file(variance_out),
        "summary": "See the separate machine-readable artifact; all local legacy vectors remain quarantined.",
    }
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(out)
    print(variance_out)


if __name__ == "__main__":
    main()
