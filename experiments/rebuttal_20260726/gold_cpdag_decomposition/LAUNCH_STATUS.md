# Gold-CPDAG error-decomposition experiment

Last updated: 2026-07-27 07:11 Europe/Paris.

## Current verified snapshot

- The matched full-seed campaign is complete and documented separately:
  24/24 logical jobs are terminal, collected, and valid.
- Seed-52 gold decomposition has two independent racers. UAT A100
  `raysubmit_GoldA100S52V3` and UAT H100
  `raysubmit_GoldH100SpecS52V4` are both `RUNNING` with no fatal marker.
  Their Ray states were rechecked at 06:55. A read-only `runner.log` audit at
  07:11 counted 71/40 batch-start markers and reliable lower bounds of 70/39
  completed inference batches for A100/H100, respectively, out of at most 96
  batches before retries. These are model-batch progress indicators, not
  completed record counts or outcomes. Neither racer has terminal
  `results.json` evidence yet, and neither log contains a fatal marker.
- A 05:30 preterminal audit found that the original H100-only watcher did
  not symmetrically compare the A100/H100 native Ray terminal times and could
  therefore self-certify a late H100. That automatic winner path was disabled
  while both jobs were still `RUNNING`; it produced no canonical H100 output
  and no winner certificate. The generic A100 collector may still copy and
  validate a terminal artifact, but no seed-52 race winner may be certified
  until one shared, strict two-candidate selector compares independently valid
  terminal candidates. Neither job was stopped or modified.
  The fail-closed finding and replacement contract are preserved in
  `GOLD_SEED52_RACE_SELECTION_PRETERMINAL_AUDIT_20260727.md`.
- The two logical graph-only no-premise shards are being raced without
  combining duplicate work. Each shard contains exactly 288 tasks
  (96 triplets). The UAT-source shard-0 A100 remains `RUNNING`; at 07:10 it
  had a durable `periodic-0192` receipt and at least 208/288 completed raw
  tasks (72.2%), with no fatal marker. The shard-1 source A100 has now
  completed naturally, so three of the four frozen candidates are terminal.
  Both H100 racers have completed all 288 tasks and their 596-file final
  uploads. Shard 1 H100 reached native Ray `SUCCEEDED`/exit zero at
  `end_time=1785125144881`. Its exact terminal capture and artifact tar were
  preserved in the private evidence staging area with SHA-256
  `d8e3417befa9c7b98298e24cc2545b1aab9ceb4832fdb2c5c900ad5e5aec4593`
  and
  `afc58d11619b40096625dc69c1693065e63e1cd4e3900a489c7356d3c7bdeec5`.
  Shard 0 reached the same terminal state at
  `end_time=1785127392036`; its terminal/tar hashes are
  `fbd2017c51768633d8d573aa9bdee400dc4ca86d0afc89b63fa2663dfd201aae`
  and
  `6a4dc4d2ac28425e67e3eb6be915027064e7cdbf47e67aef38341d923c3d02c3`.
  The frozen strict collector did **not** certify either H100 candidate:
  local validation of both
  reported `manifest_not_exact_pinned_shard_derivation` and
  `resolved_local_model_attestation_failure`, so no shard winner exists and
  the A100 duplicates were not stopped.
  The shard-1 source A100 subsequently reached `SUCCEEDED`/exit zero at
  `end_time=1785127762096`; its terminal/tar hashes are
  `85ec6aa27cc36cdc4e65d2522e0c85115c9d088c939efa14fa47cc61c07b3f7b`
  and
  `00cd666fe00c000bdbd7b8b8703f5a2ab224f282ecc62c3504705ec40fc16935`.
  The unchanged collector reported the same two portability errors and again
  wrote no winner.
  A read-only audit independently established for all three terminal
  candidates that
  the only manifest differences are the two Ray-package absolute paths and
  their dependent global-manifest hash; replacing only those paths and
  recomputing that hash gives whole-manifest equality, and each portable
  model-attestation check has zero errors. This is therefore a collector
  portability defect rather than observed task, prompt, model, decoder, or
  shard drift, but a post-terminal validation-policy amendment must be
  explicit, symmetric across all four candidates, tested, and recorded
  before either candidate can be promoted. Details are frozen in
  `GRAPH_ONLY_TERMINAL_VALIDATION_PORTABILITY_AUDIT_20260727.md`.
  Only the first independently valid terminal candidate for each logical
  shard may be used.
