# 实验进展与结果总表

> 生成时间：2026-05-05。除非明确标注为历史记录，本文所有指标均来自当前工作区的 `experiments/*/evaluation.json`，并尽量配对读取同目录下的 `metadata.json`。

## 覆盖范围

- 当前在 `experiments/` 下找到 111 个可用 `evaluation.json`。
- 主指标是正类因果答案的 `F1_yes`；同时报告 accuracy、precision、recall 和 confusion matrix。
- 混淆矩阵统一写成 `TN, FP, FN, TP`，其中 `Yes` 是正类。
- 旧版 `PROGRESS.md` 里有一段 GPT-5.4-mini full-run 记录。2026-05-04 再次拉取 GitHub 后，`gpt54mini-structured-full-v3` 和 `gpt54mini-structured-full-v1` 的 JSON 产物已恢复到本地，因此现在可并入 JSON 可复核主表。

## 核心结论

- Qwen3.5-27B Corr2Cause full：structured F1_yes=0.8636，baseline=0.7301，提升 13.36pp；recall 提升 18.33pp。
- Qwen3.6-27B Corr2Cause full：structured F1_yes=0.8571，baseline=0.7592，提升 9.79pp；recall 提升 12.22pp。
- 新增 baseline controls：Qwen3.5-27B generic two-turn free-text baseline F1_yes=0.6755，明显低于 structured；Qwen3.6-27B single-turn struct-prompt baseline F1_yes=0.7453，说明结构化/PC 指令本身有帮助，但仍不能替代显式图对象外化。
- GPT-5.4-mini Corr2Cause full：structured v3 F1_yes=0.8858，baseline=0.8539，提升 3.19pp；old structured v1 F1_yes=0.7470，低于 baseline 10.69pp。
- Qwen3.5-9B Corr2Cause full：structured F1_yes=0.5956，baseline=0.3918，提升 20.39pp；recall 提升 21.11pp。
- Gemma4-31B Corr2Cause full：structured F1_yes=0.8739，baseline=0.8538，提升 2.01pp；recall 提升 5.56pp。注意 structured run 是 unconstrained。
- 在 n=6 balanced-200 多 seed 实验中，structured 比 baseline 稳定：Qwen3.5 structured 跨 seed 只有 9/200 个样本预测变化，Qwen3.5 baseline 是 44/200；Qwen3.6 structured 是 23/200，Qwen3.6 baseline 是 44/200。
- 高温度对 direct baseline 的伤害明显更大。T=1.2 时，Qwen3.5 baseline 降到 F1=0.3714，Qwen3.6 baseline 降到 F1=0.4658；同一子集上 structured 仍保持在 F1=0.8495 到 0.8817。
- 当前 JSON 可复核的 full Corr2Cause structured 最高分是 GPT-5.4-mini structured v3 F1=0.8858。开源/本地模型中 Gemma4 full 为 F1=0.8739，但它是 unconstrained；约束解码的 Qwen full runs 中，Qwen3.5-27B structured-v2 为 F1=0.8636，Qwen3.6-27B stop-fix structured 为 F1=0.8571。
- E3 rebuttal package（2026-07-08，GPT-5.4-mini，tool_choice=auto + reasoning_effort=high，与论文 v3 API 配置一致）：随机 n=7 与 ALARM-n7 上 baseline 即近饱和（F1 0.9763 / 0.9868，每样本约 1 万隐藏 reasoning tokens），structured 持平略升（0.9868 / 0.9901，两处 recall 均为 100%）；ASIA-n8 上 baseline 出现与开源模型同款的 recall 崩塌（F1 0.6875，recall 0.55，20 个正例漏 9 个），structured 恢复到 F1 0.8500（recall 0.85，FN 9→3）。ASIA 配对 exact McNemar p=0.42（168 样本 / 20 正例，统计不足，按方向性证据报告）。解读：压力集在 frontier API 档到 n=8 才开始区分方法，且 baseline 失败签名（Yes-规避、precision 保持）与 Qwen 一致。

## 实验设置说明

### 核心任务

- Corr2Cause 被处理为二分类任务：判断查询的因果陈述是否成立。`Yes` 是正类。
- Corr2Cause full test 共有 1,162 个样本；主 full-test runs 的标签分布是 180 个 `Yes`、982 个 `No`。
- `n=6 balanced-200` 指 `datasets/corr2cause/corr2cause_n6_balanced200.csv`，是一个较难的平衡子集，100 个正例、100 个负例。它用于温度选择和 seed 方差分析，不能替代 full test。
- OOD/generalization runs 包括 refactor 自然语言、paraphrase，以及生成的 hard graph families，例如 n=7、Alarm、Asia、neurovascular/covid/alzheimers 变体。
- CLadder 是单独的因果推理诊断任务，不应和 Corr2Cause 结果直接平均。

### 方法配置

- `baseline_enhanced`：direct/free reasoning baseline。模型直接读题并作答，没有显式的图工具输出传递到下一轮。`baseline_prompt_variant=struct` 时，system prompt 复用 structured/PC/CPDAG 指令，但仍是单轮 direct answer，没有 tool/schema 输出。
- `baseline_two_turn_free`：generic two-turn free-text control。Turn 1 只要求自由文本解释推理，不提供 PC/CPDAG/skeleton/v-structure scaffold；Turn 2 基于上一轮自由文本作答，用来控制“额外推理时间 + 两轮交互界面”本身。
- `structured_enhanced`：两阶段 structured thinking。Turn 1 通过 causal analysis tool 抽取结构化 causal graph/CPDAG-style 表示；Turn 2 基于该结构作答。近期 Qwen structured runs 使用 `turn1_stop_after_tool_call=true`，让 Turn 1 在工具输出后停止，避免继续漂移到答案生成。
- `structured` / older structured variants：早期 prompt 或 API 配置，保留用于诊断。多个旧 run 表现较差，不是当前 paper-facing structured 设置。
- Ablations/probes 会移除或扰动结构化表示、关闭 constrained decoding/thinking、简化 prompt、打乱图文本或移除 premise。它们是诊断实验，不是主结果。

### 推理默认配置

