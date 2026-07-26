# Full-split generated-graph query decomposition

This directory contains an offline, zero-model-call decomposition of the
complete legacy structured seed-62 Corr2Cause run. It asks what answer the
model's generated graph itself defines for the fixed query (`z`) and compares
that value with the model's Turn-2 answer (`yhat`), the official label (`y`),
and an independently reconstructed solver truth (`y*`).

All 1,162 graph filenames, hashes, dataset rows, compact predictions, labels,
and variable counts pass the fail-closed input gates. The exhaustive
essential-graph validator accepts 980/1,162 graphs. No validator, query
evaluator, or independent solver error occurred.

## Main descriptive result

| Exact-valid generated graphs, n=980 | Official label | Independent solver sensitivity |
|---|---:|---:|
| Graph query correct | 961 (98.06%) | 976 (99.59%) |
| Turn-2 answer agrees with generated graph | 966 (98.57%) | 966 (98.57%) |
| Turn-2 answer correct | 955 (97.45%) | 966 (98.57%) |
| Both graph and Turn 2 correct | 951 (97.04%) | 964 (98.37%) |
| Pure Turn-2/readout error | 10 (1.02%) | 12 (1.22%) |
| Turn-1 query-wrong, Turn 2 faithfully follows | 15 (1.53%) | 2 (0.20%) |
| Answer overrides/bypasses wrong graph | 4 (0.41%) | 2 (0.20%) |

The difference between the two attribution views matters: the full benchmark
has 18 official-label/independent-solver disagreements. Thirteen apparent
official-label Turn-1 errors disappear in the solver sensitivity view.
Neither view is hidden or silently substituted for the other.

## Evidence level and limits

This is complete, hash-locked, deterministic offline analysis of a legacy
run, but the source run did not pin an immutable model revision. It is
therefore C-level descriptive evidence, not a replacement for the new
attested gold-CPDAG or full-seed campaigns.

The 182 invalid generated graphs are Turn-1 graph-validity/coverage failures.
They do not receive a coerced graph truth. Graph validity establishes
essential-graph semantics only; it does not establish premise consistency.
The `graph_override_bypass` label is behavioral bookkeeping, not a claim
about the model's internal mechanism.

## Files

- `structured_seed62_full1162.json`: row-level outcomes, all hashes,
  official and solver-sensitive decompositions, and stratification.
- `source_provenance.json`: S3 restore/completion lineage, evidence level,
  retained artifacts, and interpretation boundaries.
- `compact_predictions_source.json`, `final_evaluation_source.json`,
  `ray_status_source.txt`, `source_summary.json`: compact source evidence.
- `analysis/decompose_generated_graph_query_20260726.py`: deterministic
  fail-closed analysis.
- `tests/test_decompose_generated_graph_query_20260726.py`: six passing
  tests, including a real full-1,162 closure test.
