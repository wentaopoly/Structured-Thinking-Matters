# Rebuttal experiment completion summary

Last verified: 2026-07-27 12:31 CEST.

This document is a data handoff, not proposed rebuttal wording. Percentages
below are taken only from compiler slices currently marked `complete`.

## Completion state

All required GPU experiments and all four meta-review evidence tracks are
complete. No rebuttal GPU job is still running. The only pending compiler
slice is the optional Corr2Cause Luna/Terra
Direct/TwoTurn-Prose/Structured balanced-360 API control; it is not used in
any result below.

Machine-readable source index:

- `REBUTTAL_EVIDENCE_DATA_20260727.json`
- `REBUTTAL_EVIDENCE_DATA_20260727.md`

Evidence grades and mandatory limitations:

- `REBUTTAL_EVIDENCE_GRADE_GUIDE_20260727.md`

## Infrastructure objective completion

- The shard-03 replacement campaign was moved to H100 under the predeclared
  makespan rule in
  `full_seed_matched/qwen35-attested-fullid-fc05daec-20260726-v5c-blcr-h100-shard03.launch.json`.
  Failed pre-inference H100 queue attempts were recovered under new exact IDs;
  the final aggregate accepts one validated artifact per logical key and
  rejects metric-based duplicate selection.
- The resulting matched campaign contains all 24/24 required logical jobs and
  is the sole authority for the multi-seed table.
- The released UAT A100 was used for the independent Gold-CPDAG seed52
  decomposition. Its duplicate H100 racer also finished naturally; both were
  admitted and validated, and the outcome-blind two-terminal rule selected the
  earlier H100 terminal.
- No rebuttal GPU job remains active.

## 1. Multi-seed robustness

The matched Corr2Cause campaign is complete: 24/24 logical jobs, 1,162 items
per arm and seed.

| Seed | Baseline accuracy | Structured accuracy | Gain |
| --- | ---: | ---: | ---: |
| 42 | 92.60% | 96.13% | +3.528 pp |
| 52 | 94.49% | 95.35% | +0.861 pp |
| 62 | 93.55% | 95.96% | +2.410 pp |
| Three-seed mean | 93.55% | 95.81% | +2.266 pp |

Three-seed sample SDs are 0.947 pp for baseline accuracy, 0.407 pp for
Structured accuracy and 1.340 pp for the paired gain. All three gain
directions are positive, but there are only three seed-level observations.

YES-class means across seeds:

| Metric | Baseline | Structured | Difference |
| --- | ---: | ---: | ---: |
| YES precision | 84.38% | 86.49% | +2.11 pp |
| YES recall | 71.67% | 86.48% | +14.81 pp |
| YES F1 | 77.48% | 86.48% | +9.00 pp |

Authority:

- `full_seed_matched/collected/full_seed_aggregate_status.json`
- SHA-256 `4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee`
- compiler slice `full_seed_matched=complete`

## 2. Turn 1 versus Turn 2

### Gold-CPDAG decomposition

| Seed | Predicted/gold coverage | Predicted/gold all-record accuracy | Paired n | Predicted/gold paired accuracy |
| --- | --- | --- | ---: | --- |
| 42 | 117/128 vs 128/128 | 88.28% vs 96.09% | 117 | 96.58% vs 96.58% |
| 52, selected H100 | 118/128 vs 128/128 | 85.94% vs 96.88% | 118 | 93.22% vs 97.46% |
| 62 | 122/128 vs 128/128 | 92.97% vs 96.88% | 122 | 97.54% vs 97.54% |

For selected seed52, gold graphs rescue 4 errors and degrade 0 on the 118
paired actual answers. Across all 128 records, gold rescues 14 and degrades 0
because ten additional records lack a usable predicted graph. The selected
run has 102/128 exact-gold generated graphs and 118/128 well-formed generated
graphs.

Seed52 provenance:

- both duplicate racers naturally reached `SUCCEEDED`, exit 0;
- both terminal/tar chains and semantic reports validate;
- the frozen two-terminal selector chose H100 by native end time, 145 seconds
  before A100, without using model outcomes;
- pointer:
  `terminal_evidence_20260727/pointers/gold_seed52_shared_selector_v2.pointer.json`;
- pointer SHA-256
  `31a281abd1f85ab561e885ba84329b20a85a4c5c80aee853bb644c11511780b3`;
- certificate SHA-256
  `e053dd4b30544e62b05229c459a0c37e60575fa8842e419fd873fefb1d4583a5`;
- selected semantic provenance SHA-256
  `26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2`;
- compiler slice `gold_cpdag_seed52=complete`.

Required qualification: these are three bounded seed-level studies, not
three replications of the full four-arm factorial. The seed52 A100/H100 runs
are duplicate stochastic executions, not extra seeds or a hardware benchmark.

### Seed62 predicted/gold × with/no-premise factorial

All-record fail-closed accuracy on the frozen 128 IDs:

| Graph | No premise | With premise |
| --- | ---: | ---: |
| Predicted | 89.06% | 92.97% |
| Gold | 94.53% | 96.88% |

On the 122 predicted-graph-available records, gold minus predicted is +1.64
pp without the premise and 0.00 pp with the premise. Adding the premise changes
accuracy by +4.10 pp for predicted graphs and +2.34 pp for gold graphs; the
paired difference-in-differences is -1.64 pp.

