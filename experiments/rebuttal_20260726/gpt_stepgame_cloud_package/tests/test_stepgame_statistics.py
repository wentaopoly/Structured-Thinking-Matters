from __future__ import annotations

import json
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))

from stepgame_statistics import (
    StatisticsError,
    _load_rows,
    _passes,
    _validate_run_identity,
    main,
    summarize_frozen_results,
    summarize_results,
)


ONE_MODEL = ("gpt-5.6-terra",)
GOLD_EDGE = {"source": "A", "target": "B", "direction": "left", "evidence_sentence_id": 1}


def record(item: str, arm: str, answer: str, expected: str = "left", hop: int = 4) -> dict[str, object]:
    value: dict[str, object] = {
        "item_id": item, "model": "gpt-5.6-terra", "arm": arm, "answer": answer,
        "expected": expected, "label": expected, "hop": hop, "correct": answer == expected,
        "coverage": True, "status": "complete",
    }
    if arm in {"Prose2", "StructuredLLM", "StructuredSolver", "GoldSolver"}:
        value["gold_edges"] = [GOLD_EDGE]
        value["graph"] = {"nodes": ["A", "B"], "edges": [GOLD_EDGE]}
    return value


def complete_rows() -> list[dict[str, object]]:
    answers = {
        "Direct1": ("right", "right"), "Prose2": ("right", "left"),
        "StructuredLLM": ("left", "right"), "StructuredSolver": ("left", "left"),
        "GoldGraphLLM": ("left", "right"), "GoldSolver": ("left", "right"),
    }
    return [record(item, arm, value, expected, hop) for arm, values in answers.items()
            for item, value, expected, hop in (("a", values[0], "left", 4), ("b", values[1], "right", 6))]


def passing_rows() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for model in ("gpt-5.6-terra", "gpt-5.6-luna"):
        for index in range(8):
            for arm in ("Direct1", "Prose2", "StructuredLLM", "StructuredSolver", "GoldGraphLLM", "GoldSolver"):
                answer = "right" if arm in {"Direct1", "Prose2"} else "left"
                rows.append({**record(f"{model}-{index}", arm, answer), "model": model})
    return rows


def frozen_fixture() -> tuple[Path, list[dict[str, object]]]:
    manifest = PACKAGE / "data" / "manifests" / "stepgame_test.json"
    items = json.loads(manifest.read_text(encoding="utf-8"))
    rows = [{**record(item["id"], arm, item["answer"], item["answer"], item["hop"]), "model": model}
            for model in ("gpt-5.6-terra", "gpt-5.6-luna") for item in items
            for arm in ("Direct1", "Prose2", "StructuredLLM", "StructuredSolver", "GoldGraphLLM", "GoldSolver")]
    return manifest, rows


