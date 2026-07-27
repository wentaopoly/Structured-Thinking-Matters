# Shard 0 launch: one released H100

Shard 0 is independently runnable once the immediate-idle or queue-admission
external attestation has passed
`scripts/preflight_seed62_turn2_factorial_h100_20260727.py`. It owns
the first 64 IDs in the frozen ordered list and runs all four factorial arms
for each item on one H100. It is not a partial-arm launch.

The exact worker entrypoint (with deployment-bound values intentionally kept
outside the repository) is:

```bash
CUDA_VISIBLE_DEVICES=<RELEASED_H100_LOGICAL_DEVICE> MODEL_PATH=<PINNED_QWEN35_27B_FC05_PATH> OUT=<EMPTY_OUTPUT_DIRECTORY> SHARD_INDEX=0 RUNTIME_FINGERPRINT=<ATTESTED_RUNTIME_FINGERPRINT> PYTHON_BIN=<ATTESTED_PYTHON> bash scripts/run_seed62_turn2_factorial_h100_20260727.sh
```

The gate must bind a unique campaign, absent Ray job ID, and empty output
prefix before this command is dispatched. The separately audited BLCR
submitter defaults to dry-run and requires explicit `--execute`; it submits
only through the frozen BLCR Ray head using generic `accelerator_type:H100`
placement. Its worker bootstrap loads the private S3 environment only after
code/runtime attestation, runs the full shard, validates it, and requires a
final durable receipt. The collector still requires Ray `SUCCEEDED`, exit
zero, that receipt, and independent local revalidation. Do not claim outcome
evidence until shard 1 is subsequently valid and merged.

## Superseded BLCR queue candidate

At `2026-07-27T00:42Z`, the first shard-0 candidate was registered in the
ordinary BLCR Ray queue as campaign
`seed62-h100-turn2-factorial-20260727-v1-blcr-shard0of2`, submission ID
`raysubmit_Seed62T2FactBLCR0V1`. It remained `PENDING`, had no driver, consumed
no GPU, and left its S3 prefix empty. Audit then found that its archive omitted
the transitive import `src/cladder.py`. A Ray stop was requested and the
dashboard stop endpoint returned HTTP 200 with `{"stopped": true}`. Ray may
continue displaying a resource-waiting job as `PENDING`, so this exact ID
remains monitored, but it is permanently ineligible for result evidence and
cannot be merged even if the stale scheduler record changes.

The immutable supersession audit is
`seed62-h100-turn2-factorial-20260727-v1-blcr-shard0of2.supersession_audit.json`.
The original archive SHA-256 was
`2b4bea82c047d7a7f5068c99f388a954dddd4d91a12e020e7f3eca55b22bab9a`.

## Repaired live BLCR queue record

At `2026-07-27T01:01Z`, the same frozen logical shard was submitted under a
new campaign, job ID, empty output prefix, and repaired package:

- campaign:
  `seed62-h100-turn2-factorial-20260727-v2-blcr-shard0of2`;
- submission ID: `raysubmit_Seed62T2FactBLCR0V2`;
- logical shard: `0/2`, frozen ordered positions `0:64`;
- post-submit status: `PENDING` because all four BLCR GPUs were allocated;
- GPU consumption while pending: none;
- repaired archive SHA-256:
  `581c11a44b6e99bf34a83607a4b3bf45765fde53df9d194210e238e6a40870b0`;
- repaired package member `src/cladder.py` SHA-256:
  `87f3947f19db509cb5b492decefbb7c37f6a3d9d916acbadedcc82041a05b1ad`.

The fresh replacement attestation proved three physical H100s in the cluster,
Ray capacity `4 GPU`, the replacement Ray submission ID absent, and the
replacement S3 prefix empty.

Evidence hashes:

- repaired attestation:
  `804f3922af7cdae51ecc78ec69962966e8771206a01f563ff52c5d1a6699f81e`;
- repaired passed gate:
  `368ade264af5b44ca84d5fdc2f9b3c14a49fb4ff943fca636ddfc4180768b3e2`;
- repaired immutable launch record:
  `a1ee0773c9cb6f268b62ee6440b3864173f5fed2dd5ab54ccf99a86b35cb19f7`.

`PENDING` is not result evidence. It means only that the repaired unique
driver is registered and waiting for a generic H100 resource. The worker must
still attest the actual runtime, complete all four arms, pass the shard
validator, upload the final receipt, and reach Ray `SUCCEEDED`/exit zero.
