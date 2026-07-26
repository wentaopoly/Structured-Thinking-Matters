"""Source-bound, deterministic CLUTRR manifest construction.

The lightweight mapping interface is used by local tests.  ``parse_official_csv_row``
is the production conversion boundary and refuses ambiguous serialized fields.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from typing import Mapping, Sequence

from clutrr_common import canonical, canonical_sha256
from clutrr_protocol import (
    ProtocolFormatError,
    canonical_edge,
    materialize_graph,
    materialize_prose,
    normalize_relation,
)


class ManifestValidationError(ValueError):
    """A source row or derived manifest fails a source-bound invariant."""


OFFICIAL_SOURCE_COMMIT = "d045fae289d3746503677ceed7631c999202501e"
OFFICIAL_CSV_FIELDS = (
    "id", "story", "query", "text_query", "target", "clean_story", "task_name",
    "story_edges", "edge_types", "query_edge", "genders", "node_mapping",
)
OFFICIAL_SYNTHETIC_TEMPLATES: dict[str, tuple[str, ...]] = {
    "aunt": ("e_2 is the aunt of e_1", "e_2 is e_1's aunt"),
    "brother": ("e_2 is a brother of e_1", "e_1 has a brother named e_2", "e_2 is e_1's brother"),
    "brother-in-law": ("e_2 is the brother-in-law of e_1", "e_2 is e_1's brother-in-law"),
    "daughter": ("e_2 is a daughter of e_1", "e_1 has a daughter called e_2", "e_2 is e_1's daughter"),
    "daughter-in-law": ("e_2 is the daughter-in-law of e_1", "e_1 has a daughter-in-law who is e_2"),
    "father": ("e_2 is the father of e_1", "e_2 is e_1's father"),
    "father-in-law": ("e_2 is the father-in-law of e_1", "e_2 is e_1's father-in-law"),
    "granddaughter": ("e_2 is the granddaughter of e_1", "e_1 has a granddaughter who is e_2", "e_2 is e_1's granddaughter"),
    "grandfather": ("e_2 is the grandfather of e_1", "e_2 is e_1's grandfather"),
    "grandmother": ("e_2 is the grandmother of e_1", "e_2 is e_1's grandmother"),
    "grandson": ("e_2 is the grandson of e_1", "e_1 has a grandson who is e_2", "e_2 is e_1's grandson"),
    "husband": ("e_2 is the husband of e_1", "The husband of e_1 is e_2", "e_2 is e_1's husband"),
    "mother": ("e_2 is the mother of e_1", "e_2 is e_1's mother"),
    "mother-in-law": ("e_2 is the mother-in-law of e_1", "e_2 is e_1's mother-in-law"),
    "nephew": ("e_2 is the nephew of e_1", "e_2 is e_1's nephew"),
    "niece": ("e_2 is the niece of e_1", "e_2 is e_1's niece"),
    "no-relation": ("e_1 has no-relation with e_2", "e_2 has no-relation with e_1"),
    "sister": ("e_2 is a sister of e_1", "e_1 has a sister named e_2", "e_2 is e_1's sister"),
    "sister-in-law": ("e_2 is the sister-in-law of e_1", "e_2 is e_1's sister-in-law"),
    "son": ("e_2 is a son of e_1", "e_1 has a son called e_2", "e_2 is e_1's son"),
    "son-in-law": ("e_2 is the son-in-law of e_1", "e_1 has a son-in-law who is e_2"),
    "uncle": ("e_2 is the uncle of e_1", "e_2 is e_1's uncle"),
    "wife": ("e_2 is the wife of e_1", "e_1 has a wife who is e_2", "e_2 is e_1's wife"),
}


def _fail(message: str, source_row: int | None = None) -> ManifestValidationError:
    anchor = "" if source_row is None else f" source_row={source_row}"
    return ManifestValidationError(f"stage=manifest{anchor}: {message}")


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _source(source_sha256: str, source_row: int) -> dict[str, object]:
    if not isinstance(source_sha256, str) or len(source_sha256) != 64 or any(char not in "0123456789abcdef" for char in source_sha256):
        raise _fail("source_sha256 must be a lowercase SHA-256", source_row)
    if not isinstance(source_row, int) or source_row < 1:
        raise _fail("source_row must be positive", source_row)
    return {"row": source_row, "sha256": source_sha256}


def _edge_list(value: object, source_row: int) -> list[dict[str, str]]:
    if not isinstance(value, list):
        raise _fail("story must be a list of exact edges", source_row)
    try:
        return [canonical_edge(edge) for edge in value if isinstance(edge, Mapping)]
    except ProtocolFormatError as error:
        raise _fail(str(error), source_row) from error


def _parse_query(value: object, source_row: int) -> dict[str, str]:
    if not isinstance(value, Mapping) or set(value) != {"subject", "object"}:
        raise _fail("query must have exactly subject and object", source_row)
    subject, object_ = value["subject"], value["object"]
    if not isinstance(subject, str) or not subject or not isinstance(object_, str) or not object_:
        raise _fail("query names must be nonempty strings", source_row)
    return {"subject": subject, "object": object_}


def _example_id(source_id: str, selected_edges: Sequence[Mapping[str, object]], source_sha256: str) -> str:
    content = {"source_id": source_id, "selected_edges": list(selected_edges), "source_sha256": source_sha256}
    return "clutrr-" + canonical_sha256(content)[:24]


def parse_raw_row(row: Mapping[str, object], *, source_sha256: str, source_row: int) -> dict[str, object]:
    """Parse the intentionally small test/source-neutral row representation."""
    source = _source(source_sha256, source_row)
    required = {"id", "task", "story", "query", "answer"}
    if not required.issubset(row):
        raise _fail("missing required lightweight row fields", source_row)
    source_id, task, answer = row["id"], row["task"], row["answer"]
    if not isinstance(source_id, str) or not source_id:
        raise _fail("id must be a nonempty string", source_row)
    if type(task) is not int or task not in {1, 4}:
        raise _fail("task must be integer 1 or 4", source_row)
    if not isinstance(answer, str) or not answer:
        raise _fail("answer must be a nonempty string", source_row)
    selected_edges = _edge_list(row["story"], source_row)
    if len(selected_edges) != len(row["story"]):
        raise _fail("story contains a non-object edge", source_row)
    if not selected_edges:
        raise _fail("story must contain selected visible edges", source_row)
    query = _parse_query(row["query"], source_row)
    sentences = [f"{edge['subject']} is the {edge['relation']} of {edge['object']}." for edge in selected_edges]
    return {
        "example_id": _example_id(source_id, selected_edges, source_sha256),
        "source_id": source_id,
        "source": source,
        "task": task,
        "selected_edges": selected_edges,
        "visible_sentences": sentences,
        "story": " ".join(sentences),
        "query": query,
        "answer": answer,
    }


def _json_field(row: Mapping[str, str], name: str, source_row: int) -> object:
    raw = row.get(name)
    if raw is None:
        raise _fail(f"official CSV missing {name}", source_row)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as error:
        raise _fail(f"official CSV field {name} must be JSON; conversion will not guess", source_row) from error


def _literal_field(row: Mapping[str, str], name: str, source_row: int) -> object:
    raw = row.get(name)
    if raw is None:
        raise _fail(f"official CSV missing {name}", source_row)
    try:
        return ast.literal_eval(raw)
    except (SyntaxError, ValueError) as error:
        raise _fail(f"official CSV field {name} is not a safe Python literal", source_row) from error


def _indexed_names(genders: str, source_row: int) -> list[str]:
    if not isinstance(genders, str) or not genders:
        raise _fail("official genders must be a nonempty string", source_row)
    entries = genders.split(",")
    names: list[str] = []
    for entry in entries:
        name, separator, gender = entry.rpartition(":")
        if not separator or not name or gender not in {"male", "female"}:
            raise _fail("official genders entry is invalid", source_row)
        names.append(name)
    if len(names) != len(set(names)):
        raise _fail("official names must be unique", source_row)
    return names


def _story_sentences(story: str, source_row: int) -> list[str]:
    if not isinstance(story, str) or not story.strip():
        raise _fail("official story must be nonempty", source_row)
    sentences = [part.strip() for part in re.split(r"(?<=\.)\s+", story.strip()) if part.strip()]
    if not sentences or any(not sentence.endswith(".") for sentence in sentences):
        raise _fail("official story does not split into terminal sentences", source_row)
    return sentences


def _selected_edges(
    pairs: object,
    edge_types: object,
    names: Sequence[str],
    source_row: int,
) -> list[dict[str, str]]:
    if not isinstance(pairs, list) or not isinstance(edge_types, list) or len(pairs) != len(edge_types):
        raise _fail("official story_edges and edge_types must be equal-length lists", source_row)
    edges: list[dict[str, str]] = []
    for pair, relation in zip(pairs, edge_types, strict=True):
        if not isinstance(pair, tuple) or len(pair) != 2 or any(type(index) is not int for index in pair):
            raise _fail("official story edge must be an integer pair", source_row)
        left, right = pair
        if left < 0 or right < 0 or left >= len(names) or right >= len(names) or left == right:
            raise _fail("official story edge index is invalid", source_row)
        try:
            edges.append(canonical_edge({"subject": names[right], "relation": relation, "object": names[left]}))
        except ProtocolFormatError as error:
            raise _fail(str(error), source_row) from error
    return edges


def _sentence_bindings(
    story: str,
    clean_story: str,
    edges: Sequence[Mapping[str, str]],
    source_row: int,
) -> list[dict[str, object]]:
    sentences = _story_sentences(story, source_row)
    clean_sentences = set(_story_sentences(clean_story, source_row))
    used: set[int] = set()
    bindings: list[dict[str, object]] = []
    for edge_index, edge in enumerate(edges):
        templates = OFFICIAL_SYNTHETIC_TEMPLATES.get(edge["relation"], ())
        rendered = [
            template.replace("e_1", f"[{edge['object']}]").replace("e_2", f"[{edge['subject']}]") + "."
            for template in templates
        ]
        candidates = [
            (sentence_index, template_index)
            for sentence_index, sentence in enumerate(sentences)
            for template_index, candidate in enumerate(rendered)
            if sentence == candidate and sentence_index not in used
        ]
        if len(candidates) != 1:
            raise _fail(f"edge={edge_index} does not bind one unique visible sentence", source_row)
        sentence_index, template_index = candidates[0]
        used.add(sentence_index)
        bindings.append({
            "edge_index": edge_index,
            "sentence_index": sentence_index,
            "sentence": sentences[sentence_index],
            "sentence_sha256": _sha256(sentences[sentence_index]),
            "template_index": template_index,
            "template_sha256": _sha256(templates[template_index]),
            "edge_provenance": "selected_story" if sentences[sentence_index] in clean_sentences else "selected_disconnected_fact",
        })
    if used != set(range(len(sentences))):
        raise _fail("not every visible sentence is bound to one selected edge", source_row)
    return bindings


def _official_task(task_name: str, source_row: int) -> tuple[int, int]:
    match = re.fullmatch(r"task_(1|4)\.(5|6|7|8)", task_name)
    if not match:
        raise _fail("unsupported official task_name", source_row)
    return int(match.group(1)), int(match.group(2))


def parse_official_csv_row(row: Mapping[str, str], *, source_sha256: str, source_row: int) -> dict[str, object]:
    """Strictly convert an official d045fae CSV row without inferring hidden facts."""
    if set(OFFICIAL_CSV_FIELDS) - set(row):
        raise _fail("official CSV fields incomplete", source_row)
    source_id = row["id"]
    task_name = row["task_name"]
    if not source_id:
        raise _fail("official id is empty", source_row)
    task, length = _official_task(task_name, source_row)
    names = _indexed_names(row["genders"], source_row)
    pairs = _literal_field(row, "story_edges", source_row)
    edge_types = _literal_field(row, "edge_types", source_row)
    selected_edges = _selected_edges(pairs, edge_types, names, source_row)
    query_edge = _literal_field(row, "query_edge", source_row)
    if not isinstance(query_edge, tuple) or len(query_edge) != 2:
        raise _fail("official query_edge must be a pair", source_row)
    left, right = query_edge
    if any(type(index) is not int for index in query_edge) or min(left, right) < 0 or max(left, right) >= len(names):
        raise _fail("official query edge index is invalid", source_row)
    query = {"subject": names[right], "object": names[left]}
    try:
        target = normalize_relation(row["target"])
    except ProtocolFormatError as error:
        raise _fail(str(error), source_row) from error
    source = _source(source_sha256, source_row)
    bindings = _sentence_bindings(row["story"], row["clean_story"], selected_edges, source_row)
    content_id = canonical_sha256({
        "story": row["story"],
        "query": query,
        "answer": target,
        "task": task,
        "length": length,
    })
    raw_hash = _sha256(canonical({field: row[field] for field in OFFICIAL_CSV_FIELDS}))
    return {
        "example_id": f"clutrr-{content_id[:24]}",
        "source_id": source_id,
        "source": source,
        "task": task,
        "length": length,
        "selected_edges": selected_edges,
        "visible_sentences": [binding["sentence"] for binding in bindings],
        "edge_sentence_bindings": bindings,
        "story": row["story"],
        "query": query,
        "answer": target,
        "official_source": {
            "commit": OFFICIAL_SOURCE_COMMIT,
            "raw_row_sha256": raw_hash,
            "task_name": task_name,
            "length": length,
        },
    }


def visible_sentence_edge_bijection(item: Mapping[str, object]) -> dict[int, tuple[str, str, str]]:
    edges = item.get("selected_edges")
    sentences = item.get("visible_sentences")
    if not isinstance(edges, list) or not isinstance(sentences, list) or len(edges) != len(sentences):
        raise _fail("selected edge/sentence cardinalities differ")
    mapping: dict[int, tuple[str, str, str]] = {}
    bindings = item.get("edge_sentence_bindings")
    for index, edge in enumerate(edges):
        if not isinstance(edge, Mapping):
            raise _fail("selected edge is not an object")
        normalized = canonical_edge(edge)
        if isinstance(bindings, list):
            if index >= len(bindings) or not isinstance(bindings[index], Mapping):
                raise _fail(f"missing sentence binding at edge={index}")
            if bindings[index].get("sentence") != sentences[index]:
                raise _fail(f"visible sentence binding mismatch at edge={index}")
        else:
            expected = f"{normalized['subject']} is the {normalized['relation']} of {normalized['object']}."
            if sentences[index] != expected or expected in sentences[:index]:
                raise _fail(f"visible sentence mismatch at edge={index}")
        mapping[index] = (normalized["subject"], normalized["relation"], normalized["object"])
    return mapping


def gold_record(item: Mapping[str, object]) -> dict[str, object]:
    """Return the audit record intentionally excluding query, answer, and hidden graph."""
    keys = ("example_id", "source", "task", "selected_edges", "visible_sentences", "story")
    if not all(key in item for key in keys):
        raise _fail("item lacks gold projection fields")
    return {key: item[key] for key in keys}


def build_manifest(rows: Sequence[Mapping[str, object]], *, source_sha256: str) -> list[dict[str, object]]:
    """Build deterministically; source identifiers must be unique before hashing."""
    ordered_rows = sorted(rows, key=lambda row: str(row.get("id", "")))
    source_ids = [row.get("id") for row in ordered_rows]
    if len(source_ids) != len(set(source_ids)):
        raise _fail("duplicate source id")
    built = [parse_raw_row(row, source_sha256=source_sha256, source_row=index + 1) for index, row in enumerate(ordered_rows)]
    ids = [item["example_id"] for item in built]
    if len(ids) != len(set(ids)):
        raise _fail("duplicate content-hash example_id")
    return sorted(built, key=lambda item: str(item["example_id"]))


def validate_manifest(items: Sequence[Mapping[str, object]], *, source_sha256: str) -> None:
    observed_ids: set[str] = set()
    for item in items:
        source = item.get("source")
        if not isinstance(source, Mapping) or source.get("sha256") != source_sha256:
            raise _fail("source hash drift")
        example_id = item.get("example_id")
        if not isinstance(example_id, str) or example_id in observed_ids:
            raise _fail("duplicate or invalid example_id")
        observed_ids.add(example_id)
        visible_sentence_edge_bijection(item)
        if set(gold_record(item)) != {"example_id", "source", "task", "selected_edges", "visible_sentences", "story"}:
            raise _fail("gold record leaked a private field")


_CALL_TYPES = ("Direct1", "Gold1", "Prose2_T1", "Prose2_T2", "Structured2_T1", "Structured2_T2")


def build_qualification_manifest(base: Sequence[Mapping[str, object]], *, models: Sequence[str]) -> list[dict[str, object]]:
    if not base or not models or any(not isinstance(model, str) or not model for model in models):
        raise _fail("qualification needs base items and nonempty models")
    records: list[dict[str, object]] = []
    for model in sorted(models):
        for call_type in _CALL_TYPES:
            for item in sorted(base, key=lambda value: str(value["example_id"])):
                fixture_id = f"{item['example_id']}:{model}:{call_type}"
                record = {"fixture_id": fixture_id, "base_item_id": item["example_id"], "model": model, "call_type": call_type}
                offline_state: str | None = None
                if call_type == "Prose2_T2":
                    offline_state = materialize_prose(item["selected_edges"])
                elif call_type == "Structured2_T2":
                    offline_state = canonical(materialize_graph(item["selected_edges"]))
                fixture = (
                    {**record, "offline_turn1_state": offline_state}
                    if offline_state is not None
                    else None
                )
                records.append({
                    **record,
                    "offline_turn1_state": offline_state,
                    "offline_t2_fixture_sha256": (
                        canonical_sha256(fixture) if fixture is not None else None
                    ),
                })
    return sorted(records, key=lambda record: (str(record["model"]), str(record["call_type"]), str(record["base_item_id"])))


def offline_t2_fixture_hashes(records: Sequence[Mapping[str, object]]) -> dict[str, str]:
    result: dict[str, str] = {}
    for record in records:
        call_type = record.get("call_type")
        fixture_id = record.get("fixture_id")
        digest = record.get("offline_t2_fixture_sha256")
        if isinstance(call_type, str) and call_type.endswith("_T2"):
            if not isinstance(fixture_id, str) or not isinstance(digest, str) or len(digest) != 64:
                raise _fail("missing pinned offline T2 fixture hash")
            result[fixture_id] = digest
    return result
