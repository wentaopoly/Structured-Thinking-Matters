# Qwen3.5/Qwen3.6 Full Corr2Cause Error Analysis

Scope: full Corr2Cause test set, 1162 samples, temperature 0.6, top_p 0.95.

Experiments:

| Alias | Directory | Model | Method |
|---|---|---|---|
| q35_base | `experiments/baseline-enhanced-full` | Qwen3.5-27B | baseline_enhanced |
| q35_struct | `experiments/structured-v2-full` | Qwen3.5-27B | structured_enhanced |
| q36_base | `experiments/qwen36-baseline-full-aligned` | Qwen3.6-27B | baseline_enhanced |
| q36_struct | `experiments/qwen36-structured-full-aligned-stopfix` | Qwen3.6-27B | structured_enhanced |

## Overall Results

| Run | Accuracy | F1 Yes | Precision Yes | Recall Yes | Pred Yes | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|
| q35_base | 0.9243 | 0.7301 | 0.8151 | 0.6611 | 146 | 27 | 61 |
| q35_struct | 0.9587 | 0.8636 | 0.8837 | 0.8444 | 172 | 20 | 28 |
| q36_base | 0.9269 | 0.7592 | 0.7746 | 0.7444 | 173 | 39 | 46 |
| q36_struct | 0.9552 | 0.8571 | 0.8478 | 0.8667 | 184 | 28 | 24 |

Takeaways:

- The structured method improves both models mainly by reducing false negatives on the minority Yes class.
- For Qwen3.5, structured reduces FN from 61 to 28 and FP from 27 to 20.
- For Qwen3.6, structured reduces FN from 46 to 24 and FP from 39 to 28.
- Qwen3.6 baseline is more recall-oriented than Qwen3.5 baseline: higher recall, lower precision.
- Qwen3.6 structured has slightly higher recall than Qwen3.5 structured, but more false positives; Qwen3.5 structured has the best full-set F1/accuracy here.

## Paired Method Effect

Comparing structured against baseline on the same model and same samples:

| Model | Baseline Wrong -> Structured Correct | Baseline Correct -> Structured Wrong | Both Wrong | Both Correct |
|---|---:|---:|---:|---:|
| Qwen3.5 | 56 | 16 | 32 | 1058 |
| Qwen3.6 | 54 | 21 | 31 | 1056 |

Rescued samples are concentrated in the harder part of the dataset:

| Model | Rescued by label | Rescued by n | Top rescued templates |
|---|---|---|---|
| Qwen3.5 | Yes 38, No 18 | n6 45, n5 11 | non-parent ancestor 16, has_collider 15, parent 13 |
| Qwen3.6 | Yes 27, No 27 | n6 33, n5 20, n4 1 | parent 16, has_collider 15, has_confounder 11 |

Interpretation: the structured representation is most useful when the question requires reading off CPDAG relations rather than doing a direct surface-level yes/no judgment. This is especially visible in n=6 samples.

## By Number Of Variables

| n | Model | Baseline F1 | Structured F1 | Delta | Baseline FN | Structured FN | Baseline FP | Structured FP |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 5 | Qwen3.5 | 0.860 | 0.912 | +0.053 | 8 | 5 | 8 | 5 |
| 6 | Qwen3.5 | 0.654 | 0.840 | +0.186 | 53 | 23 | 18 | 14 |
| 5 | Qwen3.6 | 0.823 | 0.903 | +0.081 | 6 | 1 | 16 | 11 |
| 6 | Qwen3.6 | 0.721 | 0.829 | +0.108 | 40 | 23 | 22 | 17 |

n=2 and n=4 contain no positive samples in this test split, so Yes-F1 is not informative for those groups. n=3 is already saturated by both methods. The real method signal is n=5/n=6.

## By Template

| Template | Model | N | Yes | Baseline F1 | Structured F1 | Delta | Baseline Recall | Structured Recall | Baseline FP | Structured FP | Baseline FN | Structured FN |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| has_collider | Qwen3.5 | 193 | 64 | 0.750 | 0.832 | +0.082 | 0.656 | 0.812 | 6 | 9 | 22 | 12 |
| has_collider | Qwen3.6 | 193 | 64 | 0.813 | 0.853 | +0.040 | 0.781 | 0.859 | 9 | 10 | 14 | 9 |
| has_confounder | Qwen3.5 | 193 | 18 | 0.722 | 0.839 | +0.116 | 0.722 | 0.722 | 5 | 0 | 5 | 5 |
| has_confounder | Qwen3.6 | 193 | 18 | 0.556 | 0.778 | +0.222 | 0.556 | 0.778 | 8 | 4 | 8 | 4 |
| non-child descendant | Qwen3.5 | 193 | 11 | 0.471 | 0.500 | +0.029 | 0.364 | 0.364 | 2 | 1 | 7 | 7 |
| non-child descendant | Qwen3.6 | 193 | 11 | 0.556 | 0.632 | +0.076 | 0.455 | 0.545 | 2 | 2 | 6 | 5 |
| non-parent ancestor | Qwen3.5 | 195 | 22 | 0.514 | 0.889 | +0.375 | 0.409 | 0.909 | 4 | 3 | 13 | 2 |
| non-parent ancestor | Qwen3.6 | 195 | 22 | 0.732 | 0.889 | +0.157 | 0.682 | 0.909 | 4 | 3 | 7 | 2 |
| parent | Qwen3.5 | 194 | 65 | 0.836 | 0.933 | +0.097 | 0.785 | 0.969 | 6 | 7 | 14 | 2 |
| parent | Qwen3.6 | 194 | 65 | 0.812 | 0.910 | +0.098 | 0.831 | 0.938 | 14 | 8 | 11 | 4 |

