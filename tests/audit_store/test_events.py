"""
tests/audit_store/test_events.py
Unit tests for audit_store/events.py (implementation procedure 2).

Covers: closed vocabularies tested per value, normalized field names,
details_json allow-list, event-size limit, path/URL pattern rejection
(Plan Validation plan; AC-1, AC-2, AC-7).
"""

from __future__ import annotations

import dataclasses
import time
import uuid
from typing import get_args

import orjson
import pytest
from audit_store import events as mod
from shared.write_outcome import WriteOutcome

LEGACY_NAMES = ("event", "ts", "error_type", "mcp_request_id", "task_linkage")


def _event(**overrides: object) -> mod.AuditEvent:
    """Build a minimal valid event with the given fields overridden."""
    base: dict[str, object] = {
        "event_id": "0198f3a6-0000-7000-8000-000000000000",
        "event_type": "turn_start",
        "outcome": "ok",
        "error_code": "",
    }
    base.update(overrides)
    return mod.AuditEvent(**base)  # type: ignore[arg-type] — fixture dict unpacking


def _canonical_size(event: mod.AuditEvent) -> int:
    """Canonical serialized size of an event under the contract size check."""
    return len(orjson.dumps(dataclasses.asdict(event), option=orjson.OPT_SORT_KEYS))


class TestClosedVocabularies:
    def test_event_types_accept_every_enumerated_value(self) -> None:
        for event_type in sorted(mod.EVENT_TYPES):
            mod.validate_event(_event(event_type=event_type))

    def test_outcomes_accept_every_enumerated_value(self) -> None:
        for outcome in sorted(mod.OUTCOMES):
            mod.validate_event(_event(outcome=outcome))

    def test_error_codes_accept_every_enumerated_value(self) -> None:
        for error_code in sorted(mod.ERROR_CODES):
            mod.validate_event(_event(error_code=error_code))

    def test_the_audit_failure_member_is_registered(self) -> None:
        # REQ-009, AC-9: the shell call boundary reports this code, so the closed union carries it.
        # `ERROR_CODES` here is the derived reference to `scripts/shared/error_codes.py`, so the
        # member can only come from the vocabulary source, not from a restatement in this module.
        assert "audit_unavailable" in mod.ERROR_CODES
        mod.validate_event(_event(error_code="audit_unavailable"))

    def test_write_outcome_values_are_sourced_from_shared(self) -> None:
        # The spelling decision stays in scripts/shared/write_outcome.py (UNK-05);
        # this test reads the live definition instead of restating literals.
        assert mod.WRITE_OUTCOME_VALUES == frozenset(get_args(WriteOutcome))
        assert mod.WRITE_OUTCOME_VALUES

    def test_write_outcome_accepts_enum_values_and_empty(self) -> None:
        for value in sorted(mod.WRITE_OUTCOME_VALUES):
            mod.validate_event(_event(write_outcome=value))
        mod.validate_event(_event(write_outcome=""))

    def test_empty_error_code_passes_for_events_with_no_failure(self) -> None:
        mod.validate_event(_event(error_code=""))

    def test_values_outside_closed_sets_are_rejected(self) -> None:
        with pytest.raises(ValueError, match="event_type"):
            mod.validate_event(_event(event_type="unseen_event"))
        with pytest.raises(ValueError, match="outcome"):
            mod.validate_event(_event(outcome="maybe"))
        with pytest.raises(ValueError, match="error_code"):
            mod.validate_event(_event(error_code="unseen_code"))
        with pytest.raises(ValueError, match="write_outcome"):
            mod.validate_event(_event(write_outcome="maybe_applied"))


