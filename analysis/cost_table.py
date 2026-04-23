"""Approximate token/time cost per experiment.

For API experiments, reads `usage.json` (exact OpenAI usage).
For vllm experiments, estimates tokens by character-count / 4 on raw text
files in kg_generation/ and final_answers/. This is a rough proxy; it
undercounts CJK and overcounts code-heavy content. Close enough for a
relative cost comparison across methods.

Outputs:
  - analysis/cost_table.json  (machine-readable)
  - stdout markdown table     (paste into paper)
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EXP = REPO / "experiments"


def _approx_tokens_from_text(text: str) -> int:
    return max(1, len(text) // 4)


def _scan_dir_tokens(dir_path: Path) -> int:
    if not dir_path.is_dir():
        return 0
    total = 0
    for f in dir_path.iterdir():
        if not f.is_file():
            continue
        try:
            total += _approx_tokens_from_text(f.read_text(errors="ignore"))
        except Exception:
            continue
    return total


def summarise_experiment(exp_dir: Path) -> dict | None:
    if not (exp_dir / "evaluation.json").exists():
        return None
    try:
        eval_json = json.loads((exp_dir / "evaluation.json").read_text())
    except Exception:
        return None

    out = {
        "name": exp_dir.name,
        "n": eval_json.get("n_samples", 0),
        "f1": eval_json.get("f1_yes", float("nan")),
    }

    usage_path = exp_dir / "usage.json"
    if usage_path.exists():
        u = json.loads(usage_path.read_text())
        totals = u.get("totals", u)
        out["source"] = "usage.json"
        out["prompt_tokens"] = totals.get("prompt_tokens", 0)
        out["completion_tokens"] = totals.get("completion_tokens", 0)
        out["reasoning_tokens"] = totals.get(
            "reasoning_tokens", totals.get("completion_tokens_details", {})
                                         .get("reasoning_tokens", 0)
        )
        out["total_tokens"] = totals.get("total_tokens",
                                         out["prompt_tokens"] + out["completion_tokens"])
    else:
        turn1 = _scan_dir_tokens(exp_dir / "kg_generation")
        turn2 = _scan_dir_tokens(exp_dir / "final_answers")
        out["source"] = "char/4 approx"
        out["turn1_tokens_est"] = turn1
        out["turn2_tokens_est"] = turn2
        out["completion_tokens"] = turn1 + turn2
    return out


def main() -> None:
    rows: list[dict] = []
    for d in sorted(EXP.iterdir()):
        if not d.is_dir():
            continue
        s = summarise_experiment(d)
        if s is not None and s["n"] > 0:
            rows.append(s)

    out_json = REPO / "analysis" / "cost_table.json"
    with open(out_json, "w") as f:
        json.dump(rows, f, indent=2)

    print("| Experiment | n | F1 | Compl tokens (total) | per-sample | Source |")
    print("|---|---:|---:|---:|---:|---|")
    for r in rows:
        per = r["completion_tokens"] / max(1, r["n"])
        print(
            f"| {r['name']:<55s} | {r['n']:>4d} | {r['f1']:.4f} | "
            f"{r['completion_tokens']:>12,d} | {per:>8.0f} | {r['source']} |"
        )
    print(f"\n[Wrote] {out_json}")


if __name__ == "__main__":
    main()
