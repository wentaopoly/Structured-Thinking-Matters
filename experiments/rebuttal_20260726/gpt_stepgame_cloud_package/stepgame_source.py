"""Freeze, parse, select, and attest the corrected SpatialLM-StepGame subset."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import tempfile
import zipfile
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Iterable

from stepgame_solver import Edge, VALID_DIRECTIONS, solve_edges, verify_manifest


LABELS = ("left", "right", "above", "below", "upper-left", "upper-right", "lower-left", "lower-right", "overlap")
HOPS = (4, 6, 8, 10)
ARCHIVE_FILE = "data.zip"
ARCHIVE_SHA256 = "b1cf30213e53e768e2e6cf643245d55e179261093b9564e79d8bb95a2d64d6c8"
PINNED_FILE_SHA256 = {
    "correct.py": "381367daa3dfd0118a7587801dfacc21c19e0dab44f07902af2d856d5c07c2cf",
    "README_Fangjun-etal_2024.txt": "29546b7ccdfe253e279c4e0859354b897e826a912172f6d27d16099334bf6a6b",
}
SOURCE_URLS = {
    "doi": "https://doi.org/10.5518/1468",
    "archive": "https://archive.researchdata.leeds.ac.uk/1321/3/data.zip",
    "readme": "https://archive.researchdata.leeds.ac.uk/1321/1/README_Fangjun-etal_2024.txt",
    "correct_py": "https://archive.researchdata.leeds.ac.uk/1321/2/correct.py",
}
GROUP_DIRECTIONS = {
    "AA_left_BB": ("AA", "BB", "left"), "BB_right_AA": ("BB", "AA", "right"),
    "AA_over_BB": ("AA", "BB", "above"), "BB_below_AA": ("BB", "AA", "below"),
    "AA_lowerleft_BB": ("AA", "BB", "lower-left"), "BB_upperright_AA": ("BB", "AA", "upper-right"),
    "AA_lowerright_BB": ("AA", "BB", "lower-right"), "BB_upperleft_AA": ("BB", "AA", "upper-left"),
}
QUESTION = re.compile(r"^What is the relation of the agent (?P<source>\w+) to the agent (?P<target>\w+)\?$")


class SourceError(ValueError):
    """Raised when a frozen source or selection violates the protocol."""


@dataclass(frozen=True)
class Fact:
    sentence_id: int
    text: str


@dataclass(frozen=True)
class RawExample:
    source_file: str
    raw_bytes: bytes
    facts: tuple[Fact, ...]
    question_text: str
    question_source: str
    question_target: str
    answer: str

    @property
    def raw_example_sha256(self) -> str:
        return hashlib.sha256(self.raw_bytes).hexdigest()


def _parse_numbered_line(raw_line: bytes, source_file: str) -> tuple[int, str]:
    try:
        number, body = raw_line.decode("utf-8").rstrip("\r\n").split(" ", 1)
        return int(number), body
    except (UnicodeDecodeError, ValueError) as error:
        raise SourceError(f"{source_file}: 无法解析 bAbI 行") from error


def _finish_example(lines: list[bytes], source_file: str) -> RawExample:
    facts: list[Fact] = []
    question_text = question_source = question_target = answer = ""
    for expected, raw_line in enumerate(lines, start=1):
        number, body = _parse_numbered_line(raw_line, source_file)
        if number != expected:
            raise SourceError(f"{source_file}: 编号不连续，期望 {expected} 实得 {number}")
        if "\t" not in body:
            facts.append(Fact(number, body))
            continue
        parts = body.split("\t")
        if len(parts) != 3 or expected != len(lines) or parts[2] != "1":
            raise SourceError(f"{source_file}: 问题行格式非法")
        question_text, answer = parts[0], parts[1]
        match = QUESTION.fullmatch(question_text)
        if match is None or answer not in LABELS:
            raise SourceError(f"{source_file}: 问题或标签不受支持")
        question_source, question_target = match.group("source"), match.group("target")
    if not facts or not question_text:
        raise SourceError(f"{source_file}: 样本缺少事实或问题")
    return RawExample(source_file, b"".join(lines), tuple(facts), question_text, question_source, question_target, answer)


def parse_babi_examples(raw: bytes, source_file: str) -> tuple[RawExample, ...]:
    """Parse complete bAbI examples; malformed, unterminated input is rejected."""
    if not raw or not source_file:
        raise SourceError("来源内容和文件名不能为空")
    examples: list[RawExample] = []
    current: list[bytes] = []
    for line in raw.splitlines(keepends=True):
        number, body = _parse_numbered_line(line, source_file)
        if not current and number != 1:
            raise SourceError(f"{source_file}: 编号必须从 1 开始")
        if number == 1 and current:
            raise SourceError(f"{source_file}: 上一个样本未以问题行结束")
        current.append(line)
        if "\t" in body:
            examples.append(_finish_example(current, source_file))
            current = []
    if current:
        raise SourceError(f"{source_file}: 文件以未完成样本结束")
    if not examples:
        raise SourceError(f"{source_file}: 未解析到样本")
    return tuple(examples)


def _selection_key(example: RawExample, source_file_sha256: str) -> str:
    try:
        prefix = bytes.fromhex(source_file_sha256)
    except ValueError as error:
        raise SourceError("source_file_sha256 必须是十六进制 SHA-256") from error
    if len(prefix) != 32:
        raise SourceError("source_file_sha256 长度非法")
    return hashlib.sha256(prefix + example.raw_bytes).hexdigest()


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _archive_record(source_dir: Path) -> dict[str, str]:
    archive = source_dir / ARCHIVE_FILE
    if not archive.is_file():
        raise SourceError(f"缺少官方 archive 保留件: {archive}")
    digest = _file_sha256(archive)
    if digest != ARCHIVE_SHA256:
        raise SourceError(f"官方 archive SHA-256 不匹配: {digest}")
    return {"file": ARCHIVE_FILE, "sha256": digest, "url": SOURCE_URLS["archive"]}


def _required_source_files() -> tuple[str, ...]:
    return tuple(f"qa{hop}_{kind}.txt" for hop in HOPS for kind in ("valid", "test"))


def _verify_pinned_file(path: Path, expected_sha256: str) -> None:
    if not path.is_file():
        raise SourceError(f"缺少冻结文件: {path.name}")
    actual = _file_sha256(path)
    if actual != expected_sha256:
        raise SourceError(f"冻结文件 SHA-256 不匹配: {path.name}")


def _verify_archive_members(source_dir: Path) -> None:
    try:
        with zipfile.ZipFile(source_dir / ARCHIVE_FILE) as archive:
            for filename in _required_source_files():
                try:
                    archived = archive.read(f"data/correct_noise/{filename}")
                except KeyError as error:
                    raise SourceError(f"archive 缺少 correct_noise/{filename}") from error
                if archived != (source_dir / filename).read_bytes():
                    raise SourceError(f"源文件不匹配 archive: {filename}")
    except zipfile.BadZipFile as error:
        raise SourceError("官方 archive 不是有效 ZIP") from error


def _verify_source_material(source_dir: Path) -> dict[str, str]:
    archive = _archive_record(source_dir)
    _verify_archive_members(source_dir)
    for filename, digest in PINNED_FILE_SHA256.items():
        _verify_pinned_file(source_dir / filename, digest)
    return archive


def select_cells(examples: Iterable[RawExample], source_file_sha256: str, per_cell: int) -> dict[str, tuple[RawExample, ...]]:
    """Select a fixed count per label by the protocol's SHA-256 ordering."""
    if per_cell < 1:
        raise SourceError("每个 cell 的数量必须为正")
    grouped = {label: [] for label in LABELS}
    for example in examples:
        grouped[example.answer].append(example)
    selected: dict[str, tuple[RawExample, ...]] = {}
    for label, candidates in grouped.items():
        if len(candidates) < per_cell:
            raise SourceError(f"标签 cell 不足: {label} 需要 {per_cell}，仅有 {len(candidates)}")
        ordered = sorted(candidates, key=lambda example: _selection_key(example, source_file_sha256))
        selected[label] = tuple(ordered[:per_cell])
    return selected


