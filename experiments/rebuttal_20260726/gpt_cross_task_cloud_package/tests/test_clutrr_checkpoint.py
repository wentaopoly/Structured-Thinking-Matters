from __future__ import annotations

import unittest

from _contract import package_module


class CheckpointContractTests(unittest.TestCase):
    def test_request_started_without_terminal_is_marked_unknown_then_retried(self):
        checkpoint = package_module("clutrr_checkpoint")
        state = checkpoint.new_state("item-1")
        state = checkpoint.request_started(state, turn=1, attempt=1, request_id="req-a")
        recovered = checkpoint.recover_unknown_requests(state)
        self.assertEqual(recovered["turns"]["1"]["attempts"][0]["status"], "unknown")
        self.assertTrue(checkpoint.may_send(recovered, turn=1))
        retry = checkpoint.request_started(recovered, turn=1, attempt=2, request_id="req-b")
        self.assertEqual(retry["turns"]["1"]["attempts"][-1]["attempt"], 2)

    def test_durable_success_is_never_resent_even_after_restart(self):
        checkpoint = package_module("clutrr_checkpoint")
        state = checkpoint.new_state("item-1")
        state = checkpoint.request_started(state, turn=1, attempt=1, request_id="req-a")
        state = checkpoint.terminal_response(state, turn=1, attempt=1, response={"answer": "aunt"})
        restarted = checkpoint.recover_unknown_requests(state)
        self.assertFalse(checkpoint.may_send(restarted, turn=1))
        with self.assertRaises(checkpoint.DurableSuccessExistsError):
            checkpoint.request_started(restarted, turn=1, attempt=2, request_id="req-b")

    def test_attempt_exhaustion_becomes_terminal_incorrect_not_a_silent_retry(self):
        checkpoint = package_module("clutrr_checkpoint")
        state = checkpoint.new_state("item-1", max_attempts=2)
        for attempt in (1, 2):
            state = checkpoint.request_started(state, turn=1, attempt=attempt, request_id=f"req-{attempt}")
            state = checkpoint.terminal_failure(state, turn=1, attempt=attempt, error_class="fallback_eligible")
        self.assertEqual(state["status"], "attempts_exhausted")
        self.assertFalse(checkpoint.may_send(state, turn=1))
        self.assertEqual(checkpoint.item_outcome(state), "incorrect")


if __name__ == "__main__":
    unittest.main()
