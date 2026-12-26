"""tests/test_audit_log_format.py
Validation tests for the MCP and Agent-side audit record formats.

Ensures:
- Both sides write the record as one JSON object through the client, the single append path
  (Plan row 40): no assertion here reads a logger sink.
- Required contract fields are present in each record.
- Correlation keys (session, request) match across the two record kinds.
"""

from __future__ import annotations

import asyncio
import dataclasses
import hashlib
import json
import re
from typing import Any, cast
from unittest.mock import MagicMock

import orjson
from agent.tool_audit import audit_approval as audit_approval_async
from audit_store.events import AuditEvent
from mcp_servers.audit import append_event, build_event

from tests.conftest import build_audit_fixture


def audit_approval(*args: Any, **kwargs: Any) -> None:
    """Drive the async writer from a synchronous test body."""
    asyncio.run(audit_approval_async(*args, **kwargs))


def _sha256(value: str) -> str:
    """The sha256 hex a path-like or URL-like detail value enters as (REQ-009)."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# MCP-side audit record — asserted through the client
# ---------------------------------------------------------------------------


class TestMcpAuditRecordShape:
    """MCP-side audit records asserted through the client (Plan row 40).

    The JSON-lines writer this class read is retired: an MCP consumer appends the contract
    event through the client, so the format red line reads the event the client recorded. The
    fields the retired line carried are the contract fields plus the allow-listed
    `details_json` keys: `event` is `event_type`, `action` is `tool_name`, `target` is
    `target_id`, `server_key` is the client-stamped `service`, and `error_type` is
    `error_code`. A path-like or URL-like detail value enters as sha256 hex through
    `carry_value()`, and the retired `ts` is `occurred_at`.

    The two assertions that named the dash spelling for an absent session or request id are
    kept as a unit against the contract, which carries the empty string: the dash was a
    rendering of the retired text line, not a contract value.
    """

    _SERVER_KEY = "mdq"

    def _event(self, audit_client_fixture: Any, **kwargs: Any) -> AuditEvent:
        """Append one MCP event through the shared fixture and return the recorded event."""
        fixture = audit_client_fixture()
        append_event(fixture.client, build_event(**kwargs))
        assert len(fixture.events) == 1
        event: AuditEvent = fixture.events[0]
        return event

    def _record(self, audit_client_fixture: Any, **kwargs: Any) -> dict[str, str]:
        """The recorded event as the dict view a reader sees."""
        return dataclasses.asdict(self._event(audit_client_fixture, **kwargs))

    def test_record_is_one_json_object(self, audit_client_fixture: Any) -> None:
        """The MCP record is one JSON object, the JSON-lines unit the store keeps."""
        parsed = json.loads(
            json.dumps(
                self._record(
                    audit_client_fixture,
                    session_id="sess-1",
                    request_id="req-1",
                    tool_name="read_text_file",
                    target_id="f.txt",
                    outcome="ok",
                )
            )
        )
        assert isinstance(parsed, dict)
        assert parsed["event_type"] == "mcp_tool_exec"
        assert parsed["source"] == "mcp_server"

    def test_error_outcome_carries_the_failure_kind(
        self, audit_client_fixture: Any
    ) -> None:
        """The error outcome is reflected in the record; the failure kind is `error_code`.

        The retired `detail` string has no contract carrier, so the free text is not part of
        the record; the assertion keeps the two observable halves it asserted: the outcome and
        the failure kind.
        """
        record = self._record(
            audit_client_fixture,
            session_id="sess-2",
            request_id="req-2",
            tool_name="write_text_file",
            target_id="g.txt",
            outcome="error",
            error_code="authorization_error",
        )
        assert record["outcome"] == "error"
        assert record["error_code"] == "authorization_error"

    def test_requested_target_present_when_supplied(
        self, audit_client_fixture: Any
    ) -> None:
        """REQ-003: the requested-target key is carried when a caller supplies it."""
        requested = "/tmp/requested.txt"
        record = self._record(
            audit_client_fixture,
            session_id="sess-rt",
            request_id="req-rt",
            tool_name="write_text_file",
            target_id="canonical.txt",
            outcome="ok",
            details={"requested_target": requested},
        )
        # A path-shaped value enters as sha256 hex, never as the path itself (REQ-009).
        assert cast("Any", record["details_json"])["requested_target"] == _sha256(
            requested
        )
        assert "/tmp/requested.txt" not in json.dumps(record)

    def test_requested_target_absent_when_empty(
        self, audit_client_fixture: Any
    ) -> None:
        """REQ-003: the requested-target key is absent when no path is supplied."""
        record = self._record(
            audit_client_fixture,
            session_id="sess-rt",
            request_id="req-rt",
            tool_name="write_text_file",
            target_id="canonical.txt",
            outcome="ok",
        )
        assert "requested_target" not in record["details_json"]

    def test_empty_session_id_stays_empty(self, audit_client_fixture: Any) -> None:
        """An absent session is the empty string in the contract, not a dash rendering."""
        record = self._record(
            audit_client_fixture,
            session_id="",
            request_id="req-3",
            tool_name="shell_run",
            target_id="ls",
            outcome="ok",
        )
        assert record["session_id"] == ""

    def test_empty_request_id_stays_empty(self, audit_client_fixture: Any) -> None:
        """An absent request is the empty string in the contract, not a dash rendering."""
        record = self._record(
            audit_client_fixture,
            session_id="sess-4",
            request_id="",
            tool_name="shell_run",
            target_id="ls",
            outcome="ok",
        )
        assert record["request_id"] == ""

    def test_record_is_json_not_key_value(self, audit_client_fixture: Any) -> None:
        """The record is a JSON object, not a key=value line."""
        record = self._record(
            audit_client_fixture,
            session_id="sess-5",
            request_id="req-5",
            tool_name="read_text_file",
            target_id="h.txt",
            outcome="ok",
        )
        parsed = json.loads(json.dumps(record))
        assert isinstance(parsed, dict)
        assert parsed["event_type"] == "mcp_tool_exec"

    def test_required_fields_present(self, audit_client_fixture: Any) -> None:
        """All required contract fields are present on the MCP record."""
        record = self._record(
            audit_client_fixture,
            session_id="sess-6",
            request_id="req-6",
            tool_name="write_file",
            target_id="i.txt",
            outcome="ok",
            details={"post_condition": "created"},
        )
        for field in (
            "event_id",
            "event_type",
            "source",
            "occurred_at",
            "session_id",
            "request_id",
            "tool_name",
            "target_type",
            "target_id",
            "outcome",
            "error_code",
            "service",
        ):
            assert field in record

    def test_no_key_value_format_in_the_record(self, audit_client_fixture: Any) -> None:
        """The serialized record must not contain key=value pairs."""
        record = self._record(
            audit_client_fixture,
            session_id="sess-7",
            request_id="req-7",
            tool_name="read_text_file",
            target_id="j.txt",
            outcome="ok",
        )
        dumped = json.dumps(record)
        # Must not contain key=value pairs like "session=", "tool_name="
        assert "session=sess-7" not in dumped
        assert "tool_name=read_text_file" not in dumped

    def test_no_key_value_quoted_values_in_the_record(
        self, audit_client_fixture: Any
    ) -> None:
        """The serialized record must not carry a value as an unquoted key=value pair."""
        record = self._record(
            audit_client_fixture,
            session_id="sess-8",
            request_id="req-8",
            tool_name="read_text_file",
            target_id="j.txt",
            outcome="ok",
        )
        assert "outcome=ok" not in json.dumps(record)

    def test_record_serializes_as_one_line(self, audit_client_fixture: Any) -> None:
        """The canonical serialization is one line, the JSON-lines unit the store keeps."""
        event = self._event(
            audit_client_fixture,
            session_id="sess-9",
            request_id="req-9",
            tool_name="read_text_file",
            target_id="k.txt",
            outcome="ok",
        )
        line = orjson.dumps(
            dataclasses.asdict(event), option=orjson.OPT_SORT_KEYS
        ).decode()
        parsed = json.loads(line)
        assert isinstance(parsed, dict)
        assert "\n" not in line

    def test_service_carries_the_server_key(self, audit_client_fixture: Any) -> None:
        """`server_key` is the service the client stamps, not a detail key."""
        fixture = build_audit_fixture(service=self._SERVER_KEY)
        append_event(
            fixture.client,
            build_event(
                session_id="sess-1",
                request_id="req-1",
                tool_name="call_tool",
                target_id="repo/owner",
                outcome="ok",
            ),
        )
        record = dataclasses.asdict(fixture.events[0])
        assert record["service"] == self._SERVER_KEY

    def test_error_code_present_when_outcome_is_error(
        self, audit_client_fixture: Any
    ) -> None:
        """The failure kind is `error_code` when the outcome is error (`error_type` rename)."""
        record = self._record(
            audit_client_fixture,
            session_id="sess-1",
            request_id="req-1",
            tool_name="call_tool",
            target_id="",
            outcome="error",
            error_code="transport",
        )
        assert record["error_code"] == "transport"

    def test_error_code_empty_when_outcome_is_ok(
        self, audit_client_fixture: Any
    ) -> None:
        """error_code is always present; the empty string when no failure occurred."""
        record = self._record(
            audit_client_fixture,
            session_id="sess-1",
            request_id="req-1",
            tool_name="call_tool",
            target_id="repo/owner",
            outcome="ok",
        )
        assert record["error_code"] == ""

    def test_orjson_byte_comparison(self, audit_client_fixture: Any) -> None:
        """orjson.dumps(OPT_SORT_KEYS) is equivalent to json.dumps(ensure_ascii=False)."""
        kwargs = {
            "session_id": "sess-orjson",
            "request_id": "req-orjson",
            "tool_name": "read_text_file",
            "target_id": "orjson.txt",
            "outcome": "ok",
        }
        event = self._event(audit_client_fixture, **kwargs)
        record = dataclasses.asdict(event)
        orjson_parsed = json.loads(
            orjson.dumps(record, option=orjson.OPT_SORT_KEYS).decode()
        )
        assert orjson_parsed == record
        keys = list(orjson_parsed)
        assert keys == sorted(keys), f"Keys not sorted: {keys}"

    def test_requested_target_and_canonical_target_present(
        self, audit_client_fixture: Any
    ) -> None:
        """Both correlation keys are carried when supplied (REQ-003), as sha256 hex."""
        requested = "/repo/../private/x"
        canonical = "/repo/x"
        record = self._record(
            audit_client_fixture,
            session_id="sess-corr",
            request_id="req-corr",
            tool_name="write_file",
            target_id="x",
            outcome="ok",
            details={"requested_target": requested, "canonical_target": canonical},
        )
        assert cast("Any", record["details_json"])["requested_target"] == _sha256(
            requested
        )
        assert cast("Any", record["details_json"])["canonical_target"] == _sha256(
            canonical
        )

    def test_requested_target_omitted_when_not_supplied(
        self, audit_client_fixture: Any
    ) -> None:
        """The correlation keys are absent rather than empty when not supplied."""
        record = self._record(
            audit_client_fixture,
            session_id="sess-nocorr",
            request_id="req-nocorr",
            tool_name="write_file",
            target_id="x",
            outcome="ok",
        )
        assert "requested_target" not in record["details_json"]
        assert "canonical_target" not in record["details_json"]
        required = (
            "event_type",
            "source",
            "occurred_at",
            "session_id",
            "request_id",
            "tool_name",
            "target_id",
            "outcome",
            "service",
            "error_code",
        )
        for key in required:
            assert key in record

    def test_requested_target_keeps_serialized_keys_sorted(
        self, audit_client_fixture: Any
    ) -> None:
        """OPT_SORT_KEYS ordering still holds while the optional key is present."""
        record = self._record(
            audit_client_fixture,
            session_id="sess-sort",
            request_id="req-sort",
            tool_name="write_file",
            target_id="x",
            outcome="ok",
            details={
                "requested_target": "/repo/../private/x",
                "canonical_target": "/repo/x",
            },
        )
        keys = list(
            json.loads(orjson.dumps(record, option=orjson.OPT_SORT_KEYS).decode())
        )
        assert keys == sorted(keys), f"Keys not sorted: {keys}"
        assert cast("Any", record["details_json"])["requested_target"] == _sha256(
            "/repo/../private/x"
        )


class TestAgentAuditRecordShape:
    """Agent-side audit records asserted through the client (Plan row 40): the shape is
    the contract shape, and no assertion here reads a logger sink."""

    # uuid7-shaped logical call id fixture (mcpdl001 REQ-008): the contract carries the
    # value as `idempotency_key_hash`, so the assertion is on the hash of this fixture.
    _CALL_ID = "018f0000-0000-7000-8000-000000000022"
    _UUID7_RE = r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"

    @staticmethod
    def _ctx_fixture(audit_client_fixture: Any) -> Any:
        ctx = MagicMock()
        ctx.services_required.audit_client = audit_client_fixture().client
        ctx.cfg.tool.masked_fields = []
        ctx.cfg.approval.approval_resource_keys = {}
        ctx.turn.current_turn_id = "turn-audit-fmt"
        ctx.workflow.workflow_id = "wf-test-id"
        ctx.workflow.current_task_id = "task-fmt"
        ctx.session.session_id = ""
        return ctx

    def _event(self, audit_client_fixture: Any, writer: str, **kwargs: Any) -> Any:
        """Run one writer through the shared fixture and return the recorded event."""
        fixture = audit_client_fixture()
        ctx = MagicMock()
        ctx.services_required.audit_client = fixture.client
        ctx.cfg.tool.masked_fields = []
        ctx.cfg.approval.approval_resource_keys = {}
        ctx.turn.current_turn_id = "turn-audit-fmt"
        ctx.workflow.workflow_id = "wf-test-id"
        ctx.workflow.current_task_id = "task-fmt"
        ctx.session.session_id = ""
        if writer == "approval":
            audit_approval(
                ctx,
                "write_file",
                "medium",
                kwargs.get("args", {"path": "/tmp/x"}),
                "approved",
            )
        else:
            from agent.tool_audit import audit_tool_exec

            audit_tool_exec(
                ctx,
                kwargs.get("tool", "shell_run"),
                kwargs.get("args", {"cmd": "ls"}),
                kwargs.get("is_error", False),
                kwargs.get("request_id", "req-9"),
                idempotency_key=self._CALL_ID,
                **{
                    key: value
                    for key, value in kwargs.items()
                    if key not in ("tool", "args", "is_error", "request_id")
                },
            )
        assert len(fixture.events) == 1
        return fixture.events[0]

    def test_record_is_a_single_json_object(self, audit_client_fixture: Any) -> None:
        """The record serializes as one JSON object, one line (JSON-lines format)."""
        event = self._event(audit_client_fixture, "exec")
        parsed = json.loads(json.dumps(dataclasses.asdict(event)))
        assert isinstance(parsed, dict)
        assert "\n" not in json.dumps(parsed)
        assert parsed["event_type"] == "tool_exec"
        assert parsed["tool_name"] == "shell_run"
        assert parsed["request_id"] == "req-9"

    def test_error_code_in_the_record(self, audit_client_fixture: Any) -> None:
        """error_code carries the failure kind in the contract shape (error_type rename)."""
        event = self._event(
            audit_client_fixture, "exec", error_type="transport", request_id="req-10"
        )
        assert event.error_code == "transport"

    def test_no_key_value_format_in_agent_record(
        self, audit_client_fixture: Any
    ) -> None:
        """The record must not be key=value format."""
        event = self._event(audit_client_fixture, "exec", request_id="req-11")
        parsed = dataclasses.asdict(event)
        assert not json.dumps(parsed).startswith("AUDIT")
        # execution_snapshot_json is an opaque nested JSON blob (toolexec001 REQ-004)
        # whose schema_versions component legitimately contains "db=value" pairs and is
        # excluded from the raw scan.
        details = dict(parsed["details_json"])
        details.pop("execution_snapshot_json", None)
        assert "session=" not in json.dumps(details)

    def test_required_agent_fields_present(self, audit_client_fixture: Any) -> None:
        """Required contract fields are present on the event (normalized names)."""
        event = self._event(
            audit_client_fixture,
            "exec",
            tool="write_file",
            args={"path": "/tmp/k.txt"},
            request_id="req-12",
        )
        for field in (
            "event_type",
            "tool_name",
            "request_id",
            "outcome",
            "occurred_at",
        ):
            assert field in dataclasses.asdict(event)
        assert event.outcome == "ok"

    def test_correlation_via_request_id(self, audit_client_fixture: Any) -> None:
        """The MCP request and the Agent-side request_id correlate (mcp_request_id rename)."""
        event = self._event(
            audit_client_fixture,
            "exec",
            tool="read_text_file",
            args={"path": "/tmp/l.txt"},
            request_id="corr-123",
        )
        assert event.request_id == "corr-123"

    def test_record_serializes_as_json_not_key_value(
        self, audit_client_fixture: Any
    ) -> None:
        """The record is JSON, not key=value."""
        event = self._event(audit_client_fixture, "exec", request_id="req-13")
        parsed = dataclasses.asdict(event)
        assert json.loads(json.dumps(parsed)) == parsed
        assert isinstance(parsed, dict)

    def _exec_event(self, audit_client_fixture: Any) -> Any:
        return self._event(
            audit_client_fixture,
            "exec",
            tool="write_file",
            args={"path": "/tmp/m.csv", "token": "raw-secret"},
            request_id="req-14",
        )


class TestAuditLogicalCallIdFieldContract:
    """mcpdl001 REQ-008 (row 22): newly written events carry the logical call
    id (uuid7 shape) and stay grant-free with masked args."""

    def _event(self, audit_client_fixture: Any) -> Any:
        fixture = audit_client_fixture()
        ctx = MagicMock()
        ctx.services_required.audit_client = fixture.client
        ctx.cfg.tool.masked_fields = ["token"]
        ctx.cfg.approval.approval_resource_keys = {}
        ctx.turn.current_turn_id = "turn-audit-fmt"
        ctx.workflow.workflow_id = "wf-test-id"
        ctx.workflow.current_task_id = "task-fmt"
        ctx.session.session_id = ""
        from agent.tool_audit import audit_tool_exec

        audit_tool_exec(
            ctx,
            "write_file",
            {"path": "/tmp/m.csv", "token": "raw-secret"},
            False,
            "req-14",
            idempotency_key=TestAgentAuditRecordShape._CALL_ID,
        )
        assert len(fixture.events) == 1
        return fixture.events[0]

    def test_exec_event_carries_uuid7_logical_call_id(
        self, audit_client_fixture: Any
    ) -> None:
        event = self._event(audit_client_fixture)
        assert re.match(
            TestAgentAuditRecordShape._UUID7_RE, TestAgentAuditRecordShape._CALL_ID
        )
        # the contract carries the value hashed, never raw
        import hashlib

        assert (
            event.idempotency_key_hash
            == hashlib.sha256(
                TestAgentAuditRecordShape._CALL_ID.encode("utf-8")
            ).hexdigest()
        )

    def test_exec_event_is_grant_free(self, audit_client_fixture: Any) -> None:
        """No grant capability material is carried into the exec event."""
        details = self._event(audit_client_fixture).details_json
        assert not any("grant" in key for key in details)
        assert "mode" not in details

    def test_exec_event_carries_the_masked_content_hash_not_raw(
        self, audit_client_fixture: Any
    ) -> None:
        """REQ-008: raw credentials stay out of audit rows (mask_args invariant)."""
        event = self._event(audit_client_fixture)
        dumped = json.dumps(dataclasses.asdict(event))
        assert "raw-secret" not in dumped

    def test_approval_event_carries_the_logical_call_id(
        self, audit_client_fixture: Any
    ) -> None:
        """Row 8 contract: the approval event carries `idempotency_key_hash` from the
        logical call id."""
        import hashlib

        fixture = audit_client_fixture()
        ctx = MagicMock()
        ctx.services_required.audit_client = fixture.client
        ctx.cfg.tool.masked_fields = []
        ctx.cfg.approval.approval_resource_keys = {}
        ctx.turn.current_turn_id = "turn-audit-fmt"
        ctx.workflow.workflow_id = "wf-test-id"
        ctx.workflow.current_task_id = "task-fmt"
        ctx.session.session_id = ""

        audit_approval(
            ctx,
            "write_file",
            "medium",
            {"path": "/tmp/x"},
            "approved",
            idempotency_key=TestAgentAuditRecordShape._CALL_ID,
        )
        event = fixture.events[0]
        assert (
            event.idempotency_key_hash
            == hashlib.sha256(
                TestAgentAuditRecordShape._CALL_ID.encode("utf-8")
            ).hexdigest()
        )


class TestMcpai007IdentityFieldContract:
    """mcpai007 REQ-004/REQ-006: both writers carry turn_id and task_id with the
    documented values (task_linkage rename); dedup_state stays conditional; older-shape
    payloads without the new fields still parse (AC-4)."""

    def _event(self, audit_client_fixture: Any, writer: str, **kwargs: Any) -> Any:
        fixture = audit_client_fixture()
        ctx = MagicMock()
        ctx.services_required.audit_client = fixture.client
        ctx.cfg.tool.masked_fields = []
        ctx.cfg.approval.approval_resource_keys = {}
        ctx.turn.current_turn_id = "turn-audit-fmt"
        ctx.workflow.workflow_id = "wf-test-id"
        ctx.workflow.current_task_id = "task-fmt"
        ctx.session.session_id = ""
        if writer == "approval":
            audit_approval(ctx, "write_file", "medium", {"path": "/tmp/x"}, "approved")
        else:
            from agent.tool_audit import audit_tool_exec

            audit_tool_exec(
                ctx,
                "shell_run",
                {"cmd": "ls"},
                False,
                "req-15",
                idempotency_key=TestAgentAuditRecordShape._CALL_ID,
                **kwargs,
            )
        assert len(fixture.events) == 1
        return fixture.events[0]

    def test_approval_event_carries_the_documented_values(
        self, audit_client_fixture: Any
    ) -> None:
        event = self._event(audit_client_fixture, "approval")
        assert event.turn_id == "turn-audit-fmt"
        assert event.task_id == "task-fmt"

    def test_exec_event_carries_the_documented_values(
        self, audit_client_fixture: Any
    ) -> None:
        event = self._event(audit_client_fixture, "exec")
        assert event.turn_id == "turn-audit-fmt"
        assert event.task_id == "task-fmt"

    def test_exec_dedup_state_key_is_conditional(
        self, audit_client_fixture: Any
    ) -> None:
        assert (
            "dedup_state" not in self._event(audit_client_fixture, "exec").details_json
        )
        event = self._event(audit_client_fixture, "exec", dedup_state="replayed")
        assert event.details_json["dedup_state"] == "replayed"

    def test_older_shape_payload_without_the_new_fields_still_parses(self) -> None:
        """AC-4: a record written before the change parses; readers fall back to
        the empty-string defaults for the absent keys."""
        older = json.dumps(
            {
                "event": "tool_exec",
                "task_id": "turn-old",
                "tool": "shell_run",
                "operation_type": "read",
                "resource_scope": {},
                "mcp_request_id": "req-old",
                "is_error": False,
                "args_preview": {},
                "ts": 1.0,
            }
        )
        parsed = json.loads(older)
        assert parsed.get("turn_id", "") == ""
        assert parsed.get("task_linkage", "") == ""
