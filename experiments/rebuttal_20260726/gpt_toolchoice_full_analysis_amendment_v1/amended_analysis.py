"""对 frozen ToolChoice raw run 做外置、版本化的 post-hoc 离线修复。"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from typing import Mapping

PACKAGE = Path(__file__).resolve().parent
BASE_PACKAGE = PACKAGE.parent / "gpt_toolchoice_full_cloud_package"
sys.path.insert(0, str(BASE_PACKAGE))

import toolchoice_analysis as frozen_analysis
from toolchoice_no_clobber import write_new_files

SNAPSHOT = (
    "llm-proxy-ftai-chat__20260727T064758Z__"
    "terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd"
)
EXPECTED = {
    "freeze": "74cbfbf2e3f969b15557bbacef3d3d39d0bfa49b583bdf56c2b0e0782df02707",
    "qualification": "06de04d3f92847b6aecc7883f46c83d777517ef56f95f0458c46c6656ea68ab4",
    "run_identity": "c48535173a5d9e790c740fabe441e4c2a1b2611e5ff5726060ab221e51b3e11e",
    "results": "8435bc4e1a9aac7c4877aba83ae1b102e229473d638214712601780d892d526a",
    "item_tree": "31f7d55b972fe3a80cc4982a1560e05436d09a6ab9eaf167c594f1b101c3417c",
    "frozen_analyzer": "7e65e77b6a3625db598d0751fd5026c77ac4e71cacf7b81093f6ae4e76a92563",
}


class AmendmentError(RuntimeError):
    """amendment 输入或输出不满足不可变绑定。"""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _item_tree(directory: Path) -> tuple[int, str]:
    files = tuple(sorted(directory.glob("*.json")))
    digest = hashlib.sha256()
    for path in files:
        digest.update(
            path.name.encode()
            + b"\0"
            + _sha256(path).encode()
            + b"\n"
        )
    return len(files), digest.hexdigest()


def separating_sets_match(cpdag: object, premise: object) -> bool:
    """在 frozenset premise pair 与 tuple CPDAG pair 的 seam 显式转换。"""
    for pair, allowed in premise.separating_sets.items():
        observed = cpdag.separating_sets.get(tuple(sorted(pair)))
        if observed is None or observed not in allowed:
            return False
    return True


def _base_paths() -> Mapping[str, Path]:
    base = BASE_PACKAGE / "results" / SNAPSHOT
    return {
        "freeze": base / "freeze/freeze.json",
        "qualification": base / "qualification/qualification.json",
        "run_identity": base / "campaign/run_identity.json",
        "results": base / "campaign/results.json",
        "items": base / "campaign/items",
        "manifest": BASE_PACKAGE / "manifests/corr2cause_full.jsonl",
    }


def _validate_base(paths: Mapping[str, Path]) -> None:
    for name in ("freeze", "qualification", "run_identity", "results"):
        if _sha256(paths[name]) != EXPECTED[name]:
            raise AmendmentError("stage=amendment: " + name + " SHA-256 漂移")
    count, digest = _item_tree(paths["items"])
    if count != 1162 or digest != EXPECTED["item_tree"]:
        raise AmendmentError("stage=amendment: item tree 漂移")
    freeze = json.loads(paths["freeze"].read_text(encoding="utf-8"))
    if (
        freeze.get("endpoint_snapshot") != SNAPSHOT
        or freeze.get("bindings", {}).get("toolchoice_analysis.py")
        != EXPECTED["frozen_analyzer"]
    ):
        raise AmendmentError("stage=amendment: frozen analyzer 绑定漂移")


def _amendment_metadata() -> Mapping[str, object]:
    return {
        "status": "POST-HOC CORRECTED ANALYSIS",
        "amendment_version": 1,
        "amendment_revision": 2,
        "new_api_calls": 0,
        "confirmatory_frozen_analyzer_succeeded": False,
        "primary_definition_changed": False,
        "repair": (
            "Canonicalize premise frozenset pair keys to sorted tuple CPDAG "
            "keys; missing or mismatched separating sets fail closed."
        ),
        "scope": (
            "Graph coverage, mechanism, and symbolic decomposition are "
            "post-hoc corrected; raw answers and primary correctness are unchanged."
        ),
    }


def _manifest(
    statistics: bytes, markdown: bytes, paths: Mapping[str, Path]
) -> Mapping[str, object]:
    return {
        "artifact_version": 1,
        **_amendment_metadata(),
        "base_snapshot": SNAPSHOT,
        "base_bindings": dict(EXPECTED),
        "source_bindings": {
            "amended_analysis.py": _sha256(PACKAGE / "amended_analysis.py"),
            "README.md": _sha256(PACKAGE / "README.md"),
            "tests/test_amended_analysis.py": _sha256(
                PACKAGE / "tests/test_amended_analysis.py"
            ),
            "ORIGINAL_ANALYZER_FAILURE.txt": _sha256(
                PACKAGE / "ORIGINAL_ANALYZER_FAILURE.txt"
            ),
        },
        "output_bindings": {
            "statistics.json": hashlib.sha256(statistics).hexdigest(),
            "RESULTS.md": hashlib.sha256(markdown).hexdigest(),
        },
        "input_paths": {
            name: str(path.relative_to(BASE_PACKAGE))
            for name, path in paths.items()
            if name != "manifest"
        },
    }


def amended_markdown(frozen_markdown: str) -> bytes:
    heading = "# ToolChoice confirmatory results"
    replacement = (
        "## Numerical results from the immutable raw run "
        "(post-hoc corrected analysis)"
    )
    if not frozen_markdown.startswith(heading):
        raise AmendmentError("stage=amendment: frozen markdown heading 漂移")
    body = frozen_markdown.replace(heading, replacement, 1)
    return (
        "# POST-HOC CORRECTED ANALYSIS\n\n"
        "The frozen analyzer failed before producing a report. This amendment "
        "changes no API data or primary definition; graph-derived sections are "
        "post-hoc corrected.\n\n"
        + body
    ).encode()


def run(output: Path) -> Mapping[str, object]:
    if not output.is_absolute():
        raise AmendmentError("stage=amendment: output 必须是绝对路径")
    paths = _base_paths()
    _validate_base(paths)
    frozen_analysis._separating_sets_match = separating_sets_match
    with tempfile.TemporaryDirectory() as temporary:
        report = dict(
            frozen_analysis.run_analysis(
                paths["manifest"],
                paths["items"],
                Path(temporary),
                freeze=paths["freeze"],
                run_identity=paths["run_identity"],
                results=paths["results"],
                bootstrap_samples=10000,
            )
        )
    amended = {
        **report,
        "artifact_version": 2,
        "analysis_amendment": dict(_amendment_metadata()),
    }
    statistics = frozen_analysis.canonical_json_bytes(amended)
    markdown = amended_markdown(frozen_analysis._results_markdown(amended))
    manifest = frozen_analysis.canonical_json_bytes(
        _manifest(statistics, markdown, paths)
    )
    write_new_files(
        {
            output / "statistics.json": statistics,
            output / "RESULTS.md": markdown,
            output / "AMENDMENT_MANIFEST.json": manifest,
        }
    )
    return amended


def main() -> None:
    parser = argparse.ArgumentParser(
        description="生成外置 POST-HOC CORRECTED ToolChoice analysis amendment。"
    )
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    run(args.output)


if __name__ == "__main__":
    main()
