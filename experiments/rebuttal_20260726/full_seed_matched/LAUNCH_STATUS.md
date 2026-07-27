# Qwen3.5-27B full-seed matched campaign

Last updated: 2026-07-27 03:55 Europe/Paris.

## Final validated snapshot at 03:55 Europe/Paris

- The authoritative read-only watcher reports **24/24 succeeded and valid**,
  with zero pending, invalid or unreachable jobs. Every canonical shard has
  Ray exit code zero, a complete compact-prediction payload, frozen-row
  reconstruction, binary predictions, pinned model/data/runtime checks and an
  error-free final S3 receipt.
- The final aggregate covers exactly 1,162 IDs in each of the six
  method/seed arms. It reports `outcome_evidence=true`, `missing_keys=[]`,
  `invalid_keys=[]` and `validation_errors=[]`.
- Accuracy for baseline → structured is:
  seed 42, 92.59897% → 96.12737% (+3.52840 pp);
  seed 52, 94.49225% → 95.35284% (+0.86059 pp);
  seed 62, 93.54561% → 95.95525% (+2.40964 pp).
- Across the three seeds, accuracy is 93.54561% ± 0.94664% versus
  95.81182% ± 0.40670%; the paired gain is **+2.26621 ± 1.33968 pp**
  (mean ± sample SD). YES F1 is 77.47722% ± 3.23389% versus
  86.47815% ± 1.35949%, a paired gain of **+9.00093 ± 4.55739 pp**.
- Per-seed structured-only/baseline-only correct counts are 60/19,
  32/22 and 49/21; exact McNemar p values are 4.19e-6, 0.2203 and
  0.00109. The three gains are directionally positive, while a seed-level
  df=2 accuracy interval remains wide: [-1.06,+5.59] pp, p=0.099.
- The aggregate initially failed closed because its duplicated authoritative
  job map still named the two superseded seed-62 source IDs. The map is now
  synchronized exactly with the watcher replacements
  `raysubmit_Q35H100RECB62S00V15` and
  `raysubmit_Q35H100REC62S03V16`; the watcher/aggregator ID sets are equal at
  24, and 20 focused tests pass.
- The last UAT job
  `raysubmit_Q35H100REC62S03V16` has n=291, accuracy 95.87629%, YES
  precision/recall/F1 80.55556/85.29412/82.85714%, and confusion
  TN/FP/FN/TP = 250/7/5/29. Its H100 reservation ended at Ray success. A
  physical observation found 0% utilization and 4 MiB, but Ray still reported
  aggregate GPU demand; it is therefore not claimed as scheduler-available.

Authoritative final files:

- `collected/live_collection_status.json`;
- `collected/full_seed_aggregate_status.json`;
- `collected/uat/raysubmit_Q35H100REC62S03V16/`.

## Historical validated snapshot at 02:02 Europe/Paris

- The read-only collector now reports **21/24 valid**, zero invalid or
  unreachable jobs, and three running logical keys. Every one of the 24
  frozen keys is now either validated or owned by exactly one authoritative
  H100 job; there is no unassigned full-seed gap.
- The last live watcher query at 01:59 found all three tail jobs still
  `RUNNING`, with no `FINAL` error marker:
  baseline seed-62 shard-00 on BLCR had reached the 257--272/290 batch;
  structured seed-62 shard-03 on UAT had reached 241--256/291 in its graph
  stage and still requires its answer stage; structured seed-62 shard-01 on
  Petko had reached 161--176/290 in its answer stage. Conditional planning
  estimates are approximately 15--30 minutes, 1.5--2.5 hours and 50--70
  minutes, respectively; these are live throughput estimates, not evidence
  or completion claims.
- Baseline seed-52 shard-00 and structured seed-52 shard-03 additionally
  completed with exit code zero, complete frozen-row reconstruction and
  error-free final S3 receipts. Their accuracies are 94.48276% (274/290)
  and 96.56357% (281/291), with YES F1 81.81818% and 84.84848%.
  They are hash-chained in
  `collected/validation_manifest_20260726T2310Z.json`.
- Baseline and structured seed 42 are the first complete matched pair.
  Baseline has 92.59897% accuracy and 74.55621% YES F1; structured has
  96.12737% accuracy and 87.39496% YES F1. The paired accuracy delta is
  +3.52840 percentage points, with 60 structured-only-correct versus 19
  baseline-only-correct cases and exact McNemar p=0.000004194. This is a
  validated single-seed intermediate result; the three-seed aggregate remains
  `outcome_evidence=false` until all 24 shards validate.
- Structured seed-42 shard-00 and baseline seed-52 shard-03 newly completed
  with exit code zero, complete frozen-row reconstruction and error-free final
  S3 receipts. Their accuracies are 96.89655% (281/290) and 95.53265%
  (278/291), respectively. They are hash-chained in
  `collected/validation_manifest_20260726T2233Z.json`.
- Petko baseline seed 62 shard 01 has additionally completed with exit code
  zero, complete frozen-row reconstruction and an error-free final S3 receipt:
  93.79310% accuracy, 80.00000% YES F1, 87.80488% YES precision and
  73.46939% YES recall over 290 frozen rows. It is hash-chained in
  `collected/validation_manifest_20260726T2130Z.json`, bringing the cumulative
  validated count from 16 to 17. Its same-card successor, structured seed 62
  shard 01, immediately entered `RUNNING`; this Petko H100 is therefore not
  free.
