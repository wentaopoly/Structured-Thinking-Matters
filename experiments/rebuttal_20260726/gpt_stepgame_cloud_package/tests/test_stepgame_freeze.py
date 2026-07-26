from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import unittest

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))

from stepgame_freeze import FreezeError, build_freeze, canonical_json_bytes, required_paths, verify_freeze


class FreezeTests(unittest.TestCase):
    def test_builds_canonical_self_contained_freeze(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._write_minimal_package(root)
            output = root / "data" / "manifests" / "stepgame_freeze.json"
            artifact = build_freeze(root, output, "snapshot-2026-07-26", "2026-07-26T00:00:00Z")
            self.assertEqual(output.read_bytes(), canonical_json_bytes(artifact))
            self.assertEqual(artifact["endpoint_snapshot"], "snapshot-2026-07-26")
            self.assertEqual(artifact["models"], ["gpt-5.6-terra", "gpt-5.6-luna"])
            self.assertEqual(artifact["planned_ladder"], [256, 128, 64])
            self.assertIn("stepgame_runner.py", artifact["bindings"])
            self.assertIn("data/source/data.zip", artifact["bindings"])
            self.assertNotIn("data/manifests/stepgame_freeze.json", artifact["bindings"])
            self.assertFalse(any(Path(path).is_absolute() for path in artifact["bindings"]))

    def test_rejects_a_missing_required_binding(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._write_minimal_package(root)
            (root / "PROTOCOL.md").unlink()
            with self.assertRaisesRegex(FreezeError, "PROTOCOL.md"):
                build_freeze(root, root / "freeze.json", "snapshot", "2026-07-26T00:00:00Z")

    def test_verifies_bindings_and_rejects_tampering_or_extra_code(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._write_minimal_package(root)
            artifact_path = root / "data" / "manifests" / "stepgame_freeze.json"
            build_freeze(root, artifact_path, "snapshot", "2026-07-26T00:00:00Z")
            self.assertTrue(verify_freeze(root, artifact_path, "snapshot", ("gpt-5.6-terra", "gpt-5.6-luna"), (256, 128, 64)))
            runner = root / "stepgame_runner.py"
            runner.write_text("TAMPERED = True\n", encoding="utf-8")
            with self.assertRaisesRegex(FreezeError, "SHA-256"):
                verify_freeze(root, artifact_path, "snapshot", ("gpt-5.6-terra", "gpt-5.6-luna"), (256, 128, 64))
            runner.write_text("RUNNER = True\n", encoding="utf-8")
            build_freeze(root, artifact_path, "snapshot", "2026-07-26T00:00:00Z")
            (root / "stepgame_extra.py").write_text("EXTRA = True\n", encoding="utf-8")
            with self.assertRaisesRegex(FreezeError, "binding 集合"):
                verify_freeze(root, artifact_path, "snapshot", ("gpt-5.6-terra", "gpt-5.6-luna"), (256, 128, 64))

    def test_rejects_noncanonical_and_metadata_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._write_minimal_package(root)
            artifact_path = root / "data" / "manifests" / "stepgame_freeze.json"
            build_freeze(root, artifact_path, "snapshot", "2026-07-26T00:00:00Z")
            with self.assertRaisesRegex(FreezeError, "endpoint_snapshot"):
                verify_freeze(root, artifact_path, "other", ("gpt-5.6-terra", "gpt-5.6-luna"), (256, 128, 64))
            with self.assertRaisesRegex(FreezeError, "models"):
                verify_freeze(root, artifact_path, "snapshot", ("gpt-5.6-terra",), (256, 128, 64))
            with self.assertRaisesRegex(FreezeError, "planned_ladder"):
                verify_freeze(root, artifact_path, "snapshot", ("gpt-5.6-terra", "gpt-5.6-luna"), (128, 64))
            artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
            artifact["estimands"]["primary"]["contrast"] = "Direct1 - StructuredLLM"
            artifact_path.write_bytes(canonical_json_bytes(artifact))
            with self.assertRaisesRegex(FreezeError, "estimands"):
                verify_freeze(root, artifact_path, "snapshot", ("gpt-5.6-terra", "gpt-5.6-luna"), (256, 128, 64))
            build_freeze(root, artifact_path, "snapshot", "2026-07-26T00:00:00Z")
            artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
            artifact["thresholds"]["cross_model"]["mcnemar_p_lt"] = 0.99
            artifact_path.write_bytes(canonical_json_bytes(artifact))
            with self.assertRaisesRegex(FreezeError, "thresholds"):
                verify_freeze(root, artifact_path, "snapshot", ("gpt-5.6-terra", "gpt-5.6-luna"), (256, 128, 64))
            build_freeze(root, artifact_path, "snapshot", "2026-07-26T00:00:00Z")
            artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
            artifact["frozen_at"] = "not-a-time"
            artifact_path.write_bytes(canonical_json_bytes(artifact))
            with self.assertRaisesRegex(FreezeError, "frozen_at"):
                verify_freeze(root, artifact_path, "snapshot", ("gpt-5.6-terra", "gpt-5.6-luna"), (256, 128, 64))
            build_freeze(root, artifact_path, "snapshot", "2026-07-26T00:00:00Z")
            artifact_path.write_text(json.dumps(json.loads(artifact_path.read_text(encoding="utf-8")), indent=2), encoding="utf-8")
            with self.assertRaisesRegex(FreezeError, "canonical"):
                verify_freeze(root, artifact_path, "snapshot", ("gpt-5.6-terra", "gpt-5.6-luna"), (256, 128, 64))

    def test_rejects_invalid_build_timestamp(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._write_minimal_package(root)
            with self.assertRaisesRegex(FreezeError, "frozen_at"):
                build_freeze(root, root / "freeze.json", "snapshot", "2026-07-26")

    def _write_minimal_package(self, root: Path) -> None:
        for relative in required_paths(root):
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(relative + "\n", encoding="utf-8")
        (root / "stepgame_runner.py").write_text("RUNNER = True\n", encoding="utf-8")
        test = root / "tests" / "test_stepgame_runner.py"
        test.parent.mkdir(parents=True, exist_ok=True)
        test.write_text("RUNNER = True\n", encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
