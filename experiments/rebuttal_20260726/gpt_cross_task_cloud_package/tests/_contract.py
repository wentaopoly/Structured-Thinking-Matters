"""Shared, dependency-free helpers for the CLUTRR package contract tests."""
from __future__ import annotations

import importlib
import sys
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))


def package_module(name: str):
    """Import a top-level module from the independently runnable package root."""
    return importlib.import_module(name)


def raw_row(*, task: int = 4, answer: str = "grandfather") -> dict[str, object]:
    """A minimal CLUTRR-like source row with a disconnected-but-visible edge."""
    return {
        "id": "source-0042",
        "task": task,
        "story": [
            {"subject": "Ada", "relation": "mother", "object": "Bea"},
            {"subject": "Bea", "relation": "mother", "object": "Cia"},
            {"subject": "Dax", "relation": "father", "object": "Eli"},
        ],
        "query": {"subject": "Ada", "object": "Cia"},
        "answer": answer,
    }
