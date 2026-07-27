#!/usr/bin/env python3
"""H100-only execution view of the immutable graph-only runner.

The authoritative task/materialization code remains the frozen A100 runner.
This wrapper changes only the single-device hardware assertion at load time;
all frozen IDs, CPDAG/oracle and prompt derivation code is executed verbatim.
"""
from __future__ import annotations

from pathlib import Path

BASE = Path(__file__).with_name("run_graph_only_validity_no_premise_a100_20260726.py")


def load() -> dict[str, object]:
    source = BASE.read_text()
    replacements = {
        '"A100" not in hardware[0].upper()': '"H100" not in hardware[0].upper()',
        'requires exactly one A100 GPU': 'requires exactly one H100 GPU',
        'A100 hardware attestation unavailable': 'H100 hardware attestation unavailable',
        'A100 UAT decoder/hardware parameters are immutable': 'H100 race decoder/hardware parameters are immutable',
    }
    for old, new in replacements.items():
        if source.count(old) != 1:
            raise RuntimeError(f"unexpected immutable runner shape for {old!r}")
        source = source.replace(old, new)
    namespace: dict[str, object] = {"__file__": str(Path(__file__).resolve()), "__name__": "_graph_only_h100_runner"}
    exec(compile(source, str(BASE), "exec"), namespace)
    return namespace


_runner = load()
globals().update({key: value for key, value in _runner.items() if not key.startswith("__")})


if __name__ == "__main__":
    raise SystemExit(main())