Authority:

- `gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json`
- SHA-256 `3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17`
- compiler slice `seed62_factorial=complete`

Required qualification: label this `POST_HOC CORRECTED ANALYSIS`. The frozen
merger compared cluster-local absolute paths; a separate amendment removed
only that mismatch after source hashes and all substantive identities
matched. No model call was changed or repeated.

## 3. Intermediate validity and perturbation validity

Frozen n=64 exhaustive graph-theoretic audit:

- 53/64 generated intermediates are graph-theoretically valid CPDAGs;
- 3/64 are missing;
- this validates graph-theoretic CPDAG conditions, not every separating-set
  token or consistency with the original natural-language premise.

Graph-only validity-preserving probe:

- complete 192/192 triplets and 576/576 tasks;
- target-consistent counterfactual flip: 173/192 = 90.10%;
- serialization-control flip: 2/192 = 1.04%;
- paired difference: +89.06 pp;
- exact paired McNemar p = `6.68e-52`;
- counterfactual graph-truth accuracy: 180/192 = 93.75%.

Because Turn 2 receives only the graph and hypothesis, this probe removes the
original premise-versus-counterfactual-graph conflict. It remains a
graph-only CPDAG probe, not an SCM intervention or counterfactual benchmark.

Authority:

- `../rebuttal_20260725/cpdag_validity_audit_20260726/n64_full_cpdag_validity.json`
- `graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/`
- compiler slices `validity_audit=complete` and
  `graph_only_no_premise=complete`

## 4. Cross-task scope

The cross-task evidence is deliberately mixed:

- CLUTRR is a complete retained negative boundary result across both API
  endpoints and all four arms.
- StepGame is a positive bounded structured-deduction follow-up. The
  preregistered StructuredLLM minus Prose2 comparison is +12.50 pp for Terra
  and +51.94 pp for Luna, with positive bootstrap lower bounds and significant
  exact paired tests.

This supports transfer of task-specific typed-state externalization to a
spatial structured-deduction task. It does not establish transfer to
interventions, SCM counterfactuals or all structured tasks. Direct1 is near
ceiling and outperforms StructuredLLM on StepGame, and the prespecified
StructuredSolver-minus-Direct1 secondary comparison is negative.

Authority:

- `gpt_cross_task_cloud_package/`
- `gpt_stepgame_cloud_package/`
- `GPT56_CLOUD_RESULTS_AUDIT.md`
- compiler slices `cross_task_clutrr=complete` and
  `cross_task_stepgame=complete`

## 5. API inference-setting control

Terra Auto versus Forced tool choice on all 1,162 Corr2Cause records:

- Auto accuracy: 90.79%;
- Forced accuracy: 91.05%;
- Auto minus Forced: -0.258 pp;
- paired bootstrap 95% CI: [-2.324, +1.721] pp;
- exact McNemar p = 0.867;
- identical Turn-2 parse coverage: 1,098/1,162 = 94.49%.

This finds no detectable current-model final-accuracy advantage from forcing
the Turn-1 tool. It does not prove strict equivalence within the predeclared
±0.5 pp margin and does not reconstruct retired GPT-5.4-mini behavior.

Authority:

- `gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/`
- compiler slice `api_terra_auto_forced_full=complete`

Required qualification: label this `POST-HOC CORRECTED ANALYSIS`; the
reporting correction repaired a separating-set key representation defect
without making new API calls.

## Operational corrections that do not change results

1. The unused Gold one-winner v4 branch failed closed because its structural
   projection expected the A100 `returncode` field while the frozen H100
   runner writes `exit_code`. Both racers were allowed to finish; the
   pre-existing two-terminal selector was used instead.
2. The first finalizer attempt was blocked only by sandbox permission for a
   read-only local process audit. The identical finalizer passed with read-only
   permission.
3. The finalizer initially placed already canonical envelopes/reports under a
   private namespace while the compiler consumes the shared evidence-root
   namespace. A tested CAS publication repair copied the same hash-bound
   records to the expected locations. No model output, result, selection key
   or metric changed.

## Remaining optional experiment

The Corr2Cause Luna/Terra
Direct/TwoTurn-Prose/Structured balanced-360 API control remains unrun:

- package: `gpt_matched_cloud_package/`
- runbook: `gpt_matched_cloud_package/CORR2CAUSE_API_CONTROLS_RUNBOOK.md`
- compiler slice `api_luna_terra_prose_structured_360=pending`

It would refine the interpretation of Luna's large gain by testing whether a
generic second turn alone relieves NO-collapse. It is not required for the
four meta-review evidence tracks above, and no claim in this summary depends
on it.

## Final verification

- `python3 -m unittest discover -s tests -p 'test_*20260727.py'`:
  113/113 passed.
- The nine relevant 20260726 Gold/graph-only/CLUTRR test modules:
  59/59 passed under Python 3.12. The system Python 3.9 cannot import one
  legacy test annotation using `str | None`; this is a test-runtime syntax
  limitation, not a failed assertion.
- The evidence compiler was rerun after final Gold publication.
- Ten required compiler slices are `complete`; the one explicitly optional
  Luna/Terra prose-control slice is `pending`.
- `git diff --check` passes for the finalizer repair, its regression tests and
  the three handoff documents.
