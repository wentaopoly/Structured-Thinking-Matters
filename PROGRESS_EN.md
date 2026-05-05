# Experiment Progress and Results Summary

> Generated on 2026-05-05 from the current workspace. Unless explicitly marked otherwise, all metrics are read from `experiments/*/evaluation.json` and paired with `metadata.json` when available.

## Scope

- JSON-verifiable runs found: 111 `evaluation.json` files under `experiments/`.
- The primary metric is `F1_yes`, the F1 score for the positive causal-answer class. Accuracy, precision, recall, and confusion matrices are reported as supporting metrics.
- Confusion matrices are written as `TN, FP, FN, TP`, with `Yes` as the positive class.
- After the latest GitHub pull on 2026-05-04, `gpt54mini-structured-full-v3` and `gpt54mini-structured-full-v1` are now backed by local JSON artifacts and are included in the source-of-truth tables.

## Executive Summary

- GPT-5.4-mini Corr2Cause full: structured v3 reaches F1_yes=0.8858 versus baseline F1_yes=0.8539, a +3.19pp gain. The old structured v1 reaches F1_yes=0.7470, which is 10.69pp below baseline.
- Qwen3.5-27B Corr2Cause full: structured reaches F1_yes=0.8636 versus baseline F1_yes=0.7301, a +13.36pp gain; recall improves by +18.33pp.
- Qwen3.6-27B Corr2Cause full: structured reaches F1_yes=0.8571 versus baseline F1_yes=0.7592, a +9.79pp gain; recall improves by +12.22pp.
- New baseline controls: Qwen3.5-27B generic two-turn free-text baseline reaches F1_yes=0.6755, well below structured; Qwen3.6-27B single-turn struct-prompt baseline reaches F1_yes=0.7453, suggesting PC/CPDAG instructions help but do not replace explicit graph-object externalization.
- Qwen3.5-9B Corr2Cause full: structured reaches F1_yes=0.5956 versus baseline F1_yes=0.3918, a +20.39pp gain; recall improves by +21.11pp.
- Gemma4-31B Corr2Cause full: structured reaches F1_yes=0.8739 versus baseline F1_yes=0.8538, a +2.01pp gain. The structured Gemma run is marked unconstrained.
- In the n=6 balanced-200 seed study, structured prompting is more stable than direct prompting. Qwen3.5 structured has 9/200 variable predictions across seeds versus 44/200 for Qwen3.5 baseline; Qwen3.6 structured has 23/200 versus 44/200 for Qwen3.6 baseline.
- High temperature hurts direct baseline runs more strongly than structured runs. At T=1.2, Qwen3.5 baseline drops to F1=0.3714 and Qwen3.6 baseline to F1=0.4658, while structured remains between F1=0.8495 and F1=0.8817 on the same subset.
- The strongest JSON-verifiable full Corr2Cause structured result is GPT-5.4-mini structured v3 with F1_yes=0.8858. Among local/open models, Gemma4 reaches F1_yes=0.8739 but is unconstrained; constrained Qwen structured runs reach F1_yes=0.8636 for Qwen3.5-27B and 0.8571 for Qwen3.6-27B.

## Experimental Settings

### Core Task

- Corr2Cause is treated as binary classification: determine whether the queried causal statement is true. `Yes` is the positive class.
- The full Corr2Cause test set has 1,162 samples. The main full-test label distribution is 180 `Yes` and 982 `No`.
- `n=6 balanced-200` refers to `datasets/corr2cause/corr2cause_n6_balanced200.csv`, a hard balanced subset with 100 positive and 100 negative examples. It is used for temperature selection and seed-variance analysis, not as a replacement for full-test performance.
- OOD and generalization runs include refactored natural-language prompts, paraphrases, and generated hard graph families such as n=7, Alarm, Asia, and neurovascular/covid/alzheimers variants.
- CLadder is a separate causal-reasoning diagnostic benchmark and should not be averaged with Corr2Cause results.

### Methods

- `baseline_enhanced`: a direct/free-reasoning baseline. The model reads the task and answers directly; no explicit graph-tool output is passed to a second turn. With `baseline_prompt_variant=struct`, the system prompt reuses the structured PC/CPDAG instructions, but the run remains a single-turn direct answer with no tool/schema output.
- `baseline_two_turn_free`: a generic two-turn free-text control. Turn 1 asks only for free-text reasoning, with no PC/CPDAG/skeleton/v-structure scaffold; Turn 2 answers from the previous free-text reasoning. This controls for extra reasoning time and the two-turn interface itself.
- `structured_enhanced`: a two-stage structured-thinking pipeline. Turn 1 extracts a structured causal graph or CPDAG-style representation through the causal analysis tool. Turn 2 answers using the extracted structure.
- Recent local Qwen structured runs use `turn1_stop_after_tool_call=true`, so Turn 1 stops after the tool output instead of drifting into answer generation.
- `structured` and older structured variants are early prompt/API configurations retained for diagnosis. Several old runs are poor and should not be treated as the current paper-facing structured setting.
- Ablations and probes remove or perturb pieces of the structured representation, disable constrained decoding or thinking, simplify prompts, scramble graph text, or remove premises. They are diagnostic rather than headline results.

### Inference Defaults

- Main local Qwen runs use vLLM, tensor parallel size 2, GPU memory utilization 0.88, `max_model_len=32768`, thinking enabled, `top_p=0.95`, `top_k=0`, `min_p=0.0`, and seed 42 unless otherwise noted.
- Full Qwen3.5-27B main runs use temperature 0.6 and constrained decoding.
- `qwen35-baseline-two-turn-free-full` uses Qwen3.5-27B, temperature 0.6, seed 42, and `max_tokens=16384` for each of Turn 1 and Turn 2. Qwen thinking tokens have no separate budget; `<think>` and visible text share the same cap.
- Full Qwen3.6-27B aligned runs use temperature 0.6, `max_tokens_kg=16384`, `max_tokens_answer=16384`, constrained decoding, and seed 42. The structured run includes `turn1_stop_after_tool_call=true`.
- `qwen36-baseline-struct-prompt-full` uses Qwen3.6-27B, temperature 0.6, seed 42, single-turn direct answering, `max_tokens_answer=16384`, and `--baseline-prompt-variant struct`.
- GPT-5.4-mini structured v3 uses the API backend with `reasoning_effort=high`, `tool_choice=auto`, `max_completion_tokens_kg=32768`, and `max_completion_tokens_answer=16384`. The old v1 run used smaller budgets and no explicit reasoning effort.
- Temperature sweeps use T in `{0, 0.7, 1.2}` at seed 42. The best temperature is selected per method by `F1_yes`; ties are broken by accuracy and then lower temperature. Seeds `{42, 52, 62}` are then run at the selected temperature.
- Rows with `constrained_decoding=false` are marked explicitly. They are useful but not strictly comparable to constrained main Qwen runs.

## Main Corr2Cause Full-Test Results

