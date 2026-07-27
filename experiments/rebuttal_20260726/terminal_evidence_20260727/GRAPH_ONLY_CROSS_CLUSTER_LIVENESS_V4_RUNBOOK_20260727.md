# Graph-only cross-cluster liveness v4 runbook

Run from the repository root. The commands require the existing immutable
evidence tree, the content-addressed UAT mapping
`mappings/a9979120f0c11ba0b64905965afa9a0eef68f1dfcfc0d7142d2e2068e7f97c34.json`,
and an already-authorized localhost forward to that exact frozen UAT head.
No credential is accepted or stored.

1. Publish the durable chain root before either live GET:

   `python scripts/graph_only_cross_cluster_liveness_v4_20260727.py publish-intent --uat-mapping <exact-uat-mapping>`

2. Use the returned content-addressed intent path for GET1:

   `python scripts/graph_only_cross_cluster_liveness_v4_20260727.py capture-live --intent <intent-path> --uat-mapping <exact-uat-mapping> --endpoint http://127.0.0.1:<frozen-port>/api/jobs/raysubmit_GraphOnlyNP0A100V3 --ordinal 1`

3. Only after GET1 succeeds and its returned file is durably readable, use it
   as GET2's parent:

   `python scripts/graph_only_cross_cluster_liveness_v4_20260727.py capture-live --intent <intent-path> --parent <get1-path> --uat-mapping <exact-uat-mapping> --endpoint http://127.0.0.1:<frozen-port>/api/jobs/raysubmit_GraphOnlyNP0A100V3 --ordinal 2`

4. Atomically publish the certificate without hand-editing any record:

   `python scripts/graph_only_cross_cluster_liveness_v4_20260727.py publish-certificate --intent <intent-path> --get1 <get1-path> --get2 <get2-path> --certificate <new-certificate-path>`

5. Validate it independently:

   `python scripts/graph_only_cross_cluster_liveness_v4_20260727.py validate-certificate --certificate <certificate-path>`

6. The exact-stop command is dry-run by default. It always performs and
   persists a fresh exact preflight:

   `python scripts/graph_only_cross_cluster_liveness_v4_20260727.py actuate-stop --certificate <certificate-path> --uat-mapping <exact-uat-mapping> --endpoint http://127.0.0.1:<frozen-port>/api/jobs/raysubmit_GraphOnlyNP0A100V3`

   Only an explicit `--execute` may create the stable stop intent and POST the
   exact `/api/jobs/raysubmit_GraphOnlyNP0A100V3/stop` path.

If either live observation is not exactly RUNNING, any binding fails, or any
command is interrupted before its durable publication completes, stop. Do
not create a certificate by hand and do not fall back to another candidate.
