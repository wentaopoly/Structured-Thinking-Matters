# NIPS Rebuttal 实验与证据包

初始生成：2026-07-26；最近更新：2026-07-27 07:11（Europe/Paris）

用途：集中保存可以用于 rebuttal 的数字、证据等级、解释边界和原始产物。本文档不是 rebuttal 定稿，不替作者决定措辞。

## 1. 先看结论

| 审稿关切 | 当前状态 | 最有用的证据 |
|---|---|---|
| scramble 可能生成无效 CPDAG，因此存在 validity confound | **已直接解决（A）** | 新的 192 组 validity-preserving graph-only probe；所有原图、反事实图和序列化控制均经 oracle 验证 |
| Turn 1 构图错误与 Turn 2 读图错误没有拆开 | **已直接解决（A/C）** | matched gold-CPDAG n=64 与新完成的 seed-42 / seed-62 n=128 replications；另有 full-1162 query-level symbolic decomposition：980 个 exact-valid generated graph 上，Turn-2 与 graph truth 一致 966 次，solver sensitivity 下纯 readout error 12 次 |
| YES 类别 precision / recall 未报告，提升可能只是多预测 YES | **数字已解决（B）** | 主结果 precision 81.51%→88.37%，recall 66.11%→84.44%；两者同时改善 |
| seed 42 是否特殊；三 seed 波动较大 | **已用新的 A 级 full matched 三-seed campaign 正面量化** | 24/24 shard 严格有效；accuracy gain 在 seed 42/52/62 均为正：+3.53/+0.86/+2.41 pp。seed 42 是最大增益而不是不同定性 regime |
| headline gain 是否超过随机 seed 方差 | **方向稳健，但 n=3 的 across-seed uncertainty 仍宽** | 三-seed mean accuracy gain +2.27 pp，sample SD 1.34 pp；df=2 t interval [-1.06,+5.59] pp、p=0.099。YES recall gain +14.81 pp，interval [+1.77,+27.86] pp |
| schema 未强制 acyclicity，却称为 CPDAG | **已量化，但方法限制仍存在（A/C）** | 冻结 n=64 中 53/64 通过 exhaustive extension / essential-graph 检查；保存完整 Turn-1 的 legacy runs 为 928/1162 和 980/1162；schema 本身仍不保证完整 CPDAG validity |
| Gemma 与 GPT 使用不同 inference setting，比较不公平 | **部分解决（A）** | 新的 GPT-5.6 Terra/Luna full matched 内部对照；Terra auto/forced tool-call compliance 均为 50/50。仍未 matched rerun Gemma，不能作公平 GPT/Gemma 绝对比较 |
| 只在一个 benchmark 上，外推范围窄 | **已有一项正向跨 structured-task 证据，同时存在阴性边界（A/C）** | 新的冻结 StepGame 实验中，StructuredLLM 相对 Prose2 在 Terra/Luna 分别提高 12.50/51.94 pp，两个预声明检验均通过；CLUTRR 仍显著为负，且 StepGame Structured 低于近 ceiling Direct，故不能声称普遍迁移 |
| 实验动机不够强 | **可由新证据加强（A）** | graph-only probe 显示答案会随有效图语义改变，而不是只受格式影响；gold 分解定位了 Turn-1 coverage 瓶颈 |
| OOD、larger graph、cross-model 等仍有单 seed | **未完全解决（A/C）** | 新增两个 GPT-5.6 full matched model replication，但它们不是 seed replication；OOD/larger graph 仍未全部达到多 seed |

证据等级：

- **A**：本次新跑的冻结、完整、逐样本可审计实验。
- **B**：论文已有的完整结果，当前原始预测可复算；但旧产物没有本次实验级别的不可变 provenance。
- **C**：描述性或历史产物；存在缺少 ID、模型 revision、数据 hash 等限制。
- **D**：阻塞、协议偏离或明确不可用；不能作为结果。

## 2. 新实验 A：有效 CPDAG 反事实 graph-only probe

### 2.1 设计

固定原始 premise、hypothesis、Turn-2 prompt、模型和解码参数，只改变 materialized graph：

1. `original`：原始 oracle CPDAG；
2. `counterfactual`：另一个 oracle 验证有效、变量数相同、且使当前 query 真值翻转的 CPDAG；
3. `permutation_control`：与原图语义相同，只打乱 JSON 中边和字段内容的序列顺序。

这使得反事实与原图之间的差异是图语义，而 permutation control 测量纯序列化敏感性。每一个候选图都经过 skeleton、orientation、directed-extension 和 query-truth 的独立重算。运行配置记录模型为 Qwen3.5-27B，seed 42，temperature 0.6，TP=2，2×RTX 6000 Ada。

provenance 边界：`run_config.json` 未记录精确 model revision；frozen manifest 记录的运行时脚本 hash 为 `25e55a…`，当前工作区同名脚本已发生变化，且没有保存与该 hash 完全匹配的代码快照。因此 A 级指的是冻结输入、逐例输出与运行配置均可审计，不表示完整环境可从当前仓库 bit-for-bit 重建。

manifest 顶层的 `n_eligible=192` 实际表示冻结 pilot 的 selected tier。可核对的 bookkeeping 为：1162 个源样本中 384 个 transform-eligible，排除 24 个已完成 smoke ID 后剩 360 个，冻结选择 192 个，另有 168 个 eligible 但未选中；冻结文件本身未被修改。

冻结样本为 192 个原始 query，组成 576 个任务。192/192 triplets 完整，576/576 输出存在，三个 arm 都是 0 parse failure。

### 2.2 主要 paired 结果

| 指标 | 数量 | 比率 |
|---|---:|---:|
| 语义反事实后答案发生变化 | 56/192 | **29.17%** |
| 变化方向与反事实真值一致 | 54/192 | **28.13%** |
| 仅序列顺序变化时答案发生变化 | 6/192 | **3.13%** |
| target-consistent flip 减 control flip | 48/192 | **25.00 pp** |

主要证据应使用 paired flip，而不是比较反事实 arm 与原图 arm 的 accuracy。原因是反事实 arm 刻意把 graph truth 翻转；其低 accuracy 表明模型仍有相当比例固守原输入语义，不意味着反事实图无效。

在冻结输出完成后做的事后 paired sensitivity analysis（没有新模型调用）
进一步给出：

| Paired endpoint vs serialization control | Target-only / control-only | Difference | Triplet-bootstrap 95% CI | Exact McNemar p |
|---|---:|---:|---:|---:|
| 任意 answer flip | 53 / 3 | **+26.04 pp** | **[+19.27,+32.81] pp** | 8.14e-13 |
| target-consistent flip | 53 / 5 | **+25.00 pp** | **[+18.23,+32.29] pp** | 3.50e-11 |

20,000 次 bootstrap 以完整 triplet 为重采样单位，固定 seed
`20260726`。任意 answer flip 是与 control-flip 定义更对称的主要行为敏感性
比较；target-consistent endpoint 还要求反事实方向与 oracle truth 一致，因此
其检验只作为方向性支持。56 个 answer flips 中，NO→YES 为 31 个（其中 30
个 target-consistent），YES→NO 为 25 个（其中 24 个
target-consistent）；只有 2/56 的变化方向不符合反事实真值。

### 2.3 每个 arm 的描述性结果

| Arm | Accuracy | Macro-F1 | YES P | YES R | YES F1 | Confusion (TN/FP/FN/TP) |
|---|---:|---:|---:|---:|---:|---:|
| Original | 95.83% | 95.73% | 98.72% | 91.67% | 95.06% | 107 / 1 / 7 / 77 |
| Valid counterfactual | 31.25% | 31.25% | 35.71% | 27.78% | 31.25% | 30 / 54 / 78 / 30 |
| Serialization control | 94.79% | 94.66% | 97.44% | 90.48% | 93.83% | 106 / 2 / 8 / 76 |

### 2.4 能支持与不能支持的结论

可以支持：

- 新 probe 不再具有 reviewer 指出的 invalid-scramble confound。
- Turn 2 对 materialized graph 的语义内容呈现较大的描述性敏感性，且远高于对序列化顺序的敏感性。
- structured intermediate 不是一个完全被模型忽略的格式装饰。

不能支持：

- 不能声称模型总能正确遵循反事实图；target-consistent flip 只有 28.13%。
- 当前 n=192 是冻结描述性 pilot；上述检验和 CI 是完成后的事后敏感性
  分析，不是预注册确认性推断，也不表示跨 seed、模型或 benchmark 的不确定性。
- 原始 premise 在三个 arm 中保持不变，合法 counterfactual CPDAG 可能与
  premise 不相容；paired 统计加强了与序列化控制的差异，但没有消除这一冲突。
