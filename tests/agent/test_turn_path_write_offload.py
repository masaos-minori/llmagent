#!/usr/bin/env python3
"""tests/agent/test_turn_path_write_offload.py — the turn-path write-offload contract.

Proves the shipped threading posture for the tool turn path (REQ-005): the audit append runs on
`agent.tool_audit`'s dedicated single-worker executor, `StateStore` connection use runs on
`shared.store_offload`'s dedicated single worker rather than on the event loop and stays
serialized across offloaded callers, and submission order is completion order on both workers, so
a gathered tool group executes in the order the scheduler planned. The typed failures are asserted
at the awaited call sites, so the offload changed the executing thread only.

Requirement source: issues/done/20261221-020057_flowrev001_workflow-loop-sqlite-writes.md.
"""

from __future__ import annotations

import asyncio
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from agent.audit_event_emitter import AuditEventEmitter
from agent.commands.session_title import SessionTitleGen
from agent.tool_audit import (
    _append_core,
    append_event,
    append_event_async,
    append_executor,
    audit_approval,
    audit_failure_count,
    audit_stage_completed,
)
from agent.tool_exceptions import IntentRecordUnavailableError
from agent.tool_result_audit import record_tool_intent, record_transport_failure
from agent.tool_state_rows import _commit_intent
from agent.workflow.state_store import StateStore
from audit_store.client import AuditUnavailableError
from audit_store.events import AuditEvent
from db.config import DbConfig
from db.create_schema import create_workflow_schema
from shared.store_offload import run_store_call
from shared.transport_dto import ToolCallResult

pytestmark = pytest.mark.contract

APPEND_PREFIX = "audit-append"
STORE_PREFIX = "store-offload"
# The injected slow operation (AC-2): long enough to observe overlap or serialization.
SLOW_SEC = 0.1


class _RecordingClient:
    """Audit-client seam: records the executing thread and the arrival order of appends."""

    def __init__(self, failure: Exception | None = None) -> None:
        self.rows: list[
            tuple[str, str, int]
        ] = []  # (thread name, event id, arrival index)
        self._failure = failure

    def append(self, event: AuditEvent) -> None:
        if self._failure is not None:
            raise self._failure
        self.rows.append(
            (threading.current_thread().name, event.event_id, len(self.rows))
        )

    def arrival_order(self) -> list[str]:
        return [
            event_id for _, event_id, _ in sorted(self.rows, key=lambda row: row[2])
        ]

    def thread_names(self) -> list[str]:
        return [name for name, _, _ in sorted(self.rows, key=lambda row: row[2])]


class _RecordingDiagnostics:
    """Diagnostics seam: records the thread the transport-failure save ran on."""

    def __init__(self) -> None:
        self.thread_name = ""

    def save_transport_failure(
        self,
        *,
        session_id: Any,
        tool_name: str,
        server_key: str,
        error_msg: str,
        call_id: str,
        request_id: str,
        task_id: str,
        turn_id: str,
    ) -> None:
        self.thread_name = threading.current_thread().name


def _fake_ctx(client: Any, diagnostics: Any = None) -> Any:
    """The context attributes the turn-path writers read, as unit seams."""
    return SimpleNamespace(
        services_required=SimpleNamespace(audit_client=client, runtime_tools=None),
        cfg=SimpleNamespace(tool=SimpleNamespace(masked_fields=[])),
        session=SimpleNamespace(session_id="sess-1"),
        turn=SimpleNamespace(current_turn_id="turn-1"),
        workflow=SimpleNamespace(workflow_id="", current_task_id="task-1"),
        diagnostics=diagnostics,
    )


def _fake_pc() -> Any:
    """The prepared-call attributes the gate reads, as a unit seam."""
    return SimpleNamespace(
        name="write_file",
        args={"path": "/a"},
        context=SimpleNamespace(call_id="call-1"),
    )


def _event(index: int) -> AuditEvent:
    return AuditEvent(event_id=f"event-{index}", event_type="tool_exec", source="agent")


