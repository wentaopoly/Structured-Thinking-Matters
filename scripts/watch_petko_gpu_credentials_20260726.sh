#!/usr/bin/env bash
set -u

KUBECONFIG_PATH="/Users/wentsun/Downloads/petko-image-test-cluster (1).yaml"
NAMESPACE="demo-nmlp-3cs"
CLUSTER_LABEL="ray.io/cluster=petko-image-test-cluster"
CREDENTIAL_SOURCE="/private/tmp/petko-s3-worker-watch.env"
CREDENTIAL_TARGET="/tmp/.structured-thinking-s3.env"
EXPECTED_SHA256="554f237847b936c17af40e2089f5ffc712bfa07db75700068496b3bdc794688c"

while true; do
  pods="$(
    kubectl --kubeconfig "$KUBECONFIG_PATH" -n "$NAMESPACE" \
      get pods -l "$CLUSTER_LABEL" \
      -o jsonpath='{range .items[?(@.metadata.labels.ray\.io/node-type=="worker")]}{.metadata.name}{" "}{.status.phase}{"\n"}{end}' \
      2>/dev/null
  )"
  while read -r pod phase; do
    if [[ -z "${pod:-}" || "$phase" != "Running" ]]; then
      continue
    fi
    if kubectl --kubeconfig "$KUBECONFIG_PATH" -n "$NAMESPACE" \
      exec "$pod" -- test -s "$CREDENTIAL_TARGET" >/dev/null 2>&1; then
      continue
    fi
    if ! kubectl --kubeconfig "$KUBECONFIG_PATH" -n "$NAMESPACE" \
      cp -c ray-worker "$CREDENTIAL_SOURCE" "$pod:$CREDENTIAL_TARGET"; then
      printf 'credential_copy_failed pod=%s utc=%s\n' "$pod" "$(date -u -Iseconds)"
      continue
    fi
    actual_sha="$(
      kubectl --kubeconfig "$KUBECONFIG_PATH" -n "$NAMESPACE" \
        exec "$pod" -- sh -lc \
        "chmod 600 '$CREDENTIAL_TARGET'; sha256sum '$CREDENTIAL_TARGET' | cut -d' ' -f1" \
        2>/dev/null
    )"
    if [[ "$actual_sha" != "$EXPECTED_SHA256" ]]; then
      printf 'credential_hash_mismatch pod=%s utc=%s\n' "$pod" "$(date -u -Iseconds)"
      continue
    fi
    printf 'credential_ready pod=%s utc=%s\n' "$pod" "$(date -u -Iseconds)"
  done <<< "$pods"
  sleep 2
done
