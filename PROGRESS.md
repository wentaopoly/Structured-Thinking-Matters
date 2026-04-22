# GPT-5.4-mini Full Run — Progress Snapshot

> Experimental state captured 2026-04-23 00:10. Resume-safe.

## State

| | |
|---|---|
| Experiment dir | `experiments/gpt54mini-structured-full-v3/` |
| Turn-1 checkpoints | **983 / 1162 (84.6%)** — all valid |
| Turn-2 checkpoints | 0 / 1162 |
| Remaining Turn-1 | **179 samples (all n=6)** |
| Pipeline config | `tool_choice=auto`, `reasoning_effort=high`, `max-tokens-kg=32768`, `max-tokens-answer=16384` |
| Backend | Official OpenAI Responses API (`/v1/responses`) |

## Why we stopped

Cost-per-sample on GPT-5.4-mini Responses API is higher than expected: **~$0.10 / Turn-1 sample** (8k reasoning tokens × ~$10/1M output pricing). Est. $40-50 more to finish full run. Paused to decide strategy.

## Key findings already in hand (M1' confirmed)

### 50 n=6-Yes samples experiment (`gpt54mini-struct-n6yes-auto-high-v1`)

| | Baseline | OLD Structured (`required` + null) | **NEW Structured (`auto` + high)** |
|---|---|---|---|
| Recall | 0.76 | 0.60 | **0.84** |
| FN | 12 | 20 | **8** |
| Turn-1 reasoning (mean) | 5,991 | 954 | **5,591** |
| % CPDAG with directed edges | — | 42% | **96%** |

**Mechanism**: `tool_choice="required"` triggers server-side "structured extraction" mode that compresses reasoning ~7x. Switching to `"auto"` + explicit Turn-1 prompt releases reasoning back to baseline level.

### Full v3 Turn-1 (983 samples, in progress)

| n | coverage | %dir | %vs | reasoning median |
|---|---|---|---|---|
| 2 | 100% | 0% | 0% | 126 |
| 3 | 100% | 37.5% | 37.5% | 194 |
| 4 | 100% | 0% | 0% | 440 |
| 5 | 100% | 64.8% | 64.6% | 2,582 |
| 6 | 66.2% | **~95%** | ~94% | **7,416** |

## Code changes since last commit (uncommitted)

1. **`src/pipeline_api.py`** — migrated chat.completions → Responses API (required for gpt-5.4-mini + tools + reasoning_effort)
2. **`src/prompts.py`** — added `SYSTEM_STRUCTURED_V2_TURN1` (forces tool call, strips trailing Yes/No instruction that was tempting model to skip tool on trivial cases)
3. No-write-on-failure checkpoint guards (committed already in bc93d97)
4. `--tool-choice {required,auto}` CLI flag (committed already in bc93d97)

## Resume instructions

When ready to continue:

```bash
# Same name → checkpoint-safe resume from 983/1162
.venv/bin/python run.py \
    --backend api \
    --model gpt-5.4-mini \
    --method structured_enhanced \
    --max-samples 0 \
    --max-concurrency 5 \
    --max-tokens-kg 32768 \
    --max-tokens-answer 16384 \
    --reasoning-effort high \
    --tool-choice auto \
    --name gpt54mini-structured-full-v3
```

Three continue paths (see analysis in chat):

- **Full**: finish 179 Turn-1 + 1162 Turn-2 ≈ $40-50 more
- **Partial F1**: skip remaining Turn-1, run Turn-2 only on 983 valid samples ≈ $25 (ships a 983-sample F1)
- **Hold**: stay at snapshot, write paper around mechanism evidence from 50-Yes + partial v3 data (no F1 for full set)

## Security notes

- `.env` was updated with official OpenAI key (sk-proj-...) on 2026-04-22
- **API key was pasted in chat** — rotate/revoke the key after experiments complete
- `.env` is gitignored, key never committed
