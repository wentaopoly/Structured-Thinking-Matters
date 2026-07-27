import importlib.util
import json
import tempfile
import unittest
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec); assert spec.loader; spec.loader.exec_module(module)
    return module
runner = load("factorial", "scripts/ray_seed62_turn2_factorial_h100_20260727.py")
validator = load("factorial_validator", "analysis/validate_seed62_turn2_factorial_h100_20260727.py")
cross_validator = load("factorial_cross_validator", "analysis/validate_seed62_turn2_factorial_crosscluster_20260727.py")
strict_collector = load("factorial_strict_collector", "analysis/validate_seed62_factorial_collected_shard_20260727.py")
preflight = load("factorial_preflight", "scripts/preflight_seed62_turn2_factorial_h100_20260727.py")
blcr_submit = load("factorial_blcr_submit", "scripts/submit_seed62_turn2_factorial_blcr_h100_20260727.py")
petko_submit = load("factorial_petko_submit", "scripts/submit_seed62_turn2_factorial_petko_h100_20260727.py")

class Seed62FactorialTests(unittest.TestCase):
    def setUp(self):
        self.base = ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62"
        self.data = ROOT / "datasets/corr2cause/test.csv"; self.oracle = ROOT / "analysis/oracle_cpdag_id.json"
    def prepared(self, shard):
        manifest, messages = runner.preflight(self.base / "results.json", self.base / "frozen_plan.json", self.data, self.oracle, expected_source_sha256=runner.base.sha256(self.base / "results.json"), expected_plan_sha256=runner.base.sha256(self.base / "frozen_plan.json"), expected_source_validation_sha256=runner.base.sha256(ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json"), source_validation=ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json", model_path="/pinned/fc05daec18b0a78c049392ed2e771dde82bdf654", model_revision="fc05daec18b0a78c049392ed2e771dde82bdf654", decoder={"seed":62,"batch_size":4,"tensor_parallel_size":1,"temperature":.6,"top_p":.95,"top_k":0,"min_p":0,"max_tokens_answer":16384})
        return runner.materialize_shard(manifest, messages, shard, 2)
    def materialize_complete(self, directory, shard, actual_model_identity=False):
        manifest, messages = self.prepared(shard); runner.base.write(directory / "frozen_manifest.json", manifest)
        if actual_model_identity:
            manifest["model"]["config_sha256"]="f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c"
            manifest["model"]["weight_index_sha256"]="b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6"
            runner.base.write(directory / "frozen_manifest.json", manifest)
        labels = [item["label"] for item in manifest["selected"]]; available = [item["predicted_available"] for item in manifest["selected"]]
        answers, attempts = {}, {}
        for arm in runner.ARMS:
            answers[arm] = [label if arm.startswith("gold_graph") or present else None for label, present in zip(labels, available)]
            attempts[arm] = [1 if arm.startswith("gold_graph") or present else 0 for present in available]
        records=[]
        for i, item in enumerate(manifest["selected"]):
            raw={arm: ("Answer: Yes" if answers[arm][i] == 1 else "Answer: No" if answers[arm][i] == 0 else None) for arm in runner.ARMS}
            records.append({"idx":item["idx"],"label":item["label"],"predicted_graph_prompt_available":available[i],"message_sha256":item["message_sha256"],"answers":{arm:answers[arm][i] for arm in runner.ARMS},"raw":raw,"attempts":{arm:attempts[arm][i] for arm in runner.ARMS}})
        runner.base.write(directory / "results.json", {"records":records}); runner.base.write(directory / "summary.json", runner.report(labels, available, answers, attempts))
        return manifest, messages
    def attest_runtime(self, directory, fingerprint, driver, cuda="12.8"):
        manifest=json.loads((directory/"frozen_manifest.json").read_text())
        manifest["runtime_fingerprint"]=fingerprint
        runner.base.write(directory/"frozen_manifest.json",manifest)
        runner.base.write(directory/"blcr_bootstrap_attestation.json",{
            "accelerator":"H100",
            "runtime_fingerprint":fingerprint,
            "model_revision":"fc05daec18b0a78c049392ed2e771dde82bdf654",
            "runner_sha256":"7be03e8143b3ca1b46d9b4337cf9fab256d8a90e9b9be6c783cc48228e1c18b9",
            "validator_sha256":"a22a0bf67895459789238e48d409b9bc40f7a4a71a9802e09161277048863624",
            "receipt_hook_sha256":"b407dec4db7dee25334232bfb58e20e9739b93db5a3f9a7f312a0faca2044fb3",
            "runtime":{"toolchain":{"CC":"/usr/bin/gcc","cc_version":"gcc 11.4.0","CXX":"/usr/bin/g++","cxx_version":"g++ 11.4.0"},"hardware":[f"NVIDIA H100 80GB HBM3, {driver}, 81559 MiB"],"vllm":"0.19.1","transformers":"5.8.0","python":"3.11.13 (main, test)","cuda":cuda}
        })
    def collection_spec(self, root, out, shard, submission, s3):
        receipt_dir=out/"s3_receipts"; receipt_dir.mkdir(exist_ok=True)
        artifacts=[]
        for relative in ("frozen_manifest.json","results.json","summary.json","blcr_bootstrap_attestation.json"):
            path=out/relative
            artifacts.append({"path":relative,"sha256":strict_collector._sha256(path),"size_bytes":path.stat().st_size})
        artifact_manifest={"stage":"final","created_utc":"2026-07-27T00:00:00Z","artifacts":artifacts,"root_sha256":strict_collector._digest(artifacts)}
        runner.base.write(receipt_dir/"final.artifacts.json",artifact_manifest)
        receipt={"stage":"final","status":"SUCCESS","s3_uri":s3,"artifact_manifest_path":"s3_receipts/final.artifacts.json","artifact_manifest_sha256":strict_collector._sha256(receipt_dir/"final.artifacts.json"),"uploaded_artifact_manifest_sha256":strict_collector._sha256(receipt_dir/"final.artifacts.json"),"artifact_root_sha256":strict_collector._digest(artifacts),"artifact_count":len(artifacts)}
        runner.base.write(receipt_dir/"final.json",receipt)
        launch=root/f"launch-{shard}.json"; ray=root/f"ray-{shard}.json"; observation=root/f"runtime-{shard}.json"; capture=root/f"capture-{shard}.json"
        source_hashes={"scripts/ray_seed62_turn2_factorial_h100_20260727.py":"7be03e8143b3ca1b46d9b4337cf9fab256d8a90e9b9be6c783cc48228e1c18b9","analysis/validate_seed62_turn2_factorial_h100_20260727.py":"a22a0bf67895459789238e48d409b9bc40f7a4a71a9802e09161277048863624","scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py":"b407dec4db7dee25334232bfb58e20e9739b93db5a3f9a7f312a0faca2044fb3"}
        runner.base.write(launch,{"status":"SUBMITTED","request":{"submission_id":submission,"s3_uri":s3,"shard":{"shard_index":shard}},"package":{"sha256":strict_collector.PACKAGE_SHA256,"verified_members":{"src/cladder.py":strict_collector.CLADDER_SHA256,**source_hashes}},"source_hashes":source_hashes})
        runner.base.write(ray,{"submission_id":submission,"status":"SUCCEEDED","exit_code":0})
        runner.base.write(observation,{"observed_utc":"2026-07-27T00:00:00Z","effective_runtime":{"engine":"V1","execution_mode":"eager","vllm_version":"0.19.1","cuda_graphs_enabled":False,"tensor_parallel_size":1},"evidence_scope":{"outcome_evidence":False,"outcome_metrics_inspected":False},"ray_log_source":{"submission_id":submission}})
        runner.base.write(capture,{"transport":"s3_get","s3_uri":s3,"object_uri":s3+"/s3_receipts/final.json","downloaded_receipt_sha256":strict_collector._sha256(receipt_dir/"final.json"),"retrieved_utc":"2026-07-27T00:01:00Z"})
        return {"launch_manifest":str(launch),"ray_terminal_json":str(ray),"receipt":str(receipt_dir/"final.json"),"runtime_observation":str(observation),"remote_receipt_capture":str(capture),"expected_submission_id":submission,"expected_s3_uri":s3,"expected_shard_index":shard}
    def test_shards_cover_exact_order_and_keep_four_arms_together(self):
        m0, messages0 = self.prepared(0); m1, messages1 = self.prepared(1)
        self.assertEqual(m0["ordered_ids"] + m1["ordered_ids"], m0["global_ordered_ids"])
        self.assertFalse(set(m0["ordered_ids"]) & set(m1["ordered_ids"]))
        self.assertEqual((m0["arms"]["counts"], m1["arms"]["counts"]), ({"predicted_graph__with_premise":62,"predicted_graph__no_premise":62,"gold_graph__with_premise":64,"gold_graph__no_premise":64}, {"predicted_graph__with_premise":60,"predicted_graph__no_premise":60,"gold_graph__with_premise":64,"gold_graph__no_premise":64}))
        self.assertNotIn("Premise:", messages0["gold_graph__no_premise"][0][1]["content"])
        self.assertIn("Question:", messages1["gold_graph__with_premise"][0][1]["content"])
    def test_only_merged_two_shards_produces_outcome_evidence(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw); one=root/"one"; two=root/"two"; one.mkdir(); two.mkdir(); self.materialize_complete(one,0); self.materialize_complete(two,1)
            one_check = validator.validate_shard(one,self.data,self.oracle)
            self.assertTrue(one_check["shard_valid"])
            self.assertFalse(one_check["outcome_evidence"])
            merged=validator.merge([one,two],self.data,self.oracle)
            self.assertTrue(merged["outcome_evidence"]); self.assertEqual(merged["n"],128)
            self.assertEqual(merged["merged_summary"]["interaction"]["accuracy_difference_in_differences"],0.0)
    def test_crosscluster_merge_preserves_different_driver_fingerprints(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw); one=root/"one"; two=root/"two"; one.mkdir(); two.mkdir()
            self.materialize_complete(one,0,True); self.materialize_complete(two,1,True)
            self.attest_runtime(one,"fingerprint-a","550.54.15")
            self.attest_runtime(two,"fingerprint-b","570.86.15")
            specs=[self.collection_spec(root,one,0,"job-0","s3://b/run-0"),self.collection_spec(root,two,1,"job-1","s3://b/run-1")]
            merged=cross_validator.merge([one,two],self.data,self.oracle,specs)
            self.assertTrue(merged["outcome_evidence"])
            self.assertNotEqual(merged["per_shard_runtime_attestations"][0]["full_runtime_fingerprint"],merged["per_shard_runtime_attestations"][1]["full_runtime_fingerprint"])
            self.assertEqual(merged["per_shard_runtime_attestations"][0]["normalized_contract_sha256"],merged["per_shard_runtime_attestations"][1]["normalized_contract_sha256"])
    def test_crosscluster_merge_rejects_runtime_contract_drift(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw); one=root/"one"; two=root/"two"; one.mkdir(); two.mkdir()
            self.materialize_complete(one,0,True); self.materialize_complete(two,1,True)
            self.attest_runtime(one,"fingerprint-a","550.54.15")
            self.attest_runtime(two,"fingerprint-b","570.86.15",cuda="12.7")
            specs=[self.collection_spec(root,one,0,"job-0","s3://b/run-0"),self.collection_spec(root,two,1,"job-1","s3://b/run-1")]
            merged=cross_validator.merge([one,two],self.data,self.oracle,specs)
            self.assertFalse(merged["outcome_evidence"])
            self.assertIn("cross_shard_normalized_runtime_contract_mismatch",merged["validation_errors"])
    def test_crosscluster_merge_rejects_compiler_substring_in_untrusted_field(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw); one=root/"one"; two=root/"two"; one.mkdir(); two.mkdir()
            self.materialize_complete(one,0,True); self.materialize_complete(two,1,True)
            self.attest_runtime(one,"fingerprint-a","550.54.15")
            self.attest_runtime(two,"fingerprint-b","570.86.15")
            attestation=json.loads((two/"blcr_bootstrap_attestation.json").read_text())
            attestation["runtime"]["toolchain"]["cc_version"]="gcc 12.2.0"
            attestation["runtime"]["toolchain"]["cxx_version"]="g++ 12.2.0"
            attestation["runtime"]["toolchain"]["untrusted_note"]="expected 11.4"
            runner.base.write(two/"blcr_bootstrap_attestation.json",attestation)
            specs=[self.collection_spec(root,one,0,"job-0","s3://b/run-0"),self.collection_spec(root,two,1,"job-1","s3://b/run-1")]
            merged=cross_validator.merge([one,two],self.data,self.oracle,specs)
            self.assertFalse(merged["outcome_evidence"])
            self.assertIn("shard_1:compiler_series_mismatch",merged["validation_errors"])
    def test_crosscluster_merge_requires_two_strict_collection_specs(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw); one=root/"one"; two=root/"two"; one.mkdir(); two.mkdir()
            value=cross_validator.merge([one,two],self.data,self.oracle,[])
            self.assertFalse(value["outcome_evidence"])
            self.assertEqual(value["validation_errors"],["exactly_two_shards_and_collection_specs_required"])
    def test_strict_collector_binds_launch_receipt_tree_and_artifacts(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw); out=root/"out"; out.mkdir()
            self.materialize_complete(out,1,True); self.attest_runtime(out,"fingerprint-b","570.86.15")
            s3="s3://approved-bucket/seed62-turn2-factorial-20260727-v2-petko-h100-shard1of2"
            spec=self.collection_spec(root,out,1,"job-1",s3)
            value=strict_collector.validate(launch_manifest=Path(spec["launch_manifest"]),ray_terminal_json=Path(spec["ray_terminal_json"]),receipt_path=Path(spec["receipt"]),runtime_observation_path=Path(spec["runtime_observation"]),remote_receipt_capture_path=Path(spec["remote_receipt_capture"]),artifact_dir=out,expected_submission_id="job-1",expected_s3_uri=s3,expected_shard_index=1)
            self.assertTrue(value["shard_valid"],value["validation_errors"])
            (out/"summary.json").write_text("{}\n")
            tampered=strict_collector.validate(launch_manifest=Path(spec["launch_manifest"]),ray_terminal_json=Path(spec["ray_terminal_json"]),receipt_path=Path(spec["receipt"]),runtime_observation_path=Path(spec["runtime_observation"]),remote_receipt_capture_path=Path(spec["remote_receipt_capture"]),artifact_dir=out,expected_submission_id="job-1",expected_s3_uri=s3,expected_shard_index=1)
            self.assertFalse(tampered["shard_valid"])
            self.assertIn("artifact_content_mismatch:summary.json",tampered["validation_errors"])
    def test_strict_collector_rejects_non_utc_remote_capture_timestamp(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw); out=root/"out"; out.mkdir()
            self.materialize_complete(out,0,True); self.attest_runtime(out,"fingerprint-a","550.54.15")
            spec=self.collection_spec(root,out,0,"job-0","s3://b/run-0")
            capture=json.loads(Path(spec["remote_receipt_capture"]).read_text())
            capture["retrieved_utc"]="2026-07-27T02:00:00+02:00"
            runner.base.write(Path(spec["remote_receipt_capture"]),capture)
            value=strict_collector.validate(launch_manifest=Path(spec["launch_manifest"]),ray_terminal_json=Path(spec["ray_terminal_json"]),receipt_path=Path(spec["receipt"]),runtime_observation_path=Path(spec["runtime_observation"]),remote_receipt_capture_path=Path(spec["remote_receipt_capture"]),artifact_dir=out,expected_submission_id="job-0",expected_s3_uri="s3://b/run-0",expected_shard_index=0)
            self.assertFalse(value["shard_valid"])
            self.assertIn("remote_final_receipt_capture_invalid",value["validation_errors"])
    def test_strict_collector_rejects_missing_launch_and_runtime_source_hashes(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw); out=root/"out"; out.mkdir()
            self.materialize_complete(out,0,True); self.attest_runtime(out,"fingerprint-a","550.54.15")
            attestation=json.loads((out/"blcr_bootstrap_attestation.json").read_text())
            del attestation["runner_sha256"]
            runner.base.write(out/"blcr_bootstrap_attestation.json",attestation)
            spec=self.collection_spec(root,out,0,"job-0","s3://b/run-0")
            launch=json.loads(Path(spec["launch_manifest"]).read_text())
            del launch["source_hashes"]["scripts/ray_seed62_turn2_factorial_h100_20260727.py"]
            runner.base.write(Path(spec["launch_manifest"]),launch)
            value=strict_collector.validate(launch_manifest=Path(spec["launch_manifest"]),ray_terminal_json=Path(spec["ray_terminal_json"]),receipt_path=Path(spec["receipt"]),runtime_observation_path=Path(spec["runtime_observation"]),remote_receipt_capture_path=Path(spec["remote_receipt_capture"]),artifact_dir=out,expected_submission_id="job-0",expected_s3_uri="s3://b/run-0",expected_shard_index=0)
            self.assertFalse(value["shard_valid"])
            self.assertIn("launch_source_hash_mismatch:scripts/ray_seed62_turn2_factorial_h100_20260727.py",value["validation_errors"])
            self.assertIn("runtime_runner_sha256_not_pinned",value["validation_errors"])
    def test_portable_validator_accepts_inaccessible_worker_paths_but_pinned_hashes(self):
        with tempfile.TemporaryDirectory() as raw:
            out=Path(raw); self.materialize_complete(out,0,True)
            frozen=json.loads((out/"frozen_manifest.json").read_text())
            frozen["source"]["results"]="/worker/ray/session/results.json"
            frozen["source"]["plan"]="/worker/ray/session/frozen_plan.json"
            frozen["source"]["validation"]="/worker/ray/session/source_validation.json"
            frozen["model"]["path"]="/worker/cache/pinned-model"
            runner.base.write(out/"frozen_manifest.json",frozen)
            check=strict_collector.portable_validate_shard(out,self.data,self.oracle)
            self.assertTrue(check["shard_valid"],check["validation_errors"])
    def test_strict_collector_rejects_empty_manifest_and_decoder_drift(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw); out=root/"out"; out.mkdir()
            self.materialize_complete(out,0,True); self.attest_runtime(out,"fingerprint-a","550.54.15")
            spec=self.collection_spec(root,out,0,"job-0","s3://b/run-0")
            frozen=json.loads((out/"frozen_manifest.json").read_text()); frozen["decoder"]["temperature"]=0.7
            runner.base.write(out/"frozen_manifest.json",frozen)
            runner.base.write(out/"s3_receipts/final.artifacts.json",{})
            receipt=json.loads((out/"s3_receipts/final.json").read_text())
            receipt["artifact_manifest_sha256"]=strict_collector._sha256(out/"s3_receipts/final.artifacts.json")
            receipt["uploaded_artifact_manifest_sha256"]=receipt["artifact_manifest_sha256"]
            receipt["artifact_root_sha256"]=strict_collector._digest([])
            receipt["artifact_count"]=0
            runner.base.write(out/"s3_receipts/final.json",receipt)
            capture=json.loads(Path(spec["remote_receipt_capture"]).read_text())
            capture["downloaded_receipt_sha256"]=strict_collector._sha256(out/"s3_receipts/final.json")
            runner.base.write(Path(spec["remote_receipt_capture"]),capture)
            value=strict_collector.validate(launch_manifest=Path(spec["launch_manifest"]),ray_terminal_json=Path(spec["ray_terminal_json"]),receipt_path=Path(spec["receipt"]),runtime_observation_path=Path(spec["runtime_observation"]),remote_receipt_capture_path=Path(spec["remote_receipt_capture"]),artifact_dir=out,expected_submission_id="job-0",expected_s3_uri="s3://b/run-0",expected_shard_index=0)
            self.assertFalse(value["shard_valid"])
            self.assertIn("artifact_manifest_not_nonempty_object",value["validation_errors"])
            self.assertIn("frozen_decoder_mismatch",value["validation_errors"])
    def test_local_gate_requires_all_non_outcome_operational_proofs(self):
        now = datetime(2026, 7, 27, tzinfo=timezone.utc)
        attestation={"created_utc":"2026-07-27T00:00:00Z","submission_mode":"immediate","physical_h100":{"idle_count":1,"all_target_gpus_h100":True},"logical_ray":{"idle_gpu_count":1,"placement_group_demand_present":False},"runtime":{"model_revision":"fc05daec18b0a78c049392ed2e771dde82bdf654","model_config_sha256":"f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c","model_weight_index_sha256":"b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6","tp":1,"compiler":"gcc","compiler_version":"13.2","vllm_version":"0.19.1","cuda_version":"12.8","fingerprint":"same-runtime"},"candidate":{"campaign":"c","job_id":"j","output_prefix":"s3://b/p","ray_job_absent":True,"output_prefix_empty":True}}
        self.assertEqual(preflight.validate(attestation,"c","j","s3://b/p",now=now),[])
        queued=json.loads(json.dumps(attestation));queued["submission_mode"]="queue_for_next_h100";queued["physical_h100"]={"capacity_count":3,"all_target_gpus_h100":True};queued["logical_ray"]={"gpu_total":4,"idle_gpu_count":0,"placement_group_demand_present":True}
        self.assertEqual(preflight.validate(queued,"c","j","s3://b/p",now=now),[])
        attestation["candidate"]["ray_job_absent"]=False
        self.assertIn("ray_job_id_not_absent",preflight.validate(attestation,"c","j","s3://b/p",now=now))
    def test_blcr_contract_attests_remote_zip_and_requests_generic_h100(self):
        self.assertIn("scripts/ray_seed62_turn2_factorial_blcr_h100_bootstrap_20260727.py",blcr_submit.REQUIRED)
        self.assertIn("analysis/validate_seed62_turn2_factorial_h100_20260727.py",blcr_submit.REQUIRED)
        self.assertNotIn("worker-",(ROOT/"scripts/submit_seed62_turn2_factorial_blcr_h100_20260727.py").read_text())
    def test_petko_dry_run_binds_unknown_head_to_explicit_allowlist_and_never_executes(self):
        campaign="seed62-turn2-petko-h100-shard1of2"; submission="raysubmit_PetkoShard1"
        s3=f"s3://approved-bucket/{campaign}"
        with tempfile.TemporaryDirectory() as raw:
            directory=Path(raw); archive=directory/"bundle.zip"; gate=directory/"gate.json"; manifest=directory/"launch.json"
            hashes={item:petko_submit.sha256(ROOT/item) for item in petko_submit.REQUIRED}
            with zipfile.ZipFile(archive,"w") as output:
                for item in petko_submit.REQUIRED: output.write(ROOT/item,item)
            package_sha=petko_submit.sha256(archive)
            gate.write_text(json.dumps({"created_utc":datetime.now(timezone.utc).isoformat(),"passed":True,"submission_mode":"immediate",
                "gate":{"operational_attestation_fresh":True,"physical_h100_idle":True,"logical_ray_idle":True,"compiler_runtime":True,"ray_job_id_absent":True,"output_prefix_empty":True},
                "candidate":{"campaign":campaign,"job_id":submission,"output_prefix":s3},"validation_errors":[],"scheduling_outcome_metrics_used":False,
                "remote_zip":{"path":"/tmp/petko-seed62.zip","sha256":package_sha,"present":True},
                "target":{"cluster":"petko","namespace":"demo-nmlp-3cs","head_pod":petko_submit.PETKO_HEAD_POD,"head_pod_allowlist":[petko_submit.PETKO_HEAD_POD],"ray_address":"http://127.0.0.1:8265"}}))
            argv=["--campaign",campaign,"--submission-id",submission,"--s3-uri",s3,"--shard-index","1","--gate",str(gate),"--local-zip",str(archive),"--remote-zip","/tmp/petko-seed62.zip","--kubeconfig","/opaque/petko.kubeconfig","--namespace","demo-nmlp-3cs","--head-pod",petko_submit.PETKO_HEAD_POD,"--head-pod-allowlist",petko_submit.PETKO_HEAD_POD,"--manifest",str(manifest)]
            with mock.patch.object(petko_submit.subprocess,"run") as remote:
                self.assertEqual(petko_submit.main(argv),0); remote.assert_not_called()
            payload=json.loads(manifest.read_text())
            self.assertEqual(payload["status"],"DRY_RUN_LOCAL_ONLY")
            self.assertEqual(payload["request"]["shard"],{"num_shards":2,"shard_index":1,"start":64,"stop_exclusive":128})
            self.assertEqual(payload["job"]["resources"],{"accelerator_type:H100":0.001,"num_gpus":1,"num_cpus":8})
            self.assertEqual(payload["target"]["head_pod"],petko_submit.PETKO_HEAD_POD)
            self.assertTrue(payload["target"]["no_worker_or_node_pod_pin"])
            self.assertNotIn("/opaque/petko.kubeconfig",manifest.read_text())
            with self.assertRaises(SystemExit): petko_submit.main(argv)
    def test_petko_gate_rejects_remote_zip_or_head_allowlist_drift(self):
        args=SimpleNamespace(campaign="seed62-turn2-petko-h100-shard1of2",submission_id="raysubmit_PetkoShard1",s3_uri="s3://approved-bucket/seed62-turn2-petko-h100-shard1of2",remote_zip="/tmp/petko.zip",head_pod=petko_submit.PETKO_HEAD_POD,head_pod_allowlist=[petko_submit.PETKO_HEAD_POD])
        gate={"created_utc":datetime.now(timezone.utc).isoformat(),"passed":True,"submission_mode":"immediate","gate":{"operational_attestation_fresh":True,"physical_h100_idle":True,"logical_ray_idle":True,"compiler_runtime":True,"ray_job_id_absent":True,"output_prefix_empty":True},"candidate":{"campaign":args.campaign,"job_id":args.submission_id,"output_prefix":args.s3_uri},"validation_errors":[],"scheduling_outcome_metrics_used":False,"remote_zip":{"path":args.remote_zip,"sha256":"a"*64,"present":True},"target":{"cluster":"petko","namespace":"demo-nmlp-3cs","head_pod":args.head_pod,"head_pod_allowlist":args.head_pod_allowlist,"ray_address":"http://127.0.0.1:8265"}}
        petko_submit.validate_gate(gate,args,{"sha256":"a"*64})
        gate["remote_zip"]["present"]=False
        with self.assertRaises(SystemExit): petko_submit.validate_gate(gate,args,{"sha256":"a"*64})
        self.assertEqual((petko_submit.SHARD_INDEX,petko_submit.SHARD_START,petko_submit.SHARD_STOP),(1,64,128))
    def test_collection_templates_match_current_validators_and_exact_pair(self):
        directory=ROOT/"experiments/rebuttal_20260726/gold_cpdag_decomposition"
        launch_template=json.loads((directory/"seed62-h100-turn2-factorial-20260727.launch.template.json").read_text())
        self.assertEqual(launch_template["input_and_code_sha256"]["crosscluster_merger"],strict_collector._sha256(ROOT/"analysis/validate_seed62_turn2_factorial_crosscluster_20260727.py"))
        self.assertEqual(launch_template["input_and_code_sha256"]["strict_collected_shard_validator"],strict_collector._sha256(ROOT/"analysis/validate_seed62_factorial_collected_shard_20260727.py"))
        generic=json.loads((directory/"seed62-factorial-collection-spec.template.json").read_text())
        required={"launch_manifest","ray_terminal_json","receipt","runtime_observation","remote_receipt_capture","expected_submission_id","expected_s3_uri","expected_shard_index"}
        self.assertTrue(required.issubset(generic))
        specs=[
            json.loads((directory/"seed62-factorial-shard0-blcr-v2.collection-spec.prepared.json").read_text()),
            json.loads((directory/"seed62-factorial-shard1-petko-v2.collection-spec.prepared.json").read_text()),
        ]
        self.assertEqual([spec["expected_shard_index"] for spec in specs],[0,1])
        self.assertEqual([spec["expected_submission_id"] for spec in specs],["raysubmit_Seed62T2FactBLCR0V2","raysubmit_Seed62T2FactPetko1V2"])
if __name__ == "__main__": unittest.main()
