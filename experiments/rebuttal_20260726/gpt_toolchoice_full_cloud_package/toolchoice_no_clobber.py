"""以原子 create-if-absent 语义提交不可覆盖的实验工件。"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Mapping


class NoClobberError(RuntimeError):
    """目标已存在、发生竞争或无法安全提交。"""


def _validate(files: Mapping[Path, bytes]) -> tuple[tuple[Path, bytes], ...]:
    entries = tuple(files.items())
    if not entries or any(not path.is_absolute() for path, _ in entries):
        raise NoClobberError("stage=no_clobber: 目标必须是非空绝对路径集合")
    parent = entries[0][0].parent
    if any(path.parent != parent or not isinstance(content, bytes) for path, content in entries):
        raise NoClobberError("stage=no_clobber: 目标必须同目录且内容必须为 bytes")
    if any(os.path.lexists(path) for path, _ in entries):
        raise NoClobberError("stage=no_clobber: 目标已存在，禁止覆盖")
    return entries


def _temporary(path: Path, content: bytes) -> Path:
    descriptor, name = tempfile.mkstemp(prefix=f".{path.name}.new.", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        if os.path.lexists(temporary):
            temporary.unlink()
        raise
    return temporary


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def write_new_files(files: Mapping[Path, bytes]) -> None:
    """提交完整文件；失败时保留已提交 partial，绝不删除或替换目标。"""
    entries = _validate(files)
    parent = entries[0][0].parent
    parent.mkdir(parents=True, exist_ok=True)
    temporaries: list[tuple[Path, Path]] = []
    try:
        for target, content in entries:
            temporaries.append((target, _temporary(target, content)))
        for target, temporary in temporaries:
            os.link(temporary, target)
        _fsync_directory(parent)
    except OSError as error:
        raise NoClobberError("stage=no_clobber: 原子新建失败；禁止覆盖或自动修复") from error
    finally:
        for _, temporary in temporaries:
            if os.path.lexists(temporary):
                temporary.unlink()
