# Gold-CPDAG error-decomposition experiment

Last updated: 2026-07-26 14:20 Europe/Paris.

## Reviewer concern addressed

Reviewer Exhf asks whether Structured Thinking errors come from Turn 1 graph
construction or from Turn 2 graph-query reasoning, and specifically requests
an evaluation in which Turn 2 receives a gold CPDAG. This experiment holds
the loaded model, selected records, prompts, decoding settings, and Turn 2
pipeline fixed while replacing only the materialized graph:

- predicted-graph arm: Turn 2 receives the model's Turn 1 graph;
- gold-graph arm: Turn 2 receives the reference CPDAG for the same record.

It reports accuracy, macro F1, YES precision/recall/F1, parse failures, Turn 1
construction errors, predicted-graph Turn 2 errors, and gold-graph Turn 2
errors.

## Frozen run

- Host: Nextron `nx-10078964`
- GPUs: 2 × NVIDIA RTX 6000 Ada Generation, tensor parallelism 2
- Status at 13:50: the long-lived controller continues to emit 30-second
  heartbeats; its runner log grew to 98,233 bytes at 11:50 UTC, the
  128-record tier remains active, and no fatal exit has been observed
- Model: `Qwen/Qwen3.5-27B`
- Revision:
  `fc05daec18b0a78c049392ed2e771dde82bdf654`
- Runtime: repository venv with vLLM 0.19.0; BF16; TP=2
- Decoder: seed 42, temperature 0.6, top-p 0.95, max model length 32,768,
  16,384-token Turn 1 and Turn 2 caps
- Dataset SHA-256:
  `c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be`
- Oracle SHA-256:
  `970fe2d254a71c727280989cd01b8697db43239c9e2e56a188fd25203f80319e`
- Experiment-script SHA-256:
  `36ca0638a947cb54c348202c74c50e7aff887b2496b21cf4253bdb581d6800ad`
- Candidate sample sizes: 128, 96, 64
- Selection: largest candidate satisfying the predeclared runtime-only rule
  after a 16-record smoke; answer metrics are never used for tier selection
- Selected tier: 128
- Observed 16-record smoke time including model load: 2,542.9 seconds
- Elapsed runtime at the latest check: approximately 5 hours 25 minutes
- Expected remaining time from linear smoke scaling: approximately 2–3 hours
- Predeclared conservative remaining bound: approximately 7.5 hours
- Deadline used by the predeclared rule: 2026-07-26 22:00 UTC

Nextron's persistent root filesystem is full, so the run uses only a
session-scoped `/dev/shm` workspace. Model files are symlinked, not copied.
All cache and temporary write paths are redirected to `/dev/shm`; no Docker
cleanup and no persistent user-file modification was performed. The final
tar stream is captured locally at:

`/private/tmp/nextron_gold_cpdag_decomposition_tp2_20260726T0625Z.tar`

The long-lived SSH process is required because Nextron isolates `/dev/shm`
between SSH sessions. The local controller log is:

`/private/tmp/nextron_gold_cpdag_decomposition_tp2_20260726T0625Z.controller.log`

After completion, the tar must be validated and materialized under this
directory before any metrics are cited.

## Independent A100 seed-52 replication

The UAT A100 released from the superseded full-seed shard-03 lane is not
repeating any full-seed job. It is running a second, independent
gold-CPDAG decomposition with seed 52 and a fixed 128-record tier. This
directly adds robustness evidence for Reviewer Exhf's requested construction
versus query-error split and makes the decomposition less dependent on the
Nextron seed-42 run.

- Campaign:
  `gold-cpdag-decomposition-a100-seed52-20260726-v3`
- Ray submission: `raysubmit_GoldA100S52V3`
- Host worker: UAT `nmlp-uat-group1-worker-qw8rw`
- GPU: 1 × NVIDIA A100 80GB PCIe, tensor parallelism 1
- Decoder: seed 52, temperature 0.6, top-p 0.95; fixed 128-record tier after
  the predeclared 16-record smoke
- Runtime: Python 3.11, vLLM 0.19.1, Transformers 5.8.0, BF16,
  `enforce_eager=True`, GPU-memory utilization 0.80
- Status at 13:50: `RUNNING`; the locked Qwen3.5-27B revision and all 11
  weight shards loaded successfully; engine initialization completed with
  50.22 GiB model memory and 11.69 GiB KV cache; all four 4-record Turn-1
  smoke batches completed, the first predicted-graph Turn-2 batch completed,
  and the second predicted-graph Turn-2 batch reached 3/4 prompts. No fatal
  error is present in the live runner log
- Physical observation: approximately 69.2 GiB allocated and 39% GPU
  utilization at the latest sample
- Durability: strict S3 preflight succeeded; periodic and final S3 syncs are
  required by the runner before completion is accepted
- Local launch manifest:
  `../gold_decomposition/gold-cpdag-decomposition-a100-seed52-20260726-v3.launch.json`

The two earlier submission attempts are audit-only pre-inference failures:

- `raysubmit_GoldA100S52V1` rejected an otherwise valid immutable model path
  because the original path-name check was too strict;
- `raysubmit_GoldA100S52V2` re-executed through the resolved system-Python
  symlink and therefore lacked the campaign environment's `pandas`.

Both faults were corrected before v3 inference. Neither failed attempt
generated gold-decomposition predictions or consumed an experimental seed.
The A100 ETA will be tightened after its 16-record smoke produces the frozen
runtime receipt. The early Turn-1 batches include several very long
16,384-token generations, so the previous 8–14 hour provisional range is no
longer conservative; until the receipt exists, the widened range is
approximately 14–22 hours from launch.

## Automatic result collection and validation

A 60-second read-only collector is active for both n=128 replications:

- collector: `scripts/watch_gold_cpdag_runs_20260726.py`
- focused tests: `tests/test_watch_gold_cpdag_runs_20260726.py` (7 tests)
- live state:
  `collected/live_gold_collection_status.json`
- canonical destinations:
  `collected/nextron_seed42/` and `collected/uat_a100_seed52/`

The Nextron collector does not extract a zero-byte or partial final tar. The
UAT path performs only a fixed Ray HTTP GET while the job is active and
cannot submit, stop, or restart work. Only after Ray reports `SUCCEEDED` with
exit code zero may it stream a read-only tar from the fixed output directory.
Both sources reject absolute paths, `..`, links, devices, and duplicate tar
members before any extraction. A candidate is published atomically only
after the independent n=128 validator confirms the exact frozen record order,
dataset and oracle hashes, model revision, summary bookkeeping, complete
answers, and `outcome_evidence=true`; an invalid candidate cannot overwrite a
valid canonical result.
