"""Upload Ray worker experiment checkpoints to S3-compatible storage.

This intentionally uses only the Python standard library plus Ray. The 3Cs
worker images do not reliably have awscli/boto3 installed, and the current
use case is an emergency checkpoint copy from node-local Ray workdirs.
"""

from __future__ import annotations

import datetime as dt
import glob
import hashlib
import hmac
import json
import os
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import ray
from ray.util.scheduling_strategies import NodeAffinitySchedulingStrategy


@dataclass(frozen=True)
class S3Config:
    access_key: str
    secret_key: str
    endpoint_url: str
    bucket: str
    prefix: str
    region: str = "us-east-1"


def _env(*names: str, default: str = "") -> str:
    for name in names:
        value = os.environ.get(name)
        if value:
            return value
    return default


def _parse_bucket_prefix(raw: str) -> tuple[str, str]:
    raw = raw.strip()
    if raw.startswith("s3://"):
        parsed = urllib.parse.urlparse(raw)
        return parsed.netloc, parsed.path.lstrip("/")
    bucket, _, prefix = raw.partition("/")
    return bucket, prefix


def _load_config() -> S3Config:
    endpoint = _env("S3_ENDPOINT_URL", "S3_ENDPOINT", "PROJ_S3_ENDPOINT_URL")
    if endpoint and not endpoint.startswith(("http://", "https://")):
        endpoint = "https://" + endpoint

    bucket = _env("S3_BUCKET", "PROJ_S3_BUCKET")
    base_prefix = _env("S3_PREFIX", "PROJ_S3_PREFIX")
    save_path = _env("S3_SAVE_PATH", "PROJ_S3_SAVE_PATH")
    if not bucket and save_path:
        bucket, parsed_prefix = _parse_bucket_prefix(save_path)
        if parsed_prefix:
            base_prefix = "/".join(part.strip("/") for part in (parsed_prefix, base_prefix) if part)

    missing = [
        name
        for name, value in {
            "access_key": _env("AWS_ACCESS_KEY_ID", "PROJ_S3_ACCESS_KEY_ID"),
            "secret_key": _env("AWS_SECRET_ACCESS_KEY", "PROJ_S3_SECRET_ACCESS_KEY"),
            "endpoint": endpoint,
            "bucket": bucket,
        }.items()
        if not value
    ]
    if missing:
        raise SystemExit(f"Missing S3 configuration: {', '.join(missing)}")

    return S3Config(
        access_key=_env("AWS_ACCESS_KEY_ID", "PROJ_S3_ACCESS_KEY_ID"),
        secret_key=_env("AWS_SECRET_ACCESS_KEY", "PROJ_S3_SECRET_ACCESS_KEY"),
        endpoint_url=endpoint.rstrip("/"),
        bucket=bucket,
        prefix=base_prefix.strip("/"),
        region=_env("AWS_REGION", "S3_REGION", "PROJ_S3_REGION", default="us-east-1"),
    )