- 本地 Qwen 主实验使用 vLLM、tensor parallel size 2、GPU memory utilization 0.88、`max_model_len=32768`、thinking enabled、`top_p=0.95`、`top_k=0`、`min_p=0.0`；除非另有标注，seed 为 42。
- Full Qwen3.5-27B 主实验使用 temperature 0.6 和 constrained decoding。
- `qwen35-baseline-two-turn-free-full` 使用 Qwen3.5-27B、temperature 0.6、seed 42、Turn 1/Turn 2 各 `max_tokens=16384`；Qwen thinking token 没有单独预算，`<think>` 与可见文本共享该上限。
- Full Qwen3.6-27B aligned runs 使用 temperature 0.6、`max_tokens_kg=16384`、`max_tokens_answer=16384`、constrained decoding、seed 42；structured run 额外包含 `turn1_stop_after_tool_call=true`。
- `qwen36-baseline-struct-prompt-full` 使用 Qwen3.6-27B、temperature 0.6、seed 42、single-turn direct answer、`max_tokens_answer=16384`，并设置 `--baseline-prompt-variant struct` 复用 structured system prompt。
- 温度扫描在 seed 42 上使用 T in `{0, 0.7, 1.2}`。每个方法按 `F1_yes` 选择最佳温度；若并列，则按 accuracy，再按更低温度打破平局。随后在选定温度上运行 seeds `{42, 52, 62}`。
- `constrained_decoding=false` 的行会显式标注。它们有参考价值，但不能和 constrained main Qwen runs 严格等价比较。

## Corr2Cause Full-Test 主结果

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
| `qwen36-structured-full-aligned-stopfix` | Qwen3.6-27B | `structured_enhanced` | 1162 | 0.6 | True | 0.8571 | 0.9552 | 0.8478 | 0.8667 | TN=954, FP=28, FN=24, TP=156 | T1 stop after tool |
| `qwen9b-baseline-standard` | Qwen3.5-9B | `baseline_enhanced` | 1162 | 0.6 | True | 0.3918 | 0.8477 | 0.5135 | 0.3167 | TN=928, FP=54, FN=123, TP=57 | - |
| `qwen9b-structured-standard` | Qwen3.5-9B | `structured_enhanced` | 1162 | 0.6 | True | 0.5956 | 0.8890 | 0.6835 | 0.5278 | TN=938, FP=44, FN=85, TP=95 | - |
| `gemma4-baseline-standard` | Gemma4-31B | `baseline_enhanced` | 1162 | 0.6 | True | 0.8538 | 0.9570 | 0.9012 | 0.8111 | TN=966, FP=16, FN=34, TP=146 | - |
| `gemma4-full` | Gemma4-31B | `structured_enhanced` | 1162 | 0.6 | False | 0.8739 | 0.9613 | 0.8814 | 0.8667 | TN=961, FP=21, FN=24, TP=156 | unconstrained |

### Structured 相对 Baseline 的提升

| Comparison | Baseline run | Structured run | Base F1 | Struct F1 | Delta F1 | Delta Acc | Delta Recall | Caveat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GPT-5.4-mini | `gpt54mini-baseline-enhanced-20260417-0621` | `gpt54mini-structured-full-v3` | 0.8539 | 0.8858 | 3.19pp | 0.86pp | 5.56pp | restored from GitHub |
| Qwen3.5-27B | `baseline-enhanced-full` | `structured-v2-full` | 0.7301 | 0.8636 | 13.36pp | 3.44pp | 18.33pp | - |
| Qwen3.6-27B | `qwen36-baseline-full-aligned` | `qwen36-structured-full-aligned-stopfix` | 0.7592 | 0.8571 | 9.79pp | 2.84pp | 12.22pp | - |
| Qwen3.5-9B | `qwen9b-baseline-standard` | `qwen9b-structured-standard` | 0.3918 | 0.5956 | 20.39pp | 4.13pp | 21.11pp | - |
| Gemma4-31B | `gemma4-baseline-standard` | `gemma4-full` | 0.8538 | 0.8739 | 2.01pp | 0.43pp | 5.56pp | structured unconstrained |

### Qwen Full-Test 按变量数拆分

| Run | Variables | Samples | True Yes | F1_yes | Acc | P_yes | R_yes | CM |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `baseline-enhanced-full` | 2 | 6 | 0 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | [[6]] |
| `baseline-enhanced-full` | 3 | 48 | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | TN=45, FP=0, FN=0, TP=3 |
| `baseline-enhanced-full` | 4 | 72 | 0 | 0.0000 | 0.9861 | 0.0000 | 0.0000 | TN=71, FP=1, FN=0, TP=0 |
| `baseline-enhanced-full` | 5 | 514 | 57 | 0.8596 | 0.9689 | 0.8596 | 0.8596 | TN=449, FP=8, FN=8, TP=49 |
| `baseline-enhanced-full` | 6 | 522 | 120 | 0.6537 | 0.8640 | 0.7882 | 0.5583 | TN=384, FP=18, FN=53, TP=67 |
| `structured-v2-full` | 2 | 6 | 0 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | [[6]] |
| `structured-v2-full` | 3 | 48 | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | TN=45, FP=0, FN=0, TP=3 |
| `structured-v2-full` | 4 | 72 | 0 | 0.0000 | 0.9861 | 0.0000 | 0.0000 | TN=71, FP=1, FN=0, TP=0 |
| `structured-v2-full` | 5 | 514 | 57 | 0.9123 | 0.9805 | 0.9123 | 0.9123 | TN=452, FP=5, FN=5, TP=52 |
| `structured-v2-full` | 6 | 522 | 120 | 0.8398 | 0.9291 | 0.8739 | 0.8083 | TN=388, FP=14, FN=23, TP=97 |
| `qwen36-baseline-full-aligned` | 2 | 6 | 0 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | TN=6, FP=0, FN=0, TP=0 |
| `qwen36-baseline-full-aligned` | 3 | 48 | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | TN=45, FP=0, FN=0, TP=3 |
| `qwen36-baseline-full-aligned` | 4 | 72 | 0 | 0.0000 | 0.9861 | 0.0000 | 0.0000 | TN=71, FP=1, FN=0, TP=0 |
| `qwen36-baseline-full-aligned` | 5 | 514 | 57 | 0.8226 | 0.9572 | 0.7612 | 0.8947 | TN=441, FP=16, FN=6, TP=51 |
| `qwen36-baseline-full-aligned` | 6 | 522 | 120 | 0.7207 | 0.8812 | 0.7843 | 0.6667 | TN=380, FP=22, FN=40, TP=80 |
| `qwen36-structured-full-aligned-stopfix` | 2 | 6 | 0 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | TN=6, FP=0, FN=0, TP=0 |
| `qwen36-structured-full-aligned-stopfix` | 3 | 48 | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | TN=45, FP=0, FN=0, TP=3 |
| `qwen36-structured-full-aligned-stopfix` | 4 | 72 | 0 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | TN=72, FP=0, FN=0, TP=0 |
| `qwen36-structured-full-aligned-stopfix` | 5 | 514 | 57 | 0.9032 | 0.9767 | 0.8358 | 0.9825 | TN=446, FP=11, FN=1, TP=56 |
| `qwen36-structured-full-aligned-stopfix` | 6 | 522 | 120 | 0.8291 | 0.9234 | 0.8509 | 0.8083 | TN=385, FP=17, FN=23, TP=97 |

