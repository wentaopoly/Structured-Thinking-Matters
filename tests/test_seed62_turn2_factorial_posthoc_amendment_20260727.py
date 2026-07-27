#!/usr/bin/env python3
"""Safety tests for the isolated Seed62 post-hoc path correction."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


corrected = load(
    "seed62_posthoc_test_merger",
    "analysis/validate_seed62_turn2_factorial_crosscluster_posthoc_20260727.py",
)
amendment = load(
    "seed62_posthoc_test_finalizer",
    "scripts/finalize_seed62_turn2_factorial_posthoc_amendment_20260727.py",
)


class Seed62PostHocAmendmentTests(unittest.TestCase):
    def real_inputs(self):
        finalizer = amendment.frozen_finalizer
        verified = [
            finalizer._verify_admitted_inputs(shard, finalizer.DEFAULT_EVIDENCE_ROOT)
            for shard in finalizer.SHARDS
        ]
        directories = [
            finalizer.DEFAULT_OUTPUT_ROOT / "extracted_admitted_tars" / item["tar_sha256"]
            for item in verified
        ]
        specs = [
            finalizer._absolute_spec(shard.spec_path, directory, item["raw_terminal"])
            for shard, directory, item in zip(finalizer.SHARDS, directories, verified)
        ]
        return directories, specs

    def real_manifests(self):
        directories, _ = self.real_inputs()
        return [json.loads((directory / "frozen_manifest.json").read_text()) for directory in directories]

    def test_current_real_path_only_mismatch_is_corrected_and_frozen_hash_is_exact(self):
        directories, specs = self.real_inputs()
        result = corrected.merge(
            directories,
            ROOT / "datasets/corr2cause/test.csv",
            ROOT / "analysis/oracle_cpdag_id.json",
            specs,
        )
        self.assertEqual(corrected.verify_frozen_merger(), corrected.FROZEN_MERGER_SHA256)
        self.assertTrue(result["merge_valid"], result["validation_errors"])
        self.assertEqual(result["validation_errors"], [])
        self.assertEqual(
            result["post_hoc_correction"]["original_validation_errors"],
            ["cross_shard_frozen_identity_mismatch"],
        )
        self.assertTrue(result["post_hoc_correction"]["path_only_source_identity_verified"])

    def test_correction_rejects_source_hash_outcome_unknown_and_invariant_drift(self):
        original = self.real_manifests()
        for field in ("plan_sha256", "results_sha256", "validation_sha256"):
            with self.subTest(kind="source_hash", field=field):
                manifests = json.loads(json.dumps(original))
                manifests[1]["source"][field] = "0" * 64
                self.assertFalse(corrected.path_only_frozen_identity_mismatch(manifests))
        for kind, mutate in (
            (
                "outcome_gate",
                lambda value: value[1]["source"].__setitem__(
                    "validation_outcome_evidence", False
                ),
            ),
            (
                "unknown_source_field",
                lambda value: value[1]["source"].__setitem__("unexpected", "drift"),
            ),
            (
                "dataset_identity",
                lambda value: value[1].__setitem__("dataset_sha256", "0" * 64),
            ),
        ):
            with self.subTest(kind=kind):
                manifests = json.loads(json.dumps(original))
                mutate(manifests)
                self.assertFalse(corrected.path_only_frozen_identity_mismatch(manifests))

    def test_amendment_records_are_content_addressed_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            value = {"analysis": corrected.POST_HOC_MARKER, "state": "TEST"}
            digest, path = amendment._record(root, value)
            self.assertEqual(path.name, digest + ".json")
            self.assertEqual(
                path.read_bytes(),
                amendment.frozen_finalizer.evidence.canonical_json_bytes(value),
            )
            path.write_bytes(b"different evidence")
            with self.assertRaises(amendment.frozen_finalizer.evidence.ConflictError):
                amendment._record(root, value)


if __name__ == "__main__":
    unittest.main()
