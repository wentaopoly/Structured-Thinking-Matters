from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

import stepgame_protocol as protocol


VISIBLE = (
    {"source": "Ada", "target": "Bea", "direction": "left", "evidence_sentence_id": 1},
    {"source": "Bea", "target": "Cia", "direction": "above", "evidence_sentence_id": 2},
)


class StepGameProtocolTests(unittest.TestCase):
    def test_closed_ontology_and_tool_schema_are_exact(self):
        self.assertEqual(
            protocol.SPATIAL_ONTOLOGY,
            frozenset({"left", "right", "above", "below", "upper-left", "upper-right", "lower-left", "lower-right", "overlap"}),
        )
        self.assertEqual(protocol.TURN1_DIRECTIONS, protocol.SPATIAL_ONTOLOGY - {"overlap"})
        self.assertEqual(
            protocol.SPATIAL_CONSTRAINT_GRAPH_TOOL,
            {
                "type": "function",
                "name": "SpatialConstraintGraph",
                "description": "Return only explicitly visible spatial constraints for the next turn.",
                "parameters": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["nodes", "edges"],
                    "properties": {
                        "nodes": {"type": "array", "items": {"type": "string"}, "minItems": 1},
                        "edges": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["source", "target", "direction", "evidence_sentence_id"],
                                "properties": {
                                    "source": {"type": "string"},
                                    "target": {"type": "string"},
                                    "direction": {"type": "string", "enum": sorted(protocol.TURN1_DIRECTIONS)},
                                    "evidence_sentence_id": {"type": "integer"},
                                },
                            },
                        },
                    },
                },
            },
        )

    def test_prose_validator_accepts_exact_and_inverse_then_canonicalizes(self):
        exact = "1: Ada is to the left of Bea.\n2: Bea is above Cia."
        inverse = "1: Bea is to the right of Ada.\n2: Cia is below Bea."
        expected = protocol.materialize_graph(VISIBLE)
        self.assertEqual(protocol.validate_prose_turn1(exact, VISIBLE), expected)
        self.assertEqual(protocol.validate_prose_turn1(inverse, VISIBLE), expected)

    def test_prose_validator_requires_every_visible_fact_exactly_once(self):
        with self.assertRaisesRegex(protocol.ProtocolFormatError, "exactly once"):
            protocol.validate_prose_turn1(
                "1: Ada is to the left of Bea.",
                VISIBLE,
            )

    def test_turn1_rejects_wrong_direction_new_or_derived_duplicate_mismatched_and_unknown(self):
        cases = (
            "1: Bea is to the left of Ada.",
            "3: Ada is above Cia.",
            "1: Ada is to the left of Bea.\n1: Ada is to the left of Bea.",
            "2: Ada is to the left of Bea.",
            "1: Ada is to the left of Zed.",
            "1: Ada is to the left of Bea.\nAnswer: left",
            "1: Ada is to the left of Bea.\nQuery: Ada relative to Bea",
        )
        for payload in cases:
            with self.assertRaises(protocol.ProtocolFormatError, msg=payload):
                protocol.validate_prose_turn1(payload, VISIBLE)

    def test_structured_parser_requires_one_expected_call_and_exact_json_schema(self):
        graph = protocol.materialize_graph(VISIBLE)
        payload = {"name": "SpatialConstraintGraph", "arguments": json.dumps(graph, separators=(",", ":"))}
        self.assertEqual(protocol.parse_structured_turn1_calls([payload], VISIBLE), graph)
        inverse_graph = {
            "nodes": graph["nodes"],
            "edges": [
                {"source": "Bea", "target": "Ada", "direction": "right", "evidence_sentence_id": 1},
                {"source": "Cia", "target": "Bea", "direction": "below", "evidence_sentence_id": 2},
            ],
        }
        inverse_payload = {
            "name": "SpatialConstraintGraph",
            "arguments": json.dumps(inverse_graph),
        }
        self.assertEqual(
            protocol.parse_structured_turn1_calls([inverse_payload], VISIBLE),
            graph,
        )
        invalid_calls = (
            [],
            [payload, payload],
            [{"name": "Other", "arguments": payload["arguments"]}],
            [{"name": "SpatialConstraintGraph", "arguments": '{"nodes":[],"edges":[]}'}],
            [{"name": "SpatialConstraintGraph", "arguments": '{"nodes":["Ada","Bea"],"edges":[{"source":"Ada","target":"Bea","direction":"overlap","evidence_sentence_id":1}]}'}],
            [{"name": "SpatialConstraintGraph", "arguments": '{"nodes":["Ada","Bea"],"edges":[{"source":"Ada","target":"Bea","direction":"left","evidence_sentence_id":1,"extra":0}]}'}],
        )
        for calls in invalid_calls:
            with self.assertRaises(protocol.ProtocolFormatError):
                protocol.parse_structured_turn1_calls(calls, VISIBLE)

    def test_structured_validator_rejects_same_label_wrong_direction_and_sentence_mismatch(self):
        wrong_direction = {"nodes": ["Ada", "Bea"], "edges": [{"source": "Bea", "target": "Ada", "direction": "left", "evidence_sentence_id": 1}]}
        mismatch = {"nodes": ["Ada", "Bea"], "edges": [{"source": "Ada", "target": "Bea", "direction": "left", "evidence_sentence_id": 2}]}
        for graph in (wrong_direction, mismatch):
            payload = {"name": "SpatialConstraintGraph", "arguments": json.dumps(graph)}
            with self.assertRaises(protocol.ProtocolFormatError):
                protocol.parse_structured_turn1_calls([payload], VISIBLE)

    def test_structured_validator_requires_complete_edges_and_nodes(self):
        incomplete = {
            "nodes": ["Ada", "Bea"],
            "edges": [VISIBLE[0]],
        }
        payload = {
            "name": "SpatialConstraintGraph",
            "arguments": json.dumps(incomplete),
        }
        with self.assertRaisesRegex(protocol.ProtocolFormatError, "exactly once"):
            protocol.parse_structured_turn1_calls([payload], VISIBLE)
        incomplete_nodes = {
            "nodes": ["Ada", "Bea"],
            "edges": list(VISIBLE),
        }
        nodes_payload = {
            "name": "SpatialConstraintGraph",
            "arguments": json.dumps(incomplete_nodes),
        }
        with self.assertRaisesRegex(protocol.ProtocolFormatError, "complete explicit graph"):
            protocol.parse_structured_turn1_calls([nodes_payload], VISIBLE)

    def test_structured_nodes_accept_story_order_but_reject_missing_extra_or_duplicate(self):
        canonical = protocol.materialize_graph(VISIBLE)
        story_order = {
            "nodes": ["Cia", "Ada", "Bea"],
            "edges": list(reversed(VISIBLE)),
        }
        payload = {
            "name": "SpatialConstraintGraph",
            "arguments": json.dumps(story_order),
        }
        self.assertEqual(
            protocol.parse_structured_turn1_calls([payload], VISIBLE),
            canonical,
        )
        invalid_nodes = (
            ["Ada", "Bea"],
            ["Ada", "Bea", "Cia", "Zed"],
            ["Ada", "Bea", "Cia", "Cia"],
        )
        for nodes in invalid_nodes:
            graph = {"nodes": nodes, "edges": list(VISIBLE)}
            invalid_payload = {
                "name": "SpatialConstraintGraph",
                "arguments": json.dumps(graph),
            }
            with self.assertRaises(protocol.ProtocolFormatError, msg=nodes):
                protocol.parse_structured_turn1_calls([invalid_payload], VISIBLE)

    def test_answer_parser_has_closed_exact_json_grammar(self):
        self.assertEqual(protocol.parse_spatial_answer('{"answer":"upper-left"}'), "upper-left")
        invalid = (
            "left",
            "```json\n{\"answer\":\"left\"}\n```",
            '{"answer":"left","reason":"because"}',
            '{"answer":"Left"}',
            '{"answer":"north"}',
            '{"answer":"left"}\ncommentary',
        )
        for payload in invalid:
            with self.assertRaises(protocol.ProtocolFormatError, msg=payload):
                protocol.parse_spatial_answer(payload)

    def test_prompt_arms_preserve_information_separation(self):
        story = "Ada is to the left of Bea. Bea is above Cia."
        query = {"source": "Ada", "target": "Cia"}
        direct = protocol.build_direct_prompt(story, query)
        prose = protocol.build_prose_turn1_prompt(story)
        structured = protocol.build_structured_turn1_prompt(story)
        materialized = protocol.materialize_graph(VISIBLE)
        turn2 = protocol.build_turn2_prompt(materialized, query)
        gold = protocol.build_gold_prompt(VISIBLE, query)
        self.assertIn(story, direct)
        self.assertIn("Ada", direct)
        for turn1 in (prose, structured):
            self.assertIn(story, turn1)
            self.assertIn("every explicitly stated spatial fact exactly once", turn1)
            self.assertNotIn("relative to", turn1)
            self.assertNotIn("Cia?", turn1)
        self.assertIn("SpatialConstraintGraph", structured)
        self.assertNotIn(story, turn2)
        self.assertIn("Ada", turn2)
        self.assertIn("Cia", turn2)
        self.assertIn(json.dumps(materialized, sort_keys=True, separators=(",", ":")), turn2)
        self.assertNotIn(story, gold)
        self.assertIn("Gold spatial constraint graph", gold)

    def test_real_k10_multiline_story_builds_prompts_without_raw_answer_or_question(self):
        manifest_path = PACKAGE_ROOT / "data" / "manifests" / "stepgame_dev.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        item = next(
            value for value in manifest
            if value["id"] == "stepgame:dev:k10:overlap:4d9f761d9866197847cb4fffcc555a8d55c7052d5383229f758958cce25c10c1"
        )
        story = "\n".join(
            f"{fact['sentence_id']}: {fact['text']}"
            for fact in item["story_text"]
        )
        query = {
            "source": item["question"]["source"],
            "target": item["question"]["target"],
        }
        prompts = (
            protocol.build_direct_prompt(story, query),
            protocol.build_prose_turn1_prompt(story),
            protocol.build_structured_turn1_prompt(story),
        )
        self.assertGreater(len(story.splitlines()), 1)
        for prompt in prompts:
            self.assertIn(story, prompt)
            self.assertNotIn(item["question"]["text"], prompt)
            self.assertNotIn(f"\t{item['label']}\t", prompt)
            self.assertNotIn(item["raw_example"], prompt)

    def test_multiline_story_rejects_cr_blank_or_untrimmed_lines(self):
        valid = "1: Ada is left of Bea.\n2: Bea is above Cia."
        self.assertIn(valid, protocol.build_prose_turn1_prompt(valid))
        invalid = (
            "",
            " 1: Ada is left of Bea.\n2: Bea is above Cia.",
            "1: Ada is left of Bea.\n2: Bea is above Cia. ",
            "1: Ada is left of Bea.\r\n2: Bea is above Cia.",
            "1: Ada is left of Bea.\n\n2: Bea is above Cia.",
            "1: Ada is left of Bea.\n 2: Bea is above Cia.",
        )
        for story in invalid:
            with self.assertRaises(protocol.ProtocolFormatError, msg=repr(story)):
                protocol.build_prose_turn1_prompt(story)

    def test_query_and_entity_fields_remain_strictly_single_line(self):
        with self.assertRaises(protocol.ProtocolFormatError):
            protocol.build_direct_prompt(
                "1: Ada is left of Bea.",
                {"source": "Ad\ra", "target": "Bea"},
            )
        with self.assertRaises(protocol.ProtocolFormatError):
            protocol.canonical_edge({
                "source": "Ada\u2028hidden",
                "target": "Bea",
                "direction": "left",
                "evidence_sentence_id": 1,
            })

    def test_materializer_is_immutable_deterministic_and_rejects_overlap_in_turn_one(self):
        graph = protocol.materialize_graph(tuple(reversed(VISIBLE)))
        self.assertEqual(protocol.materialize_gold_graph(tuple(reversed(VISIBLE))), graph)
        self.assertEqual(graph["nodes"], ["Ada", "Bea", "Cia"])
        self.assertEqual(graph["edges"], list(VISIBLE))
        with self.assertRaises(protocol.ProtocolFormatError):
            protocol.materialize_graph(({"source": "Ada", "target": "Bea", "direction": "overlap", "evidence_sentence_id": 3},))


if __name__ == "__main__":
    unittest.main()
