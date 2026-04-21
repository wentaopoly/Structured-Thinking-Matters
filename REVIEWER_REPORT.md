# NeurIPS 2026 审稿意见与待补实验清单

> 针对论文：`structured-thinking-neurips2026/neurips_2026.tex`
> 本文件基于对论文 + 代码 + 实验数据的系统核对生成，目的是让你在服务器上直接按清单执行缺失的实验。
> 生成时间：2026-04-22

---

## 0. 总体结论

核心发现可信，论文里每个数字都能和 `experiments/*/evaluation.json` 对上。但投稿状态有以下问题：

- **(A) framing 错误**：baseline 并非真正 "instruction-matched"
- **(B) 消融/probe 存在 confound**：审稿人会抓
- **(C) 结构未完成**：draft markers 还开着、checklist 全是 `\answerTODO`、参考文献仅 18 条
- **(D) 论文自己用 `\expneeded{}` 标记的缺失实验还没补**

当前推荐：**borderline reject，除非下文 P0 项完成**。主结果 +13pp 是真的，但论据撑不住。

评分：Soundness 2/4，Presentation 2/4，Contribution 3/4，Confidence 3/5。

---

## 1. 数据核对（全部已验证）

| Claim in paper | 实验目录 | F1 | 是否一致 |
|---|---|---|---|
| Qwen3.5-27B Baseline ID 73.01 | `baseline-enhanced-full` | 0.7301 | ✅ |
| Qwen3.5-27B Structured ID 86.36 | `structured-v2-full` | 0.8636 | ✅ |
| 混淆矩阵 TP=152 FN=28 FP=20 | 同上 | `[[962,20],[28,152]]` | ✅ |
| Qwen3.5-27B Baseline OOD 72.33 | `qwen-baseline-refactor` (n=2246) | 0.7233 | ✅ |
| Qwen3.5-27B Structured OOD 82.79 | `qwen-structured-refactor` (n=2246) | 0.8279 | ✅ |
| Gemma-4-31B Baseline 85.38 | `gemma4-baseline-standard` | 0.8538 | ✅ |
| Gemma-4-31B Structured 87.39 | `gemma4-full`（**constrained_decoding=false**） | 0.8739 | ⚠️ 见 W4 |
| Qwen3.5-9B Baseline 39.18 | `qwen9b-baseline-standard` | 0.3918 | ✅ |
| Qwen3.5-9B Structured 59.56 | `qwen9b-structured-standard` | 0.5956 | ✅ |
| GPT-5.4-mini Baseline 85.39 | `gpt54mini-baseline-enhanced-20260417-0621` | 0.8539 | ✅ |
| GPT-5.4-mini Structured | `gpt54mini-structured-full-v1`（正在跑） | 待填 | 🔄 |
| --thinking 71.95 | `ablation-no-thinking` | 0.7195 | ✅ |
| --constrained 76.88 | `ablation-no-constrained` | 0.7688 | ✅ |
| --PC prompt 36.21 | `ablation-simple-prompt` | 0.3621 | ⚠️ 见 W2 |
| drop non_adjacent 85.71 | `ablation-drop-non_adjacent` (n=200) | 0.8571 | ✅ |
| 9B --thinking 64.46 | `qwen9b-structured-no-thinking` | 0.6446 | ✅ |
| 9B --constrained 45.85 | `qwen9b-structured-no-constrained` | 0.4585 | ✅ |
| 9B baseline --thinking 45.58 | `qwen9b-baseline-no-thinking` | 0.4558 | ✅ |
| probe no-premise 76.92 | `probe-no-premise` (n=200) | 0.7692 | ⚠️ 见 W3 |
| probe scrambled 76.92 | `probe-scrambled` (n=200) | 0.7692 | ⚠️ 见 W3 |
| 失败模式 13/8/6/5 of 32 | `analysis/failure_modes.json` | 一致 | ✅ |

---

## 2. 主要弱点（每条都可操作）

### W1 🔴 "instruction-matched" baseline 名不副实（**第一优先级修复**）

**位置**：Abstract 第 55 行、§1、§3.3、Appendix A.3。

**证据**（`src/prompts.py`）：
- `BaselineEnhanced` 用 `SYSTEM_BASELINE_ENHANCED` = `ENHANCED_REASONING` 块（L12-39）——通用 5 步因果发现框架
- `Structured Thinking` 用 `SYSTEM_STRUCTURED_V2`（L131-162）——显式 PC 算法，含 Step 1/2/3/4 标题、sep(X,Y)、Meek R1/R2/R3、CRITICAL 强调

