# Gold seed-52 shared selector v2

Authority is closed to `raysubmit_GoldA100S52V3` and
`raysubmit_GoldH100SpecS52V4`. The offline selector reads only shared-core
first-success terminal admissions and exactly one attributable tar admission
per identity. Both candidates must independently pass the same common gold and
provenance validation before a winner exists.

Selection is `min(native end_time_ms, submission_id)` and observes no outcome,
metric, or cross-candidate comparison. A missing, pending, malformed,
conflicting, differently mapped, or invalid counterpart is incomplete.

Publication is append-only in the shared evidence root. It binds candidate
envelopes, raw/capture/tar/artifact/report/launch hashes, selector and common
core hashes, and a fresh invocation audit proving the legacy watcher, process,
scheduler entry, and mutable legacy-status authorization paths are absent.
`automatic_loser_stop` is always false.
