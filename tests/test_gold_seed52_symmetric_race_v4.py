import importlib.util
import io
import json
import tempfile
import tarfile
import threading
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from email.message import Message
from unittest.mock import patch
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("v4", ROOT / "scripts/gold_seed52_symmetric_race_v4.py")
v4 = importlib.util.module_from_spec(SPEC); assert SPEC.loader; SPEC.loader.exec_module(v4)
FINAL_SPEC = importlib.util.spec_from_file_location("gold_finalizer_v4", ROOT / "scripts/finalize_gold_cpdag_seed52_20260727.py")
gold_finalizer = importlib.util.module_from_spec(FINAL_SPEC); assert FINAL_SPEC.loader; FINAL_SPEC.loader.exec_module(gold_finalizer)


def exact_observation(role, state="SUCCEEDED", end=1780000000000, nonce="a" * 16):
    raw = {"submission_id": v4._contract(role)["submission_id"], "status": state,
           "metadata": v4._metadata(role), "start_time": 1779900000000,
           "end_time": end if state != "RUNNING" else None,
           "driver_exit_code": 0 if state != "RUNNING" else None}
    body = v4.core.canonical_json_bytes(raw).decode()
    return {"schema_version": "gold-seed52-exact-observation/v2", "submission_id": raw["submission_id"],
            "mapping_sha256": v4.MAPPING_SHA256, "request_started_utc": "2026-07-27T08:00:00.000000Z",
            "request_finished_utc": "2026-07-27T08:00:00.000000Z", "server_date_utc": "2026-07-27T08:00:00.000000Z",
            "nonce": nonce, "no_cache_headers": {"Cache-Control": "no-cache", "Pragma": "no-cache"},
            "state": state, "raw_sha256": v4._hash_bytes(body.encode()), "raw_bytes_utf8": body}


class GuardedTransport(v4.FrozenRayTransport):
    """Offline double that preserves the production mapping guard contract."""
    def __init__(self, root, callback, observer=None):
        mapping = v4._load_frozen_mapping(root)
        super().__init__("http://127.0.0.1:" + str(mapping["local_dashboard_port"]), evidence_root=root,
                         mapping_observer=observer or (lambda: mapping))
        self.callback = callback
    def __call__(self, method, path, headers):
        self.verify_frozen_mapping()
        try: return self.callback(method, path, headers)
        finally: self.verify_frozen_mapping()


def guarded(root, callback, observer=None):
    return GuardedTransport(root, callback, observer)


def details(role):
    return v4._frozen_launch_inputs(role)[1]


