# GPT StepGame 跨任务全量实验结果

## 结论

在首次 full campaign 调用前前瞻性冻结的 primary cross-task transfer criterion
通过。`gpt-5.6-terra` 与 `gpt-5.6-luna` 均满足：

1. `StructuredLLM - Prose2` 的 observed accuracy delta 为正；
2. exact McNemar `p < 0.025`；
3. 20,000 次 paired bootstrap 的 97.5% CI 下界大于 0。

这为以下有限主张提供正面证据：

> 将定义答案的 task-specific latent object 外化为 typed graph，再由第二轮模型仅基于
> 该 graph 完成 deduction，这一 recipe 可以从 CPDAG-style causal deduction 迁移到
> StepGame spatial-relation deduction。

该结果不证明 Structured arm 优于近乎 ceiling 的 Direct baseline，也不证明迁移到
SCM、intervention 或 counterfactual reasoning。

## 冻结设计

- 数据：官方 corrected-noise StepGame，DOI `10.5518/1468`。
- Confirmatory test：360 个冻结样本。
- 分层：`k={4,6,8,10}` × 9 个 relation labels × 每 cell 10 个样本。
- 模型：`gpt-5.6-terra`、`gpt-5.6-luna`，使用完全相同的 item IDs。
- Arms：`Direct1`、`Prose2`、`StructuredLLM`、`StructuredSolver`、
  `GoldGraphLLM`、`GoldSolver`。
- 固定分母：每个 model × arm 均为 `n=360`；protocol failure 计为 incorrect。
- Bootstrap：20,000 次，seed `20260726`。
- Endpoint snapshot：
  `llm-proxy.ftai.chat__20260726T171227Z__stepgame-cross-task-v2__base-8840f60`。
- Freeze SHA-256：
  `b295586c410501b89cbadb6605d22d193ec1f2d8959180c501d21c1ee648970d`。
- Qualification SHA-256：
  `a9ad6e9090c9dc58ebd78200853a7f4f650841438c5e35de33b09ca55055a348`。
- Manifest SHA-256：
  `ad585eb77dbeea79449c0147971ba18c98f6bfa6688f0d4d98ba3ac2463610b5`。

## Primary result：StructuredLLM 对 TwoTurn-Prose

| Model | Prose2 accuracy | StructuredLLM accuracy | Delta | 97.5% paired bootstrap CI | Exact McNemar p |
|---|---:|---:|---:|---:|---:|
| `gpt-5.6-terra` | 70.56% | 83.06% | +12.50 pp | [+6.94, +18.06] pp | 1.90e-6 |
| `gpt-5.6-luna` | 19.44% | 71.39% | +51.94 pp | [+45.28, +58.33] pp | 3.27e-46 |

两款模型分别通过，故 `primary.both_models_pass=true`。

结构化优势主要来自可靠 materialization/coverage，而非 conditional semantic
accuracy 的提高：

| Model | Prose2 coverage | StructuredLLM coverage | Prose2 correct / covered | StructuredLLM correct / covered |
|---|---:|---:|---:|---:|
| `gpt-5.6-terra` | 73.61% | 89.17% | 254/265 | 299/321 |
| `gpt-5.6-luna` | 19.44% | 72.50% | 70/70 | 257/261 |

因此最稳妥的解释是：typed schema 显著提高了可用中间状态的可靠生成率和 fixed-denominator
端到端准确率；现有结果不支持声称它提高了“给定已成功 materialize 后”的条件语义准确率。

## 全 arm 结果

| Model | Direct1 | Prose2 | StructuredLLM | StructuredSolver | GoldGraphLLM | GoldSolver |
|---|---:|---:|---:|---:|---:|---:|
| `gpt-5.6-terra` | 99.72% | 70.56% | 83.06% | 89.44% | 94.17% | 100.00% |
| `gpt-5.6-luna` | 99.44% | 19.44% | 71.39% | 73.06% | 98.06% | 100.00% |

Direct baseline 对两款模型都接近 ceiling。预注册 secondary comparison
`StructuredSolver - Direct1` 在两款模型上均为负，因此
`secondary.both_models_pass=false`：

- Terra：-10.28 pp，97.5% CI [-14.17, -6.67] pp。
- Luna：-26.39 pp，97.5% CI [-31.94, -21.11] pp。

`GoldSolver=100%` 证明冻结的 visible graph 对答案充分；predicted structured graph 与
GoldSolver 之间的差距主要反映 Turn 1 materialization/coverage 损失。`GoldGraphLLM`
低于 `GoldSolver` 则表明 LLM graph readout 本身仍有残余错误。

## 完整性与恢复记录

- 总记录数：4,320；唯一 `(item_id, model, arm)` key：4,320。
- 每个 model × arm：360。
- API request/response audits：3,797 对。
- Invalid response envelopes：0。
- Qualification：256/256 completed，observed high-water 256，known transient rate 0。
- Full campaign 保留 127 个 known-429 attempt files，共记录 234 次 transient
  attempts。4 个 Turn-2 request 在三次 429 后耗尽，并按冻结 fixed-denominator 规则
  形成 4 条 `protocol_failure` incorrect records；它们没有伪造 request/response
  success audit。
- Gold gates：development 36/36，confirmatory test 360/360。
- 全部 79 个离线测试通过。
- `statistics.json` 已独立重算并逐字节一致。
- v1 qualification 暴露 task-parser failures 后，v2 在任何 full outcome 调用前冻结
  `PRELIVE_AMENDMENT.md`，将 endpoint capacity 与 task validity 分离；v1 失败证据仍在
  独立目录中保留。
- 实际 API key 精确扫描命中 0 个文件。宽泛的 `sk-...` 规则命中的 23 个唯一值
  均位于 raw response 的 `output[].encrypted_content` 字段，是平台返回的 opaque
  encrypted reasoning content，不是请求凭据；每个值在 `responses/` cache 与对应
  `requests/` audit 中各出现一次。

全量运行末段曾因一次 `SSL EOF` 产生 unknown transport outcome。程序按协议写入
`hard_stop.json` 后停止；恢复时显式使用 `--recover-unknown` 并复用同一
idempotency key。该 key 的最终 `responses/` cache 与 `requests/` audit 均为 completed，
结果中没有重复 `(item_id, model, arm)` 记录。保留 `hard_stop.json` 作为恢复证据。

## 报告边界

- 可以报告：相对严格的 TwoTurn-Prose control，typed spatial graph
  在 Terra 与 Luna 上都显著提高 fixed-denominator end-to-end accuracy。
- 可以报告：这是对另一类 relational structured deduction 的跨任务迁移证据。
- 必须披露：StepGame 是在 CLUTRR 阴性结果之后选择并冻结的前瞻性 confirmatory
  task，而不是事先独立注册的复现；CLUTRR 阴性结果继续保留并报告。
- 必须披露：当前只有一个 360-item balanced sample、两个近缘 GPT endpoints、一个
  endpoint snapshot 和一次 campaign。paired bootstrap 重采样的是 items，不覆盖模型
  随机性或 endpoint replication uncertainty。
- 不应报告：Structured 优于 Direct；它没有。
- 不应报告：所有收益都来自更强的 graph reasoning；主要收益来自 materialization
  coverage。
- 不应报告：结果建立了对 SCM、intervention 或 counterfactual tasks 的迁移。
