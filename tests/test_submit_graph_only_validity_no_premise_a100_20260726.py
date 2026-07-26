import importlib.util
import json
import shutil
import stat
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


submit = load("submit_graph_only_a100", ROOT / "scripts/submit_graph_only_validity_no_premise_a100_20260726.py")
worker = load("graph_only_a100_worker", ROOT / "scripts/ray_graph_only_validity_no_premise_a100_worker_20260726.py")


def write_attested_zip(path: Path, *, omit: str | None = None, tamper: str | None = None, prefix: str = ""):
    """Make a root-layout archive from the real audited source bytes."""
    with zipfile.ZipFile(path, "w") as archive:
        for relative in submit.REQUIRED_BUNDLE_PATHS:
            if relative == omit:
                continue
            source = ROOT / relative
            if relative == tamper:
                info = zipfile.ZipInfo(prefix + relative)
                info.external_attr = (0o100755 << 16) if relative == submit.RECEIPT_HOOK else (0o100644 << 16)
                archive.writestr(info, b"tampered")
            else:
                archive.write(source, prefix + relative)


class SubmitGraphOnlyA100Tests(unittest.TestCase):
    def setup_args(self, directory: Path, *extra, archive_kwargs=None):
        kubeconfig = directory / "kubeconfig"; kubeconfig.write_text("apiVersion: v1\n")
        archive = directory / "bundle.zip"
        write_attested_zip(archive, **(archive_kwargs or {}))
        return submit.parse_args([
            "--campaign", "graph-only-test-shard0of2", "--submission-id", "raysubmit_GraphOnlyShard0",
            "--s3-uri", "s3://approved-bucket/graph-only-test-shard0of2", "--num-shards", "2", "--shard-index", "0",
            "--remote-kubeconfig", str(kubeconfig), "--remote-namespace", "uat-nmlp", "--remote-head-pod", "ray-head-0",
            "--remote-zip", "/tmp/frozen-graph-only.zip", "--local-zip", str(archive),
            "--working-dir", str(ROOT), *extra,
        ])

    def attest(self, args):
        hashes = submit.verify_bundle(ROOT)
        return hashes, submit.package_attestation(args, ROOT, hashes)

    def test_remote_zip_argv_is_a100_root_bound_single_shard_and_never_shell(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = self.setup_args(Path(temporary)); hashes, package = self.attest(args)
            payload = submit.build_payload(args, ROOT, hashes, package)
            command = submit.build_command(args, payload)
            self.assertEqual(command[:10], ["kubectl", "--kubeconfig", args.remote_kubeconfig, "--namespace", "uat-nmlp", "exec", "ray-head-0", "--", "ray", "job"])
            self.assertNotIn("sh", command); self.assertNotIn("-lc", command); self.assertNotIn("stop", " ".join(command).lower())
            resources = json.loads(command[command.index("--entrypoint-resources") + 1])
            self.assertEqual(resources, {"accelerator_type:A100": 0.001})
            self.assertEqual(command[command.index("--working-dir") + 1], args.remote_zip)
            self.assertIn("python", command); self.assertIn(submit.WORKER, command)
            self.assertIn("--receipt-hook-sha256", command)
            self.assertNotIn("--s3-receipt-hook", command)
            runtime = payload["job"]["runtime_env"]["env_vars"]
            self.assertEqual(runtime["QWEN_UV_PYTHON"], "3.11")
            self.assertEqual(runtime["QWEN_VLLM_SPEC"], "vllm==0.19.1")
            self.assertEqual(runtime["QWEN_TRANSFORMERS_SPEC"], "transformers==5.8.0")
            self.assertEqual((runtime["QWEN_ENFORCE_EAGER"], runtime["VLLM_USE_V1"]), ("1", "0"))
            self.assertEqual((runtime["CC"], runtime["CXX"]), (submit.CC, submit.CXX))
            metadata = payload["job"]["metadata"]
            self.assertTrue(all(isinstance(value, str) for value in metadata.values()))
            self.assertEqual(metadata["remote_package_sha256"], package["sha256"])
            self.assertEqual(metadata["receipt_hook_sha256"], hashes[submit.RECEIPT_HOOK])
            self.assertEqual(metadata["s3_artifacts_sha256"], hashes[submit.S3_ARTIFACTS])
            self.assertNotIn("PROJ_S3_SECRET_ACCESS_KEY", json.dumps(metadata))
            self.assertEqual(payload["transport"]["remote_package"]["unpack_root"], "zip_root")
            self.assertEqual(package["verified_members"], hashes)

    def test_zip_missing_tampered_or_nested_required_member_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary); hashes = submit.verify_bundle(ROOT)
            for kwargs, message in (
                ({"omit": submit.WORKER}, "working-dir root"),
                ({"tamper": submit.RUNNER}, "SHA mismatch"),
                ({"prefix": "Structured-Thinking-Matters/"}, "working-dir root"),
            ):
                args = self.setup_args(directory, archive_kwargs=kwargs)
                with self.assertRaisesRegex(SystemExit, message):
                    submit.package_attestation(args, ROOT, hashes)

    def test_hook_must_be_fixed_regular_file_and_hash_bound(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary); clone = directory / "clone"
            for relative in submit.REQUIRED_BUNDLE_PATHS:
                target = clone / relative; target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, target)
            hook = clone / submit.RECEIPT_HOOK
            hook.unlink(); hook.mkdir()
            with self.assertRaisesRegex(SystemExit, "required file"):
                submit.verify_bundle(clone)
            fixed = directory / "hook.py"; fixed.write_text("x"); fixed.chmod(0o755)
            expected_hook_hash = worker.sha256(fixed)
            fixed.write_text("changed after hash attestation")
            with patch.object(worker, "RECEIPT_HOOK", fixed):
                with self.assertRaisesRegex(RuntimeError, "SHA-256 mismatch"):
                    worker.attest_receipt_hook(expected_hook_hash)
            with self.assertRaises(SystemExit):
                worker.parse_args(["--out", "out", "--s3-uri", "s3://bucket/run", "--s3-receipt-hook", "/wrong", "--num-shards", "2", "--shard-index", "1", "--receipt-hook-sha256", "0" * 64])

    def test_parser_rejects_multiple_keys_and_nonunique_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            with self.assertRaises(SystemExit): self.setup_args(directory, "--shard-index", "1")
            with self.assertRaises(SystemExit): self.setup_args(directory, "--s3-uri", "s3://approved-bucket/not-this-campaign")
            with self.assertRaises(SystemExit): self.setup_args(directory, "--campaign", "graph-only-test-shard1of2")

    def test_existing_manifest_only_accepts_exact_idempotent_dry_run(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary); manifests = directory / "manifests"; args = self.setup_args(directory)
            hashes, package = self.attest(args); payload = submit.build_payload(args, ROOT, hashes, package)
            submit.atomic_json(manifests / f"{args.campaign}.graph-only-a100.launch.json", payload)
            argv = [
                "--campaign", args.campaign, "--submission-id", args.submission_id, "--s3-uri", args.s3_uri,
                "--num-shards", "2", "--shard-index", "0", "--remote-kubeconfig", args.remote_kubeconfig,
                "--remote-namespace", args.remote_namespace, "--remote-head-pod", args.remote_head_pod,
                "--remote-zip", args.remote_zip, "--local-zip", args.local_zip, "--working-dir", str(ROOT), "--dry-run",
            ]
            with patch.object(submit, "MANIFEST_DIR", manifests):
                self.assertEqual(submit.main(argv), 0)
                changed = list(argv); changed[changed.index("--submission-id") + 1] = "raysubmit_Different"
                with self.assertRaisesRegex(SystemExit, "already exists"): submit.main(changed)


