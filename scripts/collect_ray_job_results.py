"""Collect final experiment artifacts from Ray job logs.

The Ray workers write experiment files to temporary node-local directories, so
the durable copy is the final JSON payload printed into the Ray job logs.
This script fetches those logs, extracts the final markers, decodes compact
predictions, and writes local result files under ``experiments/ray_results``.
"""

from __future__ import annotations

import argparse
import base64
import getpass
import gzip
import json
import os
import re
import subprocess
import sys
from pathlib import Path


DEFAULT_JOB_IDS = [
    "qwen35-fullid-baseline-s52-gdntriton-20260506003301",
    "qwen35-fullid-structured-s52-gdntriton-20260506003301",
    "qwen35-fullid-baseline-s62-gdntriton-20260506003301",
    "qwen35-fullid-structured-s62-gdntriton-20260506003301",
]


def _read_profile(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or not line.startswith("export "):
            continue
        key, value = line[len("export ") :].split("=", 1)
        env[key] = value.strip().strip('"').strip("'")
    return env


def _run_ray(ray_bin: Path, profile: dict[str, str], token: str, args: list[str]) -> str:
    headers = json.dumps({"Authorization": f"Bearer {token}"})
    cmd = [
        str(ray_bin),
        *args,
        "--address",
        profile["ingress"],
        "--verify",
        profile["REQUESTS_CA_BUNDLE"],
        "--headers",
        headers,
    ]
    proc = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"ray command failed ({proc.returncode}): {' '.join(args)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc.stdout


def _run_ray_address(ray_bin: Path, address: str, args: list[str]) -> str:
    """Run against an already authenticated/local Ray dashboard address."""
    cmd = [str(ray_bin), *args, "--address", address]
    proc = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"ray command failed ({proc.returncode}): {' '.join(args)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc.stdout


def _extract_between(text: str, begin: str, end: str) -> str | None:
    pattern = re.compile(
        re.escape(begin) + r"\s*(.*?)\s*" + re.escape(end),
        re.DOTALL,
    )
    match = pattern.search(text)
    return match.group(1).strip() if match else None


def _decode_predictions(payload: str) -> dict:
    raw = gzip.decompress(base64.b64decode(payload))
    return json.loads(raw.decode())


def _write_job_result(
    *,
    job_id: str,
    status_text: str,
    logs: str,
    out_dir: Path,
) -> dict:
    job_dir = out_dir / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    (job_dir / "status.txt").write_text(status_text)
    (job_dir / "job.log").write_text(logs)

    evaluation_text = _extract_between(
        logs,
        "FINAL_EVALUATION_JSON_BEGIN",
        "FINAL_EVALUATION_JSON_END",
    )
    predictions_text = _extract_between(
        logs,
        "FINAL_COMPACT_PREDICTIONS_GZ_B64_BEGIN",
        "FINAL_COMPACT_PREDICTIONS_GZ_B64_END",
    )

    summary = {
        "job_id": job_id,
        "has_final_evaluation": evaluation_text is not None,
        "has_compact_predictions": predictions_text is not None,
        "status_text": status_text,
    }
    if evaluation_text is not None:
        evaluation = json.loads(evaluation_text)
        (job_dir / "final_evaluation.json").write_text(
            json.dumps(evaluation, indent=2, sort_keys=True)
        )
        metrics = evaluation.get("evaluation", {})
        summary["n_samples"] = metrics.get("n_samples")
        summary["f1_yes"] = metrics.get("f1_yes")
        summary["accuracy"] = metrics.get("accuracy")
    if predictions_text is not None:
        predictions = _decode_predictions(predictions_text)
        (job_dir / "compact_predictions.json").write_text(
            json.dumps(predictions, indent=2)
        )
        summary["n_predictions"] = len(predictions.get("predictions", []))

    (job_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True))
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("job_ids", nargs="*", default=DEFAULT_JOB_IDS)
    parser.add_argument(
        "--profile",
        default="/Users/wentsun/ray-jobs/profile.blcr-ray-cluster.env",
    )
    parser.add_argument(
        "--address",
        help=(
            "Use an existing Ray dashboard address directly (for example, a "
            "localhost port-forward) instead of profile/token authentication."
        ),
    )
    parser.add_argument("--ray-bin", default="/Users/wentsun/ray-jobs/venv/bin/ray")
    parser.add_argument("--out-dir", default="experiments/ray_results/qwen35_fullid")
    parser.add_argument(
        "--token-env",
        default="RAY_API_TOKEN",
        help="Read token from this env var; if absent, prompt without echo.",
    )
    args = parser.parse_args()

    ray_bin = Path(args.ray_bin)
    out_dir = Path(args.out_dir)
    if args.address:
        run_ray = lambda command: _run_ray_address(ray_bin, args.address, command)
    else:
        profile = _read_profile(Path(args.profile))
        token = os.environ.get(args.token_env) or getpass.getpass("Ray API token: ")
        run_ray = lambda command: _run_ray(ray_bin, profile, token, command)

    summaries = []
    for job_id in args.job_ids:
        status_text = run_ray(["job", "status", job_id])
        logs = run_ray(["job", "logs", job_id])
        summary = _write_job_result(
            job_id=job_id,
            status_text=status_text,
            logs=logs,
            out_dir=out_dir,
        )
        summaries.append(summary)
        print(json.dumps(summary, sort_keys=True), flush=True)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "collection_summary.json").write_text(
        json.dumps(summaries, indent=2, sort_keys=True)
    )

    complete = [s for s in summaries if s["has_final_evaluation"] and s["has_compact_predictions"]]
    print(f"Collected {len(complete)}/{len(summaries)} completed jobs into {out_dir}")
    return 0 if len(complete) == len(summaries) else 2


if __name__ == "__main__":
    raise SystemExit(main())
