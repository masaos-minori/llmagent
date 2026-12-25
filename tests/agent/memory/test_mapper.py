"""
tests/test_mapper.py
Unit tests for memory/mapper.py: row_to_event conversion.
"""

from __future__ import annotations

import sqlite3
import struct
from typing import cast

import pytest
from agent.memory.enums import EventType, ResolutionState
from agent.memory.exceptions import MemorySchemaError
from agent.memory.mapper import _floats_to_blob, row_to_event
from agent.memory.models import EpisodicEvent
from shared.vector_validation import get_embedding_dims


class TestRowToEvent:
    """Canonical event row → EpisodicEvent conversion (`REQ-005`, `REQ-009`)."""

    def test_canonical_row_conversion(self) -> None:
        row = {
            "event_id": "e1",
            "event_type": "failure",
            "resolution_state": "resolved",
            "repository": "llmagent",
            "branch": "master",
            "session_id": 42,
            "turn_id": "3",
            "tool_call_id": "call-1",
            "content": "some content",
            "summary": "a summary",
            "entities": '["api", "db"]',
            "recurrence": 2,
            "importance": 0.8,
            "event_time": "2026-01-01T00:00:00Z",
            "created_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-02T00:00:00Z",
        }
        event = row_to_event(row)
        assert event == EpisodicEvent(
            event_id="e1",
            event_type=EventType.FAILURE,
            content="some content",
            resolution_state=ResolutionState.RESOLVED,
            repository="llmagent",
            branch="master",
            session_id=42,
            turn_id="3",
            tool_call_id="call-1",
            summary="a summary",
            entities=["api", "db"],
            recurrence=2,
            importance=0.8,
            event_time="2026-01-01T00:00:00Z",
            created_at="2026-01-01T00:00:00Z",
            updated_at="2026-01-02T00:00:00Z",
        )

    def test_canonical_row_defaults(self) -> None:
        """The DDL defaults: unresolved state, recurrence 1, importance 0.5, empty text fields."""
        event = row_to_event(
            {"event_id": "e2", "event_type": "work_result", "content": "data"}
        )
        assert event.resolution_state == ResolutionState.UNRESOLVED
        assert event.recurrence == 1
        assert event.importance == 0.5
        assert event.repository == ""
        assert event.branch == ""
        assert event.summary == ""
        assert event.entities == []
        assert event.session_id is None
        assert event.turn_id is None
        assert event.tool_call_id is None

    def test_entities_as_list_already(self) -> None:
        event = row_to_event(
            {
                "event_id": "e3",
                "event_type": "decision_history",
                "content": "data",
                "entities": ["api"],
            }
        )
        assert event.entities == ["api"]

    def test_unknown_event_type_raises(self) -> None:
        """No silent fallback: an event type outside the canonical taxonomy is refused."""
        import pytest

        with pytest.raises(Exception, match="EventType"):
            row_to_event(
                {"event_id": "e4", "event_type": "semantic", "content": "data"}
            )

    def test_unknown_resolution_state_raises(self) -> None:
        import pytest

        with pytest.raises(Exception, match="resolution_state"):
            row_to_event(
                {
                    "event_id": "e5",
                    "event_type": "failure",
                    "content": "data",
                    "resolution_state": "open",
                }
            )

    def test_canonical_shape_has_no_pinned_field(self) -> None:
        import dataclasses

        field_names = {f.name for f in dataclasses.fields(EpisodicEvent)}
        assert "pinned" not in field_names

    def test_sqlite_row_conversion(self) -> None:
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute(
            "CREATE TABLE t (event_id TEXT, event_type TEXT, resolution_state TEXT,"
            " repository TEXT, branch TEXT, session_id INT, turn_id TEXT,"
            " tool_call_id TEXT, content TEXT, summary TEXT, entities TEXT,"
            " recurrence INT, importance REAL, event_time TEXT,"
            " created_at TEXT, updated_at TEXT)",
        )
        conn.execute(
            "INSERT INTO t VALUES ('e6', 'resolution', 'verified', 'repo', 'main', 7, '2',"
            " 'call-2', 'content', 'summary', '[\"db\"]', 3, 0.9,"
            " '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z', '2026-01-02T00:00:00Z')",
        )
        row = conn.execute("SELECT * FROM t").fetchone()
        assert row is not None
        event = row_to_event(row)
        assert event.event_id == "e6"
        assert event.resolution_state == ResolutionState.VERIFIED
        assert event.branch == "main"
        assert event.entities == ["db"]
        assert event.recurrence == 3
        assert event.importance == 0.9


class TestMalformedEntities:
    """A corrupted `entities` column is reported as a schema error naming it."""

    @pytest.mark.parametrize("raw", ["not json", '{"a": 1}', 5])
    def test_bad_entities_raise_schema_error(self, raw: object) -> None:
        row = {
            "event_id": "e1",
            "event_type": next(iter(EventType)).value,
            "content": "c",
            "entities": raw,
        }

        with pytest.raises(MemorySchemaError, match="entities"):
            row_to_event(row)


class TestFloatsToBlob:
    """`_floats_to_blob` applies the shared vector contract (`REQ-002`, `AC-002`)."""

    @staticmethod
    def _pack(values: list[object]) -> bytes:
        # The case deliberately injects non-float elements; the signature is list[float].
        return _floats_to_blob(cast(list[float], values))

    def _valid_floats(self) -> list[float]:
        return [0.1] * get_embedding_dims()

    def test_blob_uses_explicit_little_endian_float32_layout(self) -> None:
        blob = _floats_to_blob([1.0, 2.0], expected_dim=2)
        assert blob == struct.pack("<2f", 1.0, 2.0)
        assert struct.unpack("<2f", blob) == (1.0, 2.0)

    def test_wrong_length_raises_dimension_mismatch(self) -> None:
        with pytest.raises(ValueError, match="Embedding dimension mismatch"):
            self._pack([0.1, 0.2, 0.3])

    def test_non_finite_elements_raise(self) -> None:
        nan_vector: list[object] = [*self._valid_floats()]
        nan_vector[0] = float("nan")
        with pytest.raises(ValueError):
            self._pack(nan_vector)
        inf_vector: list[object] = [*self._valid_floats()]
        inf_vector[1] = float("inf")
        with pytest.raises(ValueError):
            self._pack(inf_vector)

    def test_boolean_element_raises(self) -> None:
        vector: list[object] = [*self._valid_floats()]
        vector[2] = True
        with pytest.raises(ValueError):
            self._pack(vector)

    def test_string_element_raises(self) -> None:
        vector: list[object] = [*self._valid_floats()]
        vector[3] = "oops"
        with pytest.raises(ValueError):
            self._pack(vector)
