from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


submit = load("submit_graph_only_blcr_a100", ROOT / "scripts/submit_graph_only_validity_no_premise_blcr_a100_20260726.py")
bootstrap = load("graph_only_blcr_a100_bootstrap", ROOT / "scripts/ray_graph_only_validity_no_premise_blcr_a100_bootstrap_20260726.py")


def write_attested_zip(path: Path, *, tamper: str | None = None):
    with zipfile.ZipFile(path, "w") as archive:
        for relative in submit.REQUIRED_BUNDLE_PATHS:
            archive.write(ROOT / relative, relative) if relative != tamper else archive.writestr(relative, b"tampered")


class BlcrSupervisorTests(unittest.TestCase):
    def args(self, directory: Path, *extra, allow_download: bool = True):
        kubeconfig = directory / "kubeconfig"; kubeconfig.write_text("apiVersion: v1\n")
        archive = directory / "bundle.zip"; write_attested_zip(archive)
        argv = [
            "--campaign", "qwen35-graph-only-20260726-blcr-a100-shard1of2", "--submission-id", "raysubmit_BlcrGraphShard1",
            "--s3-uri", "s3://approved-bucket/qwen35-graph-only-20260726-blcr-a100-shard1of2",
            "--remote-kubeconfig", str(kubeconfig), "--remote-namespace", submit.BLCR_NAMESPACE,
            "--remote-head-pod", submit.BLCR_HEAD_POD,
            "--remote-zip", "/tmp/blcr-graph-only.zip", "--local-zip", str(archive), "--working-dir", str(ROOT),
            "--a100-resource", "accelerator_type:A100=0.001", "--cc", "/usr/bin/gcc", "--cxx", "/usr/bin/g++",
        ]
        if allow_download:
            argv.append("--allow-pinned-model-download")
        return submit.parse_args([*argv, *extra])

    def test_dry_run_contract_is_blcr_a100_pinned_and_no_control_argv(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = self.args(Path(temporary), "--dry-run")
            hashes = submit.verify_bundle(ROOT); package = submit.package_attestation(args, hashes)
            payload = submit.build_payload(args, hashes, package); command = submit.build_command(args, payload)
            self.assertEqual(payload["request"]["shard"], {"num_shards": 2, "shard_index": 1, "tag": "shard1of2"})
            self.assertEqual(payload["request"]["target"]["cluster"], "blcr")
            self.assertEqual(payload["job"]["resources"], {"accelerator_type:A100": .001, "num_gpus": 1, "num_cpus": 8})
            self.assertEqual((payload["job"]["runtime_env"]["env_vars"]["CC"], payload["job"]["runtime_env"]["env_vars"]["CXX"]), ("/usr/bin/gcc", "/usr/bin/g++"))
            self.assertEqual(payload["job"]["metadata"]["cc_version_requirement"], "GCC 11.4 series via --version")
            self.assertEqual((payload["job"]["runtime_env"]["env_vars"]["VLLM_USE_V1"], payload["job"]["runtime_env"]["env_vars"]["QWEN_ENFORCE_EAGER"]), ("0", "1"))
            self.assertIn("--allow-pinned-model-download", command)
            self.assertNotIn("sh", command); self.assertNotIn("-lc", command)
            self.assertFalse(any("stop" in item.lower() or "cancel" in item.lower() for item in command))
            self.assertEqual(package["verified_members"], hashes)
            self.assertNotIn("PROJ_S3_SECRET_ACCESS_KEY", json.dumps(payload))

    def test_dry_run_requires_all_explicit_blcr_controls_and_zip_members_are_attested(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            with self.assertRaises(SystemExit):
                self.args(directory, allow_download=False)  # the opt-in flag is intentionally absent
            args = self.args(directory, "--dry-run")
            bad = directory / "bad.zip"; write_attested_zip(bad, tamper=submit.RUNNER)
            args.local_zip = str(bad)
            with self.assertRaisesRegex(SystemExit, "SHA mismatch"):
                submit.package_attestation(args, submit.verify_bundle(ROOT))
            with self.assertRaises(SystemExit):
                self.args(directory, "--remote-namespace", "uat-nmlp")
            with self.assertRaises(SystemExit):
                self.args(directory, "--remote-head-pod", "other-ray-head")
            with self.assertRaises(SystemExit):
                self.args(directory, "--a100-resource", "GPU=1")


class BlcrBootstrapTests(unittest.TestCase):
    def test_prepare_runs_before_bootstrap_attestation_is_written(self):
        source = (ROOT / "scripts/ray_graph_only_validity_no_premise_blcr_a100_bootstrap_20260726.py").read_text()
        prepare_call = source.index('subprocess.run([sys.executable, str(RUNNER), "prepare"')
        attestation_write = source.index('atomic_json(Path(args.out) / "blcr_bootstrap_attestation.json"')
        self.assertLess(prepare_call, attestation_write)

    def test_cache_miss_never_downloads_without_opt_in_and_download_is_pinned(self):
        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary) / "cache"
            with patch.object(bootstrap, "MODEL_CACHE", cache):
                with self.assertRaisesRegex(RuntimeError, "without --allow"):
                    bootstrap.resolve_or_download_snapshot(False)
                snapshot = cache / "models--Qwen--Qwen3.5-27B" / "snapshots" / bootstrap.MODEL_REVISION
                snapshot.mkdir(parents=True); (snapshot / "config.json").write_text("config")
                (snapshot / "model.safetensors.index.json").write_text("index")
                with patch.object(bootstrap, "sha256", side_effect=[bootstrap.MODEL_CONFIG_SHA256, bootstrap.MODEL_WEIGHT_INDEX_SHA256]):
                    resolved, downloaded = bootstrap.resolve_or_download_snapshot(False)
                self.assertEqual(resolved, snapshot.resolve()); self.assertFalse(downloaded)

    def test_system_gcc_paths_and_114_series_are_attested(self):
        completed = SimpleNamespace(stdout="gcc (GCC) 11.4.0\n")
        with patch.dict(bootstrap.os.environ, {"CC": "/usr/bin/gcc", "CXX": "/usr/bin/g++"}, clear=False), \
             patch.object(Path, "is_file", return_value=True), patch.object(bootstrap.os, "access", return_value=True), \
             patch.object(bootstrap.subprocess, "run", return_value=completed) as invoked:
            result = bootstrap.attest_system_toolchain()
        self.assertEqual((result["CC"], result["CXX"]), ("/usr/bin/gcc", "/usr/bin/g++"))
        self.assertEqual(invoked.call_count, 2)

    def test_runner_argv_cannot_change_a100_tp1_eager_decoder_contract(self):
        args = SimpleNamespace(out="out", s3_uri="s3://bucket/campaign-blcr-a100-shard1of2")
        argv = bootstrap.build_runner_argv(args, Path("/tmp/qwen35-attested-hf-cache/snapshots") / bootstrap.MODEL_REVISION)
        self.assertEqual((argv[argv.index("--tp") + 1], argv[argv.index("--gpu-util") + 1], argv[argv.index("--seed") + 1]), ("1", "0.80", "42"))
        self.assertEqual((argv[argv.index("--num-shards") + 1], argv[argv.index("--shard-index") + 1]), ("2", "1"))


if __name__ == "__main__":
    unittest.main()
