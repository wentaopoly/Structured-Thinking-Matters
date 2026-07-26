# Operator attestation template

- Date/time (UTC):
- Official CLADDER source URL:
- Official archive SHA-256 verified before unzip:
- `manifests/dataset_freeze.json` SHA-256:
- `manifests/manifest_registry.json` SHA-256:
- Model requested: `gpt-5.6-luna` / `gpt-5.6-terra`
- Returned response model ID (from validated metrics):
- Endpoint snapshot attestation string (`GPT56_CLADDER_ENDPOINT_SNAPSHOT`):
- Package commit and `code_prompt_schema_sha256` from `run.json`:

The snapshot string is an operator attestation. Local code records it and rejects drift on resume; it cannot prove provider weights or routing are immutable.
