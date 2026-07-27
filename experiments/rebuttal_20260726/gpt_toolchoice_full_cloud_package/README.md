# GPT Terra Auto-vs-Forced full control

This sibling package implements the prospective reviewer-facing control in
`FROZEN_PLAN.md`. It does not modify or reinterpret the published
`gpt_matched_cloud_package`.

The experiment reruns both `tool_choice="auto"` and a name-forced
`CausalAnalysis` arm on the same 1,162 Corr2Cause records and the same fresh
execution window, carrying each arm's actual graph into Turn 2. It measures
whether the API name-forcing flag changes materialization, CPDAG semantics, or
final answer accuracy.

## Safety order

The only valid live sequence is:

1. install the complete transitive dependency lock with
   `uv pip install --require-hashes -r requirements-live-lock.txt`;
2. run all offline tests and coverage;
3. verify the frozen package hashes;
4. pass an independent code/protocol/security review;
5. run the separate exactly-64 qualification over all 256 frozen probes;
6. validate the qualification artifact with the live gate;
7. invoke the full runner with that mandatory qualification path at configured
   request concurrency 64.

Qualification failure is a no-go. The production runner validates and binds
the qualification SHA before creating campaign output or issuing any request.
The earlier failed 256- and 128-concurrency qualifications are retained as
separate snapshots. This revision does not silently fall back below 64.
Qualification and full execution each hold a non-blocking OS process lock for
their complete live lifecycle; a competing invocation fails before dispatch.
Freeze, `SHA256SUMS`, and qualification use atomic create-if-absent commits and
never replace an existing path. A crash or external race may leave a complete
partial freeze pair; that state is preserved and all later runs fail closed.

A non-429 transport exception is a terminal unknown and is never retried or
replayed. Below the frozen circuit-breaker limits it fails only the affected arm
and the campaign continues; the eighth total or third consecutive unknown
terminal stops new scheduling. The final practical-equivalence gate uses
paired worst-direction bootstrap sensitivity bounds, not only the observed
fail-closed point estimate.

The live runtime is accepted only when all frozen dependency versions match
the lock digest
`fa31ee42d4ce43060af4bee5f8ce32d47fca3ed4a85bbdbdc0d0386c9ce9796b`.
Qualification and full-run identities both bind that digest, the runtime
dependency map, the exact endpoint host, the 64/64 connection pool, zero SDK
retries, and the 480-second timeout.

The API credential is read only from the configured environment or operating
system credential store. It must never appear in a command line, source file,
raw request artifact, response artifact, audit record, archive, or Git commit.

## Interpretation

Passing the strict `+/-0.5` percentage-point interval rule supports only a
within-run statement about the name-forcing flag. The experiment is not an
unconstrained-decoding comparison, does not identify a historical
Structured-vs-Direct effect, and is not additional cross-task evidence.

See `COST_PLAN.md` for the request and token budget.
