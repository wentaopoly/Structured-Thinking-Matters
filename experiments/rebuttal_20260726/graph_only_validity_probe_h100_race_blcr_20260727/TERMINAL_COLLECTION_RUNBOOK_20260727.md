# Read-only terminal collection amendment

`scripts/collect_graph_only_validity_no_premise_race_20260727.py` is the only
winner-selection path for this four-candidate, two-shard race. It never
submits, stops, cancels, or signals a Ray job, and it does not read S3 or
Kubernetes credentials.

An authorized read-only observer must place two immutable captures per
candidate in a private local staging directory (not in this repository):

- `<submission-id>.ray-terminal.json`: the exact Ray terminal response,
  retaining `status`, `driver_exit_code`, native Ray `start_time` and
  `end_time` fields as Unix epoch-millisecond JSON integers, and job
  metadata.  `start_time` must not exceed `end_time`; aliases such as
  `end_time_ms`, seconds values, floats, `NaN`/`Infinity`, and duplicate JSON
  keys are rejected.
- `<submission-id>.tar`: a tar created from exactly that campaign's durable
  S3-prefix artifact export or Ray-log artifact directory.

The tar is inspected before extraction; links, absolute/traversal paths,
duplicates, missing artifacts, wrong hashes, a nonzero exit, a nonterminal
status, or a validator error are all invalid/pending and never elect a winner.
The collector atomically publishes one isolated canonical directory per
campaign, revalidates it on every later pass, and writes a machine-readable
live status file. It publishes a final winner certificate only after both
logical shards have a winner. Winner selection uses only bound shard identity
and Ray terminal time (submission ID breaks exact ties); outcome metrics are
not read by the selector. It never combines artifact trees or duplicate work.

Example (the observer's staging directory is supplied explicitly):

```sh
python scripts/collect_graph_only_validity_no_premise_race_20260727.py \
  --evidence-root /secure/read-only/graph-only-terminal-captures
```

The H100 candidate additionally requires the corrected preterminal validator
hash recorded in `H100_VALIDATOR_PRETERMINAL_AMENDMENT_20260727.md`.

The schema-v2 winner certificate is an evidence cache, not merely a result
summary.  For every selected winner it binds the exact terminal capture and
input tar hashes, the canonical artifact-tree and validation-report hashes,
the launch (and H100 source-launch) hash, base and applied validator hashes,
and the H100 amendment hash.  On every later pass cached canonical artifacts,
the terminal capture, and all of those bindings are revalidated; any drift or
malformed certificate invalidates reuse and cannot elect a winner.

## Live worker-path observations

The following read-only observations were made while all four candidates were
still `RUNNING`. They are collection hints, not outcome evidence, and must be
rechecked immediately before any terminal copy:

- shard 0 A100: UAT pod `nmlp-uat-group1-worker-xrmfx`, package
  `_ray_pkg_dfdfc2aa2383883c42470128b47216e4c43e5a25`;
- shard 0 H100: BLCR pod `blcr-ray-cluster-gpu-worker-worker-476qp`, package
  `_ray_pkg_3e56ba155665770a31eeed05ddd6f6016ec41b53`;
- shard 1 A100: BLCR pod `blcr-ray-cluster-gpu-worker-worker-76m8k`, package
  `_ray_pkg_54f6d3e1b240cac9bf2bc53aec58aae6dff32814`;
- shard 1 H100: BLCR pod `blcr-ray-cluster-gpu-worker-worker-lwhkz`, package
  `_ray_pkg_3e56ba155665770a31eeed05ddd6f6016ec41b53`.

Each output directory is under that package root at the exact relative
campaign path stored in its pinned launch manifest. A terminal observer may
copy that directory only after a fresh exact-PID/path check and Ray
`SUCCEEDED`/exit-zero capture. The collector still treats the copied tar as
untrusted and repeats safe extraction, candidate binding and independent
validation.
