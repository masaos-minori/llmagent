"""tests/agent/test_tool_run_recorder.py
Plan-shape tests for the round_exec record written by agent/tool_run_recorder.py:
the recorded mode and side-effect presence must follow the scheduler's plan and the
approved calls' metadata, not a constant or a serialization-event inference.

The record is asserted through the shared audit-client fixture (Plan row 1); `details_json`
values are strings, so the shape assertions read the string form of each value.
"""

from __future__ import annotations

import asyncio
import logging
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock

import pytest
from agent.context import RuntimeStats
from agent.tool_preparation import PreparedToolCall, _canonical_args_hash
from agent.tool_run_recorder import (
    _log_serialization_impact,
    _record_round_exec,
    _record_round_serialization_events,
    _scheduling_mode,
)
from agent.tool_scheduler import SerializationEvent, build_execution_groups
from shared.tool_spec import ToolSpec
from shared.transport_dto import ToolExecutionContext


def _call(
    name: str,
    *,
    scopes: tuple[str, ...] = (),
    is_write: bool = False,
    requires_serial: bool = False,
) -> PreparedToolCall:
    call_id = f"call_{name}"
    spec = ToolSpec(
        call_id=call_id,
        name=name,
        resource_scopes=scopes,
        requires_serial=requires_serial,
        is_write=is_write,
    )
    original = {"id": call_id, "function": {"name": name, "arguments": "{}"}}
    return PreparedToolCall(
        call_id=call_id,
        name=name,
        args={},
        spec=spec,
        original_call=original,
        context=ToolExecutionContext(
            call_id=call_id,
            tool=name,
            args_hash=_canonical_args_hash({}),
            operation="call_tool",
            execution_mode="applied",
        ),
    )


def _record(
    audit_client_fixture: Any,
    calls: list[PreparedToolCall],
    *,
    force_serial: bool = False,
) -> dict[str, str]:
    """Plan the calls with the real scheduler, record the round, return the recorded details."""
    plan = build_execution_groups(
        [pc.original_call for pc in calls],
        {pc.call_id: pc.spec for pc in calls},
        force_serial=force_serial,
    )
    fixture = audit_client_fixture()
    ctx = MagicMock()
    ctx.services_required.audit_client = fixture.client
    ctx.turn.current_turn_id = "turn-recorder"
    ctx.workflow.workflow_id = "wf-recorder"
    ctx.workflow.current_task_id = "task-recorder"
    ctx.session.session_id = ""
    _record_round_exec(
        ctx, calls, plan.serialization_events, "round-1", 1.0, plan.batches
    )
    assert len(fixture.events) == 1
    event = fixture.events[0]
    assert event.event_type == "round_exec"
    return cast("dict[str, str]", event.details_json)


class TestRoundExecPlanShapes:
    def test_concurrent_read_only_plan_is_parallel(
        self, audit_client_fixture: Any
    ) -> None:
        payload = _record(
            audit_client_fixture, [_call("read_a"), _call("read_b"), _call("read_c")]
        )
        assert payload["mode"] == "parallel"
        assert payload["scheduling_mode"] == "dag_concurrent"
        assert payload["has_side_effect"] == "false"

    def test_sequential_write_plan_is_not_recorded_parallel(
        self, audit_client_fixture: Any
    ) -> None:
        payload = _record(
            audit_client_fixture,
            [
                _call("write_a", scopes=("file:/f",), is_write=True),
                _call("write_b", scopes=("file:/f",), is_write=True),
            ],
        )
        assert payload["mode"] == "serial"
        assert payload["scheduling_mode"] == "dag_sequential"
        assert payload["has_side_effect"] == "true"

    def test_single_unconflicted_write_is_side_effecting(
        self, audit_client_fixture: Any
    ) -> None:
        payload = _record(
            audit_client_fixture, [_call("write_a", scopes=("file:/f",), is_write=True)]
        )
        assert payload["has_side_effect"] == "true"
        assert payload["mode"] == "serial"
        assert payload["trigger_tool"] == ""
        assert payload["serial_reason"] == ""

    def test_forced_serial_read_only_plan_is_not_a_write(
        self, audit_client_fixture: Any
    ) -> None:
        payload = _record(
            audit_client_fixture, [_call("read_a"), _call("read_b")], force_serial=True
        )
        assert payload["mode"] == "serial"
        assert payload["scheduling_mode"] == "dag_sequential"
        assert payload["has_side_effect"] == "false"

    def test_write_with_unconflicted_reads_runs_parallel_with_side_effect(
        self, audit_client_fixture: Any
    ) -> None:
        payload = _record(
            audit_client_fixture,
            [_call("write_a", scopes=("file:/f",), is_write=True), _call("read_a")],
        )
        assert payload["mode"] == "parallel"
        assert payload["has_side_effect"] == "true"

    def test_forced_serial_write_keeps_serialization_diagnostics(
        self, audit_client_fixture: Any
    ) -> None:
        payload = _record(
            audit_client_fixture,
            [_call("write_a", scopes=("file:/f",), is_write=True), _call("read_a")],
            force_serial=True,
        )
        assert payload["mode"] == "serial"
        assert payload["has_side_effect"] == "true"
        assert payload["trigger_tool"] == "write_a"
        assert payload["serial_reason"] == "forced_serial"
        assert payload["affected_tools"] == '["write_a","read_a"]'
        assert payload["tool_count"] == "2"

    def test_empty_plan_is_serial_without_side_effect(
        self, audit_client_fixture: Any
    ) -> None:
        payload = _record(audit_client_fixture, [])
        assert payload["mode"] == "serial"
        assert payload["scheduling_mode"] == "dag_sequential"
        assert payload["has_side_effect"] == "false"


