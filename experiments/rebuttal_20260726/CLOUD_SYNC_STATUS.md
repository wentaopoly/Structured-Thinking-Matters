# Rebuttal cloud synchronization status

Snapshot time: 2026-07-27 00:38 Europe/Paris.

This is an execution/evidence snapshot, not rebuttal prose. It records what
is synchronized to the cloud branch and which live outputs are necessarily
still pending.

## Snapshot contents

- frozen Corr2Cause test data and four weighted shard files;
- all rebuttal evidence directories dated 2026-07-23 through 2026-07-26;
- validated gold-CPDAG, validity-preserving probe, CPDAG-validity, YES-class,
  seed-provenance, GPT-5.6 matched, and CLADDER legacy audit artifacts;
- the no-new-inference post-hoc paired sensitivity analysis for all 192
  validity-preserving triplets, including exact McNemar tests, deterministic
  triplet-bootstrap intervals, direction splits, script, tests, and explicit
  premise-conflict/preregistration boundaries;
- the exact full-seed and gold launch/migration manifests;
- the audited Petko-to-UAT queue-continuity migration for the four
  seed-52/62 shard-02 successors, including source stop receipts and the
  updated 24-key authoritative watcher map;
- the exact-ID superseded-job guard, its tests, and live receipt proving that
  the remaining twelve Ray-visible `PENDING` obsolete submissions have no
  driver and continue to return accepted stop receipts;
- the read-only, fail-closed H100 tail-rebalancing planner and tests; with
  zero free H100s it selects no executable migration and keeps
  `ready_to_submit=false`;
- the fourth validated full-seed shard, structured seed-42 shard-03,
  including compact rowwise predictions, evaluation, attestation status and
  its incremental validation manifest;
- the fifth validated full-seed shard, structured seed-42 shard-01, with
  the same rowwise/final-S3 validation and incremental manifest;
- the sixth validated full-seed shard, baseline seed-42 shard-02, with
  291 rowwise predictions, strict final-S3 validation, and its incremental
  manifest;
- the seventh validated full-seed shard, structured seed-42 shard-02, with
  291 rowwise predictions, strict final-S3 validation, and a hash-linked
  incremental manifest;
- the eighth validated full-seed shard, baseline seed-62 shard-03, with
  291 rowwise predictions, strict final-S3 validation, and a hash-linked
  incremental manifest;
- the ninth validated full-seed shard, baseline seed-52 shard-01, with
  290 rowwise predictions, strict final-S3 validation, and a hash-linked
  incremental manifest;
- the tenth validated full-seed shard, baseline seed-52 shard-02, with
  291 rowwise predictions, strict final-S3 validation, and a hash-linked
  incremental manifest;
- the eleventh validated full-seed shard, structured seed-52 shard-02, with
  291 rowwise predictions, 271 correct predictions, strict final-S3
  validation, and the hash-linked
  `validation_manifest_20260726T1812Z.json`;
- six further strictly validated shards: baseline seed-42 shard-03,
  structured seed-52 shards 00 and 01, and baseline/structured seed-62
  shard-02, plus the subsequently collected seventeenth shard. Their compact
  rowwise predictions, recomputed evaluations,
  source/runtime attestations and hash-linked validation manifests bring the
  current authoritative matrix to 17/24 valid with zero invalid shards;
- the frozen 192-triplet graph-only no-premise follow-up, including
  deterministic complementary A100 shards, exact 576-task merge/validation
  gates, UAT shard-0 and BLCR shard-1 launch manifests, and the BLCR
  terminal-failed resource-leak cleanup receipt;
- the fail-closed gold seed-52 H100 speculative race implementation and
  tests. Its source archive is prepositioned, but submission remains gated
  on 24/24 full-seed validation and a genuinely idle H100;
- the completed Nextron seed-42 gold-CPDAG n=128 artifacts and independent
  validator output (`outcome_evidence=true`, zero validation errors);
- the running UAT A100 seed-52 fixed-tier n=128 launch contract, completed
  smoke gate, and read-only fail-closed collector/validator provenance; it
  does not yet contain an outcome artifact;
- the running Nextron seed-62 n=128 launch contract, transport-salvage
  provenance, and fail-closed terminal archive collector;
- the complete full-1,162 symbolic query-level generated-graph/Turn-2
  decomposition, provenance audit, row-level output, script, and tests;
- all seventeen currently validated full-seed shard payloads;
- the two subsequently validated full-seed payloads—structured seed-42
  shard-00 and baseline seed-52 shard-03—and their hash-linked
  `validation_manifest_20260726T2233Z.json`, bringing the strict matrix to
  19/24;
- the UAT v16 recovery manifest and audit for the formerly failed structured
  seed-62 shard-03 key. Its fresh ID, empty S3 prefix, exact package, compiler,
  frozen data/model and physical-plus-logical H100 gates passed; the running
  job is execution evidence only;
- live read-only collector status and fail-closed offline aggregate status;
- analysis, launch, collection, validation, and test code used for the
  rebuttal experiments;
