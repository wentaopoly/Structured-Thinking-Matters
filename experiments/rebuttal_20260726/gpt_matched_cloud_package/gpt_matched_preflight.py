#!/usr/bin/env python3
"""Credentialed Responses capability preflight; dry-run is offline and default."""
import argparse, os
from gpt_matched_common import MODELS, safe_base_url
from gpt_matched_frozen_protocol import CAUSAL_ANALYSIS_TOOL
def main():
    p=argparse.ArgumentParser(); p.add_argument("--model",required=True,choices=MODELS); p.add_argument("--execute",action="store_true"); a=p.parse_args()
    request={"model":a.model,"input":"Call CausalAnalysis with a one-variable empty CPDAG.","reasoning":{"effort":"high"},"tools":[CAUSAL_ANALYSIS_TOOL],"tool_choice":{"type":"function","name":"CausalAnalysis"},"max_output_tokens":256}
    if not a.execute: print("offline preflight request valid; rerun with --execute to test /v1/responses", request["tool_choice"]); return
    base_value=os.environ.get("LLM_PROXY_BASE_URL")
    if not base_value: raise SystemExit("LLM_PROXY_BASE_URL is required with --execute")
    base=safe_base_url(base_value); key=os.environ.get("LLM_PROXY_API_KEY") or os.environ.get("API_KEY")
    if not key: raise SystemExit("API key required")
    from openai import OpenAI
    r=OpenAI(base_url=base,api_key=key,timeout=480).responses.create(**request,timeout=480)
    if not any(getattr(x,"type",None)=="function_call" and getattr(x,"name",None)=="CausalAnalysis" for x in r.output): raise SystemExit("preflight failed: endpoint did not return forced CausalAnalysis")
    print("preflight OK",r.id,r.model)
if __name__=="__main__": main()