- Two earlier baseline shards completed with exit code zero, complete
  frozen-row reconstruction and error-free final S3 receipts:
  baseline seed 62 shard 02 obtained 93.12715% accuracy and 77.27273% YES F1;
  baseline seed 42 shard 03 obtained 93.47079% accuracy and 71.64179% YES F1.
  They are hash-chained in
  `collected/validation_manifest_20260726T2038Z.json`, bringing the cumulative
  validated count from 14 to 16.
- The H100 released by baseline seed 42 shard 03 was physically idle at
  0%/1 MiB before `baseline_enhanced:52:0` was submitted as the unique
  replacement `raysubmit_Q35H100RECB52S00V13`. Its remote package SHA-256 is
  `778b0f285ab530ebf868d6b47f015ffd288a33f314f1bbeb63ed28169d0185db`;
  the requested Ray ID did not exist before submission. The new job is
  `RUNNING`, and direct observation shows the H100 at 100% utilization with
  approximately 73.4 GiB allocated.
- A third BLCR H100 was directly verified idle at 0% utilization and 1 MiB
  before assigning the arm-completing `baseline_enhanced:62:0` key. The first
  v14 attempt failed before any benchmark sample because that worker did not
  contain the Cornetto-specific compiler path; its S3 restore listed zero
  files and only an attestation/failure log was written. A separate v15
  campaign was submitted only after v14 was terminal `FAILED`, the new Ray
  ID was absent, the new S3 prefix was empty, and `/usr/bin/gcc` plus
  `/usr/bin/g++` 11.4.0 were verified on that worker. v15 preserves the
  immutable package, model, data, H100 class and inference settings. It is
  now `RUNNING`, and the H100 is at 100% utilization with about 73.4 GiB
  allocated.
- The newly released UAT H100 was verified at 0% utilization/1 MiB, with Ray
  logical capacity available, an empty new S3 prefix, an absent requested Ray
  ID, the exact immutable package hash, and GCC/G++ 11.4.0. It now runs the
  formerly failed `structured_enhanced:62:3` key as
  `raysubmit_Q35H100REC62S03V16`. The job has loaded all 291 frozen rows,
  entered its first inference batch, emitted an error-free periodic S3
  receipt, and drives the H100 at 100% utilization. The source remains a
  zero-log, no-driver, pre-inference terminal failure; no key is duplicated.
- Three full-seed H100 jobs are executing: one on BLCR, one on UAT and one on
  Petko. The remaining keys are baseline seed-62 shard-00, structured
  seed-62 shard-03 and structured seed-62 shard-01. BLCR exposes physically
  idle H100s, but Ray reports their logical capacity reserved/used by other
  work, so they are not treated as schedulable.
  The authoritative watcher maps both v15 and v16 recoveries exclusively; 22
  focused watcher/aggregator/guard tests pass.
- The H100 released by completed structured seed-52 shard-03 was assigned to
  the user-authorized gold seed-52 race because all three remaining full-seed
  keys were already uniquely `RUNNING`. The frozen v4 H100 candidate
  `raysubmit_GoldH100SpecS52V4` now runs on UAT worker `ck5dk`; it passed
  explicit GCC/G++ 11.4, model-load, Triton warm-up and first-generation
  gates. The A100 source continues in parallel. The racers have distinct
  submission IDs, campaigns and S3 prefixes; neither can be stopped until a
  complete exit-zero result independently validates.

## Authoritative campaign

- Campaign: `qwen35-attested-fullid-fc05daec-20260726-v3-blcr-head`
- Original cluster: BLCR Ray (`demo-nmlp-3cs`)
- Shard-00 H100 state on BLCR: 6/6 accepted; 2 succeeded, 4 pending,
  0 failed. The seed-42 baseline and seed-62 structured shards both completed
  all 290 records, passed local reconstruction checks, and ended with an
  error-free final S3 sync.
- The 12 shard-01/02 H100 source submissions received successful stop
  requests while still pending on BLCR and were migrated as a balanced block
  to the two newly released UAT H100s.
- The corrected UAT H100 jobs remained 12/12 pending behind an external
  three-GPU placement group and produced no samples. At 10:43, after a new
  Petko H100 was proven available, all 12 exact UAT IDs received stop
  requests and were superseded as a balanced block.
- Petko H100 state: one NVIDIA H100 80GB worker is active. Shard-01
  seed-42 baseline/structured and seed-52 baseline have completed and passed
  local reconstruction and final S3 checks. Seed-52 structured is running;
  the seed-62 baseline/structured pair remains pending while the other
  requested workers wait for physical GPUs.
- The six shard-03 A100 jobs were stopped while still pending on BLCR and
  migrated to UAT as a balanced block.
- The UAT A100 block was subsequently superseded as a balanced block after
  six H100 replacements were accepted on BLCR. All six exact A100
  submissions are now `STOPPED`; the partial checkpoints from the one job
  that had started are non-authoritative and excluded from aggregation.