- The seed-62 four-arm Turn-2 factorial is frozen as two disjoint 64-item
  shards with all four arms for an item on the same H100. Petko shard 1
  `raysubmit_Seed62T2FactPetko1V2` is `RUNNING`; 42/62 inference batches
  (168/248 prompts, 67.7%) are definitely complete,
  with no fatal error. The complete
  `predicted_graph__with_premise` arm is finished and the
  `predicted_graph__no_premise` arm is active. BLCR shard 0
  `raysubmit_Seed62T2FactBLCR0V2` automatically changed from `PENDING` to
  `RUNNING` after the graph-only shard-1 H100 released. At 06:10 it was
  executing on that exact H100 (`NVIDIA H100 80GB HBM3`, 73,630 MiB in use):
  the pinned 27B model was loaded, the frozen source/result hashes and runtime
  gate were present in the live command. At 07:10, eleven batches were
  definitely complete. No duplicate task was
  introduced. Superseded BLCR V1 remains a
  zero-log stale pending record and is excluded by its supersession audit.
  The runtime-only BLCR observation required by the prepared strict
  collection spec is now frozen before terminal log rotation. It records the
  observed vLLM 0.19.1 V1 engine, eager execution, disabled CUDA graphs and
  TP=1 without reading answers or metrics; its SHA-256 is
  `14c4043b709cff7125ea7719aaf3f8c76046bd164e06b5726ec847015dd116f8`.
- The released BLCR graph-only H100 is now running seed-62 factorial shard 0.
  The released UAT graph-only H100 is idle. A read-only inventory found no
  already-frozen, ready-to-submit, nonduplicate GPU experiment: every
  material lane is complete or already has an H100, while splitting or
  cloning either factorial shard would change the frozen protocol or restart
  duplicate work behind an existing racer. It is therefore not occupied
  merely to inflate the GPU count.
- Strict per-shard collection specifications, effective-runtime and S3-GET
  capture templates, and the exact two-shard merge runbook are now prepared.
  The focused validation suite passes 16/16 tests; the combined seed62,
  full-seed aggregator, and watcher suite passes 36/36 tests.
- A separate graph-only race collector pins the four candidate
  identities, both H100 launch hashes and both validator hashes, requires
  Ray `SUCCEEDED`/exit zero, safely extracts terminal captures, and selects
  the first independently valid terminal candidate per logical shard without
  reading outcome metrics. The independent timestamp/provenance audit has
  been closed before any terminal winner was certified: strict JSON rejects
  non-finite constants and duplicate keys, only native Ray epoch-millisecond
  integer `start_time`/`end_time` are accepted, and the schema-v2 winner
  certificate binds terminal capture, input tar, artifact tree, validation
  report, launches, validators, and the H100 amendment. Its focused suite
  passes 21/21 tests. The combined graph-only, seed62, full-seed and gold-race
  operational suite passes 81 tests plus 26 parameterized subtests; the sole
  warning is an intentional duplicate-ZIP negative fixture. A live dry
  collection before terminal transition reported all four candidates as
  pending. The first terminal capture is now fail-closed as described above
  and still certifies no winner. The collector has no submit, stop,
  credential, or remote-mutation path.

The following execution narrative was last fully refreshed at 02:02 and is
retained as historical launch/provenance detail; the snapshot above is
authoritative for current live status.

## Historical execution narrative (last fully refreshed at 02:02)

- UAT seed-52 A100 (`raysubmit_GoldA100S52V3`) remains `RUNNING`; no terminal
  n=128 artifact is yet available, so the collector correctly keeps it
  non-evidence. A progress-bar audit at 23:32 found 36/96 batch-start render
  markers. These were originally called completed batches, but
  `Rendering conversations ... 4/4` occurs before model generation and does
  not prove batch completion. The 96 maximum is
  128 records / batch size 4 × up to three model phases (Turn 1,
  predicted-graph Turn 2 and gold-graph Turn 2); predicted phases may be
  skipped when graph materialization fails, so this is a model-batch progress
  indicator, not 36 complete record batches. Batch durations are
  highly variable because some generations approach the long token cap, so
  the H100 race remains useful rather than redundant.
- Nextron seed-62 has completed and passed the same independent n=128
  validator through the predeclared transport-salvage path. Its provenance
  explicitly records `direct_runner_exit_status_available=false`; the exact
  frozen 128-ID order, terminal result set, hashes, answer completeness and
  metric bookkeeping all validated with zero errors.
- The separate no-premise valid-graph probe has now occupied the second UAT
  A100. Its v3 shard-0 job passed immutable-model, A100/TP1, eager-engine and
  compiler gates, completed engine warm-up, and entered actual prompt
  inference. This is not the gold no-premise 2×2 arm and is not mixed with
  the gold decomposition.
