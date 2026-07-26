"""Narrow conversion boundary for the pinned official CLUTRR source tree.

This module does not vendor the official generator or its hidden relation graph.
It only verifies source provenance and converts explicitly serialized CSV rows.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import random
from typing import Mapping, Sequence

from clutrr_common import sha256_file
from clutrr_manifest import (
    OFFICIAL_SOURCE_COMMIT,
    parse_official_csv_row,
    validate_manifest,
)


DEV_EXAMPLES = 64
FULL_EXAMPLES = 320
DETERMINISTIC_SEED = 20260726
FROZEN_ARTIFACTS: dict[str, dict[str, object]] = {
    "dev": {
        "manifest": "clutrr_dev.json",
        "raw": "clutrr_dev.csv",
        "manifest_sha256": "be5fc7dadc0f327515f80b4f76a9b2a8b2a6264276de76f84b8e0ad68ec43834",
        "raw_sha256": "db6678aed821a45d3222fcdfac291dc83901f9b351a73e3b21d47276f1cd4eb2",
        "n_items": DEV_EXAMPLES,
        "per_cell": 8,
    },
    "full": {
        "manifest": "clutrr_full.json",
        "raw": "clutrr_full.csv",
        "manifest_sha256": "fa7ce5d8bfd979ea8945b2e892b3883caf315a62817f23e35bb53937ea4e74aa",
        "raw_sha256": "5e9d72a0ba77ffd93bbb8ebb93a7a411edc1caa9eab96c4c9456f389fbfc5e54",
        "n_items": FULL_EXAMPLES,
        "per_cell": 40,
    },
}


class OfficialSourceError(ValueError):
    """Official-source provenance or deterministic conversion failed."""


def validate_frozen_artifacts(manifest_path: str | Path) -> dict[str, object]:
    """Bind a production manifest to the frozen raw CSV, metadata, and commit."""
    manifest = Path(manifest_path).resolve()
    matches = [
        (mode, specification)
        for mode, specification in FROZEN_ARTIFACTS.items()
        if manifest.name == specification["manifest"]
    ]
    if len(matches) != 1:
        raise OfficialSourceError("stage=source: manifest name is not a frozen dev/full artifact")
    mode, specification = matches[0]
    data_root = manifest.parent.parent
    raw_path = data_root / "raw" / str(specification["raw"])
    metadata_path = manifest.parent / "generation_metadata.json"
    for path in (manifest, raw_path, metadata_path):
        if not path.is_file() or path.is_symlink():
            raise OfficialSourceError(f"stage=source path={path}: frozen artifact missing or unsafe")
    manifest_hash = sha256_file(manifest)
    raw_hash = sha256_file(raw_path)
    if manifest_hash != specification["manifest_sha256"] or raw_hash != specification["raw_sha256"]:
        raise OfficialSourceError("stage=source: frozen manifest/raw SHA-256 drift")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if not isinstance(metadata, Mapping):
        raise OfficialSourceError("stage=source: generation metadata is not an object")
    expected_metadata = {
        "official_commit": OFFICIAL_SOURCE_COMMIT,
        f"{mode}_manifest_sha256": manifest_hash,
        f"{mode}_raw_sha256": raw_hash,
        f"{mode}_rows": specification["n_items"],
        f"{mode}_per_cell": specification["per_cell"],
    }
    if any(metadata.get(key) != value for key, value in expected_metadata.items()):
        raise OfficialSourceError("stage=source: generation metadata drift")
    items = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(items, list) or len(items) != specification["n_items"]:
        raise OfficialSourceError("stage=source: frozen manifest cardinality drift")
    validate_manifest(items, source_sha256=raw_hash)
    expected_cells = {
        (task, length): specification["per_cell"]
        for task in (1, 4)
        for length in (5, 6, 7, 8)
    }
    observed_cells = {
        cell: sum(item.get("task") == cell[0] and item.get("length") == cell[1] for item in items)
        for cell in expected_cells
    }
    if observed_cells != expected_cells:
        raise OfficialSourceError("stage=source: frozen task/length cell drift")
    if any(
        not isinstance(item.get("official_source"), Mapping)
        or item["official_source"].get("commit") != OFFICIAL_SOURCE_COMMIT
        for item in items
    ):
        raise OfficialSourceError("stage=source: item official commit drift")
    return {
        "mode": mode,
        "n_items": len(items),
        "manifest_sha256": manifest_hash,
        "raw_sha256": raw_hash,
        "official_commit": OFFICIAL_SOURCE_COMMIT,
    }


def require_official_commit(commit: str) -> None:
    if commit != OFFICIAL_SOURCE_COMMIT:
        raise OfficialSourceError(
            f"stage=source commit={commit}: expected exact {OFFICIAL_SOURCE_COMMIT}"
        )


def deterministic_generation_config(mode: str) -> dict[str, object]:
    """Return the exact seed configuration; PYTHONHASHSEED is for child startup."""
    examples_by_mode = {"dev": DEV_EXAMPLES, "full": FULL_EXAMPLES}
    if mode not in examples_by_mode:
        raise OfficialSourceError("stage=source: mode must be dev or full")
    return {
        "mode": mode,
        "n_examples": examples_by_mode[mode],
        "seed": DETERMINISTIC_SEED,
        "pythonhashseed": str(DETERMINISTIC_SEED),
        "random_seed": DETERMINISTIC_SEED,
        "numpy_seed": DETERMINISTIC_SEED,
        "official_commit": OFFICIAL_SOURCE_COMMIT,
    }


def generation_subprocess_environment(environment: Mapping[str, str], *, mode: str) -> dict[str, str]:
    """Create, rather than mutate, the child environment required by generation."""
    config = deterministic_generation_config(mode)
    return {
        **dict(environment),
        "PYTHONHASHSEED": str(config["pythonhashseed"]),
        "CLUTRR_RANDOM_SEED": str(config["random_seed"]),
        "CLUTRR_NUMPY_SEED": str(config["numpy_seed"]),
    }


def seed_local_rngs(seed: int = DETERMINISTIC_SEED) -> None:
    """Seed Python and NumPy when installed; hash seed remains a process-start setting."""
    random.seed(seed)
    try:
        import numpy
    except ImportError:
        return
    numpy.random.seed(seed)


def source_metadata(csv_path: str | Path, *, commit: str, mode: str) -> dict[str, object]:
    require_official_commit(commit)
    configuration = deterministic_generation_config(mode)
    return {"official_commit": commit, "csv_sha256": sha256_file(csv_path), "generation": configuration}


def convert_official_csv(csv_path: str | Path, *, commit: str, limit: int | None = None) -> list[dict[str, object]]:
    """Strict conversion from the selected official CSV only; no inferred fields."""
    require_official_commit(commit)
    source_path = Path(csv_path)
    source_hash = sha256_file(source_path)
    with source_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
    if limit is not None and (type(limit) is not int or limit < 1):
        raise OfficialSourceError("stage=source: limit must be a positive integer")
    chosen = rows if limit is None else rows[:limit]
    return [parse_official_csv_row(row, source_sha256=source_hash, source_row=index + 2) for index, row in enumerate(chosen)]


def load_yaml_compat(yaml_module: object, stream: object) -> object:
    """Use safe_load, with one audited fallback for old PyYAML API surfaces."""
    safe_load = getattr(yaml_module, "safe_load", None)
    if callable(safe_load):
        return safe_load(stream)
    load = getattr(yaml_module, "load", None)
    safe_loader = getattr(yaml_module, "SafeLoader", None)
    if not callable(load) or safe_loader is None:
        raise OfficialSourceError("stage=source: PyYAML lacks safe loading API")
    return load(stream, Loader=safe_loader)
