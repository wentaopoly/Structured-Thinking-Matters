# BLCR A100 graph-only no-premise shard-1 status

Snapshot: 2026-07-26 23:29 Europe/Paris.

This is the complementary `shard1of2` for the frozen 192-triplet
validity-preserving graph-only probe. It uses the same Qwen3.5-27B revision,
decoder, prompt, A100/TP1/eager contract, runner bytes, frozen IDs and graph
oracle as UAT `shard0of2`; only the deterministic whole-triplet shard index
and physical cluster differ.

- Ray submission: `raysubmit_GraphOnlyNP1BlcrA100V2`
- Campaign:
  `qwen35-graph-only-no-premise-20260726-v2-blcr-a100-shard1of2`
- State after submission: `RUNNING`
- First durable inference progress: 4/288 raw tasks completed and all 4/4
  parsed at `2026-07-26T21:28:59Z`. This confirms that the corrected v2 job
  has passed model initialization and is producing usable outputs; it is not
  yet a completed or citable result.
- Hardware: NVIDIA A100 80GB PCIe, one GPU, TP=1
- Frozen work: 96 triplets / 288 model calls
- Local and remote source-package SHA-256:
  `5fdd220ca14f05edf6bd19a9482794982412570132b5e1542eb49dded460f672`
- Pinned model revision:
  `fc05daec18b0a78c049392ed2e771dde82bdf654`
- System toolchain: `/usr/bin/gcc` and `/usr/bin/g++`, both 11.4.0
- S3 credentials remain worker-local in a mode-0600 file and are absent
  from the Ray runtime environment and launch manifest.

The BLCR worker initially had no pinned model cache. Download was explicitly
authorized only for the fixed revision, after which the snapshot was
re-resolved and its expected `config.json` and
`model.safetensors.index.json` hashes were verified.

The v1 submission completed that setup but failed before inference because
the BLCR bootstrap wrote its own attestation inside the campaign directory
before invoking the runner's empty-directory `prepare` gate. The gate
correctly refused the nonempty directory. It produced no model answer and is
non-evidence. The bootstrap now calls `prepare` before writing its
attestation; a focused ordering regression test passes. The v2 package and
remote copy were independently hash-checked, use a new campaign/submission
ID/S3 prefix, and reuse the already attested model cache. At this snapshot v2
had acquired the A100, passed `prepare` and eager vLLM model initialization,
and recorded its first four parsed inference outputs.

The A100 was initially scheduler-reserved but physically idle. A fail-closed
audit showed that the reservation came from six JobSupervisor actors
belonging to this project's original v3 full-seed campaign. Every
corresponding Ray job was already `FAILED`; method/seed/shard metadata and
exact actor IDs were checked before the actors were killed. These were
terminal resource leaks, not running inference and not external jobs. The
cleanup receipt is
`terminal_failed_v3_a100_supervisor_cleanup_20260726.json`.

Neither shard alone is rebuttal outcome evidence. Release requires both
complementary shards to complete, independent shard validation, an exact
576-task disjoint/exhaustive merge, all 192 complete triplets, and the merged
validator to set `outcome_evidence=true`.
