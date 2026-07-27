# Graph-only no-premise H100 speculative race

Last updated: 2026-07-27 01:49 Europe/Paris.

## Current status

Two previously idle BLCR H100s now run one non-overlapping logical shard each:

- shard 0:
  `raysubmit_GraphOnlyNPH100UAT0V1`, sourced from the live UAT A100
  `raysubmit_GraphOnlyNP0A100V3`;
- shard 1:
  `raysubmit_GraphOnlyNPH100BLCR1V1`, sourced from the live BLCR A100
  `raysubmit_GraphOnlyNP1BlcrA100V2`.

Both H100 jobs report `RUNNING`. After submission, aggregate BLCR Ray usage
changed from 2/4 to 4/4 GPUs. Direct `nvidia-smi` observation found the two
new H100 workers at approximately 47--48% instantaneous utilization with
67,118 MiB allocated each. The shard-0 job has loaded the exact pinned model,
completed engine warm-up and completed its first real four-item inference
batch in approximately 57 seconds before starting the next batch. The
shard-1 job was independently observed `RUNNING` with active H100 memory and
compute. These are execution markers only, not outcome evidence.

Neither A100 source was stopped, modified or granted stop authorization.
There is no automatic loser-stop path.

## Frozen identity and submission gate

- Model: `Qwen/Qwen3.5-27B`
- Revision: `fc05daec18b0a78c049392ed2e771dde82bdf654`
- Frozen triplet manifest SHA-256:
  `abfbb5e1ffee9dbd28241db71aa5b90ff9740b5356e38a8d44cb96d4f16249e9`
- Validity/oracle reference SHA-256:
  `4f4b6e2bfbda1d6a1e5c9a6dc37e1e87d7a22e2c7418e45ede1ba05ef3458eb2`
- Final 22-member package SHA-256:
  `9971956536f83805d10bec78d17e374700d727bc00836e1fd4ff84000096686b`
- Hardware/decoder: H100, TP=1, eager execution, seed 42, temperature 0.6,
  top-p 0.95, batch size 4, maximum answer length 16,384.
- Each shard contains 96 frozen triplets and 288 condition outputs; shard 0
  and shard 1 are disjoint and together cover the full 192-triplet probe.

The passing pre-outcome gate is
`submission_gate_20260726T234500Z.json`. It independently established:

- BLCR aggregate allocation was 2/4 GPUs;
- exactly two BLCR-cluster H100 workers were physically idle;
- both exact A100 source jobs were still `RUNNING`, queried in their
  respective UAT and BLCR Ray clusters;
- both new Ray submission IDs were absent;
- both new S3 prefixes were empty;
- the S3 check ran only inside an idle BLCR worker using its mode-0600
  environment and returned only boolean prefix-emptiness.

The earlier `submission_gate_20260726T234000Z.json` is retained as a
failed preflight audit. It ran before submission and failed closed because
the Ray CLI's human-readable RUNNING message had not yet been normalized;
it produced no candidate outcomes.

At 23:56 UTC, while both candidates still reported `RUNNING`, a focused
test exposed an import-only occurrence-count bug in the optional post-run
H100 validator wrapper. The live runner does not invoke that wrapper and is
unchanged. The corrected validator hash and evidence boundary were frozen
before any terminal artifact in
`H100_VALIDATOR_PRETERMINAL_AMENDMENT_20260727.md`; 24 focused tests pass.

## Evidence boundary

These are execution facts only. A logical shard winner is the first candidate
to reach Ray `SUCCEEDED` with exit code zero, complete durable artifacts and
the independent H100 validator passing. Winner selection is based on terminal
validity and completion time, never answer metrics. Until that gate passes,
neither H100 candidate is outcome evidence and both A100 sources remain
authoritative live fallbacks.