class TestModeMatchesSchedulingMode:
    @pytest.mark.parametrize("force_serial", [False, True])
    @pytest.mark.parametrize(
        "calls",
        [
            [],
            [_call("read_a")],
            [_call("read_a"), _call("read_b")],
            [
                _call("write_a", scopes=("file:/f",), is_write=True),
                _call("write_b", scopes=("file:/f",), is_write=True),
            ],
            [
                _call("write_a", scopes=("file:/f",), is_write=True),
                _call("read_a"),
            ],
            [_call("barrier", requires_serial=True), _call("read_a")],
        ],
    )
    def test_mode_is_parallel_exactly_when_scheduling_mode_is_concurrent(
        self,
        audit_client_fixture: Any,
        calls: list[PreparedToolCall],
        force_serial: bool,
    ) -> None:
        payload = _record(audit_client_fixture, calls, force_serial=force_serial)
        assert (payload["mode"] == "parallel") == (
            payload["scheduling_mode"] == "dag_concurrent"
        )

    def test_scheduling_mode_reads_the_plan_batches(self) -> None:
        calls = [_call("read_a"), _call("read_b")]
        plan = build_execution_groups(
            [pc.original_call for pc in calls], {pc.call_id: pc.spec for pc in calls}
        )
        assert _scheduling_mode(plan.batches) == "dag_concurrent"
        assert _scheduling_mode(()) == "dag_sequential"


class TestSerializationEventRecording:
    """The session list is the only store; the log line reports the grouping."""

    def _force_serial_plan(self) -> Any:
        calls = (_call("w1", is_write=True), _call("r1"))
        return build_execution_groups(
            [pc.original_call for pc in calls],
            {pc.call_id: pc.spec for pc in calls},
            force_serial=True,
        )

    def test_log_line_reports_grouped_tools(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        plan = self._force_serial_plan()
        with caplog.at_level(logging.INFO, logger="agent.tool_run_recorder"):
            _log_serialization_impact(plan.serialization_events)
        messages = [
            r.message for r in caplog.records if "Serialization impact" in r.message
        ]
        assert messages == [
            "Serialization impact: 2 tools grouped serially "
            "(normally would run in parallel)"
        ]

    def test_log_line_silent_without_events(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        with caplog.at_level(logging.INFO, logger="agent.tool_run_recorder"):
            _log_serialization_impact(())
        assert not [r for r in caplog.records if "Serialization impact" in r.message]

    def test_events_land_in_the_session_list(self) -> None:
        ctx = SimpleNamespace(
            stats=RuntimeStats(),
            diagnostics=None,
            session=SimpleNamespace(session_id="sess-1"),
        )
        events = (
            SerializationEvent(
                trigger_tool="write_file",
                reason="side_effect",
                tools_count=2,
                resource_scopes=("file:/f",),
                is_write=True,
            ),
        )
        asyncio.run(
            _record_round_serialization_events(
                cast("Any", ctx), events, "round-1", 12.34
            )
        )
        recorded = ctx.stats.stat_serialization_events
        assert len(recorded) == 1
        assert recorded[0]["trigger_tool"] == "write_file"
        assert recorded[0]["serial_reason"] == "side_effect"
        assert recorded[0]["elapsed_ms"] == 12.3

    def test_diagnostics_write_runs_per_event(self) -> None:
        diagnostics = MagicMock()
        ctx = SimpleNamespace(
            stats=RuntimeStats(),
            diagnostics=diagnostics,
            session=SimpleNamespace(session_id="sess-1"),
        )
        events = (
            SerializationEvent(trigger_tool="w1", reason="", tools_count=1),
            SerializationEvent(trigger_tool="w2", reason="", tools_count=2),
        )
        asyncio.run(
            _record_round_serialization_events(cast("Any", ctx), events, "round-2", 5.0)
        )
        assert diagnostics.save_serialization_event.call_count == 2
        assert len(ctx.stats.stat_serialization_events) == 2
