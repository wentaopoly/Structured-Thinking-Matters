"""Client-observed half-open request interval tracking."""
from __future__ import annotations

from contextlib import contextmanager
from threading import Lock
from typing import Iterator, Mapping, Sequence


class HalfOpenTickTracker:
    """Serializes accounting ticks; it does not claim server-side concurrency."""

    def __init__(self, limit: int) -> None:
        if limit < 1:
            raise ValueError("limit must be positive")
        self.limit = limit
        self._lock = Lock()
        self._active = 0
        self._highwater = 0
        self._tick = 0
        self._trace: list[dict[str, int | str]] = []

    @property
    def active(self) -> int:
        with self._lock:
            return self._active

    @property
    def highwater(self) -> int:
        with self._lock:
            return self._highwater

    def _record(self, kind: str) -> None:
        self._tick += 1
        self._trace.append({"kind": kind, "tick": self._tick, "active": self._active})

    @contextmanager
    def tick(self) -> Iterator[None]:
        with self._lock:
            if self._active >= self.limit:
                raise RuntimeError(f"client concurrency limit {self.limit} exceeded")
            self._active += 1
            self._highwater = max(self._highwater, self._active)
            self._record("enter")
        try:
            yield
        finally:
            with self._lock:
                self._active -= 1
                if self._active < 0:
                    raise RuntimeError("tracker active count underflow")
                self._record("exit")

    def trace(self) -> list[dict[str, int | str]]:
        with self._lock:
            return [dict(event) for event in self._trace]

    @staticmethod
    def replay(trace: Sequence[Mapping[str, object]]) -> dict[str, int]:
        active = 0
        highwater = 0
        last_tick = 0
        for event in trace:
            tick = event["tick"]
            if not isinstance(tick, int) or tick <= last_tick:
                raise ValueError("trace ticks must be strictly increasing")
            last_tick = tick
            kind = event["kind"]
            active += 1 if kind == "enter" else -1 if kind == "exit" else 0
            if active < 0:
                raise ValueError("trace exits before enters")
            recorded = event["active"]
            if recorded != active:
                raise ValueError("trace active value disagrees with replay")
            highwater = max(highwater, active)
        return {"active": active, "highwater": highwater, "ticks": last_tick}