class TestNormalizedNames:
    def test_dto_carries_only_normalized_names(self) -> None:
        names = {f.name for f in dataclasses.fields(mod.AuditEvent)}
        for legacy in LEGACY_NAMES:
            assert legacy not in names
        assert {
            "event_type",
            "occurred_at",
            "recorded_at",
            "error_code",
            "request_id",
            "task_id",
            "turn_id",
        } <= names

    def test_canonical_field_list_is_complete_and_ordered(self) -> None:
        names = tuple(f.name for f in dataclasses.fields(mod.AuditEvent))
        assert names == (
            "event_id",
            "schema_version",
            "event_type",
            "occurred_at",
            "recorded_at",
            "service",
            "service_instance_id",
            "stream_id",
            "event_seq",
            "source",
            "actor_type",
            "actor_id_hash",
            "session_id",
            "turn_id",
            "workflow_id",
            "task_id",
            "operation_id",
            "request_id",
            "idempotency_key_hash",
            "args_hash",
            "tool_name",
            "target_type",
            "target_id",
            "outcome",
            "write_outcome",
            "error_code",
            "details_json",
            "previous_hash",
            "record_hash",
        )

    def test_task_id_and_turn_id_are_separate_fields(self) -> None:
        # The atomic rename: task_id is the workflow task, turn_id the turn.
        event = _event(task_id="task-1", turn_id="turn-1")
        assert event.task_id == "task-1"
        assert event.turn_id == "turn-1"


class TestDetailsAllowList:
    def test_allowed_live_key_passes(self) -> None:
        mod.validate_event(
            _event(event_type="mcp_tool_exec", details_json={"duration_ms": "42"})
        )

    def test_preview_keys_pass_for_every_event_type(self) -> None:
        for event_type in sorted(mod.DETAILS_ALLOW_LIST):
            mod.validate_event(
                _event(
                    event_type=event_type,
                    details_json={"args_preview_truncated": "true"},
                )
            )

    def test_allow_list_covers_every_event_type(self) -> None:
        assert set(mod.DETAILS_ALLOW_LIST) == set(mod.EVENT_TYPES)

    def test_maintenance_op_entry_carries_the_run_keys(self) -> None:
        """REQ-008, audout003 REQ-001: the entry is the six run keys plus the link key plus
        the preview keys."""
        run_keys = {
            "op",
            "rows_returned",
            "format",
            "path_hash",
            "backup_id",
            "truncated",
            "resolved_operation",
        }
        assert mod.DETAILS_ALLOW_LIST["maintenance_op"] == mod._PREVIEW_KEYS | run_keys

    def test_link_key_passes_only_for_maintenance_op(self) -> None:
        """audout003 REQ-001: the link key is registered for `maintenance_op` only."""
        mod.validate_event(
            _event(
                event_type="maintenance_op",
                details_json={"resolved_operation": "op-1"},
            )
        )
        for event_type in ("mcp_tool_exec", "memory_op"):
            with pytest.raises(ValueError, match="resolved_operation"):
                mod.validate_event(
                    _event(
                        event_type=event_type,
                        details_json={"resolved_operation": "op-1"},
                    )
                )

    def test_termination_result_passes_only_for_mcp_tool_exec(self) -> None:
        """Plan 20261211-080921_gitreview003, REQ-004: the recorded termination step key.

        The key is registered for `mcp_tool_exec` only, so every other event type still
        refuses it at append time.
        """
        mod.validate_event(
            _event(
                event_type="mcp_tool_exec",
                details_json={"termination_result": "exited_after_term"},
            )
        )
        for event_type in sorted(mod.DETAILS_ALLOW_LIST):
            if event_type == "mcp_tool_exec":
                continue
            with pytest.raises(ValueError, match="termination_result"):
                mod.validate_event(
                    _event(
                        event_type=event_type,
                        details_json={"termination_result": "exited_after_term"},
                    )
                )

    def test_record_fields_allow_listed_by_owner_decision_pass(self) -> None:
        """Owner decision of 2026-12-04: non-contract record fields pass for their event types."""
        mod.validate_event(
            _event(
                event_type="tool_exec",
                details_json={
                    "operation_type": "WRITE",
                    "resource_scope": '{"path": "sha256-hex"}',
                    "dedup_state": "replayed",
                    "execution_snapshot_json": '{"python": "3.13"}',
                    "artifact_uri": "sha256-hex",
                },
            )
        )
        mod.validate_event(
            _event(
                event_type="tool_approval",
                details_json={
                    "operation_type": "WRITE",
                    "resource_scope": "{}",
                    "risk": "high",
                    "decision": "dry_run",
                    "preview_source": "static",
                    "fallback_reason": "",
                },
            )
        )

    def test_carry_value_hashes_path_like_values(self) -> None:
        """Owner decision of 2026-12-04: path-like values enter details_json as sha256 hex."""
        import hashlib as _hashlib

        assert mod.carry_value("/tmp/x") == _hashlib.sha256(b"/tmp/x").hexdigest()
        assert (
            mod.carry_value("https://example.invalid/a")
            == _hashlib.sha256(b"https://example.invalid/a").hexdigest()
        )
        assert mod.carry_value("plain") == "plain"
        mod.validate_event(
            _event(
                event_type="tool_exec",
                details_json={"resource_scope": mod.carry_value("/tmp/x")},
            )
        )

    def test_key_outside_allow_list_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="allow-list"):
            mod.validate_event(
                _event(event_type="turn_start", details_json={"secret": "value"})
            )

    def test_key_allowed_for_another_event_type_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="allow-list"):
            mod.validate_event(
                _event(event_type="turn_start", details_json={"duration_ms": "42"})
            )

    def test_retention_purged_accepts_its_registered_keys(self) -> None:
        """The purge event's five keys are string values, as the allow-list convention holds."""
        mod.validate_event(
            _event(
                event_type="retention_purged",
                details_json={
                    "run_id": "0198f3a6-0000-7000-8000-000000000000",
                    "stream_id": "shell",
                    "rows_deleted": "4",
                    "rows_blocked": "0",
                    "batches_run": "1",
                },
            )
        )

    def test_retention_purged_rejects_a_key_outside_its_entry(self) -> None:
        with pytest.raises(ValueError, match="allow-list"):
            mod.validate_event(
                _event(
                    event_type="retention_purged",
                    details_json={"rows_deleted": "4", "anchor_seq": "4"},
                )
            )


