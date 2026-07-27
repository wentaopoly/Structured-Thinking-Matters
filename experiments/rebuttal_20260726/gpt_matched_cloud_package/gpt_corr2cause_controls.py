#!/usr/bin/env python3
"""Run frozen Corr2Cause API controls with an append-only raw event ledger.

No API credentials are written to disk.  A started request with no durable
outcome is explicitly recorded as unknown on resume and consumes one of five
logical-attempt slots; it is never silently replayed as if it had not happened.
"""
from __future__ import annotations
import argparse, concurrent.futures, hashlib, importlib.metadata, json, os, sys, threading, time
from pathlib import Path

from gpt_control_freeze import balanced, full
from gpt_control_protocol import (ARMS_AUTO_FORCED, ARMS_PROSE, MAX_ATTEMPTS, direct_request, parse_structured_turn1, prose_turn1_request, prose_turn2_request, structured_turn1_request, structured_turn2_request)
from gpt_matched_common import MODELS, atomic_json, canonical, redact, safe_base_url, sha256_file, utcnow
from gpt_matched_runner import final_answer

ROOT = Path(__file__).resolve().parent
DEFAULT_MANIFEST = ROOT / "manifests" / "corr2cause_full.jsonl"
MAX_IN_FLIGHT = 64

def response_dict(response):
    raw = response.model_dump() if hasattr(response, "model_dump") else response
    if not isinstance(raw, dict): raise ValueError("Responses API returned a non-object response")
    text = getattr(response, "output_text", raw.get("output_text"))
    return {**raw, "output_text": text} if isinstance(text, str) else raw

class Ledger:
    """Single-writer append-only JSONL journal, safe for threaded workers."""
    def __init__(self, path: Path):
        self.path, self.lock = path, threading.Lock()
        self.events = []
        if path.exists():
            with path.open(encoding="utf-8") as handle:
                self.events = [json.loads(line) for line in handle if line.strip()]

    def append(self, event: dict) -> None:
        with self.lock:
            encoded = (canonical({"sequence": len(self.events) + 1, "at": utcnow(), **event}) + "\n").encode()
            with open(self.path, "ab", buffering=0) as handle:
                handle.write(encoded); handle.flush(); os.fsync(handle.fileno())
            self.events.append(json.loads(encoded))

    @staticmethod
    def key(model, example_id, arm, turn): return (model, example_id, arm, turn)
    def for_key(self, key):
        return [e for e in self.events if tuple(e.get(k) for k in ("model", "example_id", "arm", "turn")) == key]
    def terminal_arm(self, model, example_id, arm):
        return next((e for e in reversed(self.events) if e.get("event") == "arm_terminal" and e.get("model") == model and e.get("example_id") == example_id and e.get("arm") == arm), None)
    def response(self, key):
        return next((e["raw_response"] for e in reversed(self.for_key(key)) if e.get("event") == "response"), None)
    def reconcile_unknown_starts(self):
        # Reconciliation itself is append-only: preserve the original started event.
        for event in list(self.events):
            if event.get("event") != "request_started": continue
            key = self.key(event.get("model"), event.get("example_id"), event.get("arm"), event.get("turn"))
            later = [e for e in self.for_key(key) if e.get("sequence", 0) > event.get("sequence", 0) and e.get("attempt") == event.get("attempt")]
            if not later:
                self.append({"event": "request_interrupted_unknown_outcome", "model": key[0], "example_id": key[1], "arm": key[2], "turn": key[3], "attempt": event["attempt"], "logical_call_id": event["logical_call_id"], "request_sha256": event["request_sha256"]})

    def call(self, client, *, model, example_id, arm, turn, request, endpoint, snapshot, key_secret):
        key = self.key(model, example_id, arm, turn); saved = self.response(key)
        if saved is not None: return saved
        attempts = self.for_key(key)
        used = {e.get("attempt") for e in attempts if isinstance(e.get("attempt"), int)}
        request_hash = hashlib.sha256(canonical(request).encode()).hexdigest()
        if any(e.get("request_sha256") not in {None, request_hash} for e in attempts): raise RuntimeError("resume request drift")
        for attempt in range(1, MAX_ATTEMPTS + 1):
            if attempt in used: continue
            logical = hashlib.sha256(f"{model}|{example_id}|{arm}|{turn}|{attempt}".encode()).hexdigest()
            self.append({"event": "request_started", "model": model, "example_id": example_id, "arm": arm, "turn": turn, "attempt": attempt, "logical_call_id": logical, "endpoint": endpoint, "endpoint_snapshot": snapshot, "request_sha256": request_hash, "request": request})
            try:
                raw = response_dict(client.responses.create(**request, timeout=480))
                self.append({"event": "response", "model": model, "example_id": example_id, "arm": arm, "turn": turn, "attempt": attempt, "logical_call_id": logical, "request_sha256": request_hash, "response_id": raw.get("id"), "response_model": raw.get("model"), "raw_response": raw})
                return raw
            except Exception as error:
                self.append({"event": "request_error", "model": model, "example_id": example_id, "arm": arm, "turn": turn, "attempt": attempt, "logical_call_id": logical, "request_sha256": request_hash, "error_type": type(error).__name__, "error": redact(str(error), key_secret)})
                if attempt < MAX_ATTEMPTS: time.sleep((1, 2, 4, 8)[attempt - 1])
        raise ConnectionError("transport failure after five logical attempts")