class StatisticsTests(unittest.TestCase):
    def test_pass_flags_require_positive_effect_significance_and_interval(self) -> None:
        report = summarize_results(passing_rows(), bootstrap_draws=20, expected_n=8)
        self.assertTrue(report["estimands"]["primary"]["both_models_pass"])
        self.assertTrue(report["estimands"]["secondary"]["both_models_pass"])
        self.assertFalse(_passes({"observed_accuracy_delta": 1, "exact_mcnemar_p": 0.01, "bootstrap_97_5_ci": "not-a-list"}))
        self.assertFalse(_passes({"observed_accuracy_delta": 0, "exact_mcnemar_p": 0.01, "bootstrap_97_5_ci": [1, 1]}))

    def test_rejects_invalid_graph_and_loader_inputs(self) -> None:
        bad_graph = [dict(row) for row in complete_rows()]
        structured = next(row for row in bad_graph if row["arm"] == "StructuredLLM")
        structured["graph"] = {"edges": [{"source": "A"}]}
        with self.assertRaisesRegex(StatisticsError, "graph.edges"):
            summarize_results(bad_graph, expected_n=2, expected_models=ONE_MODEL)
        missing_gold = [dict(row) for row in complete_rows()]
        del next(row for row in missing_gold if row["arm"] == "Prose2")["gold_edges"]
        with self.assertRaisesRegex(StatisticsError, "gold_edges"):
            summarize_results(missing_gold, expected_n=2, expected_models=ONE_MODEL)
        incomplete_graph = [dict(row) for row in complete_rows()]
        next(row for row in incomplete_graph if row["arm"] == "GoldSolver").pop("graph")
        with self.assertRaisesRegex(StatisticsError, "缺少 graph"):
            summarize_results(incomplete_graph, expected_n=2, expected_models=ONE_MODEL)
        invalid_edges = (
            [GOLD_EDGE, GOLD_EDGE],
            [{**GOLD_EDGE, "direction": "overlap"}],
            [{**GOLD_EDGE, "evidence_sentence_id": True}],
            [{**GOLD_EDGE, "source": ["A"]}],
        )
        for edges in invalid_edges:
            rows = [dict(row) for row in complete_rows()]
            next(row for row in rows if row["arm"] == "StructuredLLM")["graph"] = {"edges": edges}
            with self.assertRaises(StatisticsError):
                summarize_results(rows, expected_n=2, expected_models=ONE_MODEL)

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            invalid = root / "invalid.json"
            invalid.write_text("{bad json", encoding="utf-8")
            with self.assertRaisesRegex(StatisticsError, "cannot read"):
                _load_rows(invalid)
            wrong_shape = root / "shape.json"
            wrong_shape.write_text(json.dumps({"records": {}}), encoding="utf-8")
            with self.assertRaisesRegex(StatisticsError, "results must"):
                _load_rows(wrong_shape)

    def test_frozen_summary_rejects_one_fake_id_among_360(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            manifest, rows = frozen_fixture()
            report = summarize_frozen_results(rows, manifest, bootstrap_draws=1)
            self.assertEqual(report["expected_n"], 360)
            tampered = [dict(row) for row in rows]
            tampered[0]["item_id"] = "fake-id"
            with self.assertRaisesRegex(StatisticsError, "official manifest"):
                summarize_frozen_results(tampered, manifest, bootstrap_draws=1)

    def test_run_identity_hashes_are_strict(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = root / "manifest.json"; manifest.write_text("[]\n", encoding="utf-8")
            freeze = root / "freeze.json"; freeze.write_text("{}\n", encoding="utf-8")
            results = root / "results.json"; results.write_text("[]\n", encoding="utf-8")
            qualification = root / "qualification_artifact.json"; qualification.write_text("qualified\n", encoding="utf-8")
            identity = {"manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
                        "freeze_sha256": hashlib.sha256(freeze.read_bytes()).hexdigest(),
                        "qualification_sha256": hashlib.sha256(qualification.read_bytes()).hexdigest(),
                        "models": ["gpt-5.6-terra", "gpt-5.6-luna"], "endpoint_snapshot": "endpoint-v1",
                        "protocol_sha256": hashlib.sha256((PACKAGE / "stepgame_protocol.py").read_bytes()).hexdigest(),
                        "campaign_sha256": hashlib.sha256((PACKAGE / "stepgame_campaign.py").read_bytes()).hexdigest(),
                        "concurrency": 256}
            identity_path = root / "run_identity.json"
            identity_path.write_text(json.dumps(identity, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            self.assertEqual(_validate_run_identity(results, manifest, freeze), "endpoint-v1")
            drifts = (("manifest_sha256", "b" * 64), ("freeze_sha256", "c" * 64),
                      ("qualification_sha256", "invalid"), ("models", ["gpt-5.6-terra"]),
                      ("endpoint_snapshot", ""), ("protocol_sha256", "d" * 64),
                      ("campaign_sha256", "e" * 64), ("concurrency", 32))
            for field, value in drifts:
                changed = {**identity, field: value}
                identity_path.write_text(json.dumps(changed, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
                with self.assertRaises(StatisticsError):
                    _validate_run_identity(results, manifest, freeze)
            identity_path.write_text(json.dumps({**identity, "extra": True}, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(StatisticsError, "schema"):
                _validate_run_identity(results, manifest, freeze)
            missing = dict(identity); del missing["campaign_sha256"]
            identity_path.write_text(json.dumps(missing, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(StatisticsError, "schema"):
                _validate_run_identity(results, manifest, freeze)
            identity_path.write_text(json.dumps(identity, sort_keys=True), encoding="utf-8")
            with self.assertRaisesRegex(StatisticsError, "canonical"):
                _validate_run_identity(results, manifest, freeze)
            identity_path.write_text(json.dumps(identity, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            qualification.write_text("drifted\n", encoding="utf-8")
            with self.assertRaisesRegex(StatisticsError, "qualification_sha256"):
                _validate_run_identity(results, manifest, freeze)

    def test_fixed_denominator_pairs_estimands_and_descriptive_slices(self) -> None:
        report = summarize_results(complete_rows(), bootstrap_draws=100, expected_n=2, expected_models=ONE_MODEL)
        model = report["models"]["gpt-5.6-terra"]
        self.assertEqual(model["comparisons"]["StructuredLLM-Prose2"]["n"], 2)
        self.assertIn("GoldGraphLLM-StructuredLLM", model["descriptive_comparisons"])
        self.assertEqual(model["descriptive"]["per_hop"]["4"]["Direct1"]["n"], 1)
        self.assertEqual(model["descriptive"]["per_label"]["right"]["GoldSolver"]["accuracy"], 1.0)
        self.assertEqual(model["arms"]["StructuredLLM"]["exact_graph_match_all"], 1.0)
        self.assertFalse(report["estimands"]["primary"]["per_model"]["gpt-5.6-terra"]["pass"])

    def test_rejects_missing_duplicate_wrong_expected_or_missing_metadata(self) -> None:
        rows = complete_rows()
        with self.assertRaisesRegex(StatisticsError, "数量"):
            summarize_results(rows[:-1], expected_n=2, expected_models=ONE_MODEL)
        with self.assertRaisesRegex(StatisticsError, "duplicate"):
            summarize_results(rows + [rows[0]], expected_n=2, expected_models=ONE_MODEL)
        wrong = [dict(row) for row in rows]
        wrong[-1]["expected"] = "left"
        wrong[-1]["label"] = "left"
        wrong[-1]["correct"] = False
        with self.assertRaisesRegex(StatisticsError, "expected"):
            summarize_results(wrong, expected_n=2, expected_models=ONE_MODEL)
        metadata = [dict(row) for row in rows]
        del metadata[0]["hop"]
        with self.assertRaisesRegex(StatisticsError, "hop"):
            summarize_results(metadata, expected_n=2, expected_models=ONE_MODEL)

    def test_rejects_single_default_model_and_does_not_use_actual_as_gold(self) -> None:
        with self.assertRaisesRegex(StatisticsError, "models"):
            summarize_results(complete_rows(), expected_n=2)
        imperfect = [dict(row) for row in complete_rows()]
        imperfect[4]["graph"] = {"nodes": ["A", "B"], "edges": [{**GOLD_EDGE, "direction": "right"}]}
        report = summarize_results(imperfect, expected_n=2, expected_models=ONE_MODEL)
        metrics = report["models"]["gpt-5.6-terra"]["arms"]["StructuredLLM"]
        self.assertEqual(metrics["graph_coverage"], 1.0)
        self.assertLess(metrics["exact_graph_match_all"], 1.0)
        self.assertLess(metrics["conditional_edge_recall"], 1.0)

    def test_rejects_string_booleans_and_inconsistent_answer_metadata(self) -> None:
        for field in ("correct", "coverage"):
            rows = [dict(row) for row in complete_rows()]
            rows[0][field] = "false"
            with self.assertRaisesRegex(StatisticsError, "boolean"):
                summarize_results(rows, expected_n=2, expected_models=ONE_MODEL)
        rows = [dict(row) for row in complete_rows()]
        rows[0]["answer"] = None
        with self.assertRaisesRegex(StatisticsError, "不一致"):
            summarize_results(rows, expected_n=2, expected_models=ONE_MODEL)
        rows = [dict(row) for row in complete_rows()]
        rows[0]["answer"] = "outside-ontology"
        with self.assertRaisesRegex(StatisticsError, "ontology"):
            summarize_results(rows, expected_n=2, expected_models=ONE_MODEL)

    def test_cli_rejects_expected_n_option(self) -> None:
        for option in ("--expected-n", "--bootstrap-draws"):
            with self.assertRaises(SystemExit):
                with patch.object(sys, "argv", ["stepgame_statistics.py", "results.json", option, "2"]):
                    main()

    def test_cli_verifies_freeze_before_writing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); results = root / "results.json"; freeze = root / "freeze.json"
            results.write_text("[]\n", encoding="utf-8"); freeze.write_text("{}\n", encoding="utf-8")
            with patch.object(sys, "argv", ["stepgame_statistics.py", str(results), "--freeze-path", str(freeze)]), \
                 patch("stepgame_statistics._validate_run_identity", return_value="endpoint") as identity, \
                 patch("stepgame_statistics.verify_freeze") as verify, \
                 patch("stepgame_statistics._load_rows", return_value=[]), \
                 patch("stepgame_statistics.summarize_frozen_results", return_value={"ok": True}) as summarize:
                main()
            identity.assert_called_once()
            verify.assert_called_once_with(PACKAGE, freeze, "endpoint", ("gpt-5.6-terra", "gpt-5.6-luna"), (256, 128, 64))
            summarize.assert_called_once_with([], PACKAGE / "data" / "manifests" / "stepgame_test.json")


if __name__ == "__main__":
    unittest.main()
