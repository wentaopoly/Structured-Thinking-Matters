# StepGame pre-live qualification amendment

This amendment was made after the v1 capacity qualification and before the
first full StepGame campaign request.

## Observed v1 failure

The frozen v1 qualification sent 256 representative requests at candidate
concurrency 256. It reached observed in-flight high-water 256 with 256 audited
attempts, zero known transient attempts, and no full campaign calls. The gate
failed because 38 completed responses did not satisfy the task-content parser:
28 `ProseT1` and 10 `StructuredT1` materialization failures across Luna and
Terra, as retained in the v1 audit artifact.

The failure exposed a design error in the pre-live gate: it treated model task
performance as platform capacity. The full campaign had already defined every
task parser failure as an incorrect outcome in the frozen denominator.

## Frozen v2 correction

The v2 qualification still uses the representative requests and the fixed
`256 -> 128 -> 64` ladder. Capacity pass/fail requires:

- the expected response object, model identity, and completed status;
- zero terminal transport, HTTP, model-identity, completion, or unknown
  failures;
- observed in-flight high-water equal to the candidate;
- known transient retries no greater than 15% of attempts.

The same formal task parser is still run for every completed qualification
response. Its validity and error are stored in each request audit, aggregated
in the qualification artifact, and independently recomputed by the live gate.
Task-protocol failures are descriptive and do not fail platform capacity.

This amendment does not change the official data, selected IDs, prompts, tool
schema, full-campaign parser, solver, arms, record denominator, estimands,
statistical tests, or success thresholds. The v1 failure evidence remains
versioned and is not overwritten.