def _signing_key(secret_key: str, date_stamp: str, region: str) -> bytes:
    def sign(key: bytes, msg: str) -> bytes:
        return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

    k_date = sign(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = sign(k_date, region)
    k_service = sign(k_region, "s3")
    return sign(k_service, "aws4_request")


def _quote_path(value: str) -> str:
    return urllib.parse.quote(value, safe="/-_.~")


def _s3_put_object(config: S3Config, key: str, body: bytes) -> None:
    parsed = urllib.parse.urlparse(config.endpoint_url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError(f"Invalid S3 endpoint URL: {config.endpoint_url!r}")

    now = dt.datetime.utcnow()
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")
    payload_hash = hashlib.sha256(body).hexdigest()
    canonical_uri = "/" + _quote_path(config.bucket) + "/" + _quote_path(key)
    url = config.endpoint_url + canonical_uri

    headers = {
        "host": parsed.netloc,
        "x-amz-content-sha256": payload_hash,
        "x-amz-date": amz_date,
    }
    canonical_headers = "".join(
        f"{name}:{' '.join(value.strip().split())}\n"
        for name, value in sorted(headers.items())
    )
    signed_headers = ";".join(name for name, _ in sorted(headers.items()))
    canonical_request = "\n".join(
        [
            "PUT",
            canonical_uri,
            "",
            canonical_headers,
            signed_headers,
            payload_hash,
        ]
    )
    credential_scope = f"{date_stamp}/{config.region}/s3/aws4_request"
    string_to_sign = "\n".join(
        [
            "AWS4-HMAC-SHA256",
            amz_date,
            credential_scope,
            hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
        ]
    )
    signature = hmac.new(
        _signing_key(config.secret_key, date_stamp, config.region),
        string_to_sign.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    headers["Authorization"] = (
        "AWS4-HMAC-SHA256 "
        f"Credential={config.access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    req = urllib.request.Request(url, data=body, headers=headers, method="PUT")
    try:
        with urllib.request.urlopen(req, timeout=int(os.environ.get("S3_UPLOAD_TIMEOUT", "120"))) as resp:
            if resp.status not in (200, 201, 204):
                raise RuntimeError(f"Unexpected S3 PUT status {resp.status} for {key}")
    except urllib.error.HTTPError as exc:
        detail = exc.read(2000).decode("utf-8", errors="replace")
        raise RuntimeError(f"S3 PUT failed for {key}: HTTP {exc.code}: {detail}") from exc


def _iter_files(patterns: list[str]) -> list[Path]:
    seen: set[Path] = set()
    files: list[Path] = []
    for pattern in patterns:
        for match in sorted(glob.glob(pattern, recursive=True)):
            path = Path(match).resolve()
            if path in seen:
                continue
            seen.add(path)
            if path.is_file():
                files.append(path)
            elif path.is_dir():
                for child in sorted(path.rglob("*")):
                    child = child.resolve()
                    if child.is_file() and child not in seen:
                        seen.add(child)
                        files.append(child)
    return files


def _relative_key(path: Path) -> str:
    text = str(path)
    if "/experiments/" in text:
        return text.split("/experiments/", 1)[1]
    return path.name


@ray.remote(num_cpus=0.01)
def _upload_on_node(config_dict: dict[str, str], patterns: list[str], run_prefix: str) -> dict[str, Any]:
    config = S3Config(**config_dict)
    host = socket.gethostname()
    max_files = int(os.environ.get("S3_UPLOAD_MAX_FILES", "0"))
    uploaded: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    files = _iter_files(patterns)
    if max_files > 0:
        files = files[:max_files]

    for path in files:
        rel = _relative_key(path)
        key = "/".join(part.strip("/") for part in (config.prefix, run_prefix, "nodes", host, rel) if part)
        try:
            body = path.read_bytes()
            _s3_put_object(config, key, body)
            uploaded.append(
                {
                    "path": str(path),
                    "s3_uri": f"s3://{config.bucket}/{key}",
                    "size_bytes": len(body),
                }
            )
        except Exception as exc:
            errors.append({"path": str(path), "error": repr(exc)})

    return {
        "hostname": host,
        "matched_files": len(files),
        "uploaded_files": len(uploaded),
        "uploaded_bytes": sum(item["size_bytes"] for item in uploaded),
        "uploaded": uploaded[: int(os.environ.get("S3_UPLOAD_LIST_LIMIT", "20"))],
        "errors": errors[:20],
        "error_count": len(errors),
    }


def main() -> int:
    patterns = [item for item in os.environ["S3_ARTIFACT_GLOBS"].split(os.pathsep) if item]
    config = _load_config()
    run_prefix = os.environ.get("S3_RUN_PREFIX") or dt.datetime.utcnow().strftime("checkpoint-%Y%m%dT%H%M%SZ")
    config_dict = {
        "access_key": config.access_key,
        "secret_key": config.secret_key,
        "endpoint_url": config.endpoint_url,
        "bucket": config.bucket,
        "prefix": config.prefix,
        "region": config.region,
    }

    ray.init(address="auto")
    refs = []
    for node in ray.nodes():
        if not node.get("Alive"):
            continue
        strategy = NodeAffinitySchedulingStrategy(node_id=node["NodeID"], soft=False)
        refs.append(_upload_on_node.options(scheduling_strategy=strategy).remote(config_dict, patterns, run_prefix))
    results = ray.get(refs)
    print(
        json.dumps(
            {
                "bucket": config.bucket,
                "prefix": config.prefix,
                "run_prefix": run_prefix,
                "nodes": results,
                "total_uploaded_files": sum(item["uploaded_files"] for item in results),
                "total_uploaded_bytes": sum(item["uploaded_bytes"] for item in results),
                "total_error_count": sum(item["error_count"] for item in results),
            },
            indent=2,
            sort_keys=True,
        ),
        flush=True,
    )
    return 0 if all(item["error_count"] == 0 for item in results) else 2


if __name__ == "__main__":
    raise SystemExit(main())
