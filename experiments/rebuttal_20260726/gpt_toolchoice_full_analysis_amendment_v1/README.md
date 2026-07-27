# ToolChoice analysis amendment v1

**Status: POST-HOC CORRECTED ANALYSIS.**

The original frozen analyzer failed before writing statistics because premise
separating-set keys are `frozenset[str]` while CPDAG keys are sorted
`tuple[str, str]`. The frozen function indexed the CPDAG mapping with the
premise representation and raised `KeyError`.

This external amendment canonicalizes that representation boundary. Missing or
mismatched keys fail graph audit instead of raising. It does not change API
requests, raw responses, final-answer parsing, gold labels, transport-unknown
handling, primary correctness, bootstrap settings, or the equivalence gate.
Graph coverage, mechanism, and symbolic decomposition are post-hoc corrected.

The original package, freeze, qualification, run identity, raw results, item
artifacts, and failed analyzer source remain unchanged. The generated
`AMENDMENT_MANIFEST.json` binds all of those inputs, the 1,162-item artifact
tree, this patch and its tests, and the corrected output. No API call is made.
This output must not be described as a successful execution of the originally
frozen analyzer.

Run:

```bash
/private/tmp/toolchoice-live-venv/bin/python amended_analysis.py \
  --output /absolute/path/to/new/amendment-output
```
