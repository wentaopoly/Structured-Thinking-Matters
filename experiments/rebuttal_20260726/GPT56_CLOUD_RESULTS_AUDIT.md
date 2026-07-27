# GPT-5.6 云端 matched 与跨任务实验：结果审计与 rebuttal 证据边界

更新时间：2026-07-27（Europe/Paris）

本文件整理数据与证据边界，不是 rebuttal 定稿措辞。

## 1. 来源与完整性

- 云端分支：`rebuttal/gpt56-matched-v1`
- 结果提交：`c0260588d70818ad6c37e4cae34be19406462d23`
- 冻结实验包提交：`f337be020f92202b6be03da80eff7b0a458ed924`
- 发布 tag：`gpt56-matched-results-20260726-f337be0`
- 数据集：Corr2Cause full ID，`n=1,162`
- 数据 SHA-256：
  `c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be`
- 两个模型都包含 `1,162/1,162` 个完整 matched baseline/structured pair，
  `validation_errors=[]`，返回的模型 ID 分别严格为
  `gpt-5.6-terra` 与 `gpt-5.6-luna`。
- 本地同步后，`SHA256SUMS` 的 23 个文件全部通过；13 个单元测试全部通过。
- GitHub release asset 哈希与发布清单一致；Terra/Luna 的完整 raw archive 均被
  独立重新运行 validator，重算 metrics 与发布 JSON 字节一致。
- 两个 run 都严格覆盖 1,162 个冻结 ID、2,324 个完整 arm，顺序平衡为
  `581 BS / 581 SB`；raw-request 重建未发现 prompt/config mismatch。
- API 请求没有可控 inference `seed`；`20260726` 只是 bootstrap seed。

两条 arm 使用同一个模型、同一个 endpoint snapshot、相同 reasoning effort
与 token 上限。baseline 是 two-turn free-prose control；structured 是 two-turn
CPDAG schema externalization，并在 Turn 1 name-force `CausalAnalysis` tool。

## 2. 核心结果

| 模型 | 方法 | Accuracy | Weighted F1 | YES Precision | YES Recall | YES F1 | 预测 YES 数 |
|---|---|---:|---:|---:|---:|---:|---:|
| GPT-5.6 Terra | baseline | 95.96% | 95.88% | 90.30% | 82.78% | 86.38% | 165 |
| GPT-5.6 Terra | structured | 96.56% | 96.59% | 87.23% | 91.11% | 89.13% | 188 |
| GPT-5.6 Luna | baseline | 85.28% | 79.49% | 84.62% | 6.11% | 11.40% | 13 |
| GPT-5.6 Luna | structured | 97.07% | 97.07% | 91.01% | 90.00% | 90.50% | 178 |

配对推断：

| 模型 | Structured − baseline | Paired bootstrap 95% CI | Exact McNemar p | 错误数变化 | 相对错误下降 |
|---|---:|---:|---:|---:|---:|
| GPT-5.6 Terra | +0.60 pp | [-0.34, +1.55] pp | 0.2649 | 47 → 40 | 14.9% |
| GPT-5.6 Luna | +11.79 pp | [+9.55, +13.77] pp | 2.27e-28 | 171 → 34 | 80.1% |

正确解读是“跨两个当前 GPT-5.6 模型均为正向，但效应大小明显依赖模型”：

- Terra 是小幅正向，置信区间跨 0，不能声称显著。
- Luna 是大幅、配对显著的正向结果。
- 不能只挑 Luna，也不能写成“所有模型上都显著”；预声明主结果 Terra 与独立
  replication Luna 应一起报告。

## 3. 对审稿问题的帮助程度

### DnNq：是否只是更激进地预测 YES？

证据总体有利，但必须诚实区分两个模型。

- Terra 的确更常预测 YES（165 → 188）。YES recall 提高 8.33 pp，
  precision 下降 3.07 pp，但 YES F1 仍提高 2.75 pp，总错误减少 7 个。
  这说明 Terra 的小幅增益主要来自 recall，同时伴随 precision trade-off；
  不能否认“更积极预测 YES”这一部分机制。
- Luna 也更常预测 YES（13 → 178），但 precision 同时从 84.62% 提高到
  91.01%，recall 从 6.11% 提高到 90.00%，总错误减少 137 个。因此 Luna
  结果不能解释为无区分地增加 YES；它修复了 baseline 极强的 NO 偏置。

结论：这组数据直接提供了审稿人要求的 YES precision/recall/confusion，并表明
收益不是单纯以 precision 崩塌换 recall；但 Terra 存在可量化的 precision
trade-off，应主动披露。

### hv9V：GPT 是否依赖 tool-choice flag 才不会 reasoning collapse？

现在有两层同模型 Terra 证据。第一层是独立、counterbalanced 50-example
compliance probe：

- `auto`：50/50 成功且 schema-compliant；
- `forced-name`：50/50 成功且 schema-compliant；
- 顺序：25 个 `auto_forced`，25 个 `forced_auto`；
- transport error：0。

第二层是云端提交
`6b3a5eb98314793ebb292920f7e28e083beca9a3` 新增的全量最终准确率对照：

