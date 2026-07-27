#!/usr/bin/env python3
"""Independent H100 view of the graph-only durable-artifact validator."""
from __future__ import annotations

from pathlib import Path

BASE = Path(__file__).parents[1] / "analysis/validate_graph_only_validity_no_premise_a100_20260726.py"


def load() -> dict[str, object]:
    source = BASE.read_text()
    replacements = {
        'scripts/run_graph_only_validity_no_premise_a100_20260726.py': (
            'scripts/run_graph_only_validity_no_premise_h100_20260727.py',
            2,
        ),
        '"A100" not in str(hardware[0]).upper()': (
            '"H100" not in str(hardware[0]).upper()',
            1,
        ),
    }
    for old, (new, expected_count) in replacements.items():
        if source.count(old) != expected_count:
            raise RuntimeError(f"unexpected validator shape for {old!r}")
        source = source.replace(old, new)
    namespace: dict[str, object] = {"__file__": str(Path(__file__).resolve()), "__name__": "_graph_only_h100_validator"}
    exec(compile(source, str(BASE), "exec"), namespace)
    return namespace


_validator = load()
globals().update({key: value for key, value in _validator.items() if not key.startswith("__")})


if __name__ == "__main__":
    raise SystemExit(main())
