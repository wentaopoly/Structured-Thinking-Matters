# Gold seed-52 H100 race: pre-live amendment

Frozen before the first H100 submission request for race version 2 on
2026-07-27.

The user explicitly authorized using any released H100 to accelerate slow
non-H100 rebuttal work. The original race gate required all 24 matched
full-seed shards to have already validated. That would leave an H100 idle even
when every remaining full-seed logical key was already assigned to one
independent running H100 job.

The gate amendment first introduced for attempted race version 2 and retained
unchanged by the active version 4 therefore permits the gold seed-52 H100
duplicate only when either:

1. all 24 matched full-seed keys have validated; or
2. every not-yet-validated key is attested as uniquely `RUNNING`, while the
   invalid, unreachable, unassigned, and duplicate-active sets are all empty.

The gate still requires exactly one idle and unreserved UAT H100, the original
A100 gold seed-52 job to remain `RUNNING`, a fresh timestamped attestation, and
distinct campaign, submission, and S3 identities. The H100 job cannot replace
or overwrite the A100 job. No loser may be stopped until one candidate has
terminal exit code zero, complete durable artifacts, and an independent
validator certificate.

The two graph-only A100 shards were not selected for this H100 because their
observed remaining-time estimates were materially shorter than the gold
seed-52 A100 tail. The race therefore targets the current longest independent
rebuttal path.
