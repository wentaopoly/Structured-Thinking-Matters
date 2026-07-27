from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))

from toolchoice_no_clobber import NoClobberError, write_new_files
import toolchoice_no_clobber


class NoClobberTests(unittest.TestCase):
    def test_existing_target_is_never_replaced(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "artifact.json"
            target.write_bytes(b"old-evidence")
            with self.assertRaises(NoClobberError):
                write_new_files({target: b"new-result"})
            self.assertEqual(target.read_bytes(), b"old-evidence")

    def test_second_commit_failure_keeps_complete_partial_and_future_runs_fail(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first, second = root / "freeze.json", root / "SHA256SUMS"
            real_link = os.link

            def fail_second(source, target):
                if Path(target) == second:
                    raise FileExistsError("injected second-link race")
                return real_link(source, target)

            with patch("toolchoice_no_clobber.os.link", side_effect=fail_second):
                with self.assertRaises(NoClobberError):
                    write_new_files({first: b"complete-freeze", second: b"sums"})
            self.assertEqual(first.read_bytes(), b"complete-freeze")
            self.assertFalse(second.exists())
            with self.assertRaises(NoClobberError):
                write_new_files({first: b"replacement", second: b"sums"})
            self.assertEqual(first.read_bytes(), b"complete-freeze")

    def test_second_temporary_failure_cleans_first_hidden_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first, second = root / "freeze.json", root / "SHA256SUMS"
            real_temporary = toolchoice_no_clobber._temporary
            calls = 0

            def fail_second(target, content):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError("injected temporary failure")
                return real_temporary(target, content)

            with patch("toolchoice_no_clobber._temporary", side_effect=fail_second):
                with self.assertRaises(NoClobberError):
                    write_new_files({first: b"freeze", second: b"sums"})
            self.assertEqual(tuple(root.glob(".*.new.*")), ())
            self.assertFalse(first.exists())
            self.assertFalse(second.exists())


if __name__ == "__main__":
    unittest.main()
