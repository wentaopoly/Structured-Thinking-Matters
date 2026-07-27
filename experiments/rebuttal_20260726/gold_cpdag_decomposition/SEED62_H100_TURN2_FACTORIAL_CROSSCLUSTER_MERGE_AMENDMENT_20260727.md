# Seed62 factorial: pre-outcome cross-cluster merge amendment

This amendment was created before either repaired factorial shard produced a
validated final result and without inspecting any outcome metric. The two
shards intentionally run on different H100 clusters. Their bootstrap records
the full runtime fingerprint, including the exact driver-bearing
`nvidia-smi` line, so requiring the two opaque fingerprints to be
byte-identical would incorrectly make the planned cross-cluster execution
unmergeable.

The worker-shipped shard validator remains immutable at SHA-256
`a22a0bf67895459789238e48d409b9bc40f7a4a71a9802e09161277048863624`.
The worker flow must pass it before emitting a final receipt, and each
collected shard must separately pass the stricter portable local
revalidation. The additional offline merger is
`analysis/validate_seed62_turn2_factorial_crosscluster_20260727.py`. It:

1. preserves both full runtime attestations and fingerprints;
2. binds each fingerprint back to its frozen shard manifest;
3. requires the same frozen IDs, inputs, source, model, decoder, seed, and
   all-four-arms-per-item assignment;
4. requires one H100 with at least 80,000 MiB, TP=1, model revision
   `fc05daec18b0a78c049392ed2e771dde82bdf654`, Python 3.11, CUDA 12.8,
   vLLM 0.19.1, Transformers 5.8.0, and separately attested
   `/usr/bin/gcc` and `/usr/bin/g++` 11.4-series versions for each shard;
5. compares a normalized compatibility record containing accelerator family,
   80-GB-plus memory class, pinned model identity, code hashes, decoder, TP,
   Python major/minor, CUDA, library versions, and compiler series; exact
   driver text, Python patch text, absolute model path, and exact memory count
   remain in the preserved per-shard evidence but are not equality keys;
6. emits `outcome_evidence: true` only for the exact complementary pair after
   two strict collection specifications, both shard validations, exact ordered
   128-item coverage with empty intersection, and all normalized compatibility
   checks pass.

This changes neither prompts nor model calls, does not reschedule any item,
and does not use outcomes to select a shard or runtime. It corrects only the
predeclared merge rule for the already planned cross-cluster execution. Those
non-selection statements are supported by the pre-outcome launch records; the
offline merger itself verifies the frozen assignment and coverage rather than
attempting to reconstruct scheduler history.