- post-hoc 分层只能帮助找模式，不能作确认性推断。5-variable 的 target-consistent flip 为 23.71%，control 2.06%；6-variable 为 32.63%，control 4.21%。

原始证据：

- [`frozen_manifest.json`](../rebuttal_20260724/graph_only_validity_probe/pilot_192_frozen/frozen_manifest.json)
- [`run_config.json`](../rebuttal_20260724/graph_only_validity_probe/pilot_192_frozen/run_config.json)
- [`outcomes.json`](../rebuttal_20260724/graph_only_validity_probe/pilot_192_frozen/outcomes.json)
- [`summary.json`](../rebuttal_20260724/graph_only_validity_probe/pilot_192_frozen/summary.json)
- [`postrun_validation.json`](../rebuttal_20260724/graph_only_validity_probe/pilot_192_frozen/postrun_validation.json)
- [`stratified_summary_descriptive.json`](../rebuttal_20260724/graph_only_validity_probe/pilot_192_frozen/stratified_summary_descriptive.json)
- [`posthoc_paired_inference.json`](../rebuttal_20260724/graph_only_validity_probe/pilot_192_frozen/posthoc_paired_inference.json)
- [`manifest bookkeeping audit`](graph_only_manifest_bookkeeping_audit.json)

## 3. 新实验 B：gold CPDAG 拆分 Turn 1 与 Turn 2

### 3.1 设计

在冻结、分层选择的同一组 64 个 query 上，先保存 Qwen3.5-27B 生成的 Turn-1 graph，再用同一个模型实例和相同 Turn-2 解码设置运行两个 arm：

- `predicted_graph`：给 Turn 2 模型生成的图；
- `gold_graph`：给 Turn 2 独立 reference solver 生成的 oracle 图。

两个 arm 的问题、模型、seed、temperature、token budget 和消息结构相同，只有 materialized graph 不同。模型 revision 固定为 `fc05daec18b0a78c049392ed2e771dde82bdf654`；seed 42，temperature 0.6，TP=2。

64 个 gold arm 全部解析；61 个可 materialize 的 predicted graph 全部得到可解析 Turn-2 答案；3 个真实 Turn-1 parse/schema failure 按 fail-closed 计入 predicted arm。

### 3.2 主结果：coverage 与普通分类指标分开报告

三个 predicted graph 缺失样本 `idx={2,36,895}` 的官方标签均为 NO，gold arm 也均正确回答 NO。原始 runner 为计算 all-record fail-closed metric，把任何 `null` 都视为错误；在 NO 样本上这会被写进 FP，尽管模型实际上没有输出 YES。因此原始 summary 中 predicted arm 的 YES precision 86.36%、YES F1 88.37% 和 Macro-F1 91.24% 是一种 synthetic fail-as-error penalty，不能当作普通分类混淆矩阵使用。

首先报告 coverage 和 all-record accuracy：

| Arm | Graph / answer coverage | Accuracy on all 64 | Accuracy where predicted graph exists |
|---|---:|---:|---:|
| Predicted graph | 61/64 = 95.31% | 59/64 = **92.19%** | 59/61 = **96.72%** |
| Gold graph | 64/64 = 100% | 62/64 = **96.88%** | — |

然后在两个 arm 都有 Turn-2 prompt 的 61 个 paired 样本上计算普通 class metrics：

| Arm on paired 61 | Accuracy | Macro-F1 | YES P | YES R | YES F1 | Confusion (TN/FP/FN/TP) |
|---|---:|---:|---:|---:|---:|---:|
| Predicted graph | 96.72% | 96.28% | 100.00% | 90.48% | 95.00% | 40 / 0 / 2 / 19 |
| Gold graph | 96.72% | 96.28% | 100.00% | 90.48% | 95.00% | 40 / 0 / 2 / 19 |

关键分解：61/61 paired Turn-2 答案逐项完全相同。按 all-64 fail-closed correctness 记账，gold rescue=3、degrade=0、both-correct=59、both-wrong-or-unparsed=2；这 3 个 rescue 全部是 gold graph 恢复了 Turn-1 缺图样本的 coverage，并不是把一个已有 predicted-graph Turn-2 判断改对。

解释边界：n=64 是描述性分解，不声称统计显著。它表明这批样本中可观测差异来自 Turn-1 graph availability，而在 61 个有图的 paired 样本上没有检测到 Turn-2 对 predicted-vs-gold graph 的答案差异。不能据此声称 gold graph 内容本身改善了 Turn 2。

### 3.3 benchmark-label conflict 敏感性

冻结样本中 `idx=984` 的 benchmark label 为 YES，而 `analysis/label_audit_results.json` 记录独立 solver 对完全重建的 MEC 给出 NO；predicted 和 gold Turn 2 均回答 NO。因此主结果仍按官方标签计算，同时给出排除该单例的敏感性结果。

排除后，在 all-63 口径上 predicted coverage 为 60/63，predicted all-record accuracy 为 59/63 = 93.65%，gold accuracy 为 62/63 = 98.41%。在两个 arm 都有 prompt 的 paired 60 上，答案仍 60/60 完全相同：

| Arm on paired 60 | Accuracy | Macro-F1 | YES P | YES R | YES F1 | Confusion (TN/FP/FN/TP) |
|---|---:|---:|---:|---:|---:|---:|
| Predicted graph | 98.33% | 98.10% | 100.00% | 95.00% | 97.44% | 40 / 0 / 1 / 19 |
| Gold graph | 98.33% | 98.10% | 100.00% | 95.00% | 97.44% | 40 / 0 / 1 / 19 |

all-record transition 仍为 gold 挽救 3、退化 0、两者正确 59、两者错误或未解析 1。这个敏感性分析不能用于改写官方 benchmark 主指标，只用于说明其中一个 paired Turn-2 “错误”与标签审计有关。

### 3.4 Turn-1 graph 质量审计

在相同 64 个冻结样本上：

| Turn-1 层级 | 数量 |
|---|---:|
| 原 pipeline 成功解析并通过原 schema validator | 61/64 |
| 通过增强的 partition / endpoint / v-structure / directed-cycle 检查 | 54/64 |
| 与 gold graph 的规范化语义完全相同 | 48/64 |
| 增强检查通过但不等于 gold | 6/64 |

增强审计发现的 error occurrence：3 个 pipeline parse missing、2 个 edge partition、2 个 duplicated directed edge、2 个同 pair 多 separating sets、1 个 non-adjacent partition、1 个 v-structure orientation、1 个 v-structure skeleton。

重要边界：增强 validator 检查 directed subgraph 无环，但仍没有证明每个 schema-valid 输出满足完整 essential-graph / CPDAG 全局刻画条件。因此数据支持把以下概念分开：

- schema-constrained / schema-valid structured summary；
- 通过局部语义一致性和 directed-cycle 检查的 graph；
- 独立 solver 验证的 gold CPDAG。

它不支持声称“当前 schema 强制生成合法 CPDAG”。若论文不增加完整 validator，最稳妥的数据层面术语是 `CPDAG-style structured summary`，但最终措辞由作者决定。

### 3.5 Exhaustive extension / essential-graph validity

上述增强检查之后，又用独立的 exhaustive validator 对原始 Turn-1 graph
进行了离线审计。该 validator：

1. 枚举每条 undirected edge 的所有方向；
2. 只保留无环且 collider 集合与输出 `v_structures` 一致的 DAG extension；
3. 从全部有效 extension 重建 essential graph；
4. 要求重建后的 directed / undirected edge 与模型输出完全一致。

冻结 n=64 的结果为：

| 口径 | 数量 | 比率 |
|---|---:|---:|
| 原始 Turn-1 graph 可解析 | 61/64 | 95.31% |
| graph-theoretic valid CPDAG（全 64） | 53/64 | **82.81%** |
| graph-theoretic valid CPDAG（有图的 61） | 53/61 | **86.89%** |
| invalid among present | 8/61 | 13.11% |
| gold graph control | 64/64 | 100% |

八个 invalid graph 中，6 个没有任何合法 PDAG extension；另外两个包含
duplicate edge，并且不能重建为自身声称的 essential graph。三个缺图 ID 仍为
`{2,36,895}`。

同一 validator 还审计了两组保存了全部 1,162 个 Turn-1 artifact 的历史运行：

| 保存的 Turn-1 artifact | pipeline/schema-valid | full graph-valid | valid / schema-valid |
|---|---:|---:|---:|
| constrained E5 Turn-1 | 1129/1162 = 97.16% | 928/1162 = **79.86%** | 928/1129 = 82.20% |
| unconstrained L3 Turn-1 | 866/1162 = 74.53% | 731/1162 = **62.91%** | 731/866 = 84.41% |

