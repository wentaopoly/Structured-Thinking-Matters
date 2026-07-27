"""Focused tests for the exact Seed62 final-receipt capture."""
from __future__ import annotations

import importlib.util
import io
import json
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "seed62_receipt_capture_test",
    ROOT / "scripts/capture_seed62_s3_final_receipt_20260727.py",
)
capture = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
sys.modules[SPEC.name] = capture
SPEC.loader.exec_module(capture)


def admitted_tar(receipt: bytes) -> bytes:
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w") as archive:
        info = tarfile.TarInfo("candidate/s3_receipts/final.json")
        info.size = len(receipt)
        archive.addfile(info, io.BytesIO(receipt))
    return output.getvalue()


class Seed62ReceiptCaptureTests(unittest.TestCase):
    def test_wait_requires_both_exact_admissions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(capture.ReceiptCaptureError, "absent"):
                capture.wait_for_admissions(
                    Path(temporary),
                    "raysubmit_Seed62T2FactBLCR0V2",
                    wait_seconds=None,
                    timeout_seconds=None,
                )

    def test_admitted_receipt_is_exact_and_unique(self) -> None:
        submission = "raysubmit_Seed62T2FactBLCR0V2"
        uri = "s3://bucket/campaign"
        receipt = capture.evidence.canonical_json_bytes(
            {"stage": "final", "status": "SUCCESS", "s3_uri": uri}
        )
        raw_tar = admitted_tar(receipt)
        tar_hash = capture.evidence.sha256_hex(raw_tar)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            name = capture.evidence.sha256_hex(submission.encode()) + ".json"
            for directory in ("admissions", "tar_admissions", "raw_tar"):
                (root / directory).mkdir()
            (root / "admissions" / name).write_bytes(
                capture.evidence.canonical_json_bytes(
                    {
                        "submission_id": submission,
                        "mapping_sha256": "a" * 64,
                        "capture_sha256": "b" * 64,
                    }
                )
            )
            manifest, manifest_root = capture.evidence.tar_member_manifest(raw_tar)
            (root / "tar_admissions" / name).write_bytes(
                capture.evidence.canonical_json_bytes(
                    {
                        "submission_id": submission,
                        "mapping_sha256": "a" * 64,
                        "terminal_capture_sha256": "b" * 64,
                        "tar_sha256": tar_hash,
                        "manifest": manifest,
                        "manifest_root_sha256": manifest_root,
                    }
                )
            )
            (root / "raw_tar" / (tar_hash + ".tar")).write_bytes(raw_tar)
            body, _, _ = capture._load_admitted_receipt(root, submission, uri)
            self.assertEqual(body, receipt)

    def test_existing_output_must_bind_exact_object_and_hash(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "capture.json"
            uri = "s3://bucket/campaign"
            value = {
                "transport": "s3_get",
                "s3_uri": uri,
                "object_uri": uri + "/s3_receipts/final.json",
                "downloaded_receipt_sha256": "c" * 64,
                "outcome_evidence": False,
            }
            output.write_text(json.dumps(value))
            self.assertEqual(
                capture._existing_output(output, uri, "c" * 64)["transport"],
                "s3_get",
            )
            with self.assertRaises(capture.ReceiptCaptureError):
                capture._existing_output(output, uri, "d" * 64)


if __name__ == "__main__":
    unittest.main()
