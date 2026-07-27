# Terra auto-vs-forced full Turn-2 control

Status: prospective plan approved before implementation and before any live
request from this package.

## Question and scope

This reviewer-facing control estimates the paired accuracy difference caused by
the Responses API `tool_choice` setting for `gpt-5.6-terra`.

- `Auto` uses `tool_choice="auto"`.
- `Forced` uses `{"type":"function","name":"CausalAnalysis"}`.

The system prompt, tool schema, model, reasoning effort, token limits, input
item, and Turn-2 protocol are otherwise identical. The Turn-1 prompt explicitly
instructs the model to call `CausalAnalysis` in both arms. This experiment
therefore tests the API name-forcing flag, not unrestricted decoding.

The estimand is the benchmark accuracy difference from one frozen paired draw
per item and arm in this run. It is not a long-run expectation over repeated
sampling and does not re-estimate the historical Structured-vs-Direct effect.

## Frozen data and ordering

The confirmatory denominator is all 1,162 rows in
`manifests/corr2cause_full.jsonl`. Its required SHA-256 is
`f29051b9acc61b8bdbfaa002ecb11908ddf430e902dd0fc9ba85bfe80ccab7bf`.
There are 982 `No` and 180 `Yes` labels.

The existing `interleaving_order` field freezes the pair submission order:

- `SB` maps to `auto_forced`;
- `BS` maps to `forced_auto`.

The mapping gives 581 items in each order. It may not be changed after freeze.

## Calls and fail-closed denominator

Every item has two arms and at most two calls per arm:

1. Turn 1 materializes that arm's actual `CausalAnalysis` function call.
2. Turn 2 receives that same function-call item, `call_id`, arguments, and the
   frozen `function_call_output`.

No graph is shared, repaired, inferred from prose, or copied across arms.
Invalid or absent Turn-1 materialization suppresses Turn 2 and is incorrect in
the 1,162-item all-record denominator. Invalid Turn-2 output is also incorrect.
Semantic noncompliance is never retried.

The full run has at most `1,162 * 2 * 2 = 4,648` logical model calls. The first
50 confirmatory items are an operational checkpoint, not an effect-dependent
pilot and not additional traffic.

## Scheduling and drift controls

The configured request concurrency is exactly 64. The full runner owns 32
item-pair slots, injects an `httpx` pool with both connection limits set to
64, and creates both Turn-1 requests for a pair within five seconds. The
adapter high-water is audited but is not represented as proof of 64
simultaneous TCP transmissions. Concurrency is never silently capped or
reduced. The request and response
timestamps, returned model, and any available provider version or fingerprint
are audited. A returned-model change, available stable-identifier change, or
pair-start gap above five seconds stops new scheduling and drains requests
that had already entered the adapter.

An `Idempotency-Key` is a deterministic local audit identifier unless the proxy
operator supplies a verifiable contract establishing server-side deduplication,
scope, retention, and replay semantics. Therefore an unknown request outcome is
never replayed. It is retained as a terminal local arm failure and counted
incorrect in the all-record denominator. A Turn-1 unknown suppresses only that
arm's Turn 2; the paired arm and later items may continue.

Only a qualifying `429` may receive a transport retry. A `5xx`, timeout, or
connection exception has an unknown processing outcome and receives zero
retries. The run globally stops before new submissions at either the eighth
unknown terminal in total or the third consecutive unknown terminal. These
limits are explicit frozen fields; they are not silent concurrency caps.
Submitted requests are not assumed to be cancelable without cost. A shared
attempt budget is reserved before every qualifying retry and hard-stops at 15%
of the 4,648 planned logical requests. Content, schema, graph, and answer
failures do not receive transport retries.

Every real transport terminal is assigned a positive, process-wide ordinal
under the same synchronization as the terminal counters. Checkpoints persist
that ordinal and one of `success`, `unknown`, or `known_failure`. Resume
requires the exact unique ordinal set `1..max`, reconstructs the terminal
sequence by ordinal rather than wall-clock completion time, never replays an
unknown terminal, and rejects a persisted global hard stop.

## Exactly-64 qualification

The capacity qualification is separate from confirmatory data. It freezes 64
requests of each shape:

- `Auto-T1`;
- `Forced-T1`;
- `Auto-T2`;
- `Forced-T2`.

