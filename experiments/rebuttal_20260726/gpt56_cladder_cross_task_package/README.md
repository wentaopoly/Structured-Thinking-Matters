# GPT-5.6 matched CLADDER cross-task package

This isolated, cloud-runnable package addresses the rebuttal scope/generalization concern with a preregistered matched experiment on CLADDER. It freezes and reports both `gpt-5.6-luna` and `gpt-5.6-terra`, with paired baseline versus structured runs over the exact same manifest IDs, raw user prompt, model name, endpoint, snapshot attestation, reasoning effort, token limits, retries, and deterministic within-example arm order.

The complete matrix is fixed in `run_config.json`:

| Split | Full n | Smoke n |
| --- | ---: | ---: |
| Rung 1 balanced | 300 | 30 |
| Rung 1 anti-commonsense | 300 | 30 |
| Rung 2 balanced | 300 | 30 |

Every model × split × arm cell must be reported regardless of sign. The package deliberately does not pool CLADDER with Corr2Cause into a single primary score.

## Dataset freeze (required; no fabricated data)

Official raw CLADDER data are not bundled. This package is locked to the official archive [`cladder-v1.zip`](https://raw.githubusercontent.com/causalNLP/cladder/main/data/cladder-v1.zip), SHA-256 `9fdae052b1ebe4ee6a19fdfb3e1eb88a381c7345df394cea524bcce97e2349b3`. Verify it locally, unzip it, and provide the directory containing the archive-authoritative files `cladder-v1-q-balanced.json`, `cladder-v1-q-anticommonsense.json`, and `cladder-v1-meta-models.json`. The freezer also hard-checks the three extracted-file SHA-256 digests, so merely supplying the expected archive digest alongside altered JSON cannot pass. No network call is made by this package.

```bash
cd experiments/rebuttal_20260726/gpt56_cladder_cross_task_package
python cladder_freeze.py \
  --dataset-dir /path/to/official/cladder-v1 \
  --source-url 'https://raw.githubusercontent.com/causalNLP/cladder/main/data/cladder-v1.zip' \
  --archive-sha256 '9fdae052b1ebe4ee6a19fdfb3e1eb88a381c7345df394cea524bcce97e2349b3'
```

This writes source-file digests to `manifests/dataset_freeze.json` and deterministically creates six source-bound manifests and their registry. A verified copy of those frozen manifests is bundled in this cloud package, so a second machine can run inference immediately; rerunning the command above must reproduce them byte for byte. Every n=300 full and n=30 smoke manifest is exactly 50/50 by gold label; within each label it uses deterministic proportional allocation over `(query_type, num_variables)`, keeps at least one item from every nonempty stratum, and selects IDs by SHA-256 rank. The runner fails closed if the lock or registry is missing or changed.

## Run smoke first, then full

Install `pip install -r requirements.txt`. Set credentials only in the execution environment; never commit them.

```bash
export LLM_PROXY_BASE_URL='https://approved-proxy.example/v1'
export LLM_PROXY_API_KEY='secret'
export GPT56_CLADDER_ENDPOINT_SNAPSHOT='immutable-provider-snapshot-attestation'

python cladder_preflight.py --model gpt-5.6-luna --execute
python cladder_preflight.py --model gpt-5.6-terra --execute
python cladder_run_matrix.py --stage smoke --max-pairs-in-flight 32
python cladder_aggregate_matrix.py --stage smoke --output results/smoke_matrix.json
python cladder_run_matrix.py --stage full --max-pairs-in-flight 32
python cladder_aggregate_matrix.py --stage full --output results/full_matrix.json
```

`cladder_run_matrix.py --stage full` is gated on all six validated smoke model/split cells. It runs the two models and all three splits without outcome-based filtering. A single-cell runner remains available for recovery: `cladder_runner.py --manifest manifests/rung1_balanced_smoke.jsonl --model gpt-5.6-terra --output results/smoke/gpt-5.6-terra/rung1_balanced`; then run `cladder_validate.py` for that output.

## Protocol and outputs

Both arms use the Responses API, `reasoning.effort=high`, 32,768 turn-1 tokens, 16,384 turn-2 tokens, a 480-second timeout, and at most five total attempts (1, 2.2, 4.4, 8.6 second delays). No request sets `temperature` or `top_p`. The baseline is a two-turn free-prose control; structured turn 1 name-forces the frozen six-field `CausalScenario` function and structured turn 2 consumes the actual returned function-call item plus materialized output. The source user prompt is identical for both arms and is verified offline.

Checkpoints are atomically replaced after each durable request event/turn/arm. Resume rejects model, endpoint, snapshot, manifest, protocol, or concurrency drift and preserves saved turn-one output. A crash after a request begins is recorded as `request_interrupted_unknown_outcome` and consumes a retry slot. Invalid/missing/ambiguous answers are errors, never coerced.

Validation requires every manifest ID and reports accuracy, class metrics, paired contingency, exact two-sided McNemar p-value, and a deterministic 2,000-resample paired accuracy bootstrap CI. Matrix aggregation fails unless all six cells for the requested stage exist. `result_schema.json` describes the cell-level metrics, and `ATTESTATION_TEMPLATE.md` records dataset, endpoint, model, and code provenance. A snapshot string is an operator attestation: local code can record and enforce it on resume but cannot prove provider weight/routing immutability.

```bash
python -m unittest discover -s tests -v
python -m py_compile *.py
```
