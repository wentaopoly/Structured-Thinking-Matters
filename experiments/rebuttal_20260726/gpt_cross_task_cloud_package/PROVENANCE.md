# Core provenance

- Official CLUTRR source commit: `d045fae289d3746503677ceed7631c999202501e`.
- Official raw CSV fields accepted by the converter: `id`, `story`, `query`,
  `text_query`, `target`, `clean_story`, `task_name`, `story_edges`,
  `edge_types`, `query_edge`, `genders`, and `node_mapping`.
- The relation ontology is closed.  The historical upstream token `neice` is
  accepted only as a conversion alias and normalized to `niece` in all emitted
  graph, prompt, answer, and hash records.
- Conversion records the raw source SHA-256, source-row anchor, pinned commit,
  deterministic seed settings, and selected mode (`dev=64`, `full=320`).
- The package does not vendor an upstream hidden graph or relation generator.
  Any source-data drift, duplicate content, duplicate source ID, source-hash
  mismatch, or visible-edge/sentence mismatch is rejected.