| Run | Model | Method | n | T | Constrained | F1_yes | Acc | P_yes | R_yes | CM | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `gpt54mini-baseline-enhanced-20260417-0621` | GPT-5.4-mini | `baseline_enhanced` | 1162 | 0.6 | - | 0.8539 | 0.9561 | 0.8817 | 0.8278 | TN=962, FP=20, FN=31, TP=149 | - |
| `gpt54mini-structured-full-v3` | GPT-5.4-mini | `structured_enhanced` | 1162 | 0.6 | - | 0.8858 | 0.9647 | 0.8883 | 0.8833 | TN=962, FP=20, FN=21, TP=159 | restored from GitHub |
| `gpt54mini-structured-full-v1` | GPT-5.4-mini | `structured_enhanced` | 1162 | 0.6 | - | 0.7470 | 0.9277 | 0.8158 | 0.6889 | TN=954, FP=28, FN=56, TP=124 | old API/tool-choice setting |
| `baseline-enhanced-full` | Qwen3.5-27B | `baseline_enhanced` | 1162 | 0.6 | True | 0.7301 | 0.9243 | 0.8151 | 0.6611 | TN=955, FP=27, FN=61, TP=119 | - |
| `qwen35-baseline-two-turn-free-full` | Qwen3.5-27B | `baseline_two_turn_free` | 1162 | 0.6 | True | 0.6755 | 0.8941 | 0.6432 | 0.7111 | TN=911, FP=71, FN=52, TP=128 | generic free-text two-turn; T1/T2 max_tokens=16384 |
| `structured-v2-full` | Qwen3.5-27B | `structured_enhanced` | 1162 | 0.6 | True | 0.8636 | 0.9587 | 0.8837 | 0.8444 | TN=962, FP=20, FN=28, TP=152 | - |
| `qwen36-baseline-full-aligned` | Qwen3.6-27B | `baseline_enhanced` | 1162 | 0.6 | True | 0.7592 | 0.9269 | 0.7746 | 0.7444 | TN=943, FP=39, FN=46, TP=134 | - |
| `qwen36-baseline-struct-prompt-full` | Qwen3.6-27B | `baseline_enhanced` | 1162 | 0.6 | True | 0.7453 | 0.9182 | 0.7202 | 0.7722 | TN=928, FP=54, FN=41, TP=139 | single-turn struct prompt; no tool/schema |
| `qwen36-structured-full-aligned-stopfix` | Qwen3.6-27B | `structured_enhanced` | 1162 | 0.6 | True | 0.8571 | 0.9552 | 0.8478 | 0.8667 | TN=954, FP=28, FN=24, TP=156 | T1 stops after tool |
| `qwen9b-baseline-standard` | Qwen3.5-9B | `baseline_enhanced` | 1162 | 0.6 | True | 0.3918 | 0.8477 | 0.5135 | 0.3167 | TN=928, FP=54, FN=123, TP=57 | - |
| `qwen9b-structured-standard` | Qwen3.5-9B | `structured_enhanced` | 1162 | 0.6 | True | 0.5956 | 0.8890 | 0.6835 | 0.5278 | TN=938, FP=44, FN=85, TP=95 | - |
| `gemma4-baseline-standard` | Gemma4-31B | `baseline_enhanced` | 1162 | 0.6 | True | 0.8538 | 0.9570 | 0.9012 | 0.8111 | TN=966, FP=16, FN=34, TP=146 | - |
| `gemma4-full` | Gemma4-31B | `structured_enhanced` | 1162 | 0.6 | False | 0.8739 | 0.9613 | 0.8814 | 0.8667 | TN=961, FP=21, FN=24, TP=156 | unconstrained |

### Structured vs. Baseline Deltas

| Comparison | Baseline run | Structured run | Base F1 | Struct F1 | Delta F1 | Delta Acc | Delta Recall | Caveat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GPT-5.4-mini | `gpt54mini-baseline-enhanced-20260417-0621` | `gpt54mini-structured-full-v3` | 0.8539 | 0.8858 | 3.19pp | 0.86pp | 5.56pp | structured v3, restored from GitHub |
| Qwen3.5-27B | `baseline-enhanced-full` | `structured-v2-full` | 0.7301 | 0.8636 | 13.36pp | 3.44pp | 18.33pp | - |
| Qwen3.6-27B | `qwen36-baseline-full-aligned` | `qwen36-structured-full-aligned-stopfix` | 0.7592 | 0.8571 | 9.79pp | 2.84pp | 12.22pp | - |
| Qwen3.5-9B | `qwen9b-baseline-standard` | `qwen9b-structured-standard` | 0.3918 | 0.5956 | 20.39pp | 4.13pp | 21.11pp | - |
| Gemma4-31B | `gemma4-baseline-standard` | `gemma4-full` | 0.8538 | 0.8739 | 2.01pp | 0.43pp | 5.56pp | structured run is unconstrained |

### Qwen Full-Test Results by Graph Size

| Run | Variables | Samples | True Yes | F1_yes | Acc | P_yes | R_yes | CM |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `baseline-enhanced-full` | 2 | 6 | 0 | - | 1.0000 | - | - | [[6]] |
| `baseline-enhanced-full` | 3 | 48 | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | TN=45, FP=0, FN=0, TP=3 |
| `baseline-enhanced-full` | 4 | 72 | 0 | - | 0.9861 | - | - | TN=71, FP=1, FN=0, TP=0 |
| `baseline-enhanced-full` | 5 | 514 | 57 | 0.8596 | 0.9689 | 0.8596 | 0.8596 | TN=449, FP=8, FN=8, TP=49 |
| `baseline-enhanced-full` | 6 | 522 | 120 | 0.6537 | 0.8640 | 0.7882 | 0.5583 | TN=384, FP=18, FN=53, TP=67 |
| `structured-v2-full` | 2 | 6 | 0 | - | 1.0000 | - | - | [[6]] |
| `structured-v2-full` | 3 | 48 | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | TN=45, FP=0, FN=0, TP=3 |
| `structured-v2-full` | 4 | 72 | 0 | - | 0.9861 | - | - | TN=71, FP=1, FN=0, TP=0 |
| `structured-v2-full` | 5 | 514 | 57 | 0.9123 | 0.9805 | 0.9123 | 0.9123 | TN=452, FP=5, FN=5, TP=52 |
| `structured-v2-full` | 6 | 522 | 120 | 0.8398 | 0.9291 | 0.8739 | 0.8083 | TN=388, FP=14, FN=23, TP=97 |
| `qwen36-baseline-full-aligned` | 2 | 6 | 0 | - | 1.0000 | - | - | TN=6, FP=0, FN=0, TP=0 |
| `qwen36-baseline-full-aligned` | 3 | 48 | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | TN=45, FP=0, FN=0, TP=3 |
| `qwen36-baseline-full-aligned` | 4 | 72 | 0 | - | 0.9861 | - | - | TN=71, FP=1, FN=0, TP=0 |
| `qwen36-baseline-full-aligned` | 5 | 514 | 57 | 0.8226 | 0.9572 | 0.7612 | 0.8947 | TN=441, FP=16, FN=6, TP=51 |
| `qwen36-baseline-full-aligned` | 6 | 522 | 120 | 0.7207 | 0.8812 | 0.7843 | 0.6667 | TN=380, FP=22, FN=40, TP=80 |
| `qwen36-structured-full-aligned-stopfix` | 2 | 6 | 0 | - | 1.0000 | - | - | TN=6, FP=0, FN=0, TP=0 |
| `qwen36-structured-full-aligned-stopfix` | 3 | 48 | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | TN=45, FP=0, FN=0, TP=3 |
| `qwen36-structured-full-aligned-stopfix` | 4 | 72 | 0 | - | 1.0000 | - | - | TN=72, FP=0, FN=0, TP=0 |
| `qwen36-structured-full-aligned-stopfix` | 5 | 514 | 57 | 0.9032 | 0.9767 | 0.8358 | 0.9825 | TN=446, FP=11, FN=1, TP=56 |
| `qwen36-structured-full-aligned-stopfix` | 6 | 522 | 120 | 0.8291 | 0.9234 | 0.8509 | 0.8083 | TN=385, FP=17, FN=23, TP=97 |

