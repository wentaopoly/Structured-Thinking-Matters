from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from _contract import package_module


class CommonContractTests(unittest.TestCase):
    def test_canonical_and_hash_are_order_independent_and_unicode_stable(self):
        common = package_module("clutrr_common")
        left = {"z": [3, 2], "人": {"b": 1, "a": 2}}
        right = {"人": {"a": 2, "b": 1}, "z": [3, 2]}
        self.assertEqual(common.canonical(left), '{"z":[3,2],"人":{"a":2,"b":1}}')
        self.assertEqual(common.canonical(left), common.canonical(right))
        self.assertEqual(common.canonical_sha256(left), common.canonical_sha256(right))

    def test_durable_json_fsyncs_file_then_replaces_then_fsyncs_parent_directory(self):
        common = package_module("clutrr_common")
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "nested" / "state.json"
            events: list[str] = []
            real_replace = os.replace
            real_fsync = os.fsync

            def record_replace(source, destination):
                events.append("replace")
                return real_replace(source, destination)

            def record_fsync(fd):
                events.append("fsync")
                return real_fsync(fd)

            with patch("clutrr_common.os.replace", side_effect=record_replace), patch(
                "clutrr_common.os.fsync", side_effect=record_fsync
            ):
                common.durable_json(target, {"status": "success", "answer": "aunt"})
            self.assertEqual(json.loads(target.read_text()), {"answer": "aunt", "status": "success"})
            self.assertGreaterEqual(events.count("fsync"), 2)
            self.assertLess(events.index("fsync"), events.index("replace"))
            self.assertEqual(events[-1], "fsync", "parent directory must be fsynced after replace")

    def test_replace_then_directory_fsync_fault_requires_stabilization_barrier(self):
        common = package_module("clutrr_common")
        with tempfile.TemporaryDirectory() as directory:
            run_root = Path(directory)
            target = run_root / "state.json"
            calls = 0
            real_fsync = os.fsync

            def fail_only_directory_fsync(fd):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError("simulated power-loss window")
                return real_fsync(fd)

            with patch("clutrr_common.os.fsync", side_effect=fail_only_directory_fsync):
                with self.assertRaises(common.DurabilityUncertainError):
                    common.durable_json(target, {"status": "success"})
            self.assertTrue(target.exists(), "rename happened, so recovery must be conservative")
            recovered = common.stabilize_run_tree(run_root)
            self.assertFalse(recovered["stable"])
            self.assertIn(str(target), recovered["requires_replay"])

    def test_stabilizer_never_promotes_orphan_temp_or_follows_symlink(self):
        common = package_module("clutrr_common")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "run"
            root.mkdir()
            (root / "sample.json.orphan.tmp").write_text('{"status":"success"}')
            outside = Path(directory) / "outside.json"
            outside.write_text('{"status":"success"}')
            (root / "linked.json").symlink_to(outside)
            result = common.stabilize_run_tree(root)
            self.assertNotIn("sample.json", {path.name for path in root.glob("*.json")})
            self.assertFalse(result["stable"])
            self.assertIn(str(root / "linked.json"), result["rejected_symlinks"])
            self.assertEqual(outside.read_text(), '{"status":"success"}')

    def test_error_classes_are_exhaustive_and_mutually_exclusive(self):
        common = package_module("clutrr_common")
        cases = {
            RuntimeError("authentication failed"): common.ErrorClass.GLOBAL_HARD_STOP,
            ValueError("invalid tool arguments"): common.ErrorClass.ITEM_PROTOCOL_INCORRECT,
            TimeoutError("temporary timeout"): common.ErrorClass.FALLBACK_ELIGIBLE,
        }
        for error, expected in cases.items():
            got = common.classify_error(error)
            self.assertEqual(got, expected)
            self.assertEqual(sum(got is member for member in common.ErrorClass), 1)

    def test_only_complete_qualification_history_256_128_64_is_allowed(self):
        common = package_module("clutrr_common")
        self.assertEqual(common.validate_concurrency_history([256, 128, 64]), (256, 128, 64))
        for history in ([256], [256, 64], [128, 64], [256, 128, 64, 32], [256, 128, 64, 64]):
            with self.assertRaises(ValueError, msg=str(history)):
                common.validate_concurrency_history(history)
        with self.assertRaises(ValueError):
            common.next_concurrency_for_error([256], common.ErrorClass.FALLBACK_ELIGIBLE)
        with self.assertRaises(ValueError):
            common.next_concurrency_for_error([256], "unknown")


if __name__ == "__main__":
    unittest.main()
