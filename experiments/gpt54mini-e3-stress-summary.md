# E3 rebuttal package — GPT-5.4-mini 大图压力测试总结

> 2026-07-08。实验目录 `experiments/gpt54mini-{baseline,structured}-{n7,alarm-n7,asia-n8}-20260708-0222/`，机读版本见同目录 `gpt54mini-e3-stress-summary.json`。
> 配置与论文 v3 GPT-5.4-mini API run 一致：`tool_choice=auto`、`reasoning_effort=high`、T=0.6、top_p=0.95。
> 实例集与论文 Table 7 的 27B stress 行完全一致（标签序列已核对：n7_pilot300 300、alarm_n7_pilot 300、asia_pilot_full 168）。

## 结果

| 设置 | 方法 | n | F1(Yes) | Acc | Prec | Recall | CM (TN,FP,FN,TP) | compl tokens/样本 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 随机 n=7 | baseline | 300 | 0.9763 | 0.9767 | 0.9931 | 0.9600 | 149,1,6,144 | ~10.1K |
| 随机 n=7 | structured | 300 | 0.9868 | 0.9867 | 0.9740 | 1.0000 | 146,4,0,150 | ~13.9K |
| ALARM n=7 | baseline | 300 | 0.9868 | 0.9867 | 0.9803 | 0.9933 | 147,3,1,149 | ~10.0K |
| ALARM n=7 | structured | 300 | 0.9901 | 0.9900 | 0.9804 | 1.0000 | 147,3,0,150 | ~11.8K |
| ASIA n=8 | baseline | 168 | 0.6875 | 0.9405 | 0.9167 | 0.5500 | 147,1,9,11 | ~11.2K |
| ASIA n=8 | structured | 168 | 0.8500 | 0.9643 | 0.8500 | 0.8500 | 145,3,3,17 | ~16.2K |

ASIA-n8 配对比较：structured 修复 9 个 baseline 错误、打破 5 个，exact McNemar p=0.42（168 样本、20 正例，统计不足；与论文其它 stress 行一致按 single-seed 方向性证据报告）。

## 解读（rebuttal 口径）

1. **n=7 两个集在 frontier API 档不再区分方法**：baseline 每样本燃烧约 1 万隐藏 reasoning tokens 后即近饱和；structured 持平或略升，且两处 recall 均为 100%（无害）。
2. **ASIA-n8 上 baseline 复现了开源模型的失败签名**：recall 崩塌（20 个正例漏 9 个）而 precision 保持高位（Yes-规避），且 token 花费并未减少——不是算力不足，是 free-form 推理在更深的图上失效。
3. **structured 把 recall 从 0.55 拉回 0.85（F1 +16.25pp）**，与 27B stress 行（28.4→91.9、15.4→88.7、9.3→60.0）互补：外化 CPDAG 的价值随任务深度出现，在模型能力不足以隐式完成推理时最大。

## 运维备注

- 断点续跑：`E3_STAMP=<stamp> ./run_e3_stress_api.sh`（按样本 checkpoint 跳过已完成部分）。
- 网关 403（IP 白名单）时设 `E3_PROXY=http://127.0.0.1:7890` 走本地代理工具。
