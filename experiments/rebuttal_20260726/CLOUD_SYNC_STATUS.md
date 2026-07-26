# Rebuttal cloud synchronization status

Snapshot time: 2026-07-26 20:12 Europe/Paris.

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
- the completed Nextron seed-42 gold-CPDAG n=128 artifacts and independent
  validator output (`outcome_evidence=true`, zero validation errors);
- the running UAT A100 seed-52 fixed-tier n=128 launch contract, completed
  smoke gate, and read-only fail-closed collector/validator provenance; it
  does not yet contain an outcome artifact;
- the running Nextron seed-62 n=128 launch contract, transport-salvage
  provenance, and fail-closed terminal archive collector;
- the complete full-1,162 symbolic query-level generated-graph/Turn-2
  decomposition, provenance audit, row-level output, script, and tests;
- all eleven currently validated full-seed shard payloads;
- live read-only collector status and fail-closed offline aggregate status;
- analysis, launch, collection, validation, and test code used for the
  rebuttal experiments;
- the GPT-5.6 Corr2Cause package and published Terra/Luna metrics;
- the complete GPT-5.6 CLUTRR cross-task package imported byte-for-byte from
  remote commit `c868f8ff6b80fc632ff6832140fd8cd0c9fb081c`, including all
  2,560 terminal arm records, raw responses, 640 durable item-model
  checkpoints, recovery/qualification provenance, 1,856-file SHA-256
  manifest, source freeze, code, tests, and the negative primary result;
- the frozen, unrun GPT-5.6 Luna/Terra CLADDER cross-task package,
  dataset/manifest hashes, and fail-closed smoke-to-full gate; it contains
  no outcome evidence.

## Live boundary

At snapshot time, the authoritative 24-job full-seed matrix has 11 validated
shards, 4 running jobs, 9 pending jobs, 0 invalid jobs, 13 missing shard
keys, and no complete method/seed arm. Therefore its aggregate
`outcome_evidence=false`. The
Nextron seed-42 n=128 gold replication is complete and validated; the
independent UAT A100 seed-52 and Nextron seed-62 replications remain running
and will be added only after the same declared validator passes. Current
project allocation is 4 H100 + 1 A100 + 2 RTX 6000 Ada = 7 active GPUs.
The three Ray clusters expose six physical H100s in total: four run this
campaign and two are reserved by external placement-group work; none is
currently free. A second UAT A100 is physically idle but is not mixed into
the frozen all-H100 full-seed matrix.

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
- imported CLUTRR cloud-result commit on the local evidence branch:
  `6fd4a65fd2b76fa401000b608b723f0eebb27f03`;
- remote `rebuttal/gpt56-matched-v1` is present at source commit
  `c868f8ff6b80fc632ff6832140fd8cd0c9fb081c`;
- remote `rebuttal/evidence-20260726` remains absent.

The authenticated receive-pack advertisement succeeds, but the enterprise
network's `Zscaler/6.2` gateway rejects the first four-byte
`git-receive-pack` POST with HTTP 403 under both HTTP/2 and HTTP/1.1. No pack
body or experiment content reaches GitHub before the rejection. This is a
network egress constraint, not a repository permission, branch-protection,
secret-scan, or payload-size result.

A verified portable Git bundle is created for transfer through an approved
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