def _template_values(path: Path) -> dict[str, tuple[str, ...]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    values: dict[str, tuple[str, ...]] = {}
    for statement in tree.body:
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name):
            name = statement.targets[0].id
            if name in GROUP_DIRECTIONS:
                value = ast.literal_eval(statement.value)
                if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                    raise SourceError(f"冻结模板 {name} 的类型非法")
                values[name] = tuple(value)
    if set(values) != set(GROUP_DIRECTIONS):
        raise SourceError("冻结 correct.py 缺少方向模板组")
    return values


def _template_pattern(template: str) -> re.Pattern[str]:
    marker = template.replace("AA", "{AA}").replace("BB", "{BB}")
    escaped = re.escape(marker)
    seen: set[str] = set()

    def replacement(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in seen:
            return f"(?P={name})"
        seen.add(name)
        return f"(?P<{name}>\\w+)"

    pattern = re.compile(r"\\\{(AA|BB)\\\}").sub(replacement, escaped)
    return re.compile(f"^{pattern}$")


def build_template_index(correct_py: Path) -> tuple[tuple[re.Pattern[str], str, str, str], ...]:
    """Load the official frozen template groups without inferring sentence semantics."""
    indexed: list[tuple[re.Pattern[str], str, str, str]] = []
    for group, templates in _template_values(correct_py).items():
        source_marker, target_marker, direction = GROUP_DIRECTIONS[group]
        for template in templates:
            indexed.append((_template_pattern(template), source_marker, target_marker, direction))
    return tuple(indexed)


def parse_fact(fact: Fact, templates: Iterable[tuple[re.Pattern[str], str, str, str]]) -> Edge:
    for pattern, source_marker, target_marker, direction in templates:
        match = pattern.fullmatch(fact.text)
        if match is not None:
            return Edge(match.group(source_marker), match.group(target_marker), direction, fact.sentence_id)
    raise SourceError(f"sentence_id={fact.sentence_id}: 未匹配冻结 correct.py 模板: {fact.text}")


def _validate_reconstruction_metadata(split: str, hop: int, source_file: str, source_hash: str) -> None:
    expected_kind = "valid" if split == "dev" else "test"
    if split not in {"dev", "test"} or hop not in HOPS:
        raise SourceError("split 或 hop 不在冻结协议内")
    if source_file != f"qa{hop}_{expected_kind}.txt":
        raise SourceError("source_file 与 split/hop 不一致")
    try:
        valid_hash = len(bytes.fromhex(source_hash)) == 32
    except ValueError as error:
        raise SourceError("source_file_sha256 非法") from error
    if not valid_hash:
        raise SourceError("source_file_sha256 非法")


def reconstruct_manifest_item(raw_example: bytes, split: str, hop: int, source_file: str, source_file_sha256: str, correct_py: Path) -> dict[str, object]:
    """Rebuild one manifest item from exact bAbI bytes and pinned template metadata."""
    if not isinstance(raw_example, bytes):
        raise SourceError("raw_example 必须为 bytes")
    _validate_reconstruction_metadata(split, hop, source_file, source_file_sha256)
    _verify_pinned_file(correct_py, PINNED_FILE_SHA256["correct.py"])
    examples = parse_babi_examples(raw_example, source_file)
    if len(examples) != 1:
        raise SourceError("raw_example 必须恰好包含一个完整 bAbI 样本")
    return _item(examples[0], source_file_sha256, build_template_index(correct_py), split, hop)


def _item(example: RawExample, source_hash: str, templates: Iterable[tuple[re.Pattern[str], str, str, str]], split: str, hop: int) -> dict[str, object]:
    story = tuple(parse_fact(fact, templates) for fact in example.facts)
    answer = solve_edges(story, example.question_source, example.question_target)
    if answer != example.answer:
        raise SourceError(f"{example.source_file}:{example.raw_example_sha256} gold 不一致，标签={example.answer} 求解={answer}")
    digest = example.raw_example_sha256
    return {"id": f"stepgame:{split}:k{hop}:{example.answer}:{digest}", "split": split, "hop": hop,
            "label": example.answer, "source_file": example.source_file, "source_file_sha256": source_hash,
            "raw_example_sha256": digest, "raw_example": example.raw_bytes.decode("utf-8"),
            "story_text": [asdict(fact) for fact in example.facts],
            "story": [asdict(edge) for edge in story], "question": {"source": example.question_source,
            "target": example.question_target, "text": example.question_text}, "answer": example.answer}


def _atomic_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


def build_manifests(source_dir: Path, manifest_dir: Path) -> dict[str, object]:
    """Build the protocol-fixed 36 dev and 360 test records and a gate report."""
    archive = _verify_source_material(source_dir)
    templates = build_template_index(source_dir / "correct.py")
    manifests: dict[str, list[dict[str, object]]] = {"dev": [], "test": []}
    seen_raw: set[str] = set()
    inventory: list[dict[str, str]] = []
    for hop in HOPS:
        for split, count in (("dev", 1), ("test", 10)):
            filename = f"qa{hop}_{'valid' if split == 'dev' else 'test'}.txt"
            raw = (source_dir / filename).read_bytes()
            source_hash = hashlib.sha256(raw).hexdigest()
            inventory.append({"file": filename, "sha256": source_hash})
            cells = select_cells(parse_babi_examples(raw, filename), source_hash, count)
            for label in LABELS:
                for example in cells[label]:
                    if example.raw_example_sha256 in seen_raw:
                        raise SourceError(f"重复内容或 dev/test 重叠: {example.raw_example_sha256}")
                    seen_raw.add(example.raw_example_sha256)
                    manifests[split].append(_item(example, source_hash, templates, split, hop))
    for split, expected in (("dev", 36), ("test", 360)):
        manifest = manifests[split]
        if len(manifest) != expected:
            raise SourceError(f"{split} manifest 数量错误: {len(manifest)}")
        _atomic_json(manifest_dir / f"stepgame_{split}.json", manifest)
    gates = {split: verify_manifest(manifest_dir / f"stepgame_{split}.json") for split in manifests}
    gate = {"protocol": "SpatialLM-StepGame corrected-noise frozen selection v1", "counts": {key: len(value) for key, value in manifests.items()},
            "archive": archive, "source_files": inventory, "solver": gates,
            "ok": all(report["ok"] for report in gates.values())}
    _atomic_json(manifest_dir / "stepgame_gold_gate.json", gate)
    provenance = {"dataset": "SpatialLM-StepGame", "urls": SOURCE_URLS, "license": "MIT",
                  "download_date": date.today().isoformat(), "archive": archive,
                  "source_files": [{"file": path.name, "sha256": _file_sha256(path)}
                  for path in sorted(source_dir.iterdir()) if path.is_file()], "selected_files": inventory,
                  "manifest_sha256": {split: hashlib.sha256((manifest_dir / f"stepgame_{split}.json").read_bytes()).hexdigest()
                  for split in manifests}}
    _atomic_json(manifest_dir / "stepgame_provenance.json", provenance)
    return gate


def main() -> None:
    parser = argparse.ArgumentParser(description="构建并验证冻结的 StepGame source manifest。")
    parser.add_argument("--source-dir", type=Path, default=Path(__file__).with_name("data") / "source")
    parser.add_argument("--manifest-dir", type=Path, default=Path(__file__).with_name("data") / "manifests")
    args = parser.parse_args()
    print(json.dumps(build_manifests(args.source_dir, args.manifest_dir), ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
