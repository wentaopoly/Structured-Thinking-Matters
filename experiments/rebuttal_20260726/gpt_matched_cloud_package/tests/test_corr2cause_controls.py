import json, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from gpt_control_freeze import BALANCED_IDS_SHA256, balanced, full
from gpt_control_protocol import parse_structured_turn1, structured_turn1_request
from gpt_corr2cause_controls import Ledger, execute_arm, resume_identity_matches, run_identity
from gpt_control_report import bootstrap, classify, mcnemar, validate_arm

MANIFEST = ROOT / "manifests" / "corr2cause_full.jsonl"
ARGS = json.dumps({"variables": ["A"], "skeleton": [], "non_adjacent": [], "v_structures": [], "directed": [], "undirected": []})
class Response:
    def __init__(self, text="", calls=()): self.id = "r"; self.model = "gpt-5.6-terra"; self.output_text = text; self.output = list(calls)
    def model_dump(self): return {"id": self.id, "model": self.model, "output_text": self.output_text, "output": self.output}
class Responses:
    def __init__(self, values): self.values, self.calls = list(values), []
    def create(self, **kwargs): self.calls.append(kwargs); return self.values.pop(0)
class Client:
    def __init__(self, values): self.responses = Responses(values)
class ControlTests(unittest.TestCase):
    def test_frozen_full_and_balanced_selection(self):
        self.assertEqual(len(full(MANIFEST)), 1162)
        rows = balanced(MANIFEST)
        self.assertEqual(len(rows), 360); self.assertEqual(sum(x["gold_label"] for x in rows), 180)
        self.assertEqual(sum(x["arm_order"] == ("DirectPC", "TwoTurnProsePC", "Structured") for x in rows), 60)
    def test_auto_and_forced_only_change_choice(self):
        ex = full(MANIFEST)[0]
        auto = structured_turn1_request("gpt-5.6-terra", ex["question"], "auto")
        forced = structured_turn1_request("gpt-5.6-terra", ex["question"], {"type": "function", "name": "CausalAnalysis"})
        self.assertEqual({k: v for k, v in auto.items() if k != "tool_choice"}, {k: v for k, v in forced.items() if k != "tool_choice"})
    def test_parser_requires_exact_schema_and_one_call(self):
        call = {"type": "function_call", "name": "CausalAnalysis", "call_id": "c", "arguments": ARGS}
        self.assertEqual(parse_structured_turn1({"output": [call]})[0]["call_id"], "c")
        with self.assertRaises(ValueError): parse_structured_turn1({"output": []})
    def test_ledger_reconciles_unknown_start_append_only(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = Ledger(Path(directory) / "raw.jsonl")
            ledger.append({"event": "request_started", "model": "gpt-5.6-terra", "example_id": "x", "arm": "Auto", "turn": 1, "attempt": 1, "logical_call_id": "l", "request_sha256": "h"})
            ledger.reconcile_unknown_starts()
            self.assertEqual([x["event"] for x in ledger.events], ["request_started", "request_interrupted_unknown_outcome"])
    def test_structured_execution_records_two_turns(self):
        call = {"type": "function_call", "name": "CausalAnalysis", "call_id": "c", "arguments": ARGS}
        with tempfile.TemporaryDirectory() as directory:
            ledger = Ledger(Path(directory) / "raw.jsonl"); example = full(MANIFEST)[0]
            client = Client([Response(calls=[call]), Response("Answer: Yes")])
            execute_arm(ledger, client, control="auto-forced", model="gpt-5.6-terra", example=example, arm="Auto", endpoint="https://example/v1", snapshot="snapshot", secret="secret")
            self.assertEqual(len(client.responses.calls), 2)
            self.assertEqual(client.responses.calls[0]["tool_choice"], "auto")
            self.assertEqual(ledger.terminal_arm("gpt-5.6-terra", example["example_id"], "Auto")["prediction"], 1)
    def test_fixed_denominator_statistics_and_paired_bootstrap(self):
        metric = classify([0, 1, 1], [0, 0, 1])
        self.assertEqual(metric["n_fixed_denominator"], 3); self.assertEqual(metric["yes_recall"], .5)
        self.assertEqual(metric["no_collapse_status"], "RESOLVED")
        self.assertEqual(mcnemar([0, 0], [0, 1], [0, 1])["exact_two_sided_p"], 1.0)
        interval = bootstrap([0, 0], [0, 1], [0, 1], draws=100)["accuracy_difference_right_minus_left_95pct"]
        self.assertGreaterEqual(interval[0], 0); self.assertLessEqual(interval[1], 1)
    def test_invalid_gold_no_is_never_a_fail_closed_true_negative(self):
        metric = classify([0, 1], [None, 1])
        self.assertEqual(metric["accuracy_fail_closed"], .5)
        self.assertEqual(metric["invalid_total"], 1); self.assertEqual(metric["invalid_gold_no"], 1)
        self.assertEqual(metric["parsed_only"]["confusion"]["gold_no_pred_no"], 0)
        self.assertEqual(metric["yes_recall"], 1.0)
    def test_gold_no_protocol_failure_becomes_none_not_true_negative(self):
        example = next(x for x in full(MANIFEST) if x["gold_label"] == 0)
        events = [{"event": "arm_terminal", "model": "gpt-5.6-terra", "example_id": example["example_id"], "arm": "Auto", "status": "protocol_error"}]
        prediction, errors, _models = validate_arm(events, "auto-forced", "gpt-5.6-terra", example, "Auto")
        self.assertIsNone(prediction); self.assertEqual(errors, [])
        metric = classify([0], [prediction])
        self.assertEqual(metric["accuracy_fail_closed"], 0.0)
        self.assertEqual(metric["parsed_only"]["confusion"]["gold_no_pred_no"], 0)
    def test_none_is_wrong_for_mcnemar_and_bootstrap(self):
        self.assertEqual(mcnemar([None], [0], [0])["left_wrong_right_right"], 1)
        self.assertEqual(mcnemar([None], [0], [0])["left_right_right_wrong"], 0)
        interval = bootstrap([None], [0], [0], draws=100)["accuracy_difference_right_minus_left_95pct"]
        self.assertEqual(interval, [1.0, 1.0])
    def test_json_round_trip_identity_allows_resume(self):
        rows = full(MANIFEST)
        identity = run_identity(control="auto-forced", model="gpt-5.6-terra", manifest=MANIFEST, rows=rows, endpoint="https://example/v1", snapshot="snapshot", arms=("Auto", "Forced"), max_examples_in_flight=1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "run.json"; path.write_text(json.dumps(identity))
            self.assertIsInstance(identity["arms"], list)
            self.assertIsInstance(identity["permitted_model_roster"], list)
            self.assertTrue(resume_identity_matches(json.loads(path.read_text()), identity))
if __name__ == "__main__": unittest.main()
