# Seed62 factorial terminal collection runbook

This runbook is operational only. It does not authorize stopping, replacing,
or selecting a shard by its outcomes.

## Frozen pair

| Shard | Cluster | Submission ID | Ordered positions |
|---|---|---|---:|
| 0 | BLCR | `raysubmit_Seed62T2FactBLCR0V2` | 0:64 |
| 1 | Petko | `raysubmit_Seed62T2FactPetko1V2` | 64:128 |

Prepared specifications:

- `seed62-factorial-shard0-blcr-v2.collection-spec.prepared.json`
- `seed62-factorial-shard1-petko-v2.collection-spec.prepared.json`

## Per-shard terminal evidence

Do not collect outcome evidence until the exact Ray job is `SUCCEEDED` with
exit code zero and the final S3 receipt exists.

For each shard:

1. Save the raw terminal Ray job JSON as the prepared spec's
   `ray_terminal_json`. The strict collector accepts either `exit_code` or
   Ray's raw `driver_exit_code`.
2. Retrieve the exact campaign S3 prefix into the prepared `artifact_dir`.
   Preserve `s3_receipts/final.json` and
   `s3_receipts/final.artifacts.json`.
3. Record the S3 GET of `s3_receipts/final.json` using
   `seed62-factorial-remote-receipt-capture.template.json`; calculate
   `downloaded_receipt_sha256` from the downloaded file and use a UTC
   timestamp.
4. Record effective engine evidence using
   `seed62-factorial-runtime-observation.template.json`. The observation must
   be made from logs without reading answers or metrics.
5. Run
   `analysis/validate_seed62_factorial_collected_shard_20260727.py` with the
   paths and exact expected values in the prepared collection spec. A valid
   single-shard report must still have `outcome_evidence: false`.

## Exact two-shard merge

After both strict single-shard reports pass, invoke the merger from the
repository root with the two prepared `--out`/`--collection-spec` pairs in the
same positional order:

```text
python analysis/validate_seed62_turn2_factorial_crosscluster_20260727.py \
  --out experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/shard0_blcr_v2 \
  --collection-spec experiments/rebuttal_20260726/gold_cpdag_decomposition/seed62-factorial-shard0-blcr-v2.collection-spec.prepared.json \
  --out experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/shard1_petko_v2 \
  --collection-spec experiments/rebuttal_20260726/gold_cpdag_decomposition/seed62-factorial-shard1-petko-v2.collection-spec.prepared.json \
  --merged-report experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json
```

Only a report with empty `validation_errors`, `merge_valid: true`, and
`outcome_evidence: true` may be summarized as factorial outcome evidence.
