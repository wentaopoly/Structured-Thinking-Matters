#!/usr/bin/env python3
"""Compile local, already-validated rebuttal evidence into auditable data.

This is deliberately a reader of local files only.  It neither polls nor
contacts Ray/Kubernetes/object storage, and a progress/status observation is
never promoted to an outcome.  Missing or insufficiently attested slices are
represented as ``pending``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = ROOT / "experiments/rebuttal_20260726"
SCHEMA = "rebuttal-evidence-data/v1"
METRICS = ("accuracy", "macro_f1", "yes_f1", "yes_precision", "yes_recall")
API_CONTROL_PACKAGE = ROOT / "experiments/rebuttal_20260726/gpt_matched_cloud_package"
API_CONTROL_MANIFEST_SHA256 = "f29051b9acc61b8bdbfaa002ecb11908ddf430e902dd0fc9ba85bfe80ccab7bf"
API_BALANCED_IDS_SHA256 = "f2d7d8c128ede1904a89ee9db76305aa31d5b76058fe4cb09642b42f1a9a5047"
TOOLCHOICE_SNAPSHOT = "llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd"
TOOLCHOICE_REMOTE_COMMIT = "6b3a5eb98314793ebb292920f7e28e083beca9a3"


class EvidenceError(ValueError):
    pass


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise EvidenceError("duplicate JSON key: " + key)
        out[key] = value
    return out


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicates,
                           parse_constant=lambda x: (_ for _ in ()).throw(EvidenceError("nonfinite JSON")))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, EvidenceError) as exc:
        raise EvidenceError("cannot strictly read " + str(path)) from exc
    if not isinstance(value, dict):
        raise EvidenceError("JSON root is not an object: " + str(path))
    return value


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        return str(path.resolve())


def source(path: Path, key: str, *, derivation: str | None = None) -> dict[str, str]:
    value = {"path": _relative(path), "sha256": sha256(path), "json_key": key}
    if derivation:
        value["derivation"] = derivation
    return value


def datum(value: Any, path: Path, key: str, *, derivation: str | None = None) -> dict[str, Any]:
    return {"value": value, "source": source(path, key, derivation=derivation)}


def annotate(value: Any, path: Path, key: str, *, derivation: str | None = None) -> Any:
    """Attach provenance to every numeric leaf of a source subtree."""
    if type(value) in (int, float):
        return datum(value, path, key, derivation=derivation)
    if isinstance(value, dict):
        return {str(name): annotate(item, path, key + "." + str(name), derivation=derivation)
                for name, item in value.items()}
    if isinstance(value, list):
        return [annotate(item, path, key + f"[{index}]", derivation=derivation)
                for index, item in enumerate(value)]
    return value


def pending(reason: str, expected: Iterable[str | Path] = ()) -> dict[str, Any]:
    """Record absent inputs without embedding machine-specific checkout paths."""
    normalized = [
        _relative(Path(item)) if Path(item).is_absolute() else str(Path(item))
        for item in expected
    ]
    return {"state": "pending", "reason": reason, "expected_complete_sources": normalized}


def completed(data: dict[str, Any], sources: list[Path]) -> dict[str, Any]:
    return {"state": "complete", "sources": [{"path": _relative(p), "sha256": sha256(p)} for p in sources], "data": data}


def _full_seed() -> dict[str, Any]:
    path = ROOT / "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json"
    if not path.is_file():
        return pending("aggregate file absent", [str(path)])
    try:
        value = load_json(path)
    except EvidenceError as exc:
        return pending(str(exc))
    arms = value.get("arms")
    summary = value.get("three_seed_summary")
    if not (value.get("outcome_evidence") is True and value.get("validation_errors") == []
            and isinstance(arms, dict) and isinstance(summary, dict) and summary.get("complete") is True):
        return pending("aggregate is not a completed outcome-evidence validation", [str(path)])
    by_seed: dict[str, Any] = {}
    for seed in (42, 52, 62):
        row: dict[str, Any] = {}
        for method in ("baseline_enhanced", "structured_enhanced"):
            arm_key = f"{method}/seed={seed}"
            arm = arms.get(arm_key)
            if not isinstance(arm, dict) or arm.get("complete") is not True or not isinstance(arm.get("metrics"), dict):
                return pending("a full-seed arm is incomplete", [str(path)])
            row[method] = {metric: datum(arm["metrics"][metric], path, f"arms.{arm_key}.metrics.{metric}")
                           for metric in METRICS if metric in arm["metrics"]}
        paired = value.get("matched_by_seed", {}).get(str(seed), {})
        if isinstance(paired, dict) and "yes_f1_delta_structured_minus_baseline" in paired:
            row["yes_f1_delta_structured_minus_baseline"] = datum(
                paired["yes_f1_delta_structured_minus_baseline"], path,
                f"matched_by_seed.{seed}.yes_f1_delta_structured_minus_baseline")
        by_seed[str(seed)] = row
    means: dict[str, Any] = {}
    for group in ("baseline_enhanced", "structured_enhanced", "structured_minus_baseline"):
        group_data = summary.get(group)
        if not isinstance(group_data, dict):
            return pending("three-seed summary is incomplete", [str(path)])
        means[group] = {}
        for metric in METRICS:
            stat = group_data.get(metric)
            if not isinstance(stat, dict) or "mean" not in stat or "sample_sd" not in stat:
                return pending("three-seed uncertainty missing", [str(path)])
            means[group][metric] = {
                "mean": datum(stat["mean"], path, f"three_seed_summary.{group}.{metric}.mean"),
                "sample_sd": datum(stat["sample_sd"], path, f"three_seed_summary.{group}.{metric}.sample_sd"),
            }
    return completed({"n_samples_per_seed": datum(value["expected"]["n_samples"], path, "expected.n_samples"),
                      "by_seed": by_seed, "three_seed_mean_and_uncertainty": means}, [path])


def _gold_seed(seed: int) -> dict[str, Any]:
    path = ROOT / f"experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed{seed}_validation.json"
    if not path.is_file():
        return pending("validation absent", [str(path)])
    try:
        value = load_json(path)
        runs = value.get("runs")
        if not (value.get("outcome_evidence") is True and isinstance(runs, list) and len(runs) == 1
                and runs[0].get("outcome_evidence") is True and runs[0].get("validation_errors") == []):
            return pending("validation lacks completed outcome evidence", [str(path)])
        views = runs[0]["reporting_views"]
        arms: dict[str, Any] = {}
        for arm_name in ("predicted_graph", "gold_graph"):
            arm = views["per_arm"][arm_name]
            all_record = arm["all_record_fail_closed"]
            ordinary = arm["ordinary_parsed_answer_metrics"]
            arms[arm_name] = {
                "all_record_fail_closed": {metric: datum(all_record[metric], path, f"runs[0].reporting_views.per_arm.{arm_name}.all_record_fail_closed.{metric}") for metric in METRICS},
                "yes_precision_recall_ordinary_parsed": {metric: datum(ordinary[metric], path, f"runs[0].reporting_views.per_arm.{arm_name}.ordinary_parsed_answer_metrics.{metric}") for metric in ("yes_precision", "yes_recall")},
                "coverage": datum(arm["answer_availability"]["coverage_all_records"], path, f"runs[0].reporting_views.per_arm.{arm_name}.answer_availability.coverage_all_records"),
            }
        return completed({"seed": seed, "arms": arms}, [path])
    except (EvidenceError, KeyError, TypeError) as exc:
        return pending("invalid completed validation: " + str(exc), [str(path)])


def _find_complete_seed52_v4(root: Path, pointer: Path) -> dict[str, Any]:
    """Validate the one-winner v4 chain, including its admitted raw evidence."""
    try:
        from scripts import gold_seed52_symmetric_race_v4 as v4

        pointer_value = load_json(pointer)
        expected_pointer_keys = {
            "schema_version", "target_sha256", "certificate_sha256",
            "selected_role", "selected_submission_id", "artifact_root_sha256",
            "validator_sha256",
        }
        if (set(pointer_value) != expected_pointer_keys
                or pointer_value.get("schema_version") != "gold-seed52-v4-pointer/v1"
                or pointer.read_bytes() != _canonical(pointer_value)):
            return pending("seed52 v4 pointer is not canonical exact-schema evidence", [str(pointer)])
        target_hash = pointer_value["target_sha256"]
        certificate_hash = pointer_value["certificate_sha256"]
        finalization_path = root / "finalizer" / "v4_semantic_finalization" / (str(target_hash) + ".json")
        certificate_path = root / "certificates" / (str(certificate_hash) + ".json")
        if not finalization_path.is_file() or not certificate_path.is_file():
            return pending("seed52 v4 pointer targets absent evidence", [str(finalization_path), str(certificate_path)])
        if sha256(finalization_path) != target_hash or sha256(certificate_path) != certificate_hash:
            return pending("seed52 v4 content-addressed target hash mismatch", [str(pointer)])
        finalization = load_json(finalization_path)
        expected_finalization_keys = {
            "schema_version", "certificate_sha256", "selected_role",
            "selected_submission_id", "artifact_root_sha256",
            "artifact_manifest_sha256", "validator_sha256", "semantic_report",
        }
        if (set(finalization) != expected_finalization_keys
                or finalization.get("schema_version") != "gold-seed52-finalizer/v4"
                or finalization_path.read_bytes() != _canonical(finalization)):
            return pending("seed52 v4 finalization is not canonical exact-schema evidence", [str(finalization_path)])
        certificate = v4.require_unrevoked(root, certificate_hash)
        selection = certificate.get("selection")
        winner = selection.get("winner") if isinstance(selection, dict) else None
        candidates = certificate.get("candidates")
        selected_role = pointer_value["selected_role"]
        if (not isinstance(winner, dict) or selected_role not in ("a100", "h100")
                or not isinstance(candidates, dict) or selected_role not in candidates):
            return pending("seed52 v4 certificate lacks its selected candidate", [str(certificate_path)])
        selected_candidate = candidates[selected_role]
        validator_path = ROOT / "analysis/validate_gold_cpdag_decomposition_20260726.py"
        validator_hash = sha256(validator_path)
        bound = {
            "certificate_sha256": certificate_hash,
            "selected_role": winner.get("role"),
            "selected_submission_id": winner.get("submission_id"),
            "artifact_root_sha256": selected_candidate.get("artifact_root_sha256"),
            "validator_sha256": validator_hash,
        }
        for key, expected in bound.items():
            if pointer_value.get(key) != expected or finalization.get(key) != expected:
                return pending("seed52 v4 pointer/finalization/certificate binding mismatch: " + key, [str(pointer)])
        if (winner.get("candidate_sha256") != selected_candidate.get("candidate_sha256")
                or certificate.get("validator_sha256") != validator_hash):
            return pending("seed52 v4 winner or validator binding mismatch", [str(certificate_path)])
        report = finalization.get("semantic_report")
        if not (isinstance(report, dict) and report.get("outcome_evidence") is True
                and report.get("validation_errors") == []):
            return pending("seed52 v4 semantic finalization lacks valid outcome evidence", [str(finalization_path)])
        inputs = [pointer, finalization_path, certificate_path, validator_path]
        for role, candidate in sorted(candidates.items()):
            proof_hash = candidate.get("candidate_proof_sha256") if isinstance(candidate, dict) else None
            proof_path = root / "candidate_proofs" / (str(proof_hash) + ".json")
            if not proof_path.is_file() or sha256(proof_path) != proof_hash:
                return pending("seed52 v4 candidate proof is absent or hash-mismatched", [str(proof_path)])
            submission_id = candidate.get("submission_id")
            admission_name = hashlib.sha256(str(submission_id).encode("utf-8")).hexdigest() + ".json"
            terminal_admission = root / "admissions" / admission_name
            tar_admission = root / "tar_admissions" / admission_name
            if not terminal_admission.is_file() or not tar_admission.is_file():
                return pending("seed52 v4 admitted evidence disappeared", [str(terminal_admission), str(tar_admission)])
            inputs.extend((proof_path, terminal_admission, tar_admission))
        return completed({
            "selected_role": datum(selected_role, finalization_path, "selected_role"),
            "selected_submission_id": datum(finalization["selected_submission_id"], finalization_path, "selected_submission_id"),
            "selection_reason": datum(selection.get("reason"), certificate_path, "selection.reason"),
            "validated_candidate_count": datum(len(candidates), certificate_path, "candidates"),
            "semantic_report": annotate(
                report, finalization_path, "semantic_report",
                derivation="v4 certificate-selected, admission-chain-revalidated semantic finalization",
            ),
        }, inputs)
    except (EvidenceError, KeyError, TypeError, OSError, ValueError) as exc:
        return pending("invalid seed52 v4 completed chain: " + str(exc), [str(pointer)])


def _find_complete_seed52_legacy(root: Path) -> dict[str, Any]:
    """Validate the legacy two-terminal shared-selector path."""
    pointer = root / "pointers/gold_seed52_shared_selector_v2.pointer.json"
    if not pointer.is_file():
        return pending("no completed shared-selector seed52 pointer", [str(pointer)])
    try:
        pointer_value = load_json(pointer)
        certificate_hash = pointer_value["target_sha256"]
        certificate_path = root / "certificates" / (certificate_hash + ".json")
        certificate = load_json(certificate_path)
        envelopes = certificate.get("candidate_envelopes")
        winner = certificate.get("winner")
        if (certificate.get("schema_version") != "gold-seed52-shared-selector/v2"
                or not isinstance(winner, dict) or winner.get("valid") is not True
                or not isinstance(envelopes, dict) or set(envelopes) != {"a100", "h100"}
                or certificate.get("automatic_loser_stop") is not False):
            return pending("seed52 selector certificate does not bind both candidates", [str(pointer)])
        extracted: dict[str, Any] = {}
        inputs = [pointer, certificate_path]
        for role, envelope_hash in envelopes.items():
            envelope_path = root / "candidate_envelopes" / (str(envelope_hash) + ".json")
            envelope = load_json(envelope_path)
            report_path = root / "validation_reports" / (str(envelope["report_sha256"]) + ".json")
            report = load_json(report_path)
            provenance_path = root / "validation_provenance" / (str(report["provenance_sha256"]) + ".json")
            provenance = load_json(provenance_path)
            detail = provenance.get("validator_detail")
            if not (envelope.get("valid") is True and report.get("validation_errors") == []
                    and isinstance(detail, dict) and detail.get("outcome_evidence") is True
                    and detail.get("validation_errors") == []):
                return pending("seed52 certificate chain lacks valid outcome evidence", [str(pointer)])
            extracted[role] = annotate(detail, provenance_path, "validator_detail", derivation="certificate-bound validated finalizer provenance")
            inputs.extend((envelope_path, report_path, provenance_path))
        return completed({"validated_candidates": extracted}, inputs)
    except (EvidenceError, KeyError, TypeError) as exc:
        return pending("invalid seed52 completed selector chain: " + str(exc), [str(pointer)])


def _find_complete_seed52() -> dict[str, Any]:
    """Seed52 is evidence only after one complete, revalidated selector chain."""
    root = ROOT / "experiments/rebuttal_20260726/terminal_evidence_20260727"
    v4_pointer = root / "pointers/gold_seed52_v4.pointer.json"
    if v4_pointer.is_file():
        # Once a v4 pointer is published, an invalid v4 chain must fail closed;
        # it cannot silently fall back to an older selector.
        return _find_complete_seed52_v4(root, v4_pointer)
    return _find_complete_seed52_legacy(root)


def _seed62_factorial() -> dict[str, Any]:
    path = ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json"
    if not path.is_file():
        return pending("merged factorial report absent", [str(path)])
    try:
        value = load_json(path)
        if not (value.get("merge_valid") is True and value.get("outcome_evidence") is True and value.get("validation_errors") == []):
            return pending("factorial merge is not valid outcome evidence", [str(path)])
        return completed({"merged_report": annotate(value, path, "$", derivation="strict finalizer merged report")}, [path])
    except EvidenceError as exc:
        return pending(str(exc), [str(path)])


def _graph_only() -> dict[str, Any]:
    directory = ROOT / "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727"
    summary, status, stats = (directory / name for name in ("summary.json", "run_status.json", "paired_stats.json"))
    if not all(path.is_file() for path in (summary, status, stats)):
        return pending("merged graph-only finalizer outputs absent", [str(directory)])
    try:
        s, r, p = load_json(summary), load_json(status), load_json(stats)
        if not (s.get("status") == "COMPLETE_MERGED" and s.get("outcome_evidence") is True
                and r.get("status") == "COMPLETE_MERGED" and r.get("outcome_evidence") is True):
            return pending("graph-only merge not complete outcome evidence", [str(directory)])
        data = {
            "complete_triplets": datum(s["complete_triplets"], summary, "complete_triplets"),
            "parse_coverage": datum(s["parse_coverage"], summary, "parse_coverage"),
            "target_truth_accuracy": annotate(p["target_truth_accuracy"], stats, "target_truth_accuracy"),
            "paired": annotate(p["paired"], stats, "paired", derivation="finalizer paired statistics"),
        }
        return completed(data, [summary, status, stats])
    except (EvidenceError, KeyError, TypeError) as exc:
        return pending("invalid graph-only finalizer output: " + str(exc), [str(directory)])


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _full_control_ids_sha256(manifest: Path) -> str:
    rows = [json.loads(line, object_pairs_hook=_no_duplicates) for line in manifest.read_text(encoding="utf-8").splitlines() if line]
    if len(rows) != 1162:
        raise EvidenceError("frozen full API-control manifest does not have 1162 rows")
    return hashlib.sha256(_canonical([row["example_id"] for row in rows])).hexdigest()


def _api_control_report(report: Path, *, control: str, model: str, selected_ids_sha256: str,
                        arms: tuple[str, ...]) -> dict[str, Any]:
    """Admit a control report only under its frozen run identity contract."""
    if not report.is_file():
        return pending("frozen API-control report absent", [str(report)])
    try:
        value = load_json(report)
        run = value.get("run")
        if not isinstance(run, dict) or not (value.get("completed") is True and value.get("validation_errors") == []):
            return pending("API-control report is not completed with clean validation", [str(report)])
        if (run.get("control") != control or run.get("model") != model
                or run.get("manifest_sha256") != API_CONTROL_MANIFEST_SHA256
                or run.get("selected_ids_sha256") != selected_ids_sha256
                or tuple(run.get("arms", ())) != arms
                or value.get("response_model_ids") != [model]):
            return pending("API-control report does not match frozen control/model/selected-id contract", [str(report)])
        return completed({"report": annotate(value, report, "$", derivation="completed frozen API-control report")}, [report])
    except (EvidenceError, KeyError, TypeError) as exc:
        return pending("invalid API-control report: " + str(exc), [str(report)])


def _remote_toolchoice_full() -> dict[str, Any] | None:
    """Admit the independently frozen cloud package and corrected analysis.

    The original frozen analyzer failed before reporting.  The imported
    amendment is therefore retained explicitly as post-hoc corrected analysis,
    while its primary accuracy definition and immutable API responses remain
    unchanged.
    """
    package = ROOT / "experiments/rebuttal_20260726/gpt_toolchoice_full_cloud_package"
    amendment = ROOT / "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1"
    result_dir = amendment / "results" / (TOOLCHOICE_SNAPSHOT + "__amendment-r2")
    stats_path = result_dir / "statistics.json"
    manifest_path = result_dir / "AMENDMENT_MANIFEST.json"
    results_md = result_dir / "RESULTS.md"
    if not stats_path.is_file() or not manifest_path.is_file() or not results_md.is_file():
        return None
    try:
        stats, manifest = load_json(stats_path), load_json(manifest_path)
        if (manifest.get("status") != "POST-HOC CORRECTED ANALYSIS"
                or manifest.get("confirmatory_frozen_analyzer_succeeded") is not False
                or manifest.get("new_api_calls") != 0
                or manifest.get("primary_definition_changed") is not False
                or manifest.get("base_snapshot") != TOOLCHOICE_SNAPSHOT
                or manifest.get("output_bindings", {}).get("statistics.json") != sha256(stats_path)
                or manifest.get("output_bindings", {}).get("RESULTS.md") != sha256(results_md)):
            return pending("remote ToolChoice amendment manifest/output binding failed",
                           [str(stats_path), str(manifest_path), str(results_md)])
        base = package / "results" / TOOLCHOICE_SNAPSHOT
        bound_files = {
            "freeze": base / "freeze/freeze.json",
            "qualification": base / "qualification/qualification.json",
            "results": base / "campaign/results.json",
            "run_identity": base / "campaign/run_identity.json",
            "frozen_analyzer": package / "toolchoice_analysis.py",
        }
        bindings = manifest.get("base_bindings")
        if (not isinstance(bindings, dict)
                or any(not path.is_file() or bindings.get(name) != sha256(path)
                       for name, path in bound_files.items())):
            return pending("remote ToolChoice immutable base binding failed",
                           [str(path) for path in bound_files.values()])
        identity = stats.get("input", {}).get("identity")
        primary = stats.get("primary")
        amendment_record = stats.get("analysis_amendment")
        analysis = stats.get("analysis")
        if (not isinstance(identity, dict) or identity.get("model") != "gpt-5.6-terra"
                or identity.get("snapshot") != TOOLCHOICE_SNAPSHOT
                or identity.get("manifest_sha256") != API_CONTROL_MANIFEST_SHA256
                or not isinstance(primary, dict) or primary.get("n") != 1162
                or not isinstance(analysis, dict) or analysis.get("records") != 1162
                or not isinstance(amendment_record, dict)
                or amendment_record.get("status") != "POST-HOC CORRECTED ANALYSIS"
                or amendment_record.get("confirmatory_frozen_analyzer_succeeded") is not False
                or amendment_record.get("new_api_calls") != 0
                or amendment_record.get("primary_definition_changed") is not False):
            return pending("remote ToolChoice statistics identity/boundary failed",
                           [str(stats_path), str(manifest_path)])
        data = {
            "source_commit": TOOLCHOICE_REMOTE_COMMIT,
            "analysis_status": amendment_record["status"],
            "confirmatory_frozen_analyzer_succeeded": False,
            "new_api_calls_for_amendment": 0,
            "primary_definition_changed": False,
            "primary": annotate(primary, stats_path, "primary",
                                derivation="post-hoc corrected analysis over immutable raw run"),
            "transport_unknown_sensitivity": annotate(
                stats["transport_unknown_sensitivity"], stats_path,
                "transport_unknown_sensitivity",
                derivation="post-hoc corrected analysis over immutable raw run"),
            "coverage": annotate(stats["coverage"], stats_path, "coverage"),
            "turn2_yes": annotate(stats["turn2_yes"], stats_path, "turn2_yes"),
            "mechanism": annotate(stats["mechanism"], stats_path, "mechanism",
                                  derivation="post-hoc corrected graph analysis"),
            "reproduction_boundary": (
                "Local rerun reproduced RESULTS.md byte-for-byte and all "
                "statistics after removing three machine-specific absolute "
                "input paths; the original frozen analyzer itself failed."
            ),
        }
        return completed(data, [stats_path, manifest_path, results_md, *bound_files.values()])
    except (EvidenceError, KeyError, TypeError, OSError) as exc:
        return pending("invalid remote ToolChoice evidence: " + str(exc),
                       [str(stats_path), str(manifest_path), str(results_md)])


def _api_controls() -> tuple[dict[str, Any], dict[str, Any]]:
    report_root = API_CONTROL_PACKAGE / "results"
    auto_report = report_root / "terra_auto_forced_full_report.json"
    terra_prose_report = report_root / "terra_prose_structured_360_report.json"
    luna_prose_report = report_root / "luna_prose_structured_360_report.json"
    manifest = API_CONTROL_PACKAGE / "manifests/corr2cause_full.jsonl"
    # Do not inspect package tests or existing non-control published results.
    # The reports named in the frozen runbook are the sole admissible outcome sources.
    remote_auto = _remote_toolchoice_full()
    if remote_auto is not None:
        auto = remote_auto
    elif not auto_report.is_file():
        auto = pending("frozen API-control report absent", [str(auto_report)])
    else:
        try:
            auto = _api_control_report(auto_report, control="auto-forced", model="gpt-5.6-terra",
                                       selected_ids_sha256=_full_control_ids_sha256(manifest), arms=("Auto", "Forced"))
        except (OSError, EvidenceError):
            auto = pending("cannot verify frozen full selected-id contract", [str(auto_report), str(manifest)])
    prose_expected = [str(terra_prose_report), str(luna_prose_report)]
    if not terra_prose_report.is_file() or not luna_prose_report.is_file():
        prose = pending("one or both frozen prose-control reports absent", prose_expected)
    else:
        terra = _api_control_report(terra_prose_report, control="prose", model="gpt-5.6-terra",
                                    selected_ids_sha256=API_BALANCED_IDS_SHA256,
                                    arms=("DirectPC", "TwoTurnProsePC", "Structured"))
        luna = _api_control_report(luna_prose_report, control="prose", model="gpt-5.6-luna",
                                   selected_ids_sha256=API_BALANCED_IDS_SHA256,
                                   arms=("DirectPC", "TwoTurnProsePC", "Structured"))
        prose = (completed({"gpt-5.6-terra": terra["data"], "gpt-5.6-luna": luna["data"]},
                           [terra_prose_report, luna_prose_report])
                 if terra["state"] == luna["state"] == "complete"
                 else pending("one or both prose-control reports fail the frozen contract", prose_expected))
    return auto, prose


def _legacy_index_slices() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    path = ROOT / "experiments/rebuttal_20260725/final_evidence_index.json"
    if not path.is_file():
        absent = pending("final evidence index absent", [str(path)])
        return absent, absent, absent
    try:
        value = load_json(path)
        experiments = value["experiments"]
        audit = experiments["turn1_full_cpdag_validity_audit"]
        if audit.get("status") != "VALIDATED_OFFLINE_GRAPH_THEORETIC_AUDIT":
            validity = pending("validity audit lacks explicit audited status", [str(path)])
        else:
            frozen = audit["frozen_n64"]
            legacy = audit["legacy_full_turn1_artifacts"]
            grade = audit["evidence_grade_by_source"]
            prefix = "experiments.turn1_full_cpdag_validity_audit"
            # Keep source grades and the provenance boundary next to the legacy
            # full-1162 numbers.  They are not interchangeable with frozen n64.
            validity = completed({
                "evidence_grade_by_source": datum(grade, path, prefix + ".evidence_grade_by_source"),
                "validator_boundary": datum(audit["validator"]["boundary"], path, prefix + ".validator.boundary"),
                "frozen_n64": {
                    "evidence_grade": datum(grade["frozen_n64"], path, prefix + ".evidence_grade_by_source.frozen_n64"),
                    "metrics": annotate(frozen, path, prefix + ".frozen_n64"),
                },
                "legacy_full_turn1_artifacts": {
                    "evidence_grade": datum(grade["legacy_full_turn1_artifacts"], path, prefix + ".evidence_grade_by_source.legacy_full_turn1_artifacts"),
                    "provenance_boundary": datum(legacy["provenance_boundary"], path, prefix + ".legacy_full_turn1_artifacts.provenance_boundary"),
                    "constrained_e5": annotate(legacy["constrained_e5"], path, prefix + ".legacy_full_turn1_artifacts.constrained_e5"),
                    "unconstrained_l3": annotate(legacy["unconstrained_l3"], path, prefix + ".legacy_full_turn1_artifacts.unconstrained_l3"),
                },
            }, [path])
        cross: list[dict[str, Any]] = []
        for name in ("gpt56_clutrr_cross_task", "gpt56_stepgame_cross_task"):
            item = experiments[name]
            if not isinstance(item.get("status"), str) or not item["status"].startswith("COMPLETE_VALIDATED_"):
                cross.append(pending(name + " is not explicitly complete/validated", [str(path)])); continue
            models = item.get("models")
            results = item.get("results")
            if not isinstance(models, list) or not isinstance(results, dict) or any(model not in results for model in models):
                cross.append(pending(name + " lacks results for every listed model", [str(path)])); continue
            cross.append(completed({"benchmark": datum(item["source"]["benchmark"], path, f"experiments.{name}.source.benchmark"),
                                    "models": {model: annotate(results[model], path, f"experiments.{name}.results.{model}") for model in models},
                                    "status": datum(item["status"], path, f"experiments.{name}.status")}, [path]))
        return validity, cross[0], cross[1]
    except (EvidenceError, KeyError, TypeError) as exc:
        failed = pending("invalid final evidence index: " + str(exc), [str(path)])
        return failed, failed, failed


def build() -> dict[str, Any]:
    validity, clutrr, stepgame = _legacy_index_slices()
    api_auto, api_prose = _api_controls()
    compiler = Path(__file__)
    return {
        "schema_version": SCHEMA,
        "compiler": {"path": _relative(compiler), "sha256": sha256(compiler), "mode": "local_read_only_fail_closed"},
        "rebuild": {"command": "python3 scripts/compile_rebuttal_evidence_data_20260727.py", "output_policy": "atomic replacement; output is a deterministic snapshot of its input hashes"},
        "slices": {
            "full_seed_matched": _full_seed(),
            "gold_cpdag_seed42": _gold_seed(42),
            "gold_cpdag_seed52": _find_complete_seed52(),
            "gold_cpdag_seed62": _gold_seed(62),
            "seed62_factorial": _seed62_factorial(),
            "graph_only_no_premise": _graph_only(),
            "validity_audit": validity,
            "api_terra_auto_forced_full": api_auto,
            "api_luna_terra_prose_structured_360": api_prose,
            "cross_task_clutrr": clutrr,
            "cross_task_stepgame": stepgame,
        },
    }


def markdown(document: dict[str, Any]) -> str:
    # A Markdown wrapper around the full structured payload is intentionally
    # data-only: no interpretation, claim, or prose is emitted here.
    return "# REBUTTAL_EVIDENCE_DATA_20260727\n\n```json\n" + json.dumps(
        document, indent=2, sort_keys=True, allow_nan=False) + "\n```\n"


def atomic_write(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(body); handle.flush(); os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args(argv)
    document = build()
    atomic_write(args.output_dir / "REBUTTAL_EVIDENCE_DATA_20260727.json", (json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + "\n").encode())
    atomic_write(args.output_dir / "REBUTTAL_EVIDENCE_DATA_20260727.md", markdown(document).encode())
    print(json.dumps({name: value["state"] for name, value in document["slices"].items()}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
