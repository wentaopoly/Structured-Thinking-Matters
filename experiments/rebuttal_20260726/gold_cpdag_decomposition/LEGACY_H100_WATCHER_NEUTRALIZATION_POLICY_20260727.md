# Legacy H100 watcher neutralization

`scripts/watch_gold_cpdag_h100_race_20260727.py` is a retained, disabled audit
surface. Every invocation returns noncanonical `disabled` state before cache,
job, tar, validator, certificate, pointer, status-write, or stop logic can be
reached. Existing legacy artifacts are preserved; they are never a shared-race
admission or authorization source.

The immutable preimplementation audit remains the historical process evidence.
Immediately before a shared-selector pointer is published, the selector also
requires a fresh strict invocation audit. Old watcher and certificate source
hashes are explicitly rejected.
