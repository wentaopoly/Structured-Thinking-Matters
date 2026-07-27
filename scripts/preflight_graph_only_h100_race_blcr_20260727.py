#!/usr/bin/env python3
"""Produce a minimal, secret-free BLCR submission gate for two H100 races."""
from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in os.sys.path:
    os.sys.path.insert(0, str(ROOT))
from src.s3_artifacts import list_keys, load_s3_config_from_env

ALLOWED_S3_KEYS = frozenset({"PROJ_S3_ACCESS_KEY_ID", "PROJ_S3_SECRET_ACCESS_KEY", "PROJ_S3_ENDPOINT_URL", "PROJ_S3_SAVE_PATH", "PROJ_S3_REGION", "PROJ_S3_VERIFY_SSL"})
SOURCE_A100S = (
    {
        "cluster": "uat",
        "submission_id": "raysubmit_GraphOnlyNP0A100V3",
    },
    {
        "cluster": "blcr",
        "submission_id": "raysubmit_GraphOnlyNP1BlcrA100V2",
    },
)


def _load_mode_0600_env(path_text: str) -> None:
    path = Path(path_text)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600:
        raise RuntimeError("S3 environment must be regular mode-0600")
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        key, sep, value = line.partition("=")
        if not sep or key.strip() not in ALLOWED_S3_KEYS:
            raise RuntimeError("S3 environment contains an unapproved setting")
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)


def _kubectl(args: argparse.Namespace, remote: list[str]) -> subprocess.CompletedProcess[str]:
    return _run(["kubectl", "--kubeconfig", args.kubeconfig, "--namespace", args.namespace, *remote])


def _kubectl_target(
    kubeconfig: str, namespace: str, remote: list[str]
) -> subprocess.CompletedProcess[str]:
    return _run(
        [
            "kubectl",
            "--kubeconfig",
            kubeconfig,
            "--namespace",
            namespace,
            *remote,
        ]
    )


def _aggregate_ray_status(args: argparse.Namespace) -> dict[str, object]:
    result = _kubectl(
        args,
        ["exec", "-c", "ray-head", args.head_pod, "--", "ray", "status"],
    )
    text = result.stdout
    gpu = re.search(r"([0-9.]+)\s*/\s*([0-9.]+)\s+GPU\b", text)
    if result.returncode or not gpu:
        raise RuntimeError("unable to obtain aggregate Ray GPU status")
    return {"returncode": result.returncode, "gpu_used": float(gpu.group(1)), "gpu_total": float(gpu.group(2)),
            "placement_group_demand_present": "placement group" in text.lower() or "placement_group" in text.lower()}


def _h100_aggregate(args: argparse.Namespace) -> dict[str, object]:
    pods = _kubectl(
        args,
        [
            "get",
            "pods",
            "-l",
            "ray.io/cluster=blcr-ray-cluster,ray.io/node-type=worker",
            "-o",
            "jsonpath={.items[*].metadata.name}",
        ],
    )
    if pods.returncode:
        raise RuntimeError("unable to enumerate BLCR Ray worker pods")
    total = idle = 0
    idle_pods: list[str] = []
    for pod in pods.stdout.split():
        result = _kubectl(args, ["exec", pod, "--", "nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used", "--format=csv,noheader,nounits"])
        if result.returncode:
            continue
        for line in result.stdout.splitlines():
            fields = [x.strip() for x in line.split(",")]
            if len(fields) != 3 or "H100" not in fields[0].upper():
                continue
            total += 1
            try:
                if int(fields[1]) == 0 and int(fields[2]) <= 1:
                    idle += 1
                    idle_pods.append(pod)
            except ValueError:
                pass
    return {
        "h100_total": total,
        "h100_physically_idle": idle,
        "h100_physically_idle_pods": sorted(idle_pods),
    }