## GPT-5.4-mini Structured Full Record

The latest GitHub pull restored the full structured GPT-5.4-mini artifacts. The key comparison is between the final v3 structured setting and the old v1 structured setting. V3 releases reasoning budget and uses `tool_choice=auto`; v1 used smaller budgets and no explicit reasoning effort, which compressed the structured stage and caused a large drop.

| Run | Model | Method | n | T | Constrained | F1_yes | Acc | P_yes | R_yes | CM | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `gpt54mini-baseline-enhanced-20260417-0621` | GPT-5.4-mini | `baseline_enhanced` | 1162 | 0.6 | - | 0.8539 | 0.9561 | 0.8817 | 0.8278 | TN=962, FP=20, FN=31, TP=149 | - |
| `gpt54mini-structured-full-v3` | GPT-5.4-mini | `structured_enhanced` | 1162 | 0.6 | - | 0.8858 | 0.9647 | 0.8883 | 0.8833 | TN=962, FP=20, FN=21, TP=159 | restored from GitHub |
| `gpt54mini-structured-full-v1` | GPT-5.4-mini | `structured_enhanced` | 1162 | 0.6 | - | 0.7470 | 0.9277 | 0.8158 | 0.6889 | TN=954, FP=28, FN=56, TP=124 | old API/tool-choice setting |

| Run | Variables | Samples | True Yes | F1_yes | Acc | R_yes |
| --- | --- | --- | --- | --- | --- | --- |
| `gpt54mini-structured-full-v3` | 2 | 6 | 0 | - | 1.0000 | - |
| `gpt54mini-structured-full-v3` | 3 | 48 | 3 | 1.0000 | 1.0000 | 1.0000 |
| `gpt54mini-structured-full-v3` | 4 | 72 | 0 | - | 0.9861 | - |
| `gpt54mini-structured-full-v3` | 5 | 514 | 57 | 0.9322 | 0.9844 | 0.9649 |
| `gpt54mini-structured-full-v3` | 6 | 522 | 120 | 0.8632 | 0.9387 | 0.8417 |
| `gpt54mini-structured-full-v1` | 2 | 6 | 0 | - | 1.0000 | - |
| `gpt54mini-structured-full-v1` | 3 | 48 | 3 | 1.0000 | 1.0000 | 1.0000 |
| `gpt54mini-structured-full-v1` | 4 | 72 | 0 | - | 0.9861 | - |
| `gpt54mini-structured-full-v1` | 5 | 514 | 57 | 0.8595 | 0.9669 | 0.9123 |
| `gpt54mini-structured-full-v1` | 6 | 522 | 120 | 0.6765 | 0.8736 | 0.5750 |
| `gpt54mini-baseline-enhanced-20260417-0621` | 2 | 6 | 0 | - | 1.0000 | - |
| `gpt54mini-baseline-enhanced-20260417-0621` | 3 | 48 | 3 | 1.0000 | 1.0000 | 1.0000 |
| `gpt54mini-baseline-enhanced-20260417-0621` | 4 | 72 | 0 | - | 0.9861 | - |
| `gpt54mini-baseline-enhanced-20260417-0621` | 5 | 514 | 57 | 0.8966 | 0.9767 | 0.9123 |
| `gpt54mini-baseline-enhanced-20260417-0621` | 6 | 522 | 120 | 0.8319 | 0.9272 | 0.7833 |

| Run | Total tokens | Reasoning tokens | Calls | Samples | Vs baseline tokens |
| --- | --- | --- | --- | --- | --- |
| `gpt54mini-structured-full-v3` | 11,703,755 | 8,560,606 | 2324 | 1162 | 1.78x |
| `gpt54mini-structured-full-v1` | 6,489,614 | 3,406,382 | 2324 | 1162 | 0.99x |
| `gpt54mini-baseline-enhanced-20260417-0621` | 6,561,921 | 5,767,490 | 1162 | 1162 | 1.00x |

## Temperature and Seed Variance

### Best-Temperature Selection and Multi-Seed Summary

| Model | Method | Selected T | Seeds | F1 values | F1 mean +/- sd | Acc mean +/- sd | Recall mean +/- sd | Variable predictions | Stable wrong |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-27B | baseline | 0 | 42, 52, 62 | 0.7857, 0.8023, 0.7439 | 0.7773 +/- 0.0301 | 0.8133 +/- 0.0208 | 0.6533 +/- 0.0404 | 44/200 | 16 |
| Qwen3.5-27B | structured | 0 | 42, 52, 62 | 0.8947, 0.8947, 0.8901 | 0.8932 +/- 0.0027 | 0.8983 +/- 0.0029 | 0.8500 +/- 0.0000 | 9/200 | 16 |
| Qwen3.6-27B | baseline | 0.7 | 42, 52, 62 | 0.8136, 0.8380, 0.8444 | 0.8320 +/- 0.0163 | 0.8500 +/- 0.0132 | 0.7433 +/- 0.0208 | 44/200 | 10 |
| Qwen3.6-27B | structured | 0.7 | 42, 52, 62 | 0.8877, 0.8830, 0.8556 | 0.8754 +/- 0.0173 | 0.8833 +/- 0.0161 | 0.8200 +/- 0.0173 | 23/200 | 13 |

### Temperature Sweep at Seed 42

| Model | Method | Run | T | Seed | F1_yes | Acc | P_yes | R_yes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-27B | baseline | `qwen35-baseline-n6bal200-t0-s42` | 0 | 42 | 0.7857 | 0.8200 | 0.9706 | 0.6600 |
| Qwen3.5-27B | baseline | `qwen35-baseline-n6bal200-t07-s42` | 0.7 | 42 | 0.7765 | 0.8100 | 0.9429 | 0.6600 |
| Qwen3.5-27B | baseline | `qwen35-baseline-n6bal200-t12-s42` | 1.2 | 42 | 0.3714 | 0.5600 | 0.6500 | 0.2600 |
| Qwen3.5-27B | structured | `qwen35-structured-n6bal200-t0-s42` | 0 | 42 | 0.8947 | 0.9000 | 0.9444 | 0.8500 |
| Qwen3.5-27B | structured | `qwen35-structured-n6bal200-t07-s42` | 0.7 | 42 | 0.8783 | 0.8850 | 0.9326 | 0.8300 |
| Qwen3.5-27B | structured | `qwen35-structured-n6bal200-t12-s42` | 1.2 | 42 | 0.8495 | 0.8600 | 0.9186 | 0.7900 |
| Qwen3.6-27B | baseline | `qwen36-baseline-n6bal200-t0-s42` | 0 | 42 | 0.7907 | 0.8200 | 0.9444 | 0.6800 |
| Qwen3.6-27B | baseline | `qwen36-baseline-n6bal200-t07-s42` | 0.7 | 42 | 0.8136 | 0.8350 | 0.9351 | 0.7200 |
| Qwen3.6-27B | baseline | `qwen36-baseline-n6bal200-t12-s42` | 1.2 | 42 | 0.4658 | 0.6100 | 0.7391 | 0.3400 |
| Qwen3.6-27B | structured | `qwen36-structured-n6bal200-t0-s42` | 0 | 42 | 0.8710 | 0.8800 | 0.9419 | 0.8100 |
| Qwen3.6-27B | structured | `qwen36-structured-n6bal200-t07-s42` | 0.7 | 42 | 0.8877 | 0.8950 | 0.9540 | 0.8300 |
| Qwen3.6-27B | structured | `qwen36-structured-n6bal200-t12-s42` | 1.2 | 42 | 0.8817 | 0.8900 | 0.9535 | 0.8200 |

