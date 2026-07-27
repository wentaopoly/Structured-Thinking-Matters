from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))

from amended_analysis import amended_markdown, separating_sets_match


class AmendedAnalysisTests(unittest.TestCase):
    def test_pair_representation_boundary_matches(self) -> None:
        cpdag = SimpleNamespace(
            separating_sets={("A", "B"): frozenset({"C"})}
        )
        premise = SimpleNamespace(
            separating_sets={
                frozenset({"A", "B"}): (frozenset(), frozenset({"C"}))
            }
        )
        self.assertTrue(separating_sets_match(cpdag, premise))

    def test_missing_pair_and_mismatched_set_fail_closed(self) -> None:
        premise = SimpleNamespace(
            separating_sets={frozenset({"A", "B"}): (frozenset(),)}
        )
        for observed in ({}, {("A", "B"): frozenset({"C"})}):
            with self.subTest(observed=observed):
                cpdag = SimpleNamespace(separating_sets=observed)
                self.assertFalse(separating_sets_match(cpdag, premise))

    def test_public_markdown_never_calls_amended_output_confirmatory(self) -> None:
        value = amended_markdown(
            "# ToolChoice confirmatory results\n\n- N: 1162\n"
        ).decode()
        self.assertTrue(value.startswith("# POST-HOC CORRECTED ANALYSIS"))
        self.assertIn("post-hoc corrected analysis", value)
        self.assertNotIn("# ToolChoice confirmatory results", value)


if __name__ == "__main__":
    unittest.main()