- Authoritative shard-03 H100 state on BLCR: 6/6 accepted under campaign
  `qwen35-attested-fullid-fc05daec-20260726-v5c-blcr-h100-shard03`;
  seed-42 structured and seed-62 baseline have completed and passed the
  strict gates; the other four remain pending behind the currently running
  BLCR shard-00 successor.
- At 14:00 two newly released UAT H100s passed the physical-idle, compiler,
  runtime, immutable-model, frozen-data, and empty-S3-prefix gates. The exact
  still-pending Petko seed-42 shard-02 baseline/structured pair received
  successful stop requests and was migrated as a matched pair. The new jobs
  are `raysubmit_syp6HBdE9n6Jz3LG` (baseline) and
  `raysubmit_qmijcw6vv3A6X6XK` (structured); both are running and the
  superseded Petko IDs are excluded from the authoritative 24-key map.
- Composite logical state at 21:41: 24 unique shard jobs; 14 completed and
  independently valid, 5 running, 1 resource-pending, and 4 failed source
  attempts awaiting one-for-one H100 replacement. All four failures occurred
  before inference because their Ray `JobSupervisor` resource wait expired;
  they produced no authoritative predictions. The replacement map contains
  one active submission per logical key and no duplicated full-seed work.
- At the 15:00 progress check, the latest visible logs place the BLCR
  shard-03 seed-42 structured job in Turn 2 batch 161–176/291 and the Petko
  shard-01 seed-42 structured job in Turn 2 batch 113–128/290. The UAT
  seed-42 shard-02 baseline job had started answer batch 129–144/291, while
  the matched structured job had started Turn-1 batch 193–208/291. All four
  jobs remain healthy; every latest periodic S3 summary visible in the job
  logs reports zero errors.
- At 15:07, the still-pending Petko seed-52/62 shard-02
  baseline/structured jobs received successful stop requests and were
  requeued behind the two active UAT H100 lanes. All four source jobs were
  `PENDING` with no driver exit before the stop calls, and every stop
  endpoint returned `{"stopped": true}` before the first UAT replacement
  was submitted. The four UAT replacements are accepted and currently
  `PENDING`; they do not increase the current physical-GPU count, but can
  immediately succeed the running seed-42 pair when those two H100s are
  released. No model, data, runtime, or decoding setting changed.
- At 15:34, BLCR structured seed-42 shard-03 completed all 291 records,
  exited zero, and passed the final S3, rowwise frozen-label/complexity,
  binary-prediction, immutable-model and recomputed-metric checks. The
  released BLCR H100 immediately admitted baseline seed-62 shard-03. Its
  locked Torch 2.10.0+cu128, vLLM 0.19.1 and Transformers 5.8.0 runtime
  gate passed; its distinct S3 prefix restored zero prior files, so it is
  fresh non-duplicated work.
- At 15:50, Petko structured seed-42 shard-01 completed all 290 records and
  passed the same exit, final-S3, rowwise and attestation checks. The Petko
  H100 immediately admitted baseline seed-52 shard-01; its locked runtime
  and empty distinct S3 restore gate passed before inference.
- At 16:06, UAT baseline seed-42 shard-02 completed all 291 records and
  passed the same strict checks, including the final `success_final` S3
  receipt with zero errors. The released UAT H100 immediately admitted
  baseline seed-52 shard-02. Its locked runtime gate passed and its distinct
  S3 prefix restored zero files, so it is fresh, non-duplicated work.
- At 16:54, UAT structured seed-42 shard-02 completed all 291 records,
  exited zero, and passed the rowwise frozen-input, binary-answer,
  recomputed-metric, immutable-model and final `success_final` S3 checks.
  The released UAT H100 immediately admitted structured seed-52 shard-02;
  its paired baseline seed-52 shard-02 job is already running on the other
  UAT H100. The authoritative matrix therefore remains balanced and
  contains no duplicated logical key.
- At 17:36, BLCR baseline seed-62 shard-03 completed all 291 records,
  exited zero, and passed the frozen-input rowwise reconstruction,
  binary-answer, recomputed-metric, immutable-model and final
  `success_final` S3 checks. Its cumulative validation manifest is
  `collected/validation_manifest_20260726T1541Z.json`. The released BLCR
  H100 immediately admitted structured seed-52 shard-00
  (`raysubmit_sWRGVKzbmd7ZVAfR`); its locked runtime gate passed, its
  distinct S3 prefix restored zero files, and inference began without
  duplicating an existing logical key.
- At 17:52, Petko baseline seed-52 shard-01 completed all 290 records,
  exited zero, and passed rowwise frozen-input reconstruction, binary-answer,
  recomputed-metric, immutable-model and final `success_final` S3 checks.
  The released H100 immediately admitted the matched structured seed-52
  shard-01 job (`raysubmit_frHdBq6wFJCxTAcQ`), whose runtime and empty
  restore gates passed.
- At 18:09, UAT baseline seed-52 shard-02 completed all 291 records and
  passed the same strict gates. Its cumulative validation manifest is
  `collected/validation_manifest_20260726T1611Z.json`. The released H100
  admitted structured seed-62 shard-02
  (`raysubmit_ueQuJK5pTbq1x1fb`); Torch 2.10.0+cu128, vLLM 0.19.1 and
  Transformers 5.8.0 matched the runtime lock, and its distinct S3 prefix
  restored zero prior files.
