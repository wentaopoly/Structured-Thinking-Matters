# Gold-CPDAG no-premise Turn 2 protocol

Do not run this runner until the canonical collector/validator has published
`collected/uat_a100_seed52/`.  Seed42 is only a source-preflight fixture; its
hardware interaction is not a matched seed52 result. The runner has a full
local/GPU execution path, but this change starts no remote experiment,
submits no Ray job, and writes no S3 data.

Prepare locally (the output directory must be new/empty):

`python scripts/ray_gold_cpdag_turn2_no_premise_20260726.py --prepare-only --source-results .../uat_a100_seed52/results.json --source-plan .../uat_a100_seed52/frozen_plan.json --expected-source-sha256 SHA256 --expected-plan-sha256 SHA256 --out /tmp/no-premise-prepared --model-path PINNED_LOCAL_MODEL --model-revision PINNED_REVISION`

Then run `analysis/validate_gold_cpdag_turn2_no_premise_20260726.py` against
the resulting directory before any separately approved execution.