Turn-2 shapes use frozen valid prerecorded predecessor `function_call` items,
arguments, `call_id` values, and matching `function_call_output` values. They do
not depend on Turn-1 qualification responses. The first 64 requests are
released by one barrier; the remaining 192 enter as slots become free. The
explicit `httpx` pool uses `max_connections=64`,
`max_keepalive_connections=64`, and SDK retries are disabled.

Qualification passes only if:

- the first 64 workers pass the ready barrier and adapter in-flight high-water
  is exactly 64, with the explicit 64/64 pool configuration recorded;
- all 256 responses are HTTP-successful, from the expected model, and
  `status="completed"`;
- each of the four shapes is 64/64 on those envelope checks;
- transport, HTTP, model, completion, and unknown terminal counts are all zero;
- all 256 audit records are durable, request-hash-bound, and complete;
- the configured and observed concurrency never changes.

Task-content parser validity is reported but does not redefine platform
capacity. Any gate failure is a no-go. The failed 256- and 128-concurrency
snapshots are retained separately; this revision never silently falls back
below 64, and qualification responses never enter the confirmatory denominator.

Freeze, checksum, and qualification paths are strict no-clobber evidence
targets. Existing paths fail before live dispatch. Each file appears only after
its complete bytes are durable; a partial multi-file freeze is preserved and
requires a new snapshot directory rather than automatic repair or overwrite.

## Primary statistics

The primary all-record contrast is:

`accuracy(Auto) - accuracy(Forced)`.

The report includes the paired difference, a deterministic paired-bootstrap
95% interval, and exact McNemar. McNemar is a difference test and is not
evidence of equivalence.

Observed fail-closed accuracy counts every transport-unknown arm as incorrect.
Because that convention can favor an arm asymmetrically, the report also
re-runs the same paired bootstrap on two item-level extremes. The lower
Auto-minus-Forced extreme assigns each Auto-unknown arm incorrect and each
Forced-unknown arm correct; the upper extreme reverses those assignments.
Non-unknown arms retain their observed correctness. The conservative interval
uses the lower extreme's lower endpoint and the upper extreme's upper endpoint.
It also reports affected logical calls, affected arms, and the per-item
`neither`/`auto_only`/`forced_only`/`both` pattern.

The strict practical-equivalence margin is `+/-0.5` percentage points, inspired
by the historical 0.60-point estimate. Equivalence is reported only when the
entire 95% paired interval lies within that margin. The only permitted
interpretation is:

> In this frozen run's one paired draw, the accuracy difference from the
> name-forcing flag was bounded within +/-0.5 percentage points.

No claim about preserving a historical effect is permitted. Margins of
`+/-1.0` and `+/-2.0` points are sensitivity descriptions only. If precision is
insufficient, the result is inconclusive and the margin is not widened.

At `n=1,162`, approximate 95% half-widths for paired discordance rates of
0.5%, 1%, 2%, and 5% are 0.41, 0.58, 0.81, and 1.29 points. The strict
equivalence target may therefore be underpowered even when the point estimate
is small. The strict equivalence result may be true only when the conservative
unknown-sensitivity interval lies strictly inside `[-0.005, +0.005]`. With no
unknown outcomes, this interval must exactly match the ordinary paired interval.

## Secondary mechanism audit

All mechanism metrics are secondary or exploratory and never change the
primary denominator:

- expected response envelope and exactly-one-tool-call coverage;
- exact six-field schema validity;
- pair parsing and skeleton/non-adjacent/directed/undirected partition checks;
- PDAG well-formedness and existence of a consistent DAG extension;
- completed-CPDAG validity via exhaustive enumeration for 2--6 variables;
- premise satisfiability and canonical graph equality;
- symbolic query correctness and Auto/Forced symbolic agreement;
- parsed Turn-2 coverage and `Yes` precision, recall, and F1;
- frozen label, variable-count, and query-template breakdowns.

The completed-CPDAG oracle reconstructs the essential graph of the enumerated
Markov-equivalence class. A directed edge must be compelled in every member and
an undirected edge must be reversible within the class.

## Change and stopping policy

Data, IDs, ordering, prompts, schema, parser, graph oracle, model, inference
settings, denominator, estimands, margins, and gates are frozen before the
qualification call. Any change after qualification creates a new snapshot and
requires a fresh qualification. Any such change after the first confirmatory
request invalidates the run for continuation; the partial evidence is retained
and a fresh run starts from zero.