- the GPT-5.6 Corr2Cause package and published Terra/Luna metrics;
- the complete GPT-5.6 CLUTRR cross-task package imported byte-for-byte from
  remote commit `c868f8ff6b80fc632ff6832140fd8cd0c9fb081c`, including all
  2,560 terminal arm records, raw responses, 640 durable item-model
  checkpoints, recovery/qualification provenance, 1,856-file SHA-256
  manifest, source freeze, code, tests, and the negative primary result;
- the complete GPT-5.6 StepGame follow-up imported from remote commit
  `29f6feca71fd8a2926d77be99674882a3086863d`, including 4,320 unique
  item-model-arm records, raw request/response audits, frozen source and
  360-item balanced manifest, qualification/recovery provenance, a
  7,727-file result manifest, code and 79 passing tests. The prespecified
  `StructuredLLM-Prose2` primary is positive for both Terra (+12.50 pp) and
  Luna (+51.94 pp); the package also retains the near-ceiling Direct arms
  and the disclosure that StepGame was selected after the negative CLUTRR
  result but frozen before the first full StepGame request;
- the frozen, unrun GPT-5.6 Luna/Terra CLADDER cross-task package,
  dataset/manifest hashes, and fail-closed smoke-to-full gate; it contains
  no outcome evidence.

## Live boundary

At snapshot time, the authoritative 24-job full-seed matrix has 19 validated
shards, zero invalid or unreachable jobs, and five keys running on H100s.
Every frozen key is now validated or owned by exactly one authoritative job;
there is no unassigned full-seed gap. Baseline and structured seed 42 form
the first complete matched pair: accuracy 0.925990 versus 0.961274, a
+3.52840-point structured delta with exact McNemar p=0.000004194. This
single-seed pair is intermediate evidence; the multi-seed aggregate remains
`outcome_evidence=false` until all 24 shards pass. The
Nextron seed-42 n=128 gold replication is complete and validated; the
independent UAT A100 seed-52 and Nextron seed-62 replications remain running
and will be added only after the same declared validator passes. Current
active compute is 5 H100 + 3 A100 + 2 RTX 6000 Ada = 10 GPUs. A sixth BLCR
H100 is physically idle but Ray-logically occupied with pending placement
group demand, so it is not counted as schedulable. One UAT A100 and one BLCR
A100 run complementary no-premise shards; neither is mixed into the frozen
all-H100 full-seed matrix.

## Deliberate exclusions

- credentials, JWTs, kubeconfigs, certificates, local port-forward state,
  S3 environment files, and provider API keys;
- Python bytecode and cache directories;
- transient runner logs that may contain environment or infrastructure
  details;
- the 1.1 GiB legacy `experiments/ray_results/` scratch tree. Its
  rebuttal-relevant validated outputs, manifests, and metrics are copied
  into the dated evidence directories included above. The scratch tree is
  neither a canonical evidence source nor suitable for ordinary GitHub
  storage.

These exclusions do not remove any currently citable metric from the cloud
snapshot. Every citable artifact is listed in
`../rebuttal_20260725/final_evidence_index.json` and the checksum manifests.

## Git synchronization state

- target repository:
  `https://github.com/wentaopoly/Structured-Thinking-Matters`;
- repository visibility independently queried through the authenticated
  GitHub API: `PRIVATE`;
- authenticated permission: `ADMIN`;
- local branch: `rebuttal/evidence-20260726`;
- pre-StepGame local evidence snapshot commit:
  `716bba6aa555719be2b3b8e93e430e7ac88c1d00`;
- remote `rebuttal/gpt56-matched-v1` is present at source commit
  `29f6feca71fd8a2926d77be99674882a3086863d`;
- the StepGame data package is integrated locally through commit
  `cf821383ece607d5c326a55203b0adf1c5ca283e`;
- the current session's push was not executed because the approval gate
  requires an explicit user confirmation of the exact GitHub repository and
  branch before unpublished rebuttal artifacts may leave the machine.

No workaround or alternate egress path is used. An external push may be
retried only after the user explicitly approves
`https://github.com/wentaopoly/Structured-Thinking-Matters`, branch
`rebuttal/evidence-20260726`, with the unpublished evidence payload.

A verified portable Git bundle v26 is created for transfer through an approved
channel. Its exact commit, size, and SHA-256 are recorded in the external
`.bundle.sha256` and `-UPLOAD.md` sidecars distributed with the bundle,
rather than embedded here; this avoids a circular hash dependency whenever
this status record is updated.

From another machine with repository access and the bundle file:

```bash
shasum -a 256 -c Structured-Thinking-rebuttal-evidence-20260726.bundle.sha256
git bundle verify /path/to/Structured-Thinking-rebuttal-evidence-20260726.bundle
git fetch /path/to/Structured-Thinking-rebuttal-evidence-20260726.bundle \
  rebuttal/evidence-20260726:rebuttal/evidence-20260726
git push -u origin rebuttal/evidence-20260726
```
