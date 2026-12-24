#!/usr/bin/env python3
"""tests/agent/test_lifecycle_audit_best_effort.py — best-effort lifecycle audit records.

Contract (maintainer decision of 2026-12-24, option A, Plan auditrec001): the records that
only describe the turn or workflow lifecycle (`turn_start`, `turn_end`, `workflow_start`,
`stage_completed`, `round_exec`) and the audit records of a non-side-effecting or denied
operation are best-effort. A refused append is counted once, reported with one warning, and
never raised. Records that belong to a side-effecting, non-denied operation stay mandatory and
fail closed (ADR-018 INV-04).

Every case drives a public writer with an audit client that refuses every append, so a case
fails on behavior and not on an import error.
"""

from __future__ import annotations

import asyncio
import logging
import time
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from agent.audit_event_emitter import AuditEventEmitter
from agent.commands.session_title import SessionTitleGen
from agent.services.models import SessionTarget
from agent.tool_audit import (
    audit_approval,
    audit_failure_count,
    audit_stage_completed,
    audit_tool_exec,
    audit_workflow_start,
    write_round_exec,
)
from agent.tool_enums import RiskLevel
from agent.turn_result import TurnResult
from agent.workflow_engine_adapter import WorkflowEngineAdapter
from audit_store.client import AuditUnavailableError
from audit_store.events import AuditEvent

from tests.agent._producer_registry import make_producer_registry
from tests.agent.test_orchestrator import _make_ctx
from tests.conftest import attach_audit

pytestmark = pytest.mark.characterization

_COUNTED = "audit failure counted"
_CALL_ID = "018f0000-0000-7000-8000-000000000005"


class _RefusingClient:
    """Audit-client seam whose every append is refused, as an unreachable Writer is."""

    def __init__(self) -> None:
        self.attempts = 0

    def append(self, event: AuditEvent) -> None:
        self.attempts += 1
        raise AuditUnavailableError("writer unreachable")


def _ctx(client: _RefusingClient, *, registry: bool = False) -> Any:
    """The context attributes the lifecycle and approval writers read, as unit seams."""
    return SimpleNamespace(
        services_required=SimpleNamespace(
            audit_client=client,
            runtime_tools=make_producer_registry() if registry else None,
            llm=None,
        ),
        cfg=SimpleNamespace(tool=SimpleNamespace(masked_fields=[])),
        session=SimpleNamespace(session_id="sess-1"),
        turn=SimpleNamespace(current_turn_id="turn-1"),
        workflow=SimpleNamespace(workflow_id="wf-1", current_task_id="task-1"),
        stats=SimpleNamespace(stat_input_tokens=0, stat_output_tokens=0),
    )


def _counted_warnings(caplog: pytest.LogCaptureFixture) -> int:
    return sum(
        1
        for record in caplog.records
        if record.levelno == logging.WARNING and _COUNTED in record.getMessage()
    )


def _emit_turn_start(ctx: Any) -> None:
    asyncio.run(AuditEventEmitter(ctx).emit_turn_start())


def _emit_turn_end(ctx: Any) -> None:
    asyncio.run(
        AuditEventEmitter(ctx).emit_turn_end(
            "", "", time.perf_counter(), error_kind=None
        )
    )


def _workflow_start(ctx: Any) -> None:
    audit_workflow_start(ctx, "task-1", "1.0.0", workflow_id="wf-1", session_id="1")


def _stage_completed(ctx: Any) -> None:
    asyncio.run(
        audit_stage_completed(
            ctx, "task-1", "execute", 1.0, workflow_id="wf-1", session_id="1"
        )
    )


def _round_exec(ctx: Any) -> None:
    write_round_exec(
        ctx,
        round_id="r1",
        tool_count=1,
        mode="serial",
        has_side_effect=False,
        trigger_tool=None,
        elapsed_ms=1.0,
    )


_LIFECYCLE_WRITERS = {
    "turn_start": _emit_turn_start,
    "turn_end": _emit_turn_end,
    "workflow_start": _workflow_start,
    "stage_completed": _stage_completed,
    "round_exec": _round_exec,
}


@pytest.mark.parametrize("record", list(_LIFECYCLE_WRITERS))
def test_refused_lifecycle_append_is_counted_not_raised(
    record: str, caplog: pytest.LogCaptureFixture
) -> None:
    """REQ-001/AC-1: a lifecycle record never fails the turn; the gap is counted once."""
    client = _RefusingClient()
    ctx = _ctx(client)
    before = audit_failure_count()

    with caplog.at_level(logging.WARNING, logger="agent.tool_audit"):
        _LIFECYCLE_WRITERS[record](ctx)

    assert client.attempts == 1
    assert audit_failure_count() == before + 1
    assert _counted_warnings(caplog) == 1


