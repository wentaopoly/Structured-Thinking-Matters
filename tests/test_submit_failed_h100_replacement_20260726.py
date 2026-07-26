import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/submit_failed_h100_replacement_20260726.py"
SPEC = importlib.util.spec_from_file_location("failed_h100_replacement", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class FailedH100ReplacementTests(unittest.TestCase):
    def args(self, *extra):
        return MODULE.parse_args(
            [
                "--logical-key", "structured_enhanced:42:0",
                "--campaign", "replacement-test-001",
                "--address", "http://127.0.0.1:18265",
                "--target-cluster", "BLCR",
                "--target-namespace", "demo-nmlp-3cs",
                "--working-dir", "/tmp/frozen-bundle",
                *extra,
            ]
        )

    def test_whitelist_has_exact_authoritative_source_ids(self):
        self.assertEqual(
            MODULE.FAILED_SOURCE_IDS[("structured_enhanced", 42, 0)],
            "raysubmit_rDdrn1AKYzU1KZir",
        )
        self.assertEqual(
            MODULE.FAILED_SOURCE_IDS[("baseline_enhanced", 52, 3)],
            "raysubmit_Q35H100S03V5CB52",
        )
        with self.assertRaisesRegex(SystemExit, "not an authorized"):
            MODULE.parse_logical_key("baseline_enhanced:42:0")
        with self.assertRaisesRegex(SystemExit, "exactly"):
            MODULE.parse_logical_key("structured_enhanced:42")
        with self.assertRaises(SystemExit):
            MODULE.parse_args([
                "--logical-key", "structured_enhanced:42:0",
                "--logical-key", "baseline_enhanced:52:0",
                "--campaign", "replacement-test-001",
                "--address", "http://127.0.0.1:18265",
                "--target-cluster", "BLCR",
                "--target-namespace", "demo-nmlp-3cs",
                "--working-dir", "/tmp/frozen-bundle",
            ])

    def test_priority_key_is_the_seed42_structured_shard0_recovery(self):
        self.assertEqual(
            MODULE.PRIORITY_LOGICAL_KEY, ("structured_enhanced", 42, 0)
        )
        args = self.args("--dry-run")
        payload = MODULE.build_payload(
            args, MODULE.PRIORITY_LOGICAL_KEY, Path("/tmp/frozen-bundle")
        )
        self.assertTrue(payload["replacement"]["priority_selected"])
        self.assertTrue(payload["jobs"][0]["priority"])

    def test_hash_attestation_rejects_wrong_full_or_shard_hash(self):
        with tempfile.TemporaryDirectory() as temporary:
            bundle = Path(temporary)
            full_path = bundle / "datasets/corr2cause/test.csv"
            shard_path = (
                bundle
                / "datasets/corr2cause_shards/attested_fullid_weighted4/shard_00.csv"
            )
            full_path.parent.mkdir(parents=True)
            shard_path.parent.mkdir(parents=True)
            full_path.write_text("full")
            shard_path.write_text("shard")
            with patch.object(MODULE, "sha256", return_value="wrong"):
                with self.assertRaisesRegex(SystemExit, "full dataset"):
                    MODULE.verify_local_hashes(bundle, 0)
            with patch.object(
                MODULE,
                "sha256",
                side_effect=[MODULE.FULL_DATASET_SHA256, "wrong"],
            ):
                with self.assertRaisesRegex(SystemExit, "shard-00"):
                    MODULE.verify_local_hashes(bundle, 0)

    def test_command_keeps_h100_and_frozen_runtime_with_s3_wait(self):
        args = self.args("--submission-id", "raysubmit_Replacement42", "--dry-run")
        key = MODULE.PRIORITY_LOGICAL_KEY
        payload = MODULE.build_payload(args, key, Path("/tmp/frozen-bundle"))
        command = MODULE.build_command(args, payload)
        self.assertIn("--submission-id", command)
        self.assertEqual(command[command.index("--submission-id") + 1], "raysubmit_Replacement42")
        resources = json.loads(command[command.index("--entrypoint-resources") + 1])
        self.assertEqual(resources, {"accelerator_type:H100": 0.001})
        metadata = payload["jobs"][0]["metadata"]
        self.assertTrue(all(isinstance(value, str) for value in metadata.values()))
        self.assertEqual(metadata["source_driver"], "none")
        runtime = payload["jobs"][0]["runtime_env"]["env_vars"]
        self.assertEqual(runtime["QWEN_VLLM_SPEC"], "vllm==0.19.1")
        self.assertEqual(runtime["QWEN_S3_STRICT"], "1")
        self.assertEqual(runtime["QWEN_EXPECTED_SHARD_SHA256"], MODULE.SHARD_SHA256[0])
        self.assertIn("/tmp/.structured-thinking-s3.env", command[-1])
        self.assertNotIn("stop", " ".join(command).lower())
        payload["jobs"][0]["metadata"]["bad"] = None
        with self.assertRaisesRegex(SystemExit, "metadata values"):
            MODULE.build_command(args, payload)

    def test_existing_campaign_only_allows_exact_idempotent_dry_run(self):
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = Path(temporary)
            bundle = temporary_path / "bundle"
            bundle.mkdir()
            manifests = temporary_path / "manifests"
            args = self.args("--dry-run")
            args.working_dir = str(bundle)
            key = MODULE.PRIORITY_LOGICAL_KEY
            payload = MODULE.build_payload(args, key, bundle.resolve())
            manifest = manifests / f"{args.campaign}.failed-h100-replacement.launch.json"
            MODULE.atomic_json(manifest, payload)
            with patch.object(MODULE, "MANIFEST_DIR", manifests), patch.object(
                MODULE, "verify_local_hashes"
            ):
                self.assertEqual(MODULE.main([
                    "--logical-key", "structured_enhanced:42:0",
                    "--campaign", args.campaign,
                    "--address", args.address,
                    "--target-cluster", args.target_cluster,
                    "--target-namespace", args.target_namespace,
                    "--working-dir", str(bundle),
                    "--dry-run",
                ]), 0)
                with self.assertRaisesRegex(SystemExit, "already exists"):
                    MODULE.main([
                        "--logical-key", "structured_enhanced:42:0",
                        "--campaign", args.campaign,
                        "--address", args.address,
                        "--target-cluster", args.target_cluster,
                        "--target-namespace", args.target_namespace,
                        "--working-dir", str(bundle),
                    ])

    def test_remote_zip_mode_uses_kubectl_exec_argv_without_a_shell(self):
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = Path(temporary)
            kubeconfig = temporary_path / "kubeconfig"
            kubeconfig.write_text("apiVersion: v1\n")
            local_zip = temporary_path / "frozen-bundle.zip"
            with zipfile.ZipFile(local_zip, "w") as archive:
                archive.writestr("bundle/marker.txt", "attested")
            args = self.args(
                "--address", MODULE.REMOTE_RAY_ADDRESS,
                "--remote-zip-submit",
                "--remote-kubeconfig", str(kubeconfig),
                "--remote-namespace", "demo-nmlp-3cs",
                "--remote-head-pod", "ray-head-0",
                "--remote-zip", "/tmp/frozen-bundle.zip",
                "--local-zip", str(local_zip),
                "--s3-env-wait-seconds", "0",
            )
            package = MODULE.local_package_attestation(args)
            payload = MODULE.build_payload(
                args, MODULE.PRIORITY_LOGICAL_KEY, Path("/tmp/frozen-bundle"), package
            )
            command = MODULE.build_command(args, payload)
            self.assertEqual(
                command[:10],
                [
                    "kubectl", "--kubeconfig", str(kubeconfig), "--namespace",
                    "demo-nmlp-3cs", "exec", "ray-head-0", "--", "ray", "job",
                ],
            )
            self.assertEqual(command[command.index("--address") + 1], MODULE.REMOTE_RAY_ADDRESS)
            self.assertEqual(command[command.index("--working-dir") + 1], "/tmp/frozen-bundle.zip")
            self.assertNotIn("sh", command)
            self.assertNotIn("-lc", command)
            self.assertEqual(payload["transport"]["local_package"]["sha256"], MODULE.sha256(local_zip))
            self.assertEqual(
                payload["transport"]["remote_package"]["sha256"], MODULE.sha256(local_zip)
            )
            self.assertTrue(all(
                isinstance(value, str) for value in payload["jobs"][0]["metadata"].values()
            ))

    def test_remote_zip_rejects_dangerous_path_and_invalid_local_archive(self):
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = Path(temporary)
            kubeconfig = temporary_path / "kubeconfig"
            kubeconfig.write_text("apiVersion: v1\n")
            invalid_zip = temporary_path / "not-a-zip.zip"
            invalid_zip.write_text("not a zip")
            common = [
                "--address", MODULE.REMOTE_RAY_ADDRESS,
                "--remote-zip-submit", "--remote-kubeconfig", str(kubeconfig),
                "--remote-namespace", "demo-nmlp-3cs", "--remote-head-pod", "ray-head-0",
                "--local-zip", str(invalid_zip), "--s3-env-wait-seconds", "0",
            ]
            with self.assertRaises(SystemExit):
                self.args(*common, "--remote-zip", "/tmp/package.zip;touch-bad")
            args = self.args(*common, "--remote-zip", "/tmp/package.zip")
            with self.assertRaisesRegex(SystemExit, "valid .zip"):
                MODULE.local_package_attestation(args)

    def test_remote_zip_dry_run_prints_argv_without_submitting(self):
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = Path(temporary)
            bundle = temporary_path / "bundle"
            bundle.mkdir()
            kubeconfig = temporary_path / "kubeconfig"
            kubeconfig.write_text("apiVersion: v1\n")
            local_zip = temporary_path / "frozen-bundle.zip"
            with zipfile.ZipFile(local_zip, "w") as archive:
                archive.writestr("bundle/marker.txt", "attested")
            manifests = temporary_path / "manifests"
            argv = [
                "--logical-key", "structured_enhanced:42:0",
                "--campaign", "replacement-remote-dry-001",
                "--address", MODULE.REMOTE_RAY_ADDRESS,
                "--target-cluster", "BLCR",
                "--target-namespace", "demo-nmlp-3cs",
                "--working-dir", str(bundle),
                "--remote-zip-submit", "--remote-kubeconfig", str(kubeconfig),
                "--remote-namespace", "demo-nmlp-3cs",
                "--remote-head-pod", "ray-head-0",
                "--remote-zip", "/tmp/frozen-bundle.zip",
                "--local-zip", str(local_zip), "--dry-run",
            ]
            with patch.object(MODULE, "MANIFEST_DIR", manifests), patch.object(
                MODULE, "verify_local_hashes"
            ), patch.object(MODULE.subprocess, "run") as submit, patch("builtins.print") as printed:
                self.assertEqual(MODULE.main(argv), 0)
            submit.assert_not_called()
            output = json.loads(printed.call_args.args[0])
            self.assertEqual(output["command"][0], "kubectl")
            self.assertEqual(output["command"][output["command"].index("--working-dir") + 1], "/tmp/frozen-bundle.zip")
            self.assertFalse(manifests.exists())

    def test_failed_submit_does_not_claim_a_submission_id(self):
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = Path(temporary)
            bundle = temporary_path / "bundle"
            bundle.mkdir()
            manifests = temporary_path / "manifests"
            argv = [
                "--logical-key", "structured_enhanced:42:0",
                "--campaign", "replacement-failure-001",
                "--address", "http://127.0.0.1:18265",
                "--target-cluster", "BLCR",
                "--target-namespace", "demo-nmlp-3cs",
                "--working-dir", str(bundle),
            ]
            result = MODULE.subprocess.CompletedProcess(
                args=["ray"], returncode=1, stdout="raysubmit_NotActuallySubmitted"
            )
            with patch.object(MODULE, "MANIFEST_DIR", manifests), patch.object(
                MODULE, "verify_local_hashes"
            ), patch.object(MODULE.subprocess, "run", return_value=result):
                self.assertEqual(MODULE.main(argv), 1)
            manifest = json.loads(next(manifests.glob("*.launch.json")).read_text())
            record = manifest["jobs"][0]
            self.assertEqual(record["submit_status"], "FAILED")
            self.assertIsNone(record["submission_id"])
            self.assertIn("raysubmit_NotActuallySubmitted", record["submit_output_tail"])


if __name__ == "__main__":
    unittest.main()
