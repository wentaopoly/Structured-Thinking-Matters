"""Shared immutable protocol helpers. Standard-library only by design."""
from __future__ import annotations
import hashlib, json, os, tempfile
from urllib.parse import urlsplit
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DATASET_SHA256 = "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
DATASET_ROWS = 1162
MODELS = ("gpt-5.6-luna", "gpt-5.6-terra")
LOCAL_CHECKPOINTS_ONLY = True  # This protocol intentionally has no remote-artifact path.
PROTOCOL = {"name":"gpt_matched_responses_cpdag_v2", "baseline":"baseline_two_turn_free",
 "api":"responses", "turns_per_arm":2, "reasoning_effort":"high", "turn1_max_output_tokens":32768,
 "turn2_max_output_tokens":16384, "timeout_seconds":480, "max_retries":4,
 "temperature":None, "top_p":None, "structured_tool_choice":{"type":"function","name":"CausalAnalysis"}}
MANIFEST_REGISTRY = {
 "f29051b9acc61b8bdbfaa002ecb11908ddf430e902dd0fc9ba85bfe80ccab7bf": 1162,
 "4aa1f11fd145a1a1e654d6bf1113ea865124530a92d235fc6013946e5d0e9553": 50,
}

def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""): h.update(block)
    return h.hexdigest()
def config_hash() -> str:
    return sha256_bytes(canonical(PROTOCOL).encode())
def atomic_json(path: str | Path, value: Any) -> None:
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, sort_keys=True, indent=2); f.write("\n")
            f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try: os.unlink(tmp)
        except FileNotFoundError: pass
        raise
def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as f: return [json.loads(line) for line in f if line.strip()]
def safe_base_url(value: str) -> str:
    parsed=urlsplit(value)
    if parsed.scheme not in {"https","http"} or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment: raise ValueError("LLM_PROXY_BASE_URL must be an http(s) URL without userinfo, query, or fragment")
    return value.rstrip("/")
def redact(value: str, key: str) -> str:
    return value.replace(key,"[REDACTED]") if key else value
