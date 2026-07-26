from __future__ import annotations

import json
import unittest

from _contract import package_module


class ProtocolContractTests(unittest.TestCase):
    def test_kinship_graph_tool_is_an_exact_closed_schema(self):
        protocol = package_module("clutrr_protocol")
        expected = {
            "type": "function",
            "name": "KinshipGraph",
            "description": "Return only the visible kinship graph needed for the next turn.",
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
                            "required": ["subject", "relation", "object"],
                            "properties": {
                                "subject": {"type": "string"},
                                "relation": {"type": "string", "enum": sorted(protocol.KINSHIP_ONTOLOGY)},
                                "object": {"type": "string"},
                            },
                        },
                    },
                },
            },
        }
        self.assertEqual(protocol.KINSHIP_GRAPH_TOOL, expected)

    def test_strict_answer_parser_accepts_only_one_terminal_ontology_relation(self):
        protocol = package_module("clutrr_protocol")
        self.assertEqual(protocol.parse_ontology_answer('{"answer":"grandmother"}'), "grandmother")
        self.assertEqual(protocol.parse_ontology_answer('{"answer":"son-in-law"}'), "son-in-law")
        self.assertIn("no-relation", protocol.KINSHIP_ONTOLOGY)
        self.assertIn("sister-in-law", protocol.KINSHIP_ONTOLOGY)
        invalid = (
            "grandmother",
            '{"answer":"Grandmother"}',
            '{"answer":"grandmother","why":"extra"}',
            '{"answer":"cousin"}',
            '{"answer":["grandmother"]}',
            '{"answer":"grandmother"}\ntrailing',
        )
        for payload in invalid:
            with self.assertRaises(protocol.ProtocolFormatError, msg=payload):
                protocol.parse_ontology_answer(payload)

    def test_turn_one_is_query_blind_and_turn_two_is_story_free(self):
        protocol = package_module("clutrr_protocol")
        story = [
            {"subject": "Ada", "relation": "mother", "object": "Bea"},
            {"subject": "Bea", "relation": "mother", "object": "Cia"},
        ]
        query = {"subject": "Ada", "object": "Cia"}
        t1 = protocol.build_turn1_prompt(story)
        t2 = protocol.build_turn2_prompt(query)
        serialized_story = json.dumps(story, sort_keys=True)
        self.assertIn("Ada", t1, "T1 receives the story, including its participant names")
        self.assertIn("Cia", t1, "T1 receives the story, including its participant names")
        self.assertNotIn('"query"', t1, "T1 must not receive a query object")
        self.assertNotIn("What is the relation", t1)
        self.assertNotIn(serialized_story, t2)
        self.assertNotIn("Ada is the mother of Bea.", t2)
        self.assertIn("Ada", t2)
        self.assertIn("Cia", t2)

    def test_production_prompts_keep_story_extraction_and_gold_graph_separate(self):
        protocol = package_module("clutrr_protocol")
        story = "[Bea] is the mother of [Ada]. [Cia] is [Bea]'s mother."
        query = {"subject": "Cia", "object": "Ada"}
        edges = [
            {"subject": "Bea", "relation": "mother", "object": "Ada"},
            {"subject": "Cia", "relation": "mother", "object": "Bea"},
        ]
        prose_t1 = protocol.build_prose_turn1_prompt(story)
        graph_t1 = protocol.build_graph_turn1_prompt(story)
        direct = protocol.build_direct_prompt(story, query)
        gold = protocol.build_gold_prompt(edges, query)
        for turn_one in (prose_t1, graph_t1):
            self.assertIn(story, turn_one)
            self.assertNotIn("Cia relative to Ada", turn_one)
        self.assertIn(story, direct)
        self.assertIn("Cia", direct)
        self.assertNotIn(story, gold)
        self.assertIn("mother", gold)

    def test_graph_and_prose_materializers_are_canonical_and_lossless(self):
        protocol = package_module("clutrr_protocol")
        edges = [
            {"subject": "Dax", "relation": "father", "object": "Eli"},
            {"subject": "Ada", "relation": "mother", "object": "Bea"},
        ]
        graph = protocol.materialize_graph(edges)
        prose = protocol.materialize_prose(edges)
        self.assertEqual(graph["edges"], sorted(edges, key=lambda edge: (edge["subject"], edge["relation"], edge["object"])))
        self.assertEqual(graph["nodes"], ["Ada", "Bea", "Dax", "Eli"])
        self.assertEqual(prose, "Ada is the mother of Bea. Dax is the father of Eli.")
        self.assertEqual(protocol.materialize_graph(list(reversed(edges))), graph)

    def test_prose_inventory_and_structured_graph_reject_derived_or_hidden_edges(self):
        protocol = package_module("clutrr_protocol")
        visible = [
            {"subject": "Ada", "relation": "mother", "object": "Bea"},
            {"subject": "Bea", "relation": "mother", "object": "Cia"},
        ]
        prose_graph = protocol.parse_prose_inventory(
            "Ada is the mother of Bea.\nBea is the mother of Cia."
        )
        self.assertEqual(protocol.validate_visible_graph(prose_graph, visible), prose_graph)
        inverse = protocol.parse_prose_inventory(
            "Bea is the daughter of Ada.\nCia is the daughter of Bea."
        )
        self.assertEqual(protocol.validate_visible_graph(inverse, visible), prose_graph)
        derived = protocol.parse_prose_inventory("Ada is the grandmother of Cia.")
        with self.assertRaises(protocol.ProtocolFormatError):
            protocol.validate_visible_graph(derived, visible)
        graph = protocol.materialize_graph(
            [{"subject": "Ada", "relation": "grandmother", "object": "Cia"}]
        )
        with self.assertRaises(protocol.ProtocolFormatError):
            protocol.validate_visible_graph(graph, visible)
        with self.assertRaises(protocol.ProtocolFormatError):
            protocol.parse_prose_inventory("Analysis: Ada may be Bea's mother.")
        wrong_direction = protocol.parse_prose_inventory("Bea is the mother of Ada.")
        with self.assertRaises(protocol.ProtocolFormatError):
            protocol.validate_visible_graph(wrong_direction, visible)


if __name__ == "__main__":
    unittest.main()
