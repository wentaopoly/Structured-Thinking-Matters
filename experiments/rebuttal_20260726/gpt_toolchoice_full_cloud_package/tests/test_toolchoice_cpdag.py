import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from toolchoice_cpdag import PremiseContract, Query, canonical_graph, evaluate_query, validate_cpdag


def graph(*, skeleton, non_adjacent, v_structures=(), directed=(), undirected=()):
    return {"variables": ["A", "B", "C"], "skeleton": list(skeleton),
            "non_adjacent": list(non_adjacent), "v_structures": list(v_structures),
            "directed": list(directed), "undirected": list(undirected)}


class CpdagTests(unittest.TestCase):
    def test_completed_cpdag_accepts_collider_and_query_oracle(self):
        result = validate_cpdag(graph(skeleton=("A-B", "B-C"), non_adjacent=("A-C|",),
                                      v_structures=("A->B<-C",), directed=("A->B", "C->B")))
        self.assertTrue(result.ok, result.message)
        self.assertEqual(canonical_graph(result.value), canonical_graph(result.value))
        self.assertTrue(evaluate_query(result.value, Query("direct_edge", "A", "B")).value)
        self.assertFalse(evaluate_query(result.value, Query("directed_path", "B", "A")).value)

    def test_completed_cpdag_rejects_reversible_edge_as_directed(self):
        result = validate_cpdag(graph(skeleton=("A-B",), non_adjacent=("A-C|", "B-C|"),
                                      directed=("A->B",)))
        self.assertFalse(result.ok)
        self.assertIn("completed_cpdag", result.code)

    def test_partition_and_premise_contract_fail_closed(self):
        incomplete = graph(skeleton=("A-B",), non_adjacent=("A-C|",), undirected=("A-B",))
        self.assertFalse(validate_cpdag(incomplete).ok)
        valid = graph(skeleton=("A-B",), non_adjacent=("A-C|", "B-C|"), undirected=("A-B",))
        contract = PremiseContract(required_absent=(frozenset(("A", "C")),),
                                  required_present=(frozenset(("A", "B")),))
        self.assertTrue(validate_cpdag(valid, contract).ok)
        bad = PremiseContract(required_absent=(frozenset(("A", "B")),), required_present=())
        self.assertFalse(validate_cpdag(valid, bad).ok)

    def test_adversarial_colliders_and_invalid_query_are_rejected(self):
        invalid = graph(skeleton=("A-B", "B-C"), non_adjacent=("A-C|",),
                        v_structures=("A<-B->C",), directed=("A->B", "C->B"))
        self.assertFalse(validate_cpdag(invalid).ok)
        valid = validate_cpdag(graph(skeleton=("A-B",), non_adjacent=("A-C|", "B-C|"), undirected=("A-B",)))
        self.assertFalse(evaluate_query(valid.value, Query("unknown", "A", "B")).ok)

    def test_unshielded_triples_require_exact_collider_declaration(self):
        missing = graph(skeleton=("A-B", "B-C"), non_adjacent=("A-C|",),
                        undirected=("A-B", "B-C"))
        result = validate_cpdag(missing)
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "v_structures")
        no_collider = graph(skeleton=("A-B", "B-C"), non_adjacent=("A-C|B",),
                            undirected=("A-B", "B-C"))
        self.assertTrue(validate_cpdag(no_collider).ok)

    def test_triangle_has_no_unshielded_triple(self):
        result = validate_cpdag(graph(skeleton=("A-B", "A-C", "B-C"), non_adjacent=(),
                                      undirected=("A-B", "A-C", "B-C")))
        self.assertTrue(result.ok, result.message)


if __name__ == "__main__":
    unittest.main()
