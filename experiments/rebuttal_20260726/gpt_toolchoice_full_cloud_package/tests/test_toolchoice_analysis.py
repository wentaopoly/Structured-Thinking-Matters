from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))

from toolchoice_analysis import (
    AnalysisError,
    _load_results,
    _verify_request_bindings,
    analyze_records,
    load_manifest,
    load_checkpoints,
    parse_premise,
    parse_query,
    run_analysis,
    validate_manifest_coverage,
    write_artifacts,
)
from toolchoice_freeze import canonical_json_bytes
from toolchoice_protocol import build_turn1_request, build_turn2_request, tool_result_v2
from toolchoice_runner import _expected_transport_audit, stable_idempotency_key


def item(identifier: str = "one") -> dict[str, object]:
    return {
        "example_id": identifier,
        "gold_label": 1,
        "num_variables": 2,
        "template": "parent",
        "interleaving_order": "SB",
        "question": "Premise: Suppose there is a closed system of 2 variables, A and B. "
        "All the statistical relations among these 2 variables are as follows: A correlates with B. "
        "\nHypothesis: A directly causes B.",
    }


def analysis() -> dict[str, object]:
    return {"variables": ["A", "B"], "skeleton": ["A-B"], "non_adjacent": [],
            "v_structures": [], "directed": [], "undirected": ["A-B"]}


def response(turn1: bool, answer: str = "Yes") -> dict[str, object]:
    if turn1:
        return {"status": "completed", "model": "gpt-5.6-terra", "output": [{"type": "function_call",
                "name": "CausalAnalysis", "status": "completed", "call_id": "call", "arguments": json.dumps(analysis())}]}
    return {"status": "completed", "model": "gpt-5.6-terra", "output_text": "Answer: " + answer}


def checkpoint(identifier: str, *, answer: str = "Yes", turn1_error: str | None = None) -> dict[str, object]:
    def arm(name: str) -> dict[str, object]:
        prefix = f"{identifier}:{name}"
        first_ordinal = (1 if name == "Auto" else 2) if turn1_error else (1 if name == "Auto" else 3)
        t1_terminal = {"ordinal": first_ordinal, "outcome": "success"}
        t2_terminal = {"ordinal": first_ordinal + 1, "outcome": "success"}
        return {
            "turn1": {
                "logical_request_id": prefix + ":T1",
                "request_hash": "hash-t1",
                "attempts": [{"attempt": 1, "status": "complete", "transport_terminal": t1_terminal}],
                "response": response(True),
                "protocol_error": turn1_error,
                "validation": True,
                "transport_terminal": t1_terminal,
            },
            "turn2": None if turn1_error else {
                "logical_request_id": prefix + ":T2",
                "request_hash": "hash-t2",
                "attempts": [{"attempt": 1, "status": "complete", "transport_terminal": t2_terminal}],
                "response": response(False, answer),
                "protocol_error": None,
                "validation": True,
                "transport_terminal": t2_terminal,
            },
            "pair_start_delta_seconds": 0.0,
        }
    return {"identity": {}, "status": "complete", "item_id": identifier,
            "submission_order": ["Auto", "Forced"], "arms": {"Auto": arm("Auto"), "Forced": arm("Forced")}}


def mark_unknown(turn: dict[str, object], ordinal: int) -> None:
    terminal = {"ordinal": ordinal, "outcome": "unknown"}
    turn["transport_terminal"] = terminal
    turn["attempts"] = [{"attempt": 1, "status": "unknown", "transport_terminal": terminal}]
    turn["response"] = None
    turn["protocol_error"] = "stage=transport: unknown outcome"
    turn["unknown"] = True


