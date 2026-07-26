from __future__ import annotations

import threading
import unittest

from _contract import package_module


class BlockingClient:
    def __init__(self, gate: threading.Barrier):
        self.gate = gate

    def request(self):
        self.gate.wait(timeout=2)
        return "ok"


class ConcurrencyContractTests(unittest.TestCase):
    def test_half_open_tracker_at_256_has_strict_linearized_ticks_and_replay_max_highwater(self):
        concurrency = package_module("clutrr_concurrency")
        tracker = concurrency.HalfOpenTickTracker(limit=256)
        gate = threading.Barrier(257)
        client = BlockingClient(gate)
        errors: list[BaseException] = []

        def worker():
            try:
                with tracker.tick():
                    client.request()
            except BaseException as error:  # pragma: no cover - assertion below records it
                errors.append(error)

        threads = [threading.Thread(target=worker) for _ in range(256)]
        for thread in threads:
            thread.start()
        gate.wait(timeout=4)
        for thread in threads:
            thread.join(timeout=2)
        self.assertEqual(errors, [])
        trace = tracker.trace()
        self.assertEqual(tracker.active, 0)
        self.assertEqual(tracker.highwater, 256)
        self.assertEqual(max(event["active"] for event in trace), 256)
        self.assertTrue(all(event["active"] >= 0 for event in trace))
        self.assertEqual(tracker.replay(trace)["highwater"], 256)

    def test_exception_exit_decrements_active_exactly_once(self):
        concurrency = package_module("clutrr_concurrency")
        tracker = concurrency.HalfOpenTickTracker(limit=1)
        with self.assertRaisesRegex(RuntimeError, "boom"):
            with tracker.tick():
                raise RuntimeError("boom")
        self.assertEqual(tracker.active, 0)
        self.assertEqual([event["kind"] for event in tracker.trace()], ["enter", "exit"])
        with tracker.tick():
            pass
        self.assertEqual(tracker.highwater, 1)


if __name__ == "__main__":
    unittest.main()