- The released UAT H100 now runs the fail-closed speculative duplicate
  `raysubmit_GoldH100SpecS52V4`. The gate was amended before live submission
  to admit the race once all not-yet-validated full-seed keys were uniquely
  `RUNNING`, with no invalid, unreachable, duplicated or unassigned keys.
  At submission the full-seed matrix was 21/24 and the exact three missing
  keys were independently running.
- The v4 H100/TP1 campaign, submission ID and S3 prefix are distinct from the
  A100 source. The 16-member frozen archive includes every import needed by
  the shared pipeline; local and UAT-head bytes both hash to
  `76f1ee65889958e8302010591b395e5c315b7186dba24248be346689f5667807`.
  The target worker's conda-forge GCC/G++ 11.4.0 paths are explicitly pinned
  and attested. The engine loaded all weights, passed Triton warm-up, and
  entered the first four-item generation batch; direct observation found
  67,100 MiB allocated on the H100.
- Two preserved pre-inference attempts explain the final v4 identity. v2
  omitted transitive `src` imports from its minimal package; v3 then exposed
  the newly released worker's missing default C compiler. Both exited before
  any model outcome and retained distinct S3 audit prefixes. v4 fixed both
  environmental issues before its first outcome.
- A dedicated read-only H100 collector was initially deployed to watch Ray
  status, stream fixed v4 output after `SUCCEEDED`/exit zero and apply the
  existing gold validator. The later preterminal audit above supersedes its
  winner-certificate path: the H100-only selector is disabled and cannot be
  used to authorize a loser stop.
- At the last direct race snapshot, both v4 H100 and v3 A100 jobs remained
  `RUNNING` with zero error markers. The render-start counters were 3 H100
  batches versus 42 A100 batches. The H100 had completed
  model load/warm-up and entered real inference; these counters are not
  comparable wall-clock percentages because they started at different times
  and may skip different phases.
- A matched Nextron seed-62 no-premise Turn-2 follow-up was prepared but
  **not launched**. It has since been superseded by the two-shard H100
  four-arm factorial described in the current snapshot; the Nextron package
  remains preparation evidence only.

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
- Status at 21:38: `RUNNING`; the locked Qwen3.5-27B revision and all 11
  weight shards loaded successfully; engine initialization completed with
  50.22 GiB model memory and 11.69 GiB KV cache. The complete 16-record
  smoke produced `smoke_records.json` and froze the 128-record tier before
  answer metrics were inspected; the full-tier stage is still running.
  The runner had been alive for approximately 9 hours 29 minutes, and no
  terminal `results.json` was present. The Ray log does not expose reliable
  per-record progress, so no record-completion count is inferred
- Physical observation at 21:38: 69,555 MiB allocated and 37% GPU
  utilization. This instantaneous utilization is not converted into a
  completion estimate because the long generations are bursty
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
- at 21:41, the salvage observer still found the same run alive. The runner
  log had grown to 72,853 bytes and the observer heartbeat was current.
  Three nonterminal output files remained present; neither `results.json`
  nor the complete terminal artifact set was available, so no metrics were
  collected or cited. The run had been active for approximately 4 hours
  52 minutes.

The launch contract is
`nextron_seed62_tp2_n128.launch.json`. This run is not mixed into the TP=1
H100 full-seed matrix and does not repeat any of its 24 logical shard keys.
The predeclared salvage path completed at 23:18 UTC. Safe archive extraction,
all four terminal artifacts, exact-ID/hash checks and the independent n=128
validator passed; the canonical result is
`collected/nextron_seed62/`. It must still be described as transport-salvage
validated rather than direct-exit validated.

### Validated seed-62 n=128 result

- Predicted-graph coverage: 122/128 = 95.31%; gold-graph coverage:
  128/128 = 100%.
- Predicted graph: 92.97% all-record accuracy, 97.54% parsed-only accuracy,
  parsed-only YES precision/recall/F1 = 97.50% / 95.12% / 96.30%.
- Gold graph: 96.88% all-record accuracy, 96.88% parsed-only accuracy,
  parsed-only YES precision/recall/F1 = 97.50% / 92.86% / 95.12%.
- The runner's fail-closed predicted-class P/R/F1 treats six missing
  predicted-graph answers as synthetic classification errors and is not an
  ordinary parsed-answer metric; it is therefore not used here.
- All-record gold-minus-predicted accuracy: +3.91 percentage points.
- Decomposition counts: 23 Turn-1 construction errors, 9 predicted-graph
  Turn-2 errors, 4 gold-graph Turn-2 errors, with one overlapping
  construction/gold-Turn-2 error.
- Interpretation guard: this is a second frozen descriptive replication.
  The gain is primarily reliable graph materialization/coverage; among the
  already parsed predicted answers, accuracy is near ceiling and is not
  improved by substituting the gold graph.

