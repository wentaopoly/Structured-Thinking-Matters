from __future__ import annotations

import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "experiments/rebuttal_20260726/terminal_evidence_20260727"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class RevokedLivenessV3Tests(unittest.TestCase):
    def test_revocation_is_exact_and_append_only(self) -> None:
        path = EVIDENCE / "GRAPH_ONLY_LIVENESS_V3_MAPPING_REVOCATION_20260727.md"
        self.assertEqual(
            sha256(path),
            "adc7c97f7dc97493711cf59feee00585e558503f4a6d748ddc6be9aa036afb8b",
        )
        text = path.read_text()
        self.assertIn("No v3 selection\ncertificate may be created", text)
        self.assertIn("same-Ray-head clock premise is false", text)

    def test_revocation_binds_the_frozen_unreleasable_sources(self) -> None:
        self.assertEqual(
            sha256(ROOT / "scripts/graph_only_liveness_v3_20260727.py"),
            "1c1e24a13cd26c350b000348101e2a57146209592e1699a136acec9a91e1f6e1",
        )
        self.assertEqual(
            sha256(ROOT / "scripts/validate_graph_only_liveness_v3_20260727.py"),
            "94f9e693feaf2d457004151d9555b7ca7cf2b1d9df02eda54e8ba6ecfe196c87",
        )


if __name__ == "__main__":
    unittest.main()
