# Gold seed-52 v4 round-five non-approval record

Status: `NOT_ADVISOR_APPROVED`

Canonical plan version: `gold-seed52-symmetric-race-v4.5`

Advisor review count: 5 (maximum configured rounds reached).

This is an operational safety record, not rebuttal wording and not experiment
outcome evidence. No Gold v4 certificate has been published and no Gold loser
stop has been attempted.

## Current plan

1. Admit only an exact native Ray `SUCCEEDED`/exit-zero terminal capture and
   its content-addressed remote-tree tar for either frozen racer.
2. Reopen the fixed launch receipt, job-details capture, terminal capture,
   mapping CAS, kubectl source proof, raw tar and structural files.
3. Select without reading `results.json`, `summary.json`, or
   `tier_decision.json`.
4. Permit an exact loser stop only through a certificate-bound,
   same-Ray-head, crash-safe, at-most-once actuation chain.
5. Run semantic validation only for the certificate-selected artifact and
   publish a content-addressed finalization pointer.

Because round five returned `PLAN_REVISE`, step 4 is not independently
approved and is not enabled by this record.

## Cumulative findings ledger

| ID | Finding | Disposition in current local code |
| --- | --- | --- |
| F1 | Launch attribution accepted caller-selected evidence | Fixed receipt/job-details paths and hashes; entrypoint, runtime and package are bound |
| F2 | Terminal capture provenance was under-validated | Exact endpoint, byte length, timestamp and pre/post mapping checks added |
| F3 | Tar admission did not reopen source proof | Kubectl source-proof CAS and all admission/tar bindings are reopened |
| F4 | Production `HTTPError` bypassed failure recording | Adapter retains status, headers and body |
| F5 | Published certificate did not recheck static anchors | Amendment, post-freeze record and terminal-core hashes are revalidated |
| F6 | Live requests could target another loopback Ray dashboard | Frozen mapping port and head/session checks added before and after each request |
| F7 | Production mapping observation changed `observed_utc` | Frozen observation timestamp is explicitly forwarded |
| F8 | Post-request mapping drift was not durable/revoking | Typed uncertainty record, raw capture and revocation added |
| F9 | POST/network and confirmation failures could be retried | Typed transport failures, accepted-pending record and revocation added |
| F10 | Crash after intent persistence could repeat POST | A pre-existing intent is a permanent no-retry fence |
| F11 | Changed preflight bytes could create another authorization | Fence scope is certificate plus loser submission |
| F12 | Concurrent processes could both create an authorization | Filesystem lock, rescan and atomic intent creation added |
| F13 | A record could precede its referenced raw response CAS | Raw CAS is written and verified first |
| F14 | Failed post-stop confirmation bytes were discarded | Locally fixed after round five: response CAS is written before an uncertainty record that binds status, headers and hash |

F14 was incorporated after the fifth review and therefore has no subsequent
Advisor approval. The current local verifier and adversarial tests have
SHA-256 values recorded by the test command output; this document does not
upgrade that local evidence into Advisor approval.

## Local verification after F14

- 42 combined tests passed:
  - symmetric v4 adversarial tests;
  - terminal evidence;
  - Gold finalizer and selector;
  - rebuttal evidence compiler.
- The synchronized two-caller stop test passed repeatedly and observed exactly
  one POST and one intent.
- The failed 503 confirmation test proved that its exact body CAS exists
  before the uncertainty record is published, and that the record binds the
  response status, headers and SHA-256.
- `py_compile` and `git diff --check` passed.

Current local hashes:

- `scripts/gold_seed52_symmetric_race_v4.py`:
  `46034fcf8c5a8e7d5cf4899c2b8e41d621c1417f741f39f0a64678184143c2a0`
- `tests/test_gold_seed52_symmetric_race_v4.py`:
  `423f7fb8b968441f38f319ba384bce202987d403fd68e6c843cb44afa4ff8dde`

## Available operational choices

1. Safe default used after this non-approval: do not enable v4 loser stop;
   allow both already-running racers to reach natural terminal state and use
   the existing two-terminal, non-destructive finalizer.
2. Obtain another independent security review outside the exhausted
   five-round route, then explicitly authorize the locally repaired v4 path.
3. Explicitly accept the residual `NOT_ADVISOR_APPROVED` status and enable the
   best-effort exact stop path.

Absent a new explicit choice, option 1 is authoritative.

## Explicit operational choice at 2026-07-27T09:27:37Z

The user clarified that the A100 and H100 executions are duplicate racers for
the same Gold seed-52 experiment and that only one complete result is needed.
This selects option 3 above; it does not change the status
`NOT_ADVISOR_APPROVED` and must not be represented as independent Advisor
approval.

The resulting fail-closed operational rule is:

1. do not stop either racer based on a progress counter;
2. require the first exact Ray `SUCCEEDED`/exit-zero candidate to have its
   immutable terminal capture and content-addressed tar admitted;
3. complete the frozen structural eligibility and certificate chain without
   reading outcome metrics;
4. only after certificate publication, issue an exact stop to the other
   submission if a fresh same-head preflight still reports it live;
5. semantically validate and publish only the certificate-selected artifact;
   a selected-artifact failure fails the experiment and never falls back to the
   loser.

The previously started paired two-terminal finalizer was interrupted before
either Gold admission existed, because it implements option 1 and is
incompatible with this newly explicit choice. The exact terminal and tar
collectors remain active.