| 条件 | n | Accuracy | Turn-2 parse coverage | YES Precision | YES Recall | YES F1 |
|---|---:|---:|---:|---:|---:|---:|
| Auto | 1,162 | 90.79% | 94.49% | 85.64% | 86.11% | 85.87% |
| Forced name | 1,162 | 91.05% | 94.49% | 87.72% | 83.33% | 85.47% |

Auto 减 Forced 为 -0.258 pp，paired bootstrap 95% CI
[-2.324,+1.721] pp，exact McNemar p=0.867。两个 arm 的最终 parse coverage
也完全相同（各 1,098/1,162）。因此在当前 Terra、同 prompt/schema/Turn 2
的完整 Corr2Cause paired run 上，没有检测到 forced-name 带来的最终准确率
优势；这比 50 条 compliance probe 更直接回应 inference-setting 关切。

但预声明的严格 +/-0.5 pp equivalence gate 未通过，因为置信区间比该 margin
宽。稳妥结论应是“point difference small and not statistically detectable”，
而不是“两个设置已被证明等价”。

证据边界：

- 50 条 probe 只测 Turn-1 compliance；1,162 条实验才测最终任务准确率；
- 全量实验测试的是当前 Terra 内部的 name-forcing flag，不是
  constrained-versus-unconstrained decoding，也不是 GPT/Gemma 的跨模型因果比较；
- 全量实验有 5 个 unknown logical requests（Auto 3、Forced 2）；最不利
  transport sensitivity interval 仍为 [-2.410,+1.979] pp；
- 原冻结 analyzer 在报告阶段遇到 separating-set key representation bug。
  云端发布的是对同一不可变 raw run 的 `POST-HOC CORRECTED ANALYSIS`，没有新增
  API 请求、没有改变 primary accuracy 定义。其 `RESULTS.md` 已在本机逐字复现；
  `statistics.json` 仅三个绝对输入路径不同，去除这些机器路径后 canonical
  content hash 完全一致；
- 它不是 GPT/Gemma 的跨模型因果比较；
- 它不能回溯证明已下线 GPT-5.4-mini 的历史行为。

因此该关切现在被“较强且直接地缓解”，但不能声称历史 GPT-5.4-mini 的
setting confound 被回溯消除，也不能声称严格统计等价。

证据路径：

- `gpt_toolchoice_full_cloud_package/`
- `gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/`
- `GPT_TOOLCHOICE_FULL_IMPORT_AUDIT_20260727.md`

### Exhf / DnNq：跨模型

- 两个当前闭源 GPT-5.6 模型都出现正向差值，补强了“效果不只存在于 Qwen”
  的跨模型证据。
- Terra 与 Luna 效应差异很大，反而要求我们把主张限定为“structured
  externalization can help”，而不是“稳定带来同等幅度提升”。
- 仅靠上述 Corr2Cause 实验不能解决 interventions、SCM、真实世界 causal
  claims 或其他 structured deduction benchmark 的任务外泛化问题；StepGame
  follow-up 的独立结论见第 6 节。

### 这组 GPT 数据不能解决的关切

- seed 42 为什么特殊、三 seed 方差与显著性；
- gold CPDAG 下 Turn 1 构造错误和 Turn 2 查询错误的分解；
- schema 是否真正保证 CPDAG / acyclicity；
- validity-preserving scramble 的 CPDAG 有效性 confound；
- larger-graph、Paraphrase-OOD 的多 seed 完整复现。

这些问题不能由 GPT matched 数据本身回答，但已有独立 Qwen 证据：

- full matched 三 seed 已 24/24 完成并验证，三次 accuracy gain 方向均为正，同时保留只有三个 seed、seed-level CI 较宽的限制；
- gold-CPDAG seed 42/62 的 n=128 replications 已完成并验证，seed 52 A100/H100 race 仍在运行；
- exhaustive CPDAG validator、full-1,162 query-level decomposition 与 n=192 validity-preserving probe 已完成；graph-only/no-premise race 是仍在运行的增强实验。

larger-graph 与 Paraphrase-OOD 的完整多 seed replication 仍未由这组证据补齐。

## 4. Luna 运行修复说明

Luna 的一次成功响应以 `**Answer: Yes**` 结尾，旧本地 parser 只接受未加粗
marker。修复仅对已保存响应做对称的 `**Answer: Yes**` / `**Answer: No**`
解析扩展，没有修改 prompt 或 API 请求语义。恢复时记录了 16 个
`request_interrupted_unknown_outcome` 并各消耗一次 retry slot；最终仍有
`1,162/1,162` 完整、协议有效 pair，且无 provider transport/rate-limit error。

该修复有完整旧/新代码哈希、checkpoint 哈希、边界记录和失败 partial archive。
报告 Luna 时宜把它作为经过审计的 runtime-only repair 披露，而不是隐藏。

还有一个应保留在内部证据说明中的 provenance caveat：最初执行的 v6 runner
hash 为 `5b932bc6…`，其独立源文件没有作为 release file 单独发布；最终 v8
runner 以 `24f54714…` 发布。完整 raw checkpoints 仍足以重建并核对实际
prompt、schema 和 request 参数，未发现语义漂移，但这不等于 v6 源码发布链
完美。Terra 全程 concurrency 16；Luna 从 16 恢复为 64，因此不能把两模型间
绝对性能差异当作完全受控的模型对比。

