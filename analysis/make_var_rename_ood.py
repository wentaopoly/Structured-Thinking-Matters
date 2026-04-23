"""Generate a variable-rename OOD variant of corr2cause test.

Substitutes A,B,C,D,E,F → X1,X2,X3,X4,X5,X6 inside the `input` field using
word-boundary regex. Preserves label and num_variables. Output CSV is
consumable by `run.py --dataset-path <path>`.

Usage:
    python analysis/make_var_rename_ood.py
    → datasets/corr2cause_test_var_rename.csv
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from datasets import load_dataset

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "datasets" / "corr2cause_test_var_rename.csv"


SUBS = {
    "A": "X1", "B": "X2", "C": "X3",
    "D": "X4", "E": "X5", "F": "X6",
}
# Word-boundary so we don't break "All", "Among", etc.
PATTERN = re.compile(r"\b([A-F])\b")


def rename(text: str) -> str:
    return PATTERN.sub(lambda m: SUBS[m.group(1)], text)


def main() -> None:
    ds = load_dataset("causal-nlp/corr2cause", split="test")
    df = pd.DataFrame({
        "input": [rename(x) for x in ds["input"]],
        "label": ds["label"],
        "num_variables": ds["num_variables"],
    })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df)} rows → {OUT}")

    sample = df.iloc[0]
    print("\n--- sample[0] input ---")
    print(sample["input"][:400])


if __name__ == "__main__":
    main()
