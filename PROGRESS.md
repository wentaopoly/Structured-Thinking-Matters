# GPT-5.4-mini Full Run — FINAL

> Run completed 2026-04-23 21:33. All 1162 samples × 2 turns done.

## 🎯 Final Numbers

| Method | F1(Yes) | Accuracy | Precision | Recall | FN | FP |
|---|---|---|---|---|---|---|
| **NEW Structured (v3)** | **0.8858** | **0.9647** | 0.888 | **0.883** | **21** | 20 |
| OLD Structured (v1) | 0.7470 | 0.9277 | 0.816 | 0.689 | 56 | 28 |
| Baseline (free CoT) | 0.8539 | 0.9561 | 0.882 | 0.828 | 31 | 20 |

### Deltas

- **v3 vs Baseline: F1 +3.19pp, Recall +5.56pp, FN 31→21**
- **v3 vs v1 OLD: F1 +13.88pp** (M1' mechanism fix value)
- v1 vs Baseline: F1 −10.69pp (original "disaster" configuration)

### By complexity

| n | samples | positives | v3 F1 | v1 F1 | baseline F1 | Δ(v3 − base) |
|---|---|---|---|---|---|---|
| 2 | 6 | 0 | — | — | — | — |
| 3 | 48 | 3 | 1.0000 | 1.000 | 1.0000 | +0.00pp |
| 4 | 72 | 0 | — | — | — | — |
| **5** | **514** | **57** | **0.9322** | 0.860 | 0.8966 | **+3.57pp** |
| **6** | **522** | **120** | **0.8632** | 0.676 | 0.8319 | **+3.14pp** |

### Token cost

| Config | Total tokens | Reasoning | vs Baseline |
|---|---|---|---|
| v3 (new) | 11,703,755 | 8,560,606 | 1.78× |
| v1 (old, broken) | 6,489,614 | 3,406,382 | 0.99× |
| Baseline | 6,561,921 | 5,767,490 | 1.00× |

v3 spends 1.78× baseline tokens (reasoning released) to gain +3.19pp F1.

## 🧭 Mechanism Story (for the paper)

Three configurations, three stories:

1. **Baseline (free CoT)**: F1 0.8539 — model reasons freely end-to-end, answers directly.
2. **v1 OLD (`tool_choice="required"` + `reasoning_effort=null`)**: F1 0.7470 (**−10.7pp vs baseline**) — server-side reasoning budget compressed ~7× because strict tool_choice is interpreted as "structured extraction" mode. Model emits skeleton-only CPDAGs (54% with zero directed edges), Turn-2 defaults to No.
3. **v3 NEW (`tool_choice="auto"` + `reasoning_effort=high` + dedicated Turn-1 prompt + Responses API)**: F1 0.8858 (**+3.19pp vs baseline**) — reasoning budget released to ~baseline level, CPDAGs are rich (96% of n=6 have directed edges), Turn-2 can actually reason about the graph.

The 14pp gap between v1 and v3 is **entirely a configuration issue** at the API surface, not a property of the model's capability. This is the single most actionable finding for practitioners deploying Structured Thinking on API-based reasoning models.

## Artifacts

- `experiments/gpt54mini-structured-full-v3/` — 1162 Turn-1 + Turn-2 checkpoints + evaluation.json + usage.json
- `experiments/gpt54mini-structured-full-v1/` — the OLD (−10.7pp) run, preserved for contrast
- `experiments/gpt54mini-baseline-enhanced-20260417-0621/` — baseline reference
- `experiments/gpt54mini-struct-n6yes-auto-high-v1/` — 50 n=6-Yes focused run proving M1' on hard samples

## Code changes in this arc

- `src/pipeline_api.py` — Responses API migration; robust resume (missing Turn-1 / Turn-2 checkpoints no longer crash pipeline); checkpoint fix (don't write on retry-exhausted failures)
- `src/prompts.py` — `SYSTEM_STRUCTURED_V2_TURN1` that removes "Answer: Yes/No" instruction and forces tool call on every sample
- `src/config.py` + `run.py` — `--tool-choice {required,auto}` CLI flag

## Security

`.env` has the proxy key now (not the OpenAI key we briefly used). The user's OpenAI project key (`sk-proj-...`) was pasted in chat on 2026-04-22 and **should be revoked** on the OpenAI dashboard regardless of the fact that we've switched back to the proxy.
