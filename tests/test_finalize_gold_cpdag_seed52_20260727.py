import io
import importlib.util
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("finalizer", ROOT / "scripts/finalize_gold_cpdag_seed52_20260727.py")
finalizer = importlib.util.module_from_spec(SPEC); assert SPEC.loader; SPEC.loader.exec_module(finalizer)
e = finalizer.evidence


def tar_blob(name="candidate/results.json", body=b"{}"):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w") as archive:
        info = tarfile.TarInfo(name); info.size = len(body); archive.addfile(info, io.BytesIO(body))
    return output.getvalue()


class FinalizerTests(unittest.TestCase):
    def test_safe_extract_rejects_traversal_link_and_special_members(self):
        cases = []
        for name, kind in (("../escape", "file"), ("candidate/link", "symlink"), ("candidate/fifo", "fifo")):
            output = io.BytesIO()
            with tarfile.open(fileobj=output, mode="w") as archive:
                info = tarfile.TarInfo(name)
                if kind == "file": info.size = 0; archive.addfile(info, io.BytesIO())
                elif kind == "symlink": info.type = tarfile.SYMTYPE; info.linkname = "target"; archive.addfile(info)
                else: info.type = tarfile.FIFOTYPE; archive.addfile(info)
            cases.append(output.getvalue())
        with tempfile.TemporaryDirectory() as temp:
            for number, raw in enumerate(cases):
                with self.assertRaises(e.EvidenceError):
                    finalizer._extract_tar_safely(raw, Path(temp) / str(number))

    def test_extract_admitted_tar_is_content_addressed_and_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); raw = tar_blob(); manifest, manifest_root = e.tar_member_manifest(raw); digest = e.sha256_hex(raw)
            (root / "raw_tar").mkdir(); (root / "raw_tar" / (digest + ".tar")).write_bytes(raw)
            admission = {"tar_sha256": digest, "manifest": manifest, "manifest_root_sha256": manifest_root}
            first = finalizer.extract_admitted_tar(root, admission)
            second = finalizer.extract_admitted_tar(root, admission)
            self.assertEqual(first, second)
            self.assertEqual((first / "candidate/results.json").read_bytes(), b"{}")

    def test_frozen_launch_is_selector_compatible(self):
        for role in finalizer.ROLES:
            self.assertEqual(finalizer.selector._validate_launch(finalizer._frozen_launch(role), role)["role"], role)

    def test_candidate_envelope_is_indexed_by_selector_self_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            envelope = {"schema_version": "test", "role": "h100"}
            envelope["envelope_sha256"] = e.canonical_hash(envelope)
            path = finalizer._write_candidate_envelope(root, envelope)
            self.assertEqual(path.name, envelope["envelope_sha256"] + ".json")
            self.assertEqual(path.read_bytes(), e.canonical_json_bytes(envelope))
            tampered = dict(envelope)
            tampered["role"] = "a100"
            with self.assertRaises(e.EvidenceError):
                finalizer._write_candidate_envelope(root, tampered)

    def test_shared_records_are_written_at_evidence_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            value = {"schema_version": "test", "valid": True}
            path, digest = finalizer._write_root_record(root, "validation_reports", value)
            self.assertEqual(path, root / "validation_reports" / (digest + ".json"))
            self.assertEqual(path.read_bytes(), e.canonical_json_bytes(value))

    def test_legacy_audit_rejects_authorization_paths(self):
        original = finalizer.LEGACY_AUTHORIZATION_PATHS
        original_lines = finalizer._legacy_lines
        with tempfile.TemporaryDirectory() as temp:
            forbidden = Path(temp) / "legacy"; forbidden.mkdir()
            finalizer.LEGACY_AUTHORIZATION_PATHS = (forbidden,)
            finalizer._legacy_lines = lambda: []
            try:
                with self.assertRaises(e.EvidenceError): finalizer.fresh_legacy_audit(now_utc="2026-07-27T00:00:00.000000Z")
            finally:
                finalizer.LEGACY_AUTHORIZATION_PATHS = original
                finalizer._legacy_lines = original_lines


if __name__ == "__main__": unittest.main()
