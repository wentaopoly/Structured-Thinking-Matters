# Gold-CPDAG error-decomposition experiment

Last updated: 2026-07-26 18:36 Europe/Paris.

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
- Status at 15:38: complete and independently validated. The controller
  streamed a nonzero final tar only after the remote run exited. The
  read-only collector rejected unsafe tar members, validated the exact
  frozen 128-ID order, hashes, complete answers and summary bookkeeping,
  then atomically published the canonical directory with
  `outcome_evidence=true` and zero validation errors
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
- The earlier linear point estimate was not treated as a result-selection
  criterion; output-token length varied substantially across batches. The
  predeclared runtime-only rule selected n=128 before answer metrics.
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

That gate has now passed. Canonical artifacts are under
`collected/nextron_seed42/`, and the independent reporting audit is
`collected/nextron_seed42_validation.json`.

### Validated seed-42 n=128 result

- Predicted-graph coverage: 117/128 = 91.41%; gold-graph coverage:
  128/128 = 100%.
- All-record fail-closed accuracy: predicted graph 113/128 = 88.28%;
  gold graph 123/128 = 96.09%, a descriptive +7.81 pp.
- On the 117 records with both actual Turn-2 answers, both arms have
  113/117 = 96.58% accuracy. Their answers agree on 115/117 and differ on
  two: one gold rescue and one gold degradation.
- Overall correctness transitions are 112 both correct, 4 both
  wrong/unparsed, 11 rescued by gold, and 1 degraded by gold. Ten of the
  11 rescues are missing-predicted-graph coverage cases; the remaining
  paired rescue is offset by the paired degradation. Thus the net observed
  gain is attributable to Turn-1 coverage, while gold Turn 2 still has
  5/128 errors.
- Turn-1 bookkeeping: 117/128 graphs were well formed under the experiment
  validator, 97/128 exactly matched the normalized gold graph, and 31/128
  met the predeclared construction-error definition.
- On paired 117, predicted YES P/R/F1 is
  97.22/92.11/94.59%; gold YES P/R/F1 is
  94.74/94.74/94.74%.

These are descriptive n=128 results for one model and seed, not a
cross-task or multi-seed claim. The frozen set contains benchmark item 984,
whose official YES label conflicts with the independent MEC solver's NO.
The validator therefore preserves the official-label result and also stores
the exclusion sensitivity view; it does not silently relabel the item.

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
- Status at 18:36: `RUNNING`; the locked Qwen3.5-27B revision and all 11
  weight shards loaded successfully; engine initialization completed with
  50.22 GiB model memory and 11.69 GiB KV cache. The complete 16-record
  smoke produced `smoke_records.json` and froze the 128-record tier before
  answer metrics were inspected; the full-tier stage is still running.
  The runner had been alive for approximately 6 hours 27 minutes, and no
  terminal `results.json` was present. The Ray log does not expose reliable
  per-record progress, so no record-completion count is inferred
- Physical observation at 18:35: approximately 69.6 GiB allocated and 83%
  GPU utilization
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
The measured smoke elapsed time, including model load and all smoke arms, is
9,207.76 seconds. Its frozen p95 batch-normalized estimate gives a
deliberately conservative 111,393-second bound for the n=128 tier. That
bound is much wider than the earlier 14–22 hour provisional range because
several 16,384-token generations are unusually long. It is an upper planning
  bound rather than a completion prediction; the live run is kept because
  stopping it would discard non-checkpointed full-tier computation. The
  same 16-record smoke took 2,542.90 seconds on the validated Nextron TP=2
  run versus 9,207.76 seconds on this TP=1 eager A100 run, so the observed
  3.62× ratio is a combined hardware/parallelism/runtime effect rather than
  a pure A100-versus-RTX hardware comparison.

## Independent Nextron seed-62 replication

After the validated seed-42 run released Nextron, both RTX 6000 Ada cards
were reassigned to a third frozen n=128 decomposition:

- seed 62, TP=2, temperature 0.6, top-p 0.95;
- exact same frozen 128-ID order and tier hash as seed 42;
- exact same dataset, oracle, immutable model revision, runner and pipeline
  hashes as the validated seed-42 protocol;
- launched at 2026-07-26 16:49 Europe/Paris;
- both GPUs passed the start gate with the model engine present and about
  26.1 GiB allocated on each card;
- at 17:18, a second read-only SSH check found the original controller TCP
  closed and its last heartbeat at 17:03. The Python runner itself survived,
  had been reparented to PID 1, and was still healthy: both GPUs were at
  100% utilization with 44,440/49,140 MiB used, the exact runner PID and
  command remained present, and the runner log continued to grow;
- because the original parent shell can no longer supply a directly observed
  exit status or final tar, a separate read-only salvage supervisor now
  waits for the existing PID to end naturally. It neither signals nor
  restarts the runner. It will stream the required terminal artifacts,
  runner log, and an explicit transport-salvage manifest to a distinct tar.
- at 18:36, the same runner PID remained alive after approximately 1 hour
  47 minutes; both GPUs were still at 100% utilization with 44,440/49,140
  MiB used. The observed runner log grew from 43,991 to 44,929 bytes over
  the preceding minutes. Three nonterminal output files were present, but
  the required terminal artifact set was not yet complete.

The launch contract is
`nextron_seed62_tp2_n128.launch.json`. This run is not mixed into the TP=1
H100 full-seed matrix and does not repeat any of its 24 logical shard keys.
It remains execution evidence while running. The preferred primary path
still requires runner exit code 0. If only the salvage path completes, the
result can be retained only with explicit
`direct_runner_exit_status_available=false` provenance, safe archive
extraction, all four terminal artifacts, exact-ID/hash checks, and a clean
independent n=128 validator. Such a result must not be described as
direct-exit-validated.

## Automatic result collection and validation

A 60-second read-only collector is active for all three n=128 replications:

- collector: `scripts/watch_gold_cpdag_runs_20260726.py`
- focused tests: `tests/test_watch_gold_cpdag_runs_20260726.py` (16 tests)
- live state:
  `collected/live_gold_collection_status.json`
- canonical destinations:
  `collected/nextron_seed42/`, `collected/uat_a100_seed52/`, and
  `collected/nextron_seed62/`

The Nextron collectors do not extract a zero-byte or partial final tar. The
normal seed-62 path requires root `runner_exit_code.txt == 0` and a terminal
runner log before validation. Its separate transport-salvage fallback is
fail-closed on an exact observer manifest, required terminal artifacts,
runner log, frozen seed/TP/ID/hash contract, and the same independent
validator; its returned state preserves that the direct exit status is
unavailable. The UAT path performs only a fixed Ray
HTTP GET while the job is active and cannot submit, stop, or restart work.
Only after Ray reports `SUCCEEDED` with exit code zero may it stream a
read-only tar from the fixed output directory. All sources reject absolute
paths, `..`, links, devices, and duplicate tar members before any extraction.
A candidate is published atomically only after the independent n=128
validator confirms the exact frozen record order, dataset and oracle hashes,
model revision, summary bookkeeping, complete answers, and
`outcome_evidence=true`; an invalid candidate cannot overwrite a valid
canonical result.
