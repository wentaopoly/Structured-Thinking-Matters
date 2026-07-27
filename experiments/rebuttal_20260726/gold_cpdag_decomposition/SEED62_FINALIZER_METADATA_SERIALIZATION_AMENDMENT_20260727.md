# Seed-62 finalizer metadata-serialization amendment

Frozen on 2026-07-27 after Petko shard 1 reached terminal state and before
BLCR shard 0 reached terminal state.

## Trigger

The first offline verification of the admitted Petko terminal/tar chain
stopped before artifact extraction with
`metadata_contract_not_canonical_json`. Both preterminal metadata-contract
files are strict, sorted, pretty-printed JSON. The finalizer incorrectly
required their raw bytes to equal the compact canonical-JSON serialization,
although terminal capture and projection use their parsed object values.

No model answer, metric, summary, transition or arm outcome was read before
choosing this correction. The correction is symmetric across the two exact
submission IDs and cannot change candidate selection, task membership,
prompts, decoding, labels, answers or the exact cross-shard merge.

## Correction

The finalizer now:

1. requires each metadata contract to be a plain file;
2. requires the exact preterminal file SHA-256 listed below;
3. parses the file with the existing duplicate-key and non-finite rejecting
   strict JSON reader;
4. still requires the parsed object to equal the exact `selected_metadata`
   projected from the content-addressed raw Ray terminal response.

Frozen contract hashes:

- BLCR shard 0:
  `04d09ac170fedd584fa8ea9cdb6016a34d92ff14a6740508f0b4ad474f55720e`
- Petko shard 1:
  `021c86cde5113c3259e1163d27358d37c5e7c39240cb88618c8077c973ad020c`

The output-state name for a nonblocking local wait was also aligned with the
already implemented terminal/tar/S3-receipt wait state. This only corrects the
CLI exit status while evidence is pending.

## Verification

- corrected finalizer SHA-256:
  `9c2b82e1834398e9352ec817ba27956c928baa9ff534f055a31ec3e6c608bbb5`
- corrected focused-test SHA-256:
  `05a827de5a514da8f79ba0a1d68668c463b0ac54be0b8eda0decf9ed36dc7177`
- combined seed-62 focused suite: 20 tests passed;
- `py_compile`: passed;
- `git diff --check`: passed;
- Petko shard 1 strict validation after the correction:
  `shard_valid=true`, `validation_errors=[]`.

Per-shard `outcome_evidence` remains false by design. Only the exact
two-shard merger may emit final outcome evidence after BLCR shard 0 completes
and passes the same terminal, tar, independent S3-receipt and strict shard
checks.