这提供了 reviewer 所要求的“percentage of valid CPDAGs”，并显示 constrained
generation 明显提高了总体可解析和 graph-valid coverage，但没有把 validity
提高到 100%。边界也必须保留：

- validator 证明的是 graph 本体的 extension / essential-graph validity；
- 它不解析 `non_adjacent` 中的 separating-set 语义，也不证明图与原 premise
  的 CI 信息一致；
- E5 的最终 Turn 2 使用 oracle replacement，因此 79.86% 只用于审计其保存的
  Turn-1 generation，不能与 E5 final-answer accuracy 作直接归因；
- full-1162 E5/L3 是保存完整图的 legacy 产物，缺少本次冻结实验级别的
  immutable revision 和运行 provenance，证据等级低于新 n=64 审计。

### 3.6 n=128 replication：seed 42 / 62 已完成，seed 52 运行中

Nextron seed-42 replication 已完成。最终 tar 仅在远端进程正常退出后才开始
一次性传输；collector 拒绝绝对路径、`..`、links、devices 和重复 tar
成员，并在临时目录中验证 exact frozen 128-ID order、dataset/oracle hash、
model revision、summary bookkeeping 和全部 answer。独立 validator 报告
`outcome_evidence=true`、0 validation error，因此下面数字是 A 级结果。

coverage 与 all-record fail-closed accuracy：

| Arm | Graph / answer coverage | Accuracy on all 128 |
|---|---:|---:|
| Predicted graph | 117/128 = 91.41% | 113/128 = **88.28%** |
| Gold graph | 128/128 = 100% | 123/128 = **96.09%** |

gold 的描述性差值为 +7.81 pp，但普通分类指标必须限制在实际有两个答案的
117 个 paired records：

| Arm on paired 117 | Accuracy | Macro-F1 | YES P | YES R | YES F1 |
|---|---:|---:|---:|---:|---:|
| Predicted graph | 96.58% | 96.05% | 97.22% | 92.11% | 94.59% |
| Gold graph | 96.58% | 96.10% | 94.74% | 94.74% | 94.74% |

117 个 paired answers 中 115 个相同、2 个不同，其中一个 gold rescue、一个
gold degradation。all-128 correctness transition 为：both-correct 112、
both-wrong-or-unparsed 4、gold rescue 11、gold degradation 1。11 个 rescue
中 10 个来自 predicted graph 缺失；唯一 paired rescue 被唯一 paired
degradation 抵消。因此，本批次的净提升来自 Turn-1 coverage，而不是 gold
内容改变已有 Turn-2 判断的净收益。与此同时，gold arm 仍有 5/128 错误，
所以不能声称 Turn 2 graph querying 已解决。

Turn-1 层面，117/128 graph well-formed，97/128 与规范化 gold graph
exact-match，31/128 满足预先定义的 construction-error 条件。冻结集还包含
benchmark idx 984：官方标签 YES、独立 MEC solver 为 NO。主表保留官方标签；
validator 同时保存排除此项的 sensitivity view，不进行静默重标。

seed-52 replication 目前由 UAT A100 与 UAT H100 两个独立 candidate 竞速，
均为 TP=1、eager mode，并冻结相同 n=128 IDs、seed、模型 revision 与解码
协议。A100 的 16-record smoke 已在查看 answer metric 前固定 n=128；H100
使用独立 campaign、submission ID 与 S3 prefix。两者均持续运行且无 fatal。
原先的 H100-only 自动 winner 路径已在两者终态前因不能对称比较原生 Ray
结束时间而停用；当前只保全终态，不判赢家、不停另一 candidate。必须先由一个
共享 selector 对两路完整终态进行同一 validator 验证并比较原生
`end_time`，才能选择首个有效 candidate。在此之前，两者都不是 outcome
evidence，也不会合并其部分计算。

Nextron seed-62 replication 也已完成。原 SSH controller 中断后，未重启或
干预仍在运行的 runner，而是由预先记录的只读 salvage supervisor 等待其自然
结束并收集终态产物。安全解包、四个必需 artifact、exact frozen IDs/hash 及
同一独立 n=128 validator 全部通过，`outcome_evidence=true`；因此它是
**transport-salvage validated**，不是 direct-exit-validated。

seed-62 的 predicted-graph coverage 为 122/128 = 95.31%；all-record
fail-closed accuracy 为 119/128 = 92.97%，gold graph 为
124/128 = 96.88%，描述性差值 +3.91 pp。在 122 个双方都有实际 Turn-2 answer
的样本中，两臂答案 122/122 完全一致，accuracy 同为 119/122 = 97.54%。
其 correctness transition 为 119 both-correct、4 both-wrong-or-unparsed、
5 gold rescue、0 degradation；五个 rescue 全部来自 predicted graph
coverage 缺失。Turn-1 bookkeeping 为 122/128 well-formed、
105/128 normalized exact-gold、23/128 construction errors。该 replication
再次把净收益定位到 Turn-1 graph materialization / coverage，而不是已经
materialize 的图上发生的 Turn-2 净改善；gold arm 仍有 4/128 错误。

执行与验证路径：

- [`live gold run status`](../rebuttal_20260726/gold_cpdag_decomposition/LAUNCH_STATUS.md)
- [`atomic collection state`](../rebuttal_20260726/gold_cpdag_decomposition/collected/live_gold_collection_status.json)
- [`Nextron seed-62 launch contract`](../rebuttal_20260726/gold_cpdag_decomposition/nextron_seed62_tp2_n128.launch.json)
- [`validated Nextron seed-42 artifacts`](../rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42)
- [`seed-42 independent reporting audit`](../rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json)
- [`validated Nextron seed-62 artifacts`](../rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62)
- [`seed-62 independent reporting audit`](../rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json)
- [`read-only collector`](../../scripts/watch_gold_cpdag_runs_20260726.py)
- [`collector tests`](../../tests/test_watch_gold_cpdag_runs_20260726.py)
- [`n=128 offline validator`](../../analysis/validate_gold_cpdag_decomposition_20260726.py)

原始证据：

- [`materialized frozen plan`](gold_decomposition/nextron_tp2_turn2_materialized64/output/turn2_materialized64/frozen_plan.json)
- [`materialized results`](gold_decomposition/nextron_tp2_turn2_materialized64/output/turn2_materialized64/results.json)
- [`raw runner summary（class-metric 口径见上方警告）`](gold_decomposition/nextron_tp2_turn2_materialized64/output/turn2_materialized64/summary.json)
- [`corrected paired-metrics reporting view`](gold_decomposition/nextron_tp2_turn2_materialized64/paired_metrics_corrected.json)
- [`recomputed Turn-1 audit`](gold_decomposition/nextron_tp2_full64/turn1_semantic_audit_recomputed.json)
- [`n=64 full CPDAG validity audit`](cpdag_validity_audit_20260726/n64_full_cpdag_validity.json)
- [`E5 full-1162 CPDAG validity audit`](cpdag_validity_audit_20260726/e5_full1162_cpdag_validity.json)
- [`L3 full-1162 CPDAG validity audit`](cpdag_validity_audit_20260726/l3_full1162_cpdag_validity.json)
- [`reproducible validity audit script`](../../analysis/audit_turn1_full_cpdag_validity_20260726.py)
- [`superseded-source notice`](gold_decomposition/nextron_tp2_full64/audit_status.json)
- [`solver-label audit`](../../analysis/label_audit_results.json)
- [`oracle byte-exact regeneration audit`](oracle_reproducibility_audit.json)

注意：`nextron_tp2_full64/output/full64/summary.json` 的 predicted-arm 指标被早期过严的 separating-set parser 污染，已明确标为 superseded；不要引用其中 42.19% 的 predicted accuracy。最终 Turn-2 指标以上述 materialized repair 为准。

### 3.7 full-1162 query-level symbolic decomposition

利用完整保存于 S3 的 legacy structured seed-62 产物，在不进行任何新模型调用的
情况下，对每个 generated graph 计算：

`z = q(G_pred, hypothesis)`，

即严格枚举该图的全部 consistent DAG extensions 后，当前 hypothesis 是否在
所有 extension 上成立。再把 `z`、模型 Turn-2 answer `yhat`、官方标签 `y`
和独立 premise solver truth `y*` 放入同一个逐样本分解。

输入门槛全部通过：

- dataset、compact predictions 均为 1,162 条，label 和 `num_variables`
  逐行一致；
