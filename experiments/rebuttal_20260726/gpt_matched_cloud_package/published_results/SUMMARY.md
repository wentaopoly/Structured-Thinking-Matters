# GPT-5.6 matched rebuttal results

This directory publishes the validated cloud-run metrics for package commit
`f337be020f92202b6be03da80eff7b0a458ed924`.

The endpoint snapshot attestation was
`llm-proxy.ftai.chat__20260726T061020Z__gpt56-matched-v1__f337be0`.
Terra was the primary experiment and Luna was an independent replication.

## Full matched results

| Model | Baseline accuracy | Structured accuracy | Difference | Paired bootstrap 95% CI | Exact McNemar p |
| --- | ---: | ---: | ---: | ---: | ---: |
| `gpt-5.6-terra` | 95.96% | 96.56% | +0.60 pp | [-0.34, +1.55] pp | 0.2649 |
| `gpt-5.6-luna` | 85.28% | 97.07% | +11.79 pp | [+9.55, +13.77] pp | 2.27e-28 |

Both runs contain 1,162/1,162 valid matched pairs with no validation errors and
exact returned model IDs. Terra's primary improvement is small and not statistically
significant. Luna's independent replication shows a large statistically significant
improvement. These results should therefore be reported as mixed rather than as a
universal significant gain.

Terra contains 4,648 successful response events, all on attempt 1. Luna contains
4,648 successful response events plus 16 explicitly recorded
`request_interrupted_unknown_outcome` events caused by the operator stopping the process
after a local parser mismatch. Those 16 requests were retried once during the approved
resume; no provider transport or rate-limit errors occurred.

## Runtime repair and concurrency provenance

The only failed full-run arm had already saved both successful API responses. Luna emitted
the terminal marker as `**Answer: Yes**`; the local parser initially recognized only the
unwrapped marker. The derived runtime parser now accepts exact bold-wrapped Yes and No
markers symmetrically. The affected checkpoint was repaired offline from its saved response
and passed the normal arm validator without an additional request for that structured arm.

Luna ran with concurrency 16 before the interruption and resumed with concurrency 64.
The boundary, interrupted arm identities, old/new code hashes, checkpoint hashes, and
archive hash are recorded in `luna_runtime_repair_v8_c64.json`. Concurrency changes only
cross-example scheduling; each example retains its deterministic internal arm order.

## Tool-choice probe

The separate Terra probe contains 50 counterbalanced examples:

- auto: 50/50 compliant successful responses;
- forced-name: 50/50 compliant successful responses;
- order: 25 `auto_forced`, 25 `forced_auto`;
- transport errors: 0.

This probe is descriptive and same-model; it is not a cross-model causal comparison.

## Published files

- `terra_full_metrics.json`: validated Terra full metrics.
- `luna_full_metrics.json`: validated Luna full metrics.
- `luna_runtime_repair_v8_c64.json`: resume and repair audit.
- `terra_toolchoice_probe_report.json`: 50-example probe report.
- `runtime_patch_f337be0_to_v8.diff`: exact derived runtime patch.
- `RELEASE_ASSET_SHA256SUMS.txt`: SHA-256 hashes for the GitHub Release archives.

The GitHub Release assets contain the complete Terra and Luna full checkpoints, the
tool-choice probe records, and the preserved failed Luna partial run.