def _loop_thread_name() -> str:
    """Name of the thread the test body runs on, which is the loop thread here."""
    return threading.current_thread().name


@pytest.fixture()
def store(tmp_path: Path) -> Iterator[StateStore]:
    """StateStore on a temp workflow schema, opened through the production constructor."""
    cfg = DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
    )
    create_workflow_schema(db_config=cfg)
    instance = StateStore(db_config=cfg)
    try:
        yield instance
    finally:
        instance.close()


def test_intent_append_runs_on_the_dedicated_append_worker() -> None:
    """AC-4 (REQ-004): the intent append leaves the loop and lands on the audit-append worker."""
    client = _RecordingClient()
    ctx = _fake_ctx(client)

    async def run() -> None:
        await run_store_call(
            record_tool_intent, ctx, "write_file", {"path": "/a"}, "call-1"
        )

    asyncio.run(run())
    assert len(client.rows) == 1
    assert client.thread_names()[0].startswith(APPEND_PREFIX)


def test_transport_failure_offload_uses_the_dedicated_append_worker() -> None:
    """AC-4 (REQ-004): the transport-failure offload no longer runs on the default executor."""
    diagnostics = _RecordingDiagnostics()
    ctx = _fake_ctx(None, diagnostics=diagnostics)
    result = ToolCallResult(
        output="connection reset",
        is_error=True,
        request_id="req-1",
        server_key="srv",
        error_type="transport",
    )

    async def run() -> None:
        await record_transport_failure(ctx, "mcp_tool", result, "call-1")

    asyncio.run(run())
    assert diagnostics.thread_name.startswith(APPEND_PREFIX)


def test_gathered_group_appends_arrive_in_submission_order() -> None:
    """AC-4 (REQ-004): FIFO submission to the single append worker preserves arrival order."""
    client = _RecordingClient()
    ctx = _fake_ctx(client)

    async def run() -> None:
        loop = asyncio.get_running_loop()
        await asyncio.gather(
            *(
                loop.run_in_executor(
                    append_executor(), _append_core, ctx, _event(index), True
                )
                for index in range(5)
            )
        )

    asyncio.run(run())
    assert client.arrival_order() == [f"event-{index}" for index in range(5)]
    assert all(name.startswith(APPEND_PREFIX) for name in client.thread_names())


