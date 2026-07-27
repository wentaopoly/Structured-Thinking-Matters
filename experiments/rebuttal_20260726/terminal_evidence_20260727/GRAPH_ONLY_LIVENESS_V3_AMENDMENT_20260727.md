# Graph-only shard-0 liveness amendment, v3

This is an append-only, post-hoc amendment to the graph-only shard-0 race.  It
does not alter the original preregistration or represent itself as having done
so.  The original terminal-only rule remains the description of the natural
race.  Version 3 is a separate, outcome-free liveness selection rule adopted
after the H100 shard-0 job had already produced immutable terminal-valid
evidence while the exact A100 shard-0 job remained live.

The H100 result is natural.  If the A100 job is stopped under this amendment,
that A100 run is administratively censored.  Its stop, any later terminal
state, and any artifact it may have produced cannot support a backend
replication, performance, accuracy, or outcome claim.  They are not selection
inputs.

V3 selects only from fixed identity/status/clock projections.  It reads no
answers, predictions, metrics, summaries, or candidate outcome values.  A
terminal-valid candidate wins if the other fixed candidate has two subsequent
authoritative exact-job observations in RUNNING or PENDING state.  If both are
terminal-valid, the symmetric ordering is `(end_time_ms, submission_id)`.
Any failed status, identity ambiguity, unknown projection field, missing
no-cache/Date proof, non-monotonic observation, incomplete hash binding, or
revocation fails closed.  The fixed identities are UAT mapping
`a9979120f0c11ba0b64905965afa9a0eef68f1dfcfc0d7142d2e2068e7f97c34`,
H100 `raysubmit_GraphOnlyNPH100UAT0V1`, and A100
`raysubmit_GraphOnlyNP0A100V3`.

The v3 certificate is an authorization prerequisite, not an actuation.  Stop
is a separate explicit operation, dry-run by default, and is limited to the
one exact A100 submission after a fresh exact no-cache preflight.  No list,
prefix, label, or broad-stop operation is authorized.
