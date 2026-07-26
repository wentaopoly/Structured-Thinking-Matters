import json
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cladder_common import MODELS, SPLITS, safe_base_url
import cladder_freeze
from cladder_freeze import choose, load_split, source_paths
from cladder_frozen_protocol import exact_scenario, final_answer
from cladder_runner import Caller, execute_arm, validate_max_pairs_in_flight
from cladder_validate import classification, exact_mcnemar

class Response:
    def __init__(self, text="", output=()):
        self.id, self.model, self.output_text, self.output = "r", "returned-snapshot", text, list(output)
    def model_dump(self):
        return {"id": self.id, "model": self.model, "output_text": self.output_text, "output": self.output}

class Responses:
    def __init__(self, values): self.values, self.calls = list(values), []
    def create(self, **kwargs): self.calls.append(kwargs); return self.values.pop(0)

class Client:
    def __init__(self, values): self.responses = Responses(values)

class Tests(unittest.TestCase):
    def test_frozen_models_and_cells(self):
        self.assertEqual(MODELS, ("gpt-5.6-luna", "gpt-5.6-terra"))
        self.assertEqual(set(SPLITS), {"rung1_balanced", "rung1_anti_commonsense", "rung2_balanced"})

    def test_answer_and_schema_are_strict(self):
        self.assertEqual(final_answer("work\nAnswer: Yes"), 1)
        self.assertEqual(final_answer("work\n**Answer: No**"), 0)
        with self.assertRaises(ValueError): final_answer("maybe")
        scenario = {"variables": ["X"], "variable_meanings": ["thing"], "directed_edges": [], "query_type": "marginal", "probability_facts": [], "target_quantity": "P(X=1)"}
        self.assertEqual(exact_scenario(json.dumps(scenario)), scenario)
        scenario["extra"] = "no"
        with self.assertRaises(ValueError): exact_scenario(json.dumps(scenario))

    def test_preregistered_selection_sizes_and_counterbalance(self):
        rows = [{"example_id": f"e{i}", "gold_label": i % 2, "query_type": "marginal", "num_variables": 2} for i in range(350)]
        full = choose(rows, "full", 300)
        self.assertEqual(len(full), 300)
        self.assertEqual(sum(row["gold_label"] for row in full), 150)
        smoke = choose(rows, "smoke", 300)
        self.assertEqual(len(smoke), 30)
        self.assertEqual(sum(row["gold_label"] for row in smoke), 15)
        self.assertLessEqual(abs(sum(row["interleaving_order"] == "BS" for row in smoke) - sum(row["interleaving_order"] == "SB" for row in smoke)), 1)

    def test_official_source_filenames_and_join_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory)
            metadata = [{"model_id": "m1", "story_id": "s1", "graph_id": "g1", "background": "X has a direct effect on Y.", "structure": "X = x; Y = y", "difficulty": "easy"}]
            balanced = [
                {"question_id": 1, "desc_id": 1, "given_info": "P(X=1)=0.5.", "question": "Is X likely?", "answer": "yes", "meta": {"rung": 1, "model_id": "m1", "story_id": "s1", "graph_id": "g1", "query_type": "marginal"}},
                {"question_id": 2, "desc_id": 1, "given_info": "P(X=1)=0.5.", "question": "Is X likely?", "answer": "no", "meta": {"rung": 2, "model_id": "m1", "story_id": "s1", "graph_id": "g1", "query_type": "backadj"}},
            ]
            anti = [{"question_id": 3, "desc_id": 1, "given_info": "P(X=1)=0.5.", "question": "Is X likely?", "answer": "yes", "meta": {"rung": 1, "model_id": "m1", "story_id": "s1", "graph_id": "g1", "query_type": "marginal"}}]
            (data / "cladder-v1-q-balanced.json").write_text(json.dumps(balanced))
            (data / "cladder-v1-q-anticommonsense.json").write_text(json.dumps(anti))
            (data / "cladder-v1-meta-models.json").write_text(json.dumps(metadata))
            self.assertEqual(source_paths(data, "balanced")[0].name, "cladder-v1-q-balanced.json")
            self.assertEqual(source_paths(data, "anticommonsense")[0].name, "cladder-v1-q-anticommonsense.json")
            fixture_hashes = {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in data.iterdir()
            }
            with mock.patch.dict(
                cladder_freeze.OFFICIAL_FILE_SHA256,
                fixture_hashes,
                clear=True,
            ):
                self.assertEqual(len(load_split(data, "rung1_balanced")[0]), 1)
                self.assertEqual(len(load_split(data, "rung1_anti_commonsense")[0]), 1)
                self.assertEqual(len(load_split(data, "rung2_balanced")[0]), 1)

    def test_baseline_resume_and_pair_limits(self):
        example = {"input": "scenario", "interleaving_order": "BS"}
        state = {"arms": {}}
        client = Client([Response("working"), Response("Answer: Yes")])
        execute_arm(Caller("https://example/v1", "secret", "gpt-5.6-terra", "snapshot", state, "baseline", lambda: None, client), "baseline", example)
        self.assertEqual(state["arms"]["baseline"]["prediction"], 1)
        self.assertEqual(len(client.responses.calls), 2)
        self.assertEqual(client.responses.calls[0]["input"][1]["content"], client.responses.calls[1]["input"][1]["content"])
        self.assertEqual(validate_max_pairs_in_flight("64"), 64)
        with self.assertRaises(ValueError): validate_max_pairs_in_flight(65)

    def test_metrics_and_url(self):
        self.assertEqual(classification([0, 1], [0, 1])["accuracy"], 1)
        self.assertEqual(exact_mcnemar(0, 0), 1)
        self.assertEqual(safe_base_url("https://example/v1/"), "https://example/v1")
        with self.assertRaises(ValueError): safe_base_url("https://key@example/v1")

if __name__ == "__main__": unittest.main()
