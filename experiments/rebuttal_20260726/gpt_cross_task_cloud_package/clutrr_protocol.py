"""Frozen, closed CLUTRR relation protocol and two-turn materializers.

The upstream d045fae relations store historically used the misspelling
``neice``.  This package emits the normalized ``niece`` spelling and accepts
``neice`` only as an explicit input alias, so records and hashes have one form.
"""
from __future__ import annotations

import json
import re
from typing import Mapping, Sequence


KINSHIP_ONTOLOGY = frozenset({
    "aunt", "brother", "brother-in-law", "daughter", "daughter-in-law",
    "father", "father-in-law", "granddaughter", "grandfather", "grandmother",
    "grandson", "husband", "mother", "mother-in-law", "nephew", "niece",
    "no-relation", "sister", "sister-in-law", "son", "son-in-law", "uncle",
    "wife",
})
RELATION_ALIASES = {"neice": "niece"}
INVERSE_RELATIONS: dict[str, frozenset[str]] = {
    "father": frozenset({"son", "daughter"}),
    "mother": frozenset({"son", "daughter"}),
    "son": frozenset({"father", "mother"}),
    "daughter": frozenset({"father", "mother"}),
    "husband": frozenset({"wife"}),
    "wife": frozenset({"husband"}),
    "brother": frozenset({"brother", "sister"}),
    "sister": frozenset({"brother", "sister"}),
    "grandfather": frozenset({"grandson", "granddaughter"}),
    "grandmother": frozenset({"grandson", "granddaughter"}),
    "grandson": frozenset({"grandfather", "grandmother"}),
    "granddaughter": frozenset({"grandfather", "grandmother"}),
    "uncle": frozenset({"nephew", "niece"}),
    "aunt": frozenset({"nephew", "niece"}),
    "nephew": frozenset({"uncle", "aunt"}),
    "niece": frozenset({"uncle", "aunt"}),
    "father-in-law": frozenset({"son-in-law", "daughter-in-law"}),
    "mother-in-law": frozenset({"son-in-law", "daughter-in-law"}),
    "son-in-law": frozenset({"father-in-law", "mother-in-law"}),
    "daughter-in-law": frozenset({"father-in-law", "mother-in-law"}),
    "brother-in-law": frozenset({"brother-in-law", "sister-in-law"}),
    "sister-in-law": frozenset({"brother-in-law", "sister-in-law"}),
    "no-relation": frozenset({"no-relation"}),
}

RELATION_RULES = """Every label describes the subject relative to the object.
father/mother = parent; son/daughter = child; brother/sister = sibling;
husband/wife = spouse; grandfather/grandmother = grandparent;
grandson/granddaughter = grandchild; uncle/aunt and nephew/niece are inverses;
father-in-law/mother-in-law and son-in-law/daughter-in-law are inverses;
brother-in-law/sister-in-law are sibling-in-law labels. Sibling and spouse
relations are symmetric at the corresponding gendered label level. Compose only
relations supported by the supplied facts. Use no-relation only when the supplied
family graph establishes no kinship label in this ontology."""


class ProtocolFormatError(ValueError):
    """A response was syntactically or semantically outside the frozen protocol."""


KINSHIP_GRAPH_TOOL = {
    "type": "function",
    "name": "KinshipGraph",
    "description": "Return only the visible kinship graph needed for the next turn.",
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
                    "required": ["subject", "relation", "object"],
                    "properties": {
                        "subject": {"type": "string"},
                        "relation": {"type": "string", "enum": sorted(KINSHIP_ONTOLOGY)},
                        "object": {"type": "string"},
                    },
                },
            },
        },
    },
}