这是**两个不同的 prompt**。Appendix A.3 承认"cover the same algorithmic content"，但 abstract/intro/method 说 "same PC-algorithm system prompt" 是错的。advisor #1 注释已标这个 confound。

**修复**：用 `SYSTEM_STRUCTURED_V2` 原样重跑 baseline（**见 §3 P0-1 命令**）。

### W2 🔴 --PC-prompt 消融 conflate 了两个变量

**位置**：§Ablations L260-266。

从 Turn 1 去掉 `SYSTEM_STRUCTURED_V2` 的同时，也让 Turn-2 `make_tool_result_v2` 里仍用的 skeleton / v-structure / Meek 词汇失去锚点。86.4→36.2 的跌落 = (PC 推理内容) + (Turn-2 词汇不匹配) 混合。

**修复**：重跑 --PC-prompt 时用中性措辞的 Turn-2 模板（见 §3 P0-3）。或者把"dominant"软化成"largest by raw magnitude, confounded with Turn-2 vocabulary alignment"。

### W3 🔴 probe 的 `76.92 = 76.92` 空结果当前无法解读

**位置**：Table 5、§5。

7 正例 / 200 样本 → F1 量子 ≈ 0.09，两个 probe 等值几乎等于抛硬币。论文机制 claim "graph is load-bearing" 的**唯一**证据就这一张表。

**修复**：n=1162 全集重跑 probe，再加 partial-scramble（只乱 v-structures / 只乱 skeleton）才能定位是图的哪一部分起作用（见 §3 P0-2 和 P1-10）。

### W4 🟡 Gemma Structured 没开约束解码 → 不是 apples-to-apples

**位置**：Table 1、`gemma4-full/metadata.json` 中 `constrained_decoding: false`。

方法的核心身份是"约束解码进 CPDAG"。Gemma 不开约束跑等于跑了另一种方法。

**修复**：要么把 Gemma 降到"additional observations"，要么修好 xgrammar/outlines 对 Gemma tokenizer 的支持后重跑。短期建议降格，不进主表。

### W5 🟡 只有单一 benchmark（且几乎完美匹配方法）

Corr2Cause ground truth 字面上就是"在 CPDAG 每个 DAG 里是否成立"，你的方法就是显式输出 CPDAG。审稿人会说这是 tautology。

**修复**：至少加一个第二 benchmark。优先级：**CLadder**（`jin2023cladder` 已引）→ Tübingen cause-effect pairs → 合成更大 n（7、8）。

### W6 🟡 OOD 退化被淡化

Structured 在 paraphrase shift 下跌 -3.6pp；baseline 只跌 -0.7pp。论文领句是 "advantage remains +10.5pp" 属实但避重就轻。

**修复**：在 abstract 同时说 "the advantage persists" + "the method loses more under shift"。不要让审稿人去 Limitations 里挖。

### W7 🟡 9B "thinking 有害" 只有观察 + 假设

§5.2 reasoning-quality threshold 是推测。

**修复**：50 个 9B+thinking failure case 手工标，看 trace 错误是否预测下游 CPDAG 错误（3-4h）。不做就把 §5.2 降到附录。

### W8 🟡 9B 消融不完整

Table 3 缺 --PC-prompt 行。加一行就能说 "PC prompt is scale-invariant contributor"。

### W9 🟡 参考文献只 18 条

至少加：Willard & Louf 2023（Outlines）、Yao 2023 ReAct、Schick 2023 Toolformer、Wang 2023 Self-Consistency、Yao 2023 ToT、Chen 2023 Program-of-Thought / Gao 2023 PAL、Feder / Zečević / Willig 等因果-LLM 论文。

### W10 🟡 presentation 问题

- `\draftmarkerstrue`（L29）还开着 → 投稿前翻成 `false`
- `checklist.tex` 全是 `\answerTODO{}` → 会 desk-reject
- 没固定 seed（metadata 无记录，L153 有 `\hltodo`）
- 没有 bootstrap CI / McNemar p 值（L153 `\expneeded`）
- Appendix B、D 是占位
- `\begin{ack}` 块空着（匿名期正常，double-check）

---