- S3 prefix 当前包含 1,162 个 Turn-1 graph 和 1,162 个 Turn-2 answer；
- 1,162 个 graph 文件 ID 连续无缺失，每文件 SHA-256 与聚合 manifest hash
  均已保存；
- exhaustive validator 接受 980/1,162 = **84.34%** generated graphs；
  182 个 invalid graph 保留为 Turn-1 validity/coverage failure，不强行赋予
  graph truth；
- 0 solver error、0 graph-query evaluator error，机器可读结果
  `outcome_evidence=true`（仅在下述 C 级描述性范围内）。

在 980 个 exact-valid graph 上：

| 阶段分解 | 官方标签主视图 | 独立 solver sensitivity |
|---|---:|---:|
| graph query 正确：`z=target` | 961/980 = 98.06% | **976/980 = 99.59%** |
| Turn 2 与 generated graph 一致：`yhat=z` | **966/980 = 98.57%** | **966/980 = 98.57%** |
| Turn 2 正确：`yhat=target` | 955/980 = 97.45% | 966/980 = 98.57% |
| graph 与 Turn 2 均正确 | 951/980 = 97.04% | 964/980 = 98.37% |
| 纯 Turn-2/readout error | 10/980 = 1.02% | **12/980 = 1.22%** |
| Turn-1 query-wrong，Turn 2 忠实跟随 | 15/980 = 1.53% | **2/980 = 0.20%** |
| answer 覆盖/绕过错误 graph | 4/980 = 0.41% | 2/980 = 0.20% |

两个视图的差异不能省略：完整 benchmark 有 18 个 official-label /
independent-solver disagreement。13 个在官方标签视图中看似 Turn-1
query-wrong 的样本，在 solver sensitivity 中不再属于该类。因此官方标签仍是
主视图，但不能利用已知 label disagreement 把 Turn-1 错误数夸大。

这项分析与 gold experiment 互补：gold experiment 通过 intervention 比较
predicted/gold graph；本分析则在 full split 上直接测量 Turn 2 是否忠实于
generated graph 对当前 query 所定义的答案。结果支持“在 graph-theoretically
valid 的子集中，Turn 2 通常忠实读图，剩余 readout error 较少”；同时
182/1,162 的 invalid graph 表明 Turn-1 validity/coverage 仍是不可忽略的问题。

证据等级与边界：

- 原 run 完整、最终 S3 `success_final`、逐文件 hash 和离线复算可审计，但没有
  固定 immutable model revision，因此总体仍是 **C 级描述性 legacy evidence**，
  不能替代新的 A 级 gold 或 full-seed campaign；
- exact validity 证明 graph 本体是 essential graph，不证明其与自然语言 premise
  一致，也不验证 `non_adjacent` separating-set token 语义；
- `graph_override_bypass` 是行为记账，不证明模型采用了某个内部机制；
- Corr2Cause query 是 universal binary：若 hypothesis 不能在所有 extension
  上成立则 `z=0`，不是 NA；只有 evaluator exception 才排除。本次为 0 exception。

复算与校验路径：

- [`concise result and limits`](../rebuttal_20260726/symbolic_query_decomposition/README.md)
- [`full row-level decomposition`](../rebuttal_20260726/symbolic_query_decomposition/structured_seed62_full1162.json)
- [`source and S3 lineage`](../rebuttal_20260726/symbolic_query_decomposition/source_provenance.json)
- [`deterministic fail-closed script`](../../analysis/decompose_generated_graph_query_20260726.py)
- [`six-test validation suite`](../../tests/test_decompose_generated_graph_query_20260726.py)

## 4. YES precision / recall 与“只是在多预测 YES”

论文主 Qwen3.5-27B full-ID 历史结果可从当前 1162 个 prediction vectors 逐项复算：

| Method | Accuracy | YES P | YES R | YES F1 | Predicted YES | Confusion (TN/FP/FN/TP) |
|---|---:|---:|---:|---:|---:|---:|
| PC-instruction baseline | 92.43% | 81.51% | 66.11% | 73.01% | 146/1162 = 12.56% | 955 / 27 / 61 / 119 |
| Structured | 95.87% | 88.37% | 84.44% | 86.36% | 172/1162 = 14.80% | 962 / 20 / 28 / 152 |
| Difference | +3.44 pp | **+6.86 pp** | **+18.33 pp** | **+13.36 pp** | +2.24 pp | — |

真实 YES 比例为 180/1162 = 15.49%。Structured 确实预测了更多 YES，但预测比例更接近真实比例，同时 precision 和 recall 都上升。因此增益不能归结为简单降低阈值或只增加 YES 输出。

paired item-level 复算：

- structured-only correct 56，baseline-only correct 16；
- exact McNemar `p=2.40e-6`；
- 10,000 次 paired bootstrap 的 YES-F1 delta 95% percentile interval 为 **[+8.36, +18.47] pp**。

边界：以上检验度量同一个历史 seed 下的 item sampling uncertainty，不是 across-seed model stochasticity。旧主结果 metadata 没有写 seed 字段和逐例 ID；它是论文已有、数值可复算的数据，但证据 provenance 不等同于本次 A 级冻结实验。

原始证据：

- [`baseline results`](../baseline-enhanced-full/results.json)
- [`structured results`](../structured-v2-full/results.json)
- [`paired local statistics`](../../analysis/rebuttal_local_stats.json)

## 5. Seed 波动与 seed 42

### 5.1 full-ID 历史向量

审稿人指出的 baseline 三个 F1 可复算为：

| 被报告 seed | YES P | YES R | YES F1 |
|---|---:|---:|---:|
| 42 | 81.51% | 66.11% | 73.01% |
| 52 | 85.71% | 76.67% | 80.94% |
| 62 | 87.67% | 71.11% | 78.53% |

当前数据不支持 “seed 42 是一个不同的定性 regime”。能观察到的是 seed 42 的 precision 和尤其 recall 更低。三个 baseline 的 F1 差异主要与少数类 YES recall（66.11%–76.67%）相关，而不是多数类 accuracy 的巨大变化。

完整 split 上本地存在可配对的 seed 62 structured vector：

- baseline YES F1 78.53%，structured 86.74%，delta +8.21 pp；
- McNemar structured-only / baseline-only correct = 40 / 18，`p=0.00535`；
- paired bootstrap YES-F1 delta interval 为 [+3.63, +13.00] pp。

但这些 Ray legacy vectors 缺少不可变模型 revision、source state 和显式 example IDs；seed 52 structured full vector缺失。因此：

- 可以把它们作为对论文旧表的数值复核；
- 不能声称本次重新完成了 full-ID 三 seed matched replication；
- 不能用两个 seed 的 item-level significance 代替三 seed 的 model-level uncertainty。

### 5.2 n=6 balanced-200 三 seed 控制实验

这一历史控制使用固定 temperature 0、100 YES + 100 NO 的 n=6 困难子集：

| Seed | Baseline YES F1 | Structured YES F1 | Delta |
|---|---:|---:|---:|
| 42 | 78.57% | 89.47% | +10.90 pp |
| 52 | 80.23% | 89.47% | +9.24 pp |
| 62 | 74.39% | 89.01% | +14.61 pp |
| Mean ± sample SD | 77.73% ± 3.01 | 89.32% ± 0.27 | — |

结构化方法有 9/200 个样本在三个 seed 间变化，baseline 为 44/200。由于 temperature=0，structured seed 42 与 52 的预测向量完全相同；这并不是两个独立随机结果，报告时需披露。

这个实验支持“在受控困难子集上 structured 的 seed 敏感性更低”，但它与 full split 的 temperature 0.6 主设置不同，不能直接替代 reviewer 要求的 full-split 三 seed。

### 5.3 新的完整 matched 三-seed campaign（A 级，已完成）

新 campaign 严格运行 `3 seeds × 2 methods × 4 weighted shards`，共 24 个
authoritative H100 作业。Qwen3.5-27B revision
`fc05daec18b0a78c049392ed2e771dde82bdf654`、完整数据 hash、seed、decoder
与每个 method/seed 的四-shard 映射均冻结。发生资源等待或环境失败时，只在
旧 job 未进入推理或已 terminal 后使用新 ID、新 campaign 和空 S3 prefix
一对一替换；authoritative map 始终只有一个 job 对应一个 logical key。

最终 watcher 状态：

- 24/24 `SUCCEEDED` 且 driver exit code 0；
- 24/24 逐行重建、binary prediction、model/data/runtime 和 final S3 receipt
  校验通过；
- 0 pending、0 unreachable、0 invalid；
- 六个完整 arm 各精确覆盖同一 1,162 个冻结 ID；
- aggregate `outcome_evidence=true`，missing/invalid/validation error 均为空。

