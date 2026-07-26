from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

import unittest

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))

from stepgame_source import (
    LABELS,
    RawExample,
    SourceError,
    build_manifests,
    parse_babi_examples,
    reconstruct_manifest_item,
    select_cells,
)


class SourceTests(unittest.TestCase):
    def test_parses_babi_example_and_stable_cell_selection(self) -> None:
        raw = (
            b"1 Amy is to the left of Bob.\n"
            b"2 Bob is above Carl.\n"
            b"3 What is the relation of the agent Amy to the agent Carl?\tupper-left\t1\n"
        )
        examples = parse_babi_examples(raw, "qa4_test.txt")
        self.assertEqual(examples[0].question_source, "Amy")
        self.assertEqual(examples[0].question_target, "Carl")
        self.assertEqual(examples[0].answer, "upper-left")
        source_hash = hashlib.sha256(raw).hexdigest()
        candidates = tuple(
            RawExample("qa4_test.txt", f"{label}-{index}".encode(), (), "", "A", "B", label)
            for label in LABELS for index in range(11)
        )
        chosen = select_cells(candidates, source_hash, per_cell=10)
        self.assertEqual(len(chosen["upper-left"]), 10)

    def test_rejects_invalid_babi_lines_and_underfilled_cells(self) -> None:
        with self.assertRaisesRegex(SourceError, "编号"):
            parse_babi_examples(b"2 Amy is left of Bob.\n", "bad.txt")
        example = parse_babi_examples(
            b"1 Amy is to the left of Bob.\n2 What is the relation of the agent Amy to the agent Bob?\tleft\t1\n",
            "qa4_test.txt",
        )
        with self.assertRaisesRegex(SourceError, "不足"):
            select_cells(example, "0" * 64, per_cell=1)

    def test_frozen_source_builds_exact_gold_manifests(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            manifest_dir = Path(temporary)
            gate = build_manifests(PACKAGE / "data" / "source", manifest_dir)
            dev = json.loads((manifest_dir / "stepgame_dev.json").read_text(encoding="utf-8"))
            test = json.loads((manifest_dir / "stepgame_test.json").read_text(encoding="utf-8"))
        self.assertTrue(gate["ok"])
        self.assertEqual((len(dev), len(test)), (36, 360))
        self.assertEqual(gate["archive"]["sha256"], "b1cf30213e53e768e2e6cf643245d55e179261093b9564e79d8bb95a2d64d6c8")
        self.assertEqual(gate["solver"]["dev"]["manifest"], "stepgame_dev.json")

    def test_rejects_tampered_archive_loose_source_and_correct_py(self) -> None:
        source = PACKAGE / "data" / "source"
        cases = (
            ("data.zip", "archive"),
            ("qa4_test.txt", "源文件不匹配"),
            ("correct.py", "correct.py"),
            ("README_Fangjun-etal_2024.txt", "README"),
        )
        for filename, error in cases:
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as temporary:
                copied = Path(temporary) / "source"
                shutil.copytree(source, copied)
                target = copied / filename
                target.write_bytes(target.read_bytes() + b"tampered")
                with self.assertRaisesRegex(SourceError, error):
                    build_manifests(copied, Path(temporary) / "manifest")

    def test_reconstructs_manifest_item_with_pinned_template(self) -> None:
        source = PACKAGE / "data" / "source"
        source_file = source / "qa4_test.txt"
        raw_example = parse_babi_examples(source_file.read_bytes(), source_file.name)[0].raw_bytes
        reconstructed = reconstruct_manifest_item(
            raw_example, "test", 4, source_file.name, hashlib.sha256(source_file.read_bytes()).hexdigest(), source / "correct.py",
        )
        self.assertEqual(reconstructed["raw_example"], raw_example.decode("utf-8"))
        self.assertEqual(reconstructed["question"]["text"], "What is the relation of the agent A to the agent O?")
        self.assertEqual(reconstructed["answer"], "above")
        self.assertEqual(reconstructed["story_text"][0]["sentence_id"], 1)
