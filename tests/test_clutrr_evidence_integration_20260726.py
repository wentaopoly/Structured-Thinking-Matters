from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "experiments/rebuttal_20260725/final_evidence_index.json"
PACKAGE = ROOT / "experiments/rebuttal_20260726/gpt_cross_task_cloud_package"
RUN = PACKAGE / "results/full_v2_recovery_c256_campaign_20260726T141000Z_c026058"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ClutrrEvidenceIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.index = json.loads(INDEX.read_text())
        self.entry = self.index["experiments"]["gpt56_clutrr_cross_task"]
        self.statistics = json.loads((RUN / "statistics.json").read_text())
        self.records = json.loads((RUN / "records.json").read_text())

    def test_all_terminal_records_are_unique_and_complete(self) -> None:
        keys = {(r["model"], r["arm"], r["example_id"]) for r in self.records}
        self.assertEqual(len(self.records), 2 * 4 * 320)
        self.assertEqual(len(keys), len(self.records))
        self.assertEqual({r["model"] for r in self.records}, {
            "gpt-5.6-luna",
            "gpt-5.6-terra",
        })
        self.assertEqual({r["arm"] for r in self.records}, {
            "Direct1",
            "Prose2",
            "Structured2",
            "Gold1",
        })

    def test_index_metrics_equal_frozen_statistics(self) -> None:
        self.assertEqual(
            self.entry["status"],
            "COMPLETE_VALIDATED_NEGATIVE_CROSS_TASK_OUTCOME",
        )
        for model in ("gpt-5.6-terra", "gpt-5.6-luna"):
            indexed = self.entry["results"][model]
            frozen = self.statistics["models"][model]
            self.assertEqual(
                indexed["accuracy"],
                {arm: frozen["arms"][arm]["accuracy"] for arm in self.entry["arms"]},
            )
            primary = frozen["paired"]["Structured2_vs_Prose2"]
            self.assertEqual(
                indexed["structured_minus_prose"],
                primary["accuracy_difference"],
            )
            self.assertEqual(
                indexed["paired_bootstrap_95_percentile_ci"],
                [
                    primary["bootstrap_95_percentile_ci"]["lower"],
                    primary["bootstrap_95_percentile_ci"]["upper"],
                ],
            )
            self.assertEqual(
                indexed["mcnemar_exact_two_sided_p"],
                primary["mcnemar_exact_two_sided_p"],
            )

    def test_indexed_artifact_hashes_match_bytes(self) -> None:
        for artifact in self.entry["artifacts"].values():
            path = ROOT / artifact["path"]
            self.assertTrue(path.is_file(), path)
            self.assertEqual(sha256(path), artifact["sha256"], path)
        package_manifest = json.loads((PACKAGE / "SHA256SUMS.json").read_text())
        self.assertEqual(package_manifest["file_count"], 1856)
        self.assertEqual(len(package_manifest["files"]), 1856)


if __name__ == "__main__":
    unittest.main()
