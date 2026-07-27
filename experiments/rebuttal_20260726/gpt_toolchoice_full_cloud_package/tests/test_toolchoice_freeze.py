from __future__ import annotations

import json
import hashlib
import tempfile
import unittest
from pathlib import Path
import sys

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))
from toolchoice_freeze import (
    DEPENDENCY_LOCK_SHA256,
    FreezeError,
    PROTOCOL_VERSION,
    build_freeze,
    canonical_json_bytes,
    validate_calibration_items,
    verify_freeze,
)


class FreezeTests(unittest.TestCase):
    def test_freeze_and_sums_are_strictly_no_clobber(self) -> None:
        for existing in ("freeze", "sums", "both"):
            with self.subTest(existing=existing), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                artifact, sums = root / "freeze.json", root / "SHA256SUMS"
                if existing in {"freeze", "both"}:
                    artifact.write_bytes(b"old-freeze")
                if existing in {"sums", "both"}:
                    sums.write_bytes(b"old-sums")
                before = {
                    path: path.read_bytes() if path.exists() else None
                    for path in (artifact, sums)
                }
                with self.assertRaises(FreezeError):
                    build_freeze(
                        PACKAGE,
                        artifact,
                        "no-clobber",
                        "2026-07-27T00:00:00Z",
                    )
                after = {
                    path: path.read_bytes() if path.exists() else None
                    for path in (artifact, sums)
                }
                self.assertEqual(after, before)

    def test_complete_dependency_lock_is_frozen_and_digest_bound(self) -> None:
        lock = PACKAGE / "requirements-live-lock.txt"
        with tempfile.TemporaryDirectory() as temporary:
            freeze = Path(temporary) / "freeze.json"
            bindings = build_freeze(
                PACKAGE, freeze, "lock-check", "2026-07-27T00:00:00Z"
            )["bindings"]
        self.assertIn("requirements-live-lock.txt", bindings)
        self.assertEqual(hashlib.sha256(lock.read_bytes()).hexdigest(), DEPENDENCY_LOCK_SHA256)

    def test_package_dataset_and_calibration_can_be_frozen_and_verified(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            artifact = Path(temporary) / "freeze.json"
            built = build_freeze(PACKAGE, artifact, "snapshot-a", "2026-07-27T00:00:00Z")
            self.assertEqual(len(built["ids"]), 1162)
            schedule = verify_freeze(PACKAGE, artifact, "snapshot-a")["schedule"]
            self.assertEqual(schedule["real_http_in_flight"], 64)
            self.assertEqual(schedule["pair_slots"], 32)
            self.assertEqual(schedule["max_unknown_total"], 8)
            self.assertEqual(schedule["max_unknown_consecutive"], 3)
            self.assertEqual(
                PROTOCOL_VERSION, "toolchoice-full-64-local-unknown-v1"
            )
            value = json.loads(artifact.read_text())
            value["ids"][0] = "foreign"
            artifact.write_text(json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n")
            with self.assertRaises(FreezeError):
                verify_freeze(PACKAGE, artifact, "snapshot-a")

    def test_calibration_rejects_placeholder_output_duplicate_id_and_bad_graph(self) -> None:
        rows = json.loads((PACKAGE / "manifests/qualification_64.json").read_text())
        rows[1]["id"] = rows[0]["id"]
        with self.assertRaises(FreezeError):
            validate_calibration_items(rows, ())
        rows = json.loads((PACKAGE / "manifests/qualification_64.json").read_text())
        rows[0]["qualification_predecessor"]["function_call_output"]["output"] = "placeholder"
        with self.assertRaises(FreezeError):
            validate_calibration_items(rows, ())
        rows = json.loads((PACKAGE / "manifests/qualification_64.json").read_text())
        rows[0]["qualification_predecessor"]["function_call"]["arguments"] = "{}"
        with self.assertRaises(FreezeError):
            validate_calibration_items(rows, ())

    def test_freeze_rejects_invalid_configuration_and_artifact_drift(self) -> None:
        with self.assertRaises(FreezeError):
            canonical_json_bytes(float("nan"))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            artifact = root / "freeze.json"
            with self.assertRaises(FreezeError):
                build_freeze(PACKAGE, artifact, "", "2026-07-27T00:00:00Z")
            with self.assertRaises(FreezeError):
                build_freeze(PACKAGE, artifact, "s", "not-time")
            build_freeze(PACKAGE, artifact, "s", "2026-07-27T00:00:00Z")
            with self.assertRaises(FreezeError):
                verify_freeze(PACKAGE, artifact, "other")
            value = json.loads(artifact.read_text())
            value["schedule"]["pair_slots"] = 1
            artifact.write_bytes(canonical_json_bytes(value))
            with self.assertRaises(FreezeError):
                verify_freeze(PACKAGE, artifact, "s")
            artifact.write_text("{}\n", encoding="utf-8")
            with self.assertRaises(FreezeError):
                verify_freeze(PACKAGE, artifact, "s")

    def test_calibration_rejects_bad_question_call_and_overlap(self) -> None:
        original = json.loads((PACKAGE / "manifests/qualification_64.json").read_text())
        mutations = []
        bad_question = json.loads(json.dumps(original))
        bad_question[0]["question"] = "missing marker"
        mutations.append(bad_question)
        bad_call = json.loads(json.dumps(original))
        bad_call[0]["qualification_predecessor"]["function_call"]["status"] = "incomplete"
        mutations.append(bad_call)
        overlap = json.loads(json.dumps(original))
        overlap[0]["id"] = "confirmatory"
        for rows, confirmatory in (
            (bad_question, ()),
            (bad_call, ()),
            (overlap, ("confirmatory",)),
        ):
            with self.assertRaises(FreezeError):
                validate_calibration_items(rows, confirmatory)
