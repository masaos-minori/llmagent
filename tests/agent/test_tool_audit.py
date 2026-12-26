"""tests/agent/test_tool_audit.py
Unit tests for agent/tool_audit.py: the Agent-side writers of the contract shape.

Every assertion is made against the event the shared audit-client fixture recorded
(Plan row 1); no unit test builds its own fake sink. The failure state is asserted at
each site (Plan row 41): the mandatory path refuses with the typed unavailable error,
and the one approved exception (owner decision of 2026-12-04, option C) is the READ
`tool_exec` path, whose failure is counted and reported instead of denied.

The exec writer's `outcome` is asserted as the value the shared derivation rule produces from the
reported code rather than from the response flag (REQ-011, plan shellmcp002 row 15). The cases that
carry that citation are marked `contract`; the module records observed behavior for the rest, so the
module kind stays `characterization`.
"""

from __future__ import annotations

import ast
import asyncio
import dataclasses
import hashlib
import json
import logging
from pathlib import Path
from typing import Any, cast
from unittest.mock import MagicMock

import pytest
from agent.config_builders import build_agent_config
from agent.config_dataclasses import AgentConfig
from agent.tool_audit import (
    AUDIT_ARGS_PREVIEW_MAX_CHARS,
    audit_failure_count,
    audit_tool_exec,
    build_event,
    write_round_exec,
)
from agent.tool_audit import (
    audit_approval as audit_approval_async,
)
from agent.tool_enums import ApprovalDecisionType, RiskLevel
from agent.tool_preparation import _canonical_args_hash
from agent.tool_result_audit import record_tool_exec
from agent.tool_result_formatter import mask_args
from audit_store.client import AuditUnavailableError
from audit_store.events import AuditEvent
from shared.json_utils import dumps as _json_dumps
from shared.transport_dto import ToolCallResult
from shared.write_outcome import APPLIED_AUDIT_FAILED

from tests.agent._config_test_defaults import (
    ALL_TOOL_NAMES,
    PERMISSIVE_ALLOWED_ROOT,
    PERMISSIVE_SQLITE_VEC_SO,
    SHIPPED_DB_PATH_KEYS,
)
from tests.agent._producer_registry import make_producer_registry


def audit_approval(*args: Any, **kwargs: Any) -> None:
    """Drive the async writer from a synchronous test body."""
    asyncio.run(audit_approval_async(*args, **kwargs))


pytestmark = pytest.mark.characterization

_CALL_ID = "018f0000-0000-7000-8000-000000000005"  # logical call id fixture (REQ-008)


def _make_cfg(**overrides: Any) -> AgentConfig:
    """Build a minimal AgentConfig with test-safe defaults."""
    base = build_agent_config(
        {
            "allowed_tools": ALL_TOOL_NAMES,
            "context_protected_tokens": 8000,
            "llm_retry_base_delay": 1.0,
            "masked_fields": [],
            "plan_blocked_tools": [],
            "llm_temperature": 0.2,
            "llm_max_tokens": 1024,
            "tool_dedup_max_repeats": 3,
            "tool_cycle_detect_window": 2,
            "tool_error_max_consecutive": 3,
            # memory_embed_enabled now defaults to True; memory_embed_url must be non-empty
            # to satisfy MemoryConfig.__post_init__'s cross-field validation.
            "memory_embed_url": "http://127.0.0.1:9999",
            # build_agent_config() resolves the typed DB configuration from the mapping, so the fixture supplies the mirrored path keys.
            **SHIPPED_DB_PATH_KEYS,
            "mcp_servers": {
                "dummy": {
                    "transport": "http",
                    "url": "http://127.0.0.1:9999",
                    "auth_token": "test-token",
                }
            },
            "allowed_root": PERMISSIVE_ALLOWED_ROOT,
            "sqlite_vec_so": PERMISSIVE_SQLITE_VEC_SO,
            **overrides,
        }
    )
    return base


def _make_ctx(
    audit_client_fixture: Any,
    cfg: AgentConfig | None = None,
    *,
    with_registry: bool = False,
) -> tuple[MagicMock, Any]:
    """Build a minimal AgentContext mock wired to the shared client fixture.

    The client is the fixture's client, so the append path and the validation the client
    performs are the ones under test. The context itself stays a mock because the writers
    read only the service slot and the turn/workflow state.
    """
    fixture = audit_client_fixture()
    ctx = MagicMock()
    ctx.cfg = cfg or _make_cfg()
    ctx.turn.current_turn_id = "test-turn-id"
    ctx.workflow.workflow_id = "wf-test-id"
    ctx.workflow.current_task_id = "test-task-id"
    ctx.session.session_id = None
    ctx.services_required.audit_client = fixture.client
    # Registry None: classify_operation_type fails closed to UNKNOWN for
    # unregistered tools (REQ-007 authority inversion: declarations only).
    ctx.services_required.runtime_tools = (
        make_producer_registry() if with_registry else None
    )
    return ctx, fixture