class GraphOnlyWorkerTests(unittest.TestCase):
    def test_private_s3_file_requires_exact_mode_and_allowed_keys(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "s3.env"; path.write_text("PROJ_S3_REGION=eu-west-1\n"); path.chmod(0o644)
            with self.assertRaisesRegex(RuntimeError, "0600"): worker.load_private_s3_env(str(path))
            path.chmod(0o600); worker.load_private_s3_env(str(path)); self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            path.write_text("UNRELATED_SECRET=nope\n")
            with self.assertRaisesRegex(RuntimeError, "unapproved"): worker.load_private_s3_env(str(path))

    def test_cached_snapshot_is_local_and_hash_attested_then_passed_to_runner(self):
        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary) / "cache"; snapshot = cache / "models--Qwen--Qwen3.5-27B" / "snapshots" / worker.MODEL_REVISION
            snapshot.mkdir(parents=True); (snapshot / "config.json").write_text("config"); (snapshot / "model.safetensors.index.json").write_text("index")
            with patch.object(worker, "sha256", side_effect=[worker.MODEL_CONFIG_SHA256, worker.MODEL_WEIGHT_INDEX_SHA256]):
                resolved = worker.resolve_cached_snapshot(str(cache), worker.MODEL_REVISION)
            self.assertEqual(resolved, snapshot.resolve())
            args = worker.parse_args(["--out", "out", "--s3-uri", "s3://bucket/run", "--receipt-hook-sha256", "0" * 64, "--num-shards", "2", "--shard-index", "1"])
            argv = worker.build_runner_argv(args, resolved)
            self.assertEqual(argv[argv.index("--model-path") + 1], str(snapshot.resolve()))
            self.assertEqual(argv[argv.index("--s3-receipt-hook") + 1], str(worker.RECEIPT_HOOK))
            self.assertNotIn("sh", argv); self.assertNotIn("-lc", argv)

    def test_toolchain_is_exact_and_executable(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            cc = root / "cc"; cxx = root / "cxx"
            for path in (cc, cxx):
                path.write_text("#!/bin/sh\n")
                path.chmod(0o755)
            with (
                patch.object(worker, "CC", cc),
                patch.object(worker, "CXX", cxx),
                patch.dict(worker.os.environ, {"CC": str(cc), "CXX": str(cxx)}, clear=False),
            ):
                worker.attest_toolchain()
                worker.os.environ["CC"] = str(root / "wrong")
                with self.assertRaisesRegex(RuntimeError, "approved executable"):
                    worker.attest_toolchain()


if __name__ == "__main__":
    unittest.main()
