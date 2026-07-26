#!/usr/bin/env python3
"""Offline-by-default capability check for the forced CausalScenario call."""
from __future__ import annotations
import argparse
import os
from cladder_common import MODELS, safe_base_url
from cladder_frozen_protocol import CAUSAL_SCENARIO_TOOL

def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--model", required=True, choices=MODELS); parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    request = {"model": args.model, "input": "Call CausalScenario for one variable X with no edges.", "reasoning": {"effort": "high"}, "tools": [CAUSAL_SCENARIO_TOOL], "tool_choice": {"type": "function", "name": "CausalScenario"}, "max_output_tokens": 256}
    if not args.execute:
        print("offline preflight request valid; rerun with --execute to test /v1/responses", request["tool_choice"]); return
    base = os.environ.get("LLM_PROXY_BASE_URL"); key = os.environ.get("LLM_PROXY_API_KEY") or os.environ.get("API_KEY")
    if not base or not key: raise SystemExit("LLM_PROXY_BASE_URL and API key are required with --execute")
    from openai import OpenAI
    response = OpenAI(base_url=safe_base_url(base), api_key=key, timeout=480).responses.create(**request, timeout=480)
    if not any(getattr(item, "type", None) == "function_call" and getattr(item, "name", None) == "CausalScenario" for item in response.output):
        raise SystemExit("preflight failed: endpoint did not return forced CausalScenario")
    print("preflight OK", response.id, response.model)
if __name__ == "__main__": main()