- At 18:36, all four active H100 jobs remained healthy and in Turn 1.
  Conservative completed-batch boundaries were BLCR structured seed-52
  shard-00 at 176/290, Petko structured seed-52 shard-01 at 112/290, UAT
  structured seed-52 shard-02 at 272/291, and UAT structured seed-62
  shard-02 at 64/291. Their latest periodic S3 summaries reported zero
  errors, and filtered logs contained no fatal exception, traceback, or
  OOM marker. These are execution-progress observations, not partial
  outcome evidence. Based on the observed 5–7 minute Turn-1 batch cadence
  and completed structured-job wall times, the lane-specific remaining
  intervals are approximately 1–5.5 hours, with Turn-2 output length as the
  main uncertainty.
- At 18:40, UAT structured seed-52 shard-02 completed all 291 Turn-1 graph
  generations and entered `Generating final answers`. By 18:44 it had
  started Turn-2 batch 33–48/291, conservatively confirming 32 completed
  Turn-2 answers. No fatal marker was present. This phase transition does
  not change the 10-valid/4-running/10-pending outcome boundary.
- At 20:03, that UAT structured seed-52 shard-02 job
  (`raysubmit_bah67x46QGw1gRYA`) completed all 291 records, exited zero,
  and passed independent frozen-row reconstruction, binary-prediction,
  immutable-model, recomputed-metric, and final `success_final` S3 checks.
  It produced 271/291 correct predictions (93.1271% accuracy), with
  YES precision/recall/F1 78.43/81.63/80.00%. Its hash-linked cumulative
  manifest is `collected/validation_manifest_20260726T1812Z.json`. The
  released UAT H100 was immediately taken by canonical baseline seed-62
  shard-02 (`raysubmit_brip1ACFQZ3F9vjD`), so no idle H100 interval or
  duplicate submission was created. The current boundary is therefore
  11 valid, 4 running, 9 pending, 0 invalid, and still no complete arm.
- At 20:42, BLCR structured seed-52 shard-00
  (`raysubmit_sWRGVKzbmd7ZVAfR`) completed all 290 records, exited zero, and
  passed the frozen-row, binary-prediction, metric-recomputation,
  immutable-model and final-S3 gates. It achieved 95.8621% accuracy and
  87.50% YES precision/recall/F1. The newly released BLCR H100 was assigned
  only after exact-key and empty-prefix checks to the failed
  structured seed-42 shard-00 successor
  (`raysubmit_Q35H100REC42S00V10`). The replacement preserves the frozen
  shard, model revision, H100 hardware class, runtime and decoding settings.
- At 21:22, Petko structured seed-52 shard-01
  (`raysubmit_frHdBq6wFJCxTAcQ`) and UAT structured seed-62 shard-02
  (`raysubmit_ueQuJK5pTbq1x1fb`) both completed and independently validated.
  Their accuracies were respectively 95.8621% and 94.5017%, with YES
  precision/recall/F1 89.36/85.71/87.50% and 82.35/85.71/84.00%.
  Petko immediately admitted its already queued baseline seed-62 shard-01.
- The H100 released by the UAT completion was proven physically idle before
  a second one-for-one recovery was submitted. At 21:29,
  `raysubmit_Q35H100REC52S03V11` began structured seed-52 shard-03 on UAT.
  Its source `raysubmit_Q35H100S03V5CS52` had failed during the pre-inference
  resource wait with zero logs. The replacement uses a hash-matched remote
  Ray package, a previously empty S3 prefix, the same immutable inputs and
  H100 settings, and is now running at 100% GPU utilization. By 21:38 it had
  completed the first 32 Turn-1 records and entered batch 33–48/291.
- The read-only collector reports 14/24 valid at 21:41. Five full-seed H100
  jobs are actively computing: BLCR structured seed-42 shard-00 and baseline
  seed-42 shard-03; UAT structured seed-52 shard-03 and baseline seed-62
  shard-02; and Petko baseline seed-62 shard-01. Petko structured seed-62
  shard-01 is the sole resource-pending authoritative job. No complete
  method/seed arm is reported until all four frozen shards for that arm pass
  validation.
  The three most recent completions and every artifact SHA-256 are chained
  to the preceding 11-job evidence in
  `collected/validation_manifest_20260726T1944Z.json`.
- Matrix: seeds 42/52/62 × `baseline_enhanced`/`structured_enhanced`
  × four weighted shards
- Hardware mapping for every full-seed arm: all four shards request H100.
  Cluster placement differs by shard, but model revision, software runtime,
  decoding settings, and the mapping are identical across methods and seeds.
- Model: `Qwen/Qwen3.5-27B`
- Immutable revision:
  `fc05daec18b0a78c049392ed2e771dde82bdf654`
- Full dataset SHA-256:
  `c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be`
- Runtime lock: Python 3.11, vLLM 0.19.1, Transformers 5.8.0 and cu128.
  The legacy `VLLM_USE_V1=0` environment request is recorded for parity, but
  vLLM 0.19.1 logs that this variable is unknown and initializes its V1
  engine; it must not be reported as an observed V0 execution.
