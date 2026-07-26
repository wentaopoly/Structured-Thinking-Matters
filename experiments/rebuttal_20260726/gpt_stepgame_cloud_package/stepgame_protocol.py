"""Frozen spatial ontology, prompts, and validators for the StepGame package."""
from __future__ import annotations

import json
import re
from typing import Mapping, Sequence


SPATIAL_ONTOLOGY = frozenset({
    "left", "right", "above", "below", "upper-left", "upper-right",
    "lower-left", "lower-right", "overlap",
})
TURN1_DIRECTIONS = SPATIAL_ONTOLOGY - {"overlap"}
DIRECTION_PHRASES = {
    "left": "to the left of",
    "right": "to the right of",
    "above": "above",
    "below": "below",
    "upper-left": "at the upper-left of",
    "upper-right": "at the upper-right of",
    "lower-left": "at the lower-left of",
    "lower-right": "at the lower-right of",
}
INVERSE_DIRECTIONS = {
    "left": "right",
    "right": "left",
    "above": "below",
    "below": "above",
    "upper-left": "lower-right",
    "lower-right": "upper-left",
    "upper-right": "lower-left",
    "lower-left": "upper-right",
    "overlap": "overlap",
}
_LINE_SEPARATORS = ("\n", "\r", "\v", "\f", "\x85", "\u2028", "\u2029")
_NON_LF_SEPARATORS = _LINE_SEPARATORS[1:]


class ProtocolFormatError(ValueError):
    """A payload lies outside the frozen spatial protocol."""


SPATIAL_CONSTRAINT_GRAPH_TOOL = {
    "type": "function",
    "name": "SpatialConstraintGraph",
    "description": "Return only explicitly visible spatial constraints for the next turn.",
    "parameters": {
        "type": "object",
        "additionalProperties": False,
        "required": ["nodes", "edges"],
        "properties": {
            "nodes": {"type": "array", "items": {"type": "string"}, "minItems": 1},
            "edges": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["source", "target", "direction", "evidence_sentence_id"],
                    "properties": {
                        "source": {"type": "string"},
                        "target": {"type": "string"},
                        "direction": {"type": "string", "enum": sorted(TURN1_DIRECTIONS)},
                        "evidence_sentence_id": {"type": "integer"},
                    },
                },
            },
        },
    },
}

RELATION_RULES = """Every label states the source relative to the target. left/right, above/below,
upper-left/lower-right, and upper-right/lower-left are inverse pairs. overlap means
the same position. Infer only from the supplied state and answer with one closed label."""


def _nonempty_text(value: object, field: str) -> str:
    if (
        not isinstance(value, str) or not value or value != value.strip()
        or any(separator in value for separator in _LINE_SEPARATORS)
    ):
        raise ProtocolFormatError(f"stage=protocol field={field}: expected nonempty trimmed string")
    return value