def test_store_calls_run_on_the_single_store_worker_serialized(
    store: StateStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-005b: gathered store calls run off the loop and never touch the connection together."""
    task = store.create_task("sess-1", 1, "v1", "wf-1")
    original_execute = store._db.execute
    intervals: list[tuple[str, float, float, str]] = []

    def recorded_execute(sql: str, params: tuple[object, ...] = ()) -> Any:
        thread_name = threading.current_thread().name
        started = time.perf_counter()
        time.sleep(SLOW_SEC)
        result = original_execute(sql, params)
        intervals.append(
            (
                thread_name,
                started,
                time.perf_counter(),
                str(params[0] if params else ""),
            )
        )
        return result

    monkeypatch.setattr(store._db, "execute", recorded_execute)
    loop_thread = _loop_thread_name()

    async def run() -> None:
        await asyncio.gather(
            run_store_call(store.update_task_status, task.task_id, "running"),
            run_store_call(store.update_task_status, task.task_id, "completed"),
        )

    asyncio.run(run())
    assert len(intervals) == 2
    assert all(name.startswith(STORE_PREFIX) for name, _, _, _ in intervals)
    assert all(name != loop_thread for name, _, _, _ in intervals)
    first, second = sorted(intervals, key=lambda row: row[1])
    assert second[1] >= first[2]
    # Single worker: completion order is submission order, so the plan order stays observable.
    assert [marker for _, _, _, marker in intervals] == ["running", "completed"]


def test_audit_failure_surfaces_at_the_awaited_call_site() -> None:
    """AC-4d (REQ-004): the typed refusal still surfaces at the call site."""
    refusal = AuditUnavailableError("client unavailable")
    ctx = _fake_ctx(_RecordingClient(failure=refusal))

    with pytest.raises(AuditUnavailableError):
        append_event(ctx, _event(0), mandatory=True)


def test_intent_refusal_surfaces_through_the_offloaded_gate() -> None:
    """AC-4d (REQ-004): the runner gate keeps reporting the refusal as its own failure state."""
    refusal = AuditUnavailableError("client unavailable")
    ctx = _fake_ctx(_RecordingClient(failure=refusal))

    async def run() -> None:
        with pytest.raises(IntentRecordUnavailableError):
            await run_store_call(_commit_intent, ctx, _fake_pc(), "state-key")

    asyncio.run(run())


class _HeldClient(_RecordingClient):
    """Holds every append on the worker until released."""

    def __init__(self, failure: Exception | None = None) -> None:
        super().__init__(failure)
        self.release = threading.Event()
        self.event_types: list[str] = []
        self.thread_seen: list[str] = []

    def append(self, event: AuditEvent) -> None:
        self.thread_seen.append(threading.current_thread().name)
        assert self.release.wait(timeout=5)
        self.event_types.append(event.event_type)
        super().append(event)


def _turn_ctx(client: Any) -> Any:
    ctx = _fake_ctx(client)
    ctx.workflow.workflow_id = "wf-1"
    ctx.stats = SimpleNamespace(stat_input_tokens=0, stat_output_tokens=0)
    ctx.services_required.llm = None
    return ctx


def test_turn_path_events_leave_the_loop_free_while_an_append_is_held() -> None:
    client = _HeldClient()
    ctx = _turn_ctx(client)
    emitter = AuditEventEmitter(ctx)
    title = SessionTitleGen(ctx, SimpleNamespace(write=lambda *_: None))
    target = SimpleNamespace(session_id=1, generation=1)

    async def run() -> int:
        appends = asyncio.gather(
            emitter.emit_turn_start(),
            audit_approval(ctx, "write_file", "medium", {"path": "/a"}, "approved"),
            audit_stage_completed(ctx, "task-1", "execute", 1.0),
            emitter.emit_turn_end("line", "answer", time.perf_counter(), None),
            title._emit_fallback_audit(cast("Any", target), "provider_error"),
        )
        ticks = 0
        for _ in range(5):
            await asyncio.sleep(0.01)
            ticks += 1
        client.release.set()
        await appends
        return ticks

    assert asyncio.run(run()) == 5
    assert sorted(client.event_types) == sorted(
        [
            "turn_start",
            "tool_approval",
            "stage_completed",
            "turn_end",
            "privileged_action",
        ]
    )
    assert all(name.startswith(APPEND_PREFIX) for name in client.thread_seen)


def test_cancelled_caller_loses_no_queued_record() -> None:
    client = _HeldClient()
    ctx = _turn_ctx(client)
    closed: list[bool] = []
    emitter = AuditEventEmitter(ctx, on_turn_end=lambda: closed.append(True))

    async def run() -> None:
        first = asyncio.ensure_future(append_event_async(ctx, _event(0)))
        second = asyncio.ensure_future(
            emitter.emit_turn_end("line", "answer", time.perf_counter(), None)
        )
        await asyncio.sleep(0.05)
        second.cancel()
        with pytest.raises(asyncio.CancelledError):
            await second
        client.release.set()
        await first

    asyncio.run(run())
    append_executor().submit(lambda: None).result()

    assert client.event_types == ["tool_exec", "turn_end"]
    assert closed == [True]


def test_failure_after_cancellation_is_counted() -> None:
    client = _HeldClient(AuditUnavailableError("down"))
    ctx = _turn_ctx(client)
    before = audit_failure_count()

    async def run() -> None:
        task = asyncio.ensure_future(append_event_async(ctx, _event(0)))
        await asyncio.sleep(0.05)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        client.release.set()
        while audit_failure_count() == before:
            await asyncio.sleep(0.01)

    asyncio.run(asyncio.wait_for(run(), timeout=5))

    assert audit_failure_count() == before + 1