- Durability: atomic per-sample checkpoints, strict S3 sync every 300 seconds

The authoritative per-job IDs and shard hashes are in
`qwen35-attested-fullid-fc05daec-20260726-v3-blcr-head.launch.json`.
The superseded replacement A100 submission IDs and their BLCR source IDs are
retained for audit in
`qwen35-attested-fullid-fc05daec-20260726-v3-uat-a100-eagerfix1.launch.json`.
The corrected replacement H100 submission IDs and their BLCR source IDs are
in
`qwen35-attested-fullid-fc05daec-20260726-v3-uat-h100-gccfix1.launch.json`.
The Petko replacement campaign, including the superseded UAT submission ID
for every migrated key, is recorded incrementally in
`qwen35-attested-fullid-fc05daec-20260726-v4b-petko-h100.launch.json`.
The authoritative six-job shard-03 H100 replacement manifest is
`qwen35-attested-fullid-fc05daec-20260726-v5c-blcr-h100-shard03.launch.json`.
The preceding local `v5` and `v5b` upload attempts created no Ray submission
IDs and no remote jobs; they are retained only as client-side diagnostics.
The active failed-key recovery manifests are
`qwen35-attested-fullid-fc05daec-20260726-v10-blcr-h100-failed-recovery-s42s00.failed-h100-replacement.launch.json`
,
`qwen35-attested-fullid-fc05daec-20260726-v11-uat-h100-failed-recovery-s52s03.failed-h100-replacement.launch.json`,
`qwen35-attested-fullid-fc05daec-20260726-v12-uat-h100-failed-recovery-b52s03.failed-h100-replacement.launch.json`,
and
`qwen35-attested-fullid-fc05daec-20260726-v13-blcr-h100-failed-recovery-b52s00.failed-h100-replacement.launch.json`.
They record the source failure phase, exact logical key, immutable hashes,
fresh campaign/prefix, submission ID, package transport and package SHA-256.

## Multi-cluster resource migration

At 08:04 Europe/Paris, BLCR had no idle GPU beyond the H100 already running
the campaign, while UAT had one idle A100. The shard-03 jobs use A100 for
every method and seed, so all six were migrated as a balanced block. By
08:18, both UAT H100s had also been released by Cornetto. Shards 01 and 02
use H100 for every method and seed, so all 12 were submitted as a second
balanced block. The UAT workers received the same mode-0600 credential file;
no secret was put in Ray runtime metadata. Each UAT campaign uses a distinct
S3 prefix and distinct experiment names to prevent collisions.

The first UAT attempts exposed an environment defect before usable samples
were generated: Triton reported `Failed to find C compiler`. Five A100 jobs
failed, one was stopped, and all 12 H100 jobs failed during engine
initialization. These attempts are non-authoritative. GCC/G++ 11.4 from the
same conda-forge toolchain is now present at the same path on all four UAT
workers; a minimal C program compiled and ran successfully on every worker.
The corrected campaigns explicitly set absolute `CC` and `CXX` paths.

The A100 `gccfix1` campaign then exposed a second pre-inference defect:
vLLM CUDA-graph profiling exhausted the 80 GiB card by 34 MiB to 1.53 GiB.
Reducing the utilization target alone did not change the transient graph
allocation. Those attempts produced no usable samples and are
non-authoritative. The later `eagerfix1` A100 campaign applied the
same hardware override to every method and seed: utilization 0.80 and
`enforce_eager=True`. Its engine log confirms compilation mode and CUDA
graphs are disabled, model memory is 50.22 GiB, available KV cache is
11.7 GiB, and inference began successfully. It was then deliberately stopped
as a complete six-job block only after the matched H100 replacement block was
accepted. No partial A100 output is part of the authoritative full-seed
matrix.

After Cornetto released the H100s, a read-only Ray ownership audit found that
another running submission, `raysubmit_1AbkwXbZgEW3Qr4f`
(`stage1_stage2_stage3_stage4_boucle2.py`), owns a detached three-GPU
placement group with three live `RayTrainWorker` actors. It is not part of
this project and was not stopped. The corrected H100 jobs therefore remain
queued until those resources are legitimately released. A leaked
`JobSupervisor` belonging to our failed A100 submission
`raysubmit_6u4XUfzY51qWcf57` was identified by exact actor name and killed
without touching the external placement group, releasing the fourth GPU for
the corrected A100 lane.

Ray 2.39 leaves resource-pending source submissions displayed as `PENDING`
after its stop endpoint returns `{"stopped": true}`; it cannot transition the
driver to `STOPPED` until the pending driver is scheduled. The replacement
manifests preserve every source submission ID, and the BLCR source queue will
be monitored when its current H100 job releases the resource. These source
entries are excluded from the 24-job composite count.

At 18:45 an exact-ID audit of the 18 superseded H100 submissions found six
already `STOPPED` and twelve still displayed as `PENDING`; all twelve had no
driver. Reissued stop requests returned `{"stopped": true}` for every
remaining pending ID. A 30-second local guard now observes only this immutable
18-ID allowlist and reissues stop for an entry only while it is `PENDING` or
`RUNNING`. Its first enforced pass recorded 18/18 reachable, 0 drivers,
12/12 accepted stop requests, and 0 errors. It cannot enumerate or act on
authoritative jobs or external projects.

