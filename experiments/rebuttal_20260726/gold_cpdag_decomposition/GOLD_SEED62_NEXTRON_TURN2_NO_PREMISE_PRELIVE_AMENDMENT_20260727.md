# Seed62 Nextron no-premise Turn-2 prelive amendment

This is a pre-outcome amendment to `NO_PREMISE_TURN2_LAUNCH_PROTOCOL.md` for
one independent, matched follow-up only:
`gold-cpdag-turn2-no-premise-nextron-seed62-tp2-n128-20260727`.

The protocol's previous execution prerequisite named the still-pending
`uat_a100_seed52` collector. For this follow-up, that prerequisite is
superseded solely by the already independently validated Nextron seed62 source
bundle below. The source bundle is a completed, outcome-validated run on the
same Nextron `nx-10078964` two RTX 6000 Ada devices, TP=2, Qwen
`fc05daec18b0a78c049392ed2e771dde82bdf654`, seed=62, temperature=0.6,
top_p=0.95, batch=4, and the fixed ordered 128-ID tier. This amendment is
made before this Turn-2 runner writes any outcome.

The new run is a matched graph (`predicted_graph` versus `gold_graph`) ×
no-premise Turn-2 experiment. It makes no Turn-1 request, has no
outcome-dependent sample selection, and freezes the raw source results and
plan, data/oracle/model critical files, code, rendered message digest, ordered
IDs, and arm counts in its launch manifest before execution.

It is not a UAT seed52 execution, substitute, or pooled result. Seed52 must
remain separately collected and reported. No row, prompt, metric, or outcome
from this seed62 follow-up may be mixed with seed52; comparisons, if later
reported, must preserve the separate seed/hardware/TP labels.

The authorized execution lane is Nextron GPU 0 and GPU 1 only, after an
immediate `nvidia-smi` process gate confirms both are idle and that no existing
project runner is using them. It uses a fresh `/dev/shm` source and output
root plus an offline symlinked model snapshot because Nextron persistent root
storage is full. The local controller streams the terminal remote archive to
`/private/tmp`; it does not write experiment output to Nextron persistent
storage.

The precise source hashes, frozen IDs and prompt counts, code hashes, and
controller/archive paths are in
`gold-cpdag-turn2-no-premise-nextron-seed62-tp2-n128-20260727.launch.json`.
