# Seed-62 factorial post-hoc path-correction audit

Status: `COMPLETE_POST_HOC_CORRECTED_ANALYSIS`

This is provenance and validation documentation, not rebuttal wording.

## Original frozen analysis

The two exact H100 shards completed successfully and independently passed:

- native Ray `SUCCEEDED` with driver exit zero;
- immutable terminal admission;
- content-addressed tar admission;
- worker-side exact S3 final-receipt capture;
- strict shard validation;
- normalized H100 software/model/decoder contract equality;
- frozen ordered-ID union and disjointness checks.

The frozen cross-cluster merger, SHA-256
`92843ab01caac6e2e55067897c5a31795c3483db8041bb27464865b4bc4a093e`,
then failed closed with the sole error
`cross_shard_frozen_identity_mismatch`.

Original immutable records:

- merge record:
  `finalizer_records/4cb6a650cdcd8bb2f0952b86048bec6bccccbff8589da75b0c0f6b10f37ad3fa.json`;
- failed status:
  `finalizer_records/04334f8e66f664e7cabe5869a4af4281cf3b5f4c238f6f76e7c0f966e836c585.json`.

## Diagnosed difference

The only invariant-manifest difference was the Ray worker-local absolute prefix
inside:

- `source.plan`;
- `source.results`;
- `source.validation`.

One shard used the BLCR Ray session path and the other used the Petko Ray
session path. The following identities were byte-identical:

- `source.plan_sha256`;
- `source.results_sha256`;
- `source.validation_sha256`;
- `source.validation_outcome_evidence`;
- dataset and oracle hashes;
- model revision/config/weight-index hashes;
- decoder configuration;
- global ordered IDs and their hash;
- runner, validator and receipt-hook hashes;
- normalized CUDA/vLLM/Transformers/Python/compiler/H100 contract.

Therefore the frozen failure was a local-path portability false negative, not
an outcome or model discrepancy.

## Isolated correction

The frozen merger and launch template were restored and retained unchanged.
A separate amendment:

1. reruns the exact frozen merger;
2. accepts no correction unless the original error contains exactly one
   `cross_shard_frozen_identity_mismatch`;
3. independently verifies that only the three named fields differ and that
   both differing values are absolute paths;
4. keeps all source hashes, the validation outcome gate, unknown source
   fields, and every other invariant exact;
5. removes only that single error and leaves every other frozen validation
   result untouched.

Amendment programs:

- `analysis/validate_seed62_turn2_factorial_crosscluster_posthoc_20260727.py`,
  SHA-256
  `c05f553f534578fe9fd2081e5fd27c51b9b573861a8cf75a3c0e59814c4b7e04`;
- `scripts/finalize_seed62_turn2_factorial_posthoc_amendment_20260727.py`,
  SHA-256
  `21b5bc31f74aff595c1d11aaf78a69d107b4f48525e02cd80d1468b2baa36e6b`.

No model, Ray, Kubernetes, or S3 request was made by the correction. It reopened
only already admitted local evidence.

## Corrected terminal evidence

- corrected merge record:
  `amendment_records/e9e092a5069241000e9fe62b6dd98fcbe36a034a49e41c8d4f16eafb36f51355.json`;
- corrected complete status:
  `amendment_records/618a122b9d1553277f10083724ffd1c297f074a4bf6091be323a0bc129e5ae17.json`;
- final merged report:
  `merged_report.json`, SHA-256
  `3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17`.

The final report has:

- `n=128`;
- `merge_valid=true`;
- `outcome_evidence=true`;
- `validation_errors=[]`;
- `post_hoc_correction.analysis=POST_HOC_CORRECTED_ANALYSIS`;
- frozen ordered-ID SHA-256
  `993059e8bea620209446cd5ecf17ce114eb9db4df2334b438e1d8b80ee91fce5`.

## Regression verification

- Original frozen suite: 16/16 tests passed.
- Amendment suite: 3/3 tests passed.
- The amendment tests reject:
  - any of the three source-content hash changes;
  - a changed validation outcome gate;
  - an unknown source-field difference;
  - a dataset identity change;
  - any attempt to overwrite a content-addressed amendment record with
    different bytes.
- `py_compile` and `git diff --check` passed.

