# API and token planning

## Logical calls

The new full control plans 4,648 logical calls:

`1,162 items * 2 arms * 2 turns`.

The completed StepGame experiment planned 4,320 logical calls:

`360 items * 2 models * (Direct1 1 + Prose2 2 + StructuredLLM 2 + GoldGraphLLM 1)`.

The planned full-call increase is therefore 7.6%. Adding one 256-request
qualification to each experiment gives 4,904 versus 4,576, a 7.2% increase.

The prior StepGame audit contains 3,797 successful response records, 234
recorded transient attempts, and one separately recorded unknown SSL attempt.
Those sum to 4,032 submissions if the categories are disjoint. New-run
submission projections report extra attempts as a fraction of 4,648 planned
logical calls:

- 0%: 0 extra attempts;
- 5%: approximately 232 extra attempts;
- 15%: approximately 697 extra attempts.

Failed and unknown attempts may have unobservable token or billing effects and
are reported separately.

## Token-volume scenarios

The prior 1,162-item Terra Forced structured arm recorded 2,324 successful
Turn-1/Turn-2 responses with:

- input tokens: 3,345,032;
- output tokens: 1,268,474;
- reasoning tokens, included in output: 966,920;
- total tokens: 4,613,506.

Assuming the new Auto arm has the same per-item/per-turn token volume as the new
Forced arm gives a reproducible center scenario of 9,227,012 total tokens.
Planning scenarios of 7.5M and 11.0M are approximately 0.81 and 1.19 times that
center. They are budget buffers, not confidence intervals.

StepGame successful responses recorded 3.535M total tokens. A simple
planned-success normalization is approximately 4.02M. The new token volume
should therefore be budgeted at roughly two to three times the prior
experiment, even though logical call count is only about 7% higher.

This file does not estimate monetary cost. StepGame used Terra and Luna, so
token ratios are not price ratios without a separately frozen per-model price
table.

