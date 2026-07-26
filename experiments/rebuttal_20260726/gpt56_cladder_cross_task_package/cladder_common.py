"""Immutable helpers for the GPT-5.6 CLADDER cross-task package."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

MODELS = ("gpt-5.6-luna", "gpt-5.6-terra")
SPLITS = {
    "rung1_balanced": {"variant": "balanced", "rung": 1, "full_n": 300},
    "rung1_anti_commonsense": {"variant": "anticommonsense", "rung": 1, "full_n": 300},
    "rung2_balanced": {"variant": "balanced", "rung": 2, "full_n": 300},
}
PROTOCOL = {
    "name": "gpt56_cladder_matched_cross_task_v1",
    "api": "responses",
    "arms": ["baseline", "structured"],
    "turns_per_arm": 2,
    "reasoning_effort": "high",
    "turn1_max_output_tokens": 32768,
    "turn2_max_output_tokens": 16384,
    "timeout_seconds": 480,
    "max_retries": 4,
    "temperature": None,
    "top_p": None,
    "structured_tool_choice": {"type": "function", "name": "CausalScenario"},
    "all_preregistered_cells_must_be_reported": True,
}

def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()

def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def config_hash() -> str:
    return sha256_bytes(canonical(PROTOCOL).encode())

def atomic_json(path: str | Path, value: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, ensure_ascii=False, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise

def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]

def safe_base_url(value: str) -> str:
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("LLM_PROXY_BASE_URL must be an http(s) URL without userinfo, query, or fragment")
    return value.rstrip("/")

def redact(value: str, secret: str) -> str:
    return value.replace(secret, "[REDACTED]") if secret else value
