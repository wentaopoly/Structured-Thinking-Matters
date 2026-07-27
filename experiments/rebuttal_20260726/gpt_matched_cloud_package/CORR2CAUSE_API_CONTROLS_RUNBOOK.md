# Frozen Corr2Cause API controls

This package adds two controls to the released Responses-API Corr2Cause
package. They reuse the released `corr2cause_full.jsonl` source binding and
the exact `CausalAnalysis` CPDAG schema/tool-result materializer.

`auto-forced` is the Terra full-1,162 primary control. Both arms use the same
two structured turns, model, endpoint snapshot, reasoning effort, prompts,
tools, output caps, parser, and item order. The only Turn-1 request difference
is `tool_choice: "auto"` versus the forced `CausalAnalysis` name. Auto text or
malformed schema is terminal protocol failure; the item stays in the fixed
accuracy denominator and no replacement is permitted.

`prose` freezes a 360-item subset: all 180 YES items plus 180 deterministically
SHA-ranked NO items stratified by `num_variables` (NO allocation 1/8/13/84/74
for 2/3/4/5/6 variables). Its ID-list SHA-256 is
`f2d7d8c128ede1904a89ee9db76305aa31d5b76058fe4cb09642b42f1a9a5047`.
The six DirectPC/TwoTurnProsePC/Structured orders occur exactly 60 times.
DirectPC has one PC-prompted answer turn; the two other arms each have two
turns with equal Turn-1/Turn-2 caps. Structured always name-forces the released
CPDAG tool. Run it once per model, explicitly supplying the current endpoint
model ID; no historical/offline model is assumed.

## Run

Install the existing package dependency once: `pip install -r requirements.txt`.
Set the endpoint and credentials only in the shell; no credential is put in an
artifact.

```bash
export LLM_PROXY_BASE_URL='https://your-endpoint/v1'
export LLM_PROXY_API_KEY='...'
export GPT_MATCHED_ENDPOINT_SNAPSHOT='operator-attested-current-snapshot'

python gpt_corr2cause_controls.py --control auto-forced --model gpt-5.6-terra \
  --output results/terra_auto_forced_full --max-examples-in-flight 16
python gpt_control_report.py --results results/terra_auto_forced_full \
  --manifest manifests/corr2cause_full.jsonl --output results/terra_auto_forced_full_report.json

python gpt_corr2cause_controls.py --control prose --model gpt-5.6-terra \
  --output results/terra_prose_structured_360 --max-examples-in-flight 16
python gpt_control_report.py --results results/terra_prose_structured_360 \
  --manifest manifests/corr2cause_full.jsonl --output results/terra_prose_structured_360_report.json

python gpt_corr2cause_controls.py --control prose --model gpt-5.6-luna \
  --output results/luna_prose_structured_360 --max-examples-in-flight 16
python gpt_control_report.py --results results/luna_prose_structured_360 \
  --manifest manifests/corr2cause_full.jsonl --output results/luna_prose_structured_360_report.json
```

Each output has immutable `run.json` and append-only `raw_events.jsonl`.
Use the same command with `--resume`; changed model, manifest, endpoint,
snapshot, source hashes, arms, or concurrency is rejected. A raw event never
changes. A crash after `request_started` is recorded as
`request_interrupted_unknown_outcome` on resume and consumes a retry slot.

The offline report refuses malformed provenance, validates response model IDs,
reports logical calls, schema/tool compliance, accuracy, YES precision/recall/
F1, exact McNemar, 20,000-draw paired bootstrap CI, and a predeclared
NO-collapse status (`YES recall >= 0.50`). Failed items remain `null` in the
fixed denominator and are always incorrect: in particular, an invalid gold-No
item is never counted as a true negative. YES recall still uses every gold-YES
item as its denominator, whereas YES precision uses only parsed YES outputs.
The report separately exposes `invalid_total`, invalid items by gold class,
parsed coverage, and parsed-only accuracy/confusion. Reports are create-once
and are never overwritten.