## 温度与 Seed 方差

### 最佳温度选择与多 Seed 总结

| Model | Method | Selected T | Seeds | F1 values | F1 mean +/- sd | Acc mean +/- sd | Recall mean +/- sd | Variable preds | Stable wrong |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-27B | baseline | 0 | 42, 52, 62 | 0.7857, 0.8023, 0.7439 | 0.7773 +/- 0.0301 | 0.8133 +/- 0.0208 | 0.6533 +/- 0.0404 | 44/200 | 16 |
| Qwen3.5-27B | structured | 0 | 42, 52, 62 | 0.8947, 0.8947, 0.8901 | 0.8932 +/- 0.0027 | 0.8983 +/- 0.0029 | 0.8500 +/- 0.0000 | 9/200 | 16 |
| Qwen3.6-27B | baseline | 0.7 | 42, 52, 62 | 0.8136, 0.8380, 0.8444 | 0.8320 +/- 0.0163 | 0.8500 +/- 0.0132 | 0.7433 +/- 0.0208 | 44/200 | 10 |
| Qwen3.6-27B | structured | 0.7 | 42, 52, 62 | 0.8877, 0.8830, 0.8556 | 0.8754 +/- 0.0173 | 0.8833 +/- 0.0161 | 0.8200 +/- 0.0173 | 23/200 | 13 |

### Seed 42 温度扫描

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

### 样本级 Seed 变化

| Model | Method | T | Pairwise disagreements | Any-seed variable | Variable Yes/No | Stable correct | Stable wrong |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-27B | baseline | 0 | 20, 24, 44 | 44/200 | 38/6 | 140 | 16 |
| Qwen3.5-27B | structured | 0 | 0, 9, 9 | 9/200 | 6/3 | 175 | 16 |
| Qwen3.6-27B | baseline | 0.7 | 32, 25, 31 | 44/200 | 32/12 | 146 | 10 |
| Qwen3.6-27B | structured | 0.7 | 13, 14, 19 | 23/200 | 15/8 | 164 | 13 |

解释：seed 影响看起来大，主要是因为这个子集又难又小，而且变化样本多数是靠近决策边界的正例。200 个样本里，只要少数 Yes recall 发生变化，`F1_yes` 就会移动几个百分点。Structured thinking 通过中间图约束 Turn 2，因此整体方差更小；但它也引入了 Turn 1 这个随机阶段，少量边或方向的差异仍可能翻转最终答案。温度会放大这种效应；direct baseline 没有显式图表示来稳定决策，所以尤其敏感。

## OOD 与生成 Corr2Cause 结果

### Refactor 与 Paraphrase

| Run | Model | Method | n | T | Constrained | F1_yes | Acc | P_yes | R_yes | CM | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `qwen-baseline-refactor` | Qwen3.5-27B | `baseline_enhanced` | 2246 | 0.6 | True | 0.7233 | 0.9261 | 0.8411 | 0.6345 | TN=1863, FP=41, FN=125, TP=217 | - |
| `qwen-structured-refactor` | Qwen3.5-27B | `structured_enhanced` | 2246 | 0.6 | True | 0.8279 | 0.9506 | 0.8812 | 0.7807 | TN=1868, FP=36, FN=75, TP=267 | - |
| `qwen-baseline-paraph` | Qwen3.5-27B | `baseline` | 1000 | - | - | 0.8356 | 0.9760 | 0.7531 | 0.9385 | TN=915, FP=20, FN=4, TP=61 | metadata missing |

### Generated/Hard 子集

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
| `gpt54mini-baseline-n7-20260708-0222` | GPT-5.4-mini | `baseline_enhanced` | 300 | 150 | 0.9763 | 0.9767 | 0.9931 | 0.9600 | E3 rebuttal; effort=high |
| `gpt54mini-structured-n7-20260708-0222` | GPT-5.4-mini | `structured_enhanced` | 300 | 150 | 0.9868 | 0.9867 | 0.9740 | 1.0000 | E3 rebuttal; effort=high |
| `gpt54mini-baseline-alarm-n7-20260708-0222` | GPT-5.4-mini | `baseline_enhanced` | 300 | 150 | 0.9868 | 0.9867 | 0.9803 | 0.9933 | E3 rebuttal; effort=high |
| `gpt54mini-structured-alarm-n7-20260708-0222` | GPT-5.4-mini | `structured_enhanced` | 300 | 150 | 0.9901 | 0.9900 | 0.9804 | 1.0000 | E3 rebuttal; effort=high |
| `gpt54mini-baseline-asia-n8-20260708-0222` | GPT-5.4-mini | `baseline_enhanced` | 168 | 20 | 0.6875 | 0.9405 | 0.9167 | 0.5500 | E3 rebuttal; recall collapse |
| `gpt54mini-structured-asia-n8-20260708-0222` | GPT-5.4-mini | `structured_enhanced` | 168 | 20 | 0.8500 | 0.9643 | 0.8500 | 0.8500 | E3 rebuttal; McNemar p=0.42 |

## Ablations 与 Probes