The 18 stale, non-authoritative H100 jobs from the UAT `v1` routing incident
and the completed-purpose BLCR credential diagnostic were stopped. The
full-seed campaign currently uses one BLCR H100, one Petko H100, and two UAT
H100s. A UAT A100 performs the distinct seed-52 gold-CPDAG decomposition,
not a duplicate full-seed shard. The remaining external UAT placement-group
GPU and other BLCR projects were left untouched.

## Petko GPU expansion at 10:47 Europe/Paris

The new `petko-image-test-cluster` initially had only a CPU head and zero GPU
workers. Its autoscaling configuration exposes four worker pods:

- two one-GPU workers;
- one two-GPU worker;
- one four-GPU worker.

Eight independent one-GPU resource bundles were requested so that all four
worker pods remain continuously eligible for scheduling. One single-GPU pod
was admitted and reports an NVIDIA H100 80GB HBM3 with 81,559 MiB and driver
550.144.03. The other single-, two-, and four-GPU pods are instantiated but
currently unscheduled. Kubernetes reports `Insufficient nvidia.com/gpu` for
all three; the multi-GPU pods additionally encounter memory or CPU pressure
on some nodes. They remain pending and will acquire resources when the
physical pool permits.

The active worker has `/usr/bin/gcc`, 1.6 TB free temporary storage, and the
same mode-0600 S3 environment file used by the other Qwen campaigns. The
credential file was transferred without printing its contents and its
SHA-256 matched at source, head, and worker:
`554f237847b936c17af40e2089f5ffc712bfa07db75700068496b3bdc794688c`.
The first formal Petko submission is
`raysubmit_Qr2tMzcpzqfHLcLY`.
It has completed dependency setup, verified the locked vLLM 0.19.1 /
Transformers 5.8.0 / Torch 2.10 cu128 runtime, validated the frozen model and
dataset hashes, and completed an error-free S3 restore check. The worker
reports approximately 57.5 GiB allocated on the H100 during model
initialization. Model initialization completed successfully, all 290 shard
records were loaded, Turn 1 completed all 290 records, and Turn 2 reached
batch 225–240 at the 12:27 check.
The other 11 Petko matrix jobs are now accepted and resource-pending in the
same manifest; Ray reports 11+ matching H100 demands. A two-second worker
watcher provisions and hash-checks the mode-0600 credential file on any new
Petko worker, while each queued job has a 900-second pre-inference credential
gate. Thus an admitted worker can begin safely without changing any model or
decoding setting.

An earlier client-side attempt under campaign suffix `v4-petko-h100` failed
to connect through the local port forward because sandbox networking was not
authorized. It received no Ray submission ID, started no remote process, and
produced no output. The distinct `v4b-petko-h100` campaign is authoritative.

## Resource saturation check at 21:41 Europe/Paris

- UAT has three project GPUs active: two H100s run baseline seed-62 shard-02
  and the new structured seed-52 shard-03 recovery, and one A100 runs the
  independent seed-52 gold-CPDAG decomposition. Direct `nvidia-smi`
  observations at 21:38 were respectively 100%/73,988 MiB,
  100%/75,172 MiB, and 37%/69,555 MiB. The second A100 was physically idle
  at 0%/1 MiB. It is intentionally not mixed into the frozen H100 full-seed
  matrix because doing so would introduce a hardware confound.
- BLCR has two project H100s active: baseline seed-42 shard-03 and the
  structured seed-42 shard-00 recovery. Other BLCR resources assigned to
  external projects are not counted or modified.
- Nextron's completed seed-42 gold run released both RTX 6000 Ada GPUs.
  They were immediately reassigned together, without overlapping any
  full-seed logical key, to the fixed n=128 gold seed-62 replication
  (TP=2). The original controller transport closed, but the same runner
  remained healthy after reparenting to PID 1. A read-only salvage
  supervisor now waits for terminal artifacts; no result is publishable
  until the strict provenance and independent-validation gates pass.
- Petko has one H100 running baseline seed-62 shard-01; its structured
  seed-62 successor remains queued. Three additional worker pods,
  representing seven GPUs, continue to request physical capacity.

At this checkpoint our experiments occupy eight GPUs: five H100s for the
full-seed campaign, one A100 for gold seed 52, and two RTX 6000 Ada GPUs for
gold seed 62. This is seven executing jobs because the Nextron gold job uses
TP=2. External placement groups are not counted as ours. The idle UAT A100
is reserved for the same-hardware no-premise Turn-2 follow-up only after the
current seed-52 gold source is complete and canonical. No duplicate
full-seed work is running.

The UAT migration is recorded in
`qwen35-attested-fullid-fc05daec-20260726-v6-uat-h100-reclaim-s02s42.launch.json`.
The companion
`qwen35-attested-fullid-fc05daec-20260726-v6-uat-h100-reclaim-s02s42.migration_audit.json`
preserves the exact superseded IDs, stop responses, resource and compiler
preflight, runtime and S3 gates, physical observations, and the
zero-duplicate authoritative mapping.

