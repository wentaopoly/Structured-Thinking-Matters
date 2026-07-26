# StepGame prospective follow-up plan

Status: v2 amended and frozen before the first full StepGame campaign request.
The failed v1 capacity qualification and its rationale are retained; see
`PRELIVE_AMENDMENT.md`.

This experiment was selected after observing the negative CLUTRR result. It is
a prospectively frozen confirmatory follow-up, not an independent preregistered
replication. The CLUTRR result remains reported in full.

## Data

The source is the MIT-licensed SpatialLM-StepGame corrected dataset
(DOI `10.5518/1468`). Only `correct_noise` is used.

- Test: official `qa{k}_test.txt`, `k = 4, 6, 8, 10`. Within every
  `(k, label)` cell, examples are ordered by the frozen content-hash rule and
  the first 10 are selected: 360 examples.
- Development: the corresponding official validation files, one example per
  `(k, label)` cell: 36 examples.
- The nine labels are balanced. Difficulty and label breakdowns are
  descriptive only.
- Source hashes, archive hash, item IDs, manifests, and selection rules are
  frozen in `data/manifests`.

## Arms

Turn 1 is query-blind and Turn 2 is story-free.

- `Direct1`: story and query, one model call.
- `Prose2`: controlled natural-language explicit-fact inventory, then model
  readout.
- `StructuredLLM`: forced `SpatialConstraintGraph`, then model readout.
- `GoldGraphLLM`: frozen gold explicit graph, then model readout.
- `StructuredSolver`: deterministic local readout of the same validated
  `StructuredLLM` Turn-1 graph; no extra model call.
- `GoldSolver`: deterministic local readout of the gold graph; no model call.

Protocol failures remain incorrect in the full frozen denominator. Prose and
structured Turn-1 states accept only sentence-bound exact or declared inverse
explicit facts; derived facts and unknown adjacencies are rejected.

## Confirmatory claims

The sole strict-recipe primary estimand is
`StructuredLLM - Prose2`. Terra and Luna are tested separately with exact
McNemar and a 20,000-resample paired 97.5% bootstrap interval. Cross-model
strict-recipe transfer requires both models to have a positive effect,
McNemar `p < .025`, and interval lower bound above zero.

`StructuredSolver - Direct1` is a prespecified secondary system estimand under
the same per-model thresholds. It can support only a
typed-extraction-plus-deterministic-solver claim and cannot replace the primary
estimand. A result on only one model is model-specific. All estimands are
reported regardless of direction.

## Gates and stopping

- Gold-Solver must be 100% on all 36 development and 360 test examples before
  any model request.
- A representative qualification uses the actual `256 -> 128 -> 64` ladder.
  A candidate passes only when all logical requests return a completed response
  from the expected model, observed in-flight high-water equals the candidate,
  terminal transport/HTTP/model/completion/unknown counts are zero, and
  transient retries are at most 15% of attempts. Task-content parser validity
  is audited and aggregated but does not gate platform capacity; those failures
  remain incorrect outcomes in the full campaign. p99 latency is descriptive.
- During full execution, after at least 256 attempts, a transient retry rate
  above 15% causes an atomic checkpoint and partial archive before resuming at
  the next ladder value. Authentication/model/global errors hard-stop.
  Timeout or connection outcomes are unknown and may be resumed only
  explicitly with the same deterministic `Idempotency-Key`.
- No benchmark, manifest, difficulty, schema, prompt, parser, solver,
  estimand, or success criterion is changed in response to observed StepGame
  accuracy.

The machine-readable freeze artifact binds this plan, manifests, protocol,
solver, prompts, parsers, runner, and source files by SHA-256 before the first
API call.
