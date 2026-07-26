#!/usr/bin/env python3
"""Fail-closed, local A100/TP1 runner for the frozen 192 graph-only CPDAG probe.

This is deliberately a *new* no-premise follow-up.  It never rebuilds the
frozen sample set: every task is derived from the checked-in 192-triplet
manifest, in its frozen original/counterfactual/permutation-control order.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
FROZEN_SOURCE = ROOT / "experiments/rebuttal_20260724/graph_only_validity_probe/pilot_192_frozen/frozen_manifest.json"
REFERENCE_PROBE = ROOT / "analysis/validity_preserving_probe_20260723.py"
FROZEN_SOURCE_SHA256 = "abfbb5e1ffee9dbd28241db71aa5b90ff9740b5356e38a8d44cb96d4f16249e9"
REFERENCE_PROBE_SHA256 = "4f4b6e2bfbda1d6a1e5c9a6dc37e1e87d7a22e2c7418e45ede1ba05ef3458eb2"
MODEL = "Qwen/Qwen3.5-27B"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
MODEL_CONFIG_SHA256 = "f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c"
MODEL_WEIGHT_INDEX_SHA256 = "b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6"
APPROVED_DOWNLOAD_DIR = "/tmp/qwen35-attested-hf-cache"
ARMS = ("original", "counterfactual", "permutation_control")
CAMPAIGN = "qwen35-graph-only-no-premise-a100-tp1-uat-20260726-v3"
SYSTEM_PROMPT = (
    "You are answering a causal query from the supplied CPDAG only. Use no unstated "
    "premise or background facts. Reason from the graph and query, then end with exactly "
    "one line in the form Answer: Yes or Answer: No."
)


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256(path: Path | str) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name("." + path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    os.replace(temporary, path)


def atomic_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name("." + path.name + ".tmp")
    temporary.write_text(value)
    os.replace(temporary, path)


def reference_module():
    spec = importlib.util.spec_from_file_location("frozen_validity_probe", REFERENCE_PROBE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def answer(text: str) -> int | None:
    clean = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    matches = list(re.finditer(r"Answer:\s*(Yes|No)\b", clean, re.I))
    return None if not matches else int(matches[-1].group(1).lower() == "yes")


def query_from_text(text: str) -> str:
    parts = text.split("Hypothesis:", 1)
    if len(parts) != 2 or not parts[1].strip():
        raise ValueError("frozen arm has no hypothesis")
    return parts[1].strip()


def materialized_messages(cpdag: dict, hypothesis: str) -> list[dict[str, Any]]:
    """The entire Turn-2 context: fixed instructions, graph, and query only."""
    user = "CPDAG (JSON):\n" + json.dumps(cpdag, sort_keys=True, separators=(",", ":"))
    user += "\n\nHypothesis/query:\n" + hypothesis
    user += "\n\nAnswer using only the CPDAG."
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]
    assert "Premise:" not in user and "All the statistical relations" not in user
    return messages


def task_id(idx: int, arm: str) -> str:
    return f"frozen-{idx:04d}__{arm}"


def build_manifest() -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    if sha256(FROZEN_SOURCE) != FROZEN_SOURCE_SHA256:
        raise RuntimeError("frozen source manifest hash drift")
    if sha256(REFERENCE_PROBE) != REFERENCE_PROBE_SHA256:
        raise RuntimeError("reference validity-probe source hash drift")
    source = json.loads(FROZEN_SOURCE.read_text())
    if source.get("frozen_arm_order") != list(ARMS) or len(source.get("items", [])) != 192:
        raise RuntimeError("source is not the frozen 192-triplet probe")
    ids = [item.get("idx") for item in source["items"]]
    if len(set(ids)) != 192 or ids != sorted(ids):
        raise RuntimeError("frozen source IDs are not unique, ordered 192 IDs")
    ref = reference_module()
    tasks: list[dict[str, Any]] = []
    prompts: dict[str, list[dict[str, Any]]] = {}
    for item in source["items"]:
        if set(item.get("arms", {})) != set(ARMS):
            raise RuntimeError(f"arm set drift for {item.get('idx')}")
        for arm in ARMS:
            armdata = item["arms"][arm]
            cpdag = armdata.get("cpdag")
            valid, errors, extensions = ref.validate_cpdag(cpdag)
            truth, _ = ref.cpdag_query_truth(cpdag, armdata["text"])
            if not valid or errors or truth != armdata.get("oracle_truth"):
                raise RuntimeError(f"frozen graph/truth validation failed for {item['idx']}/{arm}: {errors}")
            if arm == "counterfactual" and truth == item["original_truth"]:
                raise RuntimeError(f"counterfactual did not flip truth for {item['idx']}")
            if arm == "permutation_control" and truth != item["original_truth"]:
                raise RuntimeError(f"control truth drift for {item['idx']}")
            tid = task_id(item["idx"], arm)
            prompt = materialized_messages(cpdag, query_from_text(armdata["text"]))
            prompts[tid] = prompt
            tasks.append({
                "task_id": tid, "idx": item["idx"], "arm": arm,
                "source_idx": armdata["source_idx"], "counterpart_idx": item["counterpart_idx"],
                "oracle_truth": truth, "original_truth": item["original_truth"],
                "hypothesis": query_from_text(armdata["text"]), "cpdag": cpdag,
                "cpdag_sha256": digest(cpdag), "prompt_sha256": digest(prompt),
                "extension_count": extensions,
            })
    expected_ids = [task_id(item["idx"], arm) for item in source["items"] for arm in ARMS]
    if [task["task_id"] for task in tasks] != expected_ids or len(set(expected_ids)) != 576:
        raise RuntimeError("frozen task order or IDs drift")
    manifest = {
        "campaign": CAMPAIGN, "protocol": "graph_only_valid_cpdag_turn2_no_premise_20260726",
        "status": "FROZEN_BEFORE_MODEL_OUTCOMES",
        "frozen_source": str(FROZEN_SOURCE), "frozen_source_sha256": FROZEN_SOURCE_SHA256,
        "reference_probe": str(REFERENCE_PROBE), "reference_probe_sha256": REFERENCE_PROBE_SHA256,
        "model": {"id": MODEL, "revision": MODEL_REVISION, "config_sha256": MODEL_CONFIG_SHA256,
                  "weight_index_sha256": MODEL_WEIGHT_INDEX_SHA256},
        "decoder": {"seed": 42, "temperature": 0.6, "top_p": 0.95, "max_tokens": 16384,
                    "batch_size": 4, "tensor_parallel_size": 1, "gpu_memory_utilization": 0.80,
                    "enforce_eager": True, "vllm_use_v1": "0"},
        "arm_order": list(ARMS), "retry_policy": {"max_parse_retries": 1, "retry_order": "frozen task order"},
        "expected_triplets": 192, "expected_tasks": 576, "frozen_ids": ids,
        "tasks": tasks, "materialized_prompt_digest": digest(prompts),
    }
    return manifest, prompts


def shard_manifest(num_shards: int, shard_index: int) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    """Select whole frozen triplets by their frozen ordinal, never by arm."""
    if num_shards not in (1, 2) or not 0 <= shard_index < num_shards:
        raise RuntimeError("only deterministic --num-shards 1 or 2 with a valid --shard-index is allowed")
    global_manifest, all_prompts = build_manifest()
    chosen_ids = global_manifest["frozen_ids"][shard_index::num_shards]
    chosen = set(chosen_ids)
    tasks = [task for task in global_manifest["tasks"] if task["idx"] in chosen]
    if len(chosen_ids) * 3 != len(tasks) or [x["task_id"] for x in tasks] != [task_id(idx, arm) for idx in chosen_ids for arm in ARMS]:
        raise RuntimeError("shard assignment split a frozen triplet or changed task order")
    prompts = {task["task_id"]: all_prompts[task["task_id"]] for task in tasks}
    manifest = {**global_manifest,
        "campaign": f"{CAMPAIGN}-shard{shard_index}of{num_shards}",
        "sharding": {"num_shards": num_shards, "shard_index": shard_index,
                     "assignment": "frozen_triplet_ordinal_modulo", "global_manifest_sha256": digest(global_manifest),
                     "global_prompt_digest": digest(all_prompts)},
        "expected_triplets": len(chosen_ids), "expected_tasks": len(tasks), "frozen_ids": chosen_ids,
        "tasks": tasks, "materialized_prompt_digest": digest(prompts)}
    return manifest, prompts


def prepare(out: Path, num_shards: int = 1, shard_index: int = 0) -> dict[str, Any]:
    manifest, prompts = shard_manifest(num_shards, shard_index)
    if out.exists() and any(out.iterdir()):
        existing = out / "frozen_manifest.json"
        if not existing.exists() or json.loads(existing.read_text()).get("materialized_prompt_digest") != manifest["materialized_prompt_digest"]:
            raise RuntimeError("refusing nonempty campaign directory with a different frozen manifest")
    atomic_json(out / "frozen_manifest.json", manifest)
    for tid, prompt in prompts.items():
        atomic_json(out / "materialized_prompts" / f"{tid}.json", prompt)
    atomic_json(out / "preflight.json", {"status": "PASS", "created_utc": now(), "expected_triplets": manifest["expected_triplets"],
                                         "expected_tasks": manifest["expected_tasks"], "no_premise": True,
                                         "sharding": manifest["sharding"],
                                         "frozen_source_sha256": FROZEN_SOURCE_SHA256})
    return manifest


def read_manifest_and_prompts(out: Path) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    actual = json.loads((out / "frozen_manifest.json").read_text())
    shard = actual.get("sharding", {})
    expected, prompts = shard_manifest(shard.get("num_shards"), shard.get("shard_index"))
    if actual != expected:
        raise RuntimeError("campaign manifest is not the deterministic pinned manifest")
    for tid, prompt in prompts.items():
        path = out / "materialized_prompts" / f"{tid}.json"
        if not path.exists() or json.loads(path.read_text()) != prompt:
            raise RuntimeError(f"materialized prompt mismatch: {tid}")
    return actual, prompts


def runtime_gate(args: argparse.Namespace) -> dict[str, Any]:
    required = {"VLLM_USE_V1": "0", "QWEN_ENFORCE_EAGER": "1"}
    observed = {key: os.environ.get(key) for key in required}
    if observed != required:
        raise RuntimeError(f"runtime environment must be exactly {required}, got {observed}")
    if (args.tp, args.gpu_util, args.seed, args.temperature, args.top_p, args.max_tokens, args.batch_size) != (1, .80, 42, .6, .95, 16384, 4):
        raise RuntimeError("A100 UAT decoder/hardware parameters are immutable")
    return {"environment": observed, "tp": args.tp, "gpu_util": args.gpu_util,
            "seed": args.seed, "temperature": args.temperature, "top_p": args.top_p,
            "max_tokens": args.max_tokens, "batch_size": args.batch_size}


def attest_local_model(raw_path: str) -> dict[str, str]:
    path = Path(raw_path)
    if not path.is_absolute() or not path.is_dir() or path.name != MODEL_REVISION:
        raise RuntimeError("--model-path must be an absolute resolved snapshot directory named by the pinned revision")
    config, index = path / "config.json", path / "model.safetensors.index.json"
    if not config.is_file() or not index.is_file() or sha256(config) != MODEL_CONFIG_SHA256 or sha256(index) != MODEL_WEIGHT_INDEX_SHA256:
        raise RuntimeError("local model critical-file hashes do not match the gold-A100 immutable constants")
    return {"resolved_snapshot": str(path), "config_sha256": sha256(config), "weight_index_sha256": sha256(index),
            "download_dir": APPROVED_DOWNLOAD_DIR}


def cache_path(out: Path, task: str, retry: bool = False) -> Path:
    return out / ("raw_retries" if retry else "raw_responses") / f"{task}{'.retry' if retry else ''}.txt"


def get_cached(out: Path, task: str, retry: bool = False) -> str | None:
    path = cache_path(out, task, retry)
    return path.read_text() if path.exists() and path.stat().st_size else None


def write_progress(out: Path, manifest: dict[str, Any]) -> None:
    records = []
    for task in manifest["tasks"]:
        tid = task["task_id"]
        primary = get_cached(out, tid)
        retry = get_cached(out, tid, True)
        selected = retry if retry is not None else primary
        records.append({"task_id": tid, "prediction": answer(selected or ""), "attempts": 2 if retry is not None else (1 if primary is not None else 0)})
    atomic_json(out / "progress.json", {"updated_utc": now(), "completed_raw_tasks": sum(x["attempts"] > 0 for x in records),
                                         "parsed_tasks": sum(x["prediction"] is not None for x in records), "tasks": records})


def receipt(out: Path, stage: str, args: argparse.Namespace) -> None:
    """Require an operator-supplied uploader to leave an auditable S3 receipt."""
    if not args.s3_uri or not args.s3_receipt_hook:
        raise RuntimeError("run requires --s3-uri and --s3-receipt-hook for periodic/final S3 receipts")
    # Ray's zip working-dir materializer does not reliably preserve executable
    # mode bits.  The hook is hash-attested by the worker, so invoke that exact
    # Python source through the pinned runtime interpreter instead of relying
    # on a filesystem execute bit.
    subprocess.run([sys.executable, args.s3_receipt_hook, stage, str(out), args.s3_uri], check=True)
    path = out / "s3_receipts" / f"{stage}.json"
    try:
        value = json.loads(path.read_text())
    except Exception as exc:
        raise RuntimeError(f"missing S3 receipt for {stage}: {exc}") from exc
    required = ("receipt_id", "artifact_manifest_path", "artifact_manifest_sha256", "artifact_root_sha256", "uploaded_artifact_manifest_sha256")
    if value.get("stage") != stage or value.get("status") != "SUCCESS" or value.get("s3_uri") != args.s3_uri or any(not value.get(key) for key in required):
        raise RuntimeError(f"invalid S3 receipt for {stage}")


def run(args: argparse.Namespace) -> int:
    out = Path(args.out).resolve()
    manifest, prompts = read_manifest_and_prompts(out)
    shard = manifest["sharding"]
    if (args.num_shards, args.shard_index) != (shard["num_shards"], shard["shard_index"]):
        raise RuntimeError("CLI shard arguments do not match the prepared shard manifest")
    if args.num_shards == 2 and (f"shard{args.shard_index}of2" not in out.name or f"shard{args.shard_index}of2" not in args.s3_uri):
        raise RuntimeError("two-shard runs require distinct shard-indexed output directories and S3 URIs")
    gate = runtime_gate(args)
    model_attestation = attest_local_model(args.model_path)
    try:
        hardware = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], text=True).splitlines()
    except Exception as exc:
        raise RuntimeError(f"A100 hardware attestation unavailable: {exc}") from exc
    if len(hardware) != 1 or "A100" not in hardware[0].upper():
        raise RuntimeError(f"requires exactly one A100 GPU, got {hardware}")
    config = {"started_utc": now(), "campaign": manifest["campaign"], "sharding": shard, "manifest_sha256": sha256(out / "frozen_manifest.json"),
              "runner_sha256": sha256(Path(__file__)), "model": manifest["model"], "decoder": manifest["decoder"],
              "runtime_gate": gate, "hardware": hardware, "s3_uri": args.s3_uri, "local_model": model_attestation}
    existing = out / "run_config.json"
    if existing.exists() and {k: json.loads(existing.read_text()).get(k) for k in config if k != "started_utc"} != {k: config[k] for k in config if k != "started_utc"}:
        raise RuntimeError("resume run configuration drift")
    atomic_json(existing, config)
    atomic_json(out / "run_status.json", {"status": "RUNNING", "updated_utc": now(), "expected_tasks": manifest["expected_tasks"], "sharding": shard})
    from src.config import ExperimentConfig, ModelConfig
    from src.pipeline import Pipeline
    model = ModelConfig(model_id=model_attestation["resolved_snapshot"], model_revision=MODEL_REVISION, tokenizer_revision=MODEL_REVISION,
                        tensor_parallel_size=1, gpu_memory_utilization=.80, max_model_len=32768,
                        download_dir=APPROVED_DOWNLOAD_DIR, temperature=.6, top_p=.95, trust_remote_code=True, language_model_only=True)
    cfg = ExperimentConfig(model=model, method="structured_enhanced", constrained_decoding=False,
                           output_dir=str(out), name="unused_pipeline_directory", max_tokens_answer=16384,
                           batch_size=4, seed=42)
    pipe = Pipeline(cfg)
    params = pipe._make_params(16384)
    missing = [task for task in manifest["tasks"] if get_cached(out, task["task_id"]) is None]
    for start in range(0, len(missing), 4):
        batch = missing[start:start + 4]
        responses = pipe.llm.chat([prompts[x["task_id"]] for x in batch], sampling_params=params, **pipe._chat_kwargs(None))
        if len(responses) != len(batch):
            raise RuntimeError("vLLM returned a partial batch")
        for task, response in zip(batch, responses):
            atomic_text(cache_path(out, task["task_id"]), response.outputs[0].text)
        write_progress(out, manifest)
        if (start // 4 + 1) % 12 == 0:
            receipt(out, f"periodic-{start + len(batch):04d}", args)
    retry_tasks = [task for task in manifest["tasks"] if answer(get_cached(out, task["task_id"]) or "") is None and get_cached(out, task["task_id"], True) is None]
    for start in range(0, len(retry_tasks), 4):
        batch = retry_tasks[start:start + 4]
        responses = pipe.llm.chat([prompts[x["task_id"]] for x in batch], sampling_params=params, **pipe._chat_kwargs(None))
        if len(responses) != len(batch):
            raise RuntimeError("vLLM returned a partial retry batch")
        for task, response in zip(batch, responses):
            atomic_text(cache_path(out, task["task_id"], True), response.outputs[0].text)
        write_progress(out, manifest)
    finalize(out)
    # Materialize the terminal status before the final durable upload.  If the
    # upload fails, the validator still refuses evidence because the final S3
    # receipt is absent; if it succeeds, the uploaded artifact set contains
    # the same COMPLETE[_SHARD] state that local validation will inspect.
    atomic_json(out / "run_status.json", {"status": "COMPLETE_SHARD" if args.num_shards == 2 else "COMPLETE", "updated_utc": now(), "expected_tasks": manifest["expected_tasks"], "sharding": shard})
    receipt(out, "final", args)
    return 0


def outcome_records(out: Path, manifest: dict[str, Any]) -> list[dict[str, Any]]:
    records = []
    for task in manifest["tasks"]:
        tid = task["task_id"]
        primary, retry = get_cached(out, tid), get_cached(out, tid, True)
        selected = retry if retry is not None else primary
        records.append({**{k: task[k] for k in ("task_id", "idx", "arm", "source_idx", "counterpart_idx", "oracle_truth", "original_truth", "cpdag_sha256", "prompt_sha256")},
                        "prediction": answer(selected or ""), "attempts": 2 if retry is not None else (1 if primary is not None else 0),
                        "raw_path": str(cache_path(out, tid).relative_to(out)) if primary is not None else None,
                        "retry_path": str(cache_path(out, tid, True).relative_to(out)) if retry is not None else None,
                        "raw_sha256": sha256(cache_path(out, tid)) if primary is not None else None,
                        "retry_sha256": sha256(cache_path(out, tid, True)) if retry is not None else None})
    return records


def paired_metrics(records: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    by_idx: dict[int, dict[str, dict[str, Any]]] = defaultdict(dict)
    for record in records:
        by_idx[record["idx"]][record["arm"]] = record
    paired = []
    for idx in sorted(by_idx):
        arms = by_idx[idx]
        if set(arms) != set(ARMS):
            continue
        o, c, p = (arms[x] for x in ARMS)
        if any(x["prediction"] is None for x in (o, c, p)):
            continue
        paired.append({"idx": idx, "original_truth": o["oracle_truth"], "counterfactual_truth": c["oracle_truth"],
                       "direction": f"{o['oracle_truth']}_to_{c['oracle_truth']}",
                       "target_flip": o["prediction"] != c["prediction"],
                       "target_consistent_flip": o["prediction"] == o["oracle_truth"] and c["prediction"] == c["oracle_truth"],
                       "control_flip": o["prediction"] != p["prediction"]})
    def rates(rows: list[dict[str, Any]]) -> dict[str, Any]:
        n = len(rows)
        return {"n": n, "answer_flip_rate": sum(x["target_flip"] for x in rows) / n if n else None,
                "target_consistent_flip_rate": sum(x["target_consistent_flip"] for x in rows) / n if n else None,
                "inappropriate_control_flip_rate": sum(x["control_flip"] for x in rows) / n if n else None}
    splits = {key: rates([x for x in paired if x["direction"] == key]) for key in ("0_to_1", "1_to_0")}
    return {"overall": rates(paired), "target_consistent_direction_splits": splits}, paired


def finalize(out: Path) -> dict[str, Any]:
    manifest, _ = read_manifest_and_prompts(out)
    records = outcome_records(out, manifest)
    complete = len(records) == manifest["expected_tasks"] and len({x["task_id"] for x in records}) == manifest["expected_tasks"] and all(x["prediction"] is not None for x in records)
    metrics, paired = paired_metrics(records)
    atomic_json(out / "outcomes.json", {"completed_utc": now(), "n_tasks": len(records), "outcomes": records})
    is_shard = manifest["sharding"]["num_shards"] == 2
    summary = {"status": "COMPLETE_SHARD_NOT_EVIDENCE" if is_shard and complete and len(paired) == manifest["expected_triplets"] else ("COMPLETE" if complete and len(paired) == 192 else "INCOMPLETE"),
               "expected_triplets": manifest["expected_triplets"], "expected_tasks": manifest["expected_tasks"],
               "complete_triplets": len(paired), "parse_coverage": sum(x["prediction"] is not None for x in records) / manifest["expected_tasks"],
               "paired": metrics, "per_instance": paired, "no_premise": True, "sharding": manifest["sharding"]}
    # This field is intentionally absent on every incomplete outcome set.
    if summary["status"] == "COMPLETE":
        summary["outcome_evidence"] = True
    atomic_json(out / "summary.json", summary)
    return summary


def merge(shard0: Path, shard1: Path, out: Path) -> int:
    """Merge only the two validated complementary shard artifacts."""
    from importlib.util import module_from_spec, spec_from_file_location
    spec = spec_from_file_location("no_premise_validator", ROOT / "analysis/validate_graph_only_validity_no_premise_a100_20260726.py")
    validator = module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(validator)
    if shard0.resolve() == shard1.resolve() or out.resolve() in (shard0.resolve(), shard1.resolve()):
        raise RuntimeError("merge requires two distinct shard directories and a distinct output directory")
    reports = [validator.validate_shard(path, require_complete=True) for path in (shard0.resolve(), shard1.resolve())]
    if any(report["validation_errors"] for report in reports):
        raise RuntimeError("refusing merge of invalid shard: " + json.dumps(reports, sort_keys=True))
    manifests = [json.loads((path / "frozen_manifest.json").read_text()) for path in (shard0, shard1)]
    if [m["sharding"].get("shard_index") for m in manifests] != [0, 1] or any(m["sharding"].get("num_shards") != 2 for m in manifests):
        raise RuntimeError("merge arguments must be shard 0 then shard 1 of the two-shard campaign")
    if manifests[0]["sharding"]["global_manifest_sha256"] != manifests[1]["sharding"]["global_manifest_sha256"] or manifests[0]["sharding"]["global_prompt_digest"] != manifests[1]["sharding"]["global_prompt_digest"]:
        raise RuntimeError("shards do not derive from the exact same frozen global manifest/prompts")
    configs = [json.loads((path / "run_config.json").read_text()) for path in (shard0, shard1)]
    if (configs[0].get("campaign") == configs[1].get("campaign") or configs[0].get("s3_uri") == configs[1].get("s3_uri")
            or any(f"shard{i}of2" not in path.name for i, path in enumerate((shard0, shard1)))):
        raise RuntimeError("merge requires distinct shard campaigns, S3 URIs, and shard-indexed run directories")
    global_manifest, _ = build_manifest()
    if manifests[0]["sharding"]["global_manifest_sha256"] != digest(global_manifest):
        raise RuntimeError("shard global manifest digest does not match the current pinned source derivation")
    outcomes = []
    for directory in (shard0, shard1):
        outcomes.extend(json.loads((directory / "outcomes.json").read_text())["outcomes"])
    by_task = {record["task_id"]: record for record in outcomes}
    if len(by_task) != 576 or set(by_task) != {task["task_id"] for task in global_manifest["tasks"]}:
        raise RuntimeError("shard outcomes are not disjoint and exhaustive frozen 576 task IDs")
    merged = [by_task[task["task_id"]] for task in global_manifest["tasks"]]
    metrics, paired = paired_metrics(merged)
    if len(paired) != 192 or any(record["prediction"] not in (0, 1) for record in merged):
        raise RuntimeError("cannot release merged evidence before all 192 triplets parse")
    if out.exists() and any(out.iterdir()):
        raise RuntimeError("merge output directory must be empty")
    atomic_json(out / "frozen_manifest.json", global_manifest)
    atomic_json(out / "merge_receipt.json", {"created_utc": now(), "shards": [{"path": str(path.resolve()), "manifest_sha256": sha256(path / "frozen_manifest.json"), "outcomes_sha256": sha256(path / "outcomes.json"), "validation": report} for path, report in zip((shard0, shard1), reports)]})
    atomic_json(out / "outcomes.json", {"completed_utc": now(), "n_tasks": 576, "outcomes": merged})
    atomic_json(out / "summary.json", {"status": "COMPLETE_MERGED", "expected_triplets": 192, "expected_tasks": 576,
                                        "complete_triplets": 192, "parse_coverage": 1.0, "paired": metrics,
                                        "per_instance": paired, "no_premise": True, "outcome_evidence": True,
                                        "merged_from_two_a100_tp1_shards": True})
    atomic_json(out / "run_status.json", {"status": "COMPLETE_MERGED", "updated_utc": now(), "expected_tasks": 576})
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    prepared = sub.add_parser("prepare")
    prepared.add_argument("--out", required=True)
    prepared.add_argument("--num-shards", type=int, default=1); prepared.add_argument("--shard-index", type=int, default=0)
    prepared.set_defaults(func=lambda args: (prepare(Path(args.out).resolve(), args.num_shards, args.shard_index), 0)[1])
    runp = sub.add_parser("run")
    runp.add_argument("--out", required=True); runp.add_argument("--s3-uri", required=True); runp.add_argument("--s3-receipt-hook", required=True); runp.add_argument("--model-path", required=True)
    runp.add_argument("--tp", type=int, default=1); runp.add_argument("--gpu-util", type=float, default=.80)
    runp.add_argument("--seed", type=int, default=42); runp.add_argument("--temperature", type=float, default=.6)
    runp.add_argument("--top-p", type=float, default=.95); runp.add_argument("--max-tokens", type=int, default=16384); runp.add_argument("--batch-size", type=int, default=4)
    runp.add_argument("--num-shards", type=int, default=1); runp.add_argument("--shard-index", type=int, default=0)
    runp.set_defaults(func=run)
    final = sub.add_parser("finalize")
    final.add_argument("--out", required=True)
    final.set_defaults(func=lambda args: (finalize(Path(args.out).resolve()), 0)[1])
    merger = sub.add_parser("merge")
    merger.add_argument("--shard0", required=True); merger.add_argument("--shard1", required=True); merger.add_argument("--out", required=True)
    merger.set_defaults(func=lambda args: merge(Path(args.shard0), Path(args.shard1), Path(args.out)))
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