The subsequent queue-continuity migration is recorded in
`qwen35-attested-fullid-fc05daec-20260726-v7-uat-h100-reclaim-s02s5262.launch.json`.
Its companion
`qwen35-attested-fullid-fc05daec-20260726-v7-uat-h100-reclaim-s02s5262.migration_audit.json`
records the four pending Petko source states, successful stop receipts,
replacement IDs, unchanged frozen inputs and settings, and the post-migration
24-key uniqueness check.

## Validated completed shard results

The completed seed-42 baseline result on shard 00 contains all 290 expected
records and passed final S3 synchronization with zero errors:

- accuracy: 0.927586
- macro F1: 0.867824
- YES precision: 0.787234
- YES recall: 0.770833
- YES F1: 0.778947
- confusion matrix (`NO`, `YES`): `[[232, 10], [11, 37]]`
- prediction distribution: 243 NO, 47 YES
- label distribution: 242 NO, 48 YES
- measured wall time: 7,325.1 seconds (122.1 minutes)

This is a single shard, not the seed-42 full-dataset result, and must not be
compared with the paper's full-dataset headline number until the other three
shards for the same method and seed have completed and been deterministically
aggregated.

Nine additional completed shards passed the same checks:

- structured, seed 62, shard 00 (290 records): accuracy 0.972414,
  macro F1 0.950885, YES precision 0.900000, YES recall 0.937500,
  YES F1 0.918367, confusion matrix `[[237, 5], [3, 45]]`;
- baseline, seed 42, shard 01 (290 records): accuracy 0.920690,
  YES precision 0.842105, YES recall 0.653061, YES F1 0.735632,
  confusion matrix `[[235, 6], [17, 32]]`.
- structured, seed 42, shard 03 (291 records): accuracy 0.965636,
  macro F1 0.914553, YES precision 0.875000, YES recall 0.823529,
  YES F1 0.848485, confusion matrix `[[253, 4], [6, 28]]`.
- structured, seed 42, shard 01 (290 records): accuracy 0.962069,
  macro F1 0.931912, YES precision 0.895833, YES recall 0.877551,
  YES F1 0.886598, confusion matrix `[[236, 5], [6, 43]]`.
- baseline, seed 42, shard 02 (291 records): accuracy 0.920962,
  macro F1 0.847460, YES precision 0.825000, YES recall 0.673469,
  YES F1 0.741573, confusion matrix `[[235, 7], [16, 33]]`.
- structured, seed 42, shard 02 (291 records): accuracy 0.948454,
  macro F1 0.908714, YES precision 0.840000, YES recall 0.857143,
  YES F1 0.848485, confusion matrix `[[234, 8], [7, 42]]`.
- baseline, seed 62, shard 03 (291 records): accuracy 0.945017,
  macro F1 0.855583, YES precision 0.821429, YES recall 0.676471,
  YES F1 0.741935, confusion matrix `[[252, 5], [11, 23]]`.
- baseline, seed 52, shard 01 (290 records): accuracy 0.941379,
  macro F1 0.889211, YES precision 0.880952, YES recall 0.755102,
  YES F1 0.813187, confusion matrix `[[236, 5], [12, 37]]`.
- baseline, seed 52, shard 02 (291 records): accuracy 0.938144,
  macro F1 0.881707, YES precision 0.878049, YES recall 0.734694,
  YES F1 0.800000, confusion matrix `[[237, 5], [13, 36]]`.

Four subsequent structured shards also passed the same checks:

- structured, seed 52, shard 02 (291 records): accuracy 0.931271,
  macro F1 0.879253, YES precision 0.784314, YES recall 0.816327,
  YES F1 0.800000, confusion matrix `[[231, 11], [9, 40]]`;
- structured, seed 52, shard 00 (290 records): accuracy 0.958621,
  macro F1 0.925103, YES precision 0.875000, YES recall 0.875000,
  YES F1 0.875000, confusion matrix `[[236, 6], [6, 42]]`;
- structured, seed 52, shard 01 (290 records): accuracy 0.958621,
  macro F1 0.925103, YES precision 0.893617, YES recall 0.857143,
  YES F1 0.875000, confusion matrix `[[236, 5], [7, 42]]`;
- structured, seed 62, shard 02 (291 records): accuracy 0.945017,
  macro F1 0.903402, YES precision 0.823529, YES recall 0.857143,
  YES F1 0.840000, confusion matrix `[[233, 9], [7, 42]]`.

For every completed shard, the compact payload contains the exact expected
number of binary predictions, its labels and `num_variables` vectors match
the frozen shard CSV row for row, recomputed accuracy matches the reported
evaluation, and the final S3 receipt records `reason="success_final"` with
zero errors. Collected evidence is under `collected/blcr/`,
`collected/petko/`, and `collected/uat/`. These remain shard-level
diagnostics; the structured seed-62 shard must not be contrasted as a paired
method gain against a seed-42 baseline.

## Automatic read-only collection

`scripts/watch_full_seed_ray_jobs.py` runs in a persistent session at
60-second intervals. It contains the exact 24 authoritative submission IDs
and performs only HTTP `GET` requests against the existing BLCR, Petko, and
UAT localhost dashboard forwards. It has no submit, stop, delete, or
retry-job code path.

