# CLUTRR cross-task cloud package

This package runs a source-bound CLUTRR relation experiment with four result
arms: `Direct1`, `Gold1`, `Prose2`, and `Structured2`.  It is intentionally
offline-testable; live execution is limited to the OpenAI Responses boundary.

The core protocol has a query-blind first turn and a story-free second turn.
`Structured2` forces the closed `KinshipGraph` tool schema.  A response that
does not match the graph or exact JSON-answer grammar is recorded as
`item_protocol_incorrect`; it is never converted into an answer.
Turn-1 facts may be written in the explicit sentence direction or as one
declared inverse relation on the same disclosed adjacency; inverse forms are
normalized back to the visible edge.  New adjacencies and multi-hop derived
relations remain protocol failures.

The frozen confirmatory run is complete. Its primary transfer comparison is
negative for both Terra and Luna; see [RESULTS.md](RESULTS.md). The package
retains that result as a boundary condition and does not select a favorable
subset.

## Source conversion

Only official source commit `d045fae289d3746503677ceed7631c999202501e` is
accepted.  `clutrr_source.convert_official_csv` converts an explicitly
serialized official CSV and refuses ambiguous fields rather than guessing a
hidden graph.  Development and full conversion configurations select 64 and
320 examples, respectively, with fixed `PYTHONHASHSEED`, `random`, and NumPy
seeds recorded in source metadata.

Each output manifest item binds its content-hash identifier to the CSV SHA-256
and source row.  It materializes only selected visible edges, with one rendered
sentence per edge.  The audit-safe `gold_record` excludes the query, answer,
and any hidden edge.

## Durability

JSON checkpoints are written file-fsync -> `replace` -> directory-fsync.  If
the directory fsync fails after replacement, recovery treats the visible target
as replay-required instead of silently accepting it.  The stabilizer does not
follow symlinks or promote orphan temp files.

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

## Live execution

Live dependencies are frozen in `requirements-live.txt`.  The runner requires
three environment variables and refuses cleartext/query-bearing endpoint URLs:
`LLM_PROXY_BASE_URL`, `LLM_PROXY_API_KEY`, and a credential-free
`CLUTRR_ENDPOINT_SNAPSHOT`.

Run the frozen dev functional smoke before qualification:

```bash
uv run --no-project --isolated \
  --with-requirements requirements-live.txt \
  python clutrr_campaign.py \
  --manifest data/manifests/clutrr_dev.json \
  --output results/functional_smoke \
  --models gpt-5.6-terra gpt-5.6-luna \
  --concurrency 256 \
  --subset functional
```

Then run the representative mixed-shape qualification.  It tries only
`256 -> 128 -> 64`, stops at the first passing client-side SDK-call concurrency,
and never describes this as server-side concurrency:

```bash
uv run --no-project --isolated \
  --with-requirements requirements-live.txt \
  python clutrr_qualification.py \
  --manifest data/manifests/clutrr_dev.json \
  --output results/qualification
```

Use the emitted `QUALIFIED_CONCURRENCY` for the full frozen manifest.  The full
CLI additionally requires `--functional-results <smoke/results.json>` and
`--qualification-ladder <qualification/ladder.json>`; their endpoint snapshot,
models, protocol, code hashes, completeness, and selected concurrency must all
match.  Production CLIs bind the manifest to the packaged raw CSV, generation
metadata, official commit, row count, cell counts, and frozen SHA-256 values
before any API call.
