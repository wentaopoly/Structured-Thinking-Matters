from __future__ import annotations

import sys
from pathlib import Path

import unittest

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))

from stepgame_solver import Edge, GraphError, solve_edges


class SolverTests(unittest.TestCase):
    def test_solves_inverse_and_multihop_paths(self) -> None:
        edges = (Edge("a", "b", "left", 1), Edge("b", "c", "above", 2))
        self.assertEqual(solve_edges(edges, "a", "c"), "upper-left")
        self.assertEqual(solve_edges(edges, "c", "a"), "lower-right")

    def test_detects_contradictory_and_disconnected_graphs(self) -> None:
        contradictory = (Edge("a", "b", "left", 1), Edge("a", "b", "right", 2))
        with self.assertRaisesRegex(GraphError, "矛盾"):
            solve_edges(contradictory, "a", "b")
        with self.assertRaisesRegex(GraphError, "断开"):
            solve_edges((Edge("a", "b", "left", 1),), "a", "z")

    def test_reduces_cancelled_path_to_overlap(self) -> None:
        edges = (Edge("a", "b", "left", 1), Edge("b", "c", "right", 2))
        self.assertEqual(solve_edges(edges, "a", "c"), "overlap")
