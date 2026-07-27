# Rebuttal experiment live status

Last refreshed: 2026-07-27 12:31 CEST.

This file is an operational and evidence index. It does not contain proposed
rebuttal wording. Counts for running jobs are progress observations, not
outcome evidence.

## Reviewer-concern coverage

| Concern | Experiment/evidence | State |
| --- | --- | --- |
| Multi-seed robustness | Frozen matched full-seed Corr2Cause campaign | Complete: 24/24 logical jobs terminal and independently valid |
| Cross-task scope | GPT-5.6 CLUTRR and StepGame packages | Complete: CLUTRR negative primary result retained; StepGame structured-vs-prose positive on Terra and Luna |
| Turn 1 versus Turn 2 | Gold-CPDAG seeds 42/52/62 n=128; seed-62 predicted/gold × with/no-premise factorial | Complete |
| Intermediate validity | Exhaustive CPDAG validator, full generated-graph decomposition, validity-preserving probe | Complete |
| Premise/graph conflict in probe | Graph-only validity-preserving original/counterfactual/permutation probe | Complete: 192/192 graph-only triplets, strict paired inference |
| YES-class imbalance | Per-seed and aggregate YES precision/recall/F1 | Complete |
| API inference setting | Terra Auto-vs-Forced tool-compliance pilot and full accuracy control | Complete: full n=1,162 paired final-accuracy control imported and independently reproduced; corrected-analysis boundary retained |
| Luna two-turn effect | Corr2Cause Luna/Terra Direct/TwoTurn-Prose/Structured control | Frozen balanced-360 control package tested locally but API calls not run |

## Completed headline evidence

### Matched full-seed Corr2Cause

- 24/24 frozen logical jobs are terminal and independently valid.
- Accuracy gains, Structured minus baseline:
  - seed 42: +3.528 percentage points;
  - seed 52: +0.861 percentage points;
  - seed 62: +2.410 percentage points;
  - across-seed mean: +2.266 percentage points.
- All three seed-level directions are positive. The n=3 seed-level
  uncertainty remains wide and is retained in the aggregate report.

Primary locations:

- `full_seed_matched/collected/full_seed_aggregate_status.json`
- `full_seed_matched/LAUNCH_STATUS.md`
- `../rebuttal_20260725/REBUTTAL_EVIDENCE_REPORT.md`

### Gold-CPDAG decomposition already complete

- Seed 42, n=128:
  - predicted/gold coverage: 117/128 versus 128/128;
  - all-record accuracy: 88.28% versus 96.09%;
  - on 117 paired actual answers, both arms are 96.58%;
  - net improvement is dominated by Turn-1 graph-materialization coverage.
- Seed 62, n=128:
  - predicted/gold coverage: 122/128 versus 128/128;
  - all-record accuracy: 92.97% versus 96.88%;
  - all 122 paired actual Turn-2 answers are identical;
  - decomposition counts: 23 Turn-1 construction errors, 9 predicted-graph
    Turn-2 errors, and 4 gold-graph Turn-2 errors.
- Seed 52, selected H100 run, n=128:
  - predicted/gold coverage: 118/128 versus 128/128;
  - all-record accuracy: 85.94% versus 96.88%;
  - on 118 paired actual answers: 93.22% versus 97.46%;
  - gold rescues 4 paired errors and degrades 0; including unavailable
    predicted graphs, the all-record transition count is 14 rescued and 0
    degraded;
  - 102/128 generated graphs exactly match gold and 118/128 are well formed.

Primary locations:

- `gold_cpdag_decomposition/collected/nextron_seed42/`
- `gold_cpdag_decomposition/collected/nextron_seed42_validation.json`
- `gold_cpdag_decomposition/collected/nextron_seed62/`
- `gold_cpdag_decomposition/collected/nextron_seed62_validation.json`
- `terminal_evidence_20260727/pointers/gold_seed52_shared_selector_v2.pointer.json`
- `terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json`

### Seed-62 predicted/gold × with/no-premise factorial

- Complete strict two-shard merge over the frozen 128 IDs.
- All-record fail-closed accuracy:
  - predicted graph, no premise: 89.06%;
  - predicted graph, with premise: 92.97%;
  - gold graph, no premise: 94.53%;
  - gold graph, with premise: 96.88%.
- On the 122 records with a predicted graph:
  - gold minus predicted is +1.64 percentage points without premise;
  - gold minus predicted is 0.00 points with premise.
