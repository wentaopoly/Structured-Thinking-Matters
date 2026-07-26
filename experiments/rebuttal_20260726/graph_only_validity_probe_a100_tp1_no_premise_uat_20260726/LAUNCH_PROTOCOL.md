# A100 TP1 graph-only, no-premise UAT

## Live execution status at 2026-07-26 23:32 Europe/Paris

- Authoritative running job:
  `raysubmit_GraphOnlyNP0A100V3`, campaign
  `qwen35-graph-only-no-premise-a100-tp1-uat-20260726-v3-shard0of2`.
  It owns one UAT A100, completed the locked model load and KV-cache warm-up,
  and has entered real prompt inference. This confirms that it is executing,
  not merely admitted by Ray.
- v1 failed before model inference because Ray zip extraction did not retain
  the receipt-hook executable bit. v2 fixed that transport issue but failed
  before samples because Triton could not locate a C compiler. Neither
  attempt produced admissible samples or outcome evidence.
- v3 invokes the hash-pinned hook through the pinned Python interpreter and
  fixes `CC`/`CXX` to the verified conda-forge toolchain. Its first actual
  inference batches are visible in the Ray log. At this snapshot it has
  completed 44/288 raw tasks, with all 44/44 parsed. The complementary BLCR
  shard is also running and producing parsed outputs; no single shard may be
  interpreted as an experimental result.
- Runtime provenance note: the frozen environment still exports the legacy
  `VLLM_USE_V1=0` request used by the related runs, but vLLM 0.19.1 explicitly
  logs that this variable is unknown and initializes a V1 engine. The actual
  observed engine is therefore V1 with `enforce_eager=True`; the environment
  value must not be described as proof that V0 executed. Both shards must use
  the same vLLM 0.19.1 behavior.

This is a distinct follow-up to the 2026-07-24 premise-visible graph-only outputs. It reuses the frozen 192 original/counterfactual/permutation-control triplets exactly, but Turn 2 receives only fixed instructions, the frozen CPDAG JSON, and the hypothesis/query. It never receives the original premise. Do not pool or label these outputs as a duplicate replication of premise-visible results.

The runner is intentionally local-only: it contains no Ray submission or cloud provisioning code. It will refuse a non-A100, TP other than 1, changed decoder settings, an unpinned model, changed frozen-source/reference hashes, prompt drift, or a run without periodic/final S3 receipts.

## Fail-closed UAT Ray supervisor

The supervisor submits exactly one logical shard per invocation through a
pre-provisioned remote zip on the UAT Ray head pod. It never stops an existing
job. The remote worker loads credentials only from its local mode-0600
`/tmp/.structured-thinking-s3.env`; do not place credentials in the command,
Ray metadata, or runtime environment. The worker resolves the model only from
`/tmp/qwen35-attested-hf-cache` and verifies the pinned revision plus the
gold-A100 config/index hashes before passing that exact snapshot path to the
runner.

The remote archive is unpacked by Ray with its zip root as the working
directory. It must contain these root-relative paths (not an enclosing
repository directory), byte-for-byte matching the local working tree:
`scripts/ray_graph_only_validity_no_premise_a100_worker_20260726.py`,
`scripts/run_graph_only_validity_no_premise_a100_20260726.py`, the frozen
manifest/reference, `scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py`,
and `src/s3_artifacts.py`. The supervisor verifies every one before submitting.
The receipt hook is fixed to the audited packaged script; it is not a CLI
choice and must remain executable in the zip.

```bash
python scripts/submit_graph_only_validity_no_premise_a100_20260726.py \
  --campaign 'qwen35-graph-only-no-premise-a100-tp1-uat-20260726-v3-shard0of2' \
  --submission-id 'raysubmit_REPLACE_WITH_UNIQUE_ID' \
  --s3-uri 's3://APPROVED-BUCKET/qwen35-graph-only-no-premise-a100-tp1-uat-20260726-v3-shard0of2' \
  --num-shards 2 --shard-index 0 \
  --working-dir "$PWD" --local-zip /absolute/path/frozen-source.zip \
  --remote-zip /tmp/frozen-source.zip --remote-kubeconfig /absolute/path/kubeconfig \
  --remote-namespace uat-nmlp --remote-head-pod ray-head-0 --dry-run
```

Remove `--dry-run` only after the printed immutable command and payload have
been reviewed. A repeated dry-run is accepted only when every request identity
field (campaign, submission ID, shard, S3 prefix, zip digest and remote target)
exactly matches the recorded manifest.

## Prepare and inspect (safe; no remote action)

```bash
cd /Users/wentsun/wentao_nokia/structured_thinking/Structured-Thinking-Matters
RUN0=experiments/rebuttal_20260726/graph_only_validity_probe_a100_tp1_no_premise_uat_20260726/run-qwen35-graph-only-no-premise-a100-tp1-uat-20260726-v3-shard0of2
RUN1=experiments/rebuttal_20260726/graph_only_validity_probe_a100_tp1_no_premise_uat_20260726/run-qwen35-graph-only-no-premise-a100-tp1-uat-20260726-v3-shard1of2
python scripts/run_graph_only_validity_no_premise_a100_20260726.py prepare --out "$RUN0" --num-shards 2 --shard-index 0
python scripts/run_graph_only_validity_no_premise_a100_20260726.py prepare --out "$RUN1" --num-shards 2 --shard-index 1
python analysis/validate_graph_only_validity_no_premise_a100_20260726.py --out "$RUN0" || true
```

