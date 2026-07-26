#!/usr/bin/env python3
"""Strict S3 receipt hook for the graph-only no-premise A100 campaign.

Usage: hook <stage> <run-directory> <s3-uri>.  Credentials are read only by
``src.s3_artifacts`` from its supported environment variables and are never
printed. Any failed upload aborts before a SUCCESS receipt is written.
"""
from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.s3_artifacts import iter_artifact_files, load_s3_config_from_env, put_file, s3_key


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def atomic_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name("." + path.name + ".tmp")
    temp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temp.replace(path)


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit("usage: s3_receipt_hook_graph_only_no_premise_a100_20260726.py <stage> <run-directory> <s3-uri>")
    stage, raw_out, raw_uri = sys.argv[1:]
    if not stage or "/" in stage or stage in {".", ".."}:
        raise SystemExit("stage must be a single safe path component")
    out = Path(raw_out).resolve()
    parsed = urlparse(raw_uri)
    if parsed.scheme != "s3" or not parsed.netloc:
        raise SystemExit("s3-uri must be an s3://bucket/prefix URI")
    config = load_s3_config_from_env(required=True)
    assert config is not None
    # The command URI is authoritative, avoiding accidental upload to a stale env prefix.
    config = replace(config, bucket=parsed.netloc, prefix=parsed.path.strip("/"))
    receipt_dir = out / "s3_receipts"
    artifact_path = receipt_dir / f"{stage}.artifacts.json"
    receipt_path = receipt_dir / f"{stage}.json"
    files = [path for path in iter_artifact_files([out]) if path not in {artifact_path.resolve(), receipt_path.resolve()}]
    artifacts = [{"path": path.relative_to(out).as_posix(), "sha256": sha256(path), "size_bytes": path.stat().st_size} for path in files]
    artifact_manifest = {"stage": stage, "created_utc": datetime.now(timezone.utc).isoformat(), "artifacts": artifacts, "root_sha256": digest(artifacts)}
    atomic_json(artifact_path, artifact_manifest)
    # Upload every durable file and the manifest itself. put_file raises on every failure.
    for path in files + [artifact_path]:
        put_file(config, path, s3_key(config, path.relative_to(out).as_posix()))
    manifest_sha = sha256(artifact_path)
    receipt = {"stage": stage, "status": "SUCCESS", "s3_uri": raw_uri, "receipt_id": f"{stage}-{artifact_manifest['root_sha256'][:16]}",
               "artifact_manifest_path": artifact_path.relative_to(out).as_posix(), "artifact_manifest_sha256": manifest_sha,
               "artifact_root_sha256": artifact_manifest["root_sha256"], "uploaded_artifact_manifest_sha256": manifest_sha,
               "artifact_count": len(artifacts)}
    atomic_json(receipt_path, receipt)
    put_file(config, receipt_path, s3_key(config, receipt_path.relative_to(out).as_posix()))
    print(json.dumps({"stage": stage, "uploaded_artifacts": len(artifacts), "receipt": receipt_path.as_posix()}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
