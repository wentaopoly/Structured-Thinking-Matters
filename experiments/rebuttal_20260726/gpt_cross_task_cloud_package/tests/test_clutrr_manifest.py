from __future__ import annotations

import copy
import unittest

from _contract import package_module, raw_row


class ManifestContractTests(unittest.TestCase):
    def test_raw_rows_are_source_bound_and_type_checked(self):
        manifest = package_module("clutrr_manifest")
        row = raw_row()
        item = manifest.parse_raw_row(row, source_sha256="a" * 64, source_row=7)
        self.assertEqual(item["source"], {"row": 7, "sha256": "a" * 64})
        self.assertEqual(item["task"], 4)
        wrong_type = copy.deepcopy(row)
        wrong_type["task"] = "4"
        with self.assertRaises(manifest.ManifestValidationError):
            manifest.parse_raw_row(wrong_type, source_sha256="a" * 64, source_row=7)

    def test_every_selected_edge_has_exactly_one_visible_rendered_sentence_including_task4_disconnected_edge(self):
        manifest = package_module("clutrr_manifest")
        item = manifest.parse_raw_row(raw_row(), source_sha256="b" * 64, source_row=1)
        self.assertEqual(len(item["selected_edges"]), 3)
        self.assertEqual(len(item["visible_sentences"]), 3)
        self.assertEqual(
            manifest.visible_sentence_edge_bijection(item),
            {0: ("Ada", "mother", "Bea"), 1: ("Bea", "mother", "Cia"), 2: ("Dax", "father", "Eli")},
        )
        self.assertIn("Dax is the father of Eli.", item["story"])

    def test_gold_record_contains_no_query_answer_or_hidden_edge(self):
        manifest = package_module("clutrr_manifest")
        item = manifest.parse_raw_row(raw_row(answer="grandmother"), source_sha256="c" * 64, source_row=1)
        gold = manifest.gold_record(item)
        encoded = manifest.canonical(gold)
        self.assertNotIn("grandmother", encoded)
        self.assertNotIn('"query"', encoded)
        self.assertEqual(set(gold), {"example_id", "source", "task", "selected_edges", "visible_sentences", "story"})

    def test_manifest_ids_order_duplicates_hashes_and_source_drift_are_rejected_deterministically(self):
        manifest = package_module("clutrr_manifest")
        rows = [raw_row(), {**raw_row(), "id": "source-0043"}]
        built = manifest.build_manifest(rows, source_sha256="d" * 64)
        self.assertEqual([item["example_id"] for item in built], sorted(item["example_id"] for item in built))
        self.assertEqual(manifest.build_manifest(list(reversed(rows)), source_sha256="d" * 64), built)
        duplicate = [raw_row(), raw_row()]
        with self.assertRaises(manifest.ManifestValidationError):
            manifest.build_manifest(duplicate, source_sha256="d" * 64)
        with self.assertRaises(manifest.ManifestValidationError):
            manifest.validate_manifest(built, source_sha256="e" * 64)
        tampered = copy.deepcopy(built)
        tampered[0]["source"]["sha256"] = "f" * 64
        with self.assertRaises(manifest.ManifestValidationError):
            manifest.validate_manifest(tampered, source_sha256="d" * 64)

    def test_qualification_manifest_has_six_balanced_nonrepeating_call_types_and_pinned_offline_t2_fixtures(self):
        manifest = package_module("clutrr_manifest")
        base = manifest.build_manifest([raw_row(), {**raw_row(), "id": "source-0043"}, {**raw_row(), "id": "source-0044"}], source_sha256="d" * 64)
        qualification = manifest.build_qualification_manifest(base, models=("m1", "m2"))
        call_types = {record["call_type"] for record in qualification}
        self.assertEqual(call_types, {"Direct1", "Gold1", "Prose2_T1", "Prose2_T2", "Structured2_T1", "Structured2_T2"})
        for model in ("m1", "m2"):
            for call_type in call_types:
                assigned = [r for r in qualification if r["model"] == model and r["call_type"] == call_type]
                self.assertEqual(len({r["base_item_id"] for r in assigned}), len(assigned))
        sizes = [sum(r["call_type"] == call_type for r in qualification) for call_type in sorted(call_types)]
        self.assertLessEqual(max(sizes) - min(sizes), 1)
        fixture_hashes = manifest.offline_t2_fixture_hashes(qualification)
        self.assertEqual(set(fixture_hashes), {r["fixture_id"] for r in qualification if r["call_type"].endswith("_T2")})
        self.assertTrue(all(len(value) == 64 for value in fixture_hashes.values()))
        t2 = [record for record in qualification if record["call_type"].endswith("_T2")]
        self.assertTrue(all(isinstance(record["offline_turn1_state"], str) for record in t2))
        self.assertEqual(
            len({record["offline_t2_fixture_sha256"] for record in t2}),
            len(t2),
        )

    def test_official_python_literal_row_maps_edge_direction_and_visible_sentences(self):
        manifest = package_module("clutrr_manifest")
        official = {
            "id": "official-1",
            "story": (
                "[Eli] is the father of [Dax].  "
                "[Bea] is the mother of [Ada].  "
                "[Cia] is [Bea]'s mother. "
            ),
            "query": "('Ada', 'Cia')",
            "text_query": "What is the relation of [Cia] to [Ada]?",
            "target": "grandmother",
            "clean_story": "[Bea] is the mother of [Ada].  [Cia] is [Bea]'s mother. ",
            "task_name": "task_4.5",
            "story_edges": "[(0, 1), (1, 2), (3, 4)]",
            "edge_types": "['mother', 'mother', 'father']",
            "query_edge": "(0, 2)",
            "genders": "Ada:female,Bea:female,Cia:female,Dax:male,Eli:male",
            "node_mapping": "{10: 0, 11: 1, 12: 2, 20: 3, 21: 4}",
        }
        item = manifest.parse_official_csv_row(
            official,
            source_sha256="a" * 64,
            source_row=2,
        )
        self.assertEqual(item["task"], 4)
        self.assertEqual(item["official_source"]["length"], 5)
        self.assertEqual(item["query"], {"subject": "Cia", "object": "Ada"})
        self.assertEqual(item["answer"], "grandmother")
        self.assertEqual(
            item["selected_edges"],
            [
                {"subject": "Bea", "relation": "mother", "object": "Ada"},
                {"subject": "Cia", "relation": "mother", "object": "Bea"},
                {"subject": "Eli", "relation": "father", "object": "Dax"},
            ],
        )
        self.assertEqual(len(item["edge_sentence_bindings"]), 3)
        self.assertTrue(all(binding["sentence"] in item["story"] for binding in item["edge_sentence_bindings"]))


if __name__ == "__main__":
    unittest.main()