def _text(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ProtocolFormatError(f"stage=protocol field={field}: expected nonempty string")
    return value


def normalize_relation(value: object) -> str:
    relation = _text(value, "relation")
    normalized = RELATION_ALIASES.get(relation, relation)
    if normalized not in KINSHIP_ONTOLOGY:
        raise ProtocolFormatError(f"stage=protocol relation={relation}: not in ontology")
    return normalized


def canonical_edge(edge: Mapping[str, object]) -> dict[str, str]:
    if set(edge) != {"subject", "relation", "object"}:
        raise ProtocolFormatError("stage=protocol edge: exact subject/relation/object fields required")
    return {"subject": _text(edge["subject"], "subject"), "relation": normalize_relation(edge["relation"]), "object": _text(edge["object"], "object")}


def materialize_graph(edges: Sequence[Mapping[str, object]]) -> dict[str, list[object]]:
    canonical_edges = [canonical_edge(edge) for edge in edges]
    ordered_edges = sorted(canonical_edges, key=lambda edge: (edge["subject"], edge["relation"], edge["object"]))
    nodes = sorted({node for edge in ordered_edges for node in (edge["subject"], edge["object"])})
    return {"nodes": nodes, "edges": ordered_edges}


def materialize_prose(edges: Sequence[Mapping[str, object]]) -> str:
    graph = materialize_graph(edges)
    return " ".join(f"{edge['subject']} is the {edge['relation']} of {edge['object']}." for edge in graph["edges"])


def parse_prose_inventory(payload: str) -> dict[str, list[object]]:
    """Parse a plain-text, one-explicit-fact-per-line inventory."""
    if not isinstance(payload, str) or not payload.strip():
        raise ProtocolFormatError("stage=turn1: prose inventory must be nonempty")
    edges: list[dict[str, str]] = []
    pattern = re.compile(r"^(.+?) is the ([a-z-]+) of (.+?)\.$")
    for line_number, raw_line in enumerate(payload.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        match = pattern.fullmatch(line)
        if match is None:
            raise ProtocolFormatError(
                f"stage=turn1 line={line_number}: prose fact grammar mismatch"
            )
        subject, relation, object_ = match.groups()
        edges.append(canonical_edge({
            "subject": subject,
            "relation": relation,
            "object": object_,
        }))
    graph = materialize_graph(edges)
    if not graph["edges"] or len(graph["edges"]) != len(edges):
        raise ProtocolFormatError("stage=turn1: prose inventory is empty or duplicates facts")
    return graph


def validate_visible_graph(
    graph: Mapping[str, object],
    visible_edges: Sequence[Mapping[str, object]],
) -> dict[str, list[object]]:
    """Require every materialized Turn-1 edge to be explicitly visible."""
    edges = graph.get("edges")
    if not isinstance(edges, list):
        raise ProtocolFormatError("stage=turn1: graph has no edge list")
    parsed = materialize_graph([edge for edge in edges if isinstance(edge, Mapping)])
    if len(parsed["edges"]) != len(edges):
        raise ProtocolFormatError("stage=turn1: graph contains a non-object edge")
    allowed = [canonical_edge(value) for value in visible_edges]
    normalized: list[dict[str, str]] = []
    for observed in parsed["edges"]:
        exact = [edge for edge in allowed if edge == observed]
        inverse = [
            edge
            for edge in allowed
            if observed["subject"] == edge["object"]
            and observed["object"] == edge["subject"]
            and observed["relation"] in INVERSE_RELATIONS.get(edge["relation"], frozenset())
        ]
        matches = exact if exact else inverse
        if len(matches) != 1:
            raise ProtocolFormatError("stage=turn1: graph contains a derived or hidden edge")
        normalized.append(matches[0])
    normalized_graph = materialize_graph(normalized)
    if len(normalized_graph["edges"]) != len({
        (edge["subject"], edge["relation"], edge["object"])
        for edge in normalized_graph["edges"]
    }):
        raise ProtocolFormatError("stage=turn1: graph duplicates one explicit fact")
    return normalized_graph


def parse_kinship_graph(payload: str) -> dict[str, list[object]]:
    try:
        value = json.loads(payload)
    except (json.JSONDecodeError, TypeError) as error:
        raise ProtocolFormatError("stage=turn1 source=response: invalid KinshipGraph JSON") from error
    if not isinstance(value, dict) or set(value) != {"nodes", "edges"}:
        raise ProtocolFormatError("stage=turn1: KinshipGraph must have exactly nodes and edges")
    nodes = value["nodes"]
    edges = value["edges"]
    if not isinstance(nodes, list) or not nodes or not all(isinstance(node, str) and node for node in nodes):
        raise ProtocolFormatError("stage=turn1: nodes must be a nonempty string list")
    if not isinstance(edges, list):
        raise ProtocolFormatError("stage=turn1: edges must be a list")
    graph = materialize_graph([edge for edge in edges if isinstance(edge, dict)])
    if len(graph["edges"]) != len(edges) or graph["nodes"] != sorted(set(nodes)):
        raise ProtocolFormatError("stage=turn1: graph nodes must exactly match edge endpoints")
    return graph


def parse_ontology_answer(payload: str) -> str:
    """Accept only a one-key JSON object; format failures are never predictions."""
    if not isinstance(payload, str):
        raise ProtocolFormatError("stage=answer: expected JSON string")
    try:
        value = json.loads(payload)
    except json.JSONDecodeError as error:
        raise ProtocolFormatError("stage=answer: invalid JSON") from error
    if not isinstance(value, dict) or set(value) != {"answer"}:
        raise ProtocolFormatError("stage=answer: expected exactly answer")
    answer = value["answer"]
    if not isinstance(answer, str) or answer not in KINSHIP_ONTOLOGY:
        raise ProtocolFormatError("stage=answer: answer must be an exact ontology relation")
    return answer


def build_turn1_prompt(story_edges: Sequence[Mapping[str, object]]) -> str:
    story = materialize_prose(story_edges)
    return (
        "Record the visible kinship facts as a graph for a later turn. Do not infer or answer a relation. "
        "Return only the requested graph.\n\nVisible facts:\n" + story
    )


def build_turn2_prompt(query: Mapping[str, object]) -> str:
    if set(query) != {"subject", "object"}:
        raise ProtocolFormatError("stage=turn2: query needs exactly subject and object")
    subject = _text(query["subject"], "query.subject")
    object_ = _text(query["object"], "query.object")
    return (
        f"{RELATION_RULES}\n\nUsing only the state supplied from the preceding turn, "
        f"what is the relation of {subject} to {object_}? "
        "Return exactly one JSON object: {\"answer\":\"<ontology relation>\"}."
    )


def _story_text(story: object) -> str:
    if not isinstance(story, str) or not story.strip():
        raise ProtocolFormatError("stage=prompt: story must be a nonempty string")
    return story.strip()


def build_prose_turn1_prompt(story: str) -> str:
    return (
        "Read the family story and record only explicitly stated kinship facts in "
        "a plain-text inventory. Write exactly one fact per line using: "
        "<subject> is the <ontology relation> of <object>. Do not add headings, "
        "commentary, derived relations, or an answer; the query is intentionally "
        "withheld until the next turn."
        f"\n\nStory:\n{_story_text(story)}"
    )


def build_graph_turn1_prompt(story: str) -> str:
    return (
        "Read the family story and call KinshipGraph with only explicitly stated "
        "visible relations. Do not infer derived edges or an answer; the query is "
        "intentionally withheld until the next turn."
        f"\n\nStory:\n{_story_text(story)}"
    )


def _query_names(query: Mapping[str, object]) -> tuple[str, str]:
    if set(query) != {"subject", "object"}:
        raise ProtocolFormatError("stage=prompt: query needs exactly subject and object")
    return _text(query["subject"], "query.subject"), _text(query["object"], "query.object")


def build_direct_prompt(story: str, query: Mapping[str, object]) -> str:
    subject, object_ = _query_names(query)
    return (
        f"{RELATION_RULES}\n\nStory:\n{_story_text(story)}\n\n"
        f"What is the relation of {subject} to {object_}? Return exactly one JSON "
        "object: {\"answer\":\"<ontology relation>\"}."
    )


def build_gold_prompt(
    edges: Sequence[Mapping[str, object]],
    query: Mapping[str, object],
) -> str:
    subject, object_ = _query_names(query)
    graph = json.dumps(materialize_graph(edges), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return (
        f"{RELATION_RULES}\n\nGold visible relation graph:\n{graph}\n\n"
        f"What is the relation of {subject} to {object_}? Return exactly one JSON "
        "object: {\"answer\":\"<ontology relation>\"}."
    )