逐 seed 完整结果：

| Seed | Baseline Acc | Structured Acc | Acc Δ | Baseline YES F1 | Structured YES F1 | YES-F1 Δ | Structured-only / Baseline-only correct | Exact McNemar p |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 42 | 92.60% | 96.13% | **+3.53 pp** | 74.56% | 87.39% | **+12.84 pp** | 60 / 19 | 4.19e-6 |
| 52 | 94.49% | 95.35% | **+0.86 pp** | 80.95% | 84.92% | **+3.96 pp** | 32 / 22 | 0.2203 |
| 62 | 93.55% | 95.96% | **+2.41 pp** | 76.92% | 87.12% | **+10.20 pp** | 49 / 21 | 0.00109 |

三-seed summary：

| 指标 | Baseline mean ± sample SD | Structured mean ± sample SD | Paired seed-level Δ mean ± sample SD |
|---|---:|---:|---:|
| Accuracy | 93.55% ± 0.95 | 95.81% ± 0.41 | **+2.27 ± 1.34 pp** |
| Macro-F1 | 86.86% ± 1.89 | 92.00% ± 0.80 | **+5.15 ± 2.67 pp** |
| YES precision | 84.38% ± 4.04 | 86.49% ± 1.45 | **+2.11 ± 5.49 pp** |
| YES recall | 71.67% ± 3.38 | 86.48% ± 1.95 | **+14.81 ± 5.25 pp** |
| YES F1 | 77.48% ± 3.23 | 86.48% ± 1.36 | **+9.00 ± 4.56 pp** |

这批结果正面回答了“seed 42 是否仅为偶然好 seed”：三个 accuracy gain 与
三个 YES-F1 gain 全部为正；seed 42 是增益最大的 seed，而 seed 52 是较小但
仍为正的 replication。它也表明 headline 不应只放 seed 42，三-seed mean
应与逐 seed 表同等显著。

必须保留的统计边界：只有三个 inference seeds。把 seed 当独立单位的
Student-t 描述性 interval 很宽：

- accuracy Δ：mean +2.27 pp，sample SD 1.34 pp，95% interval
  **[-1.06,+5.59] pp**，two-sided `p=0.099`；
- YES-F1 Δ：mean +9.00 pp，sample SD 4.56 pp，interval
  **[-2.32,+20.32] pp**，`p=0.076`；
- YES-recall Δ：mean +14.81 pp，sample SD 5.25 pp，interval
  **[+1.77,+27.86] pp**，`p=0.039`。

因此可以说 gain 在三个预声明 seed 上方向一致，不能把 accuracy / YES-F1
写成“seed-level p<0.05”。逐 seed McNemar 检验度量的是固定 seed 下的
item-level paired uncertainty，也不能替代 across-seed uncertainty。

证据：

- [`24-job watcher status`](../rebuttal_20260726/full_seed_matched/collected/live_collection_status.json)
- [`final six-arm aggregate`](../rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json)
- [`final UAT shard summary`](../rebuttal_20260726/full_seed_matched/collected/uat/raysubmit_Q35H100REC62S03V16/summary.json)
- [`full matched execution audit`](../rebuttal_20260726/full_seed_matched/LAUNCH_STATUS.md)
- [`seed provenance audit`](../rebuttal_20260723/seed_robustness/provenance_audit.json)

## 6. Gemma / GPT inference-setting mismatch

已完成两个当前 GPT-5.6 模型的 full matched 内部对照。每个模型的 baseline
与 structured arm 使用相同 endpoint snapshot、reasoning effort、上下文/token
预算和 1,162 个冻结 ID；每个 run 均有 1,162/1,162 valid pairs：

| 模型 | Baseline Acc | Structured Acc | Delta | Paired 95% CI | McNemar p |
|---|---:|---:|---:|---:|---:|
| GPT-5.6 Terra | 95.96% | 96.56% | +0.60 pp | [-0.34,+1.55] pp | 0.2649 |
| GPT-5.6 Luna | 85.28% | 97.07% | +11.79 pp | [+9.55,+13.77] pp | 2.27e-28 |

Terra 的差异为正但不显著；Luna 为大幅显著正向。二者必须同时报告，正确结论是
“效果存在明显模型依赖”，而不是“普遍显著”。YES-class 也已完整报告：Terra
P/R/F1 为 90.30/82.78/86.38% → 87.23/91.11/89.13%；Luna 为
84.62/6.11/11.40% → 91.01/90.00/90.50%。

另有同模型 Terra、50 条 counterbalanced tool-choice probe：

- auto：50/50 成功且 schema-compliant；
- forced-name：50/50 成功且 schema-compliant；
- 顺序 25/25，transport error 0。

这直接缓解“当前 GPT 必须依靠强制 flag 才会调用工具”的 compliance 层面关切，
但 probe 没有 Turn-2 prediction，不能证明 auto/forced 最终准确率相同。更不能
把它当作 GPT/Gemma 因果比较。

仍然存在的边界：

- GPT-5.4-mini 已下线；新结果是当前 GPT-5.6 replication，不是历史模型重跑；
- Gemma 未在相同 Responses/tool protocol 下 rerun，所以跨模型绝对分数仍不公平；
- 没有发送 inference seed，每个模型只有一个 completed run，不能回答 seed
  robustness；
- Luna 有一次对称 bold-answer parser repair，并从 concurrency 16 恢复为 64；
  16 个 interrupted/unknown attempt 被显式记录，最终 raw archives 均独立重验；
- provider snapshot 是 operator attestation，不能由本地代码证明权重不可变。

证据：

- [`GPT-5.6 cloud result audit`](../rebuttal_20260726/GPT56_CLOUD_RESULTS_AUDIT.md)
- [`published result summary`](../rebuttal_20260726/gpt_matched_cloud_package/published_results/SUMMARY.md)
- [`Terra metrics`](../rebuttal_20260726/gpt_matched_cloud_package/published_results/terra_full_metrics.json)
- [`Luna metrics`](../rebuttal_20260726/gpt_matched_cloud_package/published_results/luna_full_metrics.json)
- [`Terra tool-choice probe`](../rebuttal_20260726/gpt_matched_cloud_package/published_results/terra_toolchoice_probe_report.json)

## 7. Scope / generalization 能说到哪里

历史 generated-graph 结果可复算，但产物缺少本次实验级别的模型 revision、显式 ID 和完整 provenance：

| 图族 | n | Baseline YES F1 | Structured YES F1 |
|---|---:|---:|---:|
| generic n=7 | 300 | 28.42% | 91.87% |
| Alarm-derived n=7 | 300 | 15.38% | 88.73% |
| Asia-derived | 168 | 9.30% | 60.00% |

它们可以说明结果不只来自原始测试集的某一固定小图分布，且在 larger / named graph families 上方向一致。但是任务仍是 Corr2Cause-style CPDAG deduction：

- 不能据此声称迁移到 interventions；
- 不能声称迁移到 SCM counterfactuals；
- 不能声称解决真实世界因果 claim；
- 不能把缺少源 CSV 的 refactorization 输出作为新的可验证 OOD 证据。

本地还存在四组 CLADDER 跨任务 legacy pilot。它们不是正向泛化证据：

| CLADDER setting | Baseline accuracy | Structured accuracy | Delta | Baseline-only / structured-only correct | McNemar p |
|---|---:|---:|---:|---:|---:|
| Qwen3.5-27B rung 1, n=300 | 97.00% | 97.00% | 0.00 pp | 1 / 1 | 1.0 |
| Qwen3.5-9B rung 1, n=300 | 96.33% | 92.67% | -3.67 pp | 11 / 0 | 0.00098 |
| Qwen3.5-9B rung 1 anti-commonsense, n=300 | 96.00% | 93.67% | -2.33 pp | 8 / 1 | 0.0391 |
| Qwen3.5-9B rung 2, n=300 | 86.67% | 83.00% | -3.67 pp | 28 / 17 | 0.135 |

这些 pilot 缺显式 sample ID、inference seed 和 immutable revision，不能作为
正式反证或 A 级结果；但数据方向清楚地说明目前不能声称 structured
externalization 已跨 causal task 普遍提升。除非另有预先固定、严格 matched
且正向的新 benchmark，scope concern 应作为未解决 limitation 处理。

### 7.1 新完成的 GPT-5.6 CLUTRR matched experiment

云端已完成一个冻结、逐样本保存的 CLUTRR 跨 structured-task 实验。它使用同一
320 个 frozen items、同一 endpoint snapshot attestation 和相同
`reasoning_effort=high`，同时报告 Terra/Luna 与四个预声明 arm。所有协议失败
保留在 320 的主分母中：