| Run | Category | Model | Method | n | F1_yes | Acc | P_yes | R_yes | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `ablation-drop-non_adjacent` | Ablations/diagnostics | Qwen3.5-27B | `structured_enhanced` | 200 | 0.8571 | 0.9900 | 0.8571 | 0.8571 | - |
| `ablation-drop-undirected` | Ablations/diagnostics | Qwen3.5-27B | `structured_enhanced` | 200 | 0.8000 | 0.9850 | 0.7500 | 0.8571 | - |
| `ablation-drop-v_structures` | Ablations/diagnostics | Qwen3.5-27B | `structured_enhanced` | 200 | 0.7692 | 0.9850 | 0.8333 | 0.7143 | - |
| `ablation-no-constrained` | Ablations/diagnostics | Qwen3.5-27B | `structured_enhanced` | 1162 | 0.7688 | 0.9337 | 0.8366 | 0.7111 | unconstrained |
| `ablation-no-thinking` | Ablations/diagnostics | Qwen3.5-27B | `structured_enhanced` | 1162 | 0.7195 | 0.9208 | 0.7973 | 0.6556 | - |
| `ablation-simple-prompt` | Ablations/diagnostics | Qwen3.5-27B | `structured` | 1162 | 0.3621 | 0.8726 | 0.8077 | 0.2333 | - |
| `ablation-simple-prompt-neutral-qwen27b` | Ablations/diagnostics | Qwen3.5-27B | `structured_enhanced` | 1162 | 0.7888 | 0.9415 | 0.8944 | 0.7056 | - |
| `qwen35-baseline-two-turn-free-full` | Baseline controls | Qwen3.5-27B | `baseline_two_turn_free` | 1162 | 0.6755 | 0.8941 | 0.6432 | 0.7111 | generic free-text two-turn; no PC/CPDAG scaffold |
| `qwen36-baseline-struct-prompt-full` | Baseline controls | Qwen3.6-27B | `baseline_enhanced` | 1162 | 0.7453 | 0.9182 | 0.7202 | 0.7722 | single-turn struct prompt; no tool/schema |
| `qwen9b-baseline-no-thinking` | Ablations/diagnostics | Qwen3.5-9B | `baseline_enhanced` | 1162 | 0.4558 | 0.8623 | 0.5877 | 0.3722 | - |
| `qwen9b-structured-no-constrained` | Ablations/diagnostics | Qwen3.5-9B | `structured_enhanced` | 1162 | 0.4585 | 0.8597 | 0.5702 | 0.3833 | unconstrained |
| `qwen9b-structured-no-thinking` | Ablations/diagnostics | Qwen3.5-9B | `structured_enhanced` | 1162 | 0.6446 | 0.8985 | 0.7039 | 0.5944 | - |
| `probe-no-premise` | Probe diagnostics | Qwen3.5-27B | `structured_enhanced` | 200 | 0.7692 | 0.9850 | 0.8333 | 0.7143 | - |
| `probe-no-premise-full-qwen27b` | Probe diagnostics | Qwen3.5-27B | `structured_enhanced` | 1162 | 0.8256 | 0.9484 | 0.8659 | 0.7889 | - |
| `probe-scrambled` | Probe diagnostics | Qwen3.5-27B | `structured_enhanced` | 200 | 0.7692 | 0.9850 | 0.8333 | 0.7143 | - |
| `probe-scrambled-directed-qwen27b` | Probe diagnostics | Qwen3.5-27B | `structured_enhanced` | 1162 | 0.8070 | 0.9432 | 0.8519 | 0.7667 | - |
| `probe-scrambled-full-qwen27b` | Probe diagnostics | Qwen3.5-27B | `structured_enhanced` | 1162 | 0.7432 | 0.9269 | 0.8146 | 0.6833 | - |
| `probe-scrambled-skeleton-qwen27b` | Probe diagnostics | Qwen3.5-27B | `structured_enhanced` | 1162 | 0.8011 | 0.9398 | 0.8198 | 0.7833 | - |
| `probe-scrambled-vstruct-qwen27b` | Probe diagnostics | Qwen3.5-27B | `structured_enhanced` | 1162 | 0.8000 | 0.9406 | 0.8364 | 0.7667 | - |

## CLadder 结果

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

## Smoke、Pilot、Legacy 与已被替代的 Runs

| Run | Model | Method | n | F1_yes | Acc | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `baseline-enhanced-yes80` | Qwen3.5-27B | `baseline_enhanced` | 80 | 0.9262 | 0.8625 | small/pilot |
| `baseline-full-v2` | Qwen3.5-27B | `baseline` | 1162 | 0.4658 | 0.8322 | - |
| `gemma4-smoke` | Gemma4-31B | `structured_enhanced` | 50 | 0.5714 | 0.9400 | small/pilot; unconstrained |
| `gpt54mini-baseline-enhanced-pilot-20260417-0617` | GPT-5.4-mini | `baseline_enhanced` | 50 | 1.0000 | 1.0000 | small/pilot |
| `gpt54mini-healthcheck-20260422-064051` | GPT-5.4-mini | `structured_enhanced` | 20 | 1.0000 | 1.0000 | healthcheck |
| `gpt54mini-prompt-healthcheck` | GPT-5.4-mini | `structured_enhanced` | 20 | 1.0000 | 1.0000 | healthcheck |
| `gpt54mini-struct-n6-reasoning-high-v1` | GPT-5.4-mini | `structured_enhanced` | 100 | 0.7500 | 0.9200 | n6 subset |
| `gpt54mini-struct-n6yes-auto-high-v1` | GPT-5.4-mini | `structured_enhanced` | 50 | 0.9130 | 0.8400 | n6 Yes-only subset |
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

## GPT-5.4-mini Structured Full 记录

2026-05-04 再次执行 `git fetch origin --prune` 后发现 GitHub 有新提交 `2316bb1`，随后已执行 `git pull --ff-only origin main`。这次远端提交恢复了 `experiments/gpt54mini-structured-full-v3/`、`experiments/gpt54mini-structured-full-v1/` 和 `experiments/gpt54mini-struct-n6yes-auto-high-v1/` 等目录，因此 GPT-5.4-mini structured full 现在已经有本地 JSON 产物可复核。

| Config | F1_yes | Accuracy | Precision | Recall | FN | FP | Source |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| GPT-5.4-mini structured v3 | 0.8858 | 0.9647 | 0.888 | 0.883 | 21 | 20 | `experiments/gpt54mini-structured-full-v3/evaluation.json` |
| GPT-5.4-mini old structured v1 | 0.7470 | 0.9277 | 0.816 | 0.689 | 56 | 28 | `experiments/gpt54mini-structured-full-v1/evaluation.json` |
| GPT-5.4-mini baseline free CoT | 0.8539 | 0.9561 | 0.882 | 0.828 | 31 | 20 | `experiments/gpt54mini-baseline-enhanced-20260417-0621/evaluation.json` and `origin/main:PROGRESS.md` |

旧记录中的关键结论是：structured v3 相比 baseline 提升 F1 +3.19pp、recall +5.56pp、FN 从 31 降到 21；而 old structured v1 比 baseline 低 10.69pp，说明早期 API/tool-choice 配置把 structured setting 压坏了。

