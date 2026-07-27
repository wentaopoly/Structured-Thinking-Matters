# Graph-only liveness v3 mapping revocation

Revocation time: 2026-07-27T07:27:33Z.

This append-only record revokes and quarantines the unused graph-only shard-0
liveness v3 policy, amendment, selector and certificate namespace.

## Reason

The frozen v3 policy incorrectly treated
`raysubmit_GraphOnlyNPH100UAT0V1` and
`raysubmit_GraphOnlyNP0A100V3` as jobs on the same UAT Ray head. The `UAT`
token in the H100 campaign name denotes the source shard, not the execution
cluster. Immutable terminal evidence proves that the H100 job actually ran
and was captured through the BLCR mapping
`f0df1875e5012fc81d34c51c5d28791d3cd91c7bcc6c54622166bad3f11b9037`.
The A100 job runs through the distinct UAT mapping
`a9979120f0c11ba0b64905965afa9a0eef68f1dfcfc0d7142d2e2068e7f97c34`.

Consequently, v3's same-Ray-head clock premise is false. No v3 selection
certificate may be created, accepted or used, and no v3 stop authorization
may be executed. A finalizer must reject schema/version 3 even if a file later
appears in that namespace.

## No action under v3

No v3 live capture, selection certificate, stop intent, Ray stop request,
result merge or finalizer execution occurred. No candidate outcome or metric
was used in finding the mapping error. The exact A100 terminal observer was
interrupted after reporting `RUNNING` at
`2026-07-27T07:26:25.745326Z`; this interrupted only the local read-only
observer, not the GPU job.

## Revoked state hashes

- partially revised and unreleasable selector:
  `1c1e24a13cd26c350b000348101e2a57146209592e1699a136acec9a91e1f6e1`;
- structural validator:
  `94f9e693feaf2d457004151d9555b7ca7cf2b1d9df02eda54e8ba6ecfe196c87`;
- v3-aware finalizer:
  `1bbced1f880d0d5db72764f79d4b9b240094beffeb85dc0f191c7baea093270d`;
- v3 amendment:
  `b258a06987e7a1d4b8af6aded4d1f80ee3747921b6f96d1850afbd9471a21f4e`;
- v3 policy:
  `2d0d4749beca34a7921dcb6f86e9c0b840016ca2c6b56dea1a1938bdf08abc6a`.

The immutable H100 terminal capture that exposed the mismatch is
`43923236a3b49077e3dab19884ed9e125e178008fcca64cca04ef61103923f96`.