def _sentence_id(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ProtocolFormatError("stage=protocol field=evidence_sentence_id: expected positive integer")
    return value


def _turn1_direction(value: object) -> str:
    direction = _nonempty_text(value, "direction")
    if direction not in TURN1_DIRECTIONS:
        raise ProtocolFormatError(f"stage=protocol direction={direction}: not a Turn-1 direction")
    return direction


def canonical_edge(edge: Mapping[str, object]) -> dict[str, object]:
    """Validate one exact, explicitly evidenced Turn-1 edge."""
    if not isinstance(edge, Mapping) or set(edge) != {"source", "target", "direction", "evidence_sentence_id"}:
        raise ProtocolFormatError("stage=protocol edge: exact source/target/direction/evidence_sentence_id fields required")
    return {
        "source": _nonempty_text(edge["source"], "source"),
        "target": _nonempty_text(edge["target"], "target"),
        "direction": _turn1_direction(edge["direction"]),
        "evidence_sentence_id": _sentence_id(edge["evidence_sentence_id"]),
    }


def _edge_key(edge: Mapping[str, object]) -> tuple[str, str, str, int]:
    return (
        str(edge["source"]), str(edge["target"]), str(edge["direction"]),
        int(edge["evidence_sentence_id"]),
    )


def materialize_graph(edges: Sequence[Mapping[str, object]]) -> dict[str, list[object]]:
    """Return a fresh canonical graph; overlap is unavailable in Turn 1."""
    canonical_edges = tuple(canonical_edge(edge) for edge in edges)
    keys = tuple(_edge_key(edge) for edge in canonical_edges)
    if not canonical_edges or len(set(keys)) != len(keys):
        raise ProtocolFormatError("stage=turn1: edges must be nonempty and unique")
    ordered_edges = sorted(canonical_edges, key=_edge_key)
    nodes = sorted({str(edge["source"]) for edge in ordered_edges} | {str(edge["target"]) for edge in ordered_edges})
    return {"nodes": nodes, "edges": ordered_edges}


def materialize_gold_graph(edges: Sequence[Mapping[str, object]]) -> dict[str, list[object]]:
    """Materialize the canonical explicit-fact graph supplied to the gold arm."""
    return materialize_graph(edges)


def _canonical_visible(visible_edges: Sequence[Mapping[str, object]]) -> tuple[dict[str, object], ...]:
    visible = tuple(canonical_edge(edge) for edge in visible_edges)
    ids = tuple(int(edge["evidence_sentence_id"]) for edge in visible)
    if not visible or len(set(_edge_key(edge) for edge in visible)) != len(visible) or len(set(ids)) != len(ids):
        raise ProtocolFormatError("stage=manifest: explicit edges and sentence ids must be unique")
    return visible


def _canonical_visible_match(
    observed: Mapping[str, object],
    visible: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    for expected in visible:
        if observed == expected:
            return dict(expected)
        inverse = {
            "source": expected["target"],
            "target": expected["source"],
            "direction": INVERSE_DIRECTIONS[str(expected["direction"])],
            "evidence_sentence_id": expected["evidence_sentence_id"],
        }
        if observed == inverse:
            return dict(expected)
    raise ProtocolFormatError("stage=turn1: edge is not the exact visible fact or its declared inverse")


def validate_visible_graph(
    graph: Mapping[str, object], visible_edges: Sequence[Mapping[str, object]],
) -> dict[str, list[object]]:
    """Require every visible fact exactly once and canonicalize its orientation."""
    if not isinstance(graph, Mapping) or set(graph) != {"nodes", "edges"}:
        raise ProtocolFormatError("stage=turn1: graph must have exactly nodes and edges")
    nodes, edges = graph["nodes"], graph["edges"]
    if not isinstance(nodes, list) or not nodes or not all(isinstance(node, str) and node and node == node.strip() for node in nodes):
        raise ProtocolFormatError("stage=turn1: nodes must be a nonempty trimmed string list")
    if not isinstance(edges, list) or not all(isinstance(edge, Mapping) for edge in edges):
        raise ProtocolFormatError("stage=turn1: edges must be an object list")
    parsed = materialize_graph(tuple(edge for edge in edges if isinstance(edge, Mapping)))
    visible = _canonical_visible(visible_edges)
    canonical = tuple(_canonical_visible_match(edge, visible) for edge in parsed["edges"])
    canonical_keys = tuple(_edge_key(edge) for edge in canonical)
    visible_keys = tuple(_edge_key(edge) for edge in visible)
    canonical_ids = {key[3] for key in canonical_keys}
    visible_ids = {key[3] for key in visible_keys}
    complete = (
        len(canonical_keys) == len(visible_keys)
        and set(canonical_keys) == set(visible_keys)
        and canonical_ids == visible_ids
    )
    if not complete:
        raise ProtocolFormatError("stage=turn1: every visible fact is required exactly once")
    canonical_graph = materialize_graph(canonical)
    if len(nodes) != len(set(nodes)) or set(nodes) != set(canonical_graph["nodes"]):
        raise ProtocolFormatError("stage=turn1: nodes must equal the complete explicit graph")
    return canonical_graph


def _prose_pattern() -> re.Pattern[str]:
    phrases = "|".join(re.escape(phrase) for phrase in sorted(DIRECTION_PHRASES.values(), key=len, reverse=True))
    return re.compile(rf"^([1-9][0-9]*): (.+) is ({phrases}) (.+)\.$")


def parse_prose_turn1(payload: str) -> dict[str, list[object]]:
    """Parse only the frozen one-fact-per-line prose grammar."""
    if not isinstance(payload, str) or not payload:
        raise ProtocolFormatError("stage=turn1: prose inventory must be nonempty")
    phrase_to_direction = {phrase: direction for direction, phrase in DIRECTION_PHRASES.items()}
    matches = tuple(_prose_pattern().fullmatch(line) for line in payload.splitlines())
    if not matches or any(match is None for match in matches):
        raise ProtocolFormatError("stage=turn1: prose fact grammar mismatch or leakage")
    edges = tuple({
        "source": _nonempty_text(match.group(2), "source"),
        "target": _nonempty_text(match.group(4), "target"),
        "direction": phrase_to_direction[match.group(3)],
        "evidence_sentence_id": int(match.group(1)),
    } for match in matches if match is not None)
    return materialize_graph(edges)


def validate_prose_turn1(payload: str, visible_edges: Sequence[Mapping[str, object]]) -> dict[str, list[object]]:
    """Parse a prose response and bind it only to explicit manifest facts."""
    return validate_visible_graph(parse_prose_turn1(payload), visible_edges)


def _parse_tool_arguments(arguments: object) -> dict[str, object]:
    if not isinstance(arguments, str):
        raise ProtocolFormatError("stage=turn1: function arguments must be a JSON string")
    try:
        value = json.loads(arguments)
    except json.JSONDecodeError as error:
        raise ProtocolFormatError("stage=turn1: invalid SpatialConstraintGraph JSON") from error
    if not isinstance(value, dict):
        raise ProtocolFormatError("stage=turn1: SpatialConstraintGraph arguments must be an object")
    return value


def parse_structured_turn1_calls(
    calls: Sequence[Mapping[str, object]], visible_edges: Sequence[Mapping[str, object]],
) -> dict[str, list[object]]:
    """Accept exactly one expected function call with an exact graph object."""
    valid_call = (
        isinstance(calls, Sequence) and not isinstance(calls, (str, bytes))
        and len(calls) == 1 and isinstance(calls[0], Mapping)
        and set(calls[0]) == {"name", "arguments"}
    )
    if not valid_call:
        raise ProtocolFormatError("stage=turn1: expected exactly one name/arguments function call")
    call = calls[0]
    if call["name"] != "SpatialConstraintGraph":
        raise ProtocolFormatError("stage=turn1: unexpected function name")
    return validate_visible_graph(_parse_tool_arguments(call["arguments"]), visible_edges)


def parse_spatial_answer(payload: str) -> str:
    """Accept one exact JSON object containing a single closed ontology answer."""
    if not isinstance(payload, str):
        raise ProtocolFormatError("stage=answer: expected JSON string")
    try:
        value = json.loads(payload)
    except json.JSONDecodeError as error:
        raise ProtocolFormatError("stage=answer: invalid JSON") from error
    if not isinstance(value, dict) or set(value) != {"answer"} or not isinstance(value["answer"], str):
        raise ProtocolFormatError("stage=answer: expected exactly one string answer")
    if value["answer"] not in SPATIAL_ONTOLOGY:
        raise ProtocolFormatError("stage=answer: answer is outside the closed ontology")
    return value["answer"]


def _story_text(story: object) -> str:
    if not isinstance(story, str) or not story or story != story.strip():
        raise ProtocolFormatError("stage=prompt field=story: expected nonempty trimmed text")
    if any(separator in story for separator in _NON_LF_SEPARATORS):
        raise ProtocolFormatError("stage=prompt field=story: only LF line separators are allowed")
    lines = story.split("\n")
    if any(not line or line != line.strip() for line in lines):
        raise ProtocolFormatError("stage=prompt field=story: every line must be nonempty and trimmed")
    return story


def _query(query: Mapping[str, object]) -> tuple[str, str]:
    if not isinstance(query, Mapping) or set(query) != {"source", "target"}:
        raise ProtocolFormatError("stage=prompt: query must have exactly source and target")
    return _nonempty_text(query["source"], "query.source"), _nonempty_text(query["target"], "query.target")


def _answer_instruction() -> str:
    return "Return exactly one JSON object: {\"answer\":\"<closed spatial label>\"}."


def build_direct_prompt(story: str, query: Mapping[str, object]) -> str:
    source, target = _query(query)
    return f"{RELATION_RULES}\n\nStory:\n{_story_text(story)}\n\nWhat is {source} relative to {target}? {_answer_instruction()}"


def build_prose_turn1_prompt(story: str) -> str:
    grammar = "<sentence_id>: <source> is <frozen direction phrase> <target>."
    phrases = "; ".join(f"{direction} = {phrase}" for direction, phrase in DIRECTION_PHRASES.items())
    return (
        "Record only explicitly stated spatial facts. Record every explicitly stated spatial fact exactly once. "
        "The query is withheld. Write one fact per line with exactly "
        f"{grammar} Allowed frozen phrases: {phrases}. Do not infer, answer, add a heading, or add commentary.\n\nStory:\n{_story_text(story)}"
    )


def build_structured_turn1_prompt(story: str) -> str:
    return (
        "Call SpatialConstraintGraph exactly once with every explicitly stated spatial fact exactly once. The query is withheld. "
        "Each edge must use its source, target, one non-overlap direction, and its evidence_sentence_id. "
        "Do not infer, answer, or emit prose.\n\nStory:\n" + _story_text(story)
    )


def build_turn2_prompt(state: Mapping[str, object], query: Mapping[str, object]) -> str:
    source, target = _query(query)
    if not isinstance(state, Mapping):
        raise ProtocolFormatError("stage=prompt: state must be a graph object")
    graph = validate_visible_graph(state, tuple(edge for edge in state.get("edges", []) if isinstance(edge, Mapping)))
    serialized = json.dumps(graph, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return f"{RELATION_RULES}\n\nMaterialized state:\n{serialized}\n\nWhat is {source} relative to {target}? {_answer_instruction()}"


def build_gold_prompt(edges: Sequence[Mapping[str, object]], query: Mapping[str, object]) -> str:
    source, target = _query(query)
    graph = materialize_gold_graph(edges)
    serialized = json.dumps(graph, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return f"{RELATION_RULES}\n\nGold spatial constraint graph:\n{serialized}\n\nWhat is {source} relative to {target}? {_answer_instruction()}"
