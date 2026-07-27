# POST-HOC CORRECTED ANALYSIS

The frozen analyzer failed before producing a report. This amendment changes no API data or primary definition; graph-derived sections are post-hoc corrected.

## Numerical results from the immutable raw run (post-hoc corrected analysis)

- N: 1162
- Auto accuracy: 0.9079173838209983
- Forced accuracy: 0.9104991394148021
- Difference (Auto - Forced): -0.002581755593803803
- Paired bootstrap 95% CI: [-0.023235800344234003, 0.017211703958691982]
- Exact McNemar p: 0.8672499070976053
- Transport-unknown lower scenario diff / CI: -0.004302925989672968 / [-0.024096385542168752, 0.015490533562822706]
- Transport-unknown upper scenario diff / CI: 0.0 / [-0.019793459552495785, 0.019793459552495674]
- Transport-unknown sensitivity interval: [-0.024096385542168752, 0.019793459552495674]
- Equivalence gate (strict ±0.5pp): False

All protocol, materialization, and answer failures remain incorrect in the all-record primary denominator. The externally reported equivalence conclusion is controlled by the transport-unknown sensitivity gate. Parsed Turn2 YES metrics and coverage are recorded in `statistics.json`.
