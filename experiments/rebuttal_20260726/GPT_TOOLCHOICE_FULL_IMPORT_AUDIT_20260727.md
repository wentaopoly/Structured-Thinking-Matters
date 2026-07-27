# GPT-5.6 Terra full tool-choice control: import and reproduction audit

Audit time: 2026-07-27 10:01 CEST.

This file records data provenance and analysis boundaries. It is not rebuttal
wording.

## Source and local preservation

- Remote branch: `rebuttal/gpt56-matched-v1`
- Exact source commit:
  `6b3a5eb98314793ebb292920f7e28e083beca9a3`
- Commit subject: `feat: add Terra tool-choice full control results`
- Import method: exact `git archive` of the two newly added result trees;
  no merge or pull was performed over the dirty local evidence branch.
- Imported archive entries: 6,013
- Imported archive SHA-256:
  `3ad2d5aa24c89558fc6829f6b91791d5d44d6254d6e22d08745e6c4f8c6edb33`
- Imported paths:
  - `gpt_toolchoice_full_cloud_package/`
  - `gpt_toolchoice_full_analysis_amendment_v1/`

## Frozen identity

- Model: `gpt-5.6-terra`
- Snapshot:
  `llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd`
- Dataset: Corr2Cause full ID, paired `n=1,162`
- Treatment: only Turn-1 `tool_choice`, Auto versus forced named
  `CausalAnalysis`; each arm uses its own actually materialized graph in
  Turn 2.
- This is not a constrained-versus-unconstrained decoding experiment and not
  a Structured-versus-Direct method comparison.

The amendment manifest binds the immutable base inputs to these SHA-256
values:

- `freeze/freeze.json`:
  `74cbfbf2e3f969b15557bbacef3d3d39d0bfa49b583bdf56c2b0e0782df02707`
- `qualification/qualification.json`:
  `06de04d3f92847b6aecc7883f46c83d777517ef56f95f0458c46c6656ea68ab4`
- `campaign/results.json`:
  `8435bc4e1a9aac7c4877aba83ae1b102e229473d638214712601780d892d526a`
- `campaign/run_identity.json`:
  `c48535173a5d9e790c740fabe441e4c2a1b2611e5ff5726060ab221e51b3e11e`
- frozen `toolchoice_analysis.py`:
  `7e65e77b6a3625db598d0751fd5026c77ac4e71cacf7b81093f6ae4e76a92563`

## Primary result

| Quantity | Result |
| --- | ---: |
| Auto accuracy | 90.7917% |
| Forced accuracy | 91.0499% |
| Auto minus Forced | -0.2582 pp |
| Paired bootstrap 95% CI | [-2.3236,+1.7212] pp |
| Exact McNemar p | 0.86725 |
| Strict +/-0.5 pp equivalence gate | Not met |
| Auto Turn-2 parsed | 1,098/1,162 |
| Forced Turn-2 parsed | 1,098/1,162 |

The five unknown logical requests comprise three Auto requests and two Forced
requests across five different items. The worst-case sensitivity range for
the accuracy difference is [-2.4096,+1.9793] percentage points.

Among the 397 records where both generated graphs support a valid symbolic
query, all 397 produce the same symbolic truth across Auto and Forced. The
canonical graphs are identical for 359 and differ while preserving the query
truth for 38.

## Analysis boundary and reproduction

The original frozen analyzer did not complete reporting because its
separating-set lookup mixed `frozenset` and tuple key representations. The
published amendment is therefore explicitly labelled
`POST-HOC CORRECTED ANALYSIS`.

- It uses the same immutable raw run.
- It makes no new API request.
- It leaves the primary accuracy definition unchanged.
- It may support the final-accuracy comparison, but it must not be described
  as a successfully completed confirmatory frozen analyzer.

Local verification:

- Base package tests: 93 passed.
- Amendment tests: 3 passed.
- Total: 96 passed.
- Published `RESULTS.md` SHA-256:
  `46edc96d463267ab63d2f2a8095f67d24da3d98bb76b297268c19218dc3ffbab`
- Published `statistics.json` SHA-256:
  `6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe`
- Independent local rerun reproduced `RESULTS.md` byte-for-byte.
- The rerun's `statistics.json` differed only in
  `.input.checkpoint_directory`, `.input.manifest`, and `.input.results`,
  which contain machine-specific absolute paths.
- After deleting those three fields and canonicalizing with sorted JSON keys,
  the published and rebuilt content have the same SHA-256:
  `21a50e559f41c1140fc215f12b1dbb95724d8b00179c3e21096f7b789b38aa36`.

## Evidence-grade interpretation

This is direct evidence that, for the current Terra endpoint and this frozen
paired run, forcing the named Turn-1 tool did not yield a detectable
final-accuracy advantage. The point difference is small and the confidence
interval includes zero. It is not evidence of strict +/-0.5 pp equivalence,
does not reconstruct the behavior of the retired GPT-5.4-mini endpoint, and
does not compare GPT with Gemma under a common decoding implementation.