def mark_terminal(ledger, model, example, arm, status, **extra):
    if not ledger.terminal_arm(model, example["example_id"], arm):
        ledger.append({"event": "arm_terminal", "model": model, "example_id": example["example_id"], "arm": arm, "status": status, **extra})

def execute_arm(ledger, client, *, control, model, example, arm, endpoint, snapshot, secret):
    if ledger.terminal_arm(model, example["example_id"], arm): return
    try:
        if control == "auto-forced":
            choice = "auto" if arm == "Auto" else {"type": "function", "name": "CausalAnalysis"}
            first = ledger.call(client, model=model, example_id=example["example_id"], arm=arm, turn=1, request=structured_turn1_request(model, example["question"], choice), endpoint=endpoint, snapshot=snapshot, key_secret=secret)
            call, materialized = parse_structured_turn1(first)
            second = ledger.call(client, model=model, example_id=example["example_id"], arm=arm, turn=2, request=structured_turn2_request(model, example["question"], call, materialized), endpoint=endpoint, snapshot=snapshot, key_secret=secret)
            mark_terminal(ledger, model, example, arm, "complete", prediction=final_answer(second.get("output_text", "")), final_text=second.get("output_text", ""), materialized_sha256=hashlib.sha256(materialized.encode()).hexdigest())
        elif arm == "DirectPC":
            response = ledger.call(client, model=model, example_id=example["example_id"], arm=arm, turn=1, request=direct_request(model, example["question"]), endpoint=endpoint, snapshot=snapshot, key_secret=secret)
            mark_terminal(ledger, model, example, arm, "complete", prediction=final_answer(response.get("output_text", "")), final_text=response.get("output_text", ""))
        elif arm == "TwoTurnProsePC":
            first = ledger.call(client, model=model, example_id=example["example_id"], arm=arm, turn=1, request=prose_turn1_request(model, example["question"]), endpoint=endpoint, snapshot=snapshot, key_secret=secret)
            materialized = first.get("output_text", "")
            if not isinstance(materialized, str): raise ValueError("two-turn prose turn 1 lacks output_text")
            second = ledger.call(client, model=model, example_id=example["example_id"], arm=arm, turn=2, request=prose_turn2_request(model, example["question"], materialized), endpoint=endpoint, snapshot=snapshot, key_secret=secret)
            mark_terminal(ledger, model, example, arm, "complete", prediction=final_answer(second.get("output_text", "")), final_text=second.get("output_text", ""), materialized_sha256=hashlib.sha256(materialized.encode()).hexdigest())
        else:
            first = ledger.call(client, model=model, example_id=example["example_id"], arm=arm, turn=1, request=structured_turn1_request(model, example["question"], {"type": "function", "name": "CausalAnalysis"}), endpoint=endpoint, snapshot=snapshot, key_secret=secret)
            call, materialized = parse_structured_turn1(first)
            second = ledger.call(client, model=model, example_id=example["example_id"], arm=arm, turn=2, request=structured_turn2_request(model, example["question"], call, materialized), endpoint=endpoint, snapshot=snapshot, key_secret=secret)
            mark_terminal(ledger, model, example, arm, "complete", prediction=final_answer(second.get("output_text", "")), final_text=second.get("output_text", ""), materialized_sha256=hashlib.sha256(materialized.encode()).hexdigest())
    except (ValueError, json.JSONDecodeError) as error:
        mark_terminal(ledger, model, example, arm, "protocol_error", error=str(error))
    except Exception as error:
        mark_terminal(ledger, model, example, arm, "transport_error", error=redact(str(error), secret))

