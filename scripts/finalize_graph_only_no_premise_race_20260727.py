#!/usr/bin/env python3
"""Fail-closed, offline final merge for the graph-only A100/H100 race.

This program never calls Ray, Kubernetes, S3, or a model.  It consumes an
already complete collector winner certificate, re-checks the two selected
canonical artifacts using the collector's current validation code, and writes
content-addressed, append/CAS-safe merged evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RACE_DIR = ROOT / "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727"
DEFAULT_CERTIFICATE = RACE_DIR / "graph_only_race_winner_certificate.json"
DEFAULT_STATUS = RACE_DIR / "live_graph_only_race_status.json"
DEFAULT_COLLECTED = RACE_DIR / "collected_terminal_candidates"
DEFAULT_OUT = RACE_DIR / "final_graph_only_no_premise_race_merged_20260727"
BOOTSTRAP_SEED = 20260727
BOOTSTRAP_RESAMPLES = 20_000
ARMS = ("original", "counterfactual", "permutation_control")
OUTPUTS = (
    "frozen_manifest.json", "outcomes.json", "summary.json", "paired_stats.json",
    "merge_receipt.json", "run_status.json",
)


def _load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"module_load_failure:{path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


collector = _load_module("graph_only_race_collector_finalizer", ROOT / "scripts/collect_graph_only_validity_no_premise_race_20260727.py")
paired_analysis = _load_module("graph_only_paired_analysis_finalizer", ROOT / "analysis/analyze_graph_only_paired_inference_20260726.py")
runner = _load_module("graph_only_frozen_runner_finalizer", ROOT / "scripts/run_graph_only_validity_no_premise_a100_20260726.py")
liveness_v4 = _load_module("graph_only_liveness_v4_finalizer", ROOT / "scripts/graph_only_cross_cluster_liveness_v4_20260727.py")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def strict_json(path: Path, label: str) -> dict[str, Any]:
    """Use the collector's duplicate-key/non-finite rejecting reader."""
    return collector._load_json(path, label)


def _json_bytes(value: dict[str, Any]) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def cas_json(path: Path, value: dict[str, Any]) -> None:
    """Publish once.  Existing equivalent JSON is accepted; different JSON is not overwritten."""
    payload = _json_bytes(value)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if not path.is_file() or path.is_symlink() or strict_json(path, f"existing_{path.name}") != value:
            raise RuntimeError(f"refusing_to_overwrite_different_output:{path}")
        return
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temporary_path = Path(temporary)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary_path, path)
        except FileExistsError:
            if strict_json(path, f"raced_{path.name}") != value:
                raise RuntimeError(f"refusing_to_overwrite_raced_output:{path}")
        finally:
            temporary_path.unlink(missing_ok=True)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise


def _require_sha(value: Any, label: str) -> str:
    if not collector._is_sha256(value):
        raise ValueError(f"{label}_not_sha256")
    return value


