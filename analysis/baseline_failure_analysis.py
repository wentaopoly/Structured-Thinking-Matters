"""Baseline-side error analysis for Corr2Cause full runs.

This complements structured CPDAG failure analysis.  Baseline runs have no
intermediate graph object, so the analysis focuses on paired error sets and
lightweight cues in the free-form answer text rather than CPDAG correctness.

Usage:
    python analysis/baseline_failure_analysis.py

Writes:
    analysis/baseline_failure_analysis.json
    analysis/baseline_failure_analysis.md
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from datasets import Dataset
from sklearn.metrics import f1_score


REPO = Path(__file__).resolve().parent.parent
EXP = REPO / "experiments"
OUT_JSON = REPO / "analysis" / "baseline_failure_analysis.json"
OUT_MD = REPO / "analysis" / "baseline_failure_analysis.md"


@dataclass(frozen=True)
class Pair:
    label: str
    baseline: str
    structured: str
    model: str


DEFAULT_PAIRS = [
    Pair(
        label="q35",
        baseline="baseline-enhanced-full",
        structured="structured-v2-full",
        model="Qwen3.5-27B",
    ),
    Pair(
        label="q36",
        baseline="qwen36-baseline-full-aligned",
        structured="qwen36-structured-full-aligned-stopfix",
        model="Qwen3.6-27B",
    ),
]


def load_corr2cause_test():
    """Load Corr2Cause test split without touching the HF cache lock.

    `datasets.load_dataset()` tries to create a lock file in the global
    HuggingFace cache, which may be read-only in sandboxed runs.  Reading the
    cached Arrow file directly avoids network access and cache writes.
    """
    candidates = sorted(
        Path("/home/nextron/.cache/huggingface/datasets").glob(
            "causal-nlp___corr2cause/default/*/*/corr2cause-test.arrow"
        )
    )
    if not candidates:
        raise FileNotFoundError(
            "Could not find cached corr2cause-test.arrow under "
            "/home/nextron/.cache/huggingface/datasets"
        )
    return Dataset.from_file(str(candidates[-1]))


def load_results(name: str) -> dict:
    with open(EXP / name / "results.json") as f:
        return json.load(f)


def read_answer(run: str, idx: int) -> str:
    path = EXP / run / "final_answers" / f"sample_{idx}.txt"
    try:
        return path.read_text()
    except FileNotFoundError:
        return ""


def split_hypothesis(text: str) -> str:
    parts = text.split("Hypothesis:", 1)
    return parts[1].strip() if len(parts) > 1 else text.strip()


def cue_labels(text: str, template: str, label: int, pred: int) -> list[str]:
    """Heuristic labels for baseline answer traces.

    These are not mutually exclusive and should be treated as qualitative
    audit cues, not ground-truth failure-mode labels.
    """
    t = text.lower()
    cues = []
    if label == 1 and pred == 0 and re.search(
        r"cannot (?:be )?(?:determine|deduce|infer)|not enough|insufficient|"
        r"direction (?:is )?(?:unknown|ambiguous)|observational data alone",
        t,
    ):
        cues.append("over-conservative")
    if re.search(
        r"complete graph|complete skeleton|all pairs (?:are )?(?:correlated|"
        r"dependent)|correlat(?:es|ion).*skeleton|marginal .* adjacency",
        t,
    ):
        cues.append("marginal-correlation-as-adjacency")
    if re.search(
        r"direct edge.*(?:cannot|can not|never).*blocked|direct edge.*always open|"
        r"if .* independent given .* no direct edge",
        t,
    ):
        cues.append("ci-removes-edge-reasoning")
    if template in {"parent", "child", "non-parent ancestor", "non-child descendant"}:
        cues.append("direction-or-path-query")
    if template in {"has_collider", "has_confounder"}:
        cues.append("collider-confounder-query")
    answer_markers = re.findall(r"answer:\s*(yes|no)\b", t)
    if len(set(answer_markers)) > 1:
        cues.append("answer-self-correction")
    if not cues:
        cues.append("uncategorized")
    return cues


def counts_by(items: Iterable[dict], key: str) -> dict:
    return dict(Counter(item[key] for item in items))


def nested_counts(items: Iterable[dict], outer: str, inner: str) -> dict:
    out: dict[str, Counter] = defaultdict(Counter)
    for item in items:
        out[str(item[outer])][str(item[inner])] += 1
    return {k: dict(v) for k, v in out.items()}


def analyze_pair(pair: Pair, dataset) -> dict:
    base = load_results(pair.baseline)
    struct = load_results(pair.structured)
    labels = base["labels"]
    base_preds = base["predictions"]
    struct_preds = struct["predictions"]
    num_vars = base.get("num_variables", struct.get("num_variables", []))
    assert labels == struct["labels"], f"label mismatch for {pair}"

    records = []
    for i, (y, pb, ps) in enumerate(zip(labels, base_preds, struct_preds)):
        b_right = pb == y
        s_right = ps == y
        if b_right:
            continue
        row = dataset[i]
        text = read_answer(pair.baseline, i)
        rec = {
            "idx": i,
            "label": int(y),
            "baseline_pred": int(pb),
            "structured_pred": int(ps),
            "structured_correct": bool(s_right),
            "paired_set": "baseline_wrong_structured_correct"
            if s_right
            else "both_wrong",
            "error_type": "FN" if y == 1 and pb == 0 else "FP",
            "num_variables": int(num_vars[i]) if num_vars else int(row["num_variables"]),
            "template": row.get("template", ""),
            "hypothesis": split_hypothesis(row["input"]),
            "cues": cue_labels(text, row.get("template", ""), int(y), int(pb)),
        }
        records.append(rec)

    cue_counter = Counter()
    for rec in records:
        cue_counter.update(rec["cues"])

    rescued = [r for r in records if r["paired_set"] == "baseline_wrong_structured_correct"]
    both_wrong = [r for r in records if r["paired_set"] == "both_wrong"]

    return {
        "label": pair.label,
        "model": pair.model,
        "baseline_run": pair.baseline,
        "structured_run": pair.structured,
        "n": len(labels),
        "baseline_f1_yes": f1_score(labels, base_preds, pos_label=1, zero_division=0),
        "structured_f1_yes": f1_score(labels, struct_preds, pos_label=1, zero_division=0),
        "baseline_wrong": len(records),
        "baseline_wrong_structured_correct": len(rescued),
        "both_wrong": len(both_wrong),
        "error_type_counts": counts_by(records, "error_type"),
        "paired_set_counts": counts_by(records, "paired_set"),
        "num_variables_counts": counts_by(records, "num_variables"),
        "template_counts": counts_by(records, "template"),
        "paired_by_template": nested_counts(records, "template", "paired_set"),
        "paired_by_num_variables": nested_counts(records, "num_variables", "paired_set"),
        "cue_counts": dict(cue_counter),
        "examples": {
            "baseline_wrong_structured_correct": rescued[:10],
            "both_wrong": both_wrong[:10],
        },
        "records": records,
    }


def md_table(headers: list[str], rows: list[list[object]]) -> list[str]:
    out = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        out.append("| " + " | ".join(str(x) for x in row) + " |")
    return out


def render_markdown(results: list[dict]) -> str:
    lines = [
        "# Baseline Error Analysis",
        "",
        "Scope: full Corr2Cause test set. This analysis describes mistakes made "
        "by the direct baseline and whether the paired structured run fixes "
        "them.",
        "",
        "Cue labels are heuristic tags from baseline free-form answer text; "
        "they are audit aids, not mutually exclusive ground-truth categories.",
        "",
        "## Summary",
        "",
    ]
    rows = []
    for r in results:
        rows.append([
            r["model"],
            f"`{r['baseline_run']}`",
            f"`{r['structured_run']}`",
            r["baseline_wrong"],
            r["baseline_wrong_structured_correct"],
            r["both_wrong"],
            f"{r['baseline_f1_yes']:.4f}",
            f"{r['structured_f1_yes']:.4f}",
        ])
    lines.extend(md_table(
        [
            "Model", "Baseline", "Structured", "Baseline wrong",
            "Fixed by structured", "Both wrong", "Base F1", "Struct F1",
        ],
        rows,
    ))

    for r in results:
        lines.extend([
            "",
            f"## {r['model']}",
            "",
            "### Error Type",
            "",
        ])
        lines.extend(md_table(
            ["Type", "Count"],
            [[k, v] for k, v in sorted(r["error_type_counts"].items())],
        ))
        lines.extend(["", "### By Variables", ""])
        lines.extend(md_table(
            ["Variables", "Count"],
            [[k, v] for k, v in sorted(r["num_variables_counts"].items(), key=lambda kv: int(kv[0]))],
        ))
        lines.extend(["", "### Top Templates", ""])
        lines.extend(md_table(
            ["Template", "Count"],
            [[k, v] for k, v in Counter(r["template_counts"]).most_common()],
        ))
        lines.extend(["", "### Heuristic Cues", ""])
        lines.extend(md_table(
            ["Cue", "Count"],
            [[k, v] for k, v in Counter(r["cue_counts"]).most_common()],
        ))
        lines.extend(["", "### Representative Rescued Errors", ""])
        lines.extend(md_table(
            ["Idx", "Type", "n", "Template", "Hypothesis", "Cues"],
            [
                [
                    e["idx"], e["error_type"], e["num_variables"],
                    e["template"], e["hypothesis"].replace("|", "\\|"),
                    ", ".join(e["cues"]),
                ]
                for e in r["examples"]["baseline_wrong_structured_correct"][:6]
            ],
        ))
        lines.extend(["", "### Representative Both-Wrong Errors", ""])
        lines.extend(md_table(
            ["Idx", "Type", "n", "Template", "Hypothesis", "Cues"],
            [
                [
                    e["idx"], e["error_type"], e["num_variables"],
                    e["template"], e["hypothesis"].replace("|", "\\|"),
                    ", ".join(e["cues"]),
                ]
                for e in r["examples"]["both_wrong"][:6]
            ],
        ))

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    dataset = load_corr2cause_test()
    results = [
        analyze_pair(pair, dataset)
        for pair in DEFAULT_PAIRS
        if (EXP / pair.baseline / "results.json").exists()
        and (EXP / pair.structured / "results.json").exists()
    ]
    OUT_JSON.write_text(json.dumps(results, indent=2))
    OUT_MD.write_text(render_markdown(results))
    print(f"Wrote {OUT_JSON}")
    print(f"Wrote {OUT_MD}")


if __name__ == "__main__":
    main()