def _appended(fixture: Any) -> AuditEvent:
    """The one event the client recorded, asserted to have been appended (Plan row 41)."""
    assert len(fixture.events) == 1
    return cast("AuditEvent", fixture.events[0])


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _scope(event: AuditEvent) -> dict[str, str]:
    """`resource_scope` as a mapping: the contract carries it as canonical JSON string."""
    return cast("dict[str, str]", json.loads(event.details_json["resource_scope"]))


class TestAuditApprovalInv11:
    """INV-11: every tool-level approval decision is a tool_approval event that carries
    the workflow_id, the turn field, and the task field (the workflow task)."""

    def _event(
        self, audit_client_fixture: Any, decision: ApprovalDecisionType | str
    ) -> AuditEvent:
        ctx, fixture = _make_ctx(audit_client_fixture)
        ctx.turn.current_turn_id = "turn-xyz"
        audit_approval(
            ctx, "write_file", RiskLevel.MEDIUM, {"path": "/tmp/x.txt"}, decision
        )
        return _appended(fixture)

    def test_approved_decision_is_recorded_with_workflow_context(
        self, audit_client_fixture: Any
    ) -> None:
        event = self._event(audit_client_fixture, ApprovalDecisionType.APPROVED)
        assert event.event_type == "tool_approval"
        assert event.outcome == "allowed"
        assert event.details_json["decision"] == "approved"
        assert event.workflow_id == "wf-test-id"
        # mcpai007 REQ-004/REQ-007: turn_id is the turn, task_id is the workflow task.
        assert event.turn_id == "turn-xyz"
        assert event.task_id == "test-task-id"

    def test_denied_decision_is_recorded_with_workflow_context(
        self, audit_client_fixture: Any
    ) -> None:
        event = self._event(audit_client_fixture, ApprovalDecisionType.DENIED)
        assert event.event_type == "tool_approval"
        assert event.outcome == "rejected"
        assert event.details_json["decision"] == "denied"
        assert event.workflow_id == "wf-test-id"
        assert event.turn_id == "turn-xyz"

    @pytest.mark.parametrize(
        "decision",
        ["denied_gitops_push_blocked", "denied_dry_run_error", "denied_preview_failed"],
    )
    def test_free_text_denial_reasons_map_to_the_closed_vocabulary(
        self, audit_client_fixture: Any, decision: str
    ) -> None:
        """The reason text stays in the `decision` detail key; `outcome` carries the
        vocabulary member instead of an unmapped string (owner decision of 2026-12-04)."""
        event = self._event(audit_client_fixture, decision)
        assert event.outcome == "rejected"
        assert event.details_json["decision"] == decision

    def test_dry_run_maps_to_allowed(self, audit_client_fixture: Any) -> None:
        """The gate allowed the call and did not run it; `outcome` cannot be empty."""
        event = self._event(audit_client_fixture, ApprovalDecisionType.DRY_RUN)
        assert event.outcome == "allowed"

    def test_approval_refuses_when_the_client_is_unavailable(
        self, audit_client_fixture: Any
    ) -> None:
        """REQ-002/AC-2: the unavailable state is raised, never a silent write."""
        ctx, fixture = _make_ctx(audit_client_fixture)
        fixture.writer.set_unavailable(False)
        with pytest.raises(AuditUnavailableError):
            audit_approval(
                ctx, "write_file", RiskLevel.MEDIUM, {"path": "/tmp/x.txt"}, "approved"
            )
        assert not fixture.events

    def test_approval_carries_the_logical_call_id(
        self, audit_client_fixture: Any
    ) -> None:
        """REQ-008: the record carries the logical call id as `idempotency_key_hash`."""
        ctx, fixture = _make_ctx(audit_client_fixture)
        audit_approval(
            ctx,
            "write_file",
            RiskLevel.MEDIUM,
            {"path": "/tmp/x.txt"},
            "approved",
            idempotency_key=_CALL_ID,
        )
        event = _appended(fixture)
        assert event.idempotency_key_hash == _sha(_CALL_ID)
        assert event.details_json["preview_source"] == ""
        assert event.details_json["fallback_reason"] == ""


