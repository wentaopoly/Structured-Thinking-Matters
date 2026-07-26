"""Immutable JSON archive with a companion SHA256SUMS entry."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Mapping

from clutrr_common import canonical, durable_json


def write_archive(directory: Path, payload: Mapping[str, object], name: str = "clutrr_report.json") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    archive = directory / name
    durable_json(archive, dict(payload))
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    checksum = directory / "SHA256SUMS"
    checksum.write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    return archive


def verify_archive(archive: Path) -> bool:
    sums = archive.parent / "SHA256SUMS"
    if not sums.exists():
        return False
    expected = f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}"
    return expected in sums.read_text(encoding="utf-8").splitlines()