| Model | Direct1 | Prose2 | Structured2 | Gold1 | Structured2 - Prose2 |
|---|---:|---:|---:|---:|---:|
| GPT-5.6 Terra | 69.06% | 70.63% | 17.81% | 34.06% | **-52.81 pp** |
| GPT-5.6 Luna | 68.44% | 55.00% | 22.19% | 34.06% | **-32.81 pp** |

预声明 primary comparison `Structured2 - Prose2` 对两个模型都显著为负：

- Terra paired bootstrap 95% CI **[-58.75, -46.56] pp**，exact McNemar
  `p=6.80e-42`；
- Luna paired bootstrap 95% CI **[-39.38, -26.25] pp**，exact McNemar
  `p=1.91e-19`。

这是直接的跨任务 outcome evidence，但不是有利的泛化结果。它表明当前
task-specific typed explicit-edge graph recipe 不会自动迁移到 CLUTRR，不能
据此正面回应“普遍适用于其他 structured reasoning tasks”。任何报告都必须
同时保留两个模型和全部四个 arm，不能只选择较有利的模型、长度或 noise
subset。

阶段诊断同样是负向边界：

- Gold1 在 Terra/Luna 上都只有 109/320 = **34.06%** accuracy；Terra coverage
  99.38%，Luna coverage 96.88%。409 个 valid-but-wrong gold answers 中有
  281 个回答 `no-relation`，说明 graph-only relation composition 本身是明显
  瓶颈，问题不只来自 Turn 1 extraction；
- 两个 Structured2 arm 合计 136 个 protocol failure：127 个 generated graph
  含有并非 visible fact 或同一 adjacency 上声明 inverse 的 edge，4 个重复
  explicit fact，5 个 Turn-2 answer 不在 closed ontology。独立 strict replay
  确认 127 个 edge rejection 均保留真实语义方向/关系冲突，不是 parser
  false rejection。

设计边界必须一起披露：这个 CLUTRR 协议让 Turn 1 query-blind、Turn 2
story-free，测试的是 intermediate 作为充分状态的更强版本；当前 Corr2Cause
Turn 2 仍能看到 premise。因此它是 recipe 的严格 cross-task stress test，不是
论文现有 pipeline 的逐字段同构重跑。它足以否定“本次实验提供正向
cross-task transfer evidence”，但不能证明任何带原始 story 的 structured
variant 都会失败。

执行完整性通过独立复核：

- 2 models × 4 arms × 320 items = **2,560** 个唯一终态 records；
- 1,856/1,856 package files 通过 SHA-256 manifest；
- 50 个离线 contract tests 通过；
- 从 `records.json` 重新生成 `statistics.json` 达到 byte-exact；
- 首次 full run 中断后，recovery 复用 640 个 durable item-model checkpoints，
  仅以原 idempotency key 重发 4 个经明确授权的 unknown requests。

执行 caveat：256 concurrency qualification 的 p99 为 189.97 秒，超过原定
90 秒 gate；full run 使用显式 user override。该偏离必须保留，不能将其写成
正常通过 qualification gate。

完整原始证据：

- [`CLUTRR result report`](../rebuttal_20260726/gpt_cross_task_cloud_package/RESULTS.md)
- [`full recovery statistics`](../rebuttal_20260726/gpt_cross_task_cloud_package/results/full_v2_recovery_c256_campaign_20260726T141000Z_c026058/statistics.json)
- [`full 2,560 records`](../rebuttal_20260726/gpt_cross_task_cloud_package/results/full_v2_recovery_c256_campaign_20260726T141000Z_c026058/records.json)
- [`run and qualification provenance`](../rebuttal_20260726/gpt_cross_task_cloud_package/results/full_v2_recovery_c256_campaign_20260726T141000Z_c026058/run.json)
- [`package-wide SHA-256 manifest`](../rebuttal_20260726/gpt_cross_task_cloud_package/SHA256SUMS.json)

### 7.2 新完成的 GPT-5.6 StepGame matched experiment

在观察并完整保留 CLUTRR 阴性结果后，云端选择另一类 spatial-relation
structured deduction 任务 StepGame，并在第一次 full campaign request 前冻结
数据、两个模型、六个 arms、primary/secondary estimands、统计门槛、prompt、
parser、solver 和 source hashes。这是一项前瞻性冻结的 follow-up，不是独立
预注册 replication；任务是在已知 CLUTRR 结果后选择的，这一顺序必须披露。

冻结 confirmatory test 含 360 个 corrected-noise StepGame 样本：
`k={4,6,8,10}` × 9 个 relation labels × 每 cell 10 个；Terra/Luna 使用完全
相同的 IDs。Turn 1 query-blind，Turn 2 story-free。所有 protocol failure
保留在每个 model × arm 的固定 360 分母中。

预声明 primary comparison `StructuredLLM - Prose2` 对两个模型均达到正效应、
exact McNemar `p<.025`、20,000 次 paired bootstrap 97.5% CI 下界大于零：

| Model | Prose2 | StructuredLLM | Delta | 97.5% paired bootstrap CI | Exact McNemar p |
|---|---:|---:|---:|---:|---:|
| GPT-5.6 Terra | 70.56% | 83.06% | **+12.50 pp** | **[+6.94,+18.06] pp** | **1.90e-6** |
| GPT-5.6 Luna | 19.44% | 71.39% | **+51.94 pp** | **[+45.28,+58.33] pp** | **3.27e-46** |

因此 `primary.both_models_pass=true`。最稳妥的机制解释是 typed schema 提高
了可靠 materialization/coverage：

| Model | Prose2 coverage | Structured coverage | Prose correct / covered | Structured correct / covered |
|---|---:|---:|---:|---:|
| Terra | 73.61% | 89.17% | 254/265 | 299/321 |
| Luna | 19.44% | 72.50% | 70/70 | 257/261 |

全 arm accuracy 为：

| Model | Direct1 | Prose2 | StructuredLLM | StructuredSolver | GoldGraphLLM | GoldSolver |
|---|---:|---:|---:|---:|---:|---:|
| Terra | 99.72% | 70.56% | 83.06% | 89.44% | 94.17% | 100.00% |
| Luna | 99.44% | 19.44% | 71.39% | 73.06% | 98.06% | 100.00% |

这支持一个有限但正面的跨任务 claim：将定义答案的 task-specific latent object
外化为 typed graph，再由第二轮模型只基于 graph deduction 的 recipe，可从
CPDAG-style causal deduction 迁移到 StepGame spatial-relation deduction。
它不支持 Structured 优于 Direct；预声明 `StructuredSolver - Direct1`
secondary 对两个模型均为负。它也不支持所有收益来自 conditional graph
reasoning，或迁移到 intervention、SCM、counterfactual reasoning。

独立本地审计结果：

- 4,320/4,320 唯一 `(item, model, arm)` records；每个 cell 360；
- 360 个 frozen IDs、四个 hop strata 和九个 label strata 精确覆盖；
- GoldSolver development 36/36、test 360/360；
- 7,727/7,727 package files 通过 SHA-256；
- 79/79 离线 tests 通过；
- 从原始 `results.json` 重新运行 20,000 次 bootstrap 后，
  `statistics.json` byte-identical；
- freeze 的全部 source/code/protocol 绑定、qualification 256/256、
  run-identity hashes 和复制的 qualification artifact 全部重验通过；
- 3,797 对 request/response audits，0 invalid envelopes，未发现 credential
  字段；127 个 429 attempt files 和一次按相同 idempotency key 恢复的
  `unknown_transport` hard stop 均保留。

原始证据：

- [`StepGame frozen plan`](../rebuttal_20260726/gpt_stepgame_cloud_package/FROZEN_PLAN.md)
- [`pre-live amendment`](../rebuttal_20260726/gpt_stepgame_cloud_package/PRELIVE_AMENDMENT.md)
- [`full result report`](../rebuttal_20260726/gpt_stepgame_cloud_package/results/full_llm-proxy.ftai.chat__20260726T171227Z__stepgame-cross-task-v2__base-8840f60/RESULTS.md)
- [`full 4,320 records`](../rebuttal_20260726/gpt_stepgame_cloud_package/results/full_llm-proxy.ftai.chat__20260726T171227Z__stepgame-cross-task-v2__base-8840f60/results.json)
- [`recomputed statistics`](../rebuttal_20260726/gpt_stepgame_cloud_package/results/full_llm-proxy.ftai.chat__20260726T171227Z__stepgame-cross-task-v2__base-8840f60/statistics.json)
- [`7,727-file checksum manifest`](../rebuttal_20260726/gpt_stepgame_cloud_package/results/full_llm-proxy.ftai.chat__20260726T171227Z__stepgame-cross-task-v2__base-8840f60/SHA256SUMS)

