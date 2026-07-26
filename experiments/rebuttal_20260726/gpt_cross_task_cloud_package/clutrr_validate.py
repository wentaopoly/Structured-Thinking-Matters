"""Validation and checkpoint reconstruction for auditable item records."""
from __future__ import annotations

from copy import deepcopy
from typing import Mapping, Sequence


class RecordValidationError(ValueError):
    """A record cannot enter primary metric denominators."""


def rebuild_from_checkpoints(checkpoints: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    rebuilt: list[dict[str, object]] = []
    for checkpoint in checkpoints:
        example_id = checkpoint.get("example_id")
        turns = checkpoint.get("turns")
        if not isinstance(example_id, str) or not isinstance(turns, dict):
            raise RecordValidationError("checkpoint needs example_id and turns")
        rebuilt.append({"example_id": example_id, "turns": deepcopy(turns), "checkpoint": deepcopy(dict(checkpoint))})
    return rebuilt


def _validate_record(record: Mapping[str, object]) -> dict[str, object]:
    copied = deepcopy(dict(record))
    for field in ("example_id", "arm", "outcome"):
        if not isinstance(copied.get(field), str):
            raise RecordValidationError(f"record needs string {field}")
    if copied["outcome"] not in {"correct", "incorrect"}:
        raise RecordValidationError("outcome must be correct or incorrect")
    return copied


def validate_records(records: Sequence[Mapping[str, object]]) -> dict[str, object]:
    validated = [_validate_record(record) for record in records]
    identifiers = [str(record["example_id"]) for record in validated]
    if len(set(identifiers)) != len(identifiers):
        raise RecordValidationError("duplicate example_id records are not valid in one arm")
    protocol_bad = [str(record["example_id"]) for record in validated
                    if record.get("failure_class") == "item_protocol_incorrect"]
    return {"records": validated, "incorrect_protocol_items": protocol_bad, "n_records": len(validated)}
