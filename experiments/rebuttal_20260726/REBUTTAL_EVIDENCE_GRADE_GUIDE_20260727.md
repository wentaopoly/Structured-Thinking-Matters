# Rebuttal evidence grades, scope, and limitations

Last refreshed: 2026-07-27 12:31 CEST.

This is a data and provenance guide, not proposed rebuttal wording. A result
may be used as outcome evidence only when the referenced compiler slice is
`complete`. Running progress and a successful single shard are operational
evidence only.

## Grade definitions

- **A**: frozen, complete, item-level auditable evidence with an independently
  validated outcome artifact.
- **A with disclosed exception**: otherwise A-level evidence with a documented
  execution-gate override or corrected-analysis boundary that must accompany
  the result.
- **C**: descriptive or legacy evidence with an important provenance, scope, or
  design limitation. It may support a bounded observation, not a headline
  claim.
- **PENDING**: the required terminal, merge, or validation artifact is absent.
  No outcome claim is permitted.

The machine-readable source index, including exact source hashes and JSON
keys, is `REBUTTAL_EVIDENCE_DATA_20260727.json`.

## Evidence matrix

| Reviewer concern / evidence slice | Grade | What the evidence supports | Required limitation | Authoritative path and current gate |
| --- | --- | --- | --- | --- |
| Multi-seed robustness: matched full-seed Corr2Cause | **A** | The frozen Structured arm improves over its matched baseline for seeds 42, 52, and 62; all 24 logical jobs and all 1,162 items per arm are included. Gains are +3.528, +0.861, and +2.410 percentage points; the across-seed mean is +2.266 points. | Only three seeds; seed-level uncertainty is wide. This is not evidence of task or model universality. | `full_seed_matched/collected/full_seed_aggregate_status.json`; compiler slice `full_seed_matched=complete`, `outcome_evidence=true`, no validation errors. |
| Gold-CPDAG seed42, n=128 | **A, single-seed descriptive** | Gold graph coverage is 128/128 versus 117/128 for predicted graphs. On the 117 paired actual Turn-2 answers, both arms have 96.58% accuracy. The observed all-record gap is dominated by Turn-1 graph availability. | Does not by itself establish a three-seed decomposition. Fail-closed missing output must remain distinct from an ordinary classification error. | `gold_cpdag_decomposition/collected/nextron_seed42_validation.json`; compiler slice `gold_cpdag_seed42=complete`, outcome evidence true, run-error list empty. |
| Gold-CPDAG seed62, n=128 | **A, single-seed descriptive** | Gold graph coverage is 128/128 versus 122/128 for predicted graphs; all 122 paired actual Turn-2 answers are identical. | Same single-seed and coverage-vs-classification limitations as seed42. | `gold_cpdag_decomposition/collected/nextron_seed62_validation.json`; compiler slice `gold_cpdag_seed62=complete`, outcome evidence true, run-error list empty. |
| Gold-CPDAG seed52, n=128 | **A, single-seed descriptive** | Both duplicate racers completed naturally and were independently validated. The frozen shared selector chose H100 by native terminal time. On the selected run, predicted/gold coverage is 118/128 versus 128/128; all-record accuracy is 85.94% versus 96.88%. On the 118 paired actual answers, accuracy is 93.22% versus 97.46%: gold rescues 4 paired errors and degrades 0. Across all 128 records, the transition count is 14 rescued and 0 degraded because ten additional records lack a usable predicted graph. | This is one seed and n=128. The two racers are duplicate stochastic executions, not additional seeds or an unbiased hardware comparison. The one-winner v4 branch was not used: its H100 structural projection expected the A100 `returncode` field while the frozen H100 runner writes `exit_code`. Both runs were therefore allowed to finish and the pre-existing two-terminal selector validated both. A post-finalization repair changed only the CAS publication locations for already hash-bound envelopes/reports; no result or metric was recomputed or selected. | `terminal_evidence_20260727/pointers/gold_seed52_shared_selector_v2.pointer.json`, pointer SHA-256 `31a281…80b3`; certificate `e053dd…83a5`; selected H100 provenance `26067a…9a2`; compiler slice `gold_cpdag_seed52=complete`, both candidate envelopes `valid=true`, both semantic reports have `outcome_evidence=true` and no validation errors. |
| Seed62 predicted/gold × with/no-premise factorial | **A with corrected-analysis disclosure** | Complete frozen 128-ID factorial. All-record accuracy is predicted/no-premise 89.06%, predicted/with-premise 92.97%, gold/no-premise 94.53%, and gold/with-premise 96.88%. On the 122 predicted-available records, gold−predicted is +1.64 points without premise and 0.00 with premise; paired interaction is −1.64 points. This separates graph availability, graph content, and premise access in a bounded seed62 experiment. | Must be labelled `POST_HOC CORRECTED ANALYSIS`: the frozen merger compared worker-local absolute Ray session paths even though their paired content hashes were identical. A separate amendment removed only that error after all source hashes, the validation gate, unknown source fields, dataset/oracle/model/decoder/ID identities, and normalized runtime contracts matched. No new model calls. This remains one seed and n=128. | `gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json`, SHA-256 `3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17`; amendment merge/status records `e9e092…1355` and `618a12…e17`; compiler slice `seed62_factorial=complete`, outcome and merge valid, no remaining errors. |
| Frozen n=64 exhaustive CPDAG validity audit | **A** | Direct graph-theoretic validity auditing of generated intermediates and auditable failure types: 53/64 graph-theoretically valid and 3 missing. | Tests the encoded graph-theoretic CPDAG conditions. It does not certify token-level separating-set semantics or consistency with the original premise. | `../rebuttal_20260725/cpdag_validity_audit_20260726/n64_full_cpdag_validity.json`; compiler slice `validity_audit=complete`, source-specific grade A. |
| Legacy full-1,162 Turn-1 validity artifacts | **C** | Descriptive, reproducible full-split validity rates for the retained legacy artifacts. | Lacks the new experiment's immutable model/source provenance; the oracle-replaced E5 Turn-2 input is not an end-to-end Structured run. | `../rebuttal_20260725/cpdag_validity_audit_20260726/e5_full1162_cpdag_validity.json` and `l3_full1162_cpdag_validity.json`; compiler records source-specific grade C. |
| Graph-only validity-preserving counterfactual probe | **A** | On 192 complete triplets, target-consistent answer flip is 173/192 = 90.10%, while the semantic-preserving serialization control flips 2/192 = 1.04%; paired difference +89.06 points, exact McNemar p=6.68e-52. Counterfactual graph-truth accuracy is 93.75%. This removes the original premise/graph-conflict explanation for this probe. | A graph-only, no-premise CPDAG probe; not evidence about interventions, SCM counterfactuals, all prompts, or universal graph following. The administratively stopped A100 partial run is excluded from outcome claims. | `graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/`; compiler slice `graph_only_no_premise=complete`, merged outcome evidence true. |
| Terra Auto-vs-Forced, full n=1,162 | **A with corrected-analysis disclosure** | In the current Terra run, forcing the named Turn-1 tool does not show a final-accuracy advantage: Auto 90.79%, Forced 91.05%, Auto−Forced −0.258 points, 95% CI [−2.324,+1.721], McNemar p=.867; coverage is identical at 1,098/1,162. | Must be labelled `POST-HOC CORRECTED ANALYSIS`: the frozen analyzer had a separating-set key representation defect; correction made no new API calls. The CI does not prove equivalence within ±0.5 points and does not recreate retired GPT-5.4-mini behavior. | `gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/`; compiler slice `api_terra_auto_forced_full=complete`. |
| CLUTRR cross-task | **A with execution-gate override, negative boundary result** | Complete retained negative result across both endpoints and all four arms; it establishes a boundary where this particular typed latent-object recipe did not transfer. | The p99 latency exceeded the preregistered execution gate and continuation used an explicit user override. It is not positive transfer evidence and not a field-for-field Corr2Cause replication. | `gpt_cross_task_cloud_package/`; compiler slice `cross_task_clutrr=complete`; package index records `A_WITH_EXECUTION_GATE_OVERRIDE` and 2,560 validated terminal records. |
| StepGame cross-task | **A, bounded prospective follow-up** | Frozen 360-item primary StructuredLLM−Prose2 comparison is positive for both endpoints: Terra +12.50 points and Luna +51.94 points, with positive bootstrap lower bounds and exact paired tests. | StepGame was selected after observing the CLUTRR negative result. Direct1 is near ceiling and beats StructuredLLM; the prespecified StructuredSolver−Direct1 secondary comparison is negative. The evidence supports bounded spatial structured deduction, not intervention/SCM/counterfactual transfer or universal improvement. | `gpt_stepgame_cloud_package/`; compiler slice `cross_task_stepgame=complete`; 4,320/4,320 terminal records and byte-exact statistics rerun. |
| Luna/Terra Direct/TwoTurn-Prose/Structured balanced-360 control | **PENDING, optional** | The protocol and local package tests only. | No remote reports exist in this workspace, so there is no outcome evidence about Luna's two-turn effect or a prose control. | Expected: `gpt_matched_cloud_package/results/{terra,luna}_prose_structured_360_report.json`; compiler slice `api_luna_terra_prose_structured_360=pending`. |

## Claim boundaries that must survive final aggregation

1. Multi-seed evidence is complete and positive, but has only three seed-level
   observations.
2. Gold seed42/52/62 and the seed62 four-arm factorial are complete. They
   establish a consistent bounded decomposition across three separate
   seed-level studies, but only seed62 has the full predicted/gold ×
   with/no-premise factorial. Do not describe all three seeds as four-arm
   factorial replications.
3. Constrained decoding is supported as improving reliable structured-state
   materialization/coverage. The current evidence does not establish improved
   semantic validity conditional on successful parsing.
4. The graph-only probe demonstrates strong semantic dependence on the supplied
   CPDAG state under its no-premise condition; it is not a universal graph-use
   or causal-intervention result.
5. Cross-task evidence is mixed: CLUTRR is a retained negative boundary and
   StepGame is positive bounded transfer. Neither establishes transfer to SCM,
   intervention, or real-world causal reasoning.
6. Progress counters, a terminal job without admitted artifacts, or a valid
   single shard are never outcome evidence.