### 7.3 冻结但尚未运行的 GPT-5.6 CLADDER protocol

CLUTRR 结果与本地 CLADDER package 是两个不同实验。为在不选择性报告的前提
下进一步测试 causal-task transfer，另已冻结 GPT-5.6
CLADDER 跨任务协议：Luna 与 Terra 都必须完整报告 rung-1 balanced、
rung-1 anti-commonsense、rung-2 balanced 三个 n=300 split，每个 split 的
baseline/structured 使用完全相同的 sample IDs、prompt budget 和 provider
setting；先跑 n=30 smoke，只把它作为执行门槛而不按 outcome 决定是否披露。
在这 12 个预声明 cell 完成前，scope 状态仍是“未解决”，不能把协议本身当作
结果。

机器可读复算、输入 hash 与 provenance 边界：
[`cladder_scope_audit_20260726.json`](cladder_scope_audit_20260726.json)。

对应原始目录：

- `experiments/corr2cause-n7-27b-{baseline,structured}/`
- `experiments/corr2cause-alarm-n7-27b-{baseline,structured}/`
- `experiments/corr2cause-asia-27b-{baseline,structured}/`

## 8. 按 reviewer 逐条映射

### Reviewer hv9V

1. **Gemma 与 GPT inference setting 不一致**
   - 状态：部分解决。
   - 数据：GPT-5.6 Terra/Luna 已完成各自内部 full matched 对照；Terra auto 与 forced Turn-1 compliance 都是 50/50。
   - 可做：报告每个 GPT 模型内部变化并完整披露 decoder；用 probe 回应当前 Terra 的 tool-call compliance。
   - 不可声称：Gemma 与 GPT 已在相同 protocol 下公平绝对比较；auto/forced 最终 accuracy 等价。

2. **headline single seed，而三 seed 平均较弱**
   - 状态：full matched 三 seed campaign 已完成并正面回应；seed-level uncertainty 仍需披露。
   - 数据：24/24 预声明 logical jobs 均独立验证通过；在相同 1,162 IDs 上，seed 42/52/62 的 accuracy gain 分别为 +3.528、+0.861、+2.410 pp，方向三次均为正。
   - 边界：只有三个 seed；across-seed mean 为 +2.266 pp，但 seed-level 95% CI 为 [-1.062,+5.594] pp、`p=0.0994`。item-level paired 显著性不能替代 seed-level uncertainty。

3. **schema 不强制 acyclicity，却称 CPDAG**
   - 状态：完整 graph validity 已量化，方法限制未消失。
   - 数据：64 个 Turn 1 中 61 个原 schema-valid、53 个通过 exhaustive extension / essential-graph validity、48 个过既有 normalized exact-gold 审计；保存完整 Turn-1 的 constrained full split 为 928/1162 graph-valid。
   - 可做：明确 schema-valid 与 semantically valid；将非 oracle-validated 输出称为 CPDAG-style summary。
   - 不可声称：JSON schema 已保证合法 CPDAG。

4. **实验动机需要加强**
   - 状态：可用新实验直接加强。
   - 数据：有效图语义改变产生 29.17% answer flip，而序列控制仅 3.13%；gold n=128 replications 已在 seed 42/62 完成，净收益主要来自 Turn-1 graph-materialization coverage。seed 42 的 117 个 paired answers 中 115 个相同，seed 62 的 122 个 paired answers 全部相同。
   - 含义：结构 externalization 的内容能进入最终决策；在当前 gold replications 中，主要可观测瓶颈是构图 availability，而不是 paired Turn-2 readout。正在运行的 no-premise factorial 用于进一步排除 Turn 2 重读 premise 的解释。

5. **seed 42 有何定性特殊，为何作为 primary**
   - 状态：没有发现定性特殊机制。
   - 数据：full matched 三 seed gain 均为正，seed 42 的 +3.528 pp 最大但并非唯一正向结果；差异主要反映 YES recall 波动。
   - 可做：将 seed 42 说明为预先固定 / 原主实验 seed（若作者记录能确认），并把多 seed 结果放在同等显著位置。
   - 不可声称：存在数据支持的 seed-42 特殊性。

6. **validity-preserving scramble 是否真有效**
   - 状态：已解决。
   - 数据：新的 graph-only probe 只使用 oracle-validated alternate CPDAG，并加入语义相同的 permutation control。

7. **scramble validity confound 未讨论**
   - 状态：已解决新实验，旧 scramble 仍有 confound。
   - 可做：以新结果替换旧 full-scramble 的因果解释；旧结果只作历史诊断。

### Reviewer DnNq

1. **三 seed variance 大，gain 可能在 2σ 内**
   - 状态：已用新的 full matched 三-seed campaign 正面量化，但 n=3 的 seed-level uncertainty 仍宽。
   - 数据：24/24 logical shards 严格有效；accuracy gain 在 seed 42/52/62 分别为 +3.53/+0.86/+2.41 pp，三-seed mean +2.27 pp、sample SD 1.34 pp；YES-F1 gain 分别为 +12.84/+3.96/+10.20 pp。
   - 边界：df=2 的 accuracy 95% t interval 为 [-1.06,+5.59] pp、p=0.099；不能把三个方向均正夸写成 seed-level significance。item-level paired interval 也不能替代 across-seed uncertainty。

2. **只在专门 benchmark 上，不清楚是否迁移**
   - 状态：已有一项正向跨 structured-task 证据，但不能声称普遍迁移。
   - 数据：StepGame 上 Terra/Luna 的 StructuredLLM-Prose2 分别为 +12.50/+51.94 pp，两个预声明检验均通过；CLUTRR 两个模型仍显著为负。
   - 边界：StepGame 在已知 CLUTRR 阴性后选择并冻结；Structured 低于近 ceiling Direct，且不涉及 intervention/SCM。CLUTRR 的 Turn 1 query-blind、Turn 2 story-free，是更强的 intermediate-sufficiency stress test，不能把该阴性结果扩大为“所有 structured variants 都失败”。n=7、Alarm、Asia 仍为同一 formal task；CLADDER legacy pilot 也为持平或负向。

3. **baseline seeds 73.0 / 80.9 / 78.5 为什么波动**
   - 状态：描述性解释。
   - 数据：YES recall 为 66.11% / 76.67% / 71.11%，比 precision 波动更能解释 F1；小众 YES 类对少量样本翻转敏感。
   - 边界：没有机制性证据证明随机采样如何导致具体样本变化。

4. **报告 YES precision / recall，检查是否只是更积极预测 YES**
   - 状态：已解决。
   - 数据：Qwen 主结果 P 和 R 同时增加；GPT Terra 的 recall 提高、precision 有小幅 trade-off、YES F1 仍提高；GPT Luna 的 P/R/F1 均大幅提高。
   - 边界：Terra 确实更常预测 YES，不能否认该机制；但错误数仍从 47 降至 40。Luna precision 同时提高，不能解释为无区分 YES bias。

### Reviewer Exhf

1. **Turn 1 schema-valid 未必语义 valid；Turn 2 也可能读图错误；需要 gold CPDAG**
   - 状态：已直接解决。
   - 数据：n=64 与 n=128 matched gold experiment + Turn-1 三层审计；另有 full-1162 symbolic decomposition。在 980 个 exact-valid generated graph 上，Turn-2/graph agreement 966/980；solver sensitivity 下 graph query correct 976/980、pure readout error 12/980。
   - 边界：full-1162 decomposition 的 source run 没有 immutable model revision，只是 C 级描述性补充；不能替代新的 A 级 gold intervention。

2. **scope 窄，未验证 interventions / SCM / real-world claims**
   - 状态：另一类 structured deduction 已有正向迁移证据；更广的 causal-task limitation 仍成立。
   - 数据：StepGame 上 Terra/Luna 的 StructuredLLM-Prose2 分别为 +12.50/+51.94 pp，两个预声明 primary tests 均通过；CLUTRR 仍显著为负。
   - 边界：这只支持 task-specific latent-object recipe 对 spatial relational deduction 的有限迁移，不支持 intervention、SCM、counterfactual 或 real-world causal claims。

3. **Paraphrase-OOD、larger graph、cross-model 仍 single seed**
   - 状态：未完全解决。
   - 数据：新增两个 GPT-5.6 full matched model replication，但没有 inference seed；不能把它们冒充 seed replication，也不能覆盖 OOD/larger-graph 的多 seed 缺口。

