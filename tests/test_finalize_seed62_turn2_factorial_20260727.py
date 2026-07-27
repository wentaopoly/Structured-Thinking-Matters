#!/usr/bin/env python3
"""Focused safety tests for the local Seed62 strict finalizer."""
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
    "seed62_finalizer_test",
    ROOT / "scripts/finalize_seed62_turn2_factorial_20260727.py",
)
finalizer = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
sys.modules[SPEC.name] = finalizer
SPEC.loader.exec_module(finalizer)


def archive_with(members: dict[str, bytes]) -> bytes:
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w") as archive:
        for name, body in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(body)
            archive.addfile(info, io.BytesIO(body))
    return output.getvalue()


class Seed62StrictFinalizerTests(unittest.TestCase):
    def test_wait_is_local_and_requires_all_evidence_for_both_exact_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            old_root, old_shards = finalizer.ROOT, finalizer.SHARDS
            try:
                finalizer.ROOT = root
                shards = []
                for shard in old_shards:
                    spec = root / f"shard{shard.shard_index}.json"
                    spec.write_text(json.dumps({
                        "remote_receipt_capture": (
                            f"captures/shard{shard.shard_index}.json"
                        )
                    }))
                    shards.append(finalizer.Shard(
                        shard.submission_id,
                        shard.shard_index,
                        spec,
                        root / f"contract{shard.shard_index}.json",
                        "0" * 64,
                    ))
                finalizer.SHARDS = tuple(shards)
                missing = finalizer.wait_for_admissions(root, None, None)
            finally:
                finalizer.ROOT, finalizer.SHARDS = old_root, old_shards
        self.assertEqual(
            missing,
            [
                "admissions:raysubmit_Seed62T2FactBLCR0V2",
                "tar_admissions:raysubmit_Seed62T2FactBLCR0V2",
                "remote_receipt_capture:raysubmit_Seed62T2FactBLCR0V2",
                "admissions:raysubmit_Seed62T2FactPetko1V2",
                "tar_admissions:raysubmit_Seed62T2FactPetko1V2",
                "remote_receipt_capture:raysubmit_Seed62T2FactPetko1V2",
            ],
        )

    def test_safe_extract_requires_the_exact_admitted_tree(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw = archive_with({"wrapper/frozen_manifest.json": b"{}", "outside.txt": b"not admitted artifact root"})
            archive = root / "input.tar"
            archive.write_bytes(raw)
            manifest, _ = finalizer.evidence.tar_member_manifest(raw)
            with self.assertRaisesRegex(finalizer.FinalizationError, "outside_artifact_root"):
                finalizer.extract_admitted_tar(archive, manifest, root / "out" / "tree")

    def test_content_addressed_status_records_are_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            value = {"state": "WAITING", "submission_ids": [item.submission_id for item in finalizer.SHARDS]}
            first_hash, first_path = finalizer._record(root, value)
            second_hash, second_path = finalizer._record(root, value)
            self.assertEqual(first_hash, second_hash)
            self.assertEqual(first_path, second_path)
            self.assertEqual(first_path.read_bytes(), finalizer.evidence.canonical_json_bytes(value))

    def test_preterminal_metadata_contract_accepts_frozen_pretty_json(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "contract.json"
            path.write_text('{\n  "accelerator": "H100"\n}\n')
            digest = finalizer._sha256_file(path)
            self.assertEqual(
                finalizer._contract(path, digest),
                {"accelerator": "H100"},
            )
            with self.assertRaisesRegex(
                finalizer.FinalizationError,
                "metadata_contract_hash_mismatch",
            ):
                finalizer._contract(path, "0" * 64)


if __name__ == "__main__":
    unittest.main()