### Sample-Level Seed Variability

| Model | Method | T | Pairwise disagreements | Any-seed variable | Variable Yes/No | Stable correct | Stable wrong |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-27B | baseline | 0 | 20, 24, 44 | 44/200 | 38/6 | 140 | 16 |
| Qwen3.5-27B | structured | 0 | 0, 9, 9 | 9/200 | 6/3 | 175 | 16 |
| Qwen3.6-27B | baseline | 0.7 | 32, 25, 31 | 44/200 | 32/12 | 146 | 10 |
| Qwen3.6-27B | structured | 0.7 | 13, 14, 19 | 23/200 | 15/8 | 164 | 13 |

Interpretation: the seed effect is large because this subset is both hard and small, and most variable cases are positive examples near the decision boundary. On 200 samples, a small number of Yes-recall changes can move `F1_yes` by several points. Structured thinking reduces variance because the intermediate graph constrains Turn 2, but it also introduces another stochastic stage: small differences in Turn-1 edges or orientations can still flip the final answer. Temperature amplifies this effect, especially for the direct baseline, which has no explicit graph representation to stabilize the decision.

## OOD and Generated Corr2Cause Results

### Refactor and Paraphrase

| Run | Model | Method | n | T | Constrained | F1_yes | Acc | P_yes | R_yes | CM | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `qwen-baseline-refactor` | Qwen3.5-27B | `baseline_enhanced` | 2246 | 0.6 | True | 0.7233 | 0.9261 | 0.8411 | 0.6345 | TN=1863, FP=41, FN=125, TP=217 | - |
| `qwen-structured-refactor` | Qwen3.5-27B | `structured_enhanced` | 2246 | 0.6 | True | 0.8279 | 0.9506 | 0.8812 | 0.7807 | TN=1868, FP=36, FN=75, TP=267 | - |
| `qwen-baseline-paraph` | Qwen3.5-27B | `baseline` | 1000 | - | - | 0.8356 | 0.9760 | 0.7531 | 0.9385 | TN=915, FP=20, FN=4, TP=61 | metadata missing |

### Generated and Hard Subsets

| Run | Model | Method | n | True Yes | F1_yes | Acc | P_yes | R_yes | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `corr2cause-alarm-n7-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | 300 | 150 | 0.1538 | 0.4867 | 0.4375 | 0.0933 | - |
| `corr2cause-alarm-n7-27b-structured` | Qwen3.5-27B | `structured_enhanced` | 300 | 150 | 0.8873 | 0.8967 | 0.9760 | 0.8133 | - |
| `corr2cause-alarm-n7-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | 300 | 150 | 0.2245 | 0.4933 | 0.4783 | 0.1467 | - |
| `corr2cause-alarm-n7-9b-structured` | Qwen3.5-9B | `structured_enhanced` | 300 | 150 | 0.3366 | 0.5533 | 0.6538 | 0.2267 | - |
| `corr2cause-asia-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | 168 | 20 | 0.0930 | 0.7679 | 0.0870 | 0.1000 | - |
| `corr2cause-asia-27b-structured` | Qwen3.5-27B | `structured_enhanced` | 168 | 20 | 0.6000 | 0.9048 | 0.6000 | 0.6000 | - |
| `corr2cause-asia-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | 40 | 20 | 0.0952 | 0.5250 | 1.0000 | 0.0500 | - |
| `corr2cause-asia-9b-structured` | Qwen3.5-9B | `structured_enhanced` | 40 | 20 | 0.3333 | 0.6000 | 1.0000 | 0.2000 | - |
| `corr2cause-n7-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | 300 | 150 | 0.2842 | 0.5467 | 0.6750 | 0.1800 | - |
| `corr2cause-n7-27b-structured` | Qwen3.5-27B | `structured_enhanced` | 300 | 150 | 0.9187 | 0.9233 | 0.9774 | 0.8667 | - |
| `corr2cause-n7-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | 300 | 150 | 0.2732 | 0.5567 | 0.7576 | 0.1667 | - |
| `corr2cause-n7-9b-structured` | Qwen3.5-9B | `structured_enhanced` | 300 | 150 | 0.3725 | 0.5733 | 0.7037 | 0.2533 | - |
| `corr2cause-nv-alzheimers-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | 162 | 81 | 0.2600 | 0.5432 | 0.6842 | 0.1605 | - |
| `corr2cause-nv-alzheimers-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | 162 | 81 | 0.3396 | 0.5679 | 0.7200 | 0.2222 | - |
| `corr2cause-nv-covid19-large7-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | 300 | 150 | 0.2567 | 0.5367 | 0.6486 | 0.1600 | - |
| `corr2cause-nv-covid19-large7-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | 300 | 150 | 0.2421 | 0.5200 | 0.5750 | 0.1533 | - |
| `corr2cause-nv-covid19-small-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | 100 | 50 | 0.2462 | 0.5100 | 0.5333 | 0.1600 | - |
| `corr2cause-nv-covid19-small-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | 100 | 50 | 0.1695 | 0.5100 | 0.5556 | 0.1000 | - |

## Ablations and Probes

| Run | Category | Model | Method | n | F1_yes | Acc | P_yes | R_yes | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `ablation-drop-non_adjacent` | Ablations and diagnostics | Qwen3.5-27B | `structured_enhanced` | 200 | 0.8571 | 0.9900 | 0.8571 | 0.8571 | - |
| `ablation-drop-undirected` | Ablations and diagnostics | Qwen3.5-27B | `structured_enhanced` | 200 | 0.8000 | 0.9850 | 0.7500 | 0.8571 | - |
| `ablation-drop-v_structures` | Ablations and diagnostics | Qwen3.5-27B | `structured_enhanced` | 200 | 0.7692 | 0.9850 | 0.8333 | 0.7143 | - |
| `probe-no-premise` | Probe diagnostics | Qwen3.5-27B | `structured_enhanced` | 200 | 0.7692 | 0.9850 | 0.8333 | 0.7143 | - |
| `probe-scrambled` | Probe diagnostics | Qwen3.5-27B | `structured_enhanced` | 200 | 0.7692 | 0.9850 | 0.8333 | 0.7143 | - |

## CLadder Results

