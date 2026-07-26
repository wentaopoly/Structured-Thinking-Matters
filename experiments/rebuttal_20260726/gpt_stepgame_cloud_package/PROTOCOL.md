# StepGame frozen protocol

The answer ontology is closed: `left`, `right`, `above`, `below`,
`upper-left`, `upper-right`, `lower-left`, `lower-right`, and `overlap`.
Every direction means **source relative to target**. The inverse pairs are
`left/right`, `above/below`, `upper-left/lower-right`, and
`upper-right/lower-left`; `overlap` is self-inverse.

## Turn 1

Turn 1 never receives the query and may record only an explicit fact from the
manifest. Each edge has exactly these fields:

```json
{"source":"Ada","target":"Bea","direction":"left","evidence_sentence_id":1}
```

`direction` is restricted to the eight non-`overlap` labels. The structured arm
must make exactly one `SpatialConstraintGraph` call, using the schema exported
as `SPATIAL_CONSTRAINT_GRAPH_TOOL`. Its parser accepts exactly one normalized
call record, `{"name":"SpatialConstraintGraph","arguments":"<JSON object>"}`;
no other call, wrapper field, or argument field is accepted.

The prose arm has exactly one line per fact and no other text:

```
<sentence_id>: <source> is <frozen direction phrase> <target>.
```

The frozen phrases are: `left` → `to the left of`; `right` → `to the right of`;
`above` → `above`; `below` → `below`; `upper-left` → `at the upper-left of`;
`upper-right` → `at the upper-right of`; `lower-left` → `at the lower-left of`;
`lower-right` → `at the lower-right of`.

Both validators must cover every manifest-visible explicit fact exactly once.
After accepting either the exact edge or its stated inverse, they canonicalize
to the manifest orientation and require both the canonical edge set and the
`evidence_sentence_id` set to equal the manifest sets. Input `nodes` may follow
story order but must be unique and have exactly the complete explicit graph's
endpoint set; validated output nodes are canonical sorted. They reject omissions, derived
adjacency, unseen entities, a wrong direction, duplicate facts, mismatched
sentence IDs, `overlap`, and any query/answer leakage.

Story prompts accept either one line or multiple facts separated only by LF.
The entire story and every individual line must be nonempty and trimmed. CR,
blank lines, and other Unicode line separators are rejected. Query and entity
fields remain strict single-line values.

## Turn 2 and answer

Turn 2 receives relation rules, a canonical materialized graph, and the query;
it never receives the source story. The direct arm receives story and query.
The gold arm receives a graph materialized from gold explicit edges by
`materialize_gold_graph` and the query.
The terminal answer is exactly one JSON object, for example
`{"answer":"upper-left"}`, with one label from the closed ontology and no
Markdown or surrounding prose.
