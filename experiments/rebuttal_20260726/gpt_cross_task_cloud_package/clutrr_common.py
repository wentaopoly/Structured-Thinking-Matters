"""Immutable primitives used by the standalone CLUTRR experiment package."""
from __future__ import annotations

from enum import Enum
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Mapping, Sequence


class ErrorClass(str, Enum):
    """The three terminal error dispositions; callers must not add a fourth."""

    GLOBAL_HARD_STOP = "global_hard_stop"
    ITEM_PROTOCOL_INCORRECT = "item_protocol_incorrect"
    FALLBACK_ELIGIBLE = "fallback_eligible"


class DurabilityUncertainError(RuntimeError):
    """Rename succeeded but the containing directory could not be fsynced.

    The target may be visible, but it is deliberately not accepted on recovery:
    ``stabilize_run_tree`` returns it in ``requires_replay``.  This conservative
    in-process journal covers the otherwise unobservable rename/fsync power-loss
    window; long-lived runners should also persist their request-start record.
    """


_UNCERTAIN_TARGETS: set[str] = set()


def canonical(value: object) -> str:
    """Canonical JSON for hashes and durable protocol records."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def canonical_sha256(value: object) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _fsync_directory(directory: Path) -> None:
    descriptor = os.open(str(directory), os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _uncertainty_marker(target: Path) -> Path:
    return target.with_name(f".{target.name}.durability-uncertain")


def _record_uncertainty(target: Path) -> None:
    """Persist the known unsafe rename window after its directory fsync failed."""
    marker = _uncertainty_marker(target)
    descriptor = os.open(str(marker), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(descriptor, str(target).encode("utf-8"))
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    _fsync_directory(target.parent)


def _clear_uncertainty(target: Path) -> None:
    marker = _uncertainty_marker(target)
    if marker.exists():
        marker.unlink()
        _fsync_directory(target.parent)


def durable_json(path: str | Path, value: object) -> None:
    """Write JSON via file fsync, atomic replacement, then directory fsync."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=target.parent)
    temporary = Path(temporary_name)
    replaced = False
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(canonical(value))
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target)
        replaced = True
        _fsync_directory(target.parent)
        _UNCERTAIN_TARGETS.discard(str(target.resolve()))
        _clear_uncertainty(target)
    except OSError as error:
        if replaced:
            _UNCERTAIN_TARGETS.add(str(target.resolve()))
            try:
                _record_uncertainty(target)
            except OSError:
                # The in-process journal still makes the active run conservative.
                pass
            raise DurabilityUncertainError(
                f"stage=durable_json target={target}: replacement is visible but directory fsync failed"
            ) from error
        raise
    finally:
        if temporary.exists():
            temporary.unlink()


def stabilize_run_tree(run_root: str | Path) -> dict[str, object]:
    """Inspect a run tree without following links or promoting temp files.

    A visible target recorded in the rename/fsync uncertainty window is not
    promoted: it remains a replay requirement.  Orphan temporary files are left
    untouched for audit and independently make the tree unstable.
    """
    root = Path(run_root)
    rejected_symlinks: list[str] = []
    orphan_temps: list[str] = []
    requires_replay: list[str] = []
    if not root.exists() or root.is_symlink():
        if root.is_symlink():
            rejected_symlinks.append(str(root))
        return {"stable": False, "rejected_symlinks": rejected_symlinks, "orphan_temps": orphan_temps, "requires_replay": requires_replay}
    for current, directories, files in os.walk(root, followlinks=False):
        current_path = Path(current)
        for name in tuple(directories):
            candidate = current_path / name
            if candidate.is_symlink():
                rejected_symlinks.append(str(candidate))
                directories.remove(name)
        for name in files:
            candidate = current_path / name
            if candidate.is_symlink():
                rejected_symlinks.append(str(candidate))
            elif name.endswith(".tmp"):
                orphan_temps.append(str(candidate))
            elif name.endswith(".durability-uncertain"):
                target_name = name.removeprefix(".").removesuffix(".durability-uncertain")
                target = candidate.with_name(target_name)
                if target.exists() and not target.is_symlink():
                    requires_replay.append(str(target))
                else:
                    orphan_temps.append(str(candidate))
            elif str(candidate.resolve()) in _UNCERTAIN_TARGETS:
                requires_replay.append(str(candidate))
    stable = not rejected_symlinks and not orphan_temps and not requires_replay
    return {"stable": stable, "rejected_symlinks": sorted(rejected_symlinks), "orphan_temps": sorted(orphan_temps), "requires_replay": sorted(requires_replay)}


def classify_error(error: BaseException) -> ErrorClass:
    """Classify errors once, with hard-stop authentication/authorization first."""
    message = str(error).lower()
    if any(token in message for token in ("authentication", "authorization", "unauthorized", "forbidden", "api key")):
        return ErrorClass.GLOBAL_HARD_STOP
    if isinstance(error, (ValueError, TypeError, json.JSONDecodeError)):
        return ErrorClass.ITEM_PROTOCOL_INCORRECT
    return ErrorClass.FALLBACK_ELIGIBLE


_QUALIFICATION_HISTORY = (256, 128, 64)


def validate_concurrency_history(history: Sequence[int]) -> tuple[int, int, int]:
    normalized = tuple(history)
    if normalized != _QUALIFICATION_HISTORY:
        raise ValueError("concurrency history must be exactly 256, 128, 64")
    return _QUALIFICATION_HISTORY


def next_concurrency_for_error(history: Sequence[int], error_class: ErrorClass) -> int | None:
    validated = validate_concurrency_history(history)
    if not isinstance(error_class, ErrorClass):
        raise ValueError("unknown ErrorClass")
    if error_class is ErrorClass.GLOBAL_HARD_STOP:
        return None
    return validated[-1] if error_class is ErrorClass.FALLBACK_ELIGIBLE else None
