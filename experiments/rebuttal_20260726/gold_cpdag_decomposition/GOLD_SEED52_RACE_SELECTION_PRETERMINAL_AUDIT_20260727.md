# Gold seed-52 A100/H100 race: preterminal selection audit

Audit time: 2026-07-27 05:32 Europe/Paris.

This is an execution-safety and provenance record, not rebuttal wording and
not outcome evidence.

## Live boundary at discovery

Both exact candidates were still `RUNNING` with no terminal result:

- A100: `raysubmit_GoldA100S52V3`;
- H100: `raysubmit_GoldH100SpecS52V4`.

The H100-only automatic watcher was interrupted before either candidate
terminated. It had created neither
`collected/uat_h100_seed52_v4/` nor
`collected/uat_h100_seed52_v4_winner_validation.json`. Neither Ray job was
stopped, restarted, signalled, or otherwise modified.

## P0 finding

`scripts/watch_gold_cpdag_h100_race_20260727.py` can collect and certify the
H100 after observing only the H100's `SUCCEEDED`/exit-zero state. It does not
observe or compare the A100 terminal record. Therefore a valid H100 that
terminates later could self-certify even if a valid A100 had already
terminated.

The A100 path in `scripts/watch_gold_cpdag_runs_20260726.py` is not symmetric:
it can publish a validated generic canonical artifact but does not issue a
race-candidate certificate. The pre-existing A100 `runner_exit.json` also
lacks fields required by the old single-role race validator. Thus the old
race machinery structurally favors H100 and does not implement the authorized
first-valid-terminal rule.

The old H100 cache path is also insufficient for winner reuse: its certificate
does not bind an immutable raw Ray terminal capture, native terminal time,
launch manifest, complete artifact tree, validation report, declaration,
runner exit, collector, validator, and protocol amendment.

## Required replacement contract

No seed-52 race winner or loser-stop authorization may be issued until one
shared fail-closed selector satisfies all of the following:

1. cover the two exact submission IDs above symmetrically;
2. retain immutable, strict-JSON Ray terminal captures for each candidate;
3. require native integer epoch-millisecond `start_time` and `end_time`,
   `start_time <= end_time`, `SUCCEEDED`, and driver exit zero;
4. independently safe-extract and validate each artifact tree against its
   exact campaign, launch, declaration, model, dataset, oracle, hardware and
   tensor-parallel contract;
5. order only independently valid terminal candidates by
   `(Ray end_time, submission_id)`, never by outcome metrics;
6. never combine A100 and H100 output records;
7. bind terminal capture, input tar, canonical artifact tree, validation
   report, launch, declaration, runner exit, collector, validator and protocol
   hashes in the winner certificate and revalidate every binding on cache
   reuse;
8. contain no submit, stop, cancel, signal, credential or remote-mutation
   path.

A loser may be considered for stopping only after that shared certificate and
a fresh post-validation live-loser attestation. Until then, terminal artifacts
may be copied and independently validated, but they remain race candidates
rather than a winner.