| Run | Model | Method | n | F1_yes | Acc | P_yes | R_yes | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `cladder-9b-full-balanced-baseline` | Qwen3.5-9B | `baseline_cladder` | 3160 | 0.9610 | 0.9611 | 0.9631 | 0.9589 | - |
| `cladder-pilot-9b-anticomm-baseline` | Qwen3.5-9B | `baseline_cladder` | 300 | 0.9603 | 0.9600 | 0.9539 | 0.9667 | small/pilot |
| `cladder-pilot-9b-anticomm-structured` | Qwen3.5-9B | `structured_cladder` | 300 | 0.9365 | 0.9367 | 0.9396 | 0.9333 | small/pilot |
| `cladder-pilot-9b-baseline` | Qwen3.5-9B | `baseline_cladder` | 300 | 0.9630 | 0.9633 | 0.9728 | 0.9533 | small/pilot |
| `cladder-pilot-9b-rung2-baseline` | Qwen3.5-9B | `baseline_cladder` | 300 | 0.8529 | 0.8667 | 0.9508 | 0.7733 | small/pilot |
| `cladder-pilot-9b-rung2-structured` | Qwen3.5-9B | `structured_cladder` | 300 | 0.8104 | 0.8300 | 0.9160 | 0.7267 | small/pilot |
| `cladder-pilot-9b-structured` | Qwen3.5-9B | `structured_cladder` | 300 | 0.9257 | 0.9267 | 0.9384 | 0.9133 | small/pilot |
| `cladder-pilot-baseline` | Qwen3.5-27B | `baseline_cladder` | 300 | 0.9695 | 0.9700 | 0.9862 | 0.9533 | small/pilot |
| `cladder-pilot-structured` | Qwen3.5-27B | `structured_cladder` | 300 | 0.9695 | 0.9700 | 0.9862 | 0.9533 | small/pilot |
| `cladder-smoke-baseline` | Qwen3.5-27B | `baseline_cladder` | 30 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | small/pilot |
| `cladder-smoke-structured` | Qwen3.5-27B | `structured_cladder` | 30 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | small/pilot |

## Smoke, Pilot, Legacy, and Superseded Runs

| Run | Model | Method | n | F1_yes | Acc | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `baseline-enhanced-yes80` | Qwen3.5-27B | `baseline_enhanced` | 80 | 0.9262 | 0.8625 | small/pilot |
| `baseline-full-v2` | Qwen3.5-27B | `baseline` | 1162 | 0.4658 | 0.8322 | - |
| `gemma4-smoke` | Gemma4-31B | `structured_enhanced` | 50 | 0.5714 | 0.9400 | small/pilot; unconstrained |
| `gpt54mini-baseline-enhanced-pilot-20260417-0617` | GPT-5.4-mini | `baseline_enhanced` | 50 | 1.0000 | 1.0000 | small/pilot |
| `gpt54mini-healthcheck-20260422-064051` | GPT-5.4-mini | `structured_enhanced` | 20 | 1.0000 | 1.0000 | healthcheck |
| `gpt54mini-prompt-healthcheck` | GPT-5.4-mini | `structured_enhanced` | 20 | 1.0000 | 1.0000 | healthcheck |
| `gpt54mini-struct-n6-reasoning-high-v1` | GPT-5.4-mini | `structured_enhanced` | 100 | 0.7500 | 0.9200 | - |
| `gpt54mini-struct-n6yes-auto-high-v1` | GPT-5.4-mini | `structured_enhanced` | 50 | 0.9130 | 0.8400 | - |
| `gpt54mini-structured-enhanced-pilot-20260417-0617` | GPT-5.4-mini | `structured_enhanced` | 50 | 1.0000 | 1.0000 | small/pilot |
| `magistral-smoke` | mistralai/Magistral-Small-2509 | `structured_enhanced` | 50 | 0.4000 | 0.8800 | small/pilot |
| `qwen3.5-27b-baseline-20260404-1212` | Qwen3.5-27B | `baseline` | 1162 | 0.1063 | 0.6962 | - |
| `qwen3.5-27b-structured-20260404-1248` | Qwen3.5-27B | `structured` | 1162 | 0.1529 | 0.7522 | - |
| `qwen36-baseline-full-t06-s42-mt8192-truncated` | Qwen3.6-27B | `baseline_enhanced` | 1162 | 0.6625 | 0.9062 | truncated/superseded |
| `qwen36-smoke-baseline-n6` | Qwen3.6-27B | `baseline_enhanced` | 30 | 0.8667 | 0.8667 | small/pilot |
| `qwen36-smoke-baseline-n6-mt24k` | Qwen3.6-27B | `baseline_enhanced` | 30 | 0.8667 | 0.8667 | small/pilot |
| `qwen36-smoke-baseline-n6-mt8192-old` | Qwen3.6-27B | `baseline_enhanced` | 30 | 0.7407 | 0.7667 | small/pilot |
| `qwen36-smoke-structured-n6` | Qwen3.6-27B | `structured_enhanced` | 30 | 0.8667 | 0.8667 | small/pilot |
| `qwen36-smoke-structured-n6-mt49k-24k` | Qwen3.6-27B | `structured_enhanced` | 30 | 0.8276 | 0.8333 | small/pilot |
| `qwen36-smoke-structured-n6-mt8192-old` | Qwen3.6-27B | `structured_enhanced` | 30 | 0.8824 | 0.8667 | small/pilot |
| `structured-enhanced-yes80` | Qwen3.5-27B | `structured_enhanced` | 80 | 0.8889 | 0.8000 | small/pilot |
| `structured-full-v3` | Qwen3.5-27B | `structured` | 1162 | 0.3333 | 0.7694 | - |
| `structured-test-100` | Qwen3.5-27B | `structured` | 100 | 0.0000 | 0.8700 | small/pilot |
| `structured-test-100-v3` | Qwen3.5-27B | `structured` | 100 | 0.1818 | 0.9100 | small/pilot |
| `structured-test-100-v5` | Qwen3.5-27B | `structured` | 100 | 0.4000 | 0.9700 | small/pilot |
| `structured-v2-yes80` | Qwen3.5-27B | `structured_enhanced` | 80 | 0.9262 | 0.8625 | small/pilot |

## Complete Run Index

