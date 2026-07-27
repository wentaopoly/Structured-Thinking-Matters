import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts/compile_rebuttal_evidence_data_20260727.py"
SPEC = importlib.util.spec_from_file_location("compiler", PATH)
compiler = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(compiler)


class CompilerTests(unittest.TestCase):
    def test_full_seed_rejects_progress_without_outcome_evidence(self):
        with tempfile.TemporaryDirectory() as temporary:
            old_root = compiler.ROOT
            try:
                compiler.ROOT = Path(temporary)
                path = compiler.ROOT / "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json"
                path.parent.mkdir(parents=True)
                path.write_text(json.dumps({"outcome_evidence": False, "validation_errors": [], "arms": {}, "three_seed_summary": {"complete": False}}))
                self.assertEqual(compiler._full_seed()["state"], "pending")
            finally:
                compiler.ROOT = old_root

    def test_complete_legacy_cross_task_retains_both_models(self):
        with tempfile.TemporaryDirectory() as temporary:
            old_root = compiler.ROOT
            try:
                compiler.ROOT = Path(temporary)
                path = compiler.ROOT / "experiments/rebuttal_20260725/final_evidence_index.json"
                path.parent.mkdir(parents=True)
                def item(benchmark):
                    return {"status": "COMPLETE_VALIDATED_TEST", "source": {"benchmark": benchmark},
                            "models": ["a", "b"], "results": {"a": {"accuracy": 0.1}, "b": {"accuracy": 0.2}}}
                audit = {"status": "VALIDATED_OFFLINE_GRAPH_THEORETIC_AUDIT",
                         "evidence_grade_by_source": {"frozen_n64": "A", "legacy_full_turn1_artifacts": "C"},
                         "validator": {"boundary": "graph theory only"},
                         "frozen_n64": {"total": 1},
                         "legacy_full_turn1_artifacts": {"provenance_boundary": "legacy boundary",
                                                           "constrained_e5": {"n": 1162}, "unconstrained_l3": {"n": 1162}}}
                path.write_text(json.dumps({"experiments": {"turn1_full_cpdag_validity_audit": audit, "gpt56_clutrr_cross_task": item("CLUTRR"), "gpt56_stepgame_cross_task": item("StepGame")}}))
                _, clutrr, stepgame = compiler._legacy_index_slices()
                self.assertEqual(clutrr["state"], "complete")
                self.assertEqual(set(clutrr["data"]["models"]), {"a", "b"})
                self.assertEqual(stepgame["state"], "complete")
            finally:
                compiler.ROOT = old_root

    def test_validity_audit_retains_both_full1162_groups_grade_and_boundary(self):
        with tempfile.TemporaryDirectory() as temporary:
            old_root = compiler.ROOT
            try:
                compiler.ROOT = Path(temporary)
                path = compiler.ROOT / "experiments/rebuttal_20260725/final_evidence_index.json"
                path.parent.mkdir(parents=True)
                full = {"n": 1162, "pipeline_schema_valid": 1100, "pipeline_schema_valid_rate": 1100 / 1162,
                        "graph_theoretic_cpdag_valid": 900, "graph_theoretic_cpdag_valid_rate": 900 / 1162,
                        "valid_given_pipeline_schema_valid_rate": 900 / 1100}
                audit = {"status": "VALIDATED_OFFLINE_GRAPH_THEORETIC_AUDIT",
                         "evidence_grade_by_source": {"frozen_n64": "A", "legacy_full_turn1_artifacts": "C"},
                         "validator": {"boundary": "graph-theoretic only"}, "frozen_n64": {"total": 64},
                         "legacy_full_turn1_artifacts": {"provenance_boundary": "not frozen provenance",
                                                           "constrained_e5": full, "unconstrained_l3": full}}
                item = {"status": "COMPLETE_VALIDATED_TEST", "source": {"benchmark": "x"}, "models": ["m"], "results": {"m": {}}}
                path.write_text(json.dumps({"experiments": {"turn1_full_cpdag_validity_audit": audit,
                                                               "gpt56_clutrr_cross_task": item, "gpt56_stepgame_cross_task": item}}))
                validity, _, _ = compiler._legacy_index_slices()
                data = validity["data"]
                legacy = data["legacy_full_turn1_artifacts"]
                self.assertEqual(legacy["evidence_grade"]["value"], "C")
                self.assertEqual(legacy["provenance_boundary"]["value"], "not frozen provenance")
                for arm in ("constrained_e5", "unconstrained_l3"):
                    self.assertEqual(legacy[arm]["n"]["value"], 1162)
                    self.assertEqual(legacy[arm]["graph_theoretic_cpdag_valid"]["source"]["json_key"],
                                     "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts." + arm + ".graph_theoretic_cpdag_valid")
            finally:
                compiler.ROOT = old_root

    def test_numeric_datum_includes_reproducible_provenance(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "x.json"
            path.write_text('{"x": 1}')
            got = compiler.datum(1, path, "x")
            self.assertEqual(got["value"], 1)
            self.assertEqual(got["source"]["json_key"], "x")
            self.assertEqual(len(got["source"]["sha256"]), 64)

    def test_absent_frozen_api_control_reports_are_pending(self):
        with tempfile.TemporaryDirectory() as temporary:
            old_root, old_package = compiler.ROOT, compiler.API_CONTROL_PACKAGE
            try:
                compiler.ROOT = Path(temporary)
                compiler.API_CONTROL_PACKAGE = compiler.ROOT / "experiments/rebuttal_20260726/gpt_matched_cloud_package"
                auto, prose = compiler._api_controls()
                self.assertEqual(auto["state"], "pending")
                self.assertEqual(prose["state"], "pending")
                self.assertEqual(len(prose["expected_complete_sources"]), 2)
                self.assertTrue(auto["expected_complete_sources"][0].endswith("terra_auto_forced_full_report.json"))
                self.assertFalse(auto["expected_complete_sources"][0].startswith(str(compiler.ROOT)))
                self.assertTrue(
                    auto["expected_complete_sources"][0].startswith(
                        "experiments/rebuttal_20260726/"
                    )
                )
            finally:
                compiler.ROOT, compiler.API_CONTROL_PACKAGE = old_root, old_package

    def test_present_invalid_seed52_v4_pointer_fails_closed_without_legacy_fallback(self):
        with tempfile.TemporaryDirectory() as temporary:
            old_root = compiler.ROOT
            try:
                compiler.ROOT = Path(temporary)
                evidence_root = compiler.ROOT / "experiments/rebuttal_20260726/terminal_evidence_20260727"
                pointer = evidence_root / "pointers/gold_seed52_v4.pointer.json"
                pointer.parent.mkdir(parents=True)
                pointer.write_text(json.dumps({
                    "schema_version": "gold-seed52-v4-pointer/v1",
                    "target_sha256": "0" * 64,
                    "certificate_sha256": "1" * 64,
                    "selected_role": "a100",
                    "selected_submission_id": "raysubmit_GoldA100S52V3",
                    "artifact_root_sha256": "2" * 64,
                    "validator_sha256": "3" * 64,
                }, sort_keys=True, separators=(",", ":")))
                # A legacy-looking pointer must not be consulted once v4 has
                # claimed authority, even though the v4 targets are missing.
                legacy = evidence_root / "pointers/gold_seed52_shared_selector_v2.pointer.json"
                legacy.write_text("{}")
                result = compiler._find_complete_seed52()
                self.assertEqual(result["state"], "pending")
                self.assertIn("v4", result["reason"])
            finally:
                compiler.ROOT = old_root

    def test_remote_toolchoice_corrected_analysis_is_complete_but_not_confirmatory(self):
        with tempfile.TemporaryDirectory() as temporary:
            old_root, old_package = compiler.ROOT, compiler.API_CONTROL_PACKAGE
            try:
                compiler.ROOT = Path(temporary)
                compiler.API_CONTROL_PACKAGE = compiler.ROOT / "experiments/rebuttal_20260726/gpt_matched_cloud_package"
                package = compiler.ROOT / "experiments/rebuttal_20260726/gpt_toolchoice_full_cloud_package"
                amendment = compiler.ROOT / "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1"
                snapshot = compiler.TOOLCHOICE_SNAPSHOT
                base = package / "results" / snapshot
                bound = {
                    "freeze": base / "freeze/freeze.json",
                    "qualification": base / "qualification/qualification.json",
                    "results": base / "campaign/results.json",
                    "run_identity": base / "campaign/run_identity.json",
                    "frozen_analyzer": package / "toolchoice_analysis.py",
                }
                for item in bound.values():
                    item.parent.mkdir(parents=True, exist_ok=True)
                    item.write_text("{}")
                result = amendment / "results" / (snapshot + "__amendment-r2")
                result.mkdir(parents=True)
                stats = {
                    "analysis": {"records": 1162},
                    "analysis_amendment": {
                        "status": "POST-HOC CORRECTED ANALYSIS",
                        "confirmatory_frozen_analyzer_succeeded": False,
                        "new_api_calls": 0,
                        "primary_definition_changed": False,
                    },
                    "input": {"identity": {
                        "model": "gpt-5.6-terra", "snapshot": snapshot,
                        "manifest_sha256": compiler.API_CONTROL_MANIFEST_SHA256,
                    }},
                    "primary": {"n": 1162, "accuracy_difference": 0.0},
                    "transport_unknown_sensitivity": {},
                    "coverage": {},
                    "turn2_yes": {},
                    "mechanism": {},
                }
                stats_path = result / "statistics.json"
                stats_path.write_text(json.dumps(stats))
                results_md = result / "RESULTS.md"
                results_md.write_text("corrected")
                manifest = {
                    "status": "POST-HOC CORRECTED ANALYSIS",
                    "confirmatory_frozen_analyzer_succeeded": False,
                    "new_api_calls": 0,
                    "primary_definition_changed": False,
                    "base_snapshot": snapshot,
                    "base_bindings": {name: compiler.sha256(item) for name, item in bound.items()},
                    "output_bindings": {
                        "statistics.json": compiler.sha256(stats_path),
                        "RESULTS.md": compiler.sha256(results_md),
                    },
                }
                (result / "AMENDMENT_MANIFEST.json").write_text(json.dumps(manifest))
                auto, prose = compiler._api_controls()
                self.assertEqual(auto["state"], "complete")
                self.assertEqual(auto["data"]["analysis_status"], "POST-HOC CORRECTED ANALYSIS")
                self.assertIs(auto["data"]["confirmatory_frozen_analyzer_succeeded"], False)
                self.assertEqual(prose["state"], "pending")
            finally:
                compiler.ROOT, compiler.API_CONTROL_PACKAGE = old_root, old_package


if __name__ == "__main__":
    unittest.main()
