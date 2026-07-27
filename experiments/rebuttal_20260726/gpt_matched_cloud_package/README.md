# Matched GPT Responses-API experiment

This standalone, GitHub-ready package freezes the Corr2Cause matched GPT rebuttal
experiment. It has no S3 imports, dependency, storage path, or availability gate. All
checkpoints and archives are local. The frozen inputs are package-local:
`data/corr2cause_test.csv`, a full 1,162-row manifest, and an exactly 50-example
deterministic proportional-stratified smoke manifest under `manifests/`.

`gpt-5.4-mini` is unavailable and is never selectable. Select exactly one matched model:
`gpt-5.6-terra` (recommended primary capability/cost run) or `gpt-5.6-luna` (high-volume
replication). Baseline and structured arms share the exact selected model, proxy endpoint,
and required immutable snapshot identifier.

## Run

Install `pip install -r requirements.txt`, then from this directory:

```bash
export LLM_PROXY_BASE_URL='https://approved-proxy.example/v1'
export LLM_PROXY_API_KEY='secret' # API_KEY is also accepted
export GPT_MATCHED_ENDPOINT_SNAPSHOT='immutable-provider-snapshot-id'
python gpt_matched_preflight.py --model gpt-5.6-terra --execute
python gpt_matched_runner.py --manifest manifests/corr2cause_smoke.jsonl --model gpt-5.6-terra --output results/smoke_terra --max-pairs-in-flight 64
python gpt_matched_validate.py --manifest manifests/corr2cause_smoke.jsonl --results results/smoke_terra --output results/smoke_terra/metrics.json
python gpt_matched_archive.py --results results/smoke_terra --output archives/smoke_terra.tar.gz
```

For the full experiment replace the manifest with `manifests/corr2cause_full.jsonl` and use
a fresh output directory. `--max-pairs-in-flight` defaults to 1 and allows 1–64 independent
example pairs; each pair retains its deterministic internally alternating `BS`/`SB` arm
order. Checkpoints are atomically replaced after every request attempt, successful turn, and
completed arm. Resume rejects model, snapshot, config, endpoint, concurrency, or
manifest-hash drift, and reuses the exact saved turn-1 output. If a process dies after a
request begins but before its outcome is durable, resume records
`request_interrupted_unknown_outcome`, consumes that retry slot, and exposes its count in
validated metrics.

## Frozen protocol

The package uses the OpenAI **Responses API**, not Chat Completions. All calls have
reasoning effort `high`, 32,768 max output tokens in turn 1, 16,384 in turn 2, and a
480-second timeout. `max_retries=4` means at most **five total attempts**, with exact retry
delays 1, 2.2, 4.4, and 8.6 seconds; no request sends
`temperature` or `top_p`.

The generic `baseline_two_turn_free` arm uses the frozen two-turn free-prose controls. The
structured arm embeds the frozen CPDAG `CausalAnalysis` schema and
`SYSTEM_STRUCTURED_V2_TURN1`/V2 prompts from this repository: exactly six fields
`variables`, `skeleton`, `non_adjacent`, `v_structures`, `directed`, and `undirected`.
Primary structured turn 1 name-forces
`tool_choice={"type":"function","name":"CausalAnalysis"}` (recorded as
`tool_choice_mode=forced_name`), never resampling semantic noncompliance. Turn 1 must yield
exactly one `function_call`. Turn 2 includes that actual Responses
`function_call` item plus its `function_call_output`, making tool materialization auditable.

Final output must end in an unambiguous `Answer: Yes` or `Answer: No`. Empty, missing, or
ambiguous answers are checkpointed as unresolved errors—not coerced to `No`—and validation
rejects any incomplete manifest ID. Request events record timestamps, request provenance,
response IDs, and returned model IDs; validation requires exactly one nonempty returned model
ID across every completed record.

## Inputs, metrics, checksums

The CSV SHA-256 is `c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be`.
Smoke allocation preserves all `(label, num_variables)` strata, gives each at least one
example, then applies deterministic proportional largest remainder to exactly 50 IDs.
Manifest sidecars include SHA-256 metadata; `SHA256SUMS` covers frozen package code and
inputs. The validator reports accuracy, Yes precision/recall/F1, weighted F1, confusion,
per-variable metrics, paired contingency, exact McNemar p, and bootstrap paired-accuracy CI.

`gpt_toolchoice_probe.py` is a separate, counterbalanced 50-item, same-model/window
descriptive auto-vs-name-forced Turn-1 compliance probe. Auto text-only or malformed output
is recorded once as noncompliance and never semantically retried; its report is a compliance
rate, not a controlled GPT/Gemma comparison. It accepts the same 1–64
`--max-pairs-in-flight` range, runs independent examples concurrently, and preserves the
counterbalanced `auto_forced` or `forced_auto` order within each example. Resume requires
the same probe concurrency value. Any absolute cross-model comparison remains descriptive.

## Frozen API controls

The full Terra Auto-vs-Forced and balanced Luna/Terra DirectPC-vs-TwoTurnProsePC-
vs-Structured controls are documented in
[`CORR2CAUSE_API_CONTROLS_RUNBOOK.md`](CORR2CAUSE_API_CONTROLS_RUNBOOK.md).
They use `gpt_corr2cause_controls.py` and the create-once offline
`gpt_control_report.py`. Their raw JSONL ledger is append-only. A missing,
protocol-failed, or transport-failed prediction is recorded as `null` and is
always incorrect for fixed-denominator accuracy; it is never coerced to a No
or counted as a true negative. The report separately provides parsed coverage,
invalid counts by gold class, and parsed-only confusion/accuracy.

```bash
python gpt_toolchoice_probe.py \
  --manifest manifests/corr2cause_smoke.jsonl \
  --model gpt-5.6-terra \
  --output results/toolchoice_probe_terra \
  --max-pairs-in-flight 64
```

```bash
python -m unittest discover -s tests -v
```

The provider-snapshot string is an operator attestation; local code cannot prove provider
weights, hidden routing, or service changes are immutable.

This derived runtime package materializes the SDK-computed `output_text` property for durable
response serialization and enables user-authorized concurrency without changing protocol
semantics. Its final-answer parser recognizes the documented terminal `Answer: Yes` or
`Answer: No` suffix and an exact terminal Markdown bold wrapper (`**Answer: Yes**` or
`**Answer: No**`) as derived runtime repairs, while preserving the frozen parser's
case-insensitive bare final-line `Yes`/`No` tolerance (including trailing `.`/`!`); the frozen
prompt still requires the literal marker.

## Published cloud results

Validated full-run metrics, the Luna resume audit, the tool-choice probe report, release
asset checksums, and a concise interpretation are in
[`published_results/SUMMARY.md`](published_results/SUMMARY.md).