def admit_synthetic(root, role, end, files):
    submission, metadata = v4._contract(role)["submission_id"], v4._metadata(role)
    frozen_mapping = (ROOT / "experiments/rebuttal_20260726/terminal_evidence_20260727/mappings" / (v4.MAPPING_SHA256 + ".json")).read_bytes()
    (root / "mappings").mkdir(exist_ok=True); (root / "mappings" / (v4.MAPPING_SHA256 + ".json")).write_bytes(frozen_mapping)
    mapping = json.loads(frozen_mapping)
    raw = {"submission_id": submission, "status": "SUCCEEDED", "metadata": metadata,
           "start_time": 1779900000000, "end_time": end, "driver_exit_code": 0}
    raw_bytes = v4.core.canonical_json_bytes(raw); raw_sha = v4._hash_bytes(raw_bytes)
    (root / "raw").mkdir(exist_ok=True); (root / "raw" / (raw_sha + ".json")).write_bytes(raw_bytes)
    projected = v4.core.projected_terminal(raw, submission, metadata)
    capture = {"schema_version": v4.core.CAPTURE_SCHEMA_VERSION, "mapping_sha256": v4.MAPPING_SHA256,
               "submission_id": submission, "endpoint": "http://127.0.0.1:" + str(mapping["local_dashboard_port"]) + "/api/jobs/" + submission,
               "capture_utc": "2026-07-27T08:00:00.000000Z", "pre_observation_sha256": v4.MAPPING_SHA256,
               "post_observation_sha256": v4.MAPPING_SHA256, "response_sha256": raw_sha, "response_length": len(raw_bytes),
               "response_path": "raw/" + raw_sha + ".json", "projected_terminal": projected}
    capture_bytes = v4.core.canonical_json_bytes(capture); capture_sha = v4._hash_bytes(capture_bytes)
    (root / "captures").mkdir(exist_ok=True); (root / "captures" / (capture_sha + ".json")).write_bytes(capture_bytes)
    terminal = {"schema_version": "terminal-admission/v1", "mapping_sha256": v4.MAPPING_SHA256,
                "submission_id": submission, "raw_sha256": raw_sha, "projected_terminal": projected, "capture_sha256": capture_sha}
    terminal_path = v4._admission_path(root, "admissions", submission); terminal_path.parent.mkdir(exist_ok=True)
    terminal_path.write_bytes(v4.core.canonical_json_bytes(terminal))
    blob = io.BytesIO()
    with tarfile.open(fileobj=blob, mode="w") as archive:
        for path, body in sorted(files.items()):
            info = tarfile.TarInfo(path); info.size = len(body); archive.addfile(info, io.BytesIO(body))
    tar_bytes = blob.getvalue(); tar_sha = v4._hash_bytes(tar_bytes); manifest, manifest_root = v4.core.tar_member_manifest(tar_bytes)
    (root / "raw_tar").mkdir(exist_ok=True); (root / "raw_tar" / (tar_sha + ".tar")).write_bytes(tar_bytes)
    source_proof = {"schema_version": "kubectl-tar-source-proof/v1", "submission_id": submission, "mapping_sha256": v4.MAPPING_SHA256,
                    "terminal_capture_sha256": capture_sha, "pod": "pod", "pod_uid": "pod-1", "remote_directory": "/immutable", "archive_root": "run",
                    "command_sha256": "3" * 64, "staged_tar_sha256": tar_sha, "remote_stream_sha256": "4" * 64,
                    "manifest_root_sha256": manifest_root, "pre_mapping_sha256": v4.MAPPING_SHA256, "post_mapping_sha256": v4.MAPPING_SHA256}
    source_proof_bytes = v4.core.canonical_json_bytes(source_proof); source_proof_sha = v4._hash_bytes(source_proof_bytes)
    (root / "source_proofs").mkdir(exist_ok=True); (root / "source_proofs" / (source_proof_sha + ".json")).write_bytes(source_proof_bytes)
    tar = {"schema_version": v4.core.TAR_SCHEMA_VERSION, "mapping_sha256": v4.MAPPING_SHA256, "submission_id": submission,
           "terminal_capture_sha256": capture_sha, "source": {"kind": "kubectl", "pod_uid": "pod-1", "immutable_path": "/immutable", "command_identity": "sha256:" + source_proof_sha},
           "tar_sha256": tar_sha, "manifest": manifest, "manifest_root_sha256": manifest_root}
    tar_path = v4._admission_path(root, "tar_admissions", submission); tar_path.parent.mkdir(exist_ok=True)
    tar_path.write_bytes(v4.core.canonical_json_bytes(tar))
    return terminal, tar


def make_candidate(root, role, end, artifact_dir=None):
    launch_path, launch_hash = v4.FROZEN_LAUNCHES[role]
    launch = json.loads((ROOT / launch_path).read_text())
    receipt, capture = v4._frozen_launch_inputs(role); raw_details = v4.unwrap_job_details_capture(capture)
    lp = v4.validate_launch_proof(role, launch, receipt, raw_details, v4.MAPPING_SHA256)
    if artifact_dir is None:
        plan = json.loads((ROOT / "experiments/rebuttal_20260725/gold_decomposition/late_a100_smoke_protocol_deviation/frozen_plan.json").read_text())
        plan_bytes = v4.core.canonical_json_bytes({"tier_ids": {"128": plan["tier_ids"]["128"]}})
        exit_bytes = v4.core.canonical_json_bytes({"returncode": 0, "finished_utc": "2026-07-27T08:00:00.000000Z"})
        files = {"run/frozen_plan.json": plan_bytes, "run/runner_exit.json": exit_bytes,
                 "run/results.json": b"{}", "run/summary.json": b"{}", "run/tier_decision.json": b"{}"}
    else:
        files = {path.relative_to(artifact_dir).as_posix(): path.read_bytes() for path in artifact_dir.rglob("*") if path.is_file()}
    admit_synthetic(root, role, end, files)
    proof, proof_sha = v4.write_candidate_proof(root, role=role, launch=launch, receipt=receipt,
        job_details_capture=capture, launch_proof=lp)
    candidate = v4.candidate_projection(role=role, launch_proof=proof["launch_proof"], terminal=proof["terminal"], structural=proof["structural"])
    candidate["candidate_proof_sha256"] = proof_sha
    candidate["candidate_sha256"] = v4.core.canonical_hash({k: x for k, x in candidate.items() if k != "candidate_sha256"})
    return candidate


