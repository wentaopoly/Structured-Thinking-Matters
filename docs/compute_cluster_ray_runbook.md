# 3Cs Ray 计算集群实验 Runbook

本文记录 BLCR Ray 集群上运行 Qwen3.5 full-ID 实验的可复用配置。不要把 Ray
token、S3 access key、S3 secret key 写入 repo、runtime env JSON、日志或文档；
只通过本地环境变量或无回显输入传入。

## 1. 本地集群访问配置

本地 Ray profile：

```bash
/Users/wentsun/ray-jobs/profile.blcr-ray-cluster.env
```

其中包含：

```bash
ingress=https://api-blcr-ray-cluster-demo-nmlp-3cs.ray.production.3cs-us.ch.k8s.dyn.nesc.nokia.net
REQUESTS_CA_BUNDLE=/Users/wentsun/Downloads/blcr-ray-cluster-cert.crt
KUBECONFIG=/Users/wentsun/Downloads/blcr-ray-cluster.yaml
```

Ray CLI 路径：

```bash
/Users/wentsun/ray-jobs/venv/bin/ray
```

所有 Ray CLI 请求都需要 `--address`、`--verify` 和 bearer token header：

```bash
source /Users/wentsun/ray-jobs/profile.blcr-ray-cluster.env
/Users/wentsun/ray-jobs/venv/bin/ray job status "$JOB_ID" \
  --address "$ingress" \
  --verify "$REQUESTS_CA_BUNDLE" \
  --headers "{\"Authorization\":\"Bearer $RAY_API_TOKEN\"}"
```

建议只在当前 shell 中设置：

```bash
export RAY_API_TOKEN=<ray-token>
```

## 2. 已验证的 Qwen3.5 运行环境

成功跑通 Qwen3.5-27B 的组合是：

```text
vllm==0.19.1
transformers==5.8.0
torch 2.10.0+cu128
VLLM_USE_V1=0
language_model_only=True
QWEN_GDN_PREFILL_BACKEND=triton
```

关键经验：旧的 vLLM/Transformers 组合会不识别 Qwen3.5。之前 helper 如果落到
`vllm==0.11.2`，就会失败。健康日志里必须看到：

```text
Resolved architecture: Qwen3_5ForConditionalGeneration
```

建议固定并复用这个 uv 环境：

```bash
QWEN_USE_UV_ENV=1
QWEN_UV_ENV_DIR=/tmp/qwen35-vllm0191-cu128-full-gdntriton-env
QWEN_VLLM_SPEC=vllm==0.19.1
QWEN_TORCH_BACKEND=cu128
QWEN_VLLM_USE_V1=0
```

## 3. S3 持久化配置

Ray worker 上的文件是节点本地文件，worker 结束或丢失后可能拿不到，所以长实验必须开
S3 同步。

非敏感配置：

```bash
PROJ_S3_ENDPOINT_URL=https://es-si-s3-z4.eecloud.nsn-net.net
PROJ_S3_SAVE_PATH=s3://nsd-landing-zone/ray-results/structured-thinking/
PROJ_S3_REGION=us-east-1
QWEN_S3_RESTORE=1
QWEN_S3_SYNC_INTERVAL=300
QWEN_S3_TIMEOUT=120
```

敏感配置只通过环境变量传入：

```bash
PROJ_S3_ACCESS_KEY_ID=<access-key>
PROJ_S3_SECRET_ACCESS_KEY=<secret-key>
```

S3 产物路径规则：

```text
s3://nsd-landing-zone/ray-results/structured-thinking/
  <QWEN_S3_RUN_PREFIX>/
    experiments/
      <QWEN_EXPERIMENT_NAME>/
        kg_generation/sample_<i>.json
        final_answers/sample_<i>.txt
        results.json
        evaluation.json
      <QWEN_EXPERIMENT_NAME>.ray.log
```

如果用同一个 `QWEN_S3_RUN_PREFIX` 和 `QWEN_EXPERIMENT_NAME` 重启，entrypoint 会先
从 S3 恢复已有 checkpoint，然后继续跑。

## 4. Full-ID 正常任务

正常 full-ID job 入口：

```bash
python scripts/ray_run_qwen35_full_id_one.py
```

核心 runtime env：

```bash
QWEN_METHOD=baseline_enhanced        # 或 structured_enhanced
QWEN_SEED=52                         # 例如 42, 52, 62
QWEN_EXPERIMENT_NAME=<unique-job-name>
QWEN_S3_RUN_PREFIX=<stable-run-prefix>
QWEN_BATCH_SIZE=16
QWEN_TP=1
QWEN_GPU_UTIL=0.88
QWEN_MAX_MODEL_LEN=32768
QWEN_MAX_TOKENS_KG=16384
QWEN_MAX_TOKENS_ANSWER=16384
QWEN_GDN_PREFILL_BACKEND=triton
```

如果跑 shard，再加：

```bash
QWEN_DATASET_PATH=datasets/corr2cause_shards/full_id_weighted4/shard_00.csv
```

## 5. Ray 提交模板

Ray token 不放进 JSON；只放在本地 shell 的 `RAY_API_TOKEN`：

