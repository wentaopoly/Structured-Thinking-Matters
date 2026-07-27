# Graph-only shard-0 cross-cluster liveness amendment, v4

This append-only amendment is post-hoc and is not the original
preregistration. It supersedes no natural result and does not repair or reuse
the revoked v3 same-head premise.

The fixed H100 candidate
`raysubmit_GraphOnlyNPH100UAT0V1` ran on the BLCR head bound by mapping
`f0df1875e5012fc81d34c51c5d28791d3cd91c7bcc6c54622166bad3f11b9037`.
Its immutable terminal capture is
`43923236a3b49077e3dab19884ed9e125e178008fcca64cca04ef61103923f96`.
The fixed A100 candidate `raysubmit_GraphOnlyNP0A100V3` runs on the distinct
UAT head bound by mapping
`a9979120f0c11ba0b64905965afa9a0eef68f1dfcfc0d7142d2e2068e7f97c34`.
Version 3 is revoked by
`GRAPH_ONLY_LIVENESS_V3_MAPPING_REVOCATION_20260727.md`.

V4 proves only durable action order: the existing immutable H100 terminal
capture predates a durable selection-observation intent root; the first exact
UAT A100 GET occurs after that root; and the second exact GET occurs only
after the first capture is durably published and read back. BLCR and UAT
native timestamps are never compared. HTTP Date, local wall time, and local
monotonic time are corroborating capture evidence only.

Both A100 replies must project to exactly the fixed identity and status
`RUNNING`, with absent/null driver exit, exact frozen metadata identity, and
valid native start/end semantics. PENDING, any terminal state, an identity
mismatch, malformed or unreachable evidence, a broken/replayed chain, or a
binding mismatch produces no certificate and authorizes no stop. Unknown Ray
response fields are ignored and cannot influence the fixed projection.

Selection and stop never inspect graph answers, predictions, scores, metrics,
summaries, or candidate result values. The H100 structural eligibility record
is derived only from immutable terminal admission, capture, contract, source
proof, and admitted artifact file metadata/hashes. Full semantic validation
occurs only after selection and provides no fallback candidate.

If exact stop is explicitly executed, the A100 run is administratively
censored and cannot support backend replication, performance, or result
claims. Stop is dry-run by default, requires a fresh exact RUNNING preflight,
and may POST only `/api/jobs/raysubmit_GraphOnlyNP0A100V3/stop` on the frozen
UAT head. No broad or BLCR/H100 stop is authorized.
