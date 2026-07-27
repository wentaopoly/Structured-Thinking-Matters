# Frozen protocol

## Shared request contract

Both arms use the Responses API with:

- model `gpt-5.6-terra`;
- reasoning effort `high`;
- no requested `temperature` or `top_p`;
- `store=false`;
- Turn-1 maximum output 32,768 tokens;
- Turn-2 maximum output 16,384 tokens;
- the exact six-field `CausalAnalysis` schema.

The only arm difference is `tool_choice`.

## Turn 1

Turn 1 receives the original Corr2Cause premise and hypothesis because this
control reproduces the existing matched structured protocol. Its system prompt
requires a `CausalAnalysis` call and forbids a Yes/No answer.

A materialized state requires one and only one completed
`CausalAnalysis` function call. Its JSON arguments have exactly:

1. `variables`;
2. `skeleton`;
3. `non_adjacent`;
4. `v_structures`;
5. `directed`;
6. `undirected`.

Every field is a list of strings and `variables` is nonempty. Free text,
multiple calls, another tool, an extra field, malformed JSON, a wrong returned
model, or an incomplete response fails closed. Such failure receives no
semantic retry and suppresses that arm's Turn 2.

## Turn 2

Turn 2 uses the actual accepted function-call item from that arm plus a matching
`function_call_output`. It asks the model to evaluate the hypothesis against the
materialized CPDAG.

The final parser accepts a terminal `Answer: Yes` or `Answer: No`, including an
exact whole-marker Markdown wrapper such as `**Answer: Yes**`. It rejects a
partial wrapper, `NotAnswer`, an ambiguous pair of terminal markers, and any
body text after the terminal marker. Parser failures remain incorrect.

## Graph audit

Schema validity and semantic graph validity are distinct. The audit parses and
canonicalizes every pair, verifies the edge/non-edge partition, checks the PDAG,
enumerates all acyclic orientations for 2--6 variables, groups DAGs by skeleton
and unshielded colliders, and reconstructs the essential graph. Premise
satisfiability and query truth are separate from completed-CPDAG validity.

## Results and resume

Every logical request has an immutable identity containing package snapshot,
manifest hash, item ID, arm, turn, and canonical request hash. Checkpoints are
atomic. Resume rejects identity or frozen-hash drift, duplicate records,
foreign IDs, wrong concurrency, wrong model, ordinal gaps/duplicates, and a
persisted global hard stop. Every real transport terminal has a durable
process-wide ordinal and an outcome of `success`, `unknown`, or
`known_failure`; resume rebuilds the terminal sequence by ordinal. A local
unknown is final, is never replayed, and remains nonblocking below the frozen
limits of eight total and three consecutive unknown terminals. The full runner
requires the exact qualification artifact and binds its SHA-256 into
`run_identity.json`; the gate cannot be bypassed through the production CLI.
Qualification and full execution each hold a non-blocking `fcntl` process lock
for the complete live lifecycle, so a competing invocation fails before HTTP.
Their identities bind the complete 16-package dependency map and hash-lock
digest in addition to endpoint, SDK, pool, retry, and timeout settings.
Freeze, `SHA256SUMS`, and qualification files are committed with atomic
create-if-absent links. Existing paths are never replaced. A multi-file freeze
is not presented as a transactional filesystem operation: any complete partial
left by a crash or external race is retained, and later runs fail closed.

Raw artifacts include the credential-redacted canonical request shape,
response envelope, usage, wall-clock/monotonic timing, attempt classification,
transport terminal ordinal/outcome, and parser/audit result. Offline analysis
reconstructs both turns from the frozen builders and recomputes every request
identity. The primary report treats unknown arms as incorrect and adds paired
lower/upper extreme bootstrap sensitivity bounds before allowing the strict
`+/-0.5` percentage-point equivalence claim. Artifacts never include an API key
or Authorization header.