def _prefix_empty(uri: str) -> bool:
    parsed = urlparse(uri)
    if parsed.scheme != "s3" or not parsed.netloc or not parsed.path.strip("/"):
        raise RuntimeError("candidate S3 URI is invalid")
    config = load_s3_config_from_env(required=True)
    assert config is not None
    config = replace(config, bucket=parsed.netloc, prefix=parsed.path.strip("/"))
    return not list_keys(config, config.prefix.rstrip("/") + "/")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="append", required=True, metavar="CAMPAIGN,ID,S3_URI,SHARD")
    parser.add_argument("--s3-env-file", default="/tmp/.structured-thinking-s3.env")
    parser.add_argument("--out")
    parser.add_argument("--kubeconfig")
    parser.add_argument("--namespace")
    parser.add_argument("--head-pod")
    parser.add_argument("--uat-kubeconfig")
    parser.add_argument("--uat-namespace")
    parser.add_argument("--uat-head-pod")
    parser.add_argument("--remote-preflight-dir")
    parser.add_argument("--remote-s3-pod")
    parser.add_argument("--s3-only", action="store_true")
    args = parser.parse_args()
    if len(args.candidate) != 2:
        parser.error("exactly two candidate identities are required")
    candidates = []
    for raw in args.candidate:
        parts = raw.split(",", 3)
        if len(parts) != 4 or parts[3] not in {"0", "1"}:
            parser.error("candidate must be CAMPAIGN,ID,S3_URI,SHARD")
        candidates.append({"campaign": parts[0], "submission_id": parts[1], "s3_uri": parts[2], "shard_index": int(parts[3])})
    if len({x["campaign"] for x in candidates}) != 2 or len({x["submission_id"] for x in candidates}) != 2 or len({x["s3_uri"] for x in candidates}) != 2 or {x["shard_index"] for x in candidates} != {0, 1}:
        raise RuntimeError("candidates must have distinct identities and opposite logical shards")
    if args.s3_only:
        _load_mode_0600_env(args.s3_env_file)
        for candidate in candidates:
            candidate["s3_prefix_empty"] = _prefix_empty(candidate["s3_uri"])
        print(json.dumps({"candidates": [{"campaign": x["campaign"], "submission_id": x["submission_id"], "shard_index": x["shard_index"], "s3_prefix_empty": x["s3_prefix_empty"]} for x in candidates]}, sort_keys=True))
        return 0
    if (
        not args.out
        or not args.kubeconfig
        or args.namespace != "demo-nmlp-3cs"
        or args.head_pod != "blcr-ray-cluster-head-2vxf8"
        or not args.uat_kubeconfig
        or args.uat_namespace != "uat-nmlp"
        or args.uat_head_pod != "nmlp-uat-head-6nr9m"
        or not args.remote_preflight_dir
        or not args.remote_s3_pod
        or not re.fullmatch(
            r"blcr-ray-cluster-gpu-worker-worker-[a-z0-9]+",
            args.remote_s3_pod,
        )
    ):
        parser.error(
            "local preflight requires the attested BLCR and UAT kube targets "
            "plus --out and --remote-preflight-dir"
        )
    ray = _aggregate_ray_status(args)
    hardware = _h100_aggregate(args)
    remote = _kubectl(args, ["exec", "-c", "ray-worker", args.remote_s3_pod, "--", "python", f"{args.remote_preflight_dir}/scripts/preflight_graph_only_h100_race_blcr_20260727.py", "--s3-only", *sum((["--candidate", f'{x["campaign"]},{x["submission_id"]},{x["s3_uri"]},{x["shard_index"]}'] for x in candidates), []), "--s3-env-file", args.s3_env_file])
    if remote.returncode:
        raise RuntimeError("remote secret-free S3 emptiness preflight failed")
    remote_candidates = json.loads(remote.stdout).get("candidates", [])
    empty = {(x["campaign"], x["submission_id"]): x.get("s3_prefix_empty") is True for x in remote_candidates}
    for candidate in candidates:
        probe = _kubectl(args, ["exec", "-c", "ray-head", args.head_pod, "--", "ray", "job", "status", "--address", "http://127.0.0.1:8265", candidate["submission_id"]])
        candidate["submission_id_absent"] = probe.returncode != 0 and "does not exist" in probe.stdout.lower()
        candidate["s3_prefix_empty"] = empty.get((candidate["campaign"], candidate["submission_id"]), False)
    source_statuses = []
    for identity in SOURCE_A100S:
        if identity["cluster"] == "uat":
            source = _kubectl_target(
                args.uat_kubeconfig,
                args.uat_namespace,
                [
                    "exec",
                    "-c",
                    "ray-head",
                    args.uat_head_pod,
                    "--",
                    "ray",
                    "job",
                    "status",
                    "--address",
                    "http://127.0.0.1:8265",
                    identity["submission_id"],
                ],
            )
        else:
            source = _kubectl(
                args,
                [
                    "exec",
                    "-c",
                    "ray-head",
                    args.head_pod,
                    "--",
                    "ray",
                    "job",
                    "status",
                    "--address",
                    "http://127.0.0.1:8265",
                    identity["submission_id"],
                ],
            )
        raw_status = source.stdout.strip()
        last_line = (
            raw_status.splitlines()[-1].strip().upper()
            if source.returncode == 0 and raw_status
            else "UNAVAILABLE"
        )
        running = source.returncode == 0 and (
            last_line == "RUNNING"
            or re.search(
                r"STATUS MESSAGE:\s*JOB IS CURRENTLY RUNNING\.\s*$",
                raw_status,
                flags=re.IGNORECASE,
            )
            is not None
        )
        status = "RUNNING" if running else last_line
        source_statuses.append(
            {
                "cluster": identity["cluster"],
                "submission_id": identity["submission_id"],
                "status": status,
                "running": running,
            }
        )
    passed = (ray["gpu_total"] >= 4 and ray["gpu_used"] <= 2 and hardware["h100_physically_idle"] >= 2
              and args.remote_s3_pod in hardware["h100_physically_idle_pods"]
              and all(x["submission_id_absent"] and x["s3_prefix_empty"] for x in candidates)
              and all(x["running"] for x in source_statuses))
    value = {"schema_version": 1, "created_utc": datetime.now(timezone.utc).isoformat(), "cluster": "blcr",
             "namespace": "demo-nmlp-3cs", "head_pod": "blcr-ray-cluster-head-2vxf8",
             "remote_s3_check_pod": args.remote_s3_pod, "ray": ray, "hardware": hardware, "sources": source_statuses,
             "candidates": candidates, "passed": passed, "submission_mode": "best_effort_when_placement_group_demand_present"}
    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"passed": passed, "ray": ray, "hardware": hardware, "candidates": [{k: v for k, v in x.items() if k != "s3_uri"} for x in candidates]}, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
