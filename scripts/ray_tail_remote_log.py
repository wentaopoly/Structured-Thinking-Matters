"""Tail an experiment log from all Ray nodes.

This is a diagnostic helper for Ray jobs whose entrypoint redirects experiment
stdout/stderr to a file inside the runtime working directory.
"""

from __future__ import annotations

import glob
import json
import os
import socket
from pathlib import Path

import ray
from ray.util.scheduling_strategies import NodeAffinitySchedulingStrategy


@ray.remote(num_cpus=0.01)
def _tail_on_node(pattern: str, lines: int) -> dict:
    matches = sorted(glob.glob(pattern, recursive=True))
    payload = {
        "hostname": socket.gethostname(),
        "pattern": pattern,
        "matches": [],
    }
    for path in matches:
        p = Path(path)
        try:
            text = p.read_text(errors="replace").splitlines()
            payload["matches"].append(
                {
                    "path": str(p),
                    "size_bytes": p.stat().st_size,
                    "tail": text[-lines:],
                }
            )
        except Exception as exc:
            payload["matches"].append({"path": str(p), "error": repr(exc)})
    return payload


def main() -> int:
    pattern = os.environ["TARGET_LOG_GLOB"]
    lines = int(os.environ.get("TARGET_LOG_LINES", "160"))
    ray.init(address="auto")
    refs = []
    for node in ray.nodes():
        if not node.get("Alive"):
            continue
        strategy = NodeAffinitySchedulingStrategy(
            node_id=node["NodeID"],
            soft=False,
        )
        refs.append(_tail_on_node.options(scheduling_strategy=strategy).remote(pattern, lines))
    print(json.dumps(ray.get(refs), indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
