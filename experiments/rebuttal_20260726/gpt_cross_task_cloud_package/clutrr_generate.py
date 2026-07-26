#!/usr/bin/env python3
"""Generate source-bound CLUTRR dev/full manifests from the pinned official code."""
from __future__ import annotations

import argparse
from contextlib import redirect_stderr, redirect_stdout
import csv
import hashlib
import io
import importlib.metadata
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import uuid

from clutrr_common import canonical, durable_json, sha256_file
from clutrr_manifest import (
    ManifestValidationError,
    OFFICIAL_SOURCE_COMMIT,
    parse_official_csv_row,
)
from clutrr_source import convert_official_csv


TASKS = (1, 4)
LENGTHS = (5, 6, 7, 8)
DEV_PER_CELL = 8
FULL_PER_CELL = 40
SEED = 20260726
ARM_ROTATIONS = (
    ("Direct1", "Prose2", "Structured2", "Gold1"),
    ("Prose2", "Structured2", "Gold1", "Direct1"),
    ("Structured2", "Gold1", "Direct1", "Prose2"),
    ("Gold1", "Direct1", "Prose2", "Structured2"),
)


class GenerationError(RuntimeError):
    """Pinned-source generation or manifest freezing failed."""


def _git_head(source: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(source), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _require_source(source: Path) -> None:
    if _git_head(source) != OFFICIAL_SOURCE_COMMIT:
        raise GenerationError(f"stage=source path={source}: pinned commit is required")
    required = (
        "LICENSE",
        "clutrr/generator.py",
        "clutrr/store/relations_store.yaml",
        "clutrr/store/rules_store.yaml",
    )
    missing = [name for name in required if not (source / name).is_file()]
    if missing:
        raise GenerationError(f"stage=source: missing official files {missing}")


def _install_source_import(source: Path) -> None:
    source_text = str(source)
    if source_text not in sys.path:
        sys.path.insert(0, source_text)
    import yaml

    original_load = yaml.load

    def safe_load(stream: object, Loader: object | None = None) -> object:
        loader = yaml.SafeLoader if Loader is None else Loader
        return original_load(stream, Loader=loader)

    yaml.load = safe_load


def _uuid_factory(seed: int):
    generator = random.Random(seed)

    def deterministic_uuid4() -> uuid.UUID:
        return uuid.UUID(int=generator.getrandbits(128), version=4)

    return deterministic_uuid4


def _seed_generators(seed: int) -> None:
    import numpy

    random.seed(seed)
    numpy.random.seed(seed)
    uuid.uuid4 = _uuid_factory(seed)


def _official_args(source: Path, task: int, length: int):
    from clutrr.args import get_args

    args = get_args("--train_tasks 1.3")
    values = {
        "relation_length": length,
        "num_rows": 1,
        "data_type": "test",
        "use_mturk_template": False,
        "template_split": False,
        "template_file": str(source / "clutrr/store/attribute_store"),
        "noise_support": False,
        "noise_irrelevant": False,
        "noise_disconnected": task == 4,
        "noise_attributes": False,
        "memory": 0,
        "equal": False,
        "holdout": False,
        "combination_length": 1,
    }
    for name, value in values.items():
        setattr(args, name, value)
    return args


def _generate_batch(source: Path, task: int, length: int, seed: int) -> list[dict[str, object]]:
    from clutrr.generator import generate_rows
    from clutrr.store.store import Store

    _seed_generators(seed)
    args = _official_args(source, task, length)
    captured = io.StringIO()
    with redirect_stdout(captured), redirect_stderr(captured):
        columns, rows, _, _, _ = generate_rows(
            args,
            Store(args),
            f"task_{task}.{length}",
            split=0.0,
            prev_patterns={},
        )
    return [dict(zip(columns, row, strict=True)) for row in rows]


def _content_key(row: dict[str, object]) -> str:
    fields = (
        "story",
        "target",
        "task_name",
        "story_edges",
        "edge_types",
        "query_edge",
        "genders",
        "node_mapping",
    )
    payload = {field: str(row[field]) for field in fields}
    return hashlib.sha256(canonical(payload).encode("utf-8")).hexdigest()


def _cell_pool(source: Path, task: int, length: int, required: int) -> list[dict[str, object]]:
    unique: dict[str, dict[str, object]] = {}
    rejected = 0
    for batch in range(16):
        seed = SEED + task * 100_000 + length * 1_000 + batch
        for row in _generate_batch(source, task, length, seed):
            try:
                parse_official_csv_row(
                    _stringify_row(row),
                    source_sha256="0" * 64,
                    source_row=1,
                )
            except ManifestValidationError:
                rejected += 1
                continue
            unique.setdefault(_content_key(row), row)
        print(
            f"generated task={task} length={length} batch={batch} "
            f"unique_valid={len(unique)} rejected={rejected}",
            flush=True,
        )
        if len(unique) >= required:
            return [unique[key] for key in sorted(unique)]
    raise GenerationError(
        f"stage=generation task={task} length={length}: only {len(unique)} unique rows"
    )


def _balanced_take(rows: list[dict[str, object]], count: int) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    buckets: dict[str, list[dict[str, object]]] = {}
    for row in rows:
        buckets.setdefault(str(row["target"]), []).append(row)
    chosen: list[dict[str, object]] = []
    labels = sorted(buckets)
    while len(chosen) < count:
        progressed = False
        for label in labels:
            if buckets[label] and len(chosen) < count:
                chosen.append(buckets[label].pop(0))
                progressed = True
        if not progressed:
            raise GenerationError(f"stage=selection: only {len(chosen)} of {count} rows available")
    chosen_keys = {_content_key(row) for row in chosen}
    remaining = [row for row in rows if _content_key(row) not in chosen_keys]
    return chosen, remaining


def _stringify_row(row: dict[str, object]) -> dict[str, str]:
    return {key: value if isinstance(value, str) else repr(value) for key, value in row.items()}


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0])
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(_stringify_row(row) for row in rows)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
        directory_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        temporary = Path(temporary_name)
        if temporary.exists():
            temporary.unlink()