Strongest wins:

- `non-parent ancestor`: structured almost eliminates missed positives. This is the clearest evidence that an explicit CPDAG-like intermediate helps multi-hop directional reasoning.
- `parent`: structured strongly improves recall on direct-cause questions, while keeping false positives controlled.
- `has_confounder`: structured reduces false positives and improves recall for Qwen3.6.
- `has_collider`: structured improves recall, but it is also a major source of residual false positives.

Weakest area:

- `non-child descendant` remains hard. Positive support is small (11 positives), and both models still miss many positives. This suggests indirect descendant/ancestor relations are still not reliably recovered from the intermediate representation or are not reliably interpreted in Turn 2.

## Structured Pipeline Failure Modes

Structured failures are not primarily formatting failures.

| Run | Valid Turn-1 Analyses | Invalid Turn-1 | Structured Wrong | Wrong With Invalid Turn-1 | Wrong With Valid Turn-1 |
|---|---:|---:|---:|---:|---:|
| Qwen3.5 structured | 1090 / 1162 | 72 | 48 | 7 | 41 |
| Qwen3.6 structured | 1064 / 1162 | 98 | 52 | 12 | 40 |

Most wrong structured predictions occur even when Turn 1 produced a syntactically valid causal analysis. That means the main residual errors are semantic:

- the CPDAG analysis can encode a wrong edge/orientation/relation;
- or Turn 2 can misread a correct-ish intermediate representation;
- or the target relation, especially indirect descendant and collider/con founder questions, is under-specified by the fields the answer step attends to.

For Qwen3.6 structured, residual errors:

- False negatives: 24 total, mostly n=6. Templates: has_collider 9, non-child descendant 5, parent 4, has_confounder 4, non-parent ancestor 2.
- False positives: 28 total, mostly n=6/n=5. Templates: has_collider 10, parent 8, has_confounder 4, non-parent ancestor 3, non-child descendant 2, child 1.

Representative Qwen3.6 structured false negatives:

| Sample | n | Template | Hypothesis |
|---:|---:|---|---|
| 574 | 5 | has_collider | There exists at least one collider of B and C. |
| 643 | 6 | parent | D directly causes F. |
| 663 | 6 | non-child descendant | B is a cause for E, but not a direct one. |
| 679 | 6 | non-child descendant | C is a cause for F, but not a direct one. |
| 768 | 6 | non-parent ancestor | B causes something else which causes F. |
| 855 | 6 | parent | B directly causes E. |

Representative Qwen3.6 structured false positives:

| Sample | n | Template | Hypothesis |
|---:|---:|---|---|
| 321 | 5 | parent | A directly causes E. |
| 344 | 5 | non-parent ancestor | E causes something else which causes D. |
| 409 | 5 | non-child descendant | B is a cause for D, but not a direct one. |
| 518 | 5 | has_confounder | There exists at least one confounder of B and D. |
| 560 | 5 | has_collider | There exists at least one collider of C and E. |
| 561 | 5 | has_collider | There exists at least one collider of C and D. |

## Model-Level Difference

Qwen3.6 is more aggressive than Qwen3.5 in predicting Yes.

Baseline:

- Qwen3.6 fixes 50 Qwen3.5 baseline errors but introduces 47 new errors.
- Its wins are mostly true Yes samples (33/50), especially n=6.
- Its losses are mostly false positives (29/47 true No samples).

Structured:

- Qwen3.6 fixes 19 Qwen3.5 structured errors but introduces 23 new errors.
- It has slightly higher recall than Qwen3.5 structured (0.8667 vs 0.8444).
- It has lower precision (0.8478 vs 0.8837), causing slightly lower F1.

Paper-facing summary:

> The structured method improves over direct prompting by converting a single end-to-end yes/no judgment into an explicit causal-analysis step followed by a constrained answer step. The paired analysis shows that the gain is concentrated on hard n=5/n=6 examples and on templates requiring CPDAG-level reasoning, especially parent, non-parent ancestor, collider, and confounder queries. The method mostly reduces false negatives on the minority Yes class, indicating that direct prompting tends to under-detect entailed causal relations. Residual failures are not primarily parse failures: most wrong structured predictions have a valid intermediate analysis, suggesting that remaining errors are semantic errors in edge orientation, indirect-relation interpretation, or Turn-2 reading of the intermediate structure. Collider and indirect-descendant templates remain the main failure modes.