| Variables | Samples | Positives | v3 F1 | v1 F1 | Baseline F1 | Delta v3-base |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 6 | 0 | - | - | - | - |
| 3 | 48 | 3 | 1.0000 | 1.000 | 1.0000 | +0.00pp |
| 4 | 72 | 0 | - | - | - | - |
| 5 | 514 | 57 | 0.9322 | 0.860 | 0.8966 | +3.57pp |
| 6 | 522 | 120 | 0.8632 | 0.676 | 0.8319 | +3.14pp |

| Config | Total tokens | Reasoning tokens | vs baseline |
| --- | ---: | ---: | ---: |
| GPT-5.4-mini structured v3 | 11,703,755 | 8,560,606 | 1.78x |
| GPT-5.4-mini old structured v1 | 6,489,614 | 3,406,382 | 0.99x |
| GPT-5.4-mini baseline | 6,561,921 | 5,767,490 | 1.00x |

当前 GPT-5.4-mini baseline full 的本地 usage artifact 记录了 6,561,921 total tokens、5,767,490 reasoning tokens，以及 1,162 个样本对应的 1,162 次 API calls。structured v3 的本地 usage artifact 记录了 11,703,755 total tokens、8,560,606 reasoning tokens，以及 2,324 次 API calls；old structured v1 记录了 6,489,614 total tokens、3,406,382 reasoning tokens，以及 2,324 次 API calls。

## 完整 Run 索引