def environment():
    base = os.environ.get("LLM_PROXY_BASE_URL"); secret = os.environ.get("LLM_PROXY_API_KEY") or os.environ.get("API_KEY"); snapshot = os.environ.get("GPT_MATCHED_ENDPOINT_SNAPSHOT")
    if not base or not secret or not snapshot: raise SystemExit("LLM_PROXY_BASE_URL, LLM_PROXY_API_KEY (or API_KEY), and GPT_MATCHED_ENDPOINT_SNAPSHOT are required")
    return safe_base_url(base), secret, snapshot

def openai_sdk_version():
    try: return importlib.metadata.version("openai")
    except importlib.metadata.PackageNotFoundError: return "not-installed"

def run_identity(*, control, model, manifest, rows, endpoint, snapshot, arms, max_examples_in_flight):
    """JSON-native provenance object; equality must survive a disk round trip."""
    return {"control": control, "model": model, "permitted_model_roster": list(MODELS), "manifest_sha256": sha256_file(manifest), "selected_ids_sha256": hashlib.sha256(canonical([x["example_id"] for x in rows]).encode()).hexdigest(), "endpoint": endpoint, "endpoint_snapshot": snapshot, "arms": list(arms), "max_examples_in_flight": max_examples_in_flight, "python": sys.version, "openai_sdk": openai_sdk_version(), "code_sha256": {p.name: sha256_file(p) for p in (ROOT / "gpt_corr2cause_controls.py", ROOT / "gpt_control_protocol.py", ROOT / "gpt_control_freeze.py", ROOT / "gpt_matched_frozen_protocol.py")}}

def resume_identity_matches(previous, identity):
    return all(previous.get(key) == value for key, value in identity.items())

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--control", choices=("auto-forced", "prose"), required=True)
    parser.add_argument("--model", choices=MODELS, required=True, help="explicit current endpoint model ID")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--max-examples-in-flight", type=int, default=1)
    args = parser.parse_args()
    if not 1 <= args.max_examples_in_flight <= MAX_IN_FLIGHT: raise SystemExit(f"--max-examples-in-flight must be 1..{MAX_IN_FLIGHT}")
    rows = full(args.manifest) if args.control == "auto-forced" else balanced(args.manifest)
    arms = ARMS_AUTO_FORCED if args.control == "auto-forced" else ARMS_PROSE
    endpoint, secret, snapshot = environment()
    if args.output.exists() and not args.resume: raise SystemExit("output already exists; use --resume to preserve its append-only ledger")
    args.output.mkdir(parents=True, exist_ok=True)
    # An advisory lock prevents two resume processes from interleaving logical
    # attempts in one ledger. The lock file itself contains no experimental data.
    try:
        import fcntl
        lock_handle = (args.output / ".ledger.lock").open("a+")
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (ImportError, BlockingIOError) as error:
        raise SystemExit("another control runner already holds this output ledger") from error
    run = args.output / "run.json"
    identity = run_identity(control=args.control, model=args.model, manifest=args.manifest, rows=rows, endpoint=endpoint, snapshot=snapshot, arms=arms, max_examples_in_flight=args.max_examples_in_flight)
    if run.exists():
        previous = json.loads(run.read_text())
        if not resume_identity_matches(previous, identity): raise SystemExit("refusing resume: run provenance drift")
    else:
        with run.open("x", encoding="utf-8") as handle: json.dump({**identity, "created_at": utcnow(), "n_examples": len(rows)}, handle, sort_keys=True, indent=2); handle.write("\n")
    ledger = Ledger(args.output / "raw_events.jsonl"); ledger.reconcile_unknown_starts()
    def worker(example):
        from openai import OpenAI
        client = OpenAI(base_url=endpoint, api_key=secret, timeout=480)
        for arm in example["arm_order"]: execute_arm(ledger, client, control=args.control, model=args.model, example=example, arm=arm, endpoint=endpoint, snapshot=snapshot, secret=secret)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.max_examples_in_flight) as pool: list(pool.map(worker, rows))
    print(f"append-only ledger complete: {args.output / 'raw_events.jsonl'}; run gpt_control_report.py next")
if __name__ == "__main__": main()