| Category | Run | Model | Method | Dataset | n | T | Seed | Constr. | F1_yes | Acc | P_yes | R_yes | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Full Corr2Cause test | `ablation-no-constrained` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | False | 0.7688 | 0.9337 | 0.8366 | 0.7111 | unconstrained |
| Full Corr2Cause test | `ablation-no-thinking` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.7195 | 0.9208 | 0.7973 | 0.6556 | - |
| Full Corr2Cause test | `ablation-simple-prompt` | Qwen3.5-27B | `structured` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.3621 | 0.8726 | 0.8077 | 0.2333 | - |
| Full Corr2Cause test | `ablation-simple-prompt-neutral-qwen27b` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.7888 | 0.9415 | 0.8944 | 0.7056 | - |
| Full Corr2Cause test | `baseline-enhanced-full` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.7301 | 0.9243 | 0.8151 | 0.6611 | - |
| Full Corr2Cause test | `baseline-full-v2` | Qwen3.5-27B | `baseline` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.4658 | 0.8322 | 0.4595 | 0.4722 | - |
| Baseline controls | `qwen35-baseline-two-turn-free-full` | Qwen3.5-27B | `baseline_two_turn_free` | `causal-nlp/corr2cause` | 1162 | 0.6 | 42 | True | 0.6755 | 0.8941 | 0.6432 | 0.7111 | generic free-text two-turn; T1/T2 max_tokens=16384 |
| Baseline controls | `qwen36-baseline-struct-prompt-full` | Qwen3.6-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | 42 | True | 0.7453 | 0.9182 | 0.7202 | 0.7722 | single-turn struct prompt; no tool/schema |
| Full Corr2Cause test | `gemma4-baseline-standard` | Gemma4-31B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.8538 | 0.9570 | 0.9012 | 0.8111 | - |
| Full Corr2Cause test | `gemma4-full` | Gemma4-31B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | False | 0.8739 | 0.9613 | 0.8814 | 0.8667 | unconstrained |
| Full Corr2Cause test | `gpt54mini-baseline-enhanced-20260417-0621` | GPT-5.4-mini | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | - | 0.8539 | 0.9561 | 0.8817 | 0.8278 | - |
| Full Corr2Cause test | `gpt54mini-structured-full-v1` | GPT-5.4-mini | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | - | 0.7470 | 0.9277 | 0.8158 | 0.6889 | old API/tool-choice setting |
| Full Corr2Cause test | `gpt54mini-structured-full-v3` | GPT-5.4-mini | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | - | 0.8858 | 0.9647 | 0.8883 | 0.8833 | restored from GitHub |
| Full Corr2Cause test | `probe-no-premise-full-qwen27b` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.8256 | 0.9484 | 0.8659 | 0.7889 | - |
| Full Corr2Cause test | `probe-scrambled-directed-qwen27b` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.8070 | 0.9432 | 0.8519 | 0.7667 | - |
| Full Corr2Cause test | `probe-scrambled-full-qwen27b` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.7432 | 0.9269 | 0.8146 | 0.6833 | - |
| Full Corr2Cause test | `probe-scrambled-skeleton-qwen27b` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.8011 | 0.9398 | 0.8198 | 0.7833 | - |
| Full Corr2Cause test | `probe-scrambled-vstruct-qwen27b` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.8000 | 0.9406 | 0.8364 | 0.7667 | - |
| Full Corr2Cause test | `qwen3.5-27b-baseline-20260404-1212` | Qwen3.5-27B | `baseline` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.1063 | 0.6962 | 0.0977 | 0.1167 | - |
| Full Corr2Cause test | `qwen3.5-27b-structured-20260404-1248` | Qwen3.5-27B | `structured` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.1529 | 0.7522 | 0.1625 | 0.1444 | - |
| Full Corr2Cause test | `qwen36-baseline-full-aligned` | Qwen3.6-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | 42 | True | 0.7592 | 0.9269 | 0.7746 | 0.7444 | - |
| Full Corr2Cause test | `qwen36-baseline-full-t06-s42-mt8192-truncated` | Qwen3.6-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.6625 | 0.9062 | 0.7483 | 0.5944 | truncated/superseded |
| Full Corr2Cause test | `qwen36-structured-full-aligned-stopfix` | Qwen3.6-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | 42 | True | 0.8571 | 0.9552 | 0.8478 | 0.8667 | T1 stops after tool |
| Full Corr2Cause test | `qwen9b-baseline-no-thinking` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.4558 | 0.8623 | 0.5877 | 0.3722 | - |
| Full Corr2Cause test | `qwen9b-baseline-standard` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.3918 | 0.8477 | 0.5135 | 0.3167 | - |
| Full Corr2Cause test | `qwen9b-structured-no-constrained` | Qwen3.5-9B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | False | 0.4585 | 0.8597 | 0.5702 | 0.3833 | unconstrained |
| Full Corr2Cause test | `qwen9b-structured-no-thinking` | Qwen3.5-9B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.6446 | 0.8985 | 0.7039 | 0.5944 | - |
| Full Corr2Cause test | `qwen9b-structured-standard` | Qwen3.5-9B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.5956 | 0.8890 | 0.6835 | 0.5278 | - |
| Full Corr2Cause test | `structured-full-v3` | Qwen3.5-27B | `structured` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.3333 | 0.7694 | 0.3018 | 0.3722 | - |
| Full Corr2Cause test | `structured-v2-full` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.8636 | 0.9587 | 0.8837 | 0.8444 | - |
| Temperature and seed n6 balanced-200 | `qwen35-baseline-n6bal200-t0-s42` | Qwen3.5-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 42 | True | 0.7857 | 0.8200 | 0.9706 | 0.6600 | - |
| Temperature and seed n6 balanced-200 | `qwen35-baseline-n6bal200-t0-s52` | Qwen3.5-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 52 | True | 0.8023 | 0.8300 | 0.9583 | 0.6900 | - |
| Temperature and seed n6 balanced-200 | `qwen35-baseline-n6bal200-t0-s62` | Qwen3.5-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 62 | True | 0.7439 | 0.7900 | 0.9531 | 0.6100 | - |
| Temperature and seed n6 balanced-200 | `qwen35-baseline-n6bal200-t07-s42` | Qwen3.5-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 42 | True | 0.7765 | 0.8100 | 0.9429 | 0.6600 | - |
| Temperature and seed n6 balanced-200 | `qwen35-baseline-n6bal200-t12-s42` | Qwen3.5-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 1.2 | 42 | True | 0.3714 | 0.5600 | 0.6500 | 0.2600 | - |
| Temperature and seed n6 balanced-200 | `qwen35-structured-n6bal200-t0-s42` | Qwen3.5-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 42 | True | 0.8947 | 0.9000 | 0.9444 | 0.8500 | T1 stops after tool |
| Temperature and seed n6 balanced-200 | `qwen35-structured-n6bal200-t0-s52` | Qwen3.5-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 52 | True | 0.8947 | 0.9000 | 0.9444 | 0.8500 | T1 stops after tool |
| Temperature and seed n6 balanced-200 | `qwen35-structured-n6bal200-t0-s62` | Qwen3.5-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 62 | True | 0.8901 | 0.8950 | 0.9341 | 0.8500 | T1 stops after tool |
| Temperature and seed n6 balanced-200 | `qwen35-structured-n6bal200-t07-s42` | Qwen3.5-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 42 | True | 0.8783 | 0.8850 | 0.9326 | 0.8300 | T1 stops after tool |
| Temperature and seed n6 balanced-200 | `qwen35-structured-n6bal200-t12-s42` | Qwen3.5-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 1.2 | 42 | True | 0.8495 | 0.8600 | 0.9186 | 0.7900 | T1 stops after tool |
| Temperature and seed n6 balanced-200 | `qwen36-baseline-n6bal200-t0-s42` | Qwen3.6-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 42 | True | 0.7907 | 0.8200 | 0.9444 | 0.6800 | - |
| Temperature and seed n6 balanced-200 | `qwen36-baseline-n6bal200-t03-s42` | Qwen3.6-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.3 | 42 | True | 0.7861 | 0.8150 | 0.9315 | 0.6800 | - |
| Temperature and seed n6 balanced-200 | `qwen36-baseline-n6bal200-t07-s42` | Qwen3.6-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 42 | True | 0.8136 | 0.8350 | 0.9351 | 0.7200 | - |
| Temperature and seed n6 balanced-200 | `qwen36-baseline-n6bal200-t07-s52` | Qwen3.6-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 52 | True | 0.8380 | 0.8550 | 0.9494 | 0.7500 | - |
| Temperature and seed n6 balanced-200 | `qwen36-baseline-n6bal200-t07-s62` | Qwen3.6-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 62 | True | 0.8444 | 0.8600 | 0.9500 | 0.7600 | - |
| Temperature and seed n6 balanced-200 | `qwen36-baseline-n6bal200-t12-s42` | Qwen3.6-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 1.2 | 42 | True | 0.4658 | 0.6100 | 0.7391 | 0.3400 | - |
| Temperature and seed n6 balanced-200 | `qwen36-structured-n6bal200-t0-s42` | Qwen3.6-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 42 | True | 0.8710 | 0.8800 | 0.9419 | 0.8100 | T1 stops after tool |
| Temperature and seed n6 balanced-200 | `qwen36-structured-n6bal200-t03-s42` | Qwen3.6-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.3 | 42 | True | 0.8830 | 0.8900 | 0.9432 | 0.8300 | T1 stops after tool |
| Temperature and seed n6 balanced-200 | `qwen36-structured-n6bal200-t07-s42` | Qwen3.6-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 42 | True | 0.8877 | 0.8950 | 0.9540 | 0.8300 | T1 stops after tool |
| Temperature and seed n6 balanced-200 | `qwen36-structured-n6bal200-t07-s52` | Qwen3.6-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 52 | True | 0.8830 | 0.8900 | 0.9432 | 0.8300 | T1 stops after tool |
| Temperature and seed n6 balanced-200 | `qwen36-structured-n6bal200-t07-s62` | Qwen3.6-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 62 | True | 0.8556 | 0.8650 | 0.9195 | 0.8000 | T1 stops after tool |
| Temperature and seed n6 balanced-200 | `qwen36-structured-n6bal200-t12-s42` | Qwen3.6-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 1.2 | 42 | True | 0.8817 | 0.8900 | 0.9535 | 0.8200 | T1 stops after tool |
| OOD refactor/paraphrase | `qwen-baseline-paraph` | Qwen3.5-27B | `baseline` | - | 1000 | - | - | - | 0.8356 | 0.9760 | 0.7531 | 0.9385 | metadata missing |
| OOD refactor/paraphrase | `qwen-baseline-refactor` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 2246 | 0.6 | - | True | 0.7233 | 0.9261 | 0.8411 | 0.6345 | - |
| OOD refactor/paraphrase | `qwen-structured-refactor` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 2246 | 0.6 | - | True | 0.8279 | 0.9506 | 0.8812 | 0.7807 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-alarm-n7-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.1538 | 0.4867 | 0.4375 | 0.0933 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-alarm-n7-27b-structured` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.8873 | 0.8967 | 0.9760 | 0.8133 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-alarm-n7-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.2245 | 0.4933 | 0.4783 | 0.1467 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-alarm-n7-9b-structured` | Qwen3.5-9B | `structured_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.3366 | 0.5533 | 0.6538 | 0.2267 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-asia-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 168 | 0.6 | - | True | 0.0930 | 0.7679 | 0.0870 | 0.1000 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-asia-27b-structured` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 168 | 0.6 | - | True | 0.6000 | 0.9048 | 0.6000 | 0.6000 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-asia-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 40 | 0.6 | - | True | 0.0952 | 0.5250 | 1.0000 | 0.0500 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-asia-9b-structured` | Qwen3.5-9B | `structured_enhanced` | `causal-nlp/corr2cause` | 40 | 0.6 | - | True | 0.3333 | 0.6000 | 1.0000 | 0.2000 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-n7-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.2842 | 0.5467 | 0.6750 | 0.1800 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-n7-27b-structured` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.9187 | 0.9233 | 0.9774 | 0.8667 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-n7-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.2732 | 0.5567 | 0.7576 | 0.1667 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-n7-9b-structured` | Qwen3.5-9B | `structured_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.3725 | 0.5733 | 0.7037 | 0.2533 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-nv-alzheimers-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 162 | 0.6 | - | True | 0.2600 | 0.5432 | 0.6842 | 0.1605 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-nv-alzheimers-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 162 | 0.6 | - | True | 0.3396 | 0.5679 | 0.7200 | 0.2222 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-nv-covid19-large7-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.2567 | 0.5367 | 0.6486 | 0.1600 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-nv-covid19-large7-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.2421 | 0.5200 | 0.5750 | 0.1533 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-nv-covid19-small-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 100 | 0.6 | - | True | 0.2462 | 0.5100 | 0.5333 | 0.1600 | - |
| Generated and hard Corr2Cause subsets | `corr2cause-nv-covid19-small-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 100 | 0.6 | - | True | 0.1695 | 0.5100 | 0.5556 | 0.1000 | - |
| Ablations and diagnostics | `ablation-drop-non_adjacent` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 200 | 0.6 | - | True | 0.8571 | 0.9900 | 0.8571 | 0.8571 | - |
| Ablations and diagnostics | `ablation-drop-undirected` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 200 | 0.6 | - | True | 0.8000 | 0.9850 | 0.7500 | 0.8571 | - |
| Ablations and diagnostics | `ablation-drop-v_structures` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 200 | 0.6 | - | True | 0.7692 | 0.9850 | 0.8333 | 0.7143 | - |
| Probe diagnostics | `probe-no-premise` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 200 | 0.6 | - | True | 0.7692 | 0.9850 | 0.8333 | 0.7143 | - |
| Probe diagnostics | `probe-scrambled` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 200 | 0.6 | - | True | 0.7692 | 0.9850 | 0.8333 | 0.7143 | - |
| CLadder | `cladder-9b-full-balanced-baseline` | Qwen3.5-9B | `baseline_cladder` | `cladder-rung1` | 3160 | 0.6 | - | True | 0.9610 | 0.9611 | 0.9631 | 0.9589 | - |
| CLadder | `cladder-pilot-9b-anticomm-baseline` | Qwen3.5-9B | `baseline_cladder` | `cladder-rung1-anticommonsense` | 300 | 0.6 | - | True | 0.9603 | 0.9600 | 0.9539 | 0.9667 | small/pilot |
| CLadder | `cladder-pilot-9b-anticomm-structured` | Qwen3.5-9B | `structured_cladder` | `cladder-rung1-anticommonsense` | 300 | 0.6 | - | True | 0.9365 | 0.9367 | 0.9396 | 0.9333 | small/pilot |
| CLadder | `cladder-pilot-9b-baseline` | Qwen3.5-9B | `baseline_cladder` | `cladder-rung1` | 300 | 0.6 | - | True | 0.9630 | 0.9633 | 0.9728 | 0.9533 | small/pilot |
| CLadder | `cladder-pilot-9b-rung2-baseline` | Qwen3.5-9B | `baseline_cladder` | `cladder-rung2` | 300 | 0.6 | - | True | 0.8529 | 0.8667 | 0.9508 | 0.7733 | small/pilot |
| CLadder | `cladder-pilot-9b-rung2-structured` | Qwen3.5-9B | `structured_cladder` | `cladder-rung2` | 300 | 0.6 | - | True | 0.8104 | 0.8300 | 0.9160 | 0.7267 | small/pilot |
| CLadder | `cladder-pilot-9b-structured` | Qwen3.5-9B | `structured_cladder` | `cladder-rung1` | 300 | 0.6 | - | True | 0.9257 | 0.9267 | 0.9384 | 0.9133 | small/pilot |
| CLadder | `cladder-pilot-baseline` | Qwen3.5-27B | `baseline_cladder` | `cladder-rung1` | 300 | 0.6 | - | True | 0.9695 | 0.9700 | 0.9862 | 0.9533 | small/pilot |
| CLadder | `cladder-pilot-structured` | Qwen3.5-27B | `structured_cladder` | `cladder-rung1` | 300 | 0.6 | - | True | 0.9695 | 0.9700 | 0.9862 | 0.9533 | small/pilot |
| CLadder | `cladder-smoke-baseline` | Qwen3.5-27B | `baseline_cladder` | `cladder-rung1` | 30 | 0.6 | - | True | 1.0000 | 1.0000 | 1.0000 | 1.0000 | small/pilot |
| CLadder | `cladder-smoke-structured` | Qwen3.5-27B | `structured_cladder` | `cladder-rung1` | 30 | 0.6 | - | True | 1.0000 | 1.0000 | 1.0000 | 1.0000 | small/pilot |
| Smoke, pilot, and small subsets | `baseline-enhanced-yes80` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 80 | 0.6 | - | True | 0.9262 | 0.8625 | 1.0000 | 0.8625 | small/pilot |
| Smoke, pilot, and small subsets | `gemma4-smoke` | Gemma4-31B | `structured_enhanced` | `causal-nlp/corr2cause` | 50 | 0.6 | - | False | 0.5714 | 0.9400 | 0.5000 | 0.6667 | small/pilot; unconstrained |
| Smoke, pilot, and small subsets | `gpt54mini-baseline-enhanced-pilot-20260417-0617` | GPT-5.4-mini | `baseline_enhanced` | `causal-nlp/corr2cause` | 50 | 0.6 | - | - | 1.0000 | 1.0000 | 1.0000 | 1.0000 | small/pilot |
| Smoke, pilot, and small subsets | `gpt54mini-healthcheck-20260422-064051` | GPT-5.4-mini | `structured_enhanced` | `causal-nlp/corr2cause` | 20 | 0.6 | - | - | 1.0000 | 1.0000 | 1.0000 | 1.0000 | healthcheck |
| Smoke, pilot, and small subsets | `gpt54mini-prompt-healthcheck` | GPT-5.4-mini | `structured_enhanced` | `causal-nlp/corr2cause` | 20 | 0.6 | - | - | 1.0000 | 1.0000 | 1.0000 | 1.0000 | healthcheck |
| Smoke, pilot, and small subsets | `gpt54mini-struct-n6-reasoning-high-v1` | GPT-5.4-mini | `structured_enhanced` | `data/corr2cause_n6_100_seed42.csv` | 100 | 0.6 | - | - | 0.7500 | 0.9200 | 0.9231 | 0.6316 | - |
| Smoke, pilot, and small subsets | `gpt54mini-struct-n6yes-auto-high-v1` | GPT-5.4-mini | `structured_enhanced` | `data/corr2cause_n6_yes_50_seed42.csv` | 50 | 0.6 | - | - | 0.9130 | 0.8400 | 1.0000 | 0.8400 | - |
| Smoke, pilot, and small subsets | `gpt54mini-structured-enhanced-pilot-20260417-0617` | GPT-5.4-mini | `structured_enhanced` | `causal-nlp/corr2cause` | 50 | 0.6 | - | - | 1.0000 | 1.0000 | 1.0000 | 1.0000 | small/pilot |
| Smoke, pilot, and small subsets | `magistral-smoke` | mistralai/Magistral-Small-2509 | `structured_enhanced` | `causal-nlp/corr2cause` | 50 | 0.6 | - | True | 0.4000 | 0.8800 | 0.2857 | 0.6667 | small/pilot |
| Smoke, pilot, and small subsets | `qwen36-smoke-baseline-n6` | Qwen3.6-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 30 | 0.6 | - | True | 0.8667 | 0.8667 | 0.9286 | 0.8125 | small/pilot |
| Smoke, pilot, and small subsets | `qwen36-smoke-baseline-n6-mt24k` | Qwen3.6-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 30 | 0.6 | - | True | 0.8667 | 0.8667 | 0.9286 | 0.8125 | small/pilot |
| Smoke, pilot, and small subsets | `qwen36-smoke-baseline-n6-mt8192-old` | Qwen3.6-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 30 | 0.6 | - | True | 0.7407 | 0.7667 | 0.9091 | 0.6250 | small/pilot |
| Smoke, pilot, and small subsets | `qwen36-smoke-structured-n6` | Qwen3.6-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 30 | 0.6 | - | True | 0.8667 | 0.8667 | 0.9286 | 0.8125 | small/pilot |
| Smoke, pilot, and small subsets | `qwen36-smoke-structured-n6-mt49k-24k` | Qwen3.6-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 30 | 0.6 | - | True | 0.8276 | 0.8333 | 0.9231 | 0.7500 | small/pilot |
| Smoke, pilot, and small subsets | `qwen36-smoke-structured-n6-mt8192-old` | Qwen3.6-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 30 | 0.6 | - | True | 0.8824 | 0.8667 | 0.8333 | 0.9375 | small/pilot |
| Smoke, pilot, and small subsets | `structured-enhanced-yes80` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 80 | 0.6 | - | True | 0.8889 | 0.8000 | 1.0000 | 0.8000 | small/pilot |
| Smoke, pilot, and small subsets | `structured-test-100` | Qwen3.5-27B | `structured` | `causal-nlp/corr2cause` | 100 | 0.6 | - | True | 0.0000 | 0.8700 | 0.0000 | 0.0000 | small/pilot |
| Smoke, pilot, and small subsets | `structured-test-100-v3` | Qwen3.5-27B | `structured` | `causal-nlp/corr2cause` | 100 | 0.6 | - | True | 0.1818 | 0.9100 | 0.1250 | 0.3333 | small/pilot |
| Smoke, pilot, and small subsets | `structured-test-100-v5` | Qwen3.5-27B | `structured` | `causal-nlp/corr2cause` | 100 | 0.6 | - | True | 0.4000 | 0.9700 | 0.5000 | 0.3333 | small/pilot |
| Smoke, pilot, and small subsets | `structured-v2-yes80` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 80 | 0.6 | - | True | 0.9262 | 0.8625 | 1.0000 | 0.8625 | small/pilot |

## Artifact Inventory

- `PROGRESS.md`: Chinese version of this report.
- `PROGRESS_EN.md`: English version for external discussion and advisor-facing review.
- `experiments/gpt54mini-structured-full-v3/` and `experiments/gpt54mini-structured-full-v1/`: restored full GPT-5.4-mini structured artifacts.
- `experiments/qwen35-best-temp-seeds-summary.json` and `.md`: Qwen3.5-27B n=6 balanced-200 temperature and seed-variance summary.
- `experiments/qwen36-best-temp-seeds-summary.json` and `.md`: Qwen3.6-27B n=6 balanced-200 temperature and seed-variance summary.
- `run_qwen35_best_temp_seed_variance.sh`: script for the Qwen3.5-27B temperature/seed experiment.
- `run_qwen36_aligned.sh` and `run_qwen36_best_temp_seed_variance.sh`: scripts for Qwen3.6 aligned full runs and follow-up temperature/seed experiments.
- `analysis/qwen_full_failure_analysis.md`: additional Qwen failure-analysis note.

## Cautions for Paper Tables

- Use full-test rows for headline numbers. The n=6 balanced-200 study is a stability and temperature analysis, not a replacement for full-test performance.
- For constrained Qwen structured results, cite `structured-v2-full` for Qwen3.5-27B and `qwen36-structured-full-aligned-stopfix` for Qwen3.6-27B.
- Do not mix unconstrained and constrained decoding results without marking the difference. `gemma4-full` is currently unconstrained.
- Treat `qwen36-baseline-full-t06-s42-mt8192-truncated`, early 20260404 Qwen runs, and smoke/pilot runs as superseded or diagnostic.
- GPT-5.4-mini structured v3/v1 now has restored `evaluation.json` and `usage.json` artifacts. The old structured v1 should still be clearly marked as an old API/tool-choice configuration.
