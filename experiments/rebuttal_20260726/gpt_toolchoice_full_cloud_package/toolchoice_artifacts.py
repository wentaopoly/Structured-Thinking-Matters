"""ToolChoice request identity 与安全归档工具。"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Mapping

from toolchoice_freeze import canonical_json_bytes

_CREDENTIAL_KEYS = frozenset({
    "authorization", "api_key", "apikey", "api-key", "secret",
    "access_token", "refresh_token",
})
_ARCHIVE_SENSITIVE_KEYS = _CREDENTIAL_KEYS | frozenset({
    "encrypted_content", "reasoning",
})


def _mapped(value: object, sensitive: frozenset[str]) -> object:
    if isinstance(value, Mapping):
        return {
            str(key): "[REDACTED]" if str(key).lower() in sensitive
            else _mapped(item, sensitive)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_mapped(item, sensitive) for item in value]
    return value


def safe_archive(value: object) -> object:
    """保留 usage，但删除凭证、加密内容和原始 reasoning。"""
    return _mapped(value, _ARCHIVE_SENSITIVE_KEYS)


def hashable_request(value: object) -> object:
    """只移除真实凭证；reasoning 配置必须参与 request identity。"""
    return _mapped(value, _CREDENTIAL_KEYS)


def stable_idempotency_key(
    snapshot: str,
    item_id: str,
    arm: str,
    turn: int,
    request: Mapping[str, object],
) -> str:
    material = canonical_json_bytes({
        "snapshot": snapshot,
        "item_id": item_id,
        "arm": arm,
        "turn": turn,
        "request": hashable_request(request),
    })
    return "toolchoice-" + hashlib.sha256(material).hexdigest()


def atomic_json(path: Path, value: object) -> None:
    """在目标目录内原子写入 canonical JSON。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    with temporary.open("wb") as stream:
        stream.write(canonical_json_bytes(value))
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)