## 3. 待执行实验清单（按优先级）

### P0 — 投稿前必做

#### P0-1: 真正的 instruction-matched baseline（修 W1）

让 baseline 用 `SYSTEM_STRUCTURED_V2` 原样跑单轮。需要新增一个 method 或在代码里临时切换 prompt。最小改动：

在 `src/pipeline.py` 的 `_run_baseline_enhanced` 里把 `SYSTEM_BASELINE_ENHANCED` 换成 `SYSTEM_STRUCTURED_V2` 跑一次，存成 `baseline-struct-prompt-full`。

```bash
# 服务器命令（假设你加了一个 --baseline-prompt-variant struct 的 flag，
# 或直接改 pipeline.py L503 的常量再跑）
python run.py \
    --backend vllm \
    --model Qwen/Qwen3.5-27B \
    --method baseline_enhanced \
    --tp 2 \
    --name "baseline-struct-prompt-qwen27b-full"
```

预期：如果新 baseline 显著高于 73.01（比如 78+），论文的 Δ 要重新表述；如果还是 ~73，W1 就解决了。

#### P0-2: 全集 probe（修 W3）

```bash
# Qwen3.5-27B，n=1162 全集
python run.py --backend vllm --model Qwen/Qwen3.5-27B \
    --method structured_enhanced --tp 2 \
    --probe-mode no_premise \
    --name "probe-no-premise-full-qwen27b"

python run.py --backend vllm --model Qwen/Qwen3.5-27B \
    --method structured_enhanced --tp 2 \
    --probe-mode scrambled_cpdag \
    --name "probe-scrambled-full-qwen27b"
```

对应 CLI flag 已在 `run.py:157-161` 就绪（`--probe-mode {none,no_premise,scrambled_cpdag}`）。

#### P0-3: 干净的 --PC-prompt 消融（修 W2）

需要新增一个"中性措辞"的 Turn-2 模板，建议在 `src/prompts.py` 加一个 `make_tool_result_v2_neutral(analysis, dot)` 去掉 skeleton/v-structure/Meek 的专有词汇，改成 generic "graph edges/nodes/directions"。然后新增 method 分支 `structured_enhanced_neutral` 同时使用简单 prompt 和中性 Turn-2。

工作量 ~1h 代码 + 2h 跑。

#### P0-4: GPT-5.4-mini Structured 全量（本机已在跑）

```bash
# 已经在本机启动（2026-04-22 06:44:50）
# name: gpt54mini-structured-full-v1
# 预计 Turn 1 + Turn 2 ~90 分钟 wall-clock
# 完成后直接把 F1 填进 Table 1 L182 替换 \expneeded{pending n=1162}
```

#### P0-5: 填 NeurIPS checklist、关 draft markers、跑显著性脚本

```bash
# 1) 关 draft markers
sed -i.bak 's/\\draftmarkerstrue/\\draftmarkersfalse/' \
    /Users/wentao/structured-thinking-neurips2026/neurips_2026.tex

# 2) 填 checklist.tex（手动）

# 3) 显著性检验
python analysis/significance.py  # 若脚本存在，否则现写
```

#### P0-6: 补参考文献（见 W9）

---

### P1 — 强烈改善评分

#### P1-7: 第二个 benchmark（CLadder 优先）

```bash
# 伪命令 —— 需要先写 CLadder dataset loader
python run.py --backend vllm --model Qwen/Qwen3.5-27B \
    --method structured_enhanced --tp 2 \
    --dataset "causal-nlp/cladder" \
    --name "cladder-structured-qwen27b"
```

#### P1-8: Oracle-CPDAG 上限

把 ground-truth CPDAG 喂给 Turn 2，跳过 Turn 1。
需要在 pipeline 里加一个 `--oracle-cpdag` 路径，从数据集取 label 之外的 gt 图。

Corr2Cause 官方不直接给 gt CPDAG，但 premise → PC 算法可重建。可以用 `causallearn` 或 `pcalg` 离线构造 gt CPDAG 存成 JSON，再加载喂给 Turn 2。

#### P1-9: 9B 上的 --PC-prompt 消融（补 Table 3）

```bash
python run.py --backend vllm --model Qwen/Qwen3.5-9B \
    --method structured --tp 1 \
    --name "ablation-simple-prompt-qwen9b"
# 注意 method="structured"（小写）触发简单 prompt 分支（见 pipeline.py:281）
```

