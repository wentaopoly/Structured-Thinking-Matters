# Seed62 H100 Turn-2 factorial: prelive amendment

This is a pre-outcome, Turn-2-only 2×2 factorial follow-up sourced only from
`collected/nextron_seed62`. The source validator is frozen at
`fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98` and
contains `outcome_evidence: true`; no later launch may proceed if that hash or
field changes.

The four arms are `predicted_graph × with_premise`, `predicted_graph ×
no_premise`, `gold_graph × with_premise`, and `gold_graph × no_premise`. Every
arm uses Qwen3.5-27B revision `fc05daec18b0a78c049392ed2e771dde82bdf654`,
seed 62, temperature 0.6, top-p 0.95, TP=1, and the same H100 runtime.
Turn 1 is never called. The ordered tier-128 IDs are frozen at
`993059e8bea620209446cd5ecf17ce114eb9db4df2334b438e1d8b80ee91fce5`.

The package deterministically assigns ordered positions 0–63 to shard 0 and
64–127 to shard 1. Thus the shards have union 128 and intersection 0. All
four arms of a particular item run in that item's one shard on the same H100;
the design never places different arms of an item on different hardware. With
two released H100s the shards may run concurrently. With one released H100,
run shard 0 and then shard 1 sequentially using the identical runtime. The
predicted graph is available for 62 and 60 items in shards 0 and 1,
respectively (122 total); its six missing graphs remain missing—no prompt,
repair, imputation, or resampling is allowed. Gold has 64 items per shard.

Before any launch, an authorized external operator must produce a fresh,
secret-free attestation of either (a) an immediately idle physical/logical H100
or (b) an existing H100-capable Ray cluster on which this unique job may wait
for the next released H100. Both modes also require the intended
compiler/runtime contract, an absent Ray job ID, and an empty output prefix.
The local preflight checks that evidence but does not contact any service. It
uses no outcome metrics for scheduling. Queue mode is ordinary Ray resource
waiting: it consumes no GPU before assignment, and the unique job ID and empty
prefix prevent a second copy of the same shard from being launched
concurrently. There is no automatic loser stop.

The prelaunch attestation binds the intended compiler/CUDA/vLLM contract. The
worker bootstrap independently records the actual hardware, Python, CUDA,
vLLM, Transformers, and compiler/toolchain values after Ray assigns a GPU and
hashes them into the shard's frozen runtime fingerprint. Because the two
planned H100 clusters can have different driver-bearing hardware strings, the
pre-outcome cross-cluster merger preserves both full fingerprints and compares
the normalized H100 software/model/decoder compatibility contract defined in
`SEED62_H100_TURN2_FACTORIAL_CROSSCLUSTER_MERGE_AMENDMENT_20260727.md`.

Each shard must pass the independent offline validator. Only the merger over
both valid shard directories can emit `outcome_evidence: true`; it recomputes
all four arm metrics, paired graph deltas, premise deltas, and the paired
difference-in-differences interaction. No credentials, S3 environment files,
or kubeconfig contents are stored in this package.

BLCR contract: the real submitter defaults to local dry-run and requires an
explicit `--execute`; it attests the remote ZIP and asks Ray only for generic
`accelerator_type:H100` (no worker-pod pin). The worker bootstrap re-execs in
UV Python 3.11 with vLLM 0.19.1, enforced eager execution, and GCC/G++,
resolves and rehashes the pinned model, reads the private mode-0600 S3
environment only on the worker, runs one shard, runs the shard-only offline
validator, then writes the final S3 receipt. `VLLM_USE_V1=0` is retained as a
legacy environment request, but vLLM 0.19.1 reports that variable as
unrecognized and runs its V1 engine; the evidence package therefore does not
claim a V0 engine. The actual engine/version, eager-mode logs, CUDA stack, and
hardware fingerprint are retained from the live worker. The collector can
mark `shard_valid` only after an externally collected Ray
`SUCCEEDED`/exit-0 record, final receipt, and independent local revalidation.
A shard validator always returns `outcome_evidence: false`.

Operational queue amendment: the first released BLCR H100 was observed idle
after its full-seed shard completed, but another Ray group acquired it before
the immediate launch gate could be completed. Queueing the predeclared shard
therefore changes only resource admission, not IDs, inputs, prompts, decoder,
runtime checks, output prefix, result selection, or validation. If the job is
still pending when the same shard is intentionally launched elsewhere, the
pending BLCR submission must first be stopped and absence of a live driver and
durable outcomes must be proven; two copies of one shard may never compute
concurrently.