For a `SUCCEEDED` job it validates the driver exit code, campaign, H100
accelerator, method, seed, shard, immutable model revision, full dataset and
shard hashes, complete compact payload, rowwise labels and
`num_variables`, binary predictions, recomputed accuracy, and the final S3
`success_final` receipt. Canonical files are written only if every check
passes; a truncated or invalid fetch cannot overwrite previously valid
evidence.

The live machine-readable status is
`collected/live_collection_status.json`. Independent live passes report
10 valid, 0 invalid, 0 unreachable, and 14 pending/running jobs. Valid
canonical logs are locally revalidated on later passes, so the dashboard
receives only lightweight status GETs unless a cache is absent or invalid.
The collector and independent offline aggregator have 14 focused passing
tests, including invalid-fetch non-overwrite, valid-cache no-redownload,
duplicate-key rejection, exact 1,162-row reconstruction, and a hard gate that
keeps `outcome_evidence=false` until all six four-shard arms are complete.
The current aggregate status has zero validation errors, 14 missing shard
keys, and no complete arm:
`collected/full_seed_aggregate_status.json`.

The exact superseded-job guard is
`scripts/guard_superseded_full_seed_jobs_20260726.py`; its four focused
tests are `tests/test_guard_superseded_full_seed_jobs_20260726.py`, and its
live receipt is `collected/superseded_guard_status.json`. This is a
duplicate-compute safety control, not an outcome collector.

## Fail-closed H100 tail rebalancing

`scripts/plan_h100_tail_rebalance_20260726.py` is a read-only planner for
moving a still-pending BLCR shard-00 or shard-03 logical key after another
cluster has a genuinely free H100. It reads only the local authoritative
collector and aggregate JSON files; it contains no HTTP client, Ray CLI,
Kubernetes client, stop operation, or submit operation.

The planner remains a read-only aid for pending sources and does not authorize
mutations. The last missing key was a terminal pre-inference failure, so it
was handled by the narrower failed-source launcher only after the exact-ID,
logical-key, physical/logical GPU, immutable-package, source-failure and
empty-S3-prefix gates all passed. It is now the v16 UAT recovery described
above; no further full-seed key awaits assignment.

The candidate ranking is not permission to migrate. Immediately before any
future migration, the source must still be `PENDING` with no driver, actor,
task, inference log marker, or S3 output; the target must expose an
unreserved physical H100; the exact source ID must be stopped and confirmed
`STOPPED` before exactly one replacement is submitted under a new campaign
and empty S3 prefix; and the authoritative watcher plus 24-key uniqueness
audit must be updated and pass. Four focused tests in
`tests/test_plan_h100_tail_rebalance_20260726.py` verify candidate filtering,
the shard-03 arm-completer ranking, zero-capacity fail-closed behavior, and
that even a nominally free H100 never by itself authorizes submission.

## Resource snapshot at 01:13 Europe/Paris

The authoritative full-seed matrix is now 21/24 valid, with zero invalid or
unreachable jobs and three running logical keys. Three H100s execute those
keys: one BLCR, one UAT and one Petko. All 24 frozen keys are therefore
validated or uniquely running.

Across all rebuttal work, nine GPUs are actively computing: three H100
full-seed lanes, one H100 gold-race lane, three A100 lanes (gold seed 52 and
the two complementary graph-only no-premise shards), and two RTX 6000 Ada
GPUs for gold seed 62. BLCR exposes additional physically idle H100s, but Ray
reports their logical capacity occupied/reserved by other work; they are
excluded from usable capacity until both physical and scheduler-level gates
pass.

The seed-52 H100 candidate is now actively racing the original A100 under
campaign `gold-cpdag-decomposition-h100-seed52-speculative-20260727-v4`.
Its first complete generation batch is present and the target H100 is
allocated approximately 67.1 GiB. A dedicated read-only collector watches
for terminal artifacts and will generate an independent winner certificate;
it has no stop path.

## Timing

The obsolete 45–60 hour A100 serial estimate no longer applies: every
full-seed shard now requests H100, and the A100 performs a distinct
reviewer-requested decomposition. Completed shard wall times range from
roughly 2.0 to 6.4 hours, with structured decoding typically slower. The
final three logical keys execute in parallel; current log-based estimates
are approximately 30–95 minutes for the Petko/BLCR keys and 2.5–3 hours for
UAT structured seed-62 shard-03. These are conditional planning estimates,
not result evidence. No active logical key is duplicated.

## Non-authoritative routing incident

The earlier campaign
`qwen35-attested-fullid-fc05daec-20260726-v1` was accidentally submitted
through a stale local port forward connected to UAT rather than BLCR.
The six A100 jobs failed before inference because the BLCR-local credential
file was absent on UAT. The 18 H100 jobs were stopped while pending because
UAT had no H100 resource. No outputs from that campaign are admissible.

The corrective gate used a CPU hostname probe that returned
`blcr-ray-cluster-gpu-worker-worker-476qp`, copied and hash-checked a minimal
source bundle on the BLCR head, and submitted the authoritative campaign from
inside that head.