#### P1-10: Partial-scramble probes

需要在 `src/pipeline.py:70-85` `_scramble_analysis` 加新模式：`scrambled_vstruct_only`、`scrambled_skeleton_only`、`scrambled_directed_only`。

```bash
python run.py --backend vllm --model Qwen/Qwen3.5-27B \
    --method structured_enhanced --tp 2 \
    --probe-mode scrambled_vstruct_only \
    --name "probe-scrambled-vstruct-qwen27b"
# 其它变体类似
```

#### P1-11: 9B thinking-trace 错误传播研究

手工脚本：读取 `qwen9b-structured-standard` 失败案例的 thinking trace 和 CPDAG 对比 gt，标注 trace 错误是否预测下游 CPDAG 错误。~3h 手工。

#### P1-12: Cost table

```bash
# 从已有 usage.json 拉 token & 时间，不用重跑实验
python -c "
import json, glob
for d in sorted(glob.glob('experiments/*/usage.json')):
    u = json.load(open(d))
    t = u.get('totals', {})
    print(f'{d.split(\"/\")[-2]:55s} prompt={t.get(\"prompt_tokens\",0):>10,} compl={t.get(\"completion_tokens\",0):>10,} total={t.get(\"total_tokens\",0):>10,}')
"
```

#### P1-13: prompt 敏感性

paraphrase 一版 `SYSTEM_STRUCTURED_V2`，在 `src/prompts.py` 新增 `SYSTEM_STRUCTURED_V2_PARAPHRASE`，跑一次。

#### P1-14: 变量重命名 OOD

把 {A..F} 换成 {X1..X6}，在数据集 loader 里 regex-replace 即可。

---

### P2 — 时间允许再做

- 反转图 scramble probe
- Self-consistency (k=5) baseline
- 污染审计：合成新 Corr2Cause 子集
- Table 2 每行加 JSON-parse-failure 列
- 失败语料扩到 100+

---

## 4. Framing 修改（不跑实验，只动笔）

- Abstract：W1 没修前，把 "same PC-algorithm system prompt" 改成 "matched reasoning content, different surface wording"
- 全文搜 `\expneeded{}` / `\advisor{}` / `\hltodo{}`：要么做掉，要么移进 "Future work"
- §Ablations 的 "dominant" → "largest by raw magnitude, but confounded with Turn-2 vocabulary"
- §Probes 开篇即说 "partial evidence" 并引 F1 量子化
- §Contributions 里 "errors are localisable" 在 n=32 过度 claim，降一句或扩语料
- §OOD：领句同时说 "advantage persists" + "method loses more under shift"

---

## 5. 关键 file:line 引用速查

| 主题 | 位置 |
|---|---|
| Baseline prompt | `src/prompts.py:115-118`（`SYSTEM_BASELINE_ENHANCED`） |
| Structured prompt | `src/prompts.py:131-162`（`SYSTEM_STRUCTURED_V2`） |
| Turn-2 模板 | `src/prompts.py:166-187`（`make_tool_result_v2`） |
| Probe 调度 | `src/pipeline.py:60-85, 392-404` |
| Scramble 实现 | `src/pipeline.py:70-85`（`_scramble_analysis`） |
| API retry | `src/pipeline_api.py:190-202`（`_chat_once`） |
| API checkpoint | `src/pipeline_api.py:441-443, 491-493`（`target.exists(): return`） |
| API strict tool_choice | `src/pipeline_api.py:458`（`tool_choice={"type":"function",...}`） |
| CLI probe flag | `run.py:157-161`（`--probe-mode`） |
| 评价指标 | `src/evaluate.py:26-66`（`extract_answer`） |

---

## 6. 服务器执行优先级建议

1. **等本机 GPT-5.4-mini 全量跑完**（`gpt54mini-structured-full-v1`）并 `git pull` 把 evaluation.json 拿到
2. **立刻开 P0-1**（instruction-matched baseline）—— 修最严重的 framing 错误
3. **并行开 P0-2 × 2**（no_premise + scrambled 全集 probe）—— 只需 CLI flag，不用改代码
4. **P0-3（干净 --PC-prompt 消融）** 需要少量代码改动，优先级 4
5. P0-5 / P0-6（文档与文献）这些不用服务器，本机做
6. 余下按 P1 顺序排队