class AnalysisTests(unittest.TestCase):
    def test_full_manifest_premise_and_query_coverage(self) -> None:
        result = validate_manifest_coverage(PACKAGE / "manifests" / "corr2cause_full.jsonl")
        self.assertEqual(result["premise_parsed"], 1162)
        self.assertEqual(result["query_parsed"], 1162)

    def test_parser_and_template_query_semantics(self) -> None:
        premise = parse_premise(item()["question"])
        self.assertEqual(premise.variables, ("A", "B"))
        self.assertEqual(premise.contract.required_present, (frozenset(("A", "B")),))
        self.assertEqual(parse_query(item()).kind, "direct_edge")
        collider = dict(item(), template="has_collider", question=item()["question"].replace(
            "A directly causes B.", "There exists at least one collider (i.e., common effect) of A and B."))
        self.assertEqual(parse_query(collider).kind, "common_effect")

    def test_failure_is_in_primary_denominator_without_no_prediction(self) -> None:
        rows = (item("one"), item("two"))
        checkpoints = {"one": checkpoint("one"), "two": checkpoint("two", turn1_error="turn1.status")}
        report = analyze_records(rows, checkpoints, bootstrap_samples=20)
        self.assertEqual(report["primary"]["n"], 2)
        self.assertEqual(report["primary"]["auto_accuracy"], 0.5)
        self.assertEqual(report["turn2_yes"]["auto"]["coverage"], 0.5)
        self.assertEqual(report["turn2_yes"]["auto"]["recall"], 0.5)

    def test_invalid_cpdag_does_not_discard_valid_final_answer(self) -> None:
        value = checkpoint("one")
        invalid = analysis()
        invalid["directed"] = ["A->B"]
        invalid["undirected"] = []
        value["arms"]["Auto"]["turn1"]["response"]["output"][0]["arguments"] = json.dumps(invalid)
        report = analyze_records((item(),), {"one": value}, bootstrap_samples=10)
        self.assertEqual(report["primary"]["auto_accuracy"], 1.0)
        self.assertEqual(report["coverage"]["auto"]["graph_audit"]["cpdag.completed_cpdag"], 1)

    def test_mechanism_decomposition(self) -> None:
        rows = (item(),)
        same = analyze_records(rows, {"one": checkpoint("one")}, bootstrap_samples=10)
        self.assertEqual(same["mechanism"]["canonical_graph_equal"]["count"], 1)
        self.assertEqual(same["mechanism"]["same_graph_different_answer"]["count"], 0)
        self.assertEqual(same["mechanism"]["legal_subset_accuracy"]["denominator"], 1)
        self.assertEqual(same["symbolic_decomposition"]["auto"]["symbolic_vs_gold"]["correct"], 0)
        different = checkpoint("one")
        different["arms"]["Forced"]["turn2"]["response"] = response(False, "No")
        report = analyze_records(rows, {"one": different}, bootstrap_samples=10)
        self.assertEqual(report["mechanism"]["same_graph_different_answer"]["count"], 1)

    def test_checkpoint_duplicate_missing_and_foreign_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / "one.json").write_text(json.dumps(checkpoint("one")), encoding="utf-8")
            with self.assertRaises(AnalysisError):
                load_checkpoints(directory, ("one", "two"))
            (directory / "two.json").write_text(json.dumps(checkpoint("one")), encoding="utf-8")
            with self.assertRaises(AnalysisError):
                load_checkpoints(directory, ("one", "two"))
            (directory / "two.json").write_text(json.dumps(checkpoint("two")), encoding="utf-8")
            (directory / "foreign.json").write_text(json.dumps(checkpoint("foreign")), encoding="utf-8")
            with self.assertRaises(AnalysisError):
                load_checkpoints(directory, ("one", "two"))
            (directory / "foreign.json").unlink()
            drifted = checkpoint("two")
            drifted["arms"]["Auto"]["unexpected"] = True
            (directory / "two.json").write_text(json.dumps(drifted), encoding="utf-8")
            with self.assertRaises(AnalysisError):
                load_checkpoints(directory, ("one", "two"))

    def test_campaign_checkpoint_requires_exact_identity_logical_id_and_hash_format(self) -> None:
        identity = {
            "snapshot": "snapshot-a", "freeze_sha256": "a" * 64,
            "qualification_sha256": "b" * 64, "manifest_sha256": "c" * 64,
            "model": "gpt-5.6-terra", "openai_sdk": "2.32.0", "httpx": "0.28.1",
            "audit_config": _expected_transport_audit(),
            "concurrency": 64, "pair_slots": 32, "max_attempts": 3,
            "max_unknown_total": 8, "max_unknown_consecutive": 3,
        }
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            valid = checkpoint("one")
            valid["identity"] = identity
            for arm in ("Auto", "Forced"):
                for turn in (1, 2):
                    key = f"turn{turn}"
                    request = {"model": "gpt-5.6-terra", "probe": f"{arm}-{turn}"}
                    valid["arms"][arm][key]["request"] = request
                    valid["arms"][arm][key]["request_hash"] = stable_idempotency_key(
                        "snapshot-a", "one", arm, turn, request
                    )
            (directory / "one.json").write_text(json.dumps(valid), encoding="utf-8")
            self.assertIn("one", load_checkpoints(directory, ("one",), identity=identity))
            drifted = checkpoint("one")
            drifted["identity"] = identity
            drifted["arms"]["Auto"]["turn1"]["logical_request_id"] = "arbitrary"
            (directory / "one.json").write_text(json.dumps(drifted), encoding="utf-8")
            with self.assertRaisesRegex(AnalysisError, "logical_request_id"):
                load_checkpoints(directory, ("one",), identity=identity)
            invalid_hash = checkpoint("one")
            invalid_hash["identity"] = identity
            (directory / "one.json").write_text(json.dumps(invalid_hash), encoding="utf-8")
            with self.assertRaisesRegex(AnalysisError, "request_hash"):
                load_checkpoints(directory, ("one",), identity=identity)

    def test_production_requests_and_hashes_are_fully_recomputed(self) -> None:
        value = checkpoint("one")
        identity = {"snapshot": "snapshot-a"}
        for arm in ("Auto", "Forced"):
            t1 = build_turn1_request(item(), arm, "gpt-5.6-terra")
            call = value["arms"][arm]["turn1"]["response"]["output"][0]
            t2 = build_turn2_request(
                item(), arm, "gpt-5.6-terra", call, tool_result_v2(call)
            )
            for turn, request in ((1, t1), (2, t2)):
                record = value["arms"][arm][f"turn{turn}"]
                record["request"] = request
                record["request_hash"] = stable_idempotency_key(
                    "snapshot-a", "one", arm, turn, request
                )
        _verify_request_bindings((item(),), {"one": value}, identity)
        value["arms"]["Auto"]["turn2"]["request"]["max_output_tokens"] = 1
        with self.assertRaisesRegex(AnalysisError, "frozen builder"):
            _verify_request_bindings((item(),), {"one": value}, identity)

    def test_terminal_turn1_protocol_error_keeps_legal_response_incorrect(self) -> None:
        value = checkpoint("one", turn1_error="response_fingerprint_mismatch")
        identity = {"snapshot": "snapshot-a"}
        for arm in ("Auto", "Forced"):
            turn1 = value["arms"][arm]["turn1"]
            turn1["response"]["system_fingerprint"] = "fp-terminal"
            request = build_turn1_request(item(), arm, "gpt-5.6-terra")
            turn1["request"] = request
            turn1["request_hash"] = stable_idempotency_key(
                "snapshot-a", "one", arm, 1, request
            )
            value["arms"][arm]["turn2"] = None
        _verify_request_bindings((item(),), {"one": value}, identity)
        report = analyze_records((item(),), {"one": value}, bootstrap_samples=10)
        self.assertEqual(report["primary"]["auto_accuracy"], 0.0)
        self.assertEqual(report["primary"]["forced_accuracy"], 0.0)
        self.assertEqual(report["coverage"]["auto"]["t1_materialization"], {"turn1.protocol_error": 1})

    def test_transport_unknown_patterns_control_equivalence_gate(self) -> None:
        rows = tuple(item(str(index)) for index in range(4))
        values = {row["example_id"]: checkpoint(row["example_id"]) for row in rows}
        mark_unknown(values["1"]["arms"]["Auto"]["turn2"], 2)
        mark_unknown(values["2"]["arms"]["Forced"]["turn2"], 2)
        mark_unknown(values["3"]["arms"]["Auto"]["turn2"], 2)
        mark_unknown(values["3"]["arms"]["Forced"]["turn2"], 2)
        report = analyze_records(rows, values, bootstrap_samples=20)
        sensitivity = report["transport_unknown_sensitivity"]
        self.assertEqual(sensitivity["paired_patterns"], {
            "neither": 1, "auto_only": 1, "forced_only": 1, "both": 1,
        })
        self.assertEqual(sensitivity["unknown_logical_requests"], {"auto": 2, "forced": 2, "total": 4})
        self.assertEqual(report["primary"]["accuracy_difference"], 0.0)
        self.assertEqual(sensitivity["scenarios"]["lower"]["accuracy_difference"], -0.5)
        self.assertEqual(sensitivity["scenarios"]["upper"]["accuracy_difference"], 0.5)
        self.assertFalse(report["primary"]["equivalent_0_5pp"])

    def test_attempt_status_cannot_hide_transport_unknown_as_success(self) -> None:
        value = checkpoint("one")
        turn = value["arms"]["Auto"]["turn2"]
        mark_unknown(turn, 2)
        turn["transport_terminal"]["outcome"] = "success"
        turn["attempts"][-1]["transport_terminal"]["outcome"] = "success"
        turn.pop("unknown")
        with self.assertRaisesRegex(AnalysisError, "attempt status"):
            analyze_records((item(),), {"one": value}, bootstrap_samples=10)

    def test_load_checkpoints_rejects_duplicate_or_gapped_global_ordinal(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            value = checkpoint("one")
            value["arms"]["Forced"]["turn2"]["transport_terminal"]["ordinal"] = 2
            value["arms"]["Forced"]["turn2"]["attempts"][-1]["transport_terminal"]["ordinal"] = 2
            (root / "one.json").write_text(json.dumps(value), encoding="utf-8")
            with self.assertRaisesRegex(AnalysisError, "ordinal"):
                load_checkpoints(root, ("one",))

    def test_unknown_turn1_and_turn2_keep_request_binding_and_primary_fail_closed(self) -> None:
        value = checkpoint("one")
        identity = {"snapshot": "snapshot-a"}
        auto_t1 = value["arms"]["Auto"]["turn1"]
        auto_t1["request"] = build_turn1_request(item(), "Auto", "gpt-5.6-terra")
        auto_t1["request_hash"] = stable_idempotency_key("snapshot-a", "one", "Auto", 1, auto_t1["request"])
        mark_unknown(auto_t1, 1)
        value["arms"]["Auto"]["turn2"] = None
        forced_t1 = value["arms"]["Forced"]["turn1"]
        forced_t1["request"] = build_turn1_request(item(), "Forced", "gpt-5.6-terra")
        forced_t1["request_hash"] = stable_idempotency_key("snapshot-a", "one", "Forced", 1, forced_t1["request"])
        forced_t2 = value["arms"]["Forced"]["turn2"]
        call = forced_t1["response"]["output"][0]
        forced_t2["request"] = build_turn2_request(item(), "Forced", "gpt-5.6-terra", call, tool_result_v2(call))
        forced_t2["request_hash"] = stable_idempotency_key("snapshot-a", "one", "Forced", 2, forced_t2["request"])
        mark_unknown(forced_t2, 2)
        _verify_request_bindings((item(),), {"one": value}, identity)
        report = analyze_records((item(),), {"one": value}, bootstrap_samples=10)
        self.assertEqual(report["primary"]["auto_accuracy"], 0.0)
        self.assertEqual(report["primary"]["forced_accuracy"], 0.0)
        self.assertEqual(report["transport_unknown_sensitivity"]["paired_patterns"], {"neither": 0, "auto_only": 0, "forced_only": 0, "both": 1})

    def test_results_requires_ok_full_identity_binding(self) -> None:
        identity = {"snapshot": "snapshot-a"}
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "results.json"
            path.write_bytes(canonical_json_bytes({
                "ok": True, "smoke": False, "snapshot": "snapshot-a",
                "identity": {"snapshot": "other"}, "records": [],
            }))
            with self.assertRaisesRegex(AnalysisError, "identity 精确匹配"):
                _load_results(path, identity, ())

    def test_canonical_output_contains_no_raw_response(self) -> None:
        report = analyze_records((item(),), {"one": checkpoint("one")}, bootstrap_samples=10)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            write_artifacts(output, report)
            value = (output / "statistics.json").read_bytes()
            self.assertEqual(value, canonical_json_bytes(json.loads(value)))
            self.assertNotIn(b"Authorization", value)
            self.assertTrue((output / "RESULTS.md").is_file())

    def test_premise_and_query_adversarial_inputs(self) -> None:
        for value in (
            None,
            "not a Corr2Cause question",
            "Premise: Suppose there is a closed system of 2 variables, A. "
            "All the statistical relations among these 2 variables are as follows: A correlates with B. "
            "Hypothesis: A directly causes B.",
            "Premise: Suppose there is a closed system of 2 variables, A and B. "
            "All the statistical relations among these 2 variables are as follows: A is independent of B given A. "
            "Hypothesis: A directly causes B.",
        ):
            with self.assertRaises(AnalysisError):
                parse_premise(value)
        bad = dict(item(), template="unsupported")
        with self.assertRaises(AnalysisError):
            parse_query(bad)
        bad = dict(item(), template="has_collider")
        with self.assertRaises(AnalysisError):
            parse_query(bad)

    def test_manifest_checkpoint_and_output_paths_fail_closed(self) -> None:
        with self.assertRaises(AnalysisError):
            load_manifest(Path("relative.jsonl"))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            malformed = root / "bad.jsonl"
            malformed.write_text("{", encoding="utf-8")
            with self.assertRaises(AnalysisError):
                load_manifest(malformed)
            checkpoint_path = root / "one.json"
            checkpoint_path.write_text(json.dumps({"status": "complete"}), encoding="utf-8")
            with self.assertRaises(AnalysisError):
                load_checkpoints(root, ("one",))
            with self.assertRaises(AnalysisError):
                write_artifacts(Path("relative"), {"primary": {}})
            with self.assertRaises(AnalysisError):
                write_artifacts(root / "out", {"authorization": "secret"})

    def test_run_analysis_rejects_same_ids_tampered_manifest_before_checkpoints(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tampered = root / "corr2cause_full.jsonl"
            original = (PACKAGE / "manifests" / "corr2cause_full.jsonl").read_text(encoding="utf-8")
            tampered.write_text(original.replace('"gold_label":0', '"gold_label":1', 1), encoding="utf-8")
            with self.assertRaisesRegex(AnalysisError, "stage=analysis.manifest.*冻结 manifest"):
                run_analysis(
                    tampered,
                    root / "checkpoints",
                    root / "out",
                    freeze=root / "freeze.json",
                    run_identity=root / "run_identity.json",
                    results=root / "results.json",
                    bootstrap_samples=0,
                )


if __name__ == "__main__":
    unittest.main()
