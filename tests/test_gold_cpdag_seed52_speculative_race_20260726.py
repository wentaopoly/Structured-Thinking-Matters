import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


protocol = load("speculative_race_protocol", "gold_cpdag_seed52_speculative_race_protocol_20260726.py")
submit = load("speculative_submit", "submit_gold_cpdag_decomposition_h100_seed52_speculative_20260726.py")
worker = load("speculative_worker", "ray_gold_cpdag_decomposition_h100_seed52_speculative_20260726.py")
winner = load("speculative_winner", "validate_gold_cpdag_seed52_speculative_race_20260726.py")
stop = load("speculative_stop", "authorize_gold_cpdag_seed52_speculative_loser_stop_20260726.py")


def valid_gate():
    return {
        "schema_version": 1, "kind": "gold_cpdag_h100_speculative_submission_gate",
        "observed_utc": datetime.now(timezone.utc).isoformat(), "remote_state_read_by_submitter": False,
        "full_seed": {"authoritative": True, "required_keys": 24, "valid_keys": 24, "higher_priority_missing_keys": []},
        "h100_capacity": {
            "hardware": "H100", "idle": True, "unreserved_count": 1,
            "cluster": "uat", "namespace": "uat-nmlp",
        },
        "a100_source": {"campaign": protocol.A100["campaign"], "submission_id": protocol.A100["submission_id"], "hardware": "A100", "tensor_parallel_size": 1, "status": "RUNNING"},
    }


def assigned_running_gate():
    assignments = [
        {
            "logical_key": "baseline_enhanced:62:0",
            "submission_id": "raysubmit_Q35H100RECB62S00V15",
            "status": "RUNNING",
        },
        {
            "logical_key": "structured_enhanced:62:1",
            "submission_id": "raysubmit_MumCux2uXSmLP8TT",
            "status": "RUNNING",
        },
        {
            "logical_key": "structured_enhanced:62:3",
            "submission_id": "raysubmit_Q35H100REC62S03V16",
            "status": "RUNNING",
        },
    ]
    gate = valid_gate()
    gate["full_seed"] = {
        "authoritative": True,
        "required_keys": 24,
        "valid_keys": 21,
        "higher_priority_missing_keys": [
            assignment["logical_key"] for assignment in assignments
        ],
        "invalid_keys": [],
        "unreachable_keys": [],
        "unassigned_keys": [],
        "duplicate_active_keys": [],
        "all_missing_keys_uniquely_running": True,
        "active_assignments": assignments,
    }
    return gate


