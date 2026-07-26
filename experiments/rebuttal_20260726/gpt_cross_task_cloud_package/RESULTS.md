# CLUTRR GPT cross-task results

## Confirmatory result

The frozen full experiment contains 320 examples for each of
`gpt-5.6-terra` and `gpt-5.6-luna`. Protocol failures remain in the primary
denominator. The pre-specified comparison, `Structured2 - Prose2`, is negative
for both models.

| Model | Direct1 | Prose2 | Structured2 | Gold1 | Structured2 - Prose2 |
|---|---:|---:|---:|---:|---:|
| Terra | 69.06% | 70.63% | 17.81% | 34.06% | -52.81 pp |
| Luna | 68.44% | 55.00% | 22.19% | 34.06% | -32.81 pp |

For Terra, the paired bootstrap 95% interval for the primary difference is
`[-58.75, -46.56]` percentage points and exact McNemar
`p = 6.80e-42`. For Luna, the interval is `[-39.38, -26.25]` percentage
points and exact McNemar `p = 1.91e-19`. The bootstrap uses 20,000
item-level paired resamples with seed `20260726`.

This experiment does not provide positive cross-task transfer evidence for the
two-turn typed-graph recipe. It is retained as a negative result and a boundary
condition, not reinterpreted through a favorable subset.

## Error decomposition

`Gold1` is only 34.06% accurate despite 99.38% coverage on Terra and 96.88%
coverage on Luna. Its 409 valid wrong answers include 281 `no-relation`
predictions. This shows that graph-only relation composition is a major
bottleneck independent of Turn-1 extraction.

`Structured2` has 136 protocol failures across both models:

- 127 Turn-1 graphs contain at least one edge that is neither a visible fact
  nor a declared inverse on the same adjacency;
- 4 Turn-1 graphs duplicate an explicit fact;
- 5 Turn-2 answers are outside the closed ontology.

A strict replay against the sentence-bound visible facts found that all 127
rejected graphs still contain a real semantic direction or relation mismatch.
They are model extraction errors, not parser false negatives. The validator was
therefore not relaxed.

## Execution and recovery

The client-side qualification batch reached an observed high-water and maximum
overlap of 256 with 256/256 responses and no authentication, model, rate,
global-stop, or unknown outcomes. Its p99 latency was 189.97 seconds, above the
original 90-second latency gate; concurrency 256 was selected by an explicit
user override and this fact is preserved in the run metadata.

The first sustained full run recorded 3,612 responses, 360 retryable errors,
and 4 requests with unknown outcomes before a hard stop. Recovery reused the
640 durable item-model checkpoints and resent only the four unknown requests
with their original deterministic `Idempotency-Key`. The final recovery has
3,682 completed logical calls, 4,046 attempts, 3,682 responses, 360 retryable
errors, four explicitly authorized unknown retries, and all 2,560 arm records
in terminal states.

The machine-readable primary output is
`results/full_v2_recovery_c256_campaign_20260726T141000Z_c026058/statistics.json`.