## Automatic result collection and validation

A read-only generic collector is active for the two completed Nextron caches
and the running A100 seed-52 candidate:

- collector: `scripts/watch_gold_cpdag_runs_20260726.py`
- focused tests: `tests/test_watch_gold_cpdag_runs_20260726.py` (16 tests)
- live state:
  `collected/live_gold_collection_status.json`
- canonical destinations:
  `collected/nextron_seed42/`, `collected/uat_a100_seed52/`, and
  `collected/nextron_seed62/`

The no-premise Turn-2 follow-up is intentionally gated on the seed-52 A100
source becoming canonical. The current seed-42 TP=2 result is useful only as
a source/parser preflight: running its no-premise arm on the spare UAT A100
would confound graph/premise removal with TP=2-to-TP=1 and
RTX-6000-Ada-to-A100 changes. Once `collected/uat_a100_seed52/` validates,
the follow-up will reuse that exact seed-52 source on the same A100/eager/TP1
hardware lane.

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

The original H100-only collector is retained for audit because its job ID,
worker, hardware declaration and exit attestation differ from the A100
source:

- collector: `scripts/watch_gold_cpdag_h100_race_20260727.py`;
- focused tests: `tests/test_watch_gold_cpdag_h100_race_20260727.py`;
- live state: `collected/live_h100_race_collection_status.json`;
- canonical destination: `collected/uat_h100_seed52_v4/`;
- winner certificate:
  `collected/uat_h100_seed52_v4_winner_validation.json`.

The H100 collector has no Ray mutation path, but its winner path is
**disabled**. The preterminal audit established that it never observes the
A100 terminal record and therefore cannot enforce first-valid-terminal
ordering; the A100 also lacks a symmetric race-certificate path. No
`uat_h100_seed52_v4_winner_validation.json` exists. A replacement must bind
strict raw Ray terminal captures for both exact submission IDs, independently
validate both artifact trees, and select only by native terminal time before
any loser-stop authorization can be considered.

## Shared Gold selector and live progress at 2026-07-27 08:08 CEST

The required symmetric replacement is implemented and active:

- immutable evidence core:
  `scripts/rebuttal_terminal_evidence_20260727.py`;
- exact terminal observer:
  `scripts/capture_rebuttal_ray_terminal_20260727.py`;
- read-only remote-tree proof and tar admission:
  `scripts/admit_rebuttal_kubectl_tar_20260727.py`;
- closed two-candidate selector:
  `scripts/collect_gold_cpdag_seed52_race_20260727.py`;
- offline operational finalizer:
  `scripts/finalize_gold_cpdag_seed52_20260727.py`.

The finalizer requires terminal and tar admissions for both
`raysubmit_GoldA100S52V3` and `raysubmit_GoldH100SpecS52V4`. It validates both
complete artifact trees with the common n=128 validator before selecting
`min(end_time_ms, submission_id)`. It cannot inspect outcome metrics to select
a candidate, and automatic loser stopping is disabled.

The exact worker logs show approximately 76/96 completed inference batches
for the A100 candidate and 53/96 for the H100 candidate. Both exact Ray jobs
remain `RUNNING`, with no observed terminal error or OOM. Their recent rates
put both candidates roughly three to four hours from completion; terminal
capture, tar proof and validation are expected to add less than one hour.

The shared evidence, selector and finalizer paths pass their focused and
combined tests. The legacy asymmetric watcher and its loser-stop authorizer
now return an unconditional disabled result and have no Ray mutation path.

## 2026-07-27 08:52 CEST terminal update

Petko factorial shard 1, `raysubmit_Seed62T2FactPetko1V2`, reached native Ray
`SUCCEEDED` with driver exit zero at `end_time_ms=1785134945331`. The shared
evidence path admitted its exact terminal capture and six-file tar. The
independent worker-side GET of the fixed
`s3_receipts/final.json` object also passed byte-for-byte consistency. Its
strict shard validator reports `shard_valid=true` and no validation errors.
The metadata-contract whitespace-only collector defect discovered before
artifact extraction is documented and symmetrically corrected in
`SEED62_FINALIZER_METADATA_SERIALIZATION_AMENDMENT_20260727.md`. The
seed-62 exact merge remains closed while BLCR shard 0 is running at about
31/64 inference batches.

The two Gold seed-52 racers remain `RUNNING`, at approximately A100 78/96 and
H100 58/96 inference batches. Graph-only shard-0 A100 also remains `RUNNING`
at 240/288 raw tasks; a direct GPU check found an active process with about
65 GiB allocated, so the temporary flat progress counter is not treated as a
failure.