class SpeculativeRaceTests(unittest.TestCase):
    def test_gate_accepts_complete_24_and_requires_idle_h100_and_running_a100(self):
        gate = valid_gate()
        self.assertEqual(protocol.validate_submission_gate(gate, now=datetime.now(timezone.utc), max_age_seconds=300), [])
        gate["h100_capacity"]["idle"] = False
        gate["a100_source"]["status"] = "SUCCEEDED"
        errors = protocol.validate_submission_gate(gate, now=datetime.now(timezone.utc), max_age_seconds=300)
        self.assertIn("gate.h100_not_exactly_one_idle_unreserved_h100", errors)
        self.assertIn("gate.a100_source.status", errors)

    def test_gate_accepts_only_uniquely_running_higher_priority_tail(self):
        gate = assigned_running_gate()
        self.assertEqual(
            protocol.validate_submission_gate(
                gate, now=datetime.now(timezone.utc), max_age_seconds=300
            ),
            [],
        )

    def test_gate_rejects_unassigned_invalid_or_duplicate_tail(self):
        gate = assigned_running_gate()
        gate["full_seed"]["unassigned_keys"] = ["structured_enhanced:62:3"]
        gate["full_seed"]["invalid_keys"] = ["baseline_enhanced:62:0"]
        gate["full_seed"]["active_assignments"][2]["logical_key"] = (
            "structured_enhanced:62:1"
        )
        errors = protocol.validate_submission_gate(
            gate, now=datetime.now(timezone.utc), max_age_seconds=300
        )
        self.assertIn("gate.full_seed.unassigned_keys_not_empty", errors)
        self.assertIn("gate.full_seed.invalid_keys_not_empty", errors)
        self.assertIn(
            "gate.full_seed.active_assignments_do_not_match_missing", errors
        )

    def test_gate_rejects_nonrunning_or_unattested_tail(self):
        gate = assigned_running_gate()
        gate["full_seed"]["all_missing_keys_uniquely_running"] = False
        gate["full_seed"]["active_assignments"][0]["status"] = "PENDING"
        errors = protocol.validate_submission_gate(
            gate, now=datetime.now(timezone.utc), max_age_seconds=300
        )
        self.assertIn("gate.full_seed.missing_not_uniquely_running", errors)
        self.assertIn("gate.full_seed.active_assignment_invalid", errors)

    def test_h100_submission_has_unique_prefix_and_h100_resource(self):
        with tempfile.TemporaryDirectory() as temp:
            temp_path = Path(temp)
            local_zip = temp_path / "bundle.zip"
            source_hashes = submit.verify_frozen_bundle(ROOT)
            with zipfile.ZipFile(local_zip, "w") as archive:
                for relative in submit.REQUIRED_BUNDLE_PATHS:
                    archive.write(ROOT / relative, relative)
            kubeconfig = temp_path / "kubeconfig"
            kubeconfig.write_text("apiVersion: v1\n")
            args = submit.parse_args(["--working-dir", str(ROOT), "--gate-attestation", str(temp_path / "gate.json"), "--kubeconfig", str(kubeconfig), "--namespace", "uat-nmlp", "--head-pod", "nmlp-uat-head-6nr9m", "--remote-zip", "/tmp/frozen.zip", "--local-zip", str(local_zip), "--dry-run"])
            (temp_path / "gate.json").write_text(json.dumps(valid_gate()))
            package = submit.local_zip_attestation(local_zip, source_hashes)
            payload = submit.build_payload(
                args, ROOT, valid_gate(), source_hashes, package
            )
            command = submit.build_command(args, payload)
            resources = json.loads(command[command.index("--entrypoint-resources") + 1])
            self.assertEqual(resources, {"accelerator_type:H100": 0.001})
            self.assertNotEqual(payload["campaign"], protocol.A100["campaign"])
            self.assertEqual(payload["job"]["run_prefix"], protocol.H100["s3_prefix"])
            self.assertEqual(
                payload["job"]["runtime_env"]["env_vars"]["CC"], protocol.CC
            )
            self.assertEqual(
                payload["job"]["runtime_env"]["env_vars"]["CXX"], protocol.CXX
            )
            self.assertIn("speculative duplicate", payload["purpose"])
            self.assertNotIn("stop", " ".join(command).lower())
            protocol.assert_distinct_race_identities()

    def test_h100_zip_must_bind_every_root_level_member_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            local_zip = Path(temp) / "bundle.zip"
            source_hashes = submit.verify_frozen_bundle(ROOT)
            with zipfile.ZipFile(local_zip, "w") as archive:
                for relative in submit.REQUIRED_BUNDLE_PATHS:
                    if relative == "analysis/oracle_cpdag_id.json":
                        archive.writestr(relative, b"drift")
                    else:
                        archive.write(ROOT / relative, relative)
            with self.assertRaises(SystemExit):
                submit.local_zip_attestation(local_zip, source_hashes)

    def test_h100_worker_freezes_same_ids_but_declares_h100_tp1(self):
        ids = worker._frozen_ids()
        declaration = worker._declaration(ids, ROOT / "scripts/ray_gold_cpdag_decomposition_20260724.py", protocol.H100["s3_prefix"])
        self.assertEqual(declaration["sample_policy"]["tier_ids_sha256"], protocol.FROZEN_128_IDS_SHA256)
        self.assertEqual(declaration["hardware"], {"accelerator": "H100", "tensor_parallel_size": 1})
        self.assertEqual(declaration["decoder"]["seed"], 52)
        self.assertEqual(declaration["decoder"]["tensor_parallel_size"], 1)
        self.assertEqual(declaration["toolchain"]["cc"], protocol.CC)
        self.assertEqual(declaration["toolchain"]["cxx"], protocol.CXX)

    def test_contract_rejects_mixed_ids_or_a100_hardware_for_h100(self):
        with tempfile.TemporaryDirectory() as temp:
            run = Path(temp)
            plan = {"dataset_sha256": protocol.DATASET_SHA256, "oracle_sha256": protocol.ORACLE_SHA256,
                    "decoder": {**protocol.DECODER, "model_revision": protocol.MODEL_REVISION},
                    "tier_ids": {"128": worker._frozen_ids()}}
            (run / "frozen_plan.json").write_text(json.dumps(plan))
            declaration = worker._declaration(worker._frozen_ids(), ROOT / "scripts/ray_gold_cpdag_decomposition_20260724.py", protocol.H100["s3_prefix"])
            self.assertEqual(winner.validate_contract(run, declaration, protocol.contract_for("h100")), [])
            declaration["hardware"]["accelerator"] = "A100"
            self.assertIn("h100_declaration_hardware", winner.validate_contract(run, declaration, protocol.contract_for("h100")))

    def test_loser_stop_is_not_authorized_before_winner_validation(self):
        certificate = {"kind": "gold_cpdag_seed52_speculative_winner_validation", "race_id": protocol.RACE_ID,
                       "stop_authorized": False, "validation_errors": ["incomplete"], "winner": {"role": "h100"}, "loser": protocol.A100}
        live = {**protocol.A100, "status": "RUNNING", "observed_after_winner_validation": True}
        authorization = stop.authorize(certificate, live, "a100")
        self.assertFalse(authorization["authorized"])
        self.assertIsNone(authorization["manual_command_argv"])
        self.assertIn("superseded_by_gold_seed52_shared_selector_v2", authorization["authorization_errors"])

    def test_even_old_fully_valid_certificate_cannot_reenable_stop(self):
        certificate = {
            "kind": "gold_cpdag_seed52_speculative_winner_validation",
            "race_id": protocol.RACE_ID,
            "stop_authorized": True,
            "validation_errors": [],
            "winner": {"role": "h100"},
            "loser": protocol.A100,
        }
        live = {**protocol.A100, "status": "RUNNING",
                "observed_after_winner_validation": True}
        authorization = stop.authorize(certificate, live, "a100")
        self.assertFalse(authorization["authorized"])
        self.assertIsNone(authorization["manual_command_argv"])


if __name__ == "__main__":
    unittest.main()
