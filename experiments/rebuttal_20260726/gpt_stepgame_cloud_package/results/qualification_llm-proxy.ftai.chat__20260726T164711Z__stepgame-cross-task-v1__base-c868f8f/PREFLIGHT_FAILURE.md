# StepGame v1 qualification failure

This pre-live qualification is retained as failure evidence and was never used
to start a full campaign.

- Endpoint snapshot:
  `llm-proxy.ftai.chat__20260726T164711Z__stepgame-cross-task-v1__base-c868f8f`
- Candidate concurrency: 256
- Logical requests / audited files: 256 / 256
- Observed in-flight high-water: 256
- Attempts: 256
- Known transient attempts: 0
- Task-protocol-valid terminal responses: 218
- Task-protocol failures: 38
- Full campaign API calls: 0

The v1 qualification design incorrectly treated task-content parser failures
as a platform-capacity failure. These failures are model outcomes that the
frozen full campaign already records as incorrect in the denominator. They are
not HTTP, transport, model-identity, or response-completion failures.

The subsequent v2 qualification amendment changes only this pre-live
capacity gate: task-protocol validity is audited and reported but is not a
capacity pass/fail condition. The full experiment parser, prompts, data,
solver, arms, estimands, denominators, and success thresholds remain unchanged.