```bash
source /Users/wentsun/ray-jobs/profile.blcr-ray-cluster.env

/Users/wentsun/ray-jobs/venv/bin/ray job submit \
  --address "$ingress" \
  --verify "$REQUESTS_CA_BUNDLE" \
  --headers "{\"Authorization\":\"Bearer $RAY_API_TOKEN\"}" \
  --working-dir . \
  --runtime-env-json '<runtime-env-json>' \
  -- python scripts/ray_run_qwen35_full_id_one.py
```

这个集群更稳的并行方式是：一个 Ray job 请求一张 GPU；多 GPU 加速靠切 shard 后提交多个
1-GPU job，而不是假设单个 Ray job 能跨节点吃多张卡。

## 6. Weighted Sharding

structured seed-52 full-ID rer跑使用了四个加权 shard：

```text
datasets/corr2cause_shards/full_id_weighted4/shard_00.csv
datasets/corr2cause_shards/full_id_weighted4/shard_01.csv
datasets/corr2cause_shards/full_id_weighted4/shard_02.csv
datasets/corr2cause_shards/full_id_weighted4/shard_03.csv
```

切分时要平衡 `n=5` 和 `n=6` 的样本，因为这些样本最耗时。重新切分：

```bash
python scripts/make_corr2cause_weighted_shards.py
```

四个 shard 都有 final answers 后，聚合回 full-ID 原始顺序：

```bash
python scripts/aggregate_sharded_corr2cause_results.py \
  --shard-dir datasets/corr2cause_shards/full_id_weighted4 \
  --experiment-root experiments \
  --name-prefix <common-name-prefix> \
  --out-dir experiments/<aggregate-output-name>
```

## 7. Answer-Only Helper

当 structured shard 已经有 KG checkpoint，但 final answer 阶段还没完成，可以用 helper
只补 answer：

```bash
python scripts/ray_run_qwen35_answer_only_slice.py
```

核心 runtime env：

```bash
QWEN_EXPERIMENT_NAME=<helper-output-name>
QWEN_SOURCE_EXPERIMENT_NAME=<source-shard-experiment-name>
QWEN_SOURCE_S3_RUN_PREFIX=<source-shard-s3-run-prefix>
QWEN_DATASET_PATH=datasets/corr2cause_shards/full_id_weighted4/shard_01.csv
QWEN_SLICE_START=144
QWEN_SLICE_END=290
QWEN_SOURCE_KG_MIN_READY=80
QWEN_WAIT_FOR_SOURCE_KG=1
```

helper 会从 S3 恢复 source shard 的 KG，只对指定 local index 范围生成
`final_answers/sample_<i>.txt`，并写到独立 experiment 目录，避免和原始 shard 抢同一批文件。

## 8. 监控进度

查状态：

```bash
/Users/wentsun/ray-jobs/venv/bin/ray job status "$JOB_ID" \
  --address "$ingress" \
  --verify "$REQUESTS_CA_BUNDLE" \
  --headers "{\"Authorization\":\"Bearer $RAY_API_TOKEN\"}"
```

查推理进度：

```bash
/Users/wentsun/ray-jobs/venv/bin/ray job logs "$JOB_ID" \
  --address "$ingress" \
  --verify "$REQUESTS_CA_BUNDLE" \
  --headers "{\"Authorization\":\"Bearer $RAY_API_TOKEN\"}" |
  rg "Resolved architecture|Generating batch|SOURCE_KG_READY|answer_only_count|S3_SYNC_SUMMARY|FINAL_"
```

关键日志标记：

```text
Generating batch 257-272 / 290
SOURCE_KG_READY_SUMMARY_BEGIN
answer_only_count
S3_SYNC_SUMMARY_BEGIN ... "error_count": 0
FINAL_EVALUATION_JSON_BEGIN
FINAL_COMPACT_PREDICTIONS_GZ_B64_BEGIN
```

## 9. 结果收集

正常完成的 job 可以从 Ray logs 抓最终 JSON：

```bash
RAY_API_TOKEN=<token> python scripts/collect_ray_job_results.py <job-id-1> <job-id-2>
```

本地输出：

```text
experiments/ray_results/qwen35_fullid/<job-id>/
  status.txt
  job.log
  final_evaluation.json
  compact_predictions.json
  summary.json
```

如果 Ray worker 已经消失、Ray logs 不可靠，就从 S3 prefix 恢复。长期实验以 S3 为结果和
checkpoint 的 durable source of truth。

## 10. 提交前检查清单

1. Ray CLI 的 `job status` 能连通。
2. S3 当前 credentials 能 smoke upload/list。
3. 使用 `vllm==0.19.1`，并确认日志出现 `Qwen3_5ForConditionalGeneration`。
4. `QWEN_S3_SYNC_INTERVAL` 不超过 300 秒。
5. 每个 job 使用唯一 `QWEN_EXPERIMENT_NAME`。
6. 需要断点恢复时，使用稳定的 `QWEN_S3_RUN_PREFIX`。
7. full-ID structured 大任务优先切 weighted shards，并发多个 1-GPU job。