- Adding the premise improves predicted-graph accuracy by +4.10 points and
  gold-graph accuracy by +2.34 points. The paired difference-in-differences is
  -1.64 points.
- This supports a bounded decomposition: missing Turn-1 graph materialization
  contributes to all-record error; on available graphs, gold content has a
  modest benefit in the graph-only condition, while the paired gap disappears
  when the original premise is also visible.
- The frozen merger initially failed closed because it compared
  cluster-specific absolute Ray session paths as source identity. A separate
  `POST_HOC_CORRECTED_ANALYSIS` amendment removed only that one error after
  proving the source content hashes, validation gate, all other manifest
  invariants and normalized H100 runtime contracts were identical. No model
  call was repeated, and the frozen merger retains its original SHA-256.

Primary locations:

- `gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json`
- `gold_cpdag_decomposition/collected/seed62_factorial/amendment_records/`
- `analysis/validate_seed62_turn2_factorial_crosscluster_posthoc_20260727.py`
- `scripts/finalize_seed62_turn2_factorial_posthoc_amendment_20260727.py`

### Cross-task packages

- CLUTRR: complete negative primary result, retained without subsetting.
- StepGame: frozen follow-up selected after CLUTRR and before full StepGame
  requests. Prespecified StructuredLLM minus Prose2:
  - Terra: +12.50 percentage points;
  - Luna: +51.94 percentage points.
- These results support structured relational deduction transfer, not SCM,
  intervention or counterfactual transfer.

Primary locations:

- `gpt_cross_task_cloud_package/`
- `gpt_stepgame_cloud_package/`
- `GPT56_CLOUD_RESULTS_AUDIT.md`

### Graph-only validity-preserving counterfactual probe

- Complete outcome-free selection and offline merge: 192/192 triplets,
  576/576 tasks, parse coverage 100%.
- Target-consistent counterfactual answer flip: 173/192 = 90.10%.
- Serialization-control flip: 2/192 = 1.04%.
- Paired difference: +89.06 percentage points; exact paired McNemar
  p = 6.68e-52.
- Triplet-bootstrap 95% CI:
  - target-consistent flip: [85.94%, 94.27%];
  - serialization flip: [0.00%, 2.60%];
  - paired difference: [84.38, 93.23] percentage points.
- Counterfactual graph-truth accuracy is 180/192 = 93.75%.
- This directly removes the original premise/graph-conflict explanation:
  Turn 2 saw only the graph and hypothesis, and the semantically equivalent
  serialization control remained stable.

Primary location:

- `graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/`

### Terra Auto-versus-Forced full accuracy control

- Complete paired Corr2Cause control on all 1,162 records with
  `gpt-5.6-terra`.
- Auto accuracy: 90.79%; forced-name accuracy: 91.05%.
- Auto minus Forced: -0.258 percentage points.
- Paired bootstrap 95% CI: [-2.324, +1.721] percentage points; exact
  McNemar p = 0.867.
- Turn-2 parse coverage is identical: 1,098/1,162 = 94.49% in both arms.
- This directly shows no detectable final-accuracy advantage from forcing the
  named Turn-1 tool in this current-model run. It does not establish strict
  equivalence within the prespecified +/-0.5 percentage-point margin, because
  the confidence interval is wider than that margin.
- The immutable raw run is complete, but the original frozen analyzer failed
  during reporting because of a separating-set key representation mismatch.
  The published result is therefore explicitly labelled
  `POST-HOC CORRECTED ANALYSIS`; it made no new API calls and preserved the
  primary accuracy definition. Local recomputation reproduced `RESULTS.md`
  byte-for-byte and the canonical statistics content after excluding three
  machine-specific absolute input paths.

Primary locations:

- `gpt_toolchoice_full_cloud_package/`
- `gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/`
- `GPT_TOOLCHOICE_FULL_IMPORT_AUDIT_20260727.md`

## GPU experiment completion

No rebuttal GPU job is still running. The two Gold seed-52 duplicate racers
both completed naturally:

| Cluster/GPU | Exact submission | Native terminal | Semantic validation |
| --- | --- | --- | --- |
| UAT A100 | `raysubmit_GoldA100S52V3` | `SUCCEEDED`, exit 0 | Valid, no validation errors |
| UAT H100 | `raysubmit_GoldH100SpecS52V4` | `SUCCEEDED`, exit 0 | Valid, no validation errors |