| Category | Run | Model | Method | Dataset | n | T | Seed | Constr. | F1_yes | Acc | P_yes | R_yes | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Full Corr2Cause test | `baseline-enhanced-full` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.7301 | 0.9243 | 0.8151 | 0.6611 | - |
| Full Corr2Cause test | `baseline-full-v2` | Qwen3.5-27B | `baseline` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.4658 | 0.8322 | 0.4595 | 0.4722 | - |
| Full Corr2Cause test | `gemma4-baseline-standard` | Gemma4-31B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.8538 | 0.9570 | 0.9012 | 0.8111 | - |
| Full Corr2Cause test | `gemma4-full` | Gemma4-31B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | False | 0.8739 | 0.9613 | 0.8814 | 0.8667 | unconstrained |
| Full Corr2Cause test | `gpt54mini-baseline-enhanced-20260417-0621` | GPT-5.4-mini | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | - | 0.8539 | 0.9561 | 0.8817 | 0.8278 | - |
| Full Corr2Cause test | `gpt54mini-structured-full-v1` | GPT-5.4-mini | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | - | 0.7470 | 0.9277 | 0.8158 | 0.6889 | old API/tool-choice setting |
| Full Corr2Cause test | `gpt54mini-structured-full-v3` | GPT-5.4-mini | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | - | 0.8858 | 0.9647 | 0.8883 | 0.8833 | restored from GitHub |
| Full Corr2Cause test | `qwen3.5-27b-baseline-20260404-1212` | Qwen3.5-27B | `baseline` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.1063 | 0.6962 | 0.0977 | 0.1167 | - |
| Full Corr2Cause test | `qwen3.5-27b-structured-20260404-1248` | Qwen3.5-27B | `structured` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.1529 | 0.7522 | 0.1625 | 0.1444 | - |
| Full Corr2Cause test | `qwen36-baseline-full-aligned` | Qwen3.6-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | 42 | True | 0.7592 | 0.9269 | 0.7746 | 0.7444 | - |
| Full Corr2Cause test | `qwen36-baseline-full-t06-s42-mt8192-truncated` | Qwen3.6-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.6625 | 0.9062 | 0.7483 | 0.5944 | truncated/superseded |
| Full Corr2Cause test | `qwen36-structured-full-aligned-stopfix` | Qwen3.6-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | 42 | True | 0.8571 | 0.9552 | 0.8478 | 0.8667 | T1 stop after tool |
| Full Corr2Cause test | `qwen9b-baseline-standard` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.3918 | 0.8477 | 0.5135 | 0.3167 | - |
| Full Corr2Cause test | `qwen9b-structured-standard` | Qwen3.5-9B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.5956 | 0.8890 | 0.6835 | 0.5278 | - |
| Full Corr2Cause test | `structured-full-v3` | Qwen3.5-27B | `structured` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.3333 | 0.7694 | 0.3018 | 0.3722 | - |
| Full Corr2Cause test | `structured-v2-full` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.8636 | 0.9587 | 0.8837 | 0.8444 | - |
| Temp/seed n6 balanced-200 | `qwen35-baseline-n6bal200-t0-s42` | Qwen3.5-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 42 | True | 0.7857 | 0.8200 | 0.9706 | 0.6600 | - |
| Temp/seed n6 balanced-200 | `qwen35-baseline-n6bal200-t0-s52` | Qwen3.5-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 52 | True | 0.8023 | 0.8300 | 0.9583 | 0.6900 | - |
| Temp/seed n6 balanced-200 | `qwen35-baseline-n6bal200-t0-s62` | Qwen3.5-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 62 | True | 0.7439 | 0.7900 | 0.9531 | 0.6100 | - |
| Temp/seed n6 balanced-200 | `qwen35-baseline-n6bal200-t07-s42` | Qwen3.5-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 42 | True | 0.7765 | 0.8100 | 0.9429 | 0.6600 | - |
| Temp/seed n6 balanced-200 | `qwen35-baseline-n6bal200-t12-s42` | Qwen3.5-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 1.2 | 42 | True | 0.3714 | 0.5600 | 0.6500 | 0.2600 | - |
| Temp/seed n6 balanced-200 | `qwen35-structured-n6bal200-t0-s42` | Qwen3.5-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 42 | True | 0.8947 | 0.9000 | 0.9444 | 0.8500 | T1 stop after tool |
| Temp/seed n6 balanced-200 | `qwen35-structured-n6bal200-t0-s52` | Qwen3.5-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 52 | True | 0.8947 | 0.9000 | 0.9444 | 0.8500 | T1 stop after tool |
| Temp/seed n6 balanced-200 | `qwen35-structured-n6bal200-t0-s62` | Qwen3.5-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 62 | True | 0.8901 | 0.8950 | 0.9341 | 0.8500 | T1 stop after tool |
| Temp/seed n6 balanced-200 | `qwen35-structured-n6bal200-t07-s42` | Qwen3.5-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 42 | True | 0.8783 | 0.8850 | 0.9326 | 0.8300 | T1 stop after tool |
| Temp/seed n6 balanced-200 | `qwen35-structured-n6bal200-t12-s42` | Qwen3.5-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 1.2 | 42 | True | 0.8495 | 0.8600 | 0.9186 | 0.7900 | T1 stop after tool |
| Temp/seed n6 balanced-200 | `qwen36-baseline-n6bal200-t0-s42` | Qwen3.6-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 42 | True | 0.7907 | 0.8200 | 0.9444 | 0.6800 | - |
| Temp/seed n6 balanced-200 | `qwen36-baseline-n6bal200-t03-s42` | Qwen3.6-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.3 | 42 | True | 0.7861 | 0.8150 | 0.9315 | 0.6800 | - |
| Temp/seed n6 balanced-200 | `qwen36-baseline-n6bal200-t07-s42` | Qwen3.6-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 42 | True | 0.8136 | 0.8350 | 0.9351 | 0.7200 | - |
| Temp/seed n6 balanced-200 | `qwen36-baseline-n6bal200-t07-s52` | Qwen3.6-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 52 | True | 0.8380 | 0.8550 | 0.9494 | 0.7500 | - |
| Temp/seed n6 balanced-200 | `qwen36-baseline-n6bal200-t07-s62` | Qwen3.6-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 62 | True | 0.8444 | 0.8600 | 0.9500 | 0.7600 | - |
| Temp/seed n6 balanced-200 | `qwen36-baseline-n6bal200-t12-s42` | Qwen3.6-27B | `baseline_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 1.2 | 42 | True | 0.4658 | 0.6100 | 0.7391 | 0.3400 | - |
| Temp/seed n6 balanced-200 | `qwen36-structured-n6bal200-t0-s42` | Qwen3.6-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.0 | 42 | True | 0.8710 | 0.8800 | 0.9419 | 0.8100 | T1 stop after tool |
| Temp/seed n6 balanced-200 | `qwen36-structured-n6bal200-t03-s42` | Qwen3.6-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.3 | 42 | True | 0.8830 | 0.8900 | 0.9432 | 0.8300 | T1 stop after tool |
| Temp/seed n6 balanced-200 | `qwen36-structured-n6bal200-t07-s42` | Qwen3.6-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 42 | True | 0.8877 | 0.8950 | 0.9540 | 0.8300 | T1 stop after tool |
| Temp/seed n6 balanced-200 | `qwen36-structured-n6bal200-t07-s52` | Qwen3.6-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 52 | True | 0.8830 | 0.8900 | 0.9432 | 0.8300 | T1 stop after tool |
| Temp/seed n6 balanced-200 | `qwen36-structured-n6bal200-t07-s62` | Qwen3.6-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 0.7 | 62 | True | 0.8556 | 0.8650 | 0.9195 | 0.8000 | T1 stop after tool |
| Temp/seed n6 balanced-200 | `qwen36-structured-n6bal200-t12-s42` | Qwen3.6-27B | `structured_enhanced` | `datasets/corr2cause/corr2cause_n6_balanced200.csv` | 200 | 1.2 | 42 | True | 0.8817 | 0.8900 | 0.9535 | 0.8200 | T1 stop after tool |
| OOD/refactor/paraphrase | `qwen-baseline-paraph` | Qwen3.5-27B | `baseline` | - | 1000 | - | - | - | 0.8356 | 0.9760 | 0.7531 | 0.9385 | metadata missing |
| OOD/refactor/paraphrase | `qwen-baseline-refactor` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 2246 | 0.6 | - | True | 0.7233 | 0.9261 | 0.8411 | 0.6345 | - |
| OOD/refactor/paraphrase | `qwen-structured-refactor` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 2246 | 0.6 | - | True | 0.8279 | 0.9506 | 0.8812 | 0.7807 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-alarm-n7-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.1538 | 0.4867 | 0.4375 | 0.0933 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-alarm-n7-27b-structured` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.8873 | 0.8967 | 0.9760 | 0.8133 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-alarm-n7-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.2245 | 0.4933 | 0.4783 | 0.1467 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-alarm-n7-9b-structured` | Qwen3.5-9B | `structured_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.3366 | 0.5533 | 0.6538 | 0.2267 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-asia-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 168 | 0.6 | - | True | 0.0930 | 0.7679 | 0.0870 | 0.1000 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-asia-27b-structured` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 168 | 0.6 | - | True | 0.6000 | 0.9048 | 0.6000 | 0.6000 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-asia-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 40 | 0.6 | - | True | 0.0952 | 0.5250 | 1.0000 | 0.0500 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-asia-9b-structured` | Qwen3.5-9B | `structured_enhanced` | `causal-nlp/corr2cause` | 40 | 0.6 | - | True | 0.3333 | 0.6000 | 1.0000 | 0.2000 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-n7-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.2842 | 0.5467 | 0.6750 | 0.1800 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-n7-27b-structured` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.9187 | 0.9233 | 0.9774 | 0.8667 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-n7-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.2732 | 0.5567 | 0.7576 | 0.1667 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-n7-9b-structured` | Qwen3.5-9B | `structured_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.3725 | 0.5733 | 0.7037 | 0.2533 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-nv-alzheimers-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 162 | 0.6 | - | True | 0.2600 | 0.5432 | 0.6842 | 0.1605 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-nv-alzheimers-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 162 | 0.6 | - | True | 0.3396 | 0.5679 | 0.7200 | 0.2222 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-nv-covid19-large7-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.2567 | 0.5367 | 0.6486 | 0.1600 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-nv-covid19-large7-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 300 | 0.6 | - | True | 0.2421 | 0.5200 | 0.5750 | 0.1533 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-nv-covid19-small-27b-baseline` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 100 | 0.6 | - | True | 0.2462 | 0.5100 | 0.5333 | 0.1600 | - |
| Generated/hard Corr2Cause subsets | `corr2cause-nv-covid19-small-9b-baseline` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 100 | 0.6 | - | True | 0.1695 | 0.5100 | 0.5556 | 0.1000 | - |
| Generated/hard Corr2Cause subsets | `gpt54mini-baseline-n7-20260708-0222` | GPT-5.4-mini | `baseline_enhanced` | `datasets/corr2cause_extended/n7_pilot300.csv` | 300 | 0.6 | - | - | 0.9763 | 0.9767 | 0.9931 | 0.9600 | E3 rebuttal; tool_choice=auto, effort=high |
| Generated/hard Corr2Cause subsets | `gpt54mini-structured-n7-20260708-0222` | GPT-5.4-mini | `structured_enhanced` | `datasets/corr2cause_extended/n7_pilot300.csv` | 300 | 0.6 | - | - | 0.9868 | 0.9867 | 0.9740 | 1.0000 | E3 rebuttal; tool_choice=auto, effort=high |
| Generated/hard Corr2Cause subsets | `gpt54mini-baseline-alarm-n7-20260708-0222` | GPT-5.4-mini | `baseline_enhanced` | `datasets/corr2cause_extended/alarm_n7_pilot.csv` | 300 | 0.6 | - | - | 0.9868 | 0.9867 | 0.9803 | 0.9933 | E3 rebuttal; tool_choice=auto, effort=high |
| Generated/hard Corr2Cause subsets | `gpt54mini-structured-alarm-n7-20260708-0222` | GPT-5.4-mini | `structured_enhanced` | `datasets/corr2cause_extended/alarm_n7_pilot.csv` | 300 | 0.6 | - | - | 0.9901 | 0.9900 | 0.9804 | 1.0000 | E3 rebuttal; tool_choice=auto, effort=high |
| Generated/hard Corr2Cause subsets | `gpt54mini-baseline-asia-n8-20260708-0222` | GPT-5.4-mini | `baseline_enhanced` | `datasets/corr2cause_extended/asia_pilot_full.csv` | 168 | 0.6 | - | - | 0.6875 | 0.9405 | 0.9167 | 0.5500 | E3 rebuttal; recall collapse (FN 9/20) |
| Generated/hard Corr2Cause subsets | `gpt54mini-structured-asia-n8-20260708-0222` | GPT-5.4-mini | `structured_enhanced` | `datasets/corr2cause_extended/asia_pilot_full.csv` | 168 | 0.6 | - | - | 0.8500 | 0.9643 | 0.8500 | 0.8500 | E3 rebuttal; exact McNemar p=0.42 vs paired baseline |
| Ablations/diagnostics | `ablation-drop-non_adjacent` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 200 | 0.6 | - | True | 0.8571 | 0.9900 | 0.8571 | 0.8571 | - |
| Ablations/diagnostics | `ablation-drop-undirected` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 200 | 0.6 | - | True | 0.8000 | 0.9850 | 0.7500 | 0.8571 | - |
| Ablations/diagnostics | `ablation-drop-v_structures` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 200 | 0.6 | - | True | 0.7692 | 0.9850 | 0.8333 | 0.7143 | - |
| Ablations/diagnostics | `ablation-no-constrained` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | False | 0.7688 | 0.9337 | 0.8366 | 0.7111 | unconstrained |
| Ablations/diagnostics | `ablation-no-thinking` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.7195 | 0.9208 | 0.7973 | 0.6556 | - |
| Ablations/diagnostics | `ablation-simple-prompt` | Qwen3.5-27B | `structured` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.3621 | 0.8726 | 0.8077 | 0.2333 | - |
| Ablations/diagnostics | `ablation-simple-prompt-neutral-qwen27b` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.7888 | 0.9415 | 0.8944 | 0.7056 | - |
| Baseline controls | `qwen35-baseline-two-turn-free-full` | Qwen3.5-27B | `baseline_two_turn_free` | `causal-nlp/corr2cause` | 1162 | 0.6 | 42 | True | 0.6755 | 0.8941 | 0.6432 | 0.7111 | generic free-text two-turn; T1/T2 max_tokens=16384 |
| Baseline controls | `qwen36-baseline-struct-prompt-full` | Qwen3.6-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | 42 | True | 0.7453 | 0.9182 | 0.7202 | 0.7722 | single-turn struct prompt; no tool/schema |
| Ablations/diagnostics | `qwen9b-baseline-no-thinking` | Qwen3.5-9B | `baseline_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.4558 | 0.8623 | 0.5877 | 0.3722 | - |
| Ablations/diagnostics | `qwen9b-structured-no-constrained` | Qwen3.5-9B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | False | 0.4585 | 0.8597 | 0.5702 | 0.3833 | unconstrained |
| Ablations/diagnostics | `qwen9b-structured-no-thinking` | Qwen3.5-9B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.6446 | 0.8985 | 0.7039 | 0.5944 | - |
| Probe diagnostics | `probe-no-premise` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 200 | 0.6 | - | True | 0.7692 | 0.9850 | 0.8333 | 0.7143 | - |
| Probe diagnostics | `probe-no-premise-full-qwen27b` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.8256 | 0.9484 | 0.8659 | 0.7889 | - |
| Probe diagnostics | `probe-scrambled` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 200 | 0.6 | - | True | 0.7692 | 0.9850 | 0.8333 | 0.7143 | - |
| Probe diagnostics | `probe-scrambled-directed-qwen27b` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.8070 | 0.9432 | 0.8519 | 0.7667 | - |
| Probe diagnostics | `probe-scrambled-full-qwen27b` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.7432 | 0.9269 | 0.8146 | 0.6833 | - |
| Probe diagnostics | `probe-scrambled-skeleton-qwen27b` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.8011 | 0.9398 | 0.8198 | 0.7833 | - |
| Probe diagnostics | `probe-scrambled-vstruct-qwen27b` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 1162 | 0.6 | - | True | 0.8000 | 0.9406 | 0.8364 | 0.7667 | - |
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
| Smoke/pilot/small subsets | `baseline-enhanced-yes80` | Qwen3.5-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 80 | 0.6 | - | True | 0.9262 | 0.8625 | 1.0000 | 0.8625 | small/pilot |
| Smoke/pilot/small subsets | `gemma4-smoke` | Gemma4-31B | `structured_enhanced` | `causal-nlp/corr2cause` | 50 | 0.6 | - | False | 0.5714 | 0.9400 | 0.5000 | 0.6667 | small/pilot; unconstrained |
| Smoke/pilot/small subsets | `gpt54mini-baseline-enhanced-pilot-20260417-0617` | GPT-5.4-mini | `baseline_enhanced` | `causal-nlp/corr2cause` | 50 | 0.6 | - | - | 1.0000 | 1.0000 | 1.0000 | 1.0000 | small/pilot |
| Smoke/pilot/small subsets | `gpt54mini-healthcheck-20260422-064051` | GPT-5.4-mini | `structured_enhanced` | `causal-nlp/corr2cause` | 20 | 0.6 | - | - | 1.0000 | 1.0000 | 1.0000 | 1.0000 | healthcheck |
| Smoke/pilot/small subsets | `gpt54mini-prompt-healthcheck` | GPT-5.4-mini | `structured_enhanced` | `causal-nlp/corr2cause` | 20 | 0.6 | - | - | 1.0000 | 1.0000 | 1.0000 | 1.0000 | healthcheck |
| Smoke/pilot/small subsets | `gpt54mini-struct-n6-reasoning-high-v1` | GPT-5.4-mini | `structured_enhanced` | `data/corr2cause_n6_100_seed42.csv` | 100 | 0.6 | - | - | 0.7500 | 0.9200 | 0.9231 | 0.6316 | n6 subset |
| Smoke/pilot/small subsets | `gpt54mini-struct-n6yes-auto-high-v1` | GPT-5.4-mini | `structured_enhanced` | `data/corr2cause_n6_yes_50_seed42.csv` | 50 | 0.6 | - | - | 0.9130 | 0.8400 | 1.0000 | 0.8400 | n6 Yes-only subset |
| Smoke/pilot/small subsets | `gpt54mini-structured-enhanced-pilot-20260417-0617` | GPT-5.4-mini | `structured_enhanced` | `causal-nlp/corr2cause` | 50 | 0.6 | - | - | 1.0000 | 1.0000 | 1.0000 | 1.0000 | small/pilot |
| Smoke/pilot/small subsets | `magistral-smoke` | mistralai/Magistral-Small-2509 | `structured_enhanced` | `causal-nlp/corr2cause` | 50 | 0.6 | - | True | 0.4000 | 0.8800 | 0.2857 | 0.6667 | small/pilot |
| Smoke/pilot/small subsets | `qwen36-smoke-baseline-n6` | Qwen3.6-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 30 | 0.6 | - | True | 0.8667 | 0.8667 | 0.9286 | 0.8125 | small/pilot |
| Smoke/pilot/small subsets | `qwen36-smoke-baseline-n6-mt24k` | Qwen3.6-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 30 | 0.6 | - | True | 0.8667 | 0.8667 | 0.9286 | 0.8125 | small/pilot |
| Smoke/pilot/small subsets | `qwen36-smoke-baseline-n6-mt8192-old` | Qwen3.6-27B | `baseline_enhanced` | `causal-nlp/corr2cause` | 30 | 0.6 | - | True | 0.7407 | 0.7667 | 0.9091 | 0.6250 | small/pilot |
| Smoke/pilot/small subsets | `qwen36-smoke-structured-n6` | Qwen3.6-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 30 | 0.6 | - | True | 0.8667 | 0.8667 | 0.9286 | 0.8125 | small/pilot |
| Smoke/pilot/small subsets | `qwen36-smoke-structured-n6-mt49k-24k` | Qwen3.6-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 30 | 0.6 | - | True | 0.8276 | 0.8333 | 0.9231 | 0.7500 | small/pilot |
| Smoke/pilot/small subsets | `qwen36-smoke-structured-n6-mt8192-old` | Qwen3.6-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 30 | 0.6 | - | True | 0.8824 | 0.8667 | 0.8333 | 0.9375 | small/pilot |
| Smoke/pilot/small subsets | `structured-enhanced-yes80` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 80 | 0.6 | - | True | 0.8889 | 0.8000 | 1.0000 | 0.8000 | small/pilot |
| Smoke/pilot/small subsets | `structured-test-100` | Qwen3.5-27B | `structured` | `causal-nlp/corr2cause` | 100 | 0.6 | - | True | 0.0000 | 0.8700 | 0.0000 | 0.0000 | small/pilot |
| Smoke/pilot/small subsets | `structured-test-100-v3` | Qwen3.5-27B | `structured` | `causal-nlp/corr2cause` | 100 | 0.6 | - | True | 0.1818 | 0.9100 | 0.1250 | 0.3333 | small/pilot |
| Smoke/pilot/small subsets | `structured-test-100-v5` | Qwen3.5-27B | `structured` | `causal-nlp/corr2cause` | 100 | 0.6 | - | True | 0.4000 | 0.9700 | 0.5000 | 0.3333 | small/pilot |
| Smoke/pilot/small subsets | `structured-v2-yes80` | Qwen3.5-27B | `structured_enhanced` | `causal-nlp/corr2cause` | 80 | 0.6 | - | True | 0.9262 | 0.8625 | 1.0000 | 0.8625 | small/pilot |

## 产物清单

- `experiments/qwen35-best-temp-seeds-summary.json` 和 `.md`：Qwen3.5-27B n=6 balanced-200 温度选择与 seed 方差总结。
- `experiments/qwen36-best-temp-seeds-summary.json` 和 `.md`：Qwen3.6-27B n=6 balanced-200 温度选择与 seed 方差总结。
- `experiments/gpt54mini-structured-full-v3/` 和 `experiments/gpt54mini-structured-full-v1/`：2026-05-04 从 GitHub fast-forward pull 恢复的 GPT-5.4-mini full structured 产物。
- `run_qwen35_best_temp_seed_variance.sh`：Qwen3.5-27B temperature/seed 实验脚本。
- `run_qwen36_aligned.sh` 和 `run_qwen36_best_temp_seed_variance.sh`：Qwen3.6 aligned full runs 与后续 temperature/seed 实验脚本。
- `analysis/qwen_full_failure_analysis.md`：当前工作区已有的 Qwen failure analysis 说明。
- `experiments/gpt54mini-e3-stress-summary.json` 和 `.md`：E3 rebuttal package（GPT-5.4-mini 大图压力测试，n7/ALARM-n7/ASIA-n8 × baseline/structured）结果与成本总结，2026-07-08。
- `run_e3_stress_api.sh`：E3 API 压力测试链脚本；支持 `E3_STAMP` 断点续跑与 `E3_PROXY` 本地代理路由。

## 写论文表格时的注意事项

- Headline numbers 应使用 full-test rows。n=6 balanced-200 多 seed 实验是稳定性/温度分析，不是 full-test performance 的替代。
- 引用当前 constrained structured Qwen 结果时，Qwen3.5-27B 优先使用 `structured-v2-full`，Qwen3.6-27B 优先使用 `qwen36-structured-full-aligned-stopfix`。
- 不要在不标注差异的情况下混用 unconstrained 与 constrained decoding；`gemma4-full` 当前是 unconstrained。
- `qwen36-baseline-full-t06-s42-mt8192-truncated`、早期 20260404 Qwen runs，以及 smoke/pilot runs 应视为已被替代或仅供诊断。
- GPT-5.4-mini structured v3/v1 的 `evaluation.json` 与 `usage.json` 已恢复，可作为当前 source-of-truth；old structured v1 仍应明确标注为旧 API/tool-choice 配置。
