import datetime as dt
import importlib.util
import io
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("selector", ROOT / "scripts/collect_gold_cpdag_seed52_race_20260727.py")
selector = importlib.util.module_from_spec(SPEC); assert SPEC.loader; SPEC.loader.exec_module(selector)
e = selector.evidence


def mapping():
    return {"schema_version": e.CONTROL_MAPPING_SCHEMA_VERSION, "logical_cluster": "uat",
            "kubeconfig_sha256": "a" * 64, "k8s_context": "ctx", "k8s_namespace": "ns",
            "head_target": {"kind": "Pod", "name": "head", "uid": "uid"},
            "ray": {"version": "2", "git_commit": "g", "session_start_ms": 1779999000000},
            "remote_dashboard_port": 8265, "local_dashboard_port": 18265, "port_forward_pid": 7,
            "process_start_identity": "p:7", "socket_identity": "s:7", "invocation_sha256": "b" * 64,
            "observed_utc": "2026-05-28T00:00:00.000000Z"}


def tar_blob(entries):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as archive:
        for name, body in entries.items():
            info = tarfile.TarInfo(name); info.size = len(body); archive.addfile(info, io.BytesIO(body))
    return out.getvalue()


class SelectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name); self.map = mapping(); self.count = 0
        self.now = dt.datetime(2026, 7, 27, tzinfo=dt.timezone.utc)

    def tearDown(self): self.tmp.cleanup()

    def launch(self, role):
        c = selector._candidate(role)
        launch_path, launch_sha = selector.FROZEN_LAUNCHES[role]
        runner_path, runner_sha = selector.FROZEN_RUNNERS[role]
        value = {"schema_version": "gold-seed52-launch/v1", "role": role, "campaign": c["campaign"],
                 "hardware": c["hardware"], "tensor_parallel_size": 1, "submission_id": c["submission_id"],
                 "model_revision": selector.MODEL_REVISION, "source_launch_path": launch_path,
                 "source_launch_sha256": launch_sha, "runner_path": runner_path,
                 "runner_sha256": runner_sha}
        value["frozen_launch_sha256"] = e.canonical_hash(value); return value

    def candidate(self, role, end, *, mutate=None, metadata_mutate=None):
        c = selector._candidate(role); meta = selector._selected_terminal_metadata(role)
        if metadata_mutate:
            metadata_mutate(meta)
        raw = {"status": "SUCCEEDED", "driver_exit_code": 0, "start_time": end - 1,
               "end_time": end, "submission_id": c["submission_id"], "metadata": meta}
        admission = e.capture_terminal(self.root, self.map, c["submission_id"], "local/job",
            {"local/job"}, meta, lambda *x: self.map,
            lambda _: (200, {"content-type": "application/json"}, e.canonical_json_bytes(raw)), now=self.now)
        entries = {"runner_exit.json": b"{}", "results.json": b"{}"}
        data = tar_blob(entries); source = {"kind": "kubectl", "pod_uid": role, "immutable_path": "/frozen", "command_identity": "tar-v1"}
        e.admit_tar(self.root, e.canonical_hash(self.map), c["submission_id"], admission["capture_sha256"], source, data,
                    lambda submission, terminal, received, manifest: submission == c["submission_id"] and received == source)
        self.count += 1; artifact = self.root / (role + "-artifact-" + str(self.count)); artifact.mkdir()
        for name, body in entries.items(): (artifact / name).write_bytes(body)
        _, art_hash = selector._safe_artifact_manifest(artifact)
        report = {"schema_version": "gold-common-validation/v1", "role": role,
                  "validator_sha256": selector._hash_file(ROOT / "analysis/validate_gold_cpdag_decomposition_20260726.py"),
                  "artifact_root_sha256": art_hash, "validation_errors": [], "provenance_sha256": "e" * 64}
        launch = self.launch(role)
        if mutate: mutate(launch, report, artifact)
        return selector.build_candidate_envelope(evidence_root=self.root, role=role, frozen_mapping=self.map,
            frozen_launch=launch, artifact_dir=artifact, validation_report=report)

    def audit(self, *, stale=False, legacy=False):
        return {"schema_version": "legacy-h100-neutralization-invocation-audit/v1",
                "audited_utc": "2026-07-27T00:00:00.000000Z" if not stale else "2026-07-26T00:00:00.000000Z",
                "legacy_watcher_source_sha256": selector.LEGACY_WATCHER_SHA256 if legacy else "f" * 64,
                "legacy_certificate_source_sha256": "1" * 64, "watcher_processes": [], "scheduler_entries": [],
                "legacy_status_paths": ["collected/live_h100_race_collection_status.json"], "status_paths_sha256": "2" * 64}

    def pair(self, a_end=1779999999000, h_end=1780000000000):
        return {"a100": self.candidate("a100", a_end), "h100": self.candidate("h100", h_end)}

    def with_end(self, envelope, end):
        value = dict(envelope); value["end_time_ms"] = end; value.pop("envelope_sha256")
        value["envelope_sha256"] = e.canonical_hash(value); return value

    def test_order_and_submission_id_tie_break(self):
        pair = self.pair(); self.assertEqual(selector.select_winner(pair)["role"], "a100")
        pair = self.pair(); pair["h100"] = self.with_end(pair["h100"], pair["a100"]["end_time_ms"])
        self.assertEqual(selector.select_winner(pair)["submission_id"], selector.A100["submission_id"])

    def test_pending_or_invalid_counterpart_has_no_winner(self):
        pair = self.pair(); self.assertIsNone(selector.select_winner({"a100": pair["a100"]}))
        pair["h100"] = dict(pair["h100"]); pair["h100"]["valid"] = False
        self.assertIsNone(selector.select_winner(pair))
        pair = self.pair(); pair["h100"] = dict(pair["h100"]); pair["h100"]["mapping_sha256"] = "0" * 64
        self.assertIsNone(selector.select_winner(pair))

    def test_terminal_bool_negative_overflow_and_mapping_rejected(self):
        for value in (True, -1, e.MAX_EPOCH_MS + 1):
            raw = {"status": "SUCCEEDED", "driver_exit_code": 0, "start_time": value,
                   "end_time": 1780000000000, "submission_id": "x", "metadata": {}}
            with self.assertRaises(e.EvidenceError): e.projected_terminal(raw, "x", {})
        launch = self.launch("a100"); launch["hardware"] = "H100"
        with self.assertRaises(e.EvidenceError): selector._validate_launch(launch, "a100")

    def test_role_specific_terminal_metadata_is_strict(self):
        # The pre-existing A100 job legitimately has neither race_id nor TP in
        # Ray metadata, while H100 must bind both plus its A100 source.
        self.candidate("a100", 1779999999000)
        self.assertNotIn("race_id", selector._selected_terminal_metadata("a100"))
        self.assertNotIn("tensor_parallel_size", selector._selected_terminal_metadata("a100"))
        self.assertEqual(selector._selected_terminal_metadata("h100")["race_id"], selector.RACE_ID)
        for role, mutation in (
            ("a100", lambda value: value.__setitem__("campaign", selector.H100["campaign"])),
            ("a100", lambda value: value.pop("sample_policy")),
            ("h100", lambda value: value.__setitem__("source_submission_id", selector.H100["submission_id"])),
            ("h100", lambda value: value.pop("race_id")),
        ):
            with self.assertRaises(e.EvidenceError):
                self.candidate(role, 1780000000000, metadata_mutate=mutation)

    def test_launch_validator_and_artifact_mutations_rejected(self):
        with self.assertRaises(e.EvidenceError): self.candidate("a100", 1779999999000, mutate=lambda l, r, a: l.update(runner_sha256="0" * 64))
        with self.assertRaises(e.EvidenceError): self.candidate("h100", 1780000000000, mutate=lambda l, r, a: r.update(validation_errors=["x"]))
        def add_file(l, r, a): (a / "unexpected").write_text("x")
        with self.assertRaises(e.EvidenceError): self.candidate("a100", 1779999999000, mutate=add_file)

    def test_fresh_audit_required_and_pointer_is_immutable(self):
        pair = self.pair()
        # stale/legacy audits raise before a pointer can be written
        with self.assertRaises(e.EvidenceError): selector.publish_winner(evidence_root=self.root, candidates=pair, legacy_invocation_audit=self.audit(stale=True), now_utc="2026-07-27T00:00:01.000000Z")
        with self.assertRaises(e.EvidenceError): selector.publish_winner(evidence_root=self.root, candidates=pair, legacy_invocation_audit=self.audit(legacy=True), now_utc="2026-07-27T00:00:01.000000Z")
        old_certificate = self.audit(); old_certificate["legacy_certificate_source_sha256"] = selector.LEGACY_AUTHORIZE_SHA256
        with self.assertRaises(e.EvidenceError): selector.publish_winner(evidence_root=self.root, candidates=pair, legacy_invocation_audit=old_certificate, now_utc="2026-07-27T00:00:01.000000Z")
        out = selector.publish_winner(evidence_root=self.root, candidates=pair, legacy_invocation_audit=self.audit(), now_utc="2026-07-27T00:00:01.000000Z")
        self.assertFalse(out["automatic_loser_stop"])
        again = selector.publish_winner(evidence_root=self.root, candidates=pair, legacy_invocation_audit=self.audit(), now_utc="2026-07-27T00:00:01.000000Z")
        self.assertEqual(out, again)
        changed = dict(pair); changed["a100"] = self.with_end(pair["a100"], 1779999998000)
        with self.assertRaises(e.ConflictError): selector.publish_winner(evidence_root=self.root, candidates=changed, legacy_invocation_audit=self.audit(), now_utc="2026-07-27T00:00:01.000000Z")


if __name__ == "__main__": unittest.main()
