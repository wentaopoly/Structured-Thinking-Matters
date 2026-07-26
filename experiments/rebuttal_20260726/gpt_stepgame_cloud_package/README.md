# StepGame live campaign

全量调用前必须按顺序执行 freeze、qualification、campaign、statistics。campaign 固定使用
`gpt-5.6-terra` 与 `gpt-5.6-luna`，通过 `ResponsesTransport.from_environment()` 读取
`LLM_PROXY_BASE_URL`、`LLM_PROXY_API_KEY` 与 `STEPGAME_ENDPOINT_SNAPSHOT`；密钥不会写入审计文件。
v2 qualification 只决定平台容量；每个 task parser failure 仍逐请求审计，但不会阻止全量，
并在全量结果中按冻结协议计为错误。v1 预检失败及变更理由见 `PRELIVE_AMENDMENT.md`。

```sh
python stepgame_freeze.py \
  --endpoint-snapshot "$STEPGAME_ENDPOINT_SNAPSHOT" \
  --output data/manifests/stepgame_freeze.json

# 资格验证 CLI 的参数与输出路径由 stepgame_qualification.py --help 定义。
python stepgame_qualification.py \
  --manifest data/manifests/stepgame_test.json \
  --source-dir data/source \
  --freeze-path data/manifests/stepgame_freeze.json \
  --artifact results/qualification/qualification.json

python stepgame_campaign.py \
  --manifest data/manifests/stepgame_test.json \
  --output-dir results/full \
  --source-dir data/source \
  --concurrency 256 \
  --qualification-path results/qualification/qualification.json \
  --freeze-path data/manifests/stepgame_freeze.json

python stepgame_statistics.py results/full/results.json \
  --output results/full/statistics.json
```

`results.json` 对每个 manifest item × 固定模型严格包含六个 arms：`Direct1`、`Prose2`、
`StructuredLLM`、`StructuredSolver`、`GoldGraphLLM`、`GoldSolver`。结构化与 gold 的 LLM/solver
配对以单次 checkpoint 写入；恢复时遇到旧的半对 checkpoint 会补全缺失记录。成功请求同时保留
旧版 raw `responses/` 缓存和 `requests/` 中的 canonical request、raw response、idempotency key 审计。
无效响应被先保存到 `invalid_responses/`，随后 campaign 全局停止。对未知网络结果，只有显式
`--recover-unknown` 才可恢复。campaign 会验证 qualification audit，并将已验证 artifact 的 canonical
字节原子复制到输出目录的 `qualification_artifact.json`，其 SHA-256 会绑定到 `run_identity.json`。