def _freeze_manifest(raw_csv: Path, output: Path) -> list[dict[str, object]]:
    items = convert_official_csv(raw_csv, commit=OFFICIAL_SOURCE_COMMIT)
    ordered = sorted(items, key=lambda item: str(item["example_id"]))
    with_order = [
        {**item, "arm_order": list(ARM_ROTATIONS[index % len(ARM_ROTATIONS)])}
        for index, item in enumerate(ordered)
    ]
    durable_json(output, with_order)
    return with_order


def _source_hashes(source: Path) -> dict[str, str]:
    relative_paths = (
        "LICENSE",
        "clutrr/generator.py",
        "clutrr/args.py",
        "clutrr/relations/puzzle.py",
        "clutrr/relations/builder.py",
        "clutrr/store/relations_store.yaml",
        "clutrr/store/rules_store.yaml",
    )
    return {name: sha256_file(source / name) for name in relative_paths}


def _dependency_versions() -> dict[str, str]:
    names = ("numpy", "pandas", "PyYAML", "networkx", "names", "matplotlib", "tqdm")
    return {name: importlib.metadata.version(name) for name in names}


def _review_rows(items: list[dict[str, object]]) -> list[dict[str, object]]:
    review: list[dict[str, object]] = []
    for task in TASKS:
        for length in LENGTHS:
            cell = [item for item in items if item["task"] == task and item["length"] == length]
            for item in cell[:2]:
                review.append({
                    "example_id": item["example_id"],
                    "task": task,
                    "length": length,
                    "story": item["story"],
                    "selected_edges": item["selected_edges"],
                    "edge_sentence_bindings": item["edge_sentence_bindings"],
                })
    return review


def generate(source: Path, output: Path) -> None:
    _require_source(source)
    _install_source_import(source)
    dev_rows: list[dict[str, object]] = []
    full_rows: list[dict[str, object]] = []
    for task in TASKS:
        for length in LENGTHS:
            pool = _cell_pool(source, task, length, DEV_PER_CELL + FULL_PER_CELL)
            dev, remaining = _balanced_take(pool, DEV_PER_CELL)
            full, _ = _balanced_take(remaining, FULL_PER_CELL)
            dev_rows.extend(dev)
            full_rows.extend(full)
    raw_dir = output / "raw"
    manifest_dir = output / "manifests"
    dev_csv, full_csv = raw_dir / "clutrr_dev.csv", raw_dir / "clutrr_full.csv"
    _write_csv(dev_csv, dev_rows)
    _write_csv(full_csv, full_rows)
    dev_items = _freeze_manifest(dev_csv, manifest_dir / "clutrr_dev.json")
    full_items = _freeze_manifest(full_csv, manifest_dir / "clutrr_full.json")
    metadata = {
        "official_repository": "https://github.com/facebookresearch/clutrr",
        "official_commit": OFFICIAL_SOURCE_COMMIT,
        "license": "CC-BY-NC-4.0",
        "generator_source_sha256": _source_hashes(source),
        "dependencies": _dependency_versions(),
        "seed": SEED,
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "tasks": list(TASKS),
        "lengths": list(LENGTHS),
        "dev_per_cell": DEV_PER_CELL,
        "full_per_cell": FULL_PER_CELL,
        "dev_rows": len(dev_items),
        "full_rows": len(full_items),
        "dev_raw_sha256": sha256_file(dev_csv),
        "full_raw_sha256": sha256_file(full_csv),
        "dev_manifest_sha256": sha256_file(manifest_dir / "clutrr_dev.json"),
        "full_manifest_sha256": sha256_file(manifest_dir / "clutrr_full.json"),
    }
    durable_json(manifest_dir / "generation_metadata.json", metadata)
    durable_json(manifest_dir / "manual_review_16.json", _review_rows(full_items))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    generate(Path(args.source).resolve(), Path(args.output).resolve())


if __name__ == "__main__":
    main()