class RaceV4Tests(unittest.TestCase):
    def test_exact_observation_terminal_and_live_rejection(self):
        self.assertEqual(v4.terminal_from_capture(exact_observation("a100"), "a100")["status"], "SUCCEEDED")
        with self.assertRaises(v4.core.EvidenceError):
            v4.terminal_from_capture(exact_observation("a100", "RUNNING"), "a100")

    def test_launch_proof_uses_frozen_files(self):
        capture = details("a100"); detail = v4.unwrap_job_details_capture(capture)
        path, digest = v4.FROZEN_LAUNCHES["a100"]; launch = json.loads((ROOT / path).read_text())
        receipt = {"schema_version": "gold-seed52-submission-receipt/v1", "submission_id": v4.A100["submission_id"],
                   "mapping_sha256": v4.MAPPING_SHA256, "launch_path": path, "launch_file_sha256": digest,
                   "launch_sha256": v4.core.canonical_hash(launch), "job_details_sha256": v4.core.canonical_hash(detail)}
        self.assertEqual(v4.validate_launch_proof("a100", launch, receipt, detail, v4.MAPPING_SHA256)["role"], "a100")

    def test_launch_evidence_rejects_caller_receipt_entrypoint_and_package(self):
        role = "a100"; path, _ = v4.FROZEN_LAUNCHES[role]; launch = json.loads((ROOT / path).read_text())
        receipt, capture = v4._frozen_launch_inputs(role); detail = v4.unwrap_job_details_capture(capture)
        for mutate in (
            lambda r, d: r.update({"job_details_sha256": "0" * 64}),
            lambda r, d: d.update({"entrypoint": "python unrelated.py"}),
            lambda r, d: d["runtime_env"].update({"working_dir": "gcs://_ray_pkg_0000000000000000.zip"}),
        ):
            r, d = json.loads(json.dumps(receipt)), json.loads(json.dumps(detail)); mutate(r, d)
            with self.assertRaises(v4.core.EvidenceError):
                v4.validate_launch_proof(role, launch, r, d, v4.MAPPING_SHA256)

    def test_launch_proof_cli_reads_frozen_launch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); capture = details("h100"); detail = v4.unwrap_job_details_capture(capture)
            path, digest = v4.FROZEN_LAUNCHES["h100"]; launch = json.loads((ROOT / path).read_text())
            receipt = {"schema_version": "gold-seed52-submission-receipt/v1", "submission_id": v4.H100["submission_id"],
                       "mapping_sha256": v4.MAPPING_SHA256, "launch_path": path, "launch_file_sha256": digest,
                       "launch_sha256": v4.core.canonical_hash(launch), "job_details_sha256": v4.core.canonical_hash(detail)}
            capture_path, receipt_path, out = root / "details.json", root / "receipt.json", root / "launch-proof.json"
            v4._atomic_json(capture_path, capture); v4._atomic_json(receipt_path, receipt)
            self.assertEqual(v4.cli(["launch-proof", "--role", "h100", "--receipt", str(receipt_path), "--job-details", str(capture_path), "--out", str(out)]), 0)
            self.assertEqual(json.loads(out.read_text())["role"], "h100")

    def test_forged_or_tampered_candidate_rejected_everywhere(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); a, h = make_candidate(root, "a100", 1780000000000), make_candidate(root, "h100", 1780000000001)
            forged = dict(a); forged["candidate_proof_sha256"] = "0" * 64; forged["candidate_sha256"] = v4.core.canonical_hash({k:x for k,x in forged.items() if k != "candidate_sha256"})
            self.assertIsNone(v4.select({"a100": forged, "h100": h}, root))
            selected = v4.select({"a100": a, "h100": h}, root); self.assertIsNotNone(selected)
            published = v4.publish_certificate(root, selected, {"a100": a, "h100": h}, collector_sha256="1" * 64,
                validator_sha256="2" * 64, parser_sha256="3" * 64, source_sha256=v4._script_sha256())
            proof_path = root / "candidate_proofs" / (a["candidate_proof_sha256"] + ".json")
            proof_path.write_text("{}")
            self.assertIsNone(v4.select({"a100": a, "h100": h}, root))
            with self.assertRaises(v4.core.EvidenceError): v4.require_unrevoked(root, published["certificate_sha256"])
            with self.assertRaises(v4.core.EvidenceError):
                v4.publish_certificate(root, selected, {"a100": a, "h100": h}, collector_sha256="1" * 64,
                    validator_sha256="2" * 64, parser_sha256="3" * 64, source_sha256=v4._script_sha256())

    def test_publish_require_and_stop_outcomes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); a, h = make_candidate(root, "a100", 1780000000000), make_candidate(root, "h100", 1780000000001)
            selection = v4.select({"a100": a, "h100": h}, root)
            published = v4.publish_certificate(root, selection, {"a100": a, "h100": h}, collector_sha256="1" * 64,
                validator_sha256="2" * 64, parser_sha256="3" * 64, source_sha256=v4._script_sha256())
            digest = published["certificate_sha256"]; self.assertEqual(v4.require_unrevoked(root, digest)["selection"], selection)
            def dry(method, path, headers):
                return 200, {}, v4.core.canonical_json_bytes({"submission_id": v4.H100["submission_id"], "status": "RUNNING"})
            self.assertEqual(v4.actuate_exact_loser(root, digest, guarded(root, dry))["state"], "dry_run_preflight_only")
            def post_fails(method, path, headers):
                if method == "POST": return 500, {}, b"failure"
                return 200, {}, v4.core.canonical_json_bytes({"submission_id": v4.H100["submission_id"], "status": "RUNNING"})
            with self.assertRaises(v4.core.EvidenceError): v4.actuate_exact_loser(root, digest, guarded(root, post_fails), execute=True)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); a, h = make_candidate(root, "a100", 1780000000000), make_candidate(root, "h100", 1780000000001)
            s = v4.select({"a100": a, "h100": h}, root); p = v4.publish_certificate(root, s, {"a100": a, "h100": h}, collector_sha256="1"*64, validator_sha256="2"*64, parser_sha256="3"*64, source_sha256=v4._script_sha256())
            calls = []
            def stopped(method, path, headers):
                calls.append(method); state = "STOPPED" if method == "GET" and len(calls) > 2 else "RUNNING"
                return 200, {}, v4.core.canonical_json_bytes({"submission_id": v4.H100["submission_id"], "status": state})
            self.assertEqual(v4.actuate_exact_loser(root, p["certificate_sha256"], guarded(root, stopped), execute=True)["state"], "stop_confirmed")
            before = calls.count("POST")
            self.assertEqual(v4.actuate_exact_loser(root, p["certificate_sha256"], guarded(root, stopped), execute=True)["state"], "terminal_no_stop")
            self.assertEqual(calls.count("POST"), before)

    def test_stop_intent_is_global_crash_safe_no_retry_fence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            a, h = make_candidate(root, "a100", 1780000000000), make_candidate(root, "h100", 1780000000001)
            selection = v4.select({"a100": a, "h100": h}, root)
            published = v4.publish_certificate(
                root, selection, {"a100": a, "h100": h},
                collector_sha256="1" * 64, validator_sha256="2" * 64,
                parser_sha256="3" * 64, source_sha256=v4._script_sha256(),
            )
            calls = []
            def pending(method, path, headers):
                calls.append((method, path))
                if method == "POST":
                    return 200, {"X-Stop": "accepted"}, b"{}"
                # Vary response bytes across preflights.  This would produce a
                # different preflight/intent hash if the fence were scoped too
                # narrowly instead of by certificate + loser submission.
                body = {"submission_id": v4.H100["submission_id"], "status": "RUNNING",
                        "attempt": len(calls)}
                return 200, {"X-Attempt": str(len(calls))}, v4.core.canonical_json_bytes(body)
            first = v4.actuate_exact_loser(
                root, published["certificate_sha256"], guarded(root, pending), execute=True)
            self.assertEqual(first["state"], "stop_pending_unconfirmed")
            second = v4.actuate_exact_loser(
                root, published["certificate_sha256"], guarded(root, pending), execute=True)
            self.assertEqual(second["state"], "stop_pending_unconfirmed")
            self.assertEqual(sum(method == "POST" for method, _ in calls), 1)

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            a, h = make_candidate(root, "a100", 1780000000000), make_candidate(root, "h100", 1780000000001)
            selection = v4.select({"a100": a, "h100": h}, root)
            published = v4.publish_certificate(
                root, selection, {"a100": a, "h100": h},
                collector_sha256="1" * 64, validator_sha256="2" * 64,
                parser_sha256="3" * 64, source_sha256=v4._script_sha256(),
            )
            # Model a crash after the immutable intent was persisted but
            # before any response record.  Restart must not issue a POST.
            intent = {
                "schema_version": "gold-seed52-stop-intent/v1",
                "certificate_sha256": published["certificate_sha256"],
                "submission_id": v4.H100["submission_id"],
                "preflight_sha256": "5" * 64,
            }
            intent_path = root / "stop_intents" / (v4.core.canonical_hash(intent) + ".json")
            v4._atomic_json(intent_path, intent)
            calls = []
            def no_retry(method, path, headers):
                calls.append(method)
                if method == "POST":
                    raise AssertionError("preexisting intent must fence every POST")
                return 200, {}, v4.core.canonical_json_bytes(
                    {"submission_id": v4.H100["submission_id"], "status": "RUNNING"})
            result = v4.actuate_exact_loser(
                root, published["certificate_sha256"], guarded(root, no_retry), execute=True)
            self.assertEqual(result["state"], "stop_pending_unconfirmed")
            self.assertEqual(calls.count("POST"), 0)

    def test_concurrent_stop_claim_posts_once_and_raw_precedes_records(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            a, h = make_candidate(root, "a100", 1780000000000), make_candidate(root, "h100", 1780000000001)
            selection = v4.select({"a100": a, "h100": h}, root)
            published = v4.publish_certificate(
                root, selection, {"a100": a, "h100": h},
                collector_sha256="1" * 64, validator_sha256="2" * 64,
                parser_sha256="3" * 64, source_sha256=v4._script_sha256(),
            )
            barrier = threading.Barrier(2)
            mutex = threading.Lock()
            calls = []
            preflights = 0
            def response(method, path, headers):
                nonlocal preflights
                with mutex:
                    calls.append(method)
                    if method == "GET":
                        preflights += 1
                        number = preflights
                    else:
                        number = 0
                # Synchronize only the two initial preflight GETs.  Both
                # callers then contend for the certificate+submission lock.
                if method == "GET" and number <= 2:
                    barrier.wait(timeout=5)
                if method == "POST":
                    return 200, {}, b"accepted"
                return 200, {"X-Get": str(number)}, v4.core.canonical_json_bytes(
                    {"submission_id": v4.H100["submission_id"], "status": "RUNNING"})

            original_atomic = v4._atomic_json
            def raw_first(path, value):
                path = Path(path)
                if path.parent.name == "stop_records":
                    for key in ("stop_raw_sha256", "post_raw_sha256", "response_raw_sha256"):
                        digest = value.get(key)
                        if isinstance(digest, str):
                            self.assertTrue(
                                (root / "stop_raw" / (digest + ".json")).is_file(),
                                "record published before referenced raw CAS: " + key,
                            )
                return original_atomic(path, value)

            def invoke():
                return v4.actuate_exact_loser(
                    root, published["certificate_sha256"],
                    guarded(root, response), execute=True)

            with patch.object(v4, "_atomic_json", side_effect=raw_first):
                with ThreadPoolExecutor(max_workers=2) as pool:
                    results = list(pool.map(lambda _: invoke(), range(2)))
            self.assertEqual(sum(method == "POST" for method in calls), 1)
            self.assertEqual([item["state"] for item in results].count("stop_pending_unconfirmed"), 2)
            intents = list((root / "stop_intents").glob("*.json"))
            self.assertEqual(len(intents), 1)

    def test_failed_post_confirmation_persists_and_binds_raw_before_record(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            a, h = make_candidate(root, "a100", 1780000000000), make_candidate(root, "h100", 1780000000001)
            selection = v4.select({"a100": a, "h100": h}, root)
            published = v4.publish_certificate(
                root, selection, {"a100": a, "h100": h},
                collector_sha256="1" * 64, validator_sha256="2" * 64,
                parser_sha256="3" * 64, source_sha256=v4._script_sha256(),
            )
            calls = []
            failed_body = b'{"error":"post-confirmation-unavailable"}'
            def response(method, path, headers):
                calls.append(method)
                if method == "POST":
                    return 200, {"X-Stop": "accepted"}, b"accepted"
                if calls.count("GET") == 1:
                    return 200, {}, v4.core.canonical_json_bytes(
                        {"submission_id": v4.H100["submission_id"], "status": "RUNNING"})
                return 503, {"Retry-After": "5"}, failed_body

            original_atomic = v4._atomic_json
            def raw_first(path, value):
                path = Path(path)
                if path.parent.name == "stop_records":
                    digest = value.get("post_raw_sha256")
                    if isinstance(digest, str):
                        self.assertTrue((root / "stop_raw" / (digest + ".json")).is_file())
                return original_atomic(path, value)

            with patch.object(v4, "_atomic_json", side_effect=raw_first):
                with self.assertRaises(v4.core.EvidenceError):
                    v4.actuate_exact_loser(
                        root, published["certificate_sha256"],
                        guarded(root, response), execute=True)
            failed_sha = v4._hash_bytes(failed_body)
            self.assertEqual(
                (root / "stop_raw" / (failed_sha + ".json")).read_bytes(),
                failed_body,
            )
            records = [json.loads(path.read_text()) for path in (root / "stop_records").glob("*.json")]
            failures = [item for item in records if item.get("outcome") == "post_confirmation_failure_uncertain"]
            self.assertEqual(len(failures), 1)
            self.assertEqual(failures[0]["post_status"], 503)
            self.assertEqual(failures[0]["post_headers"], {"Retry-After": "5"})
            self.assertEqual(failures[0]["post_raw_sha256"], failed_sha)
            with self.assertRaises(v4.core.EvidenceError):
                v4.require_unrevoked(root, published["certificate_sha256"])

    def test_candidate_reloads_fixed_admission_and_raw_tar_chain(self):
        def fresh():
            temp = tempfile.TemporaryDirectory(); root = Path(temp.name)
            return temp, root, make_candidate(root, "a100", 1780000000000)
        temp, root, candidate = fresh()
        try:
            tar_path = v4._admission_path(root, "tar_admissions", v4.A100["submission_id"])
            tar = json.loads(tar_path.read_text()); tar["manifest"] = []; tar["manifest_root_sha256"] = v4.core.canonical_hash([])
            tar_path.write_bytes(v4.core.canonical_json_bytes(tar))
            with self.assertRaises(v4.core.EvidenceError): v4.validate_candidate(root, candidate, "a100")
        finally: temp.cleanup()

    def test_capture_and_source_proof_bindings_reject_forgery(self):
        def fresh():
            temp = tempfile.TemporaryDirectory(); root = Path(temp.name)
            return temp, root, make_candidate(root, "a100", 1780000000000)
        def rewrite_capture_chain(root, mutate):
            admission_path = v4._admission_path(root, "admissions", v4.A100["submission_id"])
            tar_path = v4._admission_path(root, "tar_admissions", v4.A100["submission_id"])
            admission, tar = json.loads(admission_path.read_text()), json.loads(tar_path.read_text())
            capture = json.loads((root / "captures" / (admission["capture_sha256"] + ".json")).read_text()); mutate(capture)
            body = v4.core.canonical_json_bytes(capture); capture_sha = v4._hash_bytes(body)
            (root / "captures" / (capture_sha + ".json")).write_bytes(body)
            admission["capture_sha256"] = capture_sha; tar["terminal_capture_sha256"] = capture_sha
            old_proof = tar["source"]["command_identity"].removeprefix("sha256:")
            proof = json.loads((root / "source_proofs" / (old_proof + ".json")).read_text()); proof["terminal_capture_sha256"] = capture_sha
            proof_body = v4.core.canonical_json_bytes(proof); proof_sha = v4._hash_bytes(proof_body)
            (root / "source_proofs" / (proof_sha + ".json")).write_bytes(proof_body); tar["source"]["command_identity"] = "sha256:" + proof_sha
            admission_path.write_bytes(v4.core.canonical_json_bytes(admission)); tar_path.write_bytes(v4.core.canonical_json_bytes(tar))
        temp, root, candidate = fresh()
        try:
            rewrite_capture_chain(root, lambda capture: capture.update({"endpoint": "http://127.0.0.1:8265/api/jobs/other"}))
            with self.assertRaises(v4.core.EvidenceError): v4.validate_candidate(root, candidate, "a100")
        finally: temp.cleanup()
        temp, root, candidate = fresh()
        try:
            rewrite_capture_chain(root, lambda capture: capture.update({"response_length": capture["response_length"] + 1}))
            with self.assertRaises(v4.core.EvidenceError): v4.validate_candidate(root, candidate, "a100")
        finally: temp.cleanup()
        temp, root, candidate = fresh()
        try:
            tar = json.loads(v4._admission_path(root, "tar_admissions", v4.A100["submission_id"]).read_text())
            forged = {"schema_version": "kubectl-tar-source-proof/v1", "submission_id": v4.A100["submission_id"], "mapping_sha256": v4.MAPPING_SHA256,
                      "terminal_capture_sha256": tar["terminal_capture_sha256"], "pod": "evil", "pod_uid": "pod-1", "remote_directory": "/immutable", "archive_root": "run",
                      "command_sha256": "5" * 64, "staged_tar_sha256": tar["tar_sha256"], "remote_stream_sha256": "6" * 64,
                      "manifest_root_sha256": tar["manifest_root_sha256"], "pre_mapping_sha256": "0" * 64, "post_mapping_sha256": v4.MAPPING_SHA256}
            raw = v4.core.canonical_json_bytes(forged); digest = v4._hash_bytes(raw); (root / "source_proofs" / (digest + ".json")).write_bytes(raw)
            tar["source"]["command_identity"] = "sha256:" + digest
            v4._admission_path(root, "tar_admissions", v4.A100["submission_id"]).write_bytes(v4.core.canonical_json_bytes(tar))
            with self.assertRaises(v4.core.EvidenceError): v4.validate_candidate(root, candidate, "a100")
        finally: temp.cleanup()

    def test_http_error_adapter_and_certificate_anchor_revalidation(self):
        headers = Message(); headers["Content-Type"] = "application/json"
        mapping = v4._load_frozen_mapping(v4.DEFAULT_EVIDENCE_ROOT)
        with patch.object(v4.terminal_capture, "observe_mapping", return_value=mapping) as observed:
            self.assertEqual(v4._production_mapping_observer(mapping, Path("/tmp/frozen-kubeconfig"))(), mapping)
            self.assertEqual(observed.call_args.kwargs["observed_utc"], mapping["observed_utc"])
        base = "http://127.0.0.1:" + str(mapping["local_dashboard_port"])
        with self.assertRaises(v4.core.EvidenceError):
            v4._http_transport("http://127.0.0.1:8265", mapping_observer=lambda: mapping)
        failure = urllib.error.HTTPError(base + "/api/jobs/x", 503, "busy", headers, io.BytesIO(b"busy"))
        with patch.object(v4.urllib.request, "urlopen", side_effect=failure):
            self.assertEqual(v4._http_transport(base, mapping_observer=lambda: mapping)("POST", "/api/jobs/raysubmit_Test/stop", {})[0], 503)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); a, h = make_candidate(root, "a100", 1780000000000), make_candidate(root, "h100", 1780000000001)
            selected = v4.select({"a100": a, "h100": h}, root)
            published = v4.publish_certificate(root, selected, {"a100": a, "h100": h}, collector_sha256="1" * 64, validator_sha256="2" * 64, parser_sha256="3" * 64, source_sha256=v4._script_sha256())
            frozen = v4._load_frozen_mapping(root); drifted = dict(frozen); drifted["observed_utc"] = "2026-07-27T08:00:01.000000Z"
            with self.assertRaises(v4.core.EvidenceError):
                v4.capture_observation("a100", guarded(root, lambda *args: (200, {}, b"{}"), observer=lambda: drifted))
            with self.assertRaises(v4.core.EvidenceError):
                v4.actuate_exact_loser(root, published["certificate_sha256"], guarded(root, lambda *args: (200, {}, b"{}"), observer=lambda: drifted))
            calls = []
            def response(method, path, headers):
                calls.append(method)
                return 200, {}, v4.core.canonical_json_bytes({"submission_id": v4.H100["submission_id"], "status": "RUNNING"})
            class PostDrift(GuardedTransport):
                def __call__(self, method, path, headers):
                    self.verify_frozen_mapping()
                    result = self.callback(method, path, headers)
                    if method == "POST":
                        raise v4.TransportMappingError(method, path, True, result[0], result[1], result[2], "post_request", v4.core.EvidenceError("drift"))
                    self.verify_frozen_mapping(); return result
            with self.assertRaises(v4.core.EvidenceError):
                v4.actuate_exact_loser(root, published["certificate_sha256"], PostDrift(root, response), execute=True)
            self.assertEqual(calls.count("POST"), 1)
            self.assertTrue(list((root / "stop_intents").glob("*.json")))
            records = [json.loads(path.read_text()) for path in (root / "stop_records").glob("*.json")]
            self.assertIn("post_mapping_failure_uncertain", [x.get("outcome") for x in records])
            with self.assertRaises(v4.core.EvidenceError): v4.require_unrevoked(root, published["certificate_sha256"])
            original = v4.AMENDMENT
            try:
                v4.AMENDMENT = root / "mutated-amendment"; v4.AMENDMENT.write_text("mutated")
                with self.assertRaises(v4.core.EvidenceError): v4.require_unrevoked(root, published["certificate_sha256"])
            finally: v4.AMENDMENT = original
            original_hash_file = v4._hash_file
            with patch.object(v4, "_hash_file", side_effect=lambda path: "0" * 64 if Path(path).name == "rebuttal_terminal_evidence_20260727.py" else original_hash_file(Path(path))):
                with self.assertRaises(v4.core.EvidenceError): v4.require_unrevoked(root, published["certificate_sha256"])
    def test_selected_artifact_root_binds_through_v4_finalizer(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); artifact = root / "artifact" / "run"; artifact.mkdir(parents=True)
            plan = json.loads((ROOT / "experiments/rebuttal_20260725/gold_decomposition/late_a100_smoke_protocol_deviation/frozen_plan.json").read_text())
            (artifact / "frozen_plan.json").write_bytes(v4.core.canonical_json_bytes({"tier_ids": {"128": plan["tier_ids"]["128"]}}))
            (artifact / "runner_exit.json").write_text('{"returncode":0}')
            for name in ("results.json", "summary.json", "tier_decision.json"):
                (artifact / name).write_text("{}")
            a = make_candidate(root, "a100", 1780000000000, root / "artifact")
            h = make_candidate(root, "h100", 1780000000001)
            selected = v4.select({"a100": a, "h100": h}, root)
            published = v4.publish_certificate(root, selected, {"a100": a, "h100": h}, collector_sha256="1" * 64,
                validator_sha256=gold_finalizer._hash_file(ROOT / "analysis/validate_gold_cpdag_decomposition_20260726.py"),
                parser_sha256="3" * 64, source_sha256=v4._script_sha256())
            old_inputs, old_validate = gold_finalizer._validator_inputs, gold_finalizer.validator.validate_run
            gold_finalizer._validator_inputs = lambda: ([], [], {})
            gold_finalizer.validator.validate_run = lambda *args: {"validation_errors": [], "outcome_evidence": True}
            try:
                output = gold_finalizer.finalize_v4_selected(root, published["certificate_sha256"], root / "artifact")
                self.assertEqual(output["selected_role"], "a100")
                pointer_path = root / "pointers" / gold_finalizer.V4_POINTER_NAME
                pointer = json.loads(pointer_path.read_text())
                self.assertEqual(pointer["schema_version"], gold_finalizer.V4_POINTER_SCHEMA)
                self.assertEqual(pointer["target_sha256"], output["finalization_sha256"])
                self.assertEqual(pointer["certificate_sha256"], published["certificate_sha256"])
                self.assertEqual(pointer["selected_role"], "a100")
                self.assertEqual(pointer["artifact_root_sha256"], published["certificate"]["selection"]["winner"]["artifact_root_sha256"])
            finally:
                gold_finalizer._validator_inputs, gold_finalizer.validator.validate_run = old_inputs, old_validate


if __name__ == "__main__": unittest.main()
