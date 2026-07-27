# Seed62 factorial: pre-outcome strict collection amendment

This rule was frozen before either repaired shard produced a terminal result.
It changes no prompt, model call, item assignment, or retry policy. The strict
offline collector is
`analysis/validate_seed62_factorial_collected_shard_20260727.py`.

For each shard, the collector requires:

- the repaired v3 archive SHA-256 and the pinned archive-member hashes for
  `src/cladder.py`, the runner, the worker validator, and the receipt hook;
- a submitted launch record whose exact submission ID, S3 prefix, and shard
  index match the separately supplied expected values; the report records the
  launch file's SHA-256, but does not claim an external timestamp authority for
  that local file;
- the raw Ray terminal record with the exact submission ID, `SUCCEEDED`, and
  exit code zero (`exit_code` or Ray's `driver_exit_code`);
- the collected local final receipt, equality with
  `artifact_dir/s3_receipts/final.json`, and an externally captured record of
  an S3 GET for `<prefix>/s3_receipts/final.json`; the capture must bind the
  downloaded receipt SHA-256 and a UTC retrieval timestamp;
- a nonempty final artifact manifest whose root digest and count agree with
  the receipt, plus path, size, and SHA-256 verification for every
  manifest-listed artifact; the claim is deliberately limited to listed
  artifacts rather than all incidental files in the collected directory;
- the exact frozen dataset, oracle, ordered IDs, source-result/plan/validation
  hashes, model revision/config/index hashes, decoder, and contiguous 64-item
  shard assignment;
- an external log observation showing the effective runtime was vLLM 0.19.1
  V1 eager execution with CUDA graphs disabled; the requested
  `VLLM_USE_V1=0` environment value is not treated as evidence of the effective
  engine;
- a bootstrap runtime fingerprint bound to the frozen manifest, the pinned
  runner/validator/receipt-hook hashes, and a fresh portable local
  revalidation from trusted repository inputs.

The worker control flow gates its final receipt on the shipped immutable shard
validator returning success. The offline collector then performs a second
portable revalidation; it does not describe that local revalidation code as
externally immutable.

The S3 capture record proves consistency between the recorded GET, the local
receipt, and its SHA-256. It is not a claim of independent operator identity or
an S3 `VersionId` attestation.

One shard always has `outcome_evidence: false`. Only the separately frozen
exact two-shard merger may promote the complementary pair to outcome evidence.