def _approve(ctx: Any, tool: str, decision: str) -> None:
    asyncio.run(audit_approval(ctx, tool, RiskLevel.MEDIUM, {"path": "/x"}, decision))


@pytest.mark.parametrize(
    ("tool", "decision"),
    [
        ("read_text_file", "approved"),
        ("read_text_file", "denied"),
        ("read_text_file", "denied_dry_run_error"),
        ("write_file", "denied"),
        ("write_file", "denied_gitops_push_blocked"),
    ],
)
def test_approval_of_a_read_only_or_denied_call_is_best_effort(
    tool: str, decision: str, caplog: pytest.LogCaptureFixture
) -> None:
    """REQ-002/AC-2: only a side-effecting, non-denied operation makes the approval mandatory.

    A denied side-effecting approval follows `audit_tool_exec` (Plan UNK-01 default).
    """
    client = _RefusingClient()
    ctx = _ctx(client, registry=tool == "read_text_file")
    before = audit_failure_count()

    with caplog.at_level(logging.WARNING, logger="agent.tool_audit"):
        _approve(ctx, tool, decision)

    assert audit_failure_count() == before + 1
    assert _counted_warnings(caplog) == 1


@pytest.mark.parametrize("decision", ["approved", "auto", "dry_run"])
def test_approval_of_a_side_effecting_call_still_fails_closed(decision: str) -> None:
    """REQ-004/AC-3: ADR-018 INV-04 is unchanged for a side-effecting, non-denied call."""
    client = _RefusingClient()
    ctx = _ctx(client)
    before = audit_failure_count()

    with pytest.raises(AuditUnavailableError):
        _approve(ctx, "write_file", decision)

    assert audit_failure_count() == before


def _exec(ctx: Any, tool: str) -> None:
    audit_tool_exec(ctx, tool, {"path": "/x"}, False, "req-1", idempotency_key=_CALL_ID)


@pytest.mark.parametrize(
    ("tool", "registry", "raises"),
    [("write_file", False, True), ("read_text_file", True, False)],
)
def test_exec_and_approval_agree_on_the_audit_required_decision(
    tool: str, registry: bool, raises: bool
) -> None:
    """REQ-002/REQ-004: `tool_exec` and `tool_approval` share one rule for the same call."""
    for write in (_exec, lambda ctx, name: _approve(ctx, name, "approved")):
        ctx = _ctx(_RefusingClient(), registry=registry)
        before = audit_failure_count()
        if raises:
            with pytest.raises(AuditUnavailableError):
                write(ctx, tool)
            assert audit_failure_count() == before
        else:
            write(ctx, tool)
            assert audit_failure_count() == before + 1


def test_refused_session_title_fallback_is_counted_and_does_not_interrupt(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """REQ-003/AC-5: the background fallback record is counted, and the user is told."""
    client = _RefusingClient()
    ctx = _ctx(client)
    out = MagicMock()
    title = SessionTitleGen(ctx, out)
    before = audit_failure_count()

    with caplog.at_level(logging.WARNING, logger="agent.tool_audit"):
        asyncio.run(title._emit_fallback_audit(SessionTarget(1, 1), "provider_error"))

    assert audit_failure_count() == before + 1
    assert _counted_warnings(caplog) == 1
    out.write_warning.assert_called_once()


@pytest.mark.asyncio
async def test_refused_stage_completed_does_not_fail_the_execute_stage() -> None:
    """REQ-001/AC-1: a refused `stage_completed` no longer escapes the execute stage.

    An exception leaving the stage is what the engine retries as an `exception` (up to
    `max_attempts`), so a stage that returns normally cannot trigger an audit-induced retry.
    """
    ctx = _make_ctx()
    fixture = attach_audit(ctx)
    fixture.writer.set_unavailable(False)
    ctx.workflow.workflow_id = "wf-1"
    ctx.workflow.current_task_id = "task-1"
    engine = MagicMock()
    engine.version = "1.0.0"
    engine.build_turn_control_message.return_value = None
    executor = MagicMock()
    executor.handle_llm_turn = AsyncMock(
        return_value=TurnResult(action="continue", answer="hi")
    )
    boundary = MagicMock()
    boundary.save = AsyncMock(return_value=None)
    adapter = WorkflowEngineAdapter(
        ctx,
        state_store=MagicMock(),
        workflow_engine=engine,
        conversation_manager=MagicMock(),
        llm_executor=executor,
    )
    before = audit_failure_count()

    result = await adapter._run_execute_stage(
        ctx, "wf-1", "1", "task-1", 0.0, boundary=boundary
    )

    assert result == ("hi", None, False)
    assert audit_failure_count() == before + 1
