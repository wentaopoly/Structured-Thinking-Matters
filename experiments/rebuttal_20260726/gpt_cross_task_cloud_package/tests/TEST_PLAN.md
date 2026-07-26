# CLUTRR GPT package RED contract

These tests deliberately import only the future package root modules.  They use
temporary directories and fake clients; no test needs a network connection,
official CLUTRR checkout, credentials, Keychain, or an OpenAI SDK.

The package contract is intentionally small and explicit:

- `clutrr_common`: canonical JSON/hashes; `durable_json` and
  `stabilize_run_tree`; a three-way error classifier; and the sole allowed
  256→128→64 qualification history.
- `clutrr_protocol`: `KINSHIP_GRAPH_TOOL`, strict answer parsing, graph/prose
  materializers, and query-blind / story-free prompt builders.
- `clutrr_manifest`: raw-row validation and deterministic, source-bound
  manifests with visibility, hash, duplicate, and drift checks.
- `clutrr_checkpoint` and `clutrr_concurrency`: replay-safe lifecycle and a
  strict half-open tracker.
- `clutrr_runner`, `clutrr_validate`, and `clutrr_metrics`: a fake-Responses
  integration path whose denominator and failure rules are auditable.

Run during implementation with:

```sh
python -m unittest discover -s experiments/rebuttal_20260726/gpt_cross_task_cloud_package/tests -p 'test_*.py' -v
```
