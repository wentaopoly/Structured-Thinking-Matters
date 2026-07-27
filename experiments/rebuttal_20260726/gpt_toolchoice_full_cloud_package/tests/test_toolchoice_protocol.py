import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from toolchoice_protocol import (
    ANALYSIS_FIELDS,
    build_turn1_request,
    build_turn2_request,
    canonical_analysis,
    final_answer,
    parse_turn1_response,
    parse_turn2,
    tool_result_v2,
    turn1_request,
)


class ProtocolTests(unittest.TestCase):
    def test_arms_are_identical_except_tool_choice(self):
        question = "Premises\nHypothesis: X causes Y"
        auto = turn1_request(question, "model-snapshot", "auto")
        forced = turn1_request(question, "model-snapshot", "forced")
        self.assertEqual({k: v for k, v in auto.items() if k != "tool_choice"},
                         {k: v for k, v in forced.items() if k != "tool_choice"})
        self.assertEqual(auto["tool_choice"], "auto")
        self.assertEqual(forced["tool_choice"], {"type": "function", "name": "CausalAnalysis"})
        self.assertFalse(auto["store"])
        self.assertIn("MUST be a call", auto["input"][0]["content"])
        self.assertEqual(auto["input"][1]["content"], 'Question: Premises\nCan we deduce the following: X causes Y? Answer "Yes" or "No".\n')

    def test_turn_one_requires_completed_model_and_one_exact_call(self):
        arguments = {field: (["A", "B"] if field == "variables" else []) for field in ANALYSIS_FIELDS}
        raw = {"model": "model-snapshot", "status": "completed", "output": [
            {"type": "function_call", "name": "CausalAnalysis", "call_id": "call-1",
             "status": "completed", "arguments": json.dumps(arguments)}]}
        parsed = parse_turn1_response(raw, "model-snapshot")
        self.assertTrue(parsed.ok)
        self.assertEqual(parsed.value.analysis["variables"], ("A", "B"))
        for malformed in (
            {**raw, "status": "in_progress"},
            {**raw, "model": "other"},
            {**raw, "output": []},
            {**raw, "output": raw["output"] * 2},
            {**raw, "output": [{**raw["output"][0], "arguments": "{}"}]},
            {**raw, "output": [{**raw["output"][0], "status": "incomplete"}]},
            {**raw, "output": [
                {"type": "message", "content": [{"type": "output_text", "text": "extra"}]},
                raw["output"][0],
            ]},
        ):
            self.assertFalse(parse_turn1_response(malformed, "model-snapshot").ok)
        with_reasoning = {
            **raw,
            "output": [{"type": "reasoning", "summary": []}, raw["output"][0]],
        }
        self.assertTrue(parse_turn1_response(with_reasoning, "model-snapshot").ok)

    def test_final_answer_is_terminal_and_wrapper_is_symmetric(self):
        self.assertEqual(final_answer("reasoning\n**Answer: Yes**").value, True)
        self.assertEqual(final_answer("reasoning\n**Answer: No**").value, False)
        self.assertEqual(final_answer("reasoning\nAnswer: Yes").value, True)
        for text in ("Answer: Yes then", "NotAnswer: Yes", "**Answer: Yes", "Answer: Yes**",
                     "Answer: No.", "Answer: Yes\nmore", "Answer: No\nAnswer: Yes"):
            self.assertFalse(final_answer(text).ok, text)

    def test_runner_interfaces_raise_on_bad_envelope_and_materialize_call(self):
        arguments = {field: (["A", "B"] if field == "variables" else []) for field in ANALYSIS_FIELDS}
        call = {"type": "function_call", "name": "CausalAnalysis", "call_id": "c", "status": "completed", "arguments": json.dumps(arguments)}
        self.assertIn("Variables: A, B", tool_result_v2(call))
        self.assertTrue(parse_turn2({"model": "m", "status": "completed", "output_text": "Answer: Yes"}, "m"))
        with self.assertRaises(ValueError):
            parse_turn2({"model": "m", "status": "completed", "output_text": "yes"}, "m")

    def test_request_input_validation_and_turn2_identity(self):
        item = {"question": "Premise\nHypothesis: H"}
        call = {"type": "function_call", "name": "CausalAnalysis", "call_id": "c", "arguments": "{}"}
        request = build_turn2_request(item, "Auto", "m", call, "out")
        self.assertFalse(request["store"])
        self.assertEqual(request["input"][-1]["call_id"], "c")
        for arguments in (
            (item, "bad-arm", "m"),
            ({"question": "missing marker"}, "Auto", "m"),
            (item, "Auto", ""),
        ):
            with self.assertRaises(ValueError):
                build_turn1_request(*arguments)
        with self.assertRaises(ValueError):
            build_turn2_request(item, "Auto", "m", {}, "out")
        with self.assertRaises(ValueError):
            build_turn2_request(item, "Auto", "", call, "out")
        with self.assertRaises(ValueError):
            build_turn2_request(
                item,
                "Auto",
                "m",
                call,
                {"type": "function_call_output", "call_id": "c", "output": "out"},
            )

    def test_schema_and_response_adversarial_inputs(self):
        good = {field: (["A", "B"] if field == "variables" else []) for field in ANALYSIS_FIELDS}
        self.assertTrue(canonical_analysis(good).ok)
        for value in (
            None,
            {},
            {**good, "extra": []},
            {**good, "directed": "A->B"},
            {**good, "directed": [""]},
            {**good, "variables": []},
        ):
            self.assertFalse(canonical_analysis(value).ok)
        for response in (
            None,
            {"status": "completed", "model": "m", "output": "bad"},
            {"status": "completed", "model": "", "output": []},
            {"status": "completed", "model": "m", "output": [
                {"type": "function_call", "name": "Other", "call_id": "c", "arguments": "{}"}
            ]},
            {"status": "completed", "model": "m", "output": [
                {"type": "function_call", "name": "CausalAnalysis", "call_id": "", "arguments": "{}"}
            ]},
            {"status": "completed", "model": "m", "output": [
                {"type": "function_call", "name": "CausalAnalysis", "call_id": "c", "arguments": "{"}
            ]},
        ):
            self.assertFalse(parse_turn1_response(response).ok)
        self.assertFalse(final_answer(None).ok)
        with self.assertRaises(ValueError):
            parse_turn2({"status": "incomplete", "model": "m", "output_text": "Answer: Yes"}, "m")
        with self.assertRaises(ValueError):
            parse_turn2({"status": "completed", "model": "other", "output_text": "Answer: Yes"}, "m")
        with self.assertRaises(ValueError):
            tool_result_v2({"arguments": "{"})
        with self.assertRaises(ValueError):
            tool_result_v2({"arguments": "{}"})


if __name__ == "__main__":
    unittest.main()