## 9. Initial meta-review 四项关切

| Meta-review 项 | 当前证据状态 | 数据层面边界 |
|---|---|---|
| 1. multi-seed robustness | **A 级 full matched campaign 已完成；方向稳健、seed-level 区间仍宽** | 24/24 valid；accuracy gain seed 42/52/62 = +3.53/+0.86/+2.41 pp，mean +2.27±1.34 pp；df=2 95% t interval [-1.06,+5.59]，故不能过度声称 seed-level significance |
| 2. broader causal / structured tasks | **已有一项正向 structured-task transfer；普遍 causal transfer 未建立** | StepGame StructuredLLM-Prose2：Terra +12.50 pp、Luna +51.94 pp，两个预声明检验均通过；但 CLUTRR 两模型显著为负，StepGame Structured 也低于 Direct ceiling，且未测试 intervention/SCM |
| 3. graph generation vs graph reasoning | **A 级 gold n=128 seed-42 与 seed-62 已完成，另有 C 级 full-1162 query decomposition；seed-52 独立竞速仍在跑** | 两个已完成 n=128 replication 的净 gain 主要来自 Turn-1 coverage；full-1162 的 980 个 valid graph 上 Turn-2/graph agreement 98.57%，solver sensitivity 仅 12 个 pure readout error；legacy source 未 pin revision |
| 4. intermediate validity and validity-preserving perturbation | **scramble confound 已解决；模型生成图有效率已量化** | valid counterfactual 29.17% flip vs 3.13% serialization control；事后 paired answer-flip 差 +26.04 pp、triplet-bootstrap 95% CI [+19.27,+32.81]、McNemar p=8.14e-13；n=64 graph-valid 53/64，legacy constrained full split 928/1162；schema 仍不保证 validity，premise–counterfactual graph 冲突仍需披露 |

这四项现在都有边界明确、逐样本可审计的正面数据。第 1 项的三-seed
directional robustness 已直接完成，但 n=3 的 across-seed interval 仍需诚实
披露。第 2 项只解决了“另一类
structured deduction 是否存在迁移证据”，没有解决更强的 causal/SCM
generality，且必须同时报告 CLUTRR 阴性边界。
本文只记录证据状态，不替作者决定 rebuttal 措辞。

当前仍不可引用为 outcome evidence 的补充实验包括：seed-52 gold-CPDAG
独立分解、valid-counterfactual graph-only no-premise 两个逻辑 shard，以及
seed-62 predicted/gold × with/no-premise 四臂分解。graph-only 的两个 H100
candidates 均已完成各自全部 288 tasks、final durable sync 和 Ray
`SUCCEEDED`/exit zero；shard-1 source A100 也已自然完成同样 288 tasks 并
达到 Ray `SUCCEEDED`/exit zero。冻结 collector 因 Ray-package 与本地 checkout
的绝对路径不可移植而将三个 terminal candidates 全部保持 fail-closed；对三者
的独立精确比较均显示差异仅是两个执行根路径及其依赖的
global-manifest digest，portable model-attestation checks 均无错误。
在一个明确、对四个 candidates 对称、带负向测试且写入证书 hash 的
post-terminal portability amendment 获批前，这三个 candidates 仍不可引用，
也没有 winner。shard-0 A100 fallback 与四臂分解继续运行。实时作业、
checkpoint、证据门和
收集路径统一记录在
[`gold_cpdag_decomposition/LAUNCH_STATUS.md`](../rebuttal_20260726/gold_cpdag_decomposition/LAUNCH_STATUS.md)；
只有终态产物通过对应 fail-closed validator 后，才会加入本文主表。

## 10. 明确不要引用的结果

- `gold_decomposition/nextron_tp2_full64/output/full64/summary.json` 中 predicted-arm 的 42.19% accuracy：早期 parser 过严，已 superseded。
- `late_a100_smoke_protocol_deviation/`：只有 16 条，且在冻结 resource gate 后完成；只能保留审计，不能作 full64 或 outcome-selected tier。
- fresh seed-52 n=10 smoke：全为 NO，不能支持 YES 或 full-split claim。
- refactor-OOD 的数值作为严格 OOD 证据：本地缺源 CSV 和 ID。
- unmatched GPT / Gemma absolute comparison：设置不匹配。
- 只报告 Luna 而隐藏 Terra：属于 model-selection/cherry-picking；两个预声明角色必须一起给出。
- 把新 CLUTRR 实验写成正向 generalization evidence，或隐藏 Prose2/Gold1：
  两个模型的预声明 primary delta 均显著为负；它只能作为范围边界和 limitation。
- 把 StepGame 写成 Structured 优于 Direct，或写成普遍 causal transfer：
  Direct1 为 99.72/99.44%，StructuredLLM 为 83.06/71.39%；StepGame 只支持
  相对 TwoTurn-Prose 的 task-specific latent-object recipe transfer。
- 隐藏 StepGame 是在观察 CLUTRR 阴性之后选择并冻结的 follow-up，或只报告
  StepGame 而不披露 CLUTRR 阴性结果。
- 用 Terra tool-choice compliance probe 声称 auto/forced 最终 accuracy 等价：probe 没有 Turn 2。
- legacy seed variance decomposition 的推断性用法：明确标为 `DESCRIPTIVE_UNATTESTED`。

## 11. 作者开始写 rebuttal 时最值得优先使用的数据

优先级 1：

1. valid counterfactual 29.17% flip vs serialization control 3.13%；事后 paired
   difference +26.04 pp，triplet-bootstrap 95% CI [+19.27,+32.81]、
   McNemar p=8.14e-13，同时明确其非预注册和 premise-conflict 边界；
2. predicted graph coverage 61/64 vs gold 64/64，all-record accuracy 92.19% vs 96.88%；61 个 paired Turn-2 答案完全相同，3 个 rescue 均来自 coverage；
3. full-1162 symbolic decomposition：980 个 exact-valid graph 上 Turn-2/graph agreement 98.57%；solver sensitivity 下 graph query correct 99.59%，pure readout error 1.22%；同时披露其 C 级 legacy provenance；
4. 主结果 YES P 81.51→88.37、R 66.11→84.44，反驳“只多预测 YES”。
5. GPT-5.6 Terra +0.60 pp（不显著）与 Luna +11.79 pp（显著）共同说明正向但模型依赖；配套报告 YES P/R/F1。
6. StepGame StructuredLLM-Prose2：Terra +12.50 pp、97.5% CI
   [+6.94,+18.06]、p=1.90e-6；Luna +51.94 pp、CI
   [+45.28,+58.33]、p=3.27e-46；同时披露 CLUTRR 阴性、Direct ceiling 和
   post-CLUTRR task-selection 顺序。

优先级 2：

7. Terra auto/forced 均 50/50 tool-call compliant，只用于 compliance 层面回应 inference-setting concern；
8. Turn-1 61 schema-valid / 53 exhaustive graph-valid / 48 normalized exact-gold，以及 legacy full runs 928/1162、980/1162 graph-valid，用于量化而不是回避 CPDAG validity；
9. 新 full matched 三 seed 的 accuracy/YES-F1 delta 均为正；同时报告
   accuracy mean +2.27±1.34 pp、df=2 interval [-1.06,+5.59] 和 p=0.099，
   不把方向一致夸写成 seed-level 显著；
10. n=7 / Alarm / Asia 只用于说明同一 formal task 内图族扩展。

必须主动披露：

11. Gemma 未按同一 GPT protocol matched rerun，跨模型绝对比较仍不公平；
12. GPT Terra 效应不显著，Luna 有已审计 parser repair/concurrency resume；
13. StepGame 在 CLUTRR 阴性之后选择，且 Structured 不优于 Direct；scope 仍未
    扩展到 intervention / SCM，CLUTRR 和 CLADDER 阴性结果必须保留；
14. 新的 n=192 与 n=64 均是描述性冻结 pilot；full-1162 symbolic
    decomposition 虽覆盖完整 split，但 source revision 未 pin。seed
    robustness 应引用新的 A 级 24-job aggregate，而不是该 legacy source。

归档机器可读快照：[`final_evidence_index.json`](final_evidence_index.json)
和 [`final_checksums.sha256`](final_checksums.sha256) 仅对应
2026-07-26 22:38 UTC 当时的报告版本。其 `final` 文件名是历史命名，当前内容
已经过期，且其中的 report SHA 不校验本页现版本；不得用它验证其后的 full-seed
完成结果或仍在运行的 gold / graph-only / factorial 作业。待这些作业终态收集后，
统一重建当前索引与校验和。
