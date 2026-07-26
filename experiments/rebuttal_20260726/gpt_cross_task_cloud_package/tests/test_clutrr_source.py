from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from _contract import PACKAGE_ROOT, package_module


class FrozenSourceContractTests(unittest.TestCase):
    def test_frozen_dev_manifest_binds_raw_csv_metadata_and_official_commit(self):
        source = package_module("clutrr_source")
        manifest = PACKAGE_ROOT / "data" / "manifests" / "clutrr_dev.json"
        result = source.validate_frozen_artifacts(manifest)
        self.assertEqual(result["mode"], "dev")
        self.assertEqual(result["n_items"], 64)
        self.assertEqual(result["official_commit"], source.OFFICIAL_SOURCE_COMMIT)

    def test_tampered_manifest_is_rejected_before_campaign(self):
        source = package_module("clutrr_source")
        original = PACKAGE_ROOT / "data" / "manifests" / "clutrr_dev.json"
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / "data"
            manifests = data / "manifests"
            raw = data / "raw"
            manifests.mkdir(parents=True)
            raw.mkdir()
            payload = json.loads(original.read_text())
            payload[0]["answer"] = "father"
            (manifests / "clutrr_dev.json").write_text(json.dumps(payload))
            with self.assertRaises(source.OfficialSourceError):
                source.validate_frozen_artifacts(manifests / "clutrr_dev.json")

    def test_generation_configuration_and_safe_yaml_boundary_are_explicit(self):
        source = package_module("clutrr_source")
        config = source.deterministic_generation_config("full")
        self.assertEqual(config["n_examples"], 320)
        self.assertEqual(config["seed"], 20260726)
        environment = {"EXISTING": "kept"}
        child = source.generation_subprocess_environment(environment, mode="dev")
        self.assertEqual(environment, {"EXISTING": "kept"})
        self.assertEqual(child["PYTHONHASHSEED"], "20260726")
        with self.assertRaises(source.OfficialSourceError):
            source.deterministic_generation_config("training")
        with self.assertRaises(source.OfficialSourceError):
            source.require_official_commit("wrong")

        class SafeYaml:
            @staticmethod
            def safe_load(stream):
                return {"stream": stream}

        self.assertEqual(
            source.load_yaml_compat(SafeYaml, "payload"),
            {"stream": "payload"},
        )


if __name__ == "__main__":
    unittest.main()
