"""ToolChoice live 生命周期的跨进程互斥。"""
from __future__ import annotations

import fcntl
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class RunLockError(RuntimeError):
    """另一进程已持有同一 live campaign 锁。"""


@contextmanager
def exclusive_run_lock(path: Path) -> Iterator[None]:
    """非阻塞持有 OS 级独占锁；进程退出时由内核自动释放。"""
    if not path.is_absolute():
        raise RunLockError("stage=lock: lock path 必须为绝对路径")
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags, 0o600)
    except OSError as error:
        raise RunLockError(f"stage=lock: 无法打开 {path}") from error
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RunLockError(
                f"stage=lock: 另一进程已持有 live 锁 {path}"
            ) from error
        yield
    finally:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        finally:
            os.close(descriptor)
