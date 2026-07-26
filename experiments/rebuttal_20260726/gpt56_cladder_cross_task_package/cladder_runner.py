#!/usr/bin/env python3
"""Resumable, pair-matched Responses runner for one frozen CLADDER cell."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import importlib.metadata
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

from cladder_common import MODELS, PROTOCOL, SPLITS, atomic_json, config_hash, redact, read_jsonl, safe_base_url, sha256_file, utcnow
from cladder_frozen_protocol import (CAUSAL_SCENARIO_TOOL, SYSTEM_BASELINE_TURN1, SYSTEM_BASELINE_TURN2,
    SYSTEM_STRUCTURED_TURN1, SYSTEM_STRUCTURED_TURN2, exact_scenario, final_answer, tool_result)

ROOT = Path(__file__).resolve().parent
MAX_PAIRS_IN_FLIGHT = 64

def code_hashes() -> dict[str, str]:
    return {name: sha256_file(ROOT / name) for name in ("cladder_common.py", "cladder_frozen_protocol.py", "cladder_runner.py")}

def validate_max_pairs_in_flight(value: Any) -> int:
    if isinstance(value, bool):
        raise ValueError(f"max pairs in flight must be an integer from 1 to {MAX_PAIRS_IN_FLIGHT}")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"max pairs in flight must be an integer from 1 to {MAX_PAIRS_IN_FLIGHT}") from error
    if not 1 <= parsed <= MAX_PAIRS_IN_FLIGHT:
        raise ValueError(f"max pairs in flight must be an integer from 1 to {MAX_PAIRS_IN_FLIGHT}")
    return parsed

def require_env() -> tuple[str, str, str]:
    base = os.environ.get("LLM_PROXY_BASE_URL")
    key = os.environ.get("LLM_PROXY_API_KEY") or os.environ.get("API_KEY")
    snapshot = os.environ.get("GPT56_CLADDER_ENDPOINT_SNAPSHOT")
    if not base or not key or not snapshot:
        raise SystemExit("LLM_PROXY_BASE_URL, LLM_PROXY_API_KEY (or API_KEY), and GPT56_CLADDER_ENDPOINT_SNAPSHOT are required")
    return safe_base_url(base), key, snapshot

def get(value: Any, key: str, default: Any = None) -> Any:
    return value.get(key, default) if isinstance(value, dict) else getattr(value, key, default)

def dumped(value: Any) -> Any:
    return value.model_dump() if hasattr(value, "model_dump") else value

def persisted_response(response: Any) -> Any:
    raw = dumped(response)
    text = get(response, "output_text")
    return {**raw, "output_text": text} if isinstance(raw, dict) and isinstance(text, str) else raw

def output_items(response: Any) -> list[Any]:
    return list(get(response, "output", []) or [])

def output_text(response: Any) -> str:
    return get(response, "output_text", "") or ""

def one_call(response: Any) -> dict[str, Any]:
    calls = [item for item in output_items(response) if get(item, "type") == "function_call"]
    if len(calls) != 1 or get(calls[0], "name") != "CausalScenario":
        raise ValueError("structured turn 1 requires exactly one CausalScenario function_call")
    exact_scenario(get(calls[0], "arguments", ""))
    return dumped(calls[0])

class Caller:
    def __init__(self, base: str, key: str, model: str, snapshot: str, state: dict, arm: str, save, client=None):
        if client is None:
            from openai import OpenAI
            client = OpenAI(base_url=base, api_key=key, timeout=480)
        self.client, self.base, self.key, self.model, self.snapshot, self.state, self.arm, self.save = client, base, key, model, snapshot, state, arm, save

    def call(self, turn: int, input_items: list[dict], tools: list[dict] | None = None) -> dict:
        arm = self.state["arms"].setdefault(self.arm, {"status": "running", "turns": {}, "events": []})
        old = arm["turns"].get(str(turn))
        if old and "response" in old:
            return old["response"]
        request = {"model": self.model, "input": input_items, "reasoning": {"effort": "high"},
                   "max_output_tokens": PROTOCOL[f"turn{turn}_max_output_tokens"]}
        if tools is not None:
            request.update({"tools": tools, "tool_choice": PROTOCOL["structured_tool_choice"]})
        attempts = [event for event in arm["events"] if event.get("turn") == turn]
        recovered = False
        for event in attempts:
            if event.get("event") == "request_started":
                event.update({"event": "request_interrupted_unknown_outcome", "recovered_at": utcnow()})
                recovered = True
        if recovered:
            self.save()
        for attempt in range(len(attempts) + 1, 6):
            event = {"timestamp": utcnow(), "event": "request_started", "api": "responses", "turn": turn, "attempt": attempt,
                     "endpoint": self.base, "endpoint_snapshot": self.snapshot, "request": request}
            arm["events"].append(event)
            self.save()
            try:
                response = self.client.responses.create(**request, timeout=480)
                raw = persisted_response(response)
                arm["turns"][str(turn)] = {"request": request, "response": raw, "saved_at": utcnow()}
                event.update({"event": "response", "response_id": get(response, "id"), "response_model": get(response, "model"), "received_at": utcnow()})
                self.save()
                return raw
            except Exception as error:
                event.update({"event": "request_error", "error_type": type(error).__name__, "error": redact(str(error), self.key), "received_at": utcnow()})
                self.save()
                if attempt < 5:
                    time.sleep((1, 2.2, 4.4, 8.6)[attempt - 1])
        raise ConnectionError("transport failure after 5 attempts")

def execute_arm(caller: Caller, arm: str, example: dict) -> None:
    state = caller.state["arms"].setdefault(arm, {"status": "running", "turns": {}, "events": []})
    user = example["input"]
    if arm == "baseline":
        first = caller.call(1, [{"role": "system", "content": SYSTEM_BASELINE_TURN1}, {"role": "user", "content": user}])
        materialized = output_text(first)
        second = caller.call(2, [{"role": "system", "content": SYSTEM_BASELINE_TURN2}, {"role": "user", "content": user},
                                 {"role": "user", "content": "First-turn working (treat as fallible working, not new evidence):\n" + materialized}])
    else:
        first = caller.call(1, [{"role": "system", "content": SYSTEM_STRUCTURED_TURN1}, {"role": "user", "content": user}], [CAUSAL_SCENARIO_TOOL])
        call = one_call(first)
        scenario = exact_scenario(call["arguments"])
        materialized = tool_result(scenario)
        second = caller.call(2, [{"role": "system", "content": SYSTEM_STRUCTURED_TURN2}, {"role": "user", "content": user},
            call, {"type": "function_call_output", "call_id": call.get("call_id"), "output": materialized}])
    final = output_text(second)
    state.update({"status": "complete", "completed_at": utcnow(), "materialized_analysis": materialized, "final_text": final, "prediction": final_answer(final)})
    caller.save()

def registry_examples(manifest: Path) -> tuple[list[dict], str, dict]:
    registry_path, freeze_path = manifest.parent / "manifest_registry.json", manifest.parent / "dataset_freeze.json"
    if not registry_path.is_file() or not freeze_path.is_file():
        raise SystemExit("fail closed: manifests/dataset_freeze.json and manifest_registry.json are required; run cladder_freeze.py")
    registry, freeze = json.loads(registry_path.read_text()), json.loads(freeze_path.read_text())
    entry = registry.get("manifests", {}).get(manifest.name)
    digest = sha256_file(manifest)
    if not entry or entry.get("sha256") != digest or registry.get("dataset_freeze_sha256") != sha256_file(freeze_path):
        raise SystemExit("fail closed: manifest is not registered against the frozen dataset")
    split, stage = entry.get("split"), entry.get("stage")
    if split not in SPLITS or stage not in {"smoke", "full"} or entry.get("n_examples") != (30 if stage == "smoke" else 300):
        raise SystemExit("manifest is not one of the preregistered 30/300 CLADDER cells")
    rows, seen = read_jsonl(manifest), set()
    required = {"example_id", "split", "source_index", "question_id", "query_type", "num_variables", "gold_label", "background", "given_info", "question_text", "input", "input_sha256", "interleaving_order"}
    for row in rows:
        if set(row) < required or row["example_id"] in seen or row["split"] != split or row["gold_label"] not in (0, 1):
            raise SystemExit("invalid manifest row identity binding")
        if hashlib.sha256(row["input"].encode()).hexdigest() != row["input_sha256"]:
            raise SystemExit("manifest prompt SHA mismatch")
        seen.add(row["example_id"])
    if len(rows) != entry["n_examples"] or abs(sum(row["interleaving_order"] == "BS" for row in rows) - sum(row["interleaving_order"] == "SB" for row in rows)) > 1:
        raise SystemExit("manifest count or arm order is invalid")
    return rows, digest, entry

def run_example(example: dict, output: Path, base: str, key: str, snapshot: str, model: str, retry_errors: bool) -> Path:
    checkpoint = output / "checkpoints" / (example["example_id"] + ".json")
    state = json.loads(checkpoint.read_text()) if checkpoint.exists() else {"example": example, "arms": {}}
    if state.get("example") != example:
        raise RuntimeError("checkpoint example drift")
    save = lambda: atomic_json(checkpoint, state)
    order = {"BS": ("baseline", "structured"), "SB": ("structured", "baseline")}[example["interleaving_order"]]
    for arm in order:
        old = state["arms"].get(arm, {})
        if old.get("status") == "complete" or old.get("terminal_protocol_error") or (old.get("status") == "transport_error" and not retry_errors):
            continue
        try:
            execute_arm(Caller(base, key, model, snapshot, state, arm, save), arm, example)
        except (ValueError, json.JSONDecodeError) as error:
            state["arms"].setdefault(arm, {}).update({"status": "protocol_error", "terminal_protocol_error": True, "error": redact(str(error), key), "failed_at": utcnow()})
            save()
        except Exception as error:
            state["arms"].setdefault(arm, {}).update({"status": "transport_error", "error": redact(str(error), key), "failed_at": utcnow()})
            save()
    return checkpoint

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--model", required=True, choices=MODELS)
    parser.add_argument("--output", required=True)
    parser.add_argument("--retry-errors", action="store_true")
    parser.add_argument("--max-pairs-in-flight", type=validate_max_pairs_in_flight, default=1)
    args = parser.parse_args()
    base, key, snapshot = require_env()
    manifest = Path(args.manifest)
    examples, manifest_hash, entry = registry_examples(manifest)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    expected = {"protocol_config_sha256": config_hash(), "manifest_sha256": manifest_hash, "model": args.model,
        "model_sha256": hashlib.sha256(args.model.encode()).hexdigest(), "endpoint": base, "endpoint_snapshot": snapshot,
        "endpoint_snapshot_sha256": hashlib.sha256(snapshot.encode()).hexdigest(), "max_pairs_in_flight": args.max_pairs_in_flight}
    runfile = output / "run.json"
    prior = json.loads(runfile.read_text()) if runfile.exists() else None
    if prior and any(prior.get(key) != value for key, value in expected.items()):
        raise SystemExit("refusing resume: provenance drift")
    if not prior:
        try: sdk_version = importlib.metadata.version("openai")
        except importlib.metadata.PackageNotFoundError: raise SystemExit("openai package is required; install requirements.txt")
        atomic_json(runfile, {**expected, "created_at": utcnow(), "n_examples": len(examples), "split": entry["split"], "stage": entry["stage"],
            "protocol": PROTOCOL, "tool_choice_mode": "forced_name", "python": sys.version, "openai_sdk": sdk_version, "code_prompt_schema_sha256": code_hashes()})
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.max_pairs_in_flight) as pool:
        list(pool.map(lambda item: run_example(item, output, base, key, snapshot, args.model, args.retry_errors), examples))
    atomic_json(output / "results.json", {"run": json.loads(runfile.read_text()), "generated_at": utcnow(),
        "examples": [json.loads(path.read_text()) for path in sorted((output / "checkpoints").glob("*.json"))]})

if __name__ == "__main__":
    main()
