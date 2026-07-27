# Graph-only terminal-validation portability audit

Audit time: 2026-07-27 07:00 Europe/Paris.

This is a validation-policy audit, not outcome evidence. No graph-only answer
metric was used to diagnose the failure or to choose a candidate.
The hash-bound machine-readable diagnostic is
`terminal_validation_portability_audit_20260727.json`.

## Terminal candidate retained fail-closed

- submission:
  `raysubmit_GraphOnlyNPH100BLCR1V1`;
- logical shard: shard 1 of 2;
- native Ray terminal state: `SUCCEEDED`;
- driver exit code: `0`;
- native Ray start/end time:
  `1785109650181` / `1785125144881` epoch milliseconds;
- exact terminal-capture SHA-256:
  `d8e3417befa9c7b98298e24cc2545b1aab9ceb4832fdb2c5c900ad5e5aec4593`;
- copied artifact-tar SHA-256:
  `afc58d11619b40096625dc69c1693065e63e1cd4e3900a489c7356d3c7bdeec5`;
- remote pre-copy check: no candidate runner process remained; the artifact
  tree had 288 raw responses, one final SUCCESS receipt, all periodic
  receipts through `periodic-0288`, and the required top-level artifacts.

The frozen collector correctly refused promotion and wrote no winner
certificate. Its two reported errors were:

- `manifest_not_exact_pinned_shard_derivation`;
- `resolved_local_model_attestation_failure`.

The source A100 duplicate was not stopped at this point and subsequently
finished naturally as described below.

The second H100 candidate subsequently reached the same fail-closed boundary:

- submission:
  `raysubmit_GraphOnlyNPH100UAT0V1`;
- logical shard: shard 0 of 2;
- native Ray terminal state / exit: `SUCCEEDED` / `0`;
- native Ray start/end time:
  `1785109627379` / `1785127392036` epoch milliseconds;
- exact terminal-capture SHA-256:
  `fbd2017c51768633d8d573aa9bdee400dc4ca86d0afc89b63fa2663dfd201aae`;
- copied artifact-tar SHA-256:
  `6a4dc4d2ac28425e67e3eb6be915027064e7cdbf47e67aef38341d923c3d02c3`;
- remote pre-copy check: no candidate runner process remained; the artifact
  tree had 288 raw responses, a final SUCCESS receipt, all periodic receipts
  through `periodic-0288`, and the required top-level artifacts.

The unchanged frozen collector reported the same two errors and again wrote
no winner. Repeating the path-only normalization for shard 0 produced
whole-manifest equality, recomputed and recorded global-manifest digest
`0e4385a91fb1b2c6edb2367d37fdd5ffb91466e5356e700b568c79ce70952088`,
and an empty portable-model error list.

The shard-1 source A100 subsequently completed without intervention and
reached the same fail-closed boundary:

- submission:
  `raysubmit_GraphOnlyNP1BlcrA100V2`;
- logical shard: shard 1 of 2;
- native Ray terminal state / exit: `SUCCEEDED` / `0`;
- native Ray start/end time:
  `1785100678273` / `1785127762096` epoch milliseconds;
- exact terminal-capture SHA-256:
  `85ec6aa27cc36cdc4e65d2522e0c85115c9d088c939efa14fa47cc61c07b3f7b`;
- copied artifact-tar SHA-256:
  `00cd666fe00c000bdbd7b8b8703f5a2ab224f282ecc62c3504705ec40fc16935`;
- remote pre-copy check: no candidate runner process remained; the artifact
  tree had 288 raw responses, a final SUCCESS receipt, all periodic receipts
  through `periodic-0288`, and the required top-level artifacts.

The unchanged frozen collector reported the same two errors and wrote no
winner. Its independent path-only normalization produced whole-manifest
equality, recomputed and recorded global-manifest digest
`6239f685885d887060cce211c954b5375f8c20b43b8e369a95cad8a4a0435486`,
and an empty portable-model error list. Only the shard-0 A100 source remains
running.

## Manifest diagnosis

The H100 validator reconstructs the manifest under the local checkout and
requires raw dictionary equality. The runner, however, records two absolute
paths derived from its execution root:

- `frozen_source`;
- `reference_probe`.

The terminal candidate records the Ray runtime-package root, while local
reconstruction records the local checkout root. Because
`sharding.global_manifest_sha256` hashes the complete global manifest, it
also differs as a deterministic consequence of those two path strings.

An exact key-by-key comparison found no other difference. Starting from the
locally reconstructed manifest, substituting only the two candidate-recorded
absolute paths and recomputing only the dependent global-manifest digest
produced for every terminal candidate:

- whole-shard-manifest equality: `true`;
- recomputed global-manifest digest:
  `0e4385a91fb1b2c6edb2367d37fdd5ffb91466e5356e700b568c79ce70952088`
  for both H100 candidates and
  `6239f685885d887060cce211c954b5375f8c20b43b8e369a95cad8a4a0435486`
  for the shard-1 A100 candidate;
- candidate-recorded global-manifest digest:
  the same per-candidate value listed immediately above;
- global prompt digest equality: `true`;
- materialized prompt digest equality: `true`.

Both absolute paths end in the exact approved repository-relative source and
probe paths. Their pinned content hashes remain unchanged. This diagnoses a
transport-portability mismatch, not observed task, prompt, graph, decoder,
model, or shard-assignment drift.

## Model-attestation diagnosis

The durable artifact records the approved remote snapshot path, exact model
revision and exact config/weight-index hashes in both `run_config.json` and
`blcr_h100_bootstrap_attestation.json`; the bootstrap records
`download_performed=false`. The ordinary validator also requires that remote
snapshot directory to exist on the collector host and rehashes files through
that path, which necessarily fails after artifact transfer.

The collector's separately pinned portable attestation check returns an empty
error list for all three terminal candidates. The local-model error remained visible only
because the replacement branch currently runs when it is the validator's
sole error; the simultaneous manifest-path error prevented that branch.

## Required amendment boundary

The candidate must remain non-evidence under the current frozen collector.
A safe post-terminal validation-policy amendment would have to be explicit
and apply identically to every A100 and H100 candidate:

1. require both recorded paths to be absolute, share the same runtime-package
   root, and end in the exact approved repository-relative paths;
2. require the pinned source/probe content hashes;
3. reconstruct the entire expected manifest, substitute only those recorded
   paths, recompute only `global_manifest_sha256`, and then require exact
   equality;
4. replace only `resolved_local_model_attestation_failure` when the existing
   portable model check has zero errors, even when other errors are present;
5. retain every unrelated validator error and never certify a candidate
   unless no errors remain;
6. bind the amendment source/hash and tests into the schema-v2 winner
   certificate.

Negative tests must reject wrong path suffixes, different path roots, changed
source hashes, changed global hashes, task/prompt drift, and any unrelated
validator error. Until that symmetric, hash-bound amendment is authorized
and independently reviewed, no graph-only shard winner is certified.
