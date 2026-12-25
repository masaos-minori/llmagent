"""scripts/agent/memory/mapper.py

Shared SQLite row → EpisodicEvent conversion helper, and shared utilities.

Used by both store.py (Row objects) and retriever.py (dict rows).
"""

from __future__ import annotations

import sqlite3
import struct
from collections.abc import Mapping

import orjson
from shared.vector_validation import (
    VectorViolation,
    first_element_violation,
    get_embedding_dims,
)

from agent.memory.enums import EventType, ResolutionState
from agent.memory.exceptions import MemorySchemaError
from agent.memory.models import EpisodicEvent


def _floats_to_blob(values: list[float], expected_dim: int | None = None) -> bytes:
    """Pack float list to little-endian IEEE-754 BLOB for vec0 MATCH queries.

    The shared vector contract (`shared.vector_validation.first_element_violation`) is
    applied with `expected_dim`, defaulting to the configured dimension from
    `shared.vector_validation.get_embedding_dims()`. Non-numeric, non-finite and out-of-range
    elements raise `ValueError`, as does a list whose count differs from the expected
    dimension.
    """
    expected = expected_dim if expected_dim is not None else get_embedding_dims()
    violation: VectorViolation | None = first_element_violation(
        values, expected_dims=expected
    )
    if violation is not None:
        if violation.fault == "length":
            raise ValueError(
                f"Embedding dimension mismatch: expected {expected}, got {len(values)}",
            )
        raise ValueError(
            f"Embedding {violation.fault} at index {violation.index} ({violation.value_repr})",
        )
    return struct.pack(f"<{expected}f", *values)


def _opt_str_default(
    d: Mapping[str, object], key: str, default: str | None
) -> str | None:
    """Return string value for key, or `default` if absent or None; raises MemorySchemaError on wrong type."""
    v = d.get(key)
    if v is None:
        return default
    if not isinstance(v, str):
        raise MemorySchemaError(
            f"Field {key!r} must be str or None, got {type(v).__name__}"
        )
    return v


def _opt_str(d: Mapping[str, object], key: str) -> str:
    """Return string value for key, or "" if absent or None; raises MemorySchemaError on wrong type."""
    result = _opt_str_default(d, key, "")
    return result if result is not None else ""


def _require(d: Mapping[str, object], key: str) -> object:
    """Retrieve a required field from the mapping, raising MemorySchemaError if missing."""
    try:
        return d[key]
    except KeyError as e:
        raise MemorySchemaError(f"Memory row missing required field: {key!r}") from e


def _opt_int(d: Mapping[str, object], key: str) -> int | None:
    """Return int value for key, or None if absent or None; raises MemorySchemaError on wrong type."""
    v = d.get(key)
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, int):
        raise MemorySchemaError(
            f"Field {key!r} must be int or None, got {type(v).__name__}"
        )
    return v


def _opt_str_or_none(d: Mapping[str, object], key: str) -> str | None:
    """Return string value for key, or None if absent; raises MemorySchemaError on wrong type."""
    return _opt_str_default(d, key, None)


def _parse_tags(raw: object) -> list[str]:
    """Parse tags from a JSON string or list value."""
    if isinstance(raw, str):
        parsed = orjson.loads(raw)
        if not isinstance(parsed, list):
            raise MemorySchemaError(
                f"tags must be a JSON string of list, got {type(parsed).__name__}"
            )
        return [str(v) for v in parsed]
    if isinstance(raw, list):
        return [str(v) for v in raw]
    raise MemorySchemaError(
        f"tags must be a JSON string or list, got {type(raw).__name__}"
    )


def _parse_importance(d: Mapping[str, object]) -> float:
    """Parse importance with a default of 0.5 when None."""
    val = d.get("importance")
    if val is None:
        return 0.5
    try:
        if isinstance(val, (int, float)):
            return float(val)
        raise TypeError(f"importance must be int or float, got {type(val).__name__}")
    except (TypeError, ValueError) as e:
        raise MemorySchemaError(
            f"Invalid importance value: {d.get('importance')!r}"
        ) from e


def _parse_event_type(d: Mapping[str, object]) -> EventType:
    """Parse and validate the canonical event_type field."""
    try:
        return EventType(str(_require(d, "event_type")))
    except ValueError as e:
        raise MemorySchemaError(str(e)) from e


def _parse_resolution_state(raw: object | None) -> ResolutionState:
    """Parse resolution_state with UNRESOLVED as the default, the DDL default value."""
    if raw is None:
        return ResolutionState.UNRESOLVED
    try:
        return ResolutionState(str(raw))
    except ValueError as e:
        raise MemorySchemaError(f"Invalid resolution_state: {e}") from e


def _parse_recurrence(d: Mapping[str, object]) -> int:
    """Parse recurrence with a default of 1 when None, the DDL default value."""
    val = d.get("recurrence")
    if val is None:
        return 1
    if isinstance(val, bool) or not isinstance(val, int):
        raise MemorySchemaError(
            f"Field 'recurrence' must be int or None, got {type(val).__name__}"
        )
    return val


def row_to_event(row: sqlite3.Row | Mapping[str, object]) -> EpisodicEvent:
    """Convert a canonical episodic_events sqlite3.Row or dict to EpisodicEvent.

    Required fields (NOT NULL in the canonical DDL): event_id, event_type, content.
    Fields with DDL defaults: resolution_state → unresolved, recurrence → 1, importance → 0.5,
    repository, branch, summary, entities → empty. Nullable fields: session_id, turn_id,
    tool_call_id, event_time, created_at, updated_at. The canonical shape has no pinned column.
    """
    d = dict(row)
    _eid = _require(d, "event_id")
    _eid = str(_eid) if not isinstance(_eid, str) else _eid
    _content = _require(d, "content")
    if not isinstance(_content, str):
        raise MemorySchemaError(f"content must be str, got {type(_content).__name__}")

    return EpisodicEvent(
        event_id=_eid,
        event_type=_parse_event_type(d),
        content=_content,
        resolution_state=_parse_resolution_state(d.get("resolution_state")),
        repository=_opt_str(d, "repository"),
        branch=_opt_str(d, "branch"),
        session_id=_opt_int(d, "session_id"),
        turn_id=_opt_str_or_none(d, "turn_id"),
        tool_call_id=_opt_str_or_none(d, "tool_call_id"),
        summary=_opt_str(d, "summary"),
        entities=_parse_tags(d.get("entities", "[]")),
        recurrence=_parse_recurrence(d),
        importance=_parse_importance(d),
        event_time=_opt_str(d, "event_time"),
        created_at=_opt_str(d, "created_at"),
        updated_at=_opt_str(d, "updated_at"),
    )


def superseded_condition(alias: str) -> str:
    """SQL condition that is true for a row a newer row of the same type duplicates.

    `alias` names the `episodic_events` row of the enclosing statement. Such a row stays
    stored but is neither recalled nor matched by exact dedup.
    """
    return (
        "EXISTS (SELECT 1 FROM episodic_relations r"
        " JOIN episodic_events s ON s.event_id = r.source_event_id"
        f" WHERE r.target_event_id = {alias}.event_id"
        " AND r.relation_type = 'duplicate_of'"
        f" AND s.event_type = {alias}.event_type)"
    )
