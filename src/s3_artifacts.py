"""Small S3-compatible artifact uploader with no third-party dependencies."""

from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class S3Config:
    access_key: str
    secret_key: str
    endpoint_url: str
    bucket: str
    prefix: str
    region: str = "us-east-1"
    verify_ssl: bool = True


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


def load_s3_config_from_env(*, required: bool = False) -> S3Config | None:
    """Load S3 settings from env vars.

    Supported names match the NMLP template and common AWS names:
    - PROJ_S3_ACCESS_KEY_ID or AWS_ACCESS_KEY_ID
    - PROJ_S3_SECRET_ACCESS_KEY or AWS_SECRET_ACCESS_KEY
    - PROJ_S3_ENDPOINT_URL or S3_ENDPOINT_URL
    - PROJ_S3_SAVE_PATH, or S3_BUCKET plus optional S3_PREFIX
    """
    access_key = _env("PROJ_S3_ACCESS_KEY_ID", "AWS_ACCESS_KEY_ID", "S3_ACCESS_KEY")
    secret_key = _env("PROJ_S3_SECRET_ACCESS_KEY", "AWS_SECRET_ACCESS_KEY", "S3_SECRET_KEY")
    endpoint = _env("PROJ_S3_ENDPOINT_URL", "S3_ENDPOINT_URL", "S3_ENDPOINT")
    if endpoint and not endpoint.startswith(("http://", "https://")):
        endpoint = "https://" + endpoint

    bucket = _env("PROJ_S3_BUCKET", "S3_BUCKET")
    prefix = _env("PROJ_S3_PREFIX", "S3_PREFIX")
    save_path = _env("PROJ_S3_SAVE_PATH", "S3_SAVE_PATH")
    if not bucket and save_path:
        bucket, parsed_prefix = _parse_bucket_prefix(save_path)
        if parsed_prefix:
            prefix = "/".join(part.strip("/") for part in (parsed_prefix, prefix) if part)

    values = {
        "access_key": access_key,
        "secret_key": secret_key,
        "endpoint": endpoint,
        "bucket": bucket,
    }
    missing = [name for name, value in values.items() if not value]
    if missing:
        if required:
            raise ValueError(f"Missing S3 configuration: {', '.join(missing)}")
        return None

    verify_ssl = _env("PROJ_S3_VERIFY_SSL", "S3_VERIFY_SSL", default="1").lower()
    return S3Config(
        access_key=access_key,
        secret_key=secret_key,
        endpoint_url=endpoint.rstrip("/"),
        bucket=bucket,
        prefix=prefix.strip("/"),
        region=_env("PROJ_S3_REGION", "AWS_REGION", "S3_REGION", default="us-east-1"),
        verify_ssl=verify_ssl not in ("0", "false", "no"),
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


def _ssl_context(config: S3Config) -> ssl.SSLContext | None:
    if urllib.parse.urlparse(config.endpoint_url).scheme != "https":
        return None
    if config.verify_ssl:
        return None
    return ssl._create_unverified_context()


def _canonical_query(params: dict[str, str]) -> str:
    return "&".join(
        f"{urllib.parse.quote(k, safe='-_.~')}={urllib.parse.quote(v, safe='-_.~')}"
        for k, v in sorted(params.items())
    )


def _request(
    config: S3Config,
    *,
    method: str,
    canonical_uri: str,
    query_params: dict[str, str] | None = None,
    body: bytes = b"",
    timeout_s: int = 120,
) -> bytes:
    parsed = urllib.parse.urlparse(config.endpoint_url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError(f"Invalid S3 endpoint URL: {config.endpoint_url!r}")

    query_params = query_params or {}
    canonical_query = _canonical_query(query_params)
    now = dt.datetime.utcnow()
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")
    payload_hash = hashlib.sha256(body).hexdigest()
    url = config.endpoint_url + canonical_uri
    if canonical_query:
        url += "?" + canonical_query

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
            method,
            canonical_uri,
            canonical_query,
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

    req = urllib.request.Request(
        url,
        data=body if method not in ("GET", "HEAD") else None,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s, context=_ssl_context(config)) as resp:
            if resp.status not in (200, 201, 204):
                raise RuntimeError(f"Unexpected S3 {method} status {resp.status} for {canonical_uri}")
            return resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read(2000).decode("utf-8", errors="replace")
        raise RuntimeError(
            f"S3 {method} failed for {canonical_uri}: HTTP {exc.code}: {detail}"
        ) from exc


def put_bytes(config: S3Config, key: str, body: bytes, *, timeout_s: int = 120) -> str:
    """PUT one object and return its s3:// URI."""
    canonical_uri = "/" + _quote_path(config.bucket) + "/" + _quote_path(key)
    _request(
        config,
        method="PUT",
        canonical_uri=canonical_uri,
        body=body,
        timeout_s=timeout_s,
    )
    return f"s3://{config.bucket}/{key}"


def get_bytes(config: S3Config, key: str, *, timeout_s: int = 120) -> bytes:
    canonical_uri = "/" + _quote_path(config.bucket) + "/" + _quote_path(key)
    return _request(
        config,
        method="GET",
        canonical_uri=canonical_uri,
        timeout_s=timeout_s,
    )


def list_keys(config: S3Config, prefix: str, *, timeout_s: int = 120) -> list[str]:
    keys: list[str] = []
    token = ""
    while True:
        params = {
            "list-type": "2",
            "prefix": prefix,
            "max-keys": "1000",
        }
        if token:
            params["continuation-token"] = token
        raw = _request(
            config,
            method="GET",
            canonical_uri="/" + _quote_path(config.bucket),
            query_params=params,
            timeout_s=timeout_s,
        )
        root = ET.fromstring(raw)
        ns = ""
        if root.tag.startswith("{"):
            ns = root.tag.split("}", 1)[0] + "}"
        keys.extend(
            item.text or ""
            for item in root.findall(f".//{ns}Contents/{ns}Key")
            if item.text
        )
        truncated = (root.findtext(f"{ns}IsTruncated") or "").lower() == "true"
        if not truncated:
            break
        token = root.findtext(f"{ns}NextContinuationToken") or ""
        if not token:
            break
    return keys


def put_file(config: S3Config, path: Path, key: str, *, timeout_s: int = 120) -> str:
    return put_bytes(config, key, path.read_bytes(), timeout_s=timeout_s)


def iter_artifact_files(paths: Iterable[Path]) -> list[Path]:
    files: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        if not path.exists():
            continue
        candidates = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
        for candidate in candidates:
            resolved = candidate.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            files.append(resolved)
    return files


def s3_key(config: S3Config, *parts: str) -> str:
    return "/".join(part.strip("/") for part in (config.prefix, *parts) if part and part.strip("/"))


def download_prefix(
    config: S3Config,
    *,
    prefix: str,
    destination: Path,
    strip_prefix: str,
    timeout_s: int = 120,
    max_workers: int | None = None,
) -> dict[str, int]:
    keys = list_keys(config, prefix, timeout_s=timeout_s)
    strip_prefix = strip_prefix.strip("/")
    work: list[tuple[str, Path]] = []
    skipped = 0
    for key in keys:
        if strip_prefix and not key.startswith(strip_prefix.rstrip("/") + "/"):
            skipped += 1
            continue
        rel = key[len(strip_prefix) :].lstrip("/") if strip_prefix else key
        if not rel:
            skipped += 1
            continue
        work.append((key, destination / rel))

    def download_one(item: tuple[str, Path]) -> tuple[bool, int]:
        key, target = item
        body = get_bytes(config, key, timeout_s=timeout_s)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.read_bytes() == body:
            return False, 0
        target.write_bytes(body)
        return True, len(body)

    downloaded = 0
    unchanged = 0
    bytes_written = 0
    workers = max_workers or int(os.environ.get("S3_RESTORE_WORKERS", "16"))
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = [pool.submit(download_one, item) for item in work]
        for future in as_completed(futures):
            changed, nbytes = future.result()
            if changed:
                downloaded += 1
                bytes_written += nbytes
            else:
                unchanged += 1
    return {
        "listed": len(keys),
        "downloaded": downloaded,
        "skipped": skipped + unchanged,
        "bytes_written": bytes_written,
    }
