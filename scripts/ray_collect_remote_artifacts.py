"""Collect experiment artifacts directly from Ray worker local files."""

from __future__ import annotations

import base64
import glob
import gzip
import json
import os
import socket
from pathlib import Path
from typing import Any

import ray
from ray.util.scheduling_strategies import NodeAffinitySchedulingStrategy


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(errors="replace"))


def _compact_predictions_b64(results_path: Path) -> str | None:
    if not results_path.exists():
        return None
    payload = _read_json(results_path)
    compact = {
        "labels": payload.get("labels", []),
        "predictions": payload.get("predictions", []),
        "num_variables": payload.get("num_variables", []),
    }
    raw = json.dumps(compact, separators=(",", ":")).encode()
    return base64.b64encode(gzip.compress(raw)).decode()


def _tail(path: Path, lines: int) -> list[str]:
    if not path.exists():
        return []
    return path.read_text(errors="replace").splitlines()[-lines:]


def _file_gz_b64(path: Path) -> str:
    return base64.b64encode(gzip.compress(path.read_bytes())).decode()


@ray.remote(num_cpus=0.01)
def _collect_on_node(patterns: list[str], tail_lines: int) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "hostname": socket.gethostname(),
        "matches": [],
    }
    seen: set[str] = set()
    for pattern in patterns:
        for match in sorted(glob.glob(pattern, recursive=True)):
            path = str(Path(match).resolve())
            if path in seen:
                continue
            seen.add(path)
            p = Path(path)
            entry: dict[str, Any] = {
                "path": path,
                "exists": p.exists(),
                "is_dir": p.is_dir(),
            }
            try:
                if p.is_file():
                    entry["size_bytes"] = p.stat().st_size
                    if os.environ.get("INCLUDE_FILE_GZ_B64") == "1":
                        entry["file_gz_b64"] = _file_gz_b64(p)
                    elif p.suffix == ".json":
                        entry["json"] = _read_json(p)
                    else:
                        entry["tail"] = _tail(p, tail_lines)
                elif p.is_dir():
                    entry["children"] = sorted(child.name for child in p.iterdir())
                    eval_path = p / "evaluation.json"
                    metadata_path = p / "metadata.json"
                    results_path = p / "results.json"
                    if eval_path.exists():
                        entry["evaluation"] = _read_json(eval_path)
                    if metadata_path.exists():
                        entry["metadata"] = _read_json(metadata_path)
                    if results_path.exists():
                        entry["results_size_bytes"] = results_path.stat().st_size
                        entry["compact_predictions_gz_b64"] = _compact_predictions_b64(results_path)
                    if os.environ.get("INCLUDE_ARTIFACT_JSON_GZ_B64") == "1":
                        for name in ("evaluation.json", "metadata.json", "results.json"):
                            artifact = p / name
                            if artifact.exists():
                                entry[f"{name}_gz_b64"] = _file_gz_b64(artifact)
            except Exception as exc:
                entry["error"] = repr(exc)
            payload["matches"].append(entry)
    return payload


def main() -> int:
    raw_patterns = os.environ["TARGET_ARTIFACT_GLOBS"]
    patterns = [item for item in raw_patterns.split(os.pathsep) if item]
    tail_lines = int(os.environ.get("TARGET_LOG_LINES", "80"))
    ray.init(address="auto")
    refs = []
    for node in ray.nodes():
        if not node.get("Alive"):
            continue
        strategy = NodeAffinitySchedulingStrategy(node_id=node["NodeID"], soft=False)
        refs.append(_collect_on_node.options(scheduling_strategy=strategy).remote(patterns, tail_lines))
    print(json.dumps(ray.get(refs), indent=2, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
