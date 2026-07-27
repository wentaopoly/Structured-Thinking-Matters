# Gold seed-52 symmetric race v4 pre-query amendment

Freeze time: 2026-07-27T07:15:14Z.

This is an append-only execution and provenance amendment. It is not outcome
evidence and it is not rebuttal wording.

## Timing and evidence grade

The two exact jobs were last known to be `RUNNING` at:

- A100 `raysubmit_GoldA100S52V3`:
  `2026-07-27T07:12:44.612481Z`;
- H100 `raysubmit_GoldH100SpecS52V4`:
  `2026-07-27T07:12:46.632096Z`.

Both read-only terminal observers were then interrupted without stopping,
signalling, restarting or otherwise modifying either Ray job. The jobs'
states at this amendment's freeze time are deliberately unknown. This is an
outcome-blind mid-run rule freeze made after launch and after the
last-known-both-running observations. It is not the original preregistration
and, at freeze time, is not claimed to be pre-terminal.

No new status or outcome query for either job is allowed until this file is
durably written and its SHA-256 has been read back. The first post-freeze
operation must be an outcome-free exact GET for both submissions. If both are
still `RUNNING` or `PENDING`, terminal-state monotonicity may support the
narrow factual statement that this freeze occurred while both jobs were
nonterminal. If either is already terminal, the rule remains fixed but must
be described conservatively as post-terminal and pre-outcome.

## Closed identities and launch proof

Authority is closed symmetrically to the two exact submission IDs above on
the frozen UAT Ray head/session mapping. Each candidate must be linked to its
pre-existing submission receipt and authoritative Ray job details, including
the exact entrypoint, runtime environment and metadata, immutable working
directory or code-package digest, seed 52, fixed 128-ID tier, hardware and
tensor-parallel request, launch manifest, mapping and source hashes. Identity
must not be inferred from a submission name or a post-hoc mapping. A missing,
duplicated, ambiguous or mismatched link fails closed.

Frozen launch and mapping inputs:

- A100 launch:
  `d8322e4353deb1522733e13ecafe9183071d8f92c787c133d6d908130677b7e1`;
- H100 v4 launch:
  `bbab45314cb3d0cbca4f7416e9ef24b80d32576fc64e9df4532e2e48bc5d0d59`;
- UAT control-plane mapping:
  `a9979120f0c11ba0b64905965afa9a0eef68f1dfcfc0d7142d2e2068e7f97c34`.

## Outcome-free structural eligibility

Before selection, code may receive only a typed allowlist projection:

- exact submission, cluster, Ray-head/session, role, hardware and TP identity;
- immutable launch, source, terminal, tar, artifact-tree and code hashes;
- terminal status, driver exit code and authoritative integer Ray
  `start_time`/`end_time`;
- required file names, types, byte sizes and byte hashes;
- strict JSON parse success, schema versions and record dimensions;
- exact frozen record IDs, order and completeness;
- the sparse A100 exit record's `returncode`.

Raw artifact trees are opaque content-addressed bytes to the selector.
Selector and structural-eligibility code must be technically unable to read
graph edges, predictions, labels, accuracy, metrics, semantic consistency or
result quality. The A100 sparse `finished_utc` may be format-checked and
retained only as non-authoritative audit metadata; it cannot affect
eligibility or ordering. Full semantic validation occurs only after the
winner certificate is frozen. A semantic failure then fails the experiment;
it cannot cause fallback to the other racer.

## Deterministic selection

Every role uses the same normalizer and structural contract. For all
structurally eligible terminal candidates known at the selector cutoff, the
winner is:

`min(authoritative Ray end_time, submission_id)`.

If exactly one candidate is terminal-eligible and the other is still
`RUNNING` or `PENDING`, selection requires two fresh, exact, same-Ray-head,
no-cache observations later than the terminal candidate's `end_time`, under
the frozen clock-skew policy. If either observation is terminal, it is saved
and normalized immediately and the terminal/terminal rule is used. Failure,
incomplete evidence, cache ambiguity, identity mismatch or non-authoritative
time fails closed.

Later loser state does not change a frozen selection. A later discovery of an
identity, source, cache or evidence-integrity fault requires an append-only
revocation or quarantine that blocks finalization.

## Publication, stopping and finalization

The complete selector certificate must bind the candidate and observation
projections, submission/launch proof, mapping, terminal, artifact, policy,
parser, collector, validator and source hashes, cutoff and deterministic
reason. Publication is temp write, file `fsync`, atomic rename, directory
`fsync` and read-back hash verification.

Only after an unrevoked complete certificate may an actuation-only exact
loser preflight run. An exact `RUNNING` or `PENDING` identity requires a
durable stop intent bound to the certificate before the exact Ray job-stop
request. Raw stop response and exact post-stop GET are preserved. A terminal
preflight causes no stop. Identity mismatch revokes and forbids stop. Crash
recovery always queries the exact submission before any retry. Broad,
prefix-based, process, pod, node or group stopping is forbidden.

The finalizer accepts only the selected artifact and an unrevoked complete
cross-racer certificate with matching hashes. It never merges racer outputs,
never changes selection using loser status or outcome, and never falls back
to the loser after semantic failure. An administratively stopped loser is
censored and cannot support cross-backend performance or reproducibility
claims.

## Frozen pre-amendment implementation inputs

These hashes identify the implementation state that existed when this policy
was frozen. Replacement v4 implementation files must be separately hashed
and bound into the selection certificate.

- shared collector:
  `2c9b7694473e98a48320043ef423d59c269fa24e35b36a32f1edbee04ac885cc`;
- gold finalizer:
  `d17cd5d5e9018e47b3deb543b9e5bd8add2c5d0e6ebfe1ea7849088384516624`;
- legacy protocol:
  `451476bf700acbe67c84dbad68b52e6469846fde226df4615a8a66446dd417cf`;
- legacy validator:
  `b4dcc56b8c42bf062b51ccea4b44c271522da1e39217bfdca35c256b3326ff16`;
- terminal capture:
  `603033891e16b9e2ed5e919157f81502359c0251e46ea83ab311989d656032d6`;
- terminal evidence core:
  `cb4bd930877392478f7818208731cbf8b74a18783716a13818f3707001cad667`.

