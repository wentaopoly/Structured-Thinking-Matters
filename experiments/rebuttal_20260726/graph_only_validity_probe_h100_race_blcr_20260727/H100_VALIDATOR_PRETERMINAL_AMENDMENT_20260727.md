# H100 validator preterminal amendment

Frozen at 2026-07-26T23:56:09Z, while both H100 candidates still reported
`RUNNING` and before either candidate had terminal artifacts.

The execution runner and both live jobs are unchanged. A focused local test
found that the optional post-run H100 validator wrapper expected one textual
occurrence of the frozen A100 runner path, while the upstream validator
contains exactly two. Consequently, the packaged wrapper could not import;
it had not been invoked by either running shard.

The post-run wrapper is corrected only by changing the expected occurrence
count from one to two. Its two semantic substitutions remain:

- bind validation to
  `scripts/run_graph_only_validity_no_premise_h100_20260727.py`;
- require an H100 rather than an A100 in the persisted hardware attestation.

Hashes:

- packaged, non-importing wrapper:
  `cc7653d415aece3b308d413f97cecb977b59cbfc9f28740851183dcf6a136a7c`;
- corrected preterminal wrapper:
  `0443f28e67515b369613918874037a9dd492a04880e63510a0d6e1712b5ee9db`;
- unchanged live H100 runner:
  `f6c204c4fe5e81279482869e2f17c92acd2b14c0823b826daf56061472334f4e`.

The corrected wrapper and the existing A100/graph-only validation suite pass
24 focused tests. Any H100 winner certificate must use the corrected hash
above and preserve this amendment. This correction changes neither generated
answers nor winner selection, which remains first valid terminal completion
per logical shard independent of answer metrics.