def _certificate_and_status(certificate_path: Path, status_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    certificate = strict_json(certificate_path, "winner_certificate")
    status = strict_json(status_path, "collector_status")
    expected_rule = ("closed exact A100/H100 pair per shard; both independently valid terminal captures required; "
                     "native Ray end_time then submission id; no outcome metrics")
    if (certificate.get("schema_version") != 4
            or certificate.get("race") != "graph_only_no_premise_a100_h100_20260727"
            or certificate.get("complete") is not True
            or certificate.get("automatic_loser_stop") is not False
            or certificate.get("selection_rule") != expected_rule
            or certificate.get("collector_sha256") != sha256(collector.COLLECTOR_PATH)
            or certificate.get("postterminal_portability_policy_sha256") != sha256(collector.POSTTERMINAL_POLICY)
            or certificate.get("prior_portability_audit_sha256") != collector.PRIOR_PORTABILITY_AUDIT_SHA256):
        raise ValueError("winner_certificate_not_current_complete_outcome_free_contract")
    winners = certificate.get("winners")
    evidence = certificate.get("candidate_evidence")
    if not isinstance(winners, dict) or set(winners) != {"0", "1"} or not isinstance(evidence, dict) or len(evidence) != 4:
        raise ValueError("winner_certificate_winners_or_evidence_shape")
    if (status.get("collector_sha256") != certificate["collector_sha256"]
            or status.get("postterminal_portability_policy_sha256") != certificate["postterminal_portability_policy_sha256"]
            or status.get("prior_portability_audit_sha256") != certificate["prior_portability_audit_sha256"]
            or status.get("automatic_loser_stop") is not False
            or status.get("winner_certificate") != certificate):
        raise ValueError("collector_status_not_bound_to_complete_certificate")
    return certificate, status


def selected_sources(certificate_path: Path, status_path: Path, collected: Path,
                     evidence_root: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Read and revalidate the two certificate-selected source directories only."""
    # V4 replaces only shard 0.  The selected H100 source is bound by the
    # unrevoked v4 certificate; shard 1 continues under the pre-existing
    # natural-terminal rule.  This branch reads no A100 shard-0 artifact or
    # result value (and never treats a post-stop state as selection input).
    raw_certificate = strict_json(certificate_path, "winner_certificate")
    if raw_certificate.get("schema_version") == 3:
        raise ValueError("graph_only_liveness_v3_categorically_revoked_mapping_error")
    if (raw_certificate.get("schema_version") == 4
            and raw_certificate.get("race") == "graph_only_shard0_cross_cluster_liveness_v4_20260727"):
        _, certificate = liveness_v4.validate_certificate(certificate_path, evidence_root)
        candidates = collector.load_candidates()
        by_submission = {candidate.submission_id: candidate for candidate in candidates}
        h100 = by_submission.get(liveness_v4.H100_ID)
        if h100 is None or h100.shard_index != 0:
            raise ValueError("v4_selected_h100_identity_not_in_closed_set")
        status = strict_json(status_path, "collector_status")
        if status.get("collector_sha256") != certificate["source_hashes"]["collector_sha256"]:
            raise ValueError("v4_status_collector_hash_mismatch")
        rows = status.get("candidates")
        if not isinstance(rows, list) or len(rows) != 4:
            raise ValueError("v4_status_candidate_shape")
        status_by_id = {item.get("submission_id"): item for item in rows if isinstance(item, dict)}
        if set(status_by_id) != set(by_submission):
            raise ValueError("v4_status_candidate_identity_set")

        def admitted_source(candidate: Any, winner: dict[str, Any]) -> dict[str, Any]:
            canonical = collected / candidate.campaign
            state = status_by_id[candidate.submission_id].get("collection")
            if (not isinstance(state, dict) or state.get("state") != "valid" or not canonical.is_dir() or canonical.is_symlink()):
                raise ValueError("v4_selected_canonical_not_currently_valid")
            admitted = collector._admitted_inputs(candidate, evidence_root)
            report = collector._validate_artifacts(canonical, candidate)
            artifacts = collector._artifact_hashes(canonical)
            if report.get("shard_complete") is not True or report.get("validation_errors") != []:
                raise ValueError("v4_selected_current_validation_failed")
            if collector._artifact_manifest(canonical) != collector._admitted_artifact_manifest(admitted["manifest"]):
                raise ValueError("v4_selected_artifact_not_admitted")
            return {"candidate": candidate, "canonical": canonical, "report": report,
                    "artifacts": artifacts, "staging": admitted["staging_hashes"], "winner": winner}

        h_evidence = certificate["selected"].get("evidence")
        if not isinstance(h_evidence, dict):
            raise ValueError("v4_selected_h100_evidence_shape")
        h_winner = {"submission_id": h100.submission_id, "campaign": h100.campaign,
                    "accelerator": h100.accelerator, "terminal_time": h_evidence.get("terminal_projection", {}).get("end_time"),
                    "evidence": h_evidence}
        h_source = admitted_source(h100, h_winner)
        if h_evidence.get("artifact_tree_sha256") != collector._json_digest(h_source["artifacts"]):
            raise ValueError("v4_selected_h100_artifact_hash_mismatch")
        # Shard 1 is independently natural-terminal.  Its tie rule remains
        # exactly the v2 rule and consumes status projections, not outcomes.
        pair = [candidate for candidate in candidates if candidate.shard_index == 1]
        if any(status_by_id[item.submission_id].get("collection", {}).get("state") != "valid" for item in pair):
            raise ValueError("v4_shard1_not_naturally_terminal_valid")
        try:
            shard1 = min(pair, key=lambda item: (status_by_id[item.submission_id]["collection"]["terminal_time"], item.submission_id))
        except (KeyError, TypeError):
            raise ValueError("v4_shard1_terminal_projection_invalid") from None
        s_winner = {"submission_id": shard1.submission_id, "campaign": shard1.campaign,
                    "accelerator": shard1.accelerator,
                    "terminal_time": status_by_id[shard1.submission_id]["collection"]["terminal_time"],
                    "evidence": collector._winner_evidence(shard1, status_by_id[shard1.submission_id]["collection"])}
        return certificate, [h_source, admitted_source(shard1, s_winner)]
    certificate, status = _certificate_and_status(certificate_path, status_path)
    candidates = collector.load_candidates()
    by_submission = {candidate.submission_id: candidate for candidate in candidates}
    status_candidates = status.get("candidates")
    if not isinstance(status_candidates, list) or len(status_candidates) != 4:
        raise ValueError("collector_status_candidate_shape")
    status_by_submission = {item.get("submission_id"): item for item in status_candidates if isinstance(item, dict)}
    if set(status_by_submission) != set(by_submission):
        raise ValueError("collector_status_candidate_identity_set")
    selected: list[dict[str, Any]] = []
    for shard_text in ("0", "1"):
        winner = certificate["winners"][shard_text]
        if not isinstance(winner, dict):
            raise ValueError(f"winner_shape:shard{shard_text}")
        candidate = by_submission.get(winner.get("submission_id"))
        if candidate is None or candidate.shard_index != int(shard_text):
            raise ValueError(f"winner_candidate_identity:shard{shard_text}")
        if any(winner.get(key) != getattr(candidate, key) for key in ("campaign", "submission_id", "accelerator")):
            raise ValueError(f"winner_candidate_metadata:shard{shard_text}")
        if type(winner.get("terminal_time")) is not int:
            raise ValueError(f"winner_terminal_time:shard{shard_text}")
        status_item = status_by_submission[candidate.submission_id]
        collection = status_item.get("collection")
        canonical = collected / candidate.campaign
        if (status_item.get("campaign") != candidate.campaign or status_item.get("logical_shard") != candidate.shard_index
                or status_item.get("accelerator") != candidate.accelerator or not isinstance(collection, dict)
                or collection.get("state") != "valid" or not canonical.is_dir() or canonical.is_symlink()):
            raise ValueError(f"selected_collector_state_or_canonical_path:shard{shard_text}")
        # These are read-only portions of collector validation, deliberately not
        # collect_candidate(), which could extract/publish a missing canonical tree.
        admitted = collector._admitted_inputs(candidate, evidence_root)
        report = collector._validate_artifacts(canonical, candidate)
        if report.get("shard_complete") is not True or report.get("validation_errors") != []:
            raise ValueError(f"selected_current_collector_validation_failed:shard{shard_text}")
        if collector._artifact_manifest(canonical) != collector._admitted_artifact_manifest(admitted["manifest"]):
            raise ValueError(f"selected_artifact_not_current_admitted_tar:shard{shard_text}")
        artifacts = collector._artifact_hashes(canonical)
        staging = admitted["staging_hashes"]
        winner_evidence = winner.get("evidence")
        all_evidence = certificate["candidate_evidence"].get(candidate.submission_id)
        if winner_evidence != all_evidence or not isinstance(winner_evidence, dict):
            raise ValueError(f"selected_certificate_evidence_mismatch:shard{shard_text}")
        if (collection.get("artifact_hashes") != artifacts or collection.get("staging_hashes") != staging
                or winner_evidence.get("artifact_file_count") != len(artifacts)
                or winner_evidence.get("artifact_tree_sha256") != collector._json_digest(artifacts)
                or winner_evidence.get("validation_report_sha256") != collector._json_digest(report)):
            raise ValueError(f"selected_collector_evidence_hash_drift:shard{shard_text}")
        evidence_hashes = {key: value for key, value in winner_evidence.items() if key.endswith("_sha256")}
        if any(not collector._is_sha256(value) for value in evidence_hashes.values() if value is not None):
            raise ValueError(f"selected_certificate_non_hash_evidence:shard{shard_text}")
        selected.append({"candidate": candidate, "canonical": canonical, "report": report,
                         "artifacts": artifacts, "staging": staging, "winner": winner})
    if selected[0]["candidate"].shard_index != 0 or selected[1]["candidate"].shard_index != 1:
        raise ValueError("selected_shards_not_ordered_complementary")
    return certificate, selected


def _global_merge(selected: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    global_manifest, _ = runner.build_manifest()
    expected_tasks = global_manifest["tasks"]
    expected_ids = global_manifest["frozen_ids"]
    expected_task_ids = [task["task_id"] for task in expected_tasks]
    manifests = [strict_json(source["canonical"] / "frozen_manifest.json", "selected_frozen_manifest") for source in selected]
    for source, manifest in zip(selected, manifests):
        shard = manifest.get("sharding")
        if (not isinstance(shard, dict) or shard.get("num_shards") != 2
                or shard.get("shard_index") != source["candidate"].shard_index
                or manifest.get("frozen_source_sha256") != runner.FROZEN_SOURCE_SHA256
                or manifest.get("reference_probe_sha256") != runner.REFERENCE_PROBE_SHA256
                or manifest.get("arm_order") != list(ARMS)):
            raise ValueError("selected_frozen_identity_or_shard_drift")
    shard_ids = [manifest["frozen_ids"] for manifest in manifests]
    if (any(not isinstance(ids, list) for ids in shard_ids) or set(shard_ids[0]) & set(shard_ids[1])
            or sorted(shard_ids[0] + shard_ids[1]) != expected_ids):
        raise ValueError("selected_frozen_ids_not_complementary_global_coverage")
    # Compare all semantic frozen task bindings; do not require executable-root
    # path strings to be identical, as the collector portability policy permits them.
    source_tasks = [task for manifest in manifests for task in manifest.get("tasks", [])]
    by_task = {task.get("task_id"): task for task in source_tasks if isinstance(task, dict)}
    if len(by_task) != 576 or set(by_task) != set(expected_task_ids):
        raise ValueError("selected_manifests_not_exact_global_576_task_coverage")
    task_keys = ("task_id", "idx", "arm", "source_idx", "counterpart_idx", "oracle_truth", "original_truth", "cpdag_sha256", "prompt_sha256")
    if any(tuple(by_task[task["task_id"]].get(key) for key in task_keys) != tuple(task.get(key) for key in task_keys) for task in expected_tasks):
        raise ValueError("selected_manifest_frozen_task_hash_or_truth_drift")
    outcomes: list[dict[str, Any]] = []
    for source, manifest in zip(selected, manifests):
        raw = strict_json(source["canonical"] / "outcomes.json", "selected_outcomes")
        rows = raw.get("outcomes")
        if not isinstance(rows, list) or len(rows) != manifest.get("expected_tasks"):
            raise ValueError("selected_outcomes_shape")
        expected_shard_tasks = manifest["tasks"]
        if [row.get("task_id") for row in rows] != [task["task_id"] for task in expected_shard_tasks]:
            raise ValueError("selected_outcomes_not_frozen_shard_order")
        for row, task in zip(rows, expected_shard_tasks):
            if row.get("prediction") not in (0, 1) or any(row.get(key) != task.get(key) for key in task_keys):
                raise ValueError(f"selected_outcome_frozen_binding_or_parse_failure:{row.get('task_id')}")
        outcomes.extend(rows)
    outcome_by_task = {row["task_id"]: row for row in outcomes}
    if len(outcome_by_task) != 576 or set(outcome_by_task) != set(expected_task_ids):
        raise ValueError("selected_outcomes_not_unique_global_576_coverage")
    return global_manifest, [outcome_by_task[task_id] for task_id in expected_task_ids]


def per_instance(outcomes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[int, dict[str, dict[str, Any]]] = defaultdict(dict)
    for outcome in outcomes:
        grouped[outcome["idx"]][outcome["arm"]] = outcome
    rows: list[dict[str, Any]] = []
    for idx in sorted(grouped):
        arms = grouped[idx]
        if set(arms) != set(ARMS):
            raise ValueError(f"incomplete_triplet:{idx}")
        original, counterfactual, control = (arms[arm] for arm in ARMS)
        if counterfactual["oracle_truth"] != 1 - original["oracle_truth"] or control["oracle_truth"] != original["oracle_truth"]:
            raise ValueError(f"triplet_truth_contract:{idx}")
        target_flip = original["prediction"] != counterfactual["prediction"]
        rows.append({
            "idx": idx,
            "original_truth": original["oracle_truth"], "counterfactual_truth": counterfactual["oracle_truth"],
            "control_truth": control["oracle_truth"],
            "original_prediction": original["prediction"], "counterfactual_prediction": counterfactual["prediction"],
            "control_prediction": control["prediction"],
            "direction": f"{original['oracle_truth']}_to_{counterfactual['oracle_truth']}",
            "target_flip": target_flip,
            "target_consistent_flip": target_flip and counterfactual["prediction"] == counterfactual["oracle_truth"],
            "control_flip": original["prediction"] != control["prediction"],
        })
    if len(rows) != 192:
        raise ValueError("per_instance_not_192_triplets")
    return rows


def _accuracy(rows: list[dict[str, Any]], prediction: str, truth: str) -> dict[str, Any]:
    correct = sum(row[prediction] == row[truth] for row in rows)
    return {"n": len(rows), "correct": correct, "accuracy": correct / len(rows)}


def paired_stats(rows: list[dict[str, Any]], *, resamples: int, seed: int) -> dict[str, Any]:
    target = paired_analysis.paired_table(rows, lambda row: row["target_consistent_flip"], lambda row: row["control_flip"])
    answer = paired_analysis.paired_table(rows, lambda row: row["target_flip"], lambda row: row["control_flip"])
    directions: dict[str, Any] = {}
    for direction in ("0_to_1", "1_to_0"):
        subset = [row for row in rows if row["direction"] == direction]
        if not subset:
            raise ValueError(f"empty_direction_split:{direction}")
        directions[direction] = {
            "n": len(subset),
            "target_consistent_flip_vs_serialization_control": paired_analysis.paired_table(subset, lambda row: row["target_consistent_flip"], lambda row: row["control_flip"]),
            "any_answer_flip_vs_serialization_control": paired_analysis.paired_table(subset, lambda row: row["target_flip"], lambda row: row["control_flip"]),
            "target_truth_accuracy": {
                "original": _accuracy(subset, "original_prediction", "original_truth"),
                "counterfactual": _accuracy(subset, "counterfactual_prediction", "counterfactual_truth"),
                "serialization_control": _accuracy(subset, "control_prediction", "control_truth"),
            },
        }
    return {
        "schema_version": 1, "analysis_type": "offline_paired_graph_only_race_finalizer", "model_calls": 0,
        "paired": {"target_consistent_flip_vs_serialization_control": target,
                   "any_answer_flip_vs_serialization_control": answer},
        "target_truth_accuracy": {"original": _accuracy(rows, "original_prediction", "original_truth"),
                                  "counterfactual": _accuracy(rows, "counterfactual_prediction", "counterfactual_truth"),
                                  "serialization_control": _accuracy(rows, "control_prediction", "control_truth")},
        "direction_breakdown": directions,
        "triplet_bootstrap_95_percentile_ci": {"seed": seed, "resamples": resamples, "unit": "frozen_triplet",
            "percentile_method": "type-7 linear interpolation at 0.025 and 0.975",
            "intervals": paired_analysis.bootstrap_intervals(rows, resamples=resamples, seed=seed)},
    }


def _payloads(certificate: dict[str, Any], selected: list[dict[str, Any]], manifest: dict[str, Any],
              outcomes: list[dict[str, Any]], stats: dict[str, Any], certificate_path: Path) -> dict[str, dict[str, Any]]:
    rows = per_instance(outcomes)
    selected_receipts = []
    for source in selected:
        candidate = source["candidate"]
        selected_receipts.append({"logical_shard": candidate.shard_index, "campaign": candidate.campaign,
            "accelerator": candidate.accelerator, "submission_id": candidate.submission_id,
            "canonical_dir": str(source["canonical"].resolve()), "terminal_time": source["winner"]["terminal_time"],
            "frozen_manifest_sha256": sha256(source["canonical"] / "frozen_manifest.json"),
            "outcomes_sha256": sha256(source["canonical"] / "outcomes.json"), "artifact_hashes": source["artifacts"],
            "staging_hashes": source["staging"], "winner_evidence": source["winner"]["evidence"]})
    v4 = certificate.get("race") == "graph_only_shard0_cross_cluster_liveness_v4_20260727"
    collector_hash = certificate.get("source_hashes", {}).get("collector_sha256") if v4 else certificate["collector_sha256"]
    portability_hash = certificate.get("fixed_hashes", {}).get("policy_sha256") if v4 else certificate["postterminal_portability_policy_sha256"]
    prior_audit_hash = collector.PRIOR_PORTABILITY_AUDIT_SHA256 if v4 else certificate["prior_portability_audit_sha256"]
    receipt = {"schema_version": 1, "merge_type": "offline_graph_only_no_premise_race_finalizer",
        "outcome_based_selection": False, "selection_input": "complete_winner_certificate_only",
        "winner_certificate": {"path": str(certificate_path.resolve()), "sha256": sha256(certificate_path)},
        "collector_sha256": collector_hash, "postterminal_portability_policy_sha256": portability_hash,
        "prior_portability_audit_sha256": prior_audit_hash,
        "finalizer_sha256": sha256(Path(__file__)), "paired_analysis_sha256": sha256(ROOT / "analysis/analyze_graph_only_paired_inference_20260726.py"),
        "selected_sources": selected_receipts, "global_frozen_manifest_sha256": runner.digest(manifest),
        "global_frozen_source_sha256": manifest["frozen_source_sha256"], "global_reference_probe_sha256": manifest["reference_probe_sha256"]}
    outcomes_payload = {"schema_version": 1, "status": "COMPLETE_MERGED_EVIDENCE", "n_tasks": 576,
                        "frozen_task_order": [item["task_id"] for item in manifest["tasks"]], "outcomes": outcomes}
    summary = {"schema_version": 1, "status": "COMPLETE_MERGED", "expected_triplets": 192, "expected_tasks": 576,
        "complete_triplets": 192, "parse_coverage": 1.0, "no_premise": True, "outcome_evidence": True,
        "selected_accelerators": [item["accelerator"] for item in selected_receipts],
        "selected_submission_ids": [item["submission_id"] for item in selected_receipts],
        "selected_campaigns": [item["campaign"] for item in selected_receipts],
        "winner_certificate_sha256": receipt["winner_certificate"]["sha256"],
        "paired_stats_sha256": hashlib.sha256(_json_bytes(stats)).hexdigest(), "per_instance": rows}
    return {"frozen_manifest.json": manifest, "outcomes.json": outcomes_payload, "paired_stats.json": stats,
            "merge_receipt.json": receipt, "summary.json": summary,
            "run_status.json": {"schema_version": 1, "status": "COMPLETE_MERGED", "expected_tasks": 576,
                                "outcome_evidence": True, "winner_certificate_sha256": receipt["winner_certificate"]["sha256"]}}


def validate_final(out: Path) -> dict[str, Any]:
    errors: list[str] = []
    try:
        if not out.is_dir() or out.is_symlink() or any(path.name not in OUTPUTS for path in out.iterdir()):
            raise ValueError("output_directory_contains_unexpected_entries")
        values = {name: strict_json(out / name, f"final_{name}") for name in OUTPUTS}
        expected_manifest, _ = runner.build_manifest()
        if values["frozen_manifest.json"] != expected_manifest:
            errors.append("global_manifest_not_current_pinned_derivation")
        outcomes = values["outcomes.json"].get("outcomes")
        if not isinstance(outcomes, list) or len(outcomes) != 576 or [x.get("task_id") for x in outcomes] != [x["task_id"] for x in expected_manifest["tasks"]]:
            errors.append("outcomes_not_exact_ordered_global_576")
        else:
            rows = per_instance(outcomes)
            stats = paired_stats(rows, resamples=values["paired_stats.json"].get("triplet_bootstrap_95_percentile_ci", {}).get("resamples"),
                                seed=values["paired_stats.json"].get("triplet_bootstrap_95_percentile_ci", {}).get("seed"))
            if values["paired_stats.json"] != stats:
                errors.append("paired_stats_not_recomputed_exactly")
            summary = values["summary.json"]
            if summary.get("status") != "COMPLETE_MERGED" or summary.get("per_instance") != rows or summary.get("paired_stats_sha256") != hashlib.sha256(_json_bytes(stats)).hexdigest():
                errors.append("summary_not_complete_or_per_instance_drift")
        receipt = values["merge_receipt.json"]
        sources = receipt.get("selected_sources")
        if (receipt.get("outcome_based_selection") is not False or receipt.get("selection_input") != "complete_winner_certificate_only"
                or not isinstance(sources, list) or len(sources) != 2 or {source.get("logical_shard") for source in sources} != {0, 1}):
            errors.append("receipt_selection_or_source_shape")
        if values["run_status.json"].get("status") != "COMPLETE_MERGED":
            errors.append("run_status_not_complete_merged")
    except Exception as exc:
        errors.append(f"final_validation_exception:{exc}")
    return {"outcome_evidence": not errors, "complete": not errors, "validation_errors": errors,
            "expected_triplets": 192, "expected_tasks": 576}


def finalize(*, certificate_path: Path = DEFAULT_CERTIFICATE, status_path: Path = DEFAULT_STATUS,
             collected: Path = DEFAULT_COLLECTED, evidence_root: Path = collector.EVIDENCE_ROOT,
             out: Path = DEFAULT_OUT, resamples: int = BOOTSTRAP_RESAMPLES, seed: int = BOOTSTRAP_SEED) -> dict[str, Any]:
    if resamples <= 0:
        raise ValueError("bootstrap_resamples_must_be_positive")
    certificate, selected = selected_sources(certificate_path, status_path, collected, evidence_root)
    manifest, outcomes = _global_merge(selected)
    rows = per_instance(outcomes)
    stats = paired_stats(rows, resamples=resamples, seed=seed)
    payloads = _payloads(certificate, selected, manifest, outcomes, stats, certificate_path)
    out = out.resolve()
    for name in OUTPUTS:
        cas_json(out / name, payloads[name])
    report = validate_final(out)
    if not report["complete"]:
        raise RuntimeError("final_self_validation_failed:" + json.dumps(report, sort_keys=True))
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--certificate", type=Path, default=DEFAULT_CERTIFICATE)
    parser.add_argument("--status", type=Path, default=DEFAULT_STATUS)
    parser.add_argument("--collected", type=Path, default=DEFAULT_COLLECTED)
    parser.add_argument("--evidence-root", type=Path, default=collector.EVIDENCE_ROOT)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--bootstrap-resamples", type=int, default=BOOTSTRAP_RESAMPLES)
    parser.add_argument("--bootstrap-seed", type=int, default=BOOTSTRAP_SEED)
    parser.add_argument("--check", action="store_true", help="validate an existing final output only")
    args = parser.parse_args(argv)
    result = validate_final(args.out.resolve()) if args.check else finalize(
        certificate_path=args.certificate.resolve(), status_path=args.status.resolve(), collected=args.collected.resolve(),
        evidence_root=args.evidence_root.resolve(), out=args.out.resolve(), resamples=args.bootstrap_resamples, seed=args.bootstrap_seed)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