class TestAuditToolExec:
    def test_appends_the_contract_fields(self, audit_client_fixture: Any) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        ctx.turn.current_turn_id = "turn-abc"
        audit_tool_exec(ctx, "read_text_file", {"path": "/tmp/f"}, False, "req-123")
        event = _appended(fixture)
        assert event.event_type == "tool_exec"
        assert event.outcome == "ok"
        assert event.request_id == "req-123"
        assert event.details_json["operation_type"] == "read"
        # REQ-009: a path-like value enters as sha256 hex through carry_value.
        assert _scope(event) == {"path": _sha("/tmp/f")}
        assert event.turn_id == "turn-abc"
        assert event.task_id == "test-task-id"

    @pytest.mark.contract
    def test_post_spawn_code_decides_the_outcome_without_the_flag(
        self, audit_client_fixture: Any
    ) -> None:
        """REQ-011, AC-3: the handler returned normally, so the flag alone recorded `ok`; the rule
        reads the post-spawn code, so the record is `error`."""
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(ctx, "read_text_file", {}, False, "req-123", "nonzero_exit")
        event = _appended(fixture)
        assert event.error_code == "nonzero_exit"
        assert event.outcome == "error"

    @pytest.mark.contract
    def test_completed_call_records_ok_from_a_code_that_names_no_stage(
        self, audit_client_fixture: Any
    ) -> None:
        """REQ-011, AC-3: the `tool` fallback names no failure stage, so the rule's completed branch
        gives `ok` for a call that reports a code rather than reporting nothing."""
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(ctx, "read_text_file", {}, False, "req-123", "tool")
        event = _appended(fixture)
        assert event.error_code == "tool"
        assert event.outcome == "ok"

    def test_read_path_counts_and_reports_the_failure(
        self, audit_client_fixture: Any, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Option C: a READ tool is not audit-required, so the failure is counted and
        reported instead of a silent skip (Plan row 41)."""
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        fixture.writer.set_unavailable(False)
        before = audit_failure_count()
        with caplog.at_level(logging.WARNING, logger="agent.tool_audit"):
            audit_tool_exec(ctx, "read_text_file", {}, False, "req-123")
        assert not fixture.events
        assert audit_failure_count() == before + 1
        assert "audit failure counted" in caplog.text

    def test_no_identity_counts_and_reports_for_a_read_tool(
        self, audit_client_fixture: Any, caplog: pytest.LogCaptureFixture
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        before = audit_failure_count()
        with caplog.at_level(logging.WARNING, logger="agent.tool_audit"):
            audit_tool_exec(ctx, "read_text_file", {}, False, "", source="")
        assert not fixture.events
        assert audit_failure_count() == before + 1
        assert "no mcp_request_id or source" in caplog.text

    def test_no_identity_refuses_for_a_side_effecting_tool(
        self, audit_client_fixture: Any
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        with pytest.raises(AuditUnavailableError, match="no mcp_request_id or source"):
            audit_tool_exec(
                ctx,
                "write_file",
                {"path": "/tmp/x"},
                False,
                "",
                source="",
                idempotency_key=_CALL_ID,
            )
        assert not fixture.events

    def test_source_override_reaches_the_event(self, audit_client_fixture: Any) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(ctx, "read_text_file", {}, False, "", source="cache")
        event = _appended(fixture)
        assert event.source == "cache"
        assert event.tool_name == "read_text_file"

    def test_source_default_agent(self, audit_client_fixture: Any) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(ctx, "read_text_file", {"path": "/tmp/f"}, False, "req-123")
        assert _appended(fixture).source == "agent"

    def test_resource_scope_from_declared_path_key(
        self, audit_client_fixture: Any
    ) -> None:
        """REQ-004/REQ-008: scope keys come from the declared mapping only."""
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(
            ctx,
            "write_file",
            {"path": "/tmp/x"},
            False,
            "req-1",
            idempotency_key=_CALL_ID,
        )
        assert _scope(_appended(fixture)) == {"path": _sha("/tmp/x")}

    def test_declared_path_list_joined_then_carried_as_hex(
        self, audit_client_fixture: Any
    ) -> None:
        """Declared path-kind list values keep the ';'-joined recording, carried as hex."""
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(
            ctx,
            "read_multiple_files",
            {"paths": ["/tmp/a", "", "/tmp/b"]},
            False,
            "req-1",
        )
        assert _scope(_appended(fixture)) == {"paths": _sha("/tmp/a;/tmp/b")}

    def test_non_escalating_key_not_in_audit_scope(
        self, audit_client_fixture: Any
    ) -> None:
        """T-04/T-06: `non_escalating` and undeclared args are never recorded."""
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(
            ctx,
            "github_create_pull_request",
            {"owner": "org", "repo": "r", "base": "main"},
            False,
            "req-1",
            idempotency_key=_CALL_ID,
        )
        assert _scope(_appended(fixture)) == {"repo": "r"}

    def test_unknown_tool_yields_empty_scope(self, audit_client_fixture: Any) -> None:
        """No registry means no scope: the config-map fallback is removed."""
        ctx, fixture = _make_ctx(audit_client_fixture)  # runtime_tools None
        audit_tool_exec(
            ctx,
            "mystery_tool",
            {"path": "/tmp/x"},
            False,
            "req-1",
            idempotency_key=_CALL_ID,
        )
        assert _scope(_appended(fixture)) == {}


def _event_from_writer(
    audit_client_fixture: Any,
    writer: str,
    args: dict[str, Any],
    masked_fields: list[str],
    *,
    with_registry: bool = False,
) -> AuditEvent:
    """Run one writer with custom masked_fields and return the appended event."""
    ctx, fixture = _make_ctx(audit_client_fixture, with_registry=with_registry)
    ctx.cfg.tool.masked_fields = masked_fields
    if writer == "approval":
        audit_approval(ctx, "write_file", RiskLevel.MEDIUM, args, "approved")
    else:
        audit_tool_exec(
            ctx, "write_file", args, False, "req-scrub-1", idempotency_key=_CALL_ID
        )
    return _appended(fixture)


def _args_of_serialized_length(length: int) -> dict[str, Any]:
    """Build args whose serialized form is exactly ``length`` characters."""
    base = len(_json_dumps({"k": ""}))
    return {"k": "x" * (length - base)}


def _details_json_size(event: AuditEvent) -> int:
    return len(_json_dumps(event.details_json))


@pytest.mark.parametrize("writer", ["approval", "exec"])
class TestArgsPreviewFields:
    """REQ-009: the record carries original length, content hash, and the truncation
    flag; the preview content itself does not travel (Plan row 41)."""

    def test_oversized_value_sets_the_truncation_flag(
        self, audit_client_fixture: Any, writer: str
    ) -> None:
        args = {"k": "x" * 5000}
        details = _event_from_writer(
            audit_client_fixture, writer, args, []
        ).details_json
        serialized = _json_dumps(args)
        assert len(serialized) > AUDIT_ARGS_PREVIEW_MAX_CHARS
        assert details["args_preview_length"] == str(len(serialized))
        assert details["args_preview_hash"] == _sha(serialized)
        assert details["args_preview_truncated"] == "true"
        # the preview content does not travel, so the record stays far below the cap.
        assert (
            _details_json_size(
                _event_from_writer(audit_client_fixture, writer, args, [])
            )
            < 1500
        )

    def test_exactly_at_cap_is_not_flagged(
        self, audit_client_fixture: Any, writer: str
    ) -> None:
        args = _args_of_serialized_length(AUDIT_ARGS_PREVIEW_MAX_CHARS)
        details = _event_from_writer(
            audit_client_fixture, writer, args, []
        ).details_json
        assert details["args_preview_truncated"] == "false"
        assert details["args_preview_length"] == str(AUDIT_ARGS_PREVIEW_MAX_CHARS)

    def test_one_over_cap_sets_the_flag(
        self, audit_client_fixture: Any, writer: str
    ) -> None:
        args = _args_of_serialized_length(AUDIT_ARGS_PREVIEW_MAX_CHARS + 1)
        details = _event_from_writer(
            audit_client_fixture, writer, args, []
        ).details_json
        assert details["args_preview_truncated"] == "true"

    def test_hash_covers_the_masked_content(
        self, audit_client_fixture: Any, writer: str
    ) -> None:
        args = {"secret": "RAW-SECRET-VALUE", "z": "x" * 5000}
        event = _event_from_writer(audit_client_fixture, writer, args, ["secret"])
        serialized = _json_dumps(mask_args(args, ["secret"]))
        assert "***" in serialized
        details = event.details_json
        assert details["args_preview_hash"] == _sha(serialized)
        assert details["args_preview_truncated"] == "true"
        # the raw value never enters the event.
        assert "RAW-SECRET-VALUE" not in json.dumps(dataclasses.asdict(event))


class TestWriteRoundExec:
    def test_appends_the_new_fields_when_provided(
        self, audit_client_fixture: Any
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture)
        write_round_exec(
            ctx,
            round_id="r-1",
            tool_count=2,
            mode="serial",
            has_side_effect=True,
            trigger_tool="write_file",
            elapsed_ms=50.0,
            affected_tools=["write_file", "read_text_file"],
            serial_reason="side_effect",
            estimated_parallel_ms=20.0,
        )
        event = _appended(fixture)
        assert event.event_type == "round_exec"
        details = event.details_json
        assert details["affected_tools"] == '["write_file","read_text_file"]'
        assert details["serial_reason"] == "side_effect"
        assert details["estimated_parallel_ms"] == "20.0"

    def test_defaults_to_empty_when_omitted(self, audit_client_fixture: Any) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture)
        write_round_exec(
            ctx,
            round_id="r-2",
            tool_count=1,
            mode="parallel",
            has_side_effect=False,
            trigger_tool=None,
            elapsed_ms=10.0,
        )
        details = _appended(fixture).details_json
        assert details["affected_tools"] == "[]"
        assert details["serial_reason"] == ""
        assert details["estimated_parallel_ms"] == ""


class TestAuditToolExecSnapshotDedup:
    """toolexec001 row 05: execution_snapshot_json + dedup_state in the tool_exec record."""

    def test_snapshot_key_present_and_parseable(
        self, audit_client_fixture: Any
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(ctx, "read_text_file", {"path": "/tmp/f"}, False, "req-123")
        snapshot = json.loads(
            _appended(fixture).details_json["execution_snapshot_json"]
        )
        assert isinstance(snapshot, dict)
        assert {"deployed_rev", "git_sha", "config_hash", "schema_versions"} <= set(
            snapshot
        )

    def test_dedup_state_omitted_when_empty(self, audit_client_fixture: Any) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(ctx, "read_text_file", {}, False, "req-123")
        assert "dedup_state" not in _appended(fixture).details_json

    def test_dedup_state_carried_when_provided(self, audit_client_fixture: Any) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(
            ctx,
            "read_text_file",
            {},
            False,
            "req-9",
            dedup_state="duplicate_hit",
        )
        assert _appended(fixture).details_json["dedup_state"] == "duplicate_hit"


class TestToolExecWriteOutcomeRecord:
    """filemcp003 REQ-007 / AC-2: the outcome is event data, verified end to end
    from ToolCallResult through the bridge to the appended event."""

    def test_bridge_carries_the_outcome_to_the_event(
        self, audit_client_fixture: Any
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture)
        result = ToolCallResult(
            output="Deleted: a.txt",
            is_error=False,
            request_id="req-9",
            server_key="",
            write_outcome=APPLIED_AUDIT_FAILED,
        )
        record_tool_exec(ctx, "delete_file", {"path": "/a"}, result, _CALL_ID)

        event = _appended(fixture)
        assert event.write_outcome == APPLIED_AUDIT_FAILED
        # Recorded as data, not as an error event (REQ-007).
        assert event.outcome == "ok"

    def test_record_without_an_outcome_keeps_the_empty_default(
        self, audit_client_fixture: Any
    ) -> None:
        """AC-4: outcome-less records keep current behavior."""
        ctx, fixture = _make_ctx(audit_client_fixture)
        result = ToolCallResult(
            output="Deleted: a.txt",
            is_error=False,
            request_id="req-9",
            server_key="",
        )
        record_tool_exec(ctx, "delete_file", {"path": "/a"}, result, _CALL_ID)
        assert _appended(fixture).write_outcome == ""

    def test_event_carries_the_contract_field_set(
        self, audit_client_fixture: Any
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(ctx, "read_text_file", {"path": "/tmp/f"}, False, "req-123")
        event = _appended(fixture)
        assert event.event_type == "tool_exec"
        # REQ-003: the normalized names replace the legacy record keys.
        assert event.request_id == "req-123"
        assert event.error_code == ""
        details = event.details_json
        assert {"operation_type", "resource_scope", "execution_snapshot_json"} <= set(
            details
        )
        assert {
            "args_preview_length",
            "args_preview_hash",
            "args_preview_truncated",
        } <= set(details)

    def test_caller_supplied_task_linkage_wins_over_context(
        self, audit_client_fixture: Any
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(
            ctx, "read_text_file", {}, False, "req-123", task_linkage="caller-task"
        )
        assert _appended(fixture).task_id == "caller-task"

    def test_identity_fields_are_stamped_by_the_client(
        self, audit_client_fixture: Any
    ) -> None:
        """AC-9: the consumer supplies no identity fields; the client stamps them."""
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(ctx, "read_text_file", {}, False, "req-123")
        event = _appended(fixture)
        assert event.service == "agent"
        assert event.service_instance_id == "instance-a"
        assert event.stream_id == "instance-a"
        assert event.actor_type == "service"
        assert event.actor_id_hash == _sha("allow-listed-caller")


@pytest.mark.parametrize("writer", ["approval", "exec"])
class TestAuditPreviewScrub:
    """Persisted values carry content-scrubbed forms (maskargs001 REQ-003): the raw
    value never enters the event, and the hash covers the scrubbed content."""

    def test_writers_scrub_free_form_secret(
        self, audit_client_fixture: Any, writer: str
    ) -> None:
        args = {"command": "curl -H 'Authorization: Bearer abc1234567890' https://x"}
        event = _event_from_writer(audit_client_fixture, writer, args, [])
        dumped = json.dumps(dataclasses.asdict(event))
        assert "abc1234567890" not in dumped
        assert event.event_type == (
            "tool_approval" if writer == "approval" else "tool_exec"
        )
        # the URL-shaped value is carried as sha256 hex, never as the raw URL
        assert event.details_json["args_preview_hash"] == _sha(
            _json_dumps(mask_args(args, []))
        )

    def test_scrubbed_secret_is_not_recovered_by_the_hash(
        self, audit_client_fixture: Any, writer: str
    ) -> None:
        # sort_keys=True in _json_dumps: the filler key sorts after "note" so the
        # secret sits inside the first AUDIT_ARGS_PREVIEW_MAX_CHARS of the content.
        args = {"note": "token=abc12345678", "zfiller": "x" * 2000}
        event = _event_from_writer(audit_client_fixture, writer, args, [])
        details = event.details_json
        assert details["args_preview_truncated"] == "true"
        dumped = json.dumps(dataclasses.asdict(event))
        assert "abc12345678" not in dumped

    def test_masked_fields_still_star(
        self, audit_client_fixture: Any, writer: str
    ) -> None:
        args = {"content": "anything", "path": "/tmp/f"}
        event = _event_from_writer(
            audit_client_fixture, writer, args, ["content"], with_registry=True
        )
        # `content` is not an allow-listed detail key for these event types: the
        # scrubbed form only ever reaches the event through the preview hash.
        details = event.details_json
        assert details["args_preview_hash"] == _sha(
            _json_dumps(mask_args(args, ["content"]))
        )
        assert json.loads(details["resource_scope"]) == {"path": _sha("/tmp/f")}
        assert "anything" not in json.dumps(dataclasses.asdict(event))


_SKIP_WRITERS: list[tuple[str, str, str]] = [
    # (branch key, public writer name, tool name used in the call)
    ("approval", "audit_approval", "read_text_file"),
    ("exec", "audit_tool_exec", "read_text_file"),
]


def _call_audit_writer(branch: str, ctx: MagicMock) -> None:
    """Call one of the two workflow-id-precondition writers on ctx."""
    if branch == "approval":
        audit_approval(
            ctx, "read_text_file", RiskLevel.MEDIUM, {"path": "/tmp/skip"}, "approved"
        )
    else:
        # non-empty mcp_request_id so the workflow-id check is reached
        audit_tool_exec(
            ctx, "read_text_file", {"path": "/tmp/skip"}, False, "req-skip-1"
        )


class TestWorkflowIdSkipWarn:
    """A missing workflow_id reports one warning naming the writer and the tool only
    (assertaudit001 REQ-001/REQ-003); the record is not appended."""

    @pytest.mark.parametrize("missing_id", [None, ""])
    @pytest.mark.parametrize("branch,writer_name,tool_name", _SKIP_WRITERS)
    def test_missing_workflow_id_reports_one_warning_without_appending(
        self,
        audit_client_fixture: Any,
        branch: str,
        writer_name: str,
        tool_name: str,
        missing_id: str | None,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        ctx.workflow.workflow_id = missing_id
        with caplog.at_level(logging.WARNING, logger="agent.tool_audit"):
            _call_audit_writer(branch, ctx)  # must not raise on the READ path
        assert not fixture.events
        warnings = [
            r
            for r in caplog.records
            if r.name == "agent.tool_audit" and r.levelno >= logging.WARNING
        ]
        assert len(warnings) == 1
        message = warnings[0].getMessage()
        assert "audit failure counted" in message
        assert writer_name in message
        assert tool_name in message
        assert "/tmp/skip" not in message  # report must not carry argument values

    @pytest.mark.parametrize("branch", ["approval", "exec"])
    def test_report_still_happens_when_the_client_is_unavailable(
        self,
        audit_client_fixture: Any,
        branch: str,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """Plan row 41: the client is never absent, so the workflow check is always
        reached and the failure is reported, never silent."""
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        fixture.writer.set_unavailable(False)
        ctx.workflow.workflow_id = None
        with caplog.at_level(logging.WARNING, logger="agent.tool_audit"):
            _call_audit_writer(branch, ctx)
        assert not fixture.events
        warnings = [
            r
            for r in caplog.records
            if r.name == "agent.tool_audit" and r.levelno >= logging.WARNING
        ]
        assert len(warnings) == 1

    @pytest.mark.parametrize("missing_id", [None, ""])
    def test_early_return_precedes_workflow_check(
        self,
        audit_client_fixture: Any,
        missing_id: str | None,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        ctx.workflow.workflow_id = missing_id
        before = audit_failure_count()
        with caplog.at_level(logging.WARNING, logger="agent.tool_audit"):
            audit_tool_exec(ctx, "read_text_file", {}, False, "", source="")
        assert not fixture.events
        # the identity early return precedes the workflow check: one warning, the counted one
        warnings = [
            r
            for r in caplog.records
            if r.name == "agent.tool_audit" and r.levelno >= logging.WARNING
        ]
        assert len(warnings) == 1
        assert "outside workflow context" not in warnings[0].getMessage()
        assert audit_failure_count() == before + 1

    def test_no_assert_statements_in_source(self) -> None:
        source_path = (
            Path(__file__).resolve().parents[2] / "scripts/agent/tool_audit.py"
        )
        tree = ast.parse(source_path.read_text(encoding="utf-8"))
        assert not any(isinstance(node, ast.Assert) for node in ast.walk(tree))


class TestDeniedResultAudit:
    """Denied results are audited despite empty identity (toolaudit001 REQ-001/REQ-002)."""

    @pytest.mark.contract
    def test_denied_result_is_audited(self, audit_client_fixture: Any) -> None:
        """REQ-011, AC-3: the outcome comes from the code, so a refusal decided before the tool's work
        records `rejected` while the response flag is the same flag a post-spawn failure would set."""
        ctx, fixture = _make_ctx(audit_client_fixture)
        audit_tool_exec(
            ctx, "write_file", {"path": "/tmp/x"}, True, "", "denied", source=""
        )
        event = _appended(fixture)
        assert event.event_type == "tool_exec"
        assert event.error_code == "denied"
        # `denied` is a member of PRE_SPAWN_REFUSAL_CODES, so the rule's first branch decides the
        # record here; the flag is read only when no code is reported.
        assert event.outcome == "rejected"
        assert event.request_id == ""
        assert event.source == "agent"

    @pytest.mark.parametrize("error_type", ["", "tool"])
    def test_empty_identity_non_denied_counts_and_reports(
        self,
        audit_client_fixture: Any,
        error_type: str,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        before = audit_failure_count()
        with caplog.at_level(logging.WARNING, logger="agent.tool_audit"):
            audit_tool_exec(ctx, "read_text_file", {}, False, "", error_type, source="")
        assert not fixture.events
        assert audit_failure_count() == before + 1
        assert caplog.text

    def test_denied_record_keeps_full_field_set(
        self, audit_client_fixture: Any
    ) -> None:
        ctx_denied, fixture_denied = _make_ctx(audit_client_fixture)
        audit_tool_exec(
            ctx_denied, "write_file", {"path": "/tmp/x"}, True, "", "denied", source=""
        )
        ctx_control, fixture_control = _make_ctx(audit_client_fixture)
        audit_tool_exec(
            ctx_control,
            "write_file",
            {"path": "/tmp/x"},
            True,
            "req-1",
            "",
            source="agent",
            idempotency_key=_CALL_ID,
        )
        denied = dataclasses.asdict(_appended(fixture_denied))
        control = dataclasses.asdict(_appended(fixture_control))
        assert set(denied) == set(control)
        # the field set is the contract field set, nothing emitter-local
        assert {"error_code", "outcome", "request_id", "details_json"} <= set(denied)
        assert "error_type" not in denied
        assert "task_linkage" not in denied


class TestMandatoryAuditForSideEffects:
    """mcpdl001 REQ-007/REQ-008 (AC-5): side-effecting calls fail closed when the
    record cannot be appended; read-only calls count and report instead (option C)."""

    def test_write_through_an_unavailable_client_raises(
        self, audit_client_fixture: Any
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        fixture.writer.set_unavailable(False)
        with pytest.raises(AuditUnavailableError, match="write_file"):
            audit_tool_exec(
                ctx,
                "write_file",
                {"path": "/tmp/x"},
                False,
                "req-1",
                source="mcp",
                idempotency_key=_CALL_ID,
            )
        assert not fixture.events

    def test_delete_through_an_unavailable_client_raises(
        self, audit_client_fixture: Any
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        fixture.writer.set_unavailable(False)
        with pytest.raises(AuditUnavailableError, match="delete_file"):
            audit_tool_exec(
                ctx,
                "delete_file",
                {"path": "/tmp/x"},
                False,
                "req-1",
                source="mcp",
                idempotency_key=_CALL_ID,
            )

    def test_read_only_through_an_unavailable_client_counts_and_reports(
        self,
        audit_client_fixture: Any,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        fixture.writer.set_unavailable(False)
        before = audit_failure_count()
        with caplog.at_level(logging.WARNING, logger="agent.tool_audit"):
            audit_tool_exec(
                ctx,
                "read_text_file",
                {"path": "/tmp/f"},
                False,
                "req-1",
                source="mcp",
                idempotency_key=_CALL_ID,
            )  # must not raise (option C)
        assert audit_failure_count() == before + 1
        assert not fixture.events

    def test_write_with_empty_logical_id_raises(
        self, audit_client_fixture: Any
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        with pytest.raises(AuditUnavailableError, match="logical call id"):
            audit_tool_exec(ctx, "write_file", {"path": "/tmp/x"}, False, "req-1")
        assert not fixture.events

    def test_read_only_with_empty_logical_id_still_appends(
        self, audit_client_fixture: Any
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(ctx, "read_text_file", {"path": "/tmp/f"}, False, "req-1")
        assert len(fixture.events) == 1

    def test_write_with_empty_identity_raises(self, audit_client_fixture: Any) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        with pytest.raises(AuditUnavailableError, match="no mcp_request_id or source"):
            audit_tool_exec(
                ctx,
                "write_file",
                {"path": "/tmp/x"},
                False,
                "",
                source="",
                idempotency_key=_CALL_ID,
            )

    def test_write_without_workflow_id_raises_without_reporting(
        self, audit_client_fixture: Any, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The mandatory path is a caller-visible refusal, not a counted report: the
        count must not record a failure the caller already sees."""
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        ctx.workflow.workflow_id = None
        before = audit_failure_count()
        with caplog.at_level(logging.WARNING, logger="agent.tool_audit"):
            with pytest.raises(AuditUnavailableError, match="outside workflow context"):
                audit_tool_exec(
                    ctx,
                    "write_file",
                    {"path": "/tmp/x"},
                    False,
                    "req-1",
                    idempotency_key=_CALL_ID,
                )
        assert not caplog.text  # no report line on the refused path
        assert audit_failure_count() == before
        assert not fixture.events

    def test_denied_path_stays_best_effort_and_allows_empty_logical_id(
        self, audit_client_fixture: Any
    ) -> None:
        """Denied events never executed a side effect: best-effort behavior is kept."""
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        fixture.writer.set_unavailable(False)
        before = audit_failure_count()
        audit_tool_exec(
            ctx, "write_file", {"path": "/tmp/x"}, True, "", "denied", source=""
        )  # must not raise (Compatibility: denied path keeps the best-effort path)
        assert audit_failure_count() == before + 1
        assert not fixture.events

    def test_logical_id_lands_as_the_hash(self, audit_client_fixture: Any) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        audit_tool_exec(
            ctx,
            "write_file",
            {"path": "/tmp/x"},
            False,
            "req-1",
            source="mcp",
            idempotency_key=_CALL_ID,
        )
        assert _appended(fixture).idempotency_key_hash == _sha(_CALL_ID)

    def test_event_type_and_vocabularies_are_the_contract_ones(
        self, audit_client_fixture: Any
    ) -> None:
        """A value outside a closed vocabulary is refused by the client, never written."""
        ctx, fixture = _make_ctx(audit_client_fixture, with_registry=True)
        bad = build_event(ctx, "tool_exec", "not_in_vocabulary", {})
        with pytest.raises(ValueError, match="outcome outside closed vocabulary"):
            fixture.client.append(bad)
        assert not fixture.events


class TestBuildEventArgsHashRule:
    """REQ-002 (plan mcprev009): `build_event`'s `args_hash` is the digest of the single
    agent-side rule (`agent.tool_preparation._canonical_args_hash`), so an audit record and
    a `tool_call_state` row for the same arguments carry one digest. Each shape below is one
    way the audit side's former orjson rule differed from the rule, so all five cases failed
    before the change: the last one raised `TypeError` from orjson."""

    @pytest.mark.contract
    @pytest.mark.parametrize(
        "args",
        [
            {"path": "テスト"},
            {"f": 1e-07},
            {"s": "\u2028"},
            {"f": float("nan")},
            {"n": 2**70},
        ],
    )
    def test_shape_digest_equals_the_rule_digest(
        self, audit_client_fixture: Any, args: dict[str, Any]
    ) -> None:
        ctx, fixture = _make_ctx(audit_client_fixture)
        event = build_event(ctx, "tool_exec", "ok", {}, args=args)
        assert event.args_hash == _canonical_args_hash(args)