The second command is expected to report `outcome_evidence: false` before inference; it confirms that a preflight artifact is not being mistaken for evidence.

## Authorized A100 launch only

Use the supplied receipt hook; it uses `src.s3_artifacts`, prints no
credentials, uploads every current artifact plus a hash manifest, and fails
on any upload error. The worker binds its SHA-256 and the runner invokes the
exact source with the pinned Python interpreter because Ray zip extraction
does not reliably retain Unix executable mode bits. Each receipt records the
local artifact-manifest path/hash and root hash, which the validator verifies.

```text
receipt-hook <stage> <local-run-directory> <s3-uri>
```

The runner calls it after every 48 primary outputs and once after finalisation. A complete shard is deliberately not outcome evidence: only fail-closed merging of shard 0 and shard 1 can emit it.

```bash
export VLLM_USE_V1=0
export QWEN_ENFORCE_EAGER=1
MODEL=/absolute/path/to/fc05daec18b0a78c049392ed2e771dde82bdf654
HOOK="$PWD/scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py"
python scripts/run_graph_only_validity_no_premise_a100_20260726.py run \
  --out "$RUN0" --num-shards 2 --shard-index 0 --model-path "$MODEL" \
  --s3-uri 's3://REPLACE-WITH-APPROVED-BUCKET/graph-only-no-premise-uat/shard0of2/' --s3-receipt-hook "$HOOK" \
  --tp 1 --gpu-util 0.80 --seed 42 --temperature 0.6 --top-p 0.95 \
  --max-tokens 16384 --batch-size 4
python scripts/run_graph_only_validity_no_premise_a100_20260726.py run \
  --out "$RUN1" --num-shards 2 --shard-index 1 --model-path "$MODEL" \
  --s3-uri 's3://REPLACE-WITH-APPROVED-BUCKET/graph-only-no-premise-uat/shard1of2/' --s3-receipt-hook "$HOOK" \
  --tp 1 --gpu-util 0.80 --seed 42 --temperature 0.6 --top-p 0.95 \
  --max-tokens 16384 --batch-size 4
python analysis/validate_graph_only_validity_no_premise_a100_20260726.py --out "$RUN0" || true
python analysis/validate_graph_only_validity_no_premise_a100_20260726.py --out "$RUN1" || true
MERGED=experiments/rebuttal_20260726/graph_only_validity_probe_a100_tp1_no_premise_uat_20260726/merged-qwen35-graph-only-no-premise-a100-tp1-uat-20260726-v3
python scripts/run_graph_only_validity_no_premise_a100_20260726.py merge --shard0 "$RUN0" --shard1 "$RUN1" --out "$MERGED"
python analysis/validate_graph_only_validity_no_premise_a100_20260726.py --out "$MERGED"
```

The model is fixed at `Qwen/Qwen3.5-27B` revision `fc05daec18b0a78c049392ed2e771dde82bdf654`; `--model-path` must be the already resolved absolute snapshot directory of that basename. Its `config.json` and `model.safetensors.index.json` must match the gold-A100 hashes, so no unverified Hugging Face lookup is possible. vLLM eager mode is required. Each A100 gets 96 complete frozen triplets / 288 tasks, assigned by frozen triplet ordinal; all three arms remain together. Batch size 4 is deliberately conservative for a single 80-GB A100 with 16,384-token completions. Resume only the same shard directory: task IDs are exact and raw per-sample checkpoints are atomic.

Release evidence only when the validator exits 0 and reports all of: 192 complete triplets / 576 outputs, exact frozen IDs/graphs/truth, no duplicated task IDs, parse coverage 1.0, paired flip/control metrics, both target-consistent direction splits, no premise leakage, immutable model/source hashes, and successful full-completion `outcome_evidence`.

Estimated wall-clock time on two A100/TP1 shards: roughly 1.5–5 hours, dominated by 288 potentially long 16k-token completions per GPU; retain the periodic receipts and do not infer evidence from an individual shard summary.

## Live two-shard expansion

At 2026-07-26 23:32 Europe/Paris, UAT `shard0of2`
(`raysubmit_GraphOnlyNP0A100V3`) remained `RUNNING` with 44/288 raw tasks
completed and 44/44 parsed. The complementary BLCR A100 `shard1of2`
(`raysubmit_GraphOnlyNP1BlcrA100V2`) had also reached `RUNNING`, reused its
hash-verified fixed-revision cache, passed frozen-shard preparation and eager
vLLM model initialization, and recorded 4/288 raw tasks with all 4/4 parsed.

The second shard changes no frozen sample, prompt, decoder, model revision or
hardware class. It shortens wall time by assigning disjoint whole triplets to
another A100. Its attested launch record and status are under
`experiments/rebuttal_20260726/graph_only_validity_probe_a100_tp1_no_premise_blcr_20260726/`.