## 5. 本地证据路径

- `gpt_matched_cloud_package/published_results/SUMMARY.md`
- `gpt_matched_cloud_package/published_results/terra_full_metrics.json`
- `gpt_matched_cloud_package/published_results/luna_full_metrics.json`
- `gpt_matched_cloud_package/published_results/terra_toolchoice_probe_report.json`
- `gpt_matched_cloud_package/published_results/luna_runtime_repair_v8_c64.json`
- `gpt_matched_cloud_package/published_results/RELEASE_ASSET_SHA256SUMS.txt`

## 6. StepGame 跨任务 follow-up

云端分支随后增加了冻结的 StepGame spatial-relation deduction 实验。它使用
官方 corrected-noise 数据，冻结 360 个样本：
`k={4,6,8,10}` × 9 个 relation labels × 每 cell 10；Terra 与 Luna 使用
相同 IDs。Turn 1 query-blind、Turn 2 story-free，六个 arms 的 protocol
failure 都保留在每个 cell 固定 `n=360` 分母中。

预声明 primary 是 `StructuredLLM - Prose2`。这是最直接的 matched control：
两者都是两轮流程，区别是 Turn 1 的自由 prose 与 typed spatial graph。

| Model | Prose2 | StructuredLLM | Delta | 97.5% paired bootstrap CI | Exact McNemar p |
|---|---:|---:|---:|---:|---:|
| GPT-5.6 Terra | 70.56% | 83.06% | **+12.50 pp** | **[+6.94,+18.06] pp** | **1.90e-6** |
| GPT-5.6 Luna | 19.44% | 71.39% | **+51.94 pp** | **[+45.28,+58.33] pp** | **3.27e-46** |

两个模型均通过预声明门槛。收益主要来自 reliable materialization/coverage：
Terra 从 73.61% 提高到 89.17%，Luna 从 19.44% 提高到 72.50%；已经成功
materialize 后的 conditional accuracy 没有相应改善证据。

Direct1 对 Terra/Luna 分别为 99.72/99.44%，高于 StructuredLLM 的
83.06/71.39%。因此该实验支持的是：

> task-specific latent-object externalization 可从 CPDAG deduction 迁移到
> 另一类 spatial relational structured deduction。

它不支持 Structured 优于 Direct，也不建立 intervention、SCM 或
counterfactual transfer。StepGame 是在看到并保留 CLUTRR 阴性结果之后选择，
但在第一次 full StepGame campaign request 之前冻结；应把它写成有明确边界的
前瞻性 follow-up，而不是独立预注册 replication。

本地独立复核：

- 4,320/4,320 唯一 `(item, model, arm)` records；
- 360 个 frozen IDs、四个 hop strata、九个 label strata 精确覆盖；
- GoldSolver dev 36/36、test 360/360；
- 7,727/7,727 package files 通过 SHA-256；
- 79/79 tests 通过；
- 从 `results.json` 重跑 20,000 次 bootstrap 后，
  `statistics.json` byte-identical；
- 3,797 对 request/response audits、0 invalid response envelopes；
- qualification 256/256、freeze/source/protocol/run identity hashes 全部通过；
- 未发现 API credential；429 attempts 与一次复用相同 idempotency key 的
  unknown-transport recovery 均保留。

证据路径：

- `gpt_stepgame_cloud_package/FROZEN_PLAN.md`
- `gpt_stepgame_cloud_package/PRELIVE_AMENDMENT.md`
- `gpt_stepgame_cloud_package/results/full_llm-proxy.ftai.chat__20260726T171227Z__stepgame-cross-task-v2__base-8840f60/RESULTS.md`
- `gpt_stepgame_cloud_package/results/full_llm-proxy.ftai.chat__20260726T171227Z__stepgame-cross-task-v2__base-8840f60/results.json`
- `gpt_stepgame_cloud_package/results/full_llm-proxy.ftai.chat__20260726T171227Z__stepgame-cross-task-v2__base-8840f60/statistics.json`

## 7. 总体判断

对 rebuttal **总体有利，但属于“混合且需要限定”的证据**：

- 强有利：Luna 的显著提升；YES 类指标；同模型 full-1,162
  auto/forced final-accuracy control；
  两个当前 GPT 模型在 Corr2Cause 都为正向差值；StepGame 上相对两轮 prose
  control 的预声明 primary 在两个模型上均显著为正。
- 温和有利：Terra 错误数从 47 降到 40、YES F1 提高，但 accuracy 差异不显著。
- 风险：效应强烈依赖模型；Terra 有 precision trade-off；GPT-5.4-mini
  已下线；auto/forced 未通过严格 +/-0.5 pp equivalence gate，且全量报告是
  post-hoc corrected analysis；StepGame 不优于 near-ceiling Direct，CLUTRR
  显著为负，且仍没有 intervention / SCM / counterfactual transfer 证据。
