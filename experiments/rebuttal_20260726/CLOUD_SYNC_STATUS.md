# Rebuttal cloud synchronization status

Snapshot time: 2026-07-26 14:20 Europe/Paris.

This is an execution/evidence snapshot, not rebuttal prose. It records what
is synchronized to the cloud branch and which live outputs are necessarily
still pending.

## Snapshot contents

- frozen Corr2Cause test data and four weighted shard files;
- all rebuttal evidence directories dated 2026-07-23 through 2026-07-26;
- validated gold-CPDAG, validity-preserving probe, CPDAG-validity, YES-class,
  seed-provenance, GPT-5.6 matched, and CLADDER legacy audit artifacts;
- the exact full-seed and gold launch/migration manifests;
- the three currently validated full-seed shard payloads;
- live read-only collector status and fail-closed offline aggregate status;
- analysis, launch, collection, validation, and test code used for the
  rebuttal experiments;
- the GPT-5.6 Corr2Cause package and published Terra/Luna metrics;
- the GPT-5.6 Luna/Terra CLADDER cross-task package when its package gate
  passes.

## Live boundary

At snapshot time, the authoritative 24-job full-seed matrix has 3 validated
shards, 4 running jobs, 17 pending jobs, 0 invalid jobs, and no complete
method/seed arm. Therefore `outcome_evidence=false`. The two independent
n=128 gold replications are also still running. Their final output
directories will be added in later commits only after the declared
validators pass.

## Deliberate exclusions

- credentials, JWTs, kubeconfigs, certificates, local port-forward state,
  S3 environment files, and provider API keys;
- Python bytecode and cache directories;
- transient runner logs that may contain environment or infrastructure
  details;
- the 1.1 GiB legacy `experiments/ray_results/` scratch tree. Its
  rebuttal-relevant validated outputs, manifests, and metrics are copied
  into the dated evidence directories included above. The scratch tree is
  neither a canonical evidence source nor suitable for ordinary GitHub
  storage.

These exclusions do not remove any currently citable metric from the cloud
snapshot. Every citable artifact is listed in
`../rebuttal_20260725/final_evidence_index.json` and the checksum manifests.
