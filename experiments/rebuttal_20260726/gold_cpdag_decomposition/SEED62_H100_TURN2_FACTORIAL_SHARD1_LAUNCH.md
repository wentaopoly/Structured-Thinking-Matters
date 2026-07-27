# Shard 1 launch: Petko H100

Shard 1 owns frozen ordered positions `64:128` and runs all four factorial arms
for each item on a single Petko H100. Turn 1 is never called. Its results are
not outcome evidence unless this shard and shard 0 both pass independent
validation and the two-shard merger succeeds.

## Superseded pre-inference attempt

The first candidate,
`seed62-turn2-factorial-20260727-v1-petko-h100-shard1of2`
(`raysubmit_Seed62T2FactPetko1V1`), terminated with exit code 1 before pipeline
initialization because its archive omitted the transitive import
`src/cladder.py`. Model inference did not start, zero Turn-2 outputs were
produced, and the S3 prefix remained empty. It is permanently ineligible for
result evidence. The immutable failure audit is
`seed62-turn2-factorial-20260727-v1-petko-h100-shard1of2.failure_audit.json`.

## Repaired live attempt

At `2026-07-27T00:54Z`, the released Petko H100 accepted the repaired
replacement:

- campaign:
  `seed62-turn2-factorial-20260727-v2-petko-h100-shard1of2`;
- submission ID: `raysubmit_Seed62T2FactPetko1V2`;
- logical shard: `1/2`, frozen ordered positions `64:128`;
- repaired archive SHA-256:
  `581c11a44b6e99bf34a83607a4b3bf45765fde53df9d194210e238e6a40870b0`;
- launch-record SHA-256:
  `748134548bb7e591236d7e276f14833b661f360b0bd57af56cc964a242a4564d`;
- current admissible status: `RUNNING`.

The repaired archive includes and hashes `src/cladder.py`. Live logs show
vLLM 0.19.1 loaded all model shards, initialized its KV cache, enforced eager
execution with CUDA graphs disabled, and entered batched prompt inference.
The legacy `VLLM_USE_V1=0` request is not recognized by vLLM 0.19.1; the live
worker instead reports its V1 engine. The non-outcome log audit is retained in
`seed62-turn2-factorial-20260727-v2-petko-h100-shard1of2.runtime_observation.json`.
Final eligibility still requires Ray `SUCCEEDED`/exit zero, a final durable
receipt, independent shard revalidation, and successful merger with the
disjoint valid shard 0.