The frozen shared two-terminal selector chose H100 because its native terminal
time was 145 seconds earlier. This selection used terminal time and submission
ID only, not model outcomes. The authoritative pointer is
`terminal_evidence_20260727/pointers/gold_seed52_shared_selector_v2.pointer.json`;
certificate SHA-256 is
`e053dd4b30544e62b05229c459a0c37e60575fa8842e419fd873fefb1d4583a5`.
The evidence compiler reports `gold_cpdag_seed52=complete`.

### Race-control correction

Pre-actuation evidence review found that graph-only
`raysubmit_GraphOnlyNPH100UAT0V1` executed on the BLCR Ray head; `UAT` in its
campaign name denotes the source shard, not the execution cluster. The unused
same-head liveness v3 path was therefore revoked before any v3 capture,
certificate, stop or finalization. No result or metric was involved. The
revocation is
`terminal_evidence_20260727/GRAPH_ONLY_LIVENESS_V3_MAPPING_REVOCATION_20260727.md`.
A separately reviewed v4 protocol uses an append-only local action chain and
the exact BLCR/UAT mappings, not a cross-cluster native-clock comparison.
After a fail-closed implementation check exposed an expected-metadata
superset, the correction and failed attempt were recorded in an append-only
erratum and a new source-bound intent was published. Two exact chained UAT
GETs then proved the A100 candidate still `RUNNING`; certificate
`2870041ab6721c1a62bb5564fb5cc07421627946f0f4ef34230b0ae9abd90b6f`
validated independently. The exact A100 stop was issued only after a fresh
RUNNING preflight, and a subsequent exact GET confirmed native `STOPPED`.
The administratively censored A100 partial run is not used for any result or
performance claim.

For Gold seed 52, a symmetric one-winner v4 rule had been frozen while both
racers were live. H100 finished first, but that branch failed closed before
selection because its structural projector expected the A100 runner's
`returncode` field while the frozen H100 runner correctly writes `exit_code`.
No metric had been opened and no loser stop was attempted. Rather than relax a
post-terminal rule, A100 was allowed to finish naturally and the pre-existing
two-terminal selector validated both complete artifact trees. Thus the
published Gold result does not rely on the unapproved v4 one-terminal path.

The first local finalizer attempt also failed closed because the sandbox
blocked a read-only `ps` audit. The identical finalizer was rerun with
read-only permission and passed. After publication, the evidence compiler
exposed a CAS namespace mismatch: envelopes, validation reports and
provenance had been written under the finalizer namespace while the shared
compiler consumes the evidence-root namespace. A tested repair copied the
already canonical, hash-bound records to their expected content-addressed
locations; it did not alter or recompute any model outcome or metric.

Petko H100 shard 1, `raysubmit_Seed62T2FactPetko1V2`, completed naturally at
08:49 CEST with native Ray `SUCCEEDED` and driver exit zero. Its immutable
terminal capture and six-file content-addressed tar are admitted, and the
independent exact S3 GET of the frozen `s3_receipts/final.json` object passed.
The corrected strict collector also reports `shard_valid=true` with zero
validation errors. Per-shard outcome evidence remains false by design.
At that point the seed-62 merge remained fail-closed pending the same evidence
chain for BLCR shard 0.

BLCR H100 shard 0, `raysubmit_Seed62T2FactBLCR0V2`, subsequently completed
with native Ray `SUCCEEDED` and driver exit zero. Its terminal/tar admissions
and independent exact S3 final-receipt capture passed. Both shards are
individually valid, their ordered-ID union is the frozen 128 IDs, and the
post-hoc path-only corrected merge is complete with
`outcome_evidence=true`, `merge_valid=true`, and no remaining validation
errors.

## Immutable collection and validation

Authoritative evidence root:

`terminal_evidence_20260727/`

The shared protocol records, without outcome-based selection:

1. frozen Ray/Kubernetes control-plane identity;
2. exact raw Ray terminal response bytes;
3. strict projected terminal status, native end time and selected metadata;
4. a read-only worker-directory source proof;
5. one content-addressed tar with an exact safe-file manifest;
6. append-only terminal and tar admissions.

Core programs:

- `scripts/rebuttal_terminal_evidence_20260727.py`
- `scripts/capture_rebuttal_ray_terminal_20260727.py`
- `scripts/admit_rebuttal_kubectl_tar_20260727.py`

Graph-only selector:

- `scripts/collect_graph_only_validity_no_premise_race_20260727.py`
- `scripts/graph_only_cross_cluster_liveness_v4_20260727.py`
- `scripts/finalize_graph_only_no_premise_race_20260727.py`
- the complete outcome-free v4 certificate selects the naturally completed
  BLCR H100 shard 0 and the naturally completed shard 1;
- the finalizer merged and revalidated the exact 576 frozen tasks with zero
  validation errors.

Gold seed-52 selector/finalizer:

- `scripts/collect_gold_cpdag_seed52_race_20260727.py`
- `scripts/finalize_gold_cpdag_seed52_20260727.py`
- the legacy two-terminal path requires both exact candidates to be terminal
  and independently valid, with winner key native Ray
  `(end_time_ms, submission_id)`;
- the separately frozen symmetric v4 one-terminal path is locally repaired
  but remains `NOT_ADVISOR_APPROVED` after the maximum five reviews;
- no loser stop is currently authorized or attempted.

Seed-62 factorial finalizer:

- `scripts/finalize_seed62_turn2_factorial_20260727.py`
- `scripts/capture_seed62_s3_final_receipt_20260727.py` independently reads
  the exact frozen `s3_receipts/final.json` object after terminal/tar
  admission and requires byte equality with the admitted artifact;
- strict shard validator:
  `analysis/validate_seed62_factorial_collected_shard_20260727.py`;
- exact merger:
  `analysis/validate_seed62_turn2_factorial_crosscluster_20260727.py`;
- the symmetric metadata-serialization correction and its pre-outcome scope
  are recorded in
  `gold_cpdag_decomposition/SEED62_FINALIZER_METADATA_SERIALIZATION_AMENDMENT_20260727.md`;
- only the exact disjoint frozen 128-ID union can become outcome evidence.

The combined shared-core, selector and finalizer test suite passes 73 tests,
plus `py_compile` and `git diff --check`. The graph-only merge finalizer and
its selector/statistics dependencies additionally pass a focused 36-test
suite.

## Remaining API control ready for external execution

Package:

`gpt_matched_cloud_package/`

The package contains two frozen controls:

- Terra Auto versus Forced on all 1,162 Corr2Cause records, changing only
  Turn-1 `tool_choice`; this control has now been completed remotely and its
  result imported under the separately immutable
  `gpt_toolchoice_full_cloud_package/` and
  `gpt_toolchoice_full_analysis_amendment_v1/` trees;
- Direct PC versus TwoTurn-Prose-PC versus Structured on the same frozen
  balanced 360-record subset for both Luna and Terra; this remains unrun.

The runner preserves append-only raw request/response events and exact resume
identity. The offline report uses fail-closed accuracy: a missing, protocol
or transport outcome is always wrong and can never become a true negative.
It reports parsed coverage, invalid counts by gold class, YES
precision/recall/F1, exact McNemar and fixed-seed paired bootstrap intervals.
The complete package checksum manifest and 23-test suite pass locally. This
workspace made no API request; it imported the completed Auto-versus-Forced
run from remote commit `6b3a5eb98314793ebb292920f7e28e083beca9a3`.

Runbook:

`gpt_matched_cloud_package/CORR2CAUSE_API_CONTROLS_RUNBOOK.md`

## Rebuttal evidence data snapshot

The current pure-data snapshot is:

- `REBUTTAL_EVIDENCE_DATA_20260727.json`
- `REBUTTAL_EVIDENCE_DATA_20260727.md`

Completed slices include matched full-seed, Gold seeds 42/52/62, the seed-62
four-arm factorial, graph-only no-premise, the frozen n=64 validity audit,
explicitly grade-C full-1,162
legacy validity counts, CLUTRR including its negative result, StepGame for
both API models, and the full Terra Auto-versus-Forced accuracy control. Only
the optional Luna/Terra prose control remains explicitly `pending`; no live
progress count is promoted to outcome evidence. Every
numeric leaf has a source path, SHA-256 and JSON key or derivation. The
compiler's focused six-test suite passes.

## Terminal products

All required GPU terminal products are present: immutable terminal/tar
admissions, strict semantic reports, the Gold seed-52 shared-selector
certificate and pointer, the seed-62 factorial merge, and the rebuilt evidence
data snapshot. The only pending compiler slice is the separately documented
optional Luna/Terra prose API control.

No replacement submission, rebuttal prose finalization or external push is
authorized by these finalizers.
