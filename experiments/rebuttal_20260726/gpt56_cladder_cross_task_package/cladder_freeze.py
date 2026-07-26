#!/usr/bin/env python3
"""Freeze official CLADDER JSON files into the preregistered 300/30 manifests.

This intentionally does not download data.  The operator supplies an already
obtained official CLADDER-v1 directory and attests its archive/source digest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from cladder_common import SPLITS, atomic_json, canonical, sha256_file
from cladder_frozen_protocol import prompt_from_parts

ROOT = Path(__file__).resolve().parent
OFFICIAL_ARCHIVE_URL = "https://raw.githubusercontent.com/causalNLP/cladder/main/data/cladder-v1.zip"
OFFICIAL_ARCHIVE_SHA256 = "9fdae052b1ebe4ee6a19fdfb3e1eb88a381c7345df394cea524bcce97e2349b3"
OFFICIAL_FILE_SHA256 = {
    "cladder-v1-q-balanced.json": "7ca1e3c0aa3d0e3ab7f0a31d469c9a7ce738526c7a78b2e5649d17670c27b699",
    "cladder-v1-q-anticommonsense.json": "026541452ea3481419f69a4c987fa09ed7985b8f55a3d519254e0ecbccc0759d",
    "cladder-v1-meta-models.json": "f288ed9046a1ef5e39c0dbf6b971b8a3a485887130b7831dc5da4fe2af5d64b5",
}

def source_paths(dataset_dir: Path, variant: str) -> tuple[Path, Path]:
    return dataset_dir / f"cladder-v1-q-{variant}.json", dataset_dir / "cladder-v1-meta-models.json"

def load_split(dataset_dir: Path, split: str) -> tuple[list[dict], dict]:
    spec = SPLITS[split]
    question_file, meta_file = source_paths(dataset_dir, spec["variant"])
    if not question_file.is_file() or not meta_file.is_file():
        raise SystemExit(f"missing official CLADDER files for {split}: {question_file.name}, {meta_file.name}")
    for source_file in (question_file, meta_file):
        expected = OFFICIAL_FILE_SHA256.get(source_file.name)
        actual = sha256_file(source_file)
        if expected is None or actual != expected:
            raise SystemExit(
                f"official CLADDER source hash mismatch for {source_file.name}: "
                f"expected {expected}, got {actual}"
            )
    questions = json.loads(question_file.read_text(encoding="utf-8"))
    models = json.loads(meta_file.read_text(encoding="utf-8"))
    lookup = {(model["model_id"], model["story_id"], model["graph_id"]): model for model in models}
    rows = []
    for source_index, item in enumerate(questions, 1):
        meta = item.get("meta", {})
        if meta.get("rung") != spec["rung"]:
            continue
        key = (meta.get("model_id"), meta.get("story_id"), meta.get("graph_id"))
        model = lookup.get(key)
        if model is None:
            raise SystemExit(f"unjoinable CLADDER question at source index {source_index}")
        try:
            background, given_info, question = model["background"], item["given_info"], item["question"]
            answer = item["answer"].strip().lower()
            label = {"no": 0, "yes": 1}[answer]
            question_id = item["question_id"]
        except (KeyError, AttributeError) as error:
            raise SystemExit(f"malformed CLADDER question at source index {source_index}") from error
        input_text = prompt_from_parts(background, given_info, question)
        qhash = hashlib.sha256(input_text.encode()).hexdigest()
        example_id = "cladder-" + hashlib.sha256(f"{split}:{question_id}:{qhash}".encode()).hexdigest()[:24]
        reasoning = item.get("reasoning") or {}
        step0 = reasoning.get("step0", "") if isinstance(reasoning, dict) else ""
        variables = set(__import__("re").findall(r"\b([VXY]\d?)\s*=", step0 + " " + model.get("structure", "")))
        rows.append({"example_id": example_id, "split": split, "source_index": source_index,
            "question_id": question_id, "desc_id": item.get("desc_id"), "query_type": meta.get("query_type", ""),
            "num_variables": len(variables), "difficulty": model.get("difficulty", ""), "gold_label": label,
            "background": background, "given_info": given_info, "question_text": question, "input": input_text,
            "input_sha256": qhash})
    if len({row["example_id"] for row in rows}) != len(rows):
        raise SystemExit(f"non-unique frozen example IDs in {split}")
    return rows, {"questions_file": question_file.name, "questions_sha256": sha256_file(question_file),
                  "meta_file": meta_file.name, "meta_sha256": sha256_file(meta_file), "eligible_rows": len(rows)}

def alloc(groups: dict[tuple, list[dict]], target: int) -> dict[tuple, int]:
    if target < len(groups):
        raise SystemExit(f"target n={target} cannot preserve all {len(groups)} nonempty strata")
    result = {key: 1 for key in groups}
    remaining = target - len(groups)
    weights = {key: max(0, len(pool) - 1) for key, pool in groups.items()}
    total = sum(weights.values())
    quotas = {key: remaining * weights[key] / total if total else 0 for key in groups}
    for key in groups:
        result[key] += int(quotas[key])
    leftovers = target - sum(result.values())
    for key in sorted(groups, key=lambda key: (-(quotas[key] - int(quotas[key])), key))[:leftovers]:
        result[key] += 1
    return result

def choose(rows: list[dict], stage: str, full_n: int) -> list[dict]:
    target = 30 if stage == "smoke" else full_n
    if len(rows) < target:
        raise SystemExit(f"only {len(rows)} eligible rows; preregistered {stage} target is {target}")
    if target % 2:
        raise SystemExit("preregistered CLADDER targets must be even for exact label balance")
    chosen = []
    for label in (0, 1):
        groups: dict[tuple, list[dict]] = defaultdict(list)
        for row in rows:
            if row["gold_label"] == label:
                groups[(row["query_type"], row["num_variables"])].append(row)
        for key, count in alloc(dict(groups), target // 2).items():
            chosen.extend(sorted(groups[key], key=lambda row: hashlib.sha256(row["example_id"].encode()).hexdigest())[:count])
    selected = sorted(chosen, key=lambda row: row["example_id"])
    for rank, row in enumerate(selected):
        row["interleaving_order"] = "BS" if rank % 2 == 0 else "SB"
    return selected

def write_manifest(path: Path, rows: list[dict], freeze_hash: str, stage: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(canonical(row) + "\n" for row in rows), encoding="utf-8")
    atomic_json(str(path) + ".meta.json", {"manifest_sha256": sha256_file(path), "n_examples": len(rows),
        "stage": stage, "dataset_freeze_sha256": freeze_hash,
        "stratification": "exact 50/50 gold-label balance; within each label, proportional (query_type, num_variables) allocation with minimum one per nonempty stratum; SHA-256 example-ID rank within strata"})

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", required=True, help="directory containing official unzipped CLADDER v1 JSON")
    parser.add_argument("--source-url", default=OFFICIAL_ARCHIVE_URL, help="official acquisition URL, recorded verbatim")
    parser.add_argument("--archive-sha256", default=OFFICIAL_ARCHIVE_SHA256, help="operator-verified SHA-256 of the acquired official archive")
    parser.add_argument("--output-dir", default=str(ROOT / "manifests"))
    args = parser.parse_args()
    if len(args.archive_sha256) != 64 or any(char not in "0123456789abcdefABCDEF" for char in args.archive_sha256):
        raise SystemExit("--archive-sha256 must be a 64-hex digest")
    if args.source_url != OFFICIAL_ARCHIVE_URL or args.archive_sha256.lower() != OFFICIAL_ARCHIVE_SHA256:
        raise SystemExit("this preregistered package is locked to the verified official CLADDER v1 archive URL and SHA-256")
    data_dir, output_dir = Path(args.dataset_dir), Path(args.output_dir)
    frozen = {"protocol": "cladder_source_freeze_v1", "source_url": args.source_url,
              "archive_sha256": args.archive_sha256.lower(), "splits": {}}
    all_rows = {}
    for split in SPLITS:
        rows, source = load_split(data_dir, split)
        all_rows[split] = rows
        frozen["splits"][split] = source
    freeze_path = output_dir / "dataset_freeze.json"
    atomic_json(freeze_path, frozen)
    freeze_hash = sha256_file(freeze_path)
    registry = {"protocol": "cladder_manifest_registry_v1", "dataset_freeze_sha256": freeze_hash, "manifests": {}}
    for split, spec in SPLITS.items():
        for stage in ("smoke", "full"):
            path = output_dir / f"{split}_{stage}.jsonl"
            picked = choose([dict(row) for row in all_rows[split]], stage, spec["full_n"])
            write_manifest(path, picked, freeze_hash, stage)
            registry["manifests"][path.name] = {"sha256": sha256_file(path), "n_examples": len(picked), "split": split, "stage": stage}
    atomic_json(output_dir / "manifest_registry.json", registry)
    print(f"frozen {len(registry['manifests'])} manifests; dataset lock {freeze_path}")

if __name__ == "__main__":
    main()