class TestSizeLimit:
    def test_limit_constant_is_pinned(self) -> None:
        # 8192 B fixed by the owner on 2026-12-03 for this row.
        assert mod.MAX_EVENT_BYTES == 8192

    def test_event_exactly_at_limit_passes(self) -> None:
        base = _event(event_type="turn_start")
        sample = _event(event_type="turn_start", details_json={"worker_id": "x"})
        # sample carries a one-character value, so size(n) = base + overhead - 1 + n.
        overhead = _canonical_size(sample) - _canonical_size(base)
        value_len = mod.MAX_EVENT_BYTES - _canonical_size(base) - overhead + 1
        event = _event(
            event_type="turn_start", details_json={"worker_id": "x" * value_len}
        )
        assert _canonical_size(event) == mod.MAX_EVENT_BYTES
        mod.validate_event(event)

    def test_event_over_limit_is_rejected(self) -> None:
        base = _event(event_type="turn_start")
        sample = _event(event_type="turn_start", details_json={"worker_id": "x"})
        overhead = _canonical_size(sample) - _canonical_size(base)
        value_len = mod.MAX_EVENT_BYTES - _canonical_size(base) - overhead + 2
        event = _event(
            event_type="turn_start", details_json={"worker_id": "x" * value_len}
        )
        assert _canonical_size(event) == mod.MAX_EVENT_BYTES + 1
        with pytest.raises(ValueError, match="size limit"):
            mod.validate_event(event)


class TestPathAndUrlRejection:
    def test_absolute_path_in_details_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="path or URL"):
            mod.validate_event(
                _event(
                    event_type="turn_start",
                    details_json={"worker_id": "/etc/passwd"},
                )
            )

    def test_url_in_details_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="path or URL"):
            mod.validate_event(
                _event(
                    event_type="mcp_tool_exec",
                    details_json={"host": "https://example.com/path"},
                )
            )

    def test_absolute_path_in_string_field_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="path or URL"):
            mod.validate_event(_event(target_id="/opt/llm/db/audit.sqlite"))


def test_maintenance_event_fixes_the_record_envelope() -> None:
    before = time.time()
    event = mod.maintenance_event({"op": "query"})

    assert uuid.UUID(event.event_id).version == 4
    assert before <= event.occurred_at <= time.time()
    assert event == mod.AuditEvent(
        event_id=event.event_id,
        event_type="maintenance_op",
        occurred_at=event.occurred_at,
        source="maintenance",
        outcome="ok",
        details_json={"op": "query"},
    )
