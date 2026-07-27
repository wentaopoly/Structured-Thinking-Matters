from __future__ import annotations

import multiprocessing
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))

from toolchoice_locking import RunLockError, exclusive_run_lock


def _hold_process_lock(path: str, ready, release) -> None:
    with exclusive_run_lock(Path(path)):
        ready.set()
        release.wait(timeout=10)


class LockingTests(unittest.TestCase):
    def test_second_process_fails_closed_while_first_holds_lock(self) -> None:
        context = multiprocessing.get_context("spawn")
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "run.lock"
            ready, release = context.Event(), context.Event()
            process = context.Process(
                target=_hold_process_lock,
                args=(str(path), ready, release),
            )
            process.start()
            try:
                self.assertTrue(ready.wait(timeout=10))
                with self.assertRaisesRegex(RunLockError, "另一进程"):
                    with exclusive_run_lock(path):
                        self.fail("竞争进程不得进入 live 临界区")
            finally:
                release.set()
                process.join(timeout=10)
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=5)
            self.assertEqual(process.exitcode, 0)
            with exclusive_run_lock(path):
                self.assertTrue(path.is_file())


if __name__ == "__main__":
    unittest.main()
