"""
tests/test_orchestrator.py
Unit tests for Orchestrator: LLMTransportError handling in handle_turn() and _run_turn().
"""

from __future__ import annotations

import asyncio
import dataclasses
import inspect
import logging
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.bg_task_monitor import current_task_target
from agent.capacity_monitor import CapacityMonitor
from agent.context import ConversationState, TurnState, WorkflowState
from agent.history import CompressResult, HistoryCompressionError
from agent.llm_turn_executor import LlmTurnExecutor
from agent.mcp_call_recovery import McpCallRecoveryService
from agent.message_schema import ValidationResult
from agent.orchestrator import BG_FAILURE_THRESHOLD, Orchestrator
from agent.services.models import SessionTarget
from agent.session import AgentSession
from agent.session_message_repo import SessionMessageRepository
from agent.tool_loop_guard import ToolLoopGuard
from agent.turn_persistence import CompensationStatus, ConversationPersistenceError
from agent.turn_result import TurnResult
from agent.workflow import (
    WorkflowHaltError,
    WorkflowLoadError,
    WorkflowTimeoutError,
)
from agent.workflow.models import RetryPolicy, StageDefinition, WorkflowDef
from agent.workflow.state_store import StateStore
from agent.workflow.workflow_engine import TurnControl, WorkflowEngine
from agent.workflow_engine_adapter import WorkflowEngineAdapter, _status_for_exit
from audit_store.client import AuditUnavailableError
from db.config import CapacityThresholds, DbConfig
from db.create_schema import create_workflow_schema
from db.helper import SQLiteHelper
from shared.capacity_metrics import CapacityLevel, RevalidationTracker
from shared.llm_exceptions import LLMErrorKind, LLMTransportError
from shared.llm_types import LLMMessage, LLMResponse

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import (
    FaultInjectingFakeSQLiteHelper as _FakeSQLiteHelper,
)
from tests.agent._session_test_store import (
    session_ddl,
)
from tests.agent._session_test_store import (
    write_lock as _write_lock,
)
from tests.conftest import attach_audit

_SCHEMA_SQL = session_ddl()


async def _await_raising(
    message: str, name: str = "test_bg_task"
) -> asyncio.Task[object]:
    """Create a raising task, let its body run to the raise, and return it.

    The exception is retained on the task (retrievable via ``task.exception()``)
    rather than propagated, so the caller can hand the finished task to the
    monitor without the raise escaping this helper.
    """

    async def _body() -> None:
        raise RuntimeError(message)

    task = asyncio.create_task(_body(), name=name)
    await asyncio.sleep(0)  # yield once so the body runs and raises
    return task


async def _successful(name: str = "test_bg_task") -> asyncio.Task[object]:
    """Create a task that returns normally; ``task.exception()`` is ``None``."""

    async def _body() -> int:
        return 42

    task = asyncio.create_task(_body(), name=name)
    await asyncio.sleep(0)
    return task


async def _make_cancelled(name: str) -> asyncio.Task[object]:
    """Create a cancellable task, cancel it, await it to completion, and return it."""

    async def _body() -> None:
        await asyncio.Event().wait()

    task = asyncio.create_task(_body(), name=name)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert task.cancelled()
    return task


# ── Fixtures ──────────────────────────────────────────────────────────────────


def _persistence_boundary_mock() -> MagicMock:
    """A stand-in TurnPersistence with awaitable save/replace_messages.

    Used so manager write-routing (through the ``boundary=`` parameter) is
    exercised without a real session/DB. The fixture exposes one such handle as
    ``ctx.boundary`` and as ``turn_boundary()``'s return value, so tests that
    call the chain directly (direct-call tests) and tests that drive the full
    ``execute_turn`` share the same object.
    """
    boundary = MagicMock()
    boundary.save = AsyncMock(return_value=None)
    boundary.replace_messages = AsyncMock(return_value=None)
    # New all-or-nothing compensation entry point (orchestrator001). Defaults to
    # "nothing committed" so pre-existing escaping-exception cases keep their
    # original is_partial derivation from partial_text alone.
    boundary.rollback_partial_turn = AsyncMock(return_value=False)
    return boundary


def _make_ctx() -> MagicMock:
    ctx = MagicMock()
    # cfg values accessed by handle_turn / _run_turn
    ctx.cfg.tool.max_tool_turns = 3
    ctx.cfg.llm.context_char_limit = 0
    ctx.cfg.llm.context_token_limit = 0
    ctx.cfg.llm.budget_warn_ratio = 0.8
    # The context-budget enforcement point reads the effective budget at every
    # llm.stream() call. These tests are not budget decisions, so the fixture gives it a
    # resolved budget, a serializable tool-definition list, and the length-based count
    # from the autouse `exact_token_counts` fixture below.
    ctx.cfg.llm.llm_context_window_tokens = 8192
    ctx.cfg.llm.llm_response_reserve_tokens = 1638
    ctx.cfg.llm.llm_safety_margin_tokens = 410
    ctx.services_required.runtime_tools.llm_tool_definitions.return_value = []
    ctx.cfg.tool.tool_definitions = []
    ctx.cfg.tool.tool_dedup_max_repeats = 3
    ctx.cfg.tool.tool_error_retry_max = 0
    ctx.cfg.tool.tool_cycle_detect_window = 0
    ctx.cfg.tool.tool_error_max_consecutive = 3
    ctx.cfg.tool.progress_stagnation_window = 3
    ctx.cfg.tool.tool_empty_result_max_repeats = 0
    ctx.cfg.tool.tool_unavailable_repeat_max_repeats = 0
    # session / turn state
    ctx.conv = ConversationState(llm_url="http://llm-test")
    ctx.stats.stat_turns = (
        1  # keep > 0 so create_task is not called in first handle_turn
    )
    ctx.stats.stat_input_tokens = None
    ctx.stats.stat_output_tokens = None
    ctx.stats.stat_tool_errors = 0
    ctx.stats.stat_tool_calls = 0
    ctx.stats.stat_partial_completions = 0
    ctx.turn.current_turn_id = None
    ctx.session.session_id = "test-session"
    # Orchestrator creates a per-turn persistence boundary via turn_boundary();
    # expose one awaitable handle as ctx.boundary and return the same object from
    # turn_boundary(), so direct-call tests pass ctx.boundary as boundary= and
    # tests that drive the full execute_turn assert against the same handle.
    ctx.boundary = _persistence_boundary_mock()
    ctx.session.turn_boundary = AsyncMock(return_value=ctx.boundary)
    ctx.workflow.workflow_id = None
    # services
    hist_mgr = AsyncMock()
    hist_mgr.stat_compress_count = 0

    _no_op = CompressResult(compressed_count=0, protected_count=0, summary_added=False)

    async def _compress(h: list) -> tuple:
        return h, _no_op

    hist_mgr.compress = AsyncMock(side_effect=_compress)
    ctx.services_required.hist_mgr = hist_mgr
    llm_svc = MagicMock()
    llm_svc.stat_parse_errors = 0
    llm_svc.stat_heartbeat_timeouts = 0
    llm_svc.stat_reconnects = 0
    llm_svc.stream = AsyncMock(
        return_value=LLMResponse(
            message=LLMMessage(role="assistant", content="ok"),
            finish_reason="stop",
        )
    )
    ctx.services_required.llm = llm_svc
    ctx.audit = attach_audit(ctx)
    ctx.services_required.memory = None
    ctx.services_required.tools = None
    return ctx


def _measured_length(payload: Any) -> int:
    """The stub tokenizer's count: the length of what the enforcement point serialized."""
    if isinstance(payload, str):
        return len(payload)
    total = 0
    for message in payload:
        content = message.get("content")
        total += len(content) if isinstance(content, str) else 0
        total += sum(
            len(str(tool_call)) for tool_call in message.get("tool_calls") or []
        )
    return total


@pytest.fixture(autouse=True)
def exact_token_counts():
    """Stub the exact tokenizer for the tests that are not about the budget decision.

    The stub keeps the shape of the real function, so the enforcement point still runs
    and measures each category; a budget test replaces it when it needs a failure.
    """

    async def _count(
        payload: Any,
        tokenize_url: str,
        http: Any,
        timeout: float = 3.0,
        *,
        reason: str,
        category_count: int | None = None,
    ) -> int:
        return _measured_length(payload)

    with patch("agent.context_budget_gate.get_exact_token_count", side_effect=_count):
        yield


@pytest.fixture(autouse=True)
def _patch_workflow_loader():
    """Patch workflow infrastructure so Orchestrator works without filesystem access."""
    mock_task = MagicMock()
    mock_task.task_id = "test-task-id"
    mock_task.workflow_id = "test-workflow-id"

    async def _engine_run(task, plan_fn, execute_fn, verify_fn):
        await plan_fn()
        await execute_fn()
        await verify_fn()

    mock_engine_instance = MagicMock()
    mock_engine_instance.run = AsyncMock(side_effect=_engine_run)

    with (
        patch("agent.orchestrator.WorkflowLoader") as mock_loader,
        patch("agent.orchestrator.StateStore") as state_store_cls,
        patch("agent.workflow_engine_adapter.audit_workflow_start"),
        patch(
            "agent.workflow_engine_adapter.WorkflowEngine",
            return_value=mock_engine_instance,
        ),
    ):
        _default_wdef = WorkflowDef(
            name="default",
            version="test-v1",
            stages=[
                StageDefinition(id="plan", timeout_sec=60, retryable=False),
                StageDefinition(id="execute", timeout_sec=60, retryable=True),
                StageDefinition(id="verify", timeout_sec=60, retryable=False),
            ],
            retry_policy=RetryPolicy(
                max_attempts=3, retry_wait_sec=1, retry_on=("exception",)
            ),
        )
        mock_loader.return_value.load.return_value = _default_wdef
        state_store_cls.return_value.create_task.return_value = mock_task
        yield mock_loader


@pytest.fixture
def no_workflow_retry_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    """Skip the real wait between WorkflowEngine retry attempts.

    These tests run the real engine, which sleeps ``retry_wait_sec`` between
    attempts. The replacement still yields to the event loop once.
    """
    real_sleep = asyncio.sleep

    async def _yield_only(delay: float, result: object = None) -> object:
        return await real_sleep(0, result)

    monkeypatch.setattr("agent.workflow.workflow_engine.asyncio.sleep", _yield_only)


def _make_orchestrator(
    ctx: MagicMock,
    on_error: Any = None,
    pause_on_critical_failure: bool = False,
    workflow_engine: Any = None,
) -> Orchestrator:
    on_first_turn = AsyncMock()
    orch = Orchestrator(
        ctx,
        on_error=on_error,
        on_first_turn=on_first_turn,
        pause_on_critical_failure=pause_on_critical_failure,
        workflow_engine=workflow_engine,
    )
    orch._diagnostic_store = MagicMock()
    ctx.diagnostics = orch._diagnostic_store  # keep ctx.diagnostics in sync with mock
    return orch


def _make_err(
    kind: LLMErrorKind = "CONNECT_ERROR",
    partial_text: str = "",
    retryable: bool = False,
    phase: str = "in_stream",
) -> LLMTransportError:
    return LLMTransportError(
        kind=kind,
        phase=phase,  # type: ignore[arg-type]
        url="http://llm-test",
        retryable=retryable,
        partial_text=partial_text,
    )


def _wire_entry_services(ctx: MagicMock) -> MagicMock:
    """Wire MDQ/RAG mode so the real _prepare_turn_input runs cleanly.

    The memory mock stays as the services fixture; the per-turn injection step no longer
    reaches a memory service after amem008 row 59, so no case asserts on it.
    """
    ctx.cfg.mdq_rag_mode = "rag"  # deterministic hint, bypasses classifier heuristics
    ctx.conv.system_prompt_content = ""  # no system-prompt sync noise in this test
    memory = AsyncMock()
    snippet = MagicMock()
    snippet.text = "remembered fact"
    memory.on_user_prompt = AsyncMock(return_value=[snippet])
    ctx.services_required.memory = memory
    return memory


# ── handle_turn: mandatory WorkflowEngine.run() invocation ───────────────────


class TestHandleTurnInvokesWorkflowEngine:
    @pytest.mark.asyncio
    async def test_handle_turn_calls_workflow_engine_run_once(self) -> None:
        """handle_turn() always drives execution through WorkflowEngine.run() — there is
        no fallback path that bypasses the engine. This is an explicit, dedicated assertion
        independent of the autouse _patch_workflow_loader fixture's implicit exercise of
        the same call (that fixture patches WorkflowEngine but never asserts on it).
        """
        ctx = _make_ctx()

        async def _engine_run(
            task: Any, plan_fn: Any, execute_fn: Any, verify_fn: Any
        ) -> None:
            await plan_fn()
            await execute_fn()
            await verify_fn()

        mock_engine_instance = MagicMock()
        mock_engine_instance.run = AsyncMock(side_effect=_engine_run)

        orch = _make_orchestrator(ctx, workflow_engine=mock_engine_instance)
        with patch.object(
            orch._llm_executor,
            "handle_llm_turn",
            AsyncMock(return_value=TurnResult(action="continue", answer="ok")),
        ):
            await orch.handle_turn("hello")

        mock_engine_instance.run.assert_called_once()

    @pytest.mark.asyncio
    async def test_handle_turn_returns_normally_on_genuine_workflow_timeout(
        self,
    ) -> None:
        """When WorkflowEngine.run() raises WorkflowTimeoutError, handle_turn() must return
        normally and invoke _on_error with the timeout error instance."""
        ctx = _make_ctx()
        on_error = MagicMock()

        async def _raise_timeout(task, plan_fn, execute_fn, verify_fn):
            raise WorkflowTimeoutError("stage timed out")

        mock_engine = MagicMock()
        mock_engine.run = AsyncMock(side_effect=_raise_timeout)

        orch = _make_orchestrator(ctx, on_error=on_error, workflow_engine=mock_engine)
        with (
            patch.object(
                orch._workflow_adapter,
                "_init_workflow_task",
                return_value=("wf-1", MagicMock(task_id="task-1")),
            ),
            patch.object(orch._workflow_adapter, "_activate_workflow"),
            patch.object(orch._workflow_adapter, "deactivate_workflow"),
            patch("agent.orchestrator.StateStore"),
        ):
            await orch.handle_turn("hello")

        assert on_error.call_count == 1
        exc_arg = on_error.call_args[0][0]
        assert isinstance(exc_arg, WorkflowTimeoutError)
        assert str(exc_arg) == "stage timed out"

    @pytest.mark.asyncio
    async def test_handle_turn_does_not_raise_on_workflow_timeout(
        self, no_workflow_retry_wait: None
    ) -> None:
        """handle_turn() must NOT re-raise WorkflowTimeoutError — it is handled internally."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        async def _raise_timeout(task, plan_fn, execute_fn, verify_fn):
            raise WorkflowTimeoutError("stage timed out")

        mock_engine = MagicMock()
        mock_engine.run = AsyncMock(side_effect=_raise_timeout)

        with (
            patch.object(
                orch._workflow_adapter,
                "_init_workflow_task",
                return_value=("wf-1", MagicMock(task_id="task-1")),
            ),
            patch.object(orch._workflow_adapter, "_activate_workflow"),
            patch.object(orch._workflow_adapter, "deactivate_workflow"),
            patch("agent.orchestrator.StateStore"),
            patch(
                "agent.workflow_engine_adapter.WorkflowEngine", return_value=mock_engine
            ),
        ):
            # Should NOT raise
            await orch.handle_turn("hello")

    @pytest.mark.asyncio
    async def test_handle_turn_returns_normally_on_genuine_asyncio_wait_for_timeout(
        self, tmp_path, monkeypatch
    ) -> None:
        """When WorkflowEngine.run() raises WorkflowTimeoutError via a real asyncio.wait_for timeout,
        handle_turn() must return normally and invoke _on_error."""

        from agent.workflow.state_store import StateStore
        from agent.workflow.workflow_engine import WorkflowEngine
        from db.config import DbConfig
        from db.create_schema import create_workflow_schema

        db_path = str(tmp_path / "workflow.sqlite")
        rag_path = str(tmp_path / "rag.sqlite")
        session_path = str(tmp_path / "session.sqlite")

        # Create temp DB schema before creating StateStore
        cfg = DbConfig(
            rag_db_path=rag_path,
            session_db_path=session_path,
            workflow_db_path=db_path,
        )
        create_workflow_schema(db_config=cfg)

        # Replace StateStore with one that uses our temp DB (bypasses autouse fixture patch)
        class TempStateStore(StateStore):
            def __init__(
                self,
                *,
                db_config: DbConfig,
                capacity: RevalidationTracker | None = None,
            ) -> None:
                # Orchestrator passes the MagicMock context config; pin this store
                # to the temp workflow DB this test created.
                super().__init__(db_config=cfg, capacity=capacity)

        # Restore real classes that were patched by autouse _patch_workflow_loader fixture
        monkeypatch.setattr("agent.orchestrator.StateStore", TempStateStore)
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.WorkflowEngine", WorkflowEngine
        )
        ctx = _make_ctx()
        on_error = MagicMock()
        orch = _make_orchestrator(ctx, on_error=on_error)

        async def _slow_stream(*_args: object, **_kwargs: object) -> LLMResponse:
            """Force the execute stage to genuinely exceed its 1s timeout below."""
            await asyncio.sleep(1.2)
            return LLMResponse(
                message=LLMMessage(role="assistant", content="ok"),
                finish_reason="stop",
            )

        ctx.services_required.llm.stream = _slow_stream

        # Set a real WorkflowDef (autouse fixture returns a mock with MagicMock values)
        stages = [
            StageDefinition(id="plan", timeout_sec=5, retryable=False),
            StageDefinition(id="execute", timeout_sec=1, retryable=True),
            StageDefinition(id="verify", timeout_sec=5, retryable=False),
        ]
        policy = RetryPolicy(max_attempts=1, retry_wait_sec=0, retry_on=("exception",))
        orch._workflow_def = WorkflowDef(
            name="default", version="1.0.0", stages=stages, retry_policy=policy
        )
        orch._workflow_adapter._workflow_engine._wdef = orch._workflow_def

        # Patch _activate_workflow/_deactivate_workflow to set workflow state properly
        # so _run_execute_stage has valid task_id/workflow_id for the execute stage
        def _fake_activate(ctx_obj, task):
            ctx_obj.workflow.current_task_id = task.task_id
            ctx_obj.workflow.workflow_id = task.workflow_id
            ctx_obj.workflow.active = True

        def _fake_deactivate(ctx_obj):
            ctx_obj.workflow.active = False
            ctx_obj.workflow.current_task_id = None
            ctx_obj.workflow.workflow_id = None

        with (
            patch.object(
                orch._workflow_adapter, "_activate_workflow", side_effect=_fake_activate
            ),
            patch.object(
                orch._workflow_adapter,
                "deactivate_workflow",
                side_effect=_fake_deactivate,
            ),
        ):
            # Should NOT raise — real WorkflowEngine will timeout after 0.01s
            await orch.handle_turn("hello")

        assert on_error.call_count == 1
        exc_arg = on_error.call_args[0][0]
        # _run_stage_with_retry() re-raises WorkflowTimeoutError immediately
        # (no retry/halt wrapping applies to timeouts specifically), so the
        # exception the adapter's halt handler receives is the timeout error
        # itself, not a WorkflowHaltError.
        assert isinstance(exc_arg, WorkflowTimeoutError)

    @pytest.mark.asyncio
    async def test_handle_turn_does_not_raise_on_real_asyncio_wait_for_timeout(
        self, tmp_path, monkeypatch
    ) -> None:
        """handle_turn() must NOT re-raise WorkflowTimeoutError — it is handled internally by the real engine."""

        from agent.workflow.state_store import StateStore
        from agent.workflow.workflow_engine import WorkflowEngine
        from db.config import DbConfig
        from db.create_schema import create_workflow_schema

        db_path = str(tmp_path / "workflow.sqlite")
        rag_path = str(tmp_path / "rag.sqlite")
        session_path = str(tmp_path / "session.sqlite")

        # Create temp DB schema before creating StateStore
        cfg = DbConfig(
            rag_db_path=rag_path,
            session_db_path=session_path,
            workflow_db_path=db_path,
        )
        create_workflow_schema(db_config=cfg)

        # Replace StateStore with one that uses our temp DB (bypasses autouse fixture patch)
        class TempStateStore(StateStore):
            def __init__(
                self,
                *,
                db_config: DbConfig,
                capacity: RevalidationTracker | None = None,
            ) -> None:
                # Orchestrator passes the MagicMock context config; pin this store
                # to the temp workflow DB this test created.
                super().__init__(db_config=cfg, capacity=capacity)

        # Restore real classes that were patched by autouse _patch_workflow_loader fixture
        monkeypatch.setattr("agent.orchestrator.StateStore", TempStateStore)
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.WorkflowEngine", WorkflowEngine
        )
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        async def _slow_stream(*_args: object, **_kwargs: object) -> LLMResponse:
            """Force the execute stage to genuinely exceed its 1s timeout below."""
            await asyncio.sleep(1.2)
            return LLMResponse(
                message=LLMMessage(role="assistant", content="ok"),
                finish_reason="stop",
            )

        ctx.services_required.llm.stream = _slow_stream

        # Set a real WorkflowDef (autouse fixture returns a mock with MagicMock values)
        stages = [
            StageDefinition(id="plan", timeout_sec=5, retryable=False),
            StageDefinition(id="execute", timeout_sec=1, retryable=True),
            StageDefinition(id="verify", timeout_sec=5, retryable=False),
        ]
        policy = RetryPolicy(max_attempts=1, retry_wait_sec=0, retry_on=("exception",))
        orch._workflow_def = WorkflowDef(
            name="default", version="1.0.0", stages=stages, retry_policy=policy
        )
        orch._workflow_adapter._workflow_engine._wdef = orch._workflow_def

        # Patch _activate_workflow/_deactivate_workflow to set workflow state properly
        def _fake_activate(ctx_obj, task):
            ctx_obj.workflow.current_task_id = task.task_id
            ctx_obj.workflow.workflow_id = task.workflow_id
            ctx_obj.workflow.active = True

        def _fake_deactivate(ctx_obj):
            ctx_obj.workflow.active = False
            ctx_obj.workflow.current_task_id = None
            ctx_obj.workflow.workflow_id = None

        with (
            patch.object(
                orch._workflow_adapter, "_activate_workflow", side_effect=_fake_activate
            ),
            patch.object(
                orch._workflow_adapter,
                "deactivate_workflow",
                side_effect=_fake_deactivate,
            ),
        ):
            # Should NOT raise — real WorkflowEngine will timeout after 0.01s
            await orch.handle_turn("hello")


# ── execute-stage retry runs turn-entry preparation once (AC-1/2/3) ──────────


class TestExecuteStageRetryRunsTurnEntryOnce:
    """The execute stage may retry on failure, but turn-entry preparation runs once."""

    @pytest.mark.asyncio
    async def test_retry_runs_turn_entry_once(self, tmp_path, monkeypatch) -> None:
        """Three execute-stage retries advance turn-entry state exactly once (AC-1/2/3).

        Leaving current_turn_id empty forces the real LLM half to raise RuntimeError
        on every attempt, so the retryable execute stage retries max_attempts times.
        The witness that the boundary moved: stat_turns advances by 1, not 3.
        """
        from agent.workflow.state_store import StateStore
        from agent.workflow.workflow_engine import WorkflowEngine
        from db.config import DbConfig
        from db.create_schema import create_workflow_schema

        db_path = str(tmp_path / "retry_workflow.sqlite")
        rag_path = str(tmp_path / "retry_rag.sqlite")
        session_path = str(tmp_path / "retry_session.sqlite")

        cfg = DbConfig(
            rag_db_path=rag_path,
            session_db_path=session_path,
            workflow_db_path=db_path,
        )
        create_workflow_schema(db_config=cfg)

        class TempStateStore(StateStore):
            def __init__(
                self,
                *,
                db_config: DbConfig,
                capacity: RevalidationTracker | None = None,
            ) -> None:
                # Orchestrator passes the MagicMock context config; pin this store
                # to the temp workflow DB this test created.
                super().__init__(db_config=cfg, capacity=capacity)

        monkeypatch.setattr("agent.orchestrator.StateStore", TempStateStore)
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.WorkflowEngine", WorkflowEngine
        )
        ctx = _make_ctx()
        _wire_entry_services(ctx)
        # The fixture fills the contract context fields, so undo the fill for the field this test
        # deliberately leaves empty: an empty current_turn_id is what makes the LLM half raise.
        ctx.turn.current_turn_id = None

        # Classify-and-inject-mode runs during the prepared step; count invocations.
        classify_mock = AsyncMock()
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.classify_and_inject_mode", classify_mock
        )

        # Keep current_turn_id empty so the LLM half raises RuntimeError every attempt.
        on_error = MagicMock()
        orch = _make_orchestrator(ctx, on_error=on_error)
        monkeypatch.setattr(orch._audit_emitter, "emit_turn_start", AsyncMock())

        # Clear-ephemeral is sync; wrap to count invocations.
        clear_spy = MagicMock(
            side_effect=orch._conversation_manager.clear_previous_turn_ephemeral_messages
        )
        orch._conversation_manager.clear_previous_turn_ephemeral_messages = clear_spy

        stages = [
            StageDefinition(id="plan", timeout_sec=5, retryable=False),
            StageDefinition(id="execute", timeout_sec=60, retryable=True),
            StageDefinition(id="verify", timeout_sec=5, retryable=False),
        ]
        policy = RetryPolicy(max_attempts=3, retry_wait_sec=0, retry_on=("exception",))
        orch._workflow_def = WorkflowDef(
            name="default", version="1.0.0", stages=stages, retry_policy=policy
        )
        orch._workflow_adapter._workflow_engine._wdef = orch._workflow_def

        def _fake_activate(ctx_obj, task):
            ctx_obj.workflow.current_task_id = task.task_id
            ctx_obj.workflow.workflow_id = task.workflow_id
            ctx_obj.workflow.active = True

        def _fake_deactivate(ctx_obj):
            ctx_obj.workflow.active = False
            ctx_obj.workflow.current_task_id = None
            ctx_obj.workflow.workflow_id = None

        with (
            patch.object(
                orch._workflow_adapter, "_activate_workflow", side_effect=_fake_activate
            ),
            patch.object(
                orch._workflow_adapter,
                "deactivate_workflow",
                side_effect=_fake_deactivate,
            ),
        ):
            start_turns = ctx.stats.stat_turns
            turn_result = await orch._workflow_adapter.execute_turn(
                "retry me", 0.0, "", boundary=ctx.boundary
            )

        # Entry preparation ran exactly once despite three execute-stage attempts.
        assert classify_mock.await_count == 1
        assert clear_spy.call_count == 1
        assert ctx.stats.stat_turns == start_turns + 1

        user_msgs = [m for m in ctx.conv.history if m.get("role") == "user"]
        assert len(user_msgs) == 1
        assert user_msgs[0]["content"] == "retry me"

        # A stage halt surfaces via on_error as a WorkflowHaltError (REQ-003).
        assert on_error.call_count == 1
        assert isinstance(on_error.call_args[0][0], WorkflowHaltError)
        statuses = orch._state_store._db.fetchall("SELECT status FROM tasks")
        assert statuses[0]["status"] == "halted"
        # AC-4 (wfretry001): the boundary tuple carries the typed halt kind, not
        # the old silent ("", None, False).
        assert turn_result == ("", "workflow_halted", False)


def _temp_workflow_store(monkeypatch: Any, tmp_path: Path) -> str:
    """Temp-DB StateStore pattern (see the L383/L484 usages in this file): a real
    StateStore on a temp workflow DB, and the real create_task restored so
    turn-entry creates a real task row (implementation procedure
    20261101-110802_05 assumption: the recorder assignment exercises a real
    facade object). The autouse fake WorkflowEngine stays patched — these tests
    pin the adapter wiring, not engine stage-retry mechanics.
    """
    db_path = str(tmp_path / "wiring_workflow.sqlite")
    cfg = DbConfig(
        rag_db_path=str(tmp_path / "wiring_rag.sqlite"),
        session_db_path=str(tmp_path / "wiring_session.sqlite"),
        workflow_db_path=db_path,
    )
    create_workflow_schema(db_config=cfg)

    class TempStateStore(StateStore):
        def __init__(
            self, *, db_config: DbConfig, capacity: RevalidationTracker | None = None
        ) -> None:
            # Orchestrator passes the MagicMock context config; pin this store
            # to the temp workflow DB this test created.
            super().__init__(db_config=cfg, capacity=capacity)

    monkeypatch.setattr("agent.orchestrator.StateStore", TempStateStore)
    return db_path


class TestToolCallRecorderWiring:
    """REQ-005/REQ-008: WorkflowEngineAdapter sets ctx.workflow.tool_call_recorder
    to its own StateStore at turn entry (alongside current_task_id in
    _activate_workflow) and the orchestrator's nested finally clears it through
    deactivate_workflow on every exit route (normal and halt).

    The capture reads the field at engine-invocation time — the point where
    tool_runner looks it up — not after the turn, which cannot prove the
    during-turn wiring (procedure 20261101-110802_05, Details).
    """

    @staticmethod
    def _spy_engine_run(orch: Orchestrator, ctx: MagicMock) -> list[tuple[Any, Any]]:
        """Replace the fake engine's run() with a wrapper that records
        (tool_call_recorder, current_task_id) the moment the engine is invoked.
        """
        captured: list[tuple[Any, Any]] = []

        async def _spy_run(
            task: Any, plan_fn: Any, execute_fn: Any, verify_fn: Any
        ) -> None:
            captured.append(
                (ctx.workflow.tool_call_recorder, ctx.workflow.current_task_id)
            )
            await plan_fn()
            await execute_fn()
            await verify_fn()

        orch._workflow_adapter._workflow_engine.run = _spy_run
        return captured

    @pytest.mark.asyncio
    async def test_recorder_set_at_turn_entry_and_cleared_after(
        self, tmp_path: Path, monkeypatch: Any
    ) -> None:
        _temp_workflow_store(monkeypatch, tmp_path)
        ctx = _make_ctx()
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.classify_and_inject_mode", AsyncMock()
        )
        orch = _make_orchestrator(ctx)
        monkeypatch.setattr(orch._audit_emitter, "emit_turn_start", AsyncMock())
        captured = self._spy_engine_run(orch, ctx)

        # The execute-stage internals are covered by the engine tests in this
        # file; this test only pins the wiring bracket around engine.run().
        orch._workflow_adapter._run_execute_stage = AsyncMock(
            return_value=("answer", None, False)
        )

        await orch.handle_turn("hello")

        (recorder_during, task_id_during) = captured[0]
        # Identity, not duck-typing: the recorder must be the adapter's own store.
        assert recorder_during is orch._workflow_adapter._state_store
        assert isinstance(task_id_during, str) and task_id_during
        # Cleared by the orchestrator's finally after the turn.
        assert ctx.workflow.tool_call_recorder is None
        assert ctx.workflow.active is False

    @pytest.mark.asyncio
    async def test_recorder_cleared_on_exception_exit(
        self, tmp_path: Path, monkeypatch: Any
    ) -> None:
        _temp_workflow_store(monkeypatch, tmp_path)
        ctx = _make_ctx()
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.classify_and_inject_mode", AsyncMock()
        )
        on_error = MagicMock()
        orch = _make_orchestrator(ctx, on_error=on_error)
        monkeypatch.setattr(orch._audit_emitter, "emit_turn_start", AsyncMock())
        captured = self._spy_engine_run(orch, ctx)

        # A stage failure surfaces as WorkflowHaltError, the mapped halt route.
        orch._workflow_adapter._run_execute_stage = AsyncMock(
            side_effect=WorkflowHaltError("stage boom")
        )

        await orch.handle_turn("halt me")

        (recorder_during, _) = captured[0]
        assert recorder_during is orch._workflow_adapter._state_store
        assert on_error.call_count == 1
        assert isinstance(on_error.call_args[0][0], WorkflowHaltError)
        # The halt is swallowed by the adapter; the orchestrator's finally still
        # runs deactivate_workflow — no stale recorder leaks between turns.
        assert ctx.workflow.tool_call_recorder is None
        assert ctx.workflow.active is False

    def test_recorder_none_before_first_turn(self) -> None:
        """REQ-008: the WorkflowState default is unwired (None), so every flow
        that never reaches an active workflow turn records nothing. Uses a real
        WorkflowState because _make_ctx()'s MagicMock auto-creates attributes.
        """
        ctx = _make_ctx()
        ctx.workflow = WorkflowState()
        assert ctx.workflow.tool_call_recorder is None


# ── call-state resolver wiring (mcpdl004 REQ-005) ────────────────────────────


class TestCallStateResolverWiring:
    """The engine the orchestrator builds carries the recovery service; an injected
    engine still wins, and construction itself performs no control I/O."""

    def test_engine_built_by_the_orchestrator_carries_the_resolver(self) -> None:
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        engine = orch._workflow_adapter._workflow_engine
        resolver = engine._call_state_resolver
        assert isinstance(resolver, McpCallRecoveryService)
        assert resolver._configs is ctx.cfg.mcp.mcp_servers
        # No client exists until the first lookup: construction is not a request.
        assert resolver._clients == {}

    def test_injected_engine_still_wins(self) -> None:
        ctx = _make_ctx()
        injected = MagicMock()
        orch = _make_orchestrator(ctx, workflow_engine=injected)
        assert orch._workflow_adapter._workflow_engine is injected

    def test_lazy_lookup_defers_until_services_are_wired(self) -> None:
        """The lookup is deferred because `services` and the tool registry may not
        exist yet at construction (mcpdl004 REQ-005)."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        resolver = orch._workflow_adapter._workflow_engine._call_state_resolver
        registry = MagicMock()
        registry.resolve.side_effect = lambda tool: (
            "git" if tool == "git__remote_update" else None
        )
        ctx.services.runtime_tools = registry
        assert resolver._server_for_tool("git__remote_update") == "git"
        assert resolver._server_for_tool("unknown__tool") is None

        # A context whose services are not built yet cannot resolve anything.
        ctx2 = _make_ctx()
        ctx2.services = None
        orch2 = _make_orchestrator(ctx2)
        resolver2 = orch2._workflow_adapter._workflow_engine._call_state_resolver
        assert resolver2._server_for_tool("git__remote_update") is None


# ── entry-work failure is not retried (AC-5) ─────────────────────────────────


class TestEntryWorkFailureIsNotRetried:
    """A turn-entry failure halts immediately: no retries, no attempts row (AC-5)."""

    @pytest.mark.asyncio
    async def test_entry_failure_not_retried(self, tmp_path, monkeypatch) -> None:
        """HistoryCompressionError from the prepared step halts without retrying."""
        from agent.workflow.state_store import StateStore
        from agent.workflow.workflow_engine import WorkflowEngine
        from db.config import DbConfig
        from db.create_schema import create_workflow_schema

        db_path = str(tmp_path / "entry_workflow.sqlite")
        rag_path = str(tmp_path / "entry_rag.sqlite")
        session_path = str(tmp_path / "entry_session.sqlite")

        cfg = DbConfig(
            rag_db_path=rag_path,
            session_db_path=session_path,
            workflow_db_path=db_path,
        )
        create_workflow_schema(db_config=cfg)

        class TempStateStore(StateStore):
            def __init__(
                self,
                *,
                db_config: DbConfig,
                capacity: RevalidationTracker | None = None,
            ) -> None:
                # Orchestrator passes the MagicMock context config; pin this store
                # to the temp workflow DB this test created.
                super().__init__(db_config=cfg, capacity=capacity)

        monkeypatch.setattr("agent.orchestrator.StateStore", TempStateStore)
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.WorkflowEngine", WorkflowEngine
        )
        ctx = _make_ctx()
        _wire_entry_services(ctx)
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.classify_and_inject_mode", AsyncMock()
        )

        on_error = MagicMock()
        orch = _make_orchestrator(ctx, on_error=on_error)

        async def _raise_history_error(*, boundary: object) -> None:
            raise HistoryCompressionError("context compression failed")

        orch._conversation_manager.handle_history_compression = _raise_history_error

        stages = [
            StageDefinition(id="plan", timeout_sec=5, retryable=False),
            StageDefinition(id="execute", timeout_sec=60, retryable=True),
            StageDefinition(id="verify", timeout_sec=5, retryable=False),
        ]
        policy = RetryPolicy(max_attempts=3, retry_wait_sec=0, retry_on=("exception",))
        orch._workflow_def = WorkflowDef(
            name="default", version="1.0.0", stages=stages, retry_policy=policy
        )
        orch._workflow_adapter._workflow_engine._wdef = orch._workflow_def

        with (
            patch.object(
                orch._workflow_adapter,
                "_activate_workflow",
                side_effect=lambda ctx_obj, task: None,
            ),
            patch.object(
                orch._workflow_adapter,
                "deactivate_workflow",
                side_effect=lambda ctx_obj: None,
            ),
        ):
            await orch._workflow_adapter.execute_turn(
                "boom entry", 0.0, "", boundary=ctx.boundary
            )

        # No retry loop touched the entry step: zero attempts rows were written.
        attempts = orch._state_store._db.fetchall("SELECT COUNT(*) AS n FROM attempts")
        assert int(attempts[0]["n"]) == 0

        # At most one user row exists and the halt surfaced via on_error.
        user_msgs = [m for m in ctx.conv.history if m.get("role") == "user"]
        assert len(user_msgs) <= 1
        assert on_error.call_count == 1
        assert isinstance(on_error.call_args[0][0], WorkflowHaltError)
        statuses = orch._state_store._db.fetchall("SELECT status FROM tasks")
        assert statuses[0]["status"] == "halted"

    @pytest.mark.asyncio
    async def test_prep_failure_halted_write_error_does_not_replace_the_halt(
        self, tmp_path, monkeypatch, caplog
    ) -> None:
        """A DB error from the prep-failure halted write is logged and the halt still routes."""
        import logging
        import sqlite3

        from agent.workflow.state_store import StateStore
        from agent.workflow.workflow_engine import WorkflowEngine
        from db.config import DbConfig
        from db.create_schema import create_workflow_schema

        cfg = DbConfig(
            rag_db_path=str(tmp_path / "rag.sqlite"),
            session_db_path=str(tmp_path / "session.sqlite"),
            workflow_db_path=str(tmp_path / "workflow.sqlite"),
        )
        create_workflow_schema(db_config=cfg)

        class FailingHaltStore(StateStore):
            def __init__(
                self,
                *,
                db_config: DbConfig,
                capacity: RevalidationTracker | None = None,
            ) -> None:
                super().__init__(db_config=cfg, capacity=capacity)

            def update_task_status(self, task_id: str, status: str, *args, **kwargs):
                if status == "halted":
                    raise sqlite3.OperationalError("database is locked")
                return super().update_task_status(task_id, status, *args, **kwargs)

        monkeypatch.setattr("agent.orchestrator.StateStore", FailingHaltStore)
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.WorkflowEngine", WorkflowEngine
        )
        ctx = _make_ctx()
        _wire_entry_services(ctx)
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.classify_and_inject_mode", AsyncMock()
        )

        on_error = MagicMock()
        orch = _make_orchestrator(ctx, on_error=on_error)

        async def _raise_history_error(*, boundary: object) -> None:
            raise HistoryCompressionError("context compression failed")

        orch._conversation_manager.handle_history_compression = _raise_history_error

        stages = [
            StageDefinition(id="plan", timeout_sec=5, retryable=False),
            StageDefinition(id="execute", timeout_sec=60, retryable=True),
            StageDefinition(id="verify", timeout_sec=5, retryable=False),
        ]
        policy = RetryPolicy(max_attempts=3, retry_wait_sec=0, retry_on=("exception",))
        orch._workflow_def = WorkflowDef(
            name="default", version="1.0.0", stages=stages, retry_policy=policy
        )
        orch._workflow_adapter._workflow_engine._wdef = orch._workflow_def

        with (
            caplog.at_level(logging.ERROR, logger="agent.workflow_engine_adapter"),
            patch.object(
                orch._workflow_adapter,
                "_activate_workflow",
                side_effect=lambda ctx_obj, task: None,
            ),
            patch.object(
                orch._workflow_adapter,
                "deactivate_workflow",
                side_effect=lambda ctx_obj: None,
            ),
        ):
            _answer, error_kind, _partial = await orch._workflow_adapter.execute_turn(
                "boom entry", 0.0, "", boundary=ctx.boundary
            )

        # The halt routed: typed kind, handler ran, cause chain reaches the prep failure.
        assert error_kind == "workflow_halted"
        assert on_error.call_count == 1
        halt = on_error.call_args[0][0]
        assert isinstance(halt, WorkflowHaltError)
        assert isinstance(halt.__cause__, HistoryCompressionError)
        # The write failure is logged by the guard (not the exit-status writer's message).
        assert any("after turn-entry failure" in r.getMessage() for r in caplog.records)


# ── entry work runs outside the execute-stage timeout (AC-4 / REQ-006) ────────


class TestEntryWorkOutsideStageTimeout:
    """Turn-entry preparation is not bounded by the execute stage's timeout."""

    @pytest.mark.asyncio
    async def test_entry_longer_than_stage_timeout_still_completes(
        self, tmp_path, monkeypatch
    ) -> None:
        """Entry work exceeding the stage timeout completes the turn (no timeout)."""
        from agent.workflow.state_store import StateStore
        from agent.workflow.workflow_engine import WorkflowEngine
        from db.config import DbConfig
        from db.create_schema import create_workflow_schema

        db_path = str(tmp_path / "timeout_workflow.sqlite")
        rag_path = str(tmp_path / "timeout_rag.sqlite")
        session_path = str(tmp_path / "timeout_session.sqlite")

        cfg = DbConfig(
            rag_db_path=rag_path,
            session_db_path=session_path,
            workflow_db_path=db_path,
        )
        create_workflow_schema(db_config=cfg)

        class TempStateStore(StateStore):
            def __init__(
                self,
                *,
                db_config: DbConfig,
                capacity: RevalidationTracker | None = None,
            ) -> None:
                # Orchestrator passes the MagicMock context config; pin this store
                # to the temp workflow DB this test created.
                super().__init__(db_config=cfg, capacity=capacity)

        monkeypatch.setattr("agent.orchestrator.StateStore", TempStateStore)
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.WorkflowEngine", WorkflowEngine
        )
        ctx = _make_ctx()
        _wire_entry_services(ctx)
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.classify_and_inject_mode", AsyncMock()
        )
        # execute_turn() does not call emit_turn_start(); set the attempt id so the
        # real LLM half has a non-empty workflow context.
        ctx.turn.current_turn_id = "turn-test"

        orch = _make_orchestrator(ctx)

        async def _slow_compress(*, boundary: object) -> None:
            # Entry work takes longer than the execute stage timeout below.
            await asyncio.sleep(0.3)

        orch._conversation_manager.handle_history_compression = _slow_compress

        async def _instant_stream(*_args: object, **_kwargs: object) -> LLMResponse:
            return LLMResponse(
                message=LLMMessage(role="assistant", content="ok"),
                finish_reason="stop",
            )

        ctx.services_required.llm.stream = _instant_stream

        stages = [
            StageDefinition(id="plan", timeout_sec=5, retryable=False),
            StageDefinition(id="execute", timeout_sec=1, retryable=True),
            StageDefinition(id="verify", timeout_sec=5, retryable=False),
        ]
        policy = RetryPolicy(max_attempts=3, retry_wait_sec=0, retry_on=("exception",))
        orch._workflow_def = WorkflowDef(
            name="default", version="1.0.0", stages=stages, retry_policy=policy
        )
        orch._workflow_adapter._workflow_engine._wdef = orch._workflow_def

        def _fake_activate(ctx_obj, task):
            ctx_obj.workflow.current_task_id = task.task_id
            ctx_obj.workflow.workflow_id = task.workflow_id
            ctx_obj.workflow.active = True

        def _fake_deactivate(ctx_obj):
            ctx_obj.workflow.active = False
            ctx_obj.workflow.current_task_id = None
            ctx_obj.workflow.workflow_id = None

        with (
            patch.object(
                orch._workflow_adapter, "_activate_workflow", side_effect=_fake_activate
            ),
            patch.object(
                orch._workflow_adapter,
                "deactivate_workflow",
                side_effect=_fake_deactivate,
            ),
        ):
            # Turn-entry completion must not raise even though entry (0.3s) >
            # execute-stage timeout (0.1s): entry work is outside the stage timeout.
            await orch._workflow_adapter.execute_turn(
                "slow entry", 0.0, "", boundary=ctx.boundary
            )

        statuses = orch._state_store._db.fetchall("SELECT status FROM tasks")
        assert statuses[0]["status"] == "completed"

    @pytest.mark.asyncio
    async def test_llm_stage_still_bounded_by_timeout(
        self, tmp_path, monkeypatch
    ) -> None:
        """A slow LLM stage still raises WorkflowTimeoutError inside the engine."""
        from agent.workflow.state_store import StateStore
        from agent.workflow.workflow_engine import WorkflowEngine
        from db.config import DbConfig
        from db.create_schema import create_workflow_schema

        db_path = str(tmp_path / "llm_timeout_workflow.sqlite")
        rag_path = str(tmp_path / "llm_timeout_rag.sqlite")
        session_path = str(tmp_path / "llm_timeout_session.sqlite")

        cfg = DbConfig(
            rag_db_path=rag_path,
            session_db_path=session_path,
            workflow_db_path=db_path,
        )
        create_workflow_schema(db_config=cfg)

        class TempStateStore(StateStore):
            def __init__(
                self,
                *,
                db_config: DbConfig,
                capacity: RevalidationTracker | None = None,
            ) -> None:
                # Orchestrator passes the MagicMock context config; pin this store
                # to the temp workflow DB this test created.
                super().__init__(db_config=cfg, capacity=capacity)

        monkeypatch.setattr("agent.orchestrator.StateStore", TempStateStore)
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.WorkflowEngine", WorkflowEngine
        )
        ctx = _make_ctx()
        _wire_entry_services(ctx)
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.classify_and_inject_mode", AsyncMock()
        )
        ctx.turn.current_turn_id = "turn-test"

        async def _slow_stream(*_args: object, **_kwargs: object) -> LLMResponse:
            await asyncio.sleep(1.2)
            return LLMResponse(
                message=LLMMessage(role="assistant", content="ok"),
                finish_reason="stop",
            )

        ctx.services_required.llm.stream = _slow_stream

        on_error = MagicMock()
        orch = _make_orchestrator(ctx, on_error=on_error)
        stages = [
            StageDefinition(id="plan", timeout_sec=5, retryable=False),
            StageDefinition(id="execute", timeout_sec=1, retryable=True),
            StageDefinition(id="verify", timeout_sec=5, retryable=False),
        ]
        policy = RetryPolicy(max_attempts=3, retry_wait_sec=0, retry_on=("exception",))
        orch._workflow_def = WorkflowDef(
            name="default", version="1.0.0", stages=stages, retry_policy=policy
        )
        orch._workflow_adapter._workflow_engine._wdef = orch._workflow_def

        def _fake_activate(ctx_obj, task):
            ctx_obj.workflow.current_task_id = task.task_id
            ctx_obj.workflow.workflow_id = task.workflow_id
            ctx_obj.workflow.active = True

        def _fake_deactivate(ctx_obj):
            ctx_obj.workflow.active = False
            ctx_obj.workflow.current_task_id = None
            ctx_obj.workflow.workflow_id = None

        with (
            patch.object(
                orch._workflow_adapter, "_activate_workflow", side_effect=_fake_activate
            ),
            patch.object(
                orch._workflow_adapter,
                "deactivate_workflow",
                side_effect=_fake_deactivate,
            ),
        ):
            # execute_turn handles the timeout internally and returns normally.
            await orch._workflow_adapter.execute_turn(
                "slow llm", 0.0, "", boundary=ctx.boundary
            )

        assert on_error.call_count == 1
        assert isinstance(on_error.call_args[0][0], WorkflowTimeoutError)


class TestHandleTurnLLMTransportError:
    @pytest.mark.asyncio
    async def test_partial_completion_not_in_conversation_history(self) -> None:
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="PREMATURE_EOF", partial_text="partial answer")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        incomplete = [
            m for m in ctx.conv.history if "[INCOMPLETE" in m.get("content", "")
        ]
        assert len(incomplete) == 0, (
            "Incomplete output must not pollute conversation history"
        )

    @pytest.mark.asyncio
    async def test_partial_completion_saved_to_diagnostic_channel(self) -> None:
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="PREMATURE_EOF", partial_text="partial answer")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        orch._diagnostic_store.save.assert_called_once()
        # DiagnosticStore.save(session_id, kind, content)
        saved_content = orch._diagnostic_store.save.call_args[0][2]
        assert "partial answer" in saved_content
        assert "[INCOMPLETE: PREMATURE_EOF]" in saved_content

    @pytest.mark.asyncio
    async def test_partial_completion_increments_stat(self) -> None:
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="PREMATURE_EOF", partial_text="some output")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        assert ctx.stats.stat_partial_completions == 1

    @pytest.mark.asyncio
    async def test_prestream_error_stores_diagnostic_not_pop(self) -> None:
        """Pre-stream errors store a diagnostic entry; user message stays in history."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="CONNECT_ERROR", partial_text="")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        user_msgs = [m for m in ctx.conv.history if m.get("role") == "user"]
        assert len(user_msgs) == 1
        orch._diagnostic_store.save.assert_called()

    @pytest.mark.asyncio
    async def test_on_error_called_for_partial_completion(self) -> None:
        ctx = _make_ctx()
        on_error = MagicMock()
        orch = _make_orchestrator(ctx, on_error=on_error)
        err = _make_err(kind="PREMATURE_EOF", partial_text="partial")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        on_error.assert_called_once_with(err)

    @pytest.mark.asyncio
    async def test_on_error_called_for_prestream_failure(self) -> None:
        ctx = _make_ctx()
        on_error = MagicMock()
        orch = _make_orchestrator(ctx, on_error=on_error)
        err = _make_err(kind="CONNECT_ERROR", partial_text="")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        on_error.assert_called_once_with(err)

    @pytest.mark.asyncio
    async def test_audit_client_turn_end_written_on_success(self) -> None:
        ctx = _make_ctx()
        ctx.audit = attach_audit(ctx)
        orch = _make_orchestrator(ctx)

        with patch.object(
            orch._llm_executor,
            "handle_llm_turn",
            AsyncMock(return_value=TurnResult(action="continue", answer="answer")),
        ):
            await orch.handle_turn("hello")

        assert ctx.audit.events

    @pytest.mark.asyncio
    async def test_audit_client_turn_end_written_on_partial_error(self) -> None:
        ctx = _make_ctx()
        ctx.audit = attach_audit(ctx)
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="PREMATURE_EOF", partial_text="partial")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        assert ctx.audit.events

    @pytest.mark.asyncio
    async def test_turn_end_event_has_partial_completion_true_on_partial_error(
        self,
    ) -> None:
        """turn_end audit event must have partial_completion=True when LLM transport error has partial_text."""
        ctx = _make_ctx()
        ctx.audit = attach_audit(ctx)
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="PREMATURE_EOF", partial_text="partial")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        assert ctx.audit.events
        event_dict = dataclasses.asdict(
            next(e for e in ctx.audit.events if e.event_type == "turn_end")
        )
        assert event_dict["details_json"]["partial_completion"] == "true"

    @pytest.mark.asyncio
    async def test_turn_end_event_has_partial_completion_false_on_non_partial_error(
        self,
    ) -> None:
        """turn_end audit event must have partial_completion=False when LLM transport error has no partial_text."""
        ctx = _make_ctx()
        ctx.audit = attach_audit(ctx)
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="HTTP_500", partial_text="")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        assert ctx.audit.events
        event_dict = dataclasses.asdict(
            next(e for e in ctx.audit.events if e.event_type == "turn_end")
        )
        assert event_dict["details_json"]["partial_completion"] == "false"

    @pytest.mark.asyncio
    async def test_read_timeout_with_partial_increments_stat(self) -> None:
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="READ_TIMEOUT", partial_text="chunk text")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        assert ctx.stats.stat_partial_completions == 1
        call_args = orch._diagnostic_store.save.call_args_list
        assert any("llm_transport_error" in str(a) for a in call_args)

    @pytest.mark.asyncio
    async def test_http_retryable_prestream_saves_mid_turn_diagnostic(self) -> None:
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="HTTP_STATUS_RETRYABLE", retryable=True, partial_text="")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        assert ctx.stats.stat_partial_completions == 0
        call_args = orch._diagnostic_store.save.call_args_list
        assert any("mid_turn_error" in str(a) for a in call_args)

    @pytest.mark.asyncio
    async def test_http_fatal_with_status_code_saves_diagnostic(self) -> None:
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = LLMTransportError(
            kind="HTTP_STATUS_FATAL",
            phase="pre_stream",
            url="http://llm-test",
            status_code=503,
            partial_text="",
        )

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        assert ctx.stats.stat_partial_completions == 0
        orch._diagnostic_store.save.assert_called()

    @pytest.mark.asyncio
    async def test_malformed_sse_with_partial_saves_llm_transport_diagnostic(
        self,
    ) -> None:
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="MALFORMED_SSE_FRAME", partial_text="partial frame")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        assert ctx.stats.stat_partial_completions == 1
        saved_content = orch._diagnostic_store.save.call_args[0][2]
        assert "[INCOMPLETE: MALFORMED_SSE_FRAME]" in saved_content

    @pytest.mark.asyncio
    async def test_prestream_error_not_saved_as_assistant_message(self) -> None:
        """Pre-stream LLM transport errors must not be saved as assistant messages."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="CONNECT_ERROR", partial_text="")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        # session.save should NOT be called with "assistant" role for transport errors
        assistant_saves = [
            call
            for call in ctx.session.save.call_args_list
            if call[0][0] == "assistant"
        ]
        assert len(assistant_saves) == 0, (
            "Transport error summary must not be saved as assistant message"
        )

    @pytest.mark.asyncio
    async def test_partial_completion_not_saved_as_assistant_message(self) -> None:
        """Partial completion LLM errors must not be saved as assistant messages."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="PREMATURE_EOF", partial_text="partial answer")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        # session.save should NOT be called with "assistant" role for partial completions
        assistant_saves = [
            call
            for call in ctx.session.save.call_args_list
            if call[0][0] == "assistant"
        ]
        assert len(assistant_saves) == 0, (
            "Partial completion must not be saved as assistant message"
        )

    @pytest.mark.asyncio
    async def test_success_still_saved_as_assistant_message(self) -> None:
        """Successful LLM responses should still be saved as assistant messages."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        with patch.object(
            orch._llm_executor,
            "handle_llm_turn",
            AsyncMock(return_value=TurnResult(action="continue", answer="hello")),
        ):
            await orch.handle_turn("hello")

        # SEQ-09: the final-answer persist routes through the turn boundary, not
        # a standalone ctx.session.save (AC-001). The boundary also persists the
        # user row first; assert the assistant row is among its saves.
        assistant_calls = [
            c
            for c in ctx.boundary.save.call_args_list
            if c.args == ("assistant", "hello")
        ]
        assert len(assistant_calls) == 1

    @pytest.mark.asyncio
    async def test_turn_end_partial_completion_true_on_partial_error(self) -> None:
        """partial_completion=True when LLM transport error has partial text."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="PREMATURE_EOF", partial_text="partial text here")

        captured = attach_audit(ctx).events

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("test message")

        turn_end_events = [
            dataclasses.asdict(s) for s in captured if s.event_type == "turn_end"
        ]
        assert turn_end_events, "No turn_end event captured"
        assert turn_end_events[0]["details_json"]["partial_completion"] == "true"

    @pytest.mark.asyncio
    async def test_turn_end_partial_completion_false_on_full_error(self) -> None:
        """partial_completion=False when LLM transport error has no partial text."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="CONNECT_ERROR", partial_text="")

        captured = attach_audit(ctx).events

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("test message")

        turn_end_events = [
            dataclasses.asdict(s) for s in captured if s.event_type == "turn_end"
        ]
        assert turn_end_events, "No turn_end event captured"
        assert turn_end_events[0]["details_json"]["partial_completion"] == "false"

    @pytest.mark.asyncio
    async def test_fetch_messages_excludes_transport_diagnostics(self) -> None:
        """Transport errors must not be saved to the messages table."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="CONNECT_ERROR", partial_text="")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("test message")

        assistant_saves = [
            call
            for call in ctx.session.save.call_args_list
            if call[0][0] == "assistant"
        ]
        assert len(assistant_saves) == 0, (
            "Transport error must not write to messages table"
        )


class TestTurnEndBracket:
    """Witnesses the Orchestrator ``_execute_turn`` bracket: exactly one ``turn_end``
    on every exit path, turn-relative ``elapsed_ms``, and completed teardown
    (REQ-001, REQ-002, REQ-004)."""

    @staticmethod
    def _install_audit_capture(ctx: Any) -> list[str]:
        captured = attach_audit(ctx).events
        return captured

    @staticmethod
    def _turn_end_events(captured: list[str]) -> list[dict]:
        return [dataclasses.asdict(s) for s in captured if s.event_type == "turn_end"]

    @pytest.mark.asyncio
    async def test_success_emits_single_turn_end_with_turn_relative_elapsed(
        self,
    ) -> None:
        # Case A: success. One turn_end; fields populated; elapsed is turn-relative.
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        captured = self._install_audit_capture(ctx)

        with patch.object(
            orch._llm_executor,
            "handle_llm_turn",
            AsyncMock(return_value=TurnResult(action="continue", answer="ok")),
        ):
            await orch.handle_turn("hello")

        events = self._turn_end_events(captured)
        assert len(events) == 1, f"expected one turn_end, got {len(events)}"
        ev = events[0]
        assert ev["details_json"]["error_kind"] == ""
        assert ev["details_json"]["partial_completion"] == "false"
        assert ev["task_id"], "task_id must be set during the turn"
        assert ev["workflow_id"], "workflow_id must be set at init"
        assert 0 <= float(ev["details_json"]["elapsed_ms"]) < 5000, (
            "elapsed_ms must be turn-relative"
        )
        assert ctx.workflow.active is False, "workflow must be deactivated at teardown"

    @pytest.mark.asyncio
    async def test_soft_partial_error_emits_single_turn_end_with_fields(self) -> None:
        # Case C: soft LLM transport error with partial text.
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="PREMATURE_EOF", partial_text="partial text here")
        captured = self._install_audit_capture(ctx)

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("test message")

        events = self._turn_end_events(captured)
        assert len(events) == 1
        ev = events[0]
        assert ev["details_json"]["error_kind"] == "PREMATURE_EOF"
        assert ev["details_json"]["partial_completion"] == "true"
        assert ctx.workflow.active is False

    @pytest.mark.asyncio
    async def test_halt_emits_single_turn_end_and_invokes_on_error(self) -> None:
        # Case halt: WorkflowHaltError surfaces via on_error; one turn_end emitted.
        ctx = _make_ctx()
        on_error = MagicMock()
        orch = _make_orchestrator(ctx, on_error=on_error)
        captured = self._install_audit_capture(ctx)

        engine = orch._workflow_adapter._workflow_engine

        async def _raise_halt(task, plan_fn, execute_fn, verify_fn) -> None:
            raise WorkflowHaltError("stage halted")

        engine.run = AsyncMock(side_effect=_raise_halt)
        await orch.handle_turn("hello")

        events = self._turn_end_events(captured)
        assert len(events) == 1
        # AC-4 (wfretry001): the turn-end audit carries the typed halt kind.
        assert events[0]["details_json"]["error_kind"] == "workflow_halted"
        on_error.assert_called_once()
        assert isinstance(on_error.call_args[0][0], WorkflowHaltError)
        assert ctx.workflow.active is False

    @pytest.mark.asyncio
    async def test_escaping_exception_emits_single_turn_end_then_reraises(
        self,
    ) -> None:
        # Case G: a non-halt exception escapes; one turn_end with the class name.
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        captured = self._install_audit_capture(ctx)

        engine = orch._workflow_adapter._workflow_engine

        async def _raise_runtime(task, plan_fn, execute_fn, verify_fn) -> None:
            raise RuntimeError("boom")

        engine.run = AsyncMock(side_effect=_raise_runtime)

        with pytest.raises(RuntimeError):
            await orch.handle_turn("hello")

        events = self._turn_end_events(captured)
        assert len(events) == 1
        assert events[0]["details_json"]["error_kind"] == "RuntimeError"
        assert ctx.turn.current_turn_id is None, "turn id cleared at teardown"
        assert ctx.workflow.active is False

    @pytest.mark.asyncio
    async def test_cancelled_emits_single_turn_end_and_clears_turn_id(self) -> None:
        # Case E: CancelledError at a stage boundary; one turn_end, turn id cleared.
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        captured = self._install_audit_capture(ctx)

        engine = orch._workflow_adapter._workflow_engine

        async def _raise_cancel(task, plan_fn, execute_fn, verify_fn) -> None:
            raise asyncio.CancelledError()

        engine.run = AsyncMock(side_effect=_raise_cancel)

        with pytest.raises(asyncio.CancelledError):
            await orch.handle_turn("hello")

        events = self._turn_end_events(captured)
        assert len(events) == 1
        assert events[0]["details_json"]["error_kind"] == "CancelledError"
        assert ctx.turn.current_turn_id is None
        assert ctx.workflow.active is False

    @pytest.mark.asyncio
    async def test_failure_before_activate_emits_single_turn_end(self) -> None:
        # Failure raised before activation completes: one turn_end, teardown ran.
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        captured = self._install_audit_capture(ctx)

        def _raise_activate(*args: Any, **kwargs: Any) -> None:
            raise RuntimeError("activate failed")

        with patch.object(
            orch._workflow_adapter, "_activate_workflow", side_effect=_raise_activate
        ):
            with pytest.raises(RuntimeError):
                await orch.handle_turn("hello")

        events = self._turn_end_events(captured)
        assert len(events) == 1
        assert events[0]["details_json"]["error_kind"] == "RuntimeError"
        assert ctx.workflow.active is False

    @pytest.mark.asyncio
    async def test_non_persistence_exception_after_commit_records_is_partial(
        self,
    ) -> None:
        # A non-sqlite3.Error escaping after a committed write is compensated via
        # rollback_partial_turn(); with no partial text, partial_completion is False
        # and was_compensated is True (REQ-001). The combined signal is gone.
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        captured = self._install_audit_capture(ctx)

        boundary = _persistence_boundary_mock()
        boundary.rollback_partial_turn = AsyncMock(return_value=True)
        ctx.session.turn_boundary = AsyncMock(return_value=boundary)

        engine = orch._workflow_adapter._workflow_engine

        async def _raise_runtime(task, plan_fn, execute_fn, verify_fn) -> None:
            raise RuntimeError("boom")

        engine.run = AsyncMock(side_effect=_raise_runtime)

        with pytest.raises(RuntimeError):
            await orch.handle_turn("hello")

        events = self._turn_end_events(captured)
        assert len(events) == 1
        assert events[0]["details_json"]["error_kind"] == "RuntimeError"
        assert events[0]["details_json"]["partial_completion"] == "false"
        assert events[0]["details_json"]["was_compensated"] == "true"

    @pytest.mark.asyncio
    async def test_cancelled_turn_after_commit_reports_compensation_without_partial_text(
        self,
    ) -> None:
        # A committed write followed by an escaping CancelledError reports
        # was_compensated true and partial_completion false: partial text reaches
        # the audit only through the adapter's typed flag (REQ-001, REQ-002).
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        captured = self._install_audit_capture(ctx)

        boundary = _persistence_boundary_mock()
        boundary.rollback_partial_turn = AsyncMock(return_value=True)
        ctx.session.turn_boundary = AsyncMock(return_value=boundary)

        engine = orch._workflow_adapter._workflow_engine

        async def _raise_partial(task, plan_fn, execute_fn, verify_fn) -> None:
            raise asyncio.CancelledError()

        engine.run = AsyncMock(side_effect=_raise_partial)

        with pytest.raises(asyncio.CancelledError):
            await orch.handle_turn("hello")

        events = self._turn_end_events(captured)
        assert len(events) == 1
        assert events[0]["details_json"]["error_kind"] == "CancelledError"
        assert events[0]["details_json"]["partial_completion"] == "false"
        assert events[0]["details_json"]["was_compensated"] == "true"

    @pytest.mark.asyncio
    async def test_non_persistence_exception_without_commit_keeps_is_partial_false(
        self,
    ) -> None:
        # Nothing committed: rollback_partial_turn returns False, so is_partial
        # stays False even for a plain escaping exception (REQ-004).
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        captured = self._install_audit_capture(ctx)

        boundary = _persistence_boundary_mock()
        boundary.rollback_partial_turn = AsyncMock(return_value=False)
        ctx.session.turn_boundary = AsyncMock(return_value=boundary)

        engine = orch._workflow_adapter._workflow_engine

        async def _raise_runtime(task, plan_fn, execute_fn, verify_fn) -> None:
            raise RuntimeError("boom")

        engine.run = AsyncMock(side_effect=_raise_runtime)

        with pytest.raises(RuntimeError):
            await orch.handle_turn("hello")

        events = self._turn_end_events(captured)
        assert len(events) == 1
        assert events[0]["details_json"]["partial_completion"] == "false"

    @pytest.mark.asyncio
    async def test_refused_turn_end_append_clears_turn_id(self) -> None:
        # Case H: refused turn_end append (REQ-001). The real emitter is used so the
        # finally-clear runs; the typed refusal propagates unchanged (REQ-002).
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        engine = orch._workflow_adapter._workflow_engine

        async def _raise_runtime(task, plan_fn, execute_fn, verify_fn) -> None:
            raise RuntimeError("boom")

        engine.run = AsyncMock(side_effect=_raise_runtime)

        with patch(
            "agent.audit_event_emitter.append_event",
            side_effect=AuditUnavailableError("refused"),
        ):
            with pytest.raises(RuntimeError):
                await orch.handle_turn("hello")

        assert ctx.turn.current_turn_id is None, "turn id cleared on the refused path"

    @pytest.mark.asyncio
    async def test_refused_turn_end_append_reported_and_turn_id_cleared(
        self, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Case I: refused turn_end append is warned, not re-raised; on_error receives
        # the typed refusal; turn id cleared; transition usable afterwards (REQ-002,
        # REQ-003).
        ctx = _make_ctx()
        on_error = MagicMock()
        orch = _make_orchestrator(ctx, on_error=on_error)

        # The project Logger sets propagate=False, so caplog needs it re-enabled for
        # this module's logger.
        monkeypatch.setattr(logging.getLogger("agent.orchestrator"), "propagate", True)

        engine = orch._workflow_adapter._workflow_engine

        async def _raise_runtime(task, plan_fn, execute_fn, verify_fn) -> None:
            raise RuntimeError("boom")

        engine.run = AsyncMock(side_effect=_raise_runtime)

        with patch(
            "agent.audit_event_emitter.append_event",
            side_effect=AuditUnavailableError("refused"),
        ):
            with pytest.raises(RuntimeError):
                await orch.handle_turn("hello")

        assert "turn_end audit refused" in caplog.text
        on_error.assert_called_once()
        assert isinstance(on_error.call_args[0][0], AuditUnavailableError)
        assert ctx.turn.current_turn_id is None, "turn id cleared on the refused path"
        # REQ-003: the transition guard sees no active turn after the refused append.
        assert orch.workflow_status()["tracking"] == "enabled"


# ── _handle_llm_turn: optional wait/turn callbacks ───────────────────────────


class TestHandleLlmTurnOptionalCallbacks:
    """Characterization tests for _handle_llm_turn's optional callback invocations.

    These callbacks (on_llm_wait_start/end, on_turn_start/end) previously had no
    test coverage at all — none of the existing tests configure them.
    """

    @pytest.mark.asyncio
    async def test_wait_and_turn_callbacks_invoked_on_success(self) -> None:
        ctx = _make_ctx()
        on_turn_start = MagicMock()
        on_turn_end = MagicMock()
        on_llm_wait_start = AsyncMock()
        on_llm_wait_end = MagicMock()
        orch = Orchestrator(
            ctx,
            on_turn_start=on_turn_start,
            on_turn_end=on_turn_end,
            on_llm_wait_start=on_llm_wait_start,
            on_llm_wait_end=on_llm_wait_end,
        )
        orch._diagnostic_store = MagicMock()
        ctx.diagnostics = orch._diagnostic_store

        mock_runner = AsyncMock()
        mock_runner.run.return_value = TurnResult(action="continue", answer="ok")
        with patch("agent.llm_turn_executor.LLMTurnRunner", return_value=mock_runner):
            await orch.handle_turn("hello")

        on_llm_wait_start.assert_called_once()
        on_turn_start.assert_called_once()
        on_llm_wait_end.assert_called_once()
        on_turn_end.assert_called_once()

    @pytest.mark.asyncio
    async def test_wait_end_error_and_turn_end_invoked_when_run_returns_exception(
        self,
    ) -> None:
        """Covers the in-try `result.exception is not None` branch (run() caught the
        error internally and returned it on the TurnResult), distinct from the
        `except LLMTransportError` branch exercised by other tests in this file.
        """
        ctx = _make_ctx()
        on_error = MagicMock()
        on_turn_end = MagicMock()
        on_llm_wait_end = MagicMock()
        err = _make_err(kind="CONNECT_ERROR", partial_text="")
        orch = Orchestrator(
            ctx,
            on_error=on_error,
            on_turn_end=on_turn_end,
            on_llm_wait_end=on_llm_wait_end,
        )
        orch._diagnostic_store = MagicMock()
        ctx.diagnostics = orch._diagnostic_store

        mock_runner = AsyncMock()
        mock_runner.run.return_value = TurnResult(
            action="fail",
            answer="",
            exception=err,
            persist_as_assistant=False,
        )
        with patch("agent.llm_turn_executor.LLMTurnRunner", return_value=mock_runner):
            await orch.handle_turn("hello")

        on_error.assert_called_once_with(err)
        on_llm_wait_end.assert_called_once()
        on_turn_end.assert_called_once()

    @pytest.mark.asyncio
    async def test_wait_end_invoked_in_except_branch(self) -> None:
        """Covers the `except LLMTransportError` branch's on_llm_wait_end call,
        reached when run() itself raises (rather than returning a TurnResult
        with exception set)."""
        ctx = _make_ctx()
        on_llm_wait_end = MagicMock()
        err = _make_err(kind="CONNECT_ERROR", partial_text="")
        orch = Orchestrator(ctx, on_llm_wait_end=on_llm_wait_end)
        orch._diagnostic_store = MagicMock()
        ctx.diagnostics = orch._diagnostic_store

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        on_llm_wait_end.assert_called_once()


# ── _run_turn: tool-continuation LLMTransportError ───────────────────────────


class TestRunTurnLLMTransportError:
    @pytest.mark.asyncio
    async def test_transport_error_on_tool_continuation_stores_in_diagnostic(
        self,
    ) -> None:
        """Tool-continuation LLM errors go to diagnostic channel; history not modified."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        tool_calls = [
            {"id": "tc1", "function": {"name": "test_tool", "arguments": "{}"}}
        ]
        first_response = LLMResponse(
            message=LLMMessage(
                role="assistant",
                content=None,
                tool_calls=tool_calls,
            ),
            finish_reason="tool_calls",
        )
        err = _make_err(kind="CONNECT_ERROR", partial_text="")
        call_count = 0

        async def _mock_stream(*_args: object, **_kwargs: object) -> LLMResponse:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return first_response
            raise err

        ctx.services_required.llm.stream = _mock_stream

        with patch("agent.llm_turn_runner.execute_all_tool_calls", AsyncMock()):
            result = await orch._llm_executor.handle_llm_turn(
                "http://llm-test",
                workflow_id="wf-test",
                task_id="task-test",
                stage_id="execute",
                attempt_id="att-test",
                boundary=ctx.boundary,
            )

        assert "CONNECT_ERROR" in result.answer
        synthetic = [
            m for m in ctx.conv.history if m.get("name") == "llm_transport_error"
        ]
        assert len(synthetic) == 0
        ctx.diagnostics.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_transport_error_on_first_turn_stores_in_diagnostic(self) -> None:
        """First-turn LLM errors go to diagnostic channel; no synthetic history entry."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="CONNECT_ERROR", partial_text="")

        async def _mock_stream(*_args: object, **_kwargs: object) -> dict:
            raise err

        ctx.services_required.llm.stream = _mock_stream

        result = await orch._llm_executor.handle_llm_turn(
            "http://llm-test",
            workflow_id="wf-test",
            task_id="task-test",
            stage_id="execute",
            attempt_id="att-test",
            boundary=ctx.boundary,
        )
        assert "CONNECT_ERROR" in result.answer
        synthetic = [
            m for m in ctx.conv.history if m.get("name") == "llm_transport_error"
        ]
        assert len(synthetic) == 0
        ctx.diagnostics.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_tool_continuation_fail_stores_in_diagnostic(self) -> None:
        """Tool-continuation LLM errors are stored in diagnostic channel only."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        tool_calls = [
            {"id": "tc1", "function": {"name": "test_tool", "arguments": "{}"}}
        ]
        first_response = LLMResponse(
            message=LLMMessage(
                role="assistant",
                content=None,
                tool_calls=tool_calls,
            ),
            finish_reason="tool_calls",
        )
        err = _make_err(kind="HEARTBEAT_TIMEOUT", partial_text="")
        call_count = 0

        async def _mock_stream(*_args: object, **_kwargs: object) -> LLMResponse:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return first_response
            raise err

        ctx.services_required.llm.stream = _mock_stream

        with patch("agent.llm_turn_runner.execute_all_tool_calls", AsyncMock()):
            result = await orch._llm_executor.handle_llm_turn(
                "http://llm-test",
                workflow_id="wf-test",
                task_id="task-test",
                stage_id="execute",
                attempt_id="att-test",
                boundary=ctx.boundary,
            )

        assert result.action == "fail"
        assert "HEARTBEAT_TIMEOUT" in result.answer
        ctx.diagnostics.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_read_timeout_on_first_turn_stores_in_diagnostic(self) -> None:
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        err = _make_err(kind="READ_TIMEOUT", partial_text="")

        async def _mock_stream(*_args: object, **_kwargs: object) -> dict:
            raise err

        ctx.services_required.llm.stream = _mock_stream

        result = await orch._llm_executor.handle_llm_turn(
            "http://llm-test",
            workflow_id="wf-test",
            task_id="task-test",
            stage_id="execute",
            attempt_id="att-test",
            boundary=ctx.boundary,
        )
        assert "READ_TIMEOUT" in result.answer
        ctx.diagnostics.save.assert_called_once()


# ── _run_turn: normal completion (is_done=True) ──────────────────────────────


class TestRunTurnNormalCompletion:
    @pytest.mark.asyncio
    async def test_run_turn_returns_content_on_stop(self) -> None:
        # finish_reason="stop" → is_done=True → _finalize_answer() → content を返す
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        stop_response = LLMResponse(
            message=LLMMessage(
                role="assistant",
                content="hello world",
                tool_calls=None,
            ),
            finish_reason="stop",
        )

        async def _mock_stream(*_args: object, **_kwargs: object) -> LLMResponse:
            return stop_response

        ctx.services_required.llm.stream = _mock_stream

        result = await orch._llm_executor.handle_llm_turn(
            "http://llm-test",
            workflow_id="wf-test",
            task_id="task-test",
            stage_id="execute",
            attempt_id="att-test",
            boundary=ctx.boundary,
        )

        assert result.answer == "hello world"
        assistant_msgs = [m for m in ctx.conv.history if m.get("role") == "assistant"]
        assert len(assistant_msgs) == 1

    @pytest.mark.asyncio
    async def test_run_turn_returns_empty_string_on_none_content(self) -> None:
        # content が None の場合は空文字列を返す
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        stop_response = LLMResponse(
            message=LLMMessage(
                role="assistant",
                content=None,
                tool_calls=None,
            ),
            finish_reason="stop",
        )

        async def _mock_stream(*_args: object, **_kwargs: object) -> LLMResponse:
            return stop_response

        ctx.services_required.llm.stream = _mock_stream

        result = await orch._llm_executor.handle_llm_turn(
            "http://llm-test",
            workflow_id="wf-test",
            task_id="task-test",
            stage_id="execute",
            attempt_id="att-test",
            boundary=ctx.boundary,
        )

        assert result.answer == ""


# ── Orchestrator helper unit tests ────────────────────────────────────────────


class TestToolLoopGuardHelpers:
    """Tests for ToolLoopGuard public API (previously tested via Orchestrator delegates)."""

    def test_update_consecutive_errors_increments_when_all_fail(self) -> None:
        result = ToolLoopGuard.update_errors(0, 3, 3)
        assert result == 1

    def test_update_consecutive_errors_maintains_on_partial_failure(self) -> None:
        result = ToolLoopGuard.update_errors(2, 1, 3)
        assert result == 2

    def test_update_consecutive_errors_resets_when_no_errors(self) -> None:
        result = ToolLoopGuard.update_errors(2, 0, 3)
        assert result == 0

    def test_check_consecutive_error_limit_below_max_returns_none(self) -> None:
        ctx = _make_ctx()
        ctx.cfg.tool.tool_error_max_consecutive = 3
        assert ToolLoopGuard(ctx).check_error_limit(2) is None

    def test_check_consecutive_error_limit_at_max_returns_message(self) -> None:
        ctx = _make_ctx()
        ctx.cfg.tool.tool_error_max_consecutive = 3
        result = ToolLoopGuard(ctx).check_error_limit(3)
        assert result is not None
        assert "consecutive" in result

    def test_check_consecutive_error_limit_disabled_returns_none(self) -> None:
        ctx = _make_ctx()
        ctx.cfg.tool.tool_error_max_consecutive = 0
        assert ToolLoopGuard(ctx).check_error_limit(999) is None

    def test_check_all_tool_guards_returns_none_when_no_guards_hit(self) -> None:
        ctx = _make_ctx()
        ctx.cfg.tool.tool_dedup_max_repeats = 3
        ctx.cfg.tool.tool_cycle_detect_window = 0
        ctx.cfg.tool.tool_error_retry_max = 0
        msg = MagicMock()
        msg.__getitem__ = lambda self, k: [] if k == "tool_calls" else None
        msg.get = lambda k, d=None: [] if k == "tool_calls" else d
        result = ToolLoopGuard(ctx).check_all({}, [], [], set(), msg)
        assert result is None

    def test_check_all_tool_guards_returns_on_cycle_guard_hit(self) -> None:
        ctx = _make_ctx()
        ctx.cfg.tool.tool_dedup_max_repeats = 10
        ctx.cfg.tool.tool_cycle_detect_window = 1  # detect after 1 repeat
        ctx.cfg.tool.tool_error_retry_max = 0
        tool_calls = [{"function": {"name": "my_tool", "arguments": "{}"}}]
        msg: dict = {"role": "assistant", "content": None, "tool_calls": tool_calls}

        fingerprints: list[str] = []
        result1 = ToolLoopGuard(ctx).check_all({}, fingerprints, [], set(), msg)
        assert result1 is None
        assert len(fingerprints) == 1

        # Second call with the same message → cycle guard fires
        result2 = ToolLoopGuard(ctx).check_all({}, fingerprints, [], set(), msg)
        assert result2 is not None
        assert "cycle" in result2.lower() or "cyclic" in result2.lower()

    def test_check_all_tool_guards_returns_on_dedup_guard_hit(self) -> None:
        ctx = _make_ctx()
        ctx.cfg.tool.tool_dedup_max_repeats = 1  # fire on first repeat
        ctx.cfg.tool.tool_cycle_detect_window = 0
        ctx.cfg.tool.tool_error_retry_max = 0
        import hashlib

        tool_calls = [{"function": {"name": "my_tool", "arguments": "{}"}}]
        msg: dict = {"role": "assistant", "content": None, "tool_calls": tool_calls}

        key = hashlib.md5(b"my_tool:{}", usedforsecurity=False).hexdigest()
        seen: dict[str, int] = {key: 1}

        result = ToolLoopGuard(ctx).check_all(seen, [], [], set(), msg)
        assert result is not None
        assert "repeated" in result.lower() or "duplicate" in result.lower()


# ── no approval stage ─────────────────────────────────────────────────────────


class TestNoApprovalStage:
    """The workflow has no approval stage: turns complete without operator action."""

    @pytest.mark.asyncio
    async def test_consecutive_turns_complete_without_operator_action(self) -> None:
        on_error = MagicMock()
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx, on_error=on_error)
        process = AsyncMock(return_value=("ok", None, False))

        with patch.object(orch._workflow_adapter, "_run_execute_stage", new=process):
            await orch.handle_turn("write a file")
            await orch.handle_turn("write another file")

        # Both turns reached the turn processor: nothing blocked the second one.
        assert process.await_count == 2
        for call in on_error.call_args_list:
            assert "approval" not in str(call[0][0]).lower()


# ── allowed_tools override ────────────────────────────────────────────────────


class TestAllowedToolsOverride:
    def test_allowed_tools_stored_on_init(self) -> None:
        ctx = _make_ctx()
        orch = Orchestrator(ctx, allowed_tools=["read_text_file"])
        assert orch._allowed_tools == ["read_text_file"]

    def test_allowed_tools_none_by_default(self) -> None:
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        assert orch._allowed_tools is None

    @pytest.mark.asyncio
    async def test_allowed_tools_override_applied_during_turn(self) -> None:
        """ctx.cfg.tool.allowed_tools is overridden to the instance list during the execute stage."""
        ctx = _make_ctx()
        ctx.cfg.tool.allowed_tools = []
        captured: list[list[str]] = []

        async def _capture_allowed(*_: object, **__: object) -> None:
            captured.append(list(ctx.cfg.tool.allowed_tools))

        orch = Orchestrator(ctx, allowed_tools=["search_web"])
        with patch.object(
            orch._conversation_manager,
            "handle_memory_injection",
            side_effect=_capture_allowed,
        ):
            with patch.object(
                orch._llm_executor,
                "handle_llm_turn",
                AsyncMock(return_value=TurnResult(action="continue", answer="ok")),
            ):
                await orch.handle_turn("test")

        assert captured == [["search_web"]]

    @pytest.mark.asyncio
    async def test_original_allowed_tools_restored_after_turn(self) -> None:
        """ctx.cfg.tool.allowed_tools is restored to its original value after the turn."""
        ctx = _make_ctx()
        ctx.cfg.tool.allowed_tools = ["write_file"]
        orch = Orchestrator(ctx, allowed_tools=["search_web"])
        with patch.object(
            orch._conversation_manager, "handle_memory_injection", AsyncMock()
        ):
            with patch.object(
                orch._llm_executor,
                "handle_llm_turn",
                AsyncMock(return_value=TurnResult(action="continue", answer="ok")),
            ):
                await orch.handle_turn("test")
        assert ctx.cfg.tool.allowed_tools == ["write_file"]

    @pytest.mark.asyncio
    async def test_allowed_tools_none_leaves_config_unchanged(self) -> None:
        """When allowed_tools=None, ctx.cfg.tool.allowed_tools is not touched."""
        ctx = _make_ctx()
        ctx.cfg.tool.allowed_tools = ["read_text_file"]
        orch = _make_orchestrator(ctx)  # no allowed_tools override
        with patch.object(
            orch._conversation_manager, "handle_memory_injection", AsyncMock()
        ):
            with patch.object(
                orch._llm_executor,
                "handle_llm_turn",
                AsyncMock(return_value=TurnResult(action="continue", answer="ok")),
            ):
                await orch.handle_turn("test")
        assert ctx.cfg.tool.allowed_tools == ["read_text_file"]

    @pytest.mark.asyncio
    async def test_original_config_restored_even_on_error(self) -> None:
        """ctx.cfg.tool.allowed_tools is restored, and the halt is observable via
        on_error, when the workflow engine halts the turn after retries are
        exhausted."""
        ctx = _make_ctx()
        ctx.cfg.tool.allowed_tools = []
        on_error = MagicMock()
        orch = Orchestrator(ctx, allowed_tools=["search_web"], on_error=on_error)
        orch._diagnostic_store = MagicMock()

        async def _raise(*_: object, **__: object) -> None:
            raise RuntimeError("unexpected error")

        with patch.object(
            orch._conversation_manager, "handle_memory_injection", side_effect=_raise
        ):
            await orch.handle_turn("test")

        assert ctx.cfg.tool.allowed_tools == []
        assert ctx.workflow.active is False
        on_error.assert_called_once()
        (halt_exc,), _ = on_error.call_args
        assert isinstance(halt_exc, WorkflowHaltError)
        assert isinstance(halt_exc.__cause__, RuntimeError)


class TestHandleHistoryCompressionPersist:
    """Tests for _handle_history_compression persist behavior."""

    @pytest.mark.asyncio
    async def test_compress_persists_when_compressed(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.hist_mgr.compress = AsyncMock(
            return_value=(
                [
                    {"role": "system", "content": "[Conversation summary]"},
                    {"role": "user", "content": "new"},
                ],
                CompressResult(
                    compressed_count=2, protected_count=0, summary_added=True
                ),
            )
        )
        orch = Orchestrator(ctx)
        await orch._conversation_manager.handle_history_compression(
            boundary=ctx.boundary
        )
        ctx.boundary.replace_messages.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_compress_no_persist_when_noop(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.hist_mgr.compress = AsyncMock(
            return_value=(
                [{"role": "user", "content": "unchanged"}],
                CompressResult(
                    compressed_count=0, protected_count=0, summary_added=False
                ),
            )
        )
        orch = Orchestrator(ctx)
        await orch._conversation_manager.handle_history_compression(
            boundary=ctx.boundary
        )
        ctx.boundary.replace_messages.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_compress_persists_on_fallback_truncation(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.hist_mgr.compress = AsyncMock(
            return_value=(
                [{"role": "user", "content": "remaining"}],
                CompressResult(
                    compressed_count=3,
                    protected_count=0,
                    summary_added=False,
                    is_fallback=True,
                ),
            )
        )
        orch = Orchestrator(ctx)
        await orch._conversation_manager.handle_history_compression(
            boundary=ctx.boundary
        )
        ctx.boundary.replace_messages.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_compress_passes_full_history_to_replace_messages(
        self,
    ) -> None:
        """replace_messages() receives full history; ephemeral/memory-injected filtering
        is handled by _clear_previous_turn_ephemeral_messages() before every turn."""
        ctx = _make_ctx()
        kept = {"role": "user", "content": "hello"}
        ephemeral_msg = {"role": "system", "content": "hint", "_ephemeral": True}
        memory_injected_msg = {
            "role": "system",
            "content": "mem",
            "_memory_injected": True,
        }
        ctx.services_required.hist_mgr.compress = AsyncMock(
            return_value=(
                [kept, ephemeral_msg, memory_injected_msg],
                CompressResult(
                    compressed_count=1, protected_count=0, summary_added=False
                ),
            )
        )
        orch = Orchestrator(ctx)
        await orch._conversation_manager.handle_history_compression(
            boundary=ctx.boundary
        )
        saved = ctx.boundary.replace_messages.call_args[0][0]
        assert len(saved) == 3
        assert saved[0] == kept
        assert saved[1] == ephemeral_msg
        assert saved[2] == memory_injected_msg


class TestInitWorkflowTaskResumeReuse:
    """Tests for Orchestrator._init_workflow_task() resume/reuse behavior."""

    def test_resume_reuses_existing_task_not_creates_duplicate(self) -> None:
        """Resuming a workflow task must call get_task_by_id(), not create_task()."""
        from unittest.mock import MagicMock, patch

        existing_task = MagicMock()
        existing_task.task_id = "existing-task-id"
        existing_task.workflow_id = "existing-wf-id"

        store = MagicMock()
        store.get_task_by_id.return_value = existing_task

        ctx = _make_ctx()

        with (
            patch("agent.orchestrator.StateStore"),
            patch("agent.workflow_engine_adapter.audit_workflow_start"),
        ):
            orch = Orchestrator(ctx)
            orch._workflow_def = MagicMock(version="test-v1")
            workflow_id, task = orch._workflow_adapter._init_workflow_task(
                ctx, "test-session", existing_task_id="existing-task-id", store=store
            )
            assert workflow_id == "existing-wf-id"
            assert task.task_id == "existing-task-id"
            store.create_task.assert_not_called()

    def test_resume_does_not_call_audit_workflow_start_for_existing_task(self) -> None:
        """When resuming an existing task, audit_workflow_start should NOT be called again."""
        from unittest.mock import MagicMock, patch

        existing_task = MagicMock()
        existing_task.task_id = "existing-task-id"
        existing_task.workflow_id = "existing-wf-id"

        store = MagicMock()
        store.get_task_by_id.return_value = existing_task

        ctx = _make_ctx()

        with (
            patch("agent.orchestrator.StateStore"),
            patch("agent.workflow_engine_adapter.audit_workflow_start") as mock_audit,
        ):
            orch = Orchestrator(ctx)
            orch._workflow_def = MagicMock(version="test-v1")
            orch._workflow_adapter._init_workflow_task(
                ctx, "test-session", existing_task_id="existing-task-id", store=store
            )
            mock_audit.assert_not_called()

    def test_resume_rejects_halted_task(self) -> None:
        """A task whose persisted status is 'halted' must not be silently resumed."""
        from unittest.mock import MagicMock, patch

        halted_task = MagicMock()
        halted_task.task_id = "halted-task-id"
        halted_task.workflow_id = "halted-wf-id"
        halted_task.status = "halted"

        store = MagicMock()
        store.get_task_by_id.return_value = halted_task

        ctx = _make_ctx()

        with (
            patch("agent.orchestrator.StateStore"),
            patch("agent.workflow_engine_adapter.audit_workflow_start"),
        ):
            orch = Orchestrator(ctx)
            orch._workflow_def = MagicMock(version="test-v1")
            with pytest.raises(RuntimeError, match="halted"):
                orch._workflow_adapter._init_workflow_task(
                    ctx, "test-session", existing_task_id="halted-task-id", store=store
                )
            store.create_task.assert_not_called()

    def test_reconciled_failed_task_is_not_halt_blocked(self) -> None:
        """wfaudit007 REQ-005: a recovery-reconciled 'failed' task stays reusable.

        The halt guard trips only on 'halted'; a task reconciled to 'failed'
        by startup recovery must not be treated as resumable-halted.
        """
        from unittest.mock import MagicMock, patch

        failed_task = MagicMock()
        failed_task.task_id = "failed-task-id"
        failed_task.workflow_id = "failed-wf-id"
        failed_task.status = "failed"

        store = MagicMock()
        store.get_task_by_id.return_value = failed_task

        ctx = _make_ctx()

        with (
            patch("agent.orchestrator.StateStore"),
            patch("agent.workflow_engine_adapter.audit_workflow_start"),
        ):
            orch = Orchestrator(ctx)
            orch._workflow_def = MagicMock(version="test-v1")
            workflow_id, task = orch._workflow_adapter._init_workflow_task(
                ctx, "test-session", existing_task_id="failed-task-id", store=store
            )
            assert workflow_id == "failed-wf-id"
            assert task.task_id == "failed-task-id"
            store.create_task.assert_not_called()


class TestClearPreviousTurnEphemeralMessages:
    """Direct unit coverage for Orchestrator._clear_previous_turn_ephemeral_messages()."""

    def test_removes_ephemeral_and_memory_injected_messages(
        self,
    ) -> None:
        ctx = _make_ctx()
        ctx.conv.history = [
            {"role": "system", "content": "kept"},
            {"role": "system", "content": "eph", "_ephemeral": True},
            {"role": "system", "content": "mem", "_memory_injected": True},
        ]
        orch = _make_orchestrator(ctx)
        orch._conversation_manager.clear_previous_turn_ephemeral_messages()
        assert ctx.conv.history == [{"role": "system", "content": "kept"}]

    def test_non_ephemeral_messages_preserved(self) -> None:
        """Non-ephemeral user/assistant/system messages must survive unchanged."""
        ctx = _make_ctx()
        ctx.conv.history = [
            {"role": "system", "content": "You are helpful."},
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "hi there"},
        ]
        orch = _make_orchestrator(ctx)
        orch._conversation_manager.clear_previous_turn_ephemeral_messages()
        assert len(ctx.conv.history) == 3
        assert ctx.conv.history[0] == {"role": "system", "content": "You are helpful."}
        assert ctx.conv.history[1] == {"role": "user", "content": "hello"}
        assert ctx.conv.history[2] == {"role": "assistant", "content": "hi there"}

    def test_empty_history_is_noop(self) -> None:
        """An empty conversation history must remain empty after clearing."""
        ctx = _make_ctx()
        ctx.conv.history = []
        orch = _make_orchestrator(ctx)
        orch._conversation_manager.clear_previous_turn_ephemeral_messages()
        assert ctx.conv.history == []

    def test_mixed_ephemeral_and_non_ephemeral_in_same_message_removed(self) -> None:
        """A message carrying both an ephemeral key AND a non-ephemeral role
        value must be removed — ephemeral key takes priority regardless of role."""
        ctx = _make_ctx()
        ctx.conv.history = [
            {"role": "user", "content": "eph-user", "_ephemeral": True},
            {"role": "assistant", "content": "eph-assist", "_memory_injected": True},
            {"role": "system", "content": "kept"},
        ]
        orch = _make_orchestrator(ctx)
        orch._conversation_manager.clear_previous_turn_ephemeral_messages()
        assert ctx.conv.history == [{"role": "system", "content": "kept"}]


class TestHistoryConstructionRoutedThroughAppendMessage:
    """Regression coverage for plans/20260726-093008_plan.md: the three
    history-construction call sites in orchestrator.py --
    the per-turn injection step, _append_user_message(), and
    _sync_system_prompt()'s insert branch -- route through
    ConversationState.append_message() / message_schema.validate_message()
    instead of raw ctx.conv.history.append()/.insert() calls, and produce the
    same message content as before for well-formed input.
    """

    @pytest.mark.asyncio
    async def test_append_user_message_appends_unchanged_via_append_message(
        self,
    ) -> None:
        ctx = _make_ctx()
        ctx.conv.system_prompt_content = ""  # skip system-prompt sync noise
        orch = _make_orchestrator(ctx)

        await orch._conversation_manager.append_user_message(
            "hello there", boundary=ctx.boundary
        )

        assert ctx.conv.history == [{"role": "user", "content": "hello there"}]

    def test_sync_system_prompt_insert_branch_inserts_unchanged(self) -> None:
        ctx = _make_ctx()
        ctx.conv.system_prompt_content = "You are a helpful assistant."
        ctx.conv.history = [{"role": "user", "content": "hi"}]
        orch = _make_orchestrator(ctx)

        orch._conversation_manager.sync_system_prompt()

        assert ctx.conv.history[0] == {
            "role": "system",
            "content": "You are a helpful assistant.",
        }
        assert ctx.conv.history[1] == {"role": "user", "content": "hi"}

    def test_sync_system_prompt_insert_branch_drops_message_on_validation_failure(
        self,
    ) -> None:
        """If validate_message() ever rejects the constructed system message,
        _sync_system_prompt() must log and skip the insert rather than
        inserting an unvalidated message."""
        ctx = _make_ctx()
        ctx.conv.system_prompt_content = "You are a helpful assistant."
        ctx.conv.history = [{"role": "user", "content": "hi"}]
        orch = _make_orchestrator(ctx)

        with patch(
            "agent.conversation_state_manager.validate_message",
            return_value=ValidationResult(False, "forced failure"),
        ):
            orch._conversation_manager.sync_system_prompt()

        assert ctx.conv.history == [{"role": "user", "content": "hi"}]


class TestFirstTurnTaskIdentity:
    """REQ-004/REQ-005: the title task is created with the session target captured
    at creation, visible inside the task, and grouped by type in the monitor."""

    @staticmethod
    def _orch_with_recording_first_turn(
        ctx: MagicMock, seen: list[Any]
    ) -> Orchestrator:
        async def _first_turn(line: str) -> None:
            seen.append(current_task_target())

        orch = Orchestrator(ctx, on_first_turn=_first_turn)
        orch._diagnostic_store = MagicMock()
        ctx.diagnostics = orch._diagnostic_store
        return orch

    @pytest.mark.asyncio
    async def test_title_task_sees_the_target_captured_at_creation(self) -> None:
        ctx = _make_ctx()
        ctx.conv.system_prompt_content = ""
        ctx.stats.stat_turns = 0  # the append makes it turn 1 and spawns the task
        ctx.turn.background_tasks = set()
        ctx.session.capture_target.return_value = SessionTarget(12, 3)
        seen: list[Any] = []
        orch = self._orch_with_recording_first_turn(ctx, seen)

        await orch._conversation_manager.append_user_message(
            "hello", boundary=ctx.boundary
        )
        # A transition lands before the task runs: it must still see the old target.
        ctx.session.capture_target.return_value = SessionTarget(99, 4)
        await asyncio.gather(*list(ctx.turn.background_tasks))

        assert seen == [SessionTarget(12, 3)]
        assert current_task_target() is None  # the binding did not leak to the caller

    @pytest.mark.asyncio
    async def test_title_task_failure_is_grouped_under_its_type(self) -> None:
        ctx = _make_ctx()
        ctx.conv.system_prompt_content = ""
        ctx.stats.stat_turns = 0
        ctx.turn.background_tasks = set()
        ctx.session.capture_target.return_value = SessionTarget(12, 3)

        async def _failing(line: str) -> None:
            raise RuntimeError("secret title reason")

        orch = Orchestrator(ctx, on_first_turn=_failing)
        orch._diagnostic_store = MagicMock()
        ctx.diagnostics = orch._diagnostic_store

        await orch._conversation_manager.append_user_message(
            "hello", boundary=ctx.boundary
        )
        await asyncio.gather(*list(ctx.turn.background_tasks), return_exceptions=True)
        await asyncio.sleep(0)  # let the done callbacks run

        assert orch._bg_task_monitor.get_consecutive_failures("session_title") == 1
        assert orch._bg_task_monitor.get_consecutive_failures("_failing") == 0


class TestDiscardAndLogConsecutiveFailures:
    """Locks in BG_FAILURE_THRESHOLD's log-level-only effect and the
    reset-on-success / reset-on-cancellation behavior of
    BgTaskMonitor.on_task_done's terminal-state handling."""

    @pytest.mark.asyncio
    async def test_four_consecutive_failures_each_log_via_warning(self) -> None:
        ctx = _make_ctx()
        ctx.turn = TurnState()
        orch = _make_orchestrator(ctx)

        with (
            patch("agent.bg_task_monitor.logger.warning") as mock_warning,
            patch("agent.bg_task_monitor.logger.error") as mock_error,
        ):
            for _ in range(4):
                task = await _await_raising("boom")
                orch._bg_task_monitor.on_task_done(task)

        assert orch._bg_task_monitor.get_consecutive_failures("test_bg_task") == 4
        # Only the first failure logs a warning; 2nd-4th are silent until threshold
        assert mock_warning.call_count == 1
        mock_error.assert_not_called()

    @pytest.mark.asyncio
    async def test_fifth_consecutive_failure_logs_via_error(self) -> None:
        ctx = _make_ctx()
        ctx.turn = TurnState()
        orch = _make_orchestrator(ctx)

        with (
            patch("agent.bg_task_monitor.logger.warning") as mock_warning,
            patch("agent.bg_task_monitor.logger.error") as mock_error,
        ):
            for _ in range(BG_FAILURE_THRESHOLD - 1):
                task = await _await_raising("boom")
                orch._bg_task_monitor.on_task_done(task)
            # 2nd-(N-1)th failures are silent (no logging)
            assert mock_warning.call_count == 1
            assert mock_error.call_count == 0
            task = await _await_raising("boom")
            orch._bg_task_monitor.on_task_done(task)

        assert (
            orch._bg_task_monitor.get_consecutive_failures("test_bg_task")
            == BG_FAILURE_THRESHOLD
        )
        # Only the first failure logged a warning; threshold failure logs error
        assert mock_warning.call_count == 1
        mock_error.assert_called_once()

    @pytest.mark.asyncio
    async def test_success_after_failures_resets_counter_to_zero(self) -> None:
        ctx = _make_ctx()
        ctx.turn = TurnState()
        orch = _make_orchestrator(ctx)

        for _ in range(3):
            task = await _await_raising("boom")
            orch._bg_task_monitor.on_task_done(task)
        assert orch._bg_task_monitor.get_consecutive_failures("test_bg_task") == 3

        success = await _successful()
        orch._bg_task_monitor.on_task_done(success)

        assert orch._bg_task_monitor.get_consecutive_failures("test_bg_task") == 0

    @pytest.mark.asyncio
    async def test_cancelled_error_after_failures_resets_counter_and_logs_nothing(
        self,
    ) -> None:
        ctx = _make_ctx()
        ctx.turn = TurnState()
        orch = _make_orchestrator(ctx)

        for _ in range(3):
            task = await _await_raising("boom")
            orch._bg_task_monitor.on_task_done(task)
        assert orch._bg_task_monitor.get_consecutive_failures("test_bg_task") == 3

        with (
            patch("agent.bg_task_monitor.logger.warning") as mock_warning,
            patch("agent.bg_task_monitor.logger.error") as mock_error,
        ):
            cancelled = await _make_cancelled("test_bg_task")
            orch._bg_task_monitor.on_task_done(cancelled)

        assert orch._bg_task_monitor.get_consecutive_failures("test_bg_task") == 0
        mock_warning.assert_not_called()
        mock_error.assert_not_called()

    @pytest.mark.asyncio
    async def test_threshold_reached_notifies_exactly_once_with_task_name(self) -> None:
        """_notify_bg_failure_threshold() must fire exactly once, at the failure
        that makes the counter == BG_FAILURE_THRESHOLD, and the notification
        message must include the task name."""
        on_error = MagicMock()
        ctx = _make_ctx()
        ctx.turn = TurnState()
        orch = _make_orchestrator(ctx, on_error=on_error)

        # First failure calls _on_error (not _notify_bg_failure_threshold) — skip it
        task = await _await_raising("boom", name="my_bg_task")
        orch._bg_task_monitor.on_task_done(task)
        assert on_error.call_count == 1
        on_error.reset_mock()

        # 2nd-(N-1)th failures are silent (no logging, no notifications)
        for _ in range(BG_FAILURE_THRESHOLD - 2):
            task = await _await_raising("boom", name="my_bg_task")
            orch._bg_task_monitor.on_task_done(task)

        # Nth failure (threshold) triggers _notify_bg_failure_threshold which calls _on_error
        task = await _await_raising("boom", name="my_bg_task")
        orch._bg_task_monitor.on_task_done(task)
        assert (
            orch._bg_task_monitor.get_consecutive_failures("my_bg_task")
            == BG_FAILURE_THRESHOLD
        )
        on_error.assert_called_once()
        err = on_error.call_args[0][0]
        assert "my_bg_task" in str(err)
        assert str(BG_FAILURE_THRESHOLD) in str(err)

        # A (N+1)th consecutive failure must not notify again (only == threshold, not >=).
        on_error.reset_mock()
        task = await _await_raising("boom", name="my_bg_task")
        orch._bg_task_monitor.on_task_done(task)
        on_error.assert_not_called()

    @pytest.mark.asyncio
    async def test_threshold_notification_falls_back_to_critical_log_on_error_raising(
        self,
    ) -> None:
        """If _on_error itself raises inside the threshold branch, the exception
        must be caught and logged via logger.critical, never propagated out of
        BgTaskMonitor.on_task_done()."""
        on_error = MagicMock(side_effect=RuntimeError("notification channel down"))
        ctx = _make_ctx()
        ctx.turn = TurnState()
        orch = _make_orchestrator(ctx, on_error=on_error)

        # First failure also calls _on_error — it will raise too (logged as ERROR)
        task = await _await_raising("boom", name="my_bg_task")
        orch._bg_task_monitor.on_task_done(task)

        with patch("agent.bg_task_monitor.logger.critical") as mock_critical:
            # 2nd-(N-1)th failures are silent
            for _ in range(BG_FAILURE_THRESHOLD - 2):
                task = await _await_raising("boom", name="my_bg_task")
                orch._bg_task_monitor.on_task_done(task)
            # Nth failure triggers _notify_bg_failure_threshold which calls _on_error
            task = await _await_raising("boom", name="my_bg_task")
            orch._bg_task_monitor.on_task_done(task)

        assert (
            orch._bg_task_monitor.get_consecutive_failures("my_bg_task")
            == BG_FAILURE_THRESHOLD
        )
        mock_critical.assert_called_once()
        assert "my_bg_task" in str(mock_critical.call_args)

    @pytest.mark.asyncio
    async def test_threshold_reached_with_pause_enabled_sets_pause_state(self) -> None:
        """When pause_on_critical_failure=True, reaching the threshold marks the
        offending task type as paused in _bg_pause_state."""
        ctx = _make_ctx()
        ctx.turn = TurnState()
        orch = _make_orchestrator(ctx, pause_on_critical_failure=True)

        # First failure does NOT set pause state (only calls _on_error)
        task = await _await_raising("boom", name="my_bg_task")
        orch._bg_task_monitor.on_task_done(task)
        assert orch._bg_task_monitor.bg_pause_state == {}

        # 2nd-(N-1)th failures are silent
        for _ in range(BG_FAILURE_THRESHOLD - 2):
            task = await _await_raising("boom", name="my_bg_task")
            orch._bg_task_monitor.on_task_done(task)

        # Nth failure triggers _notify_bg_failure_threshold which sets pause state
        task = await _await_raising("boom", name="my_bg_task")
        orch._bg_task_monitor.on_task_done(task)

        assert orch._bg_task_monitor.bg_pause_state == {"my_bg_task": True}

    @pytest.mark.asyncio
    async def test_threshold_reached_with_pause_disabled_leaves_pause_state_empty(
        self,
    ) -> None:
        """Default (pause_on_critical_failure=False) must not populate
        _bg_pause_state even after the threshold is reached."""
        ctx = _make_ctx()
        ctx.turn = TurnState()
        orch = _make_orchestrator(ctx)

        for _ in range(5):
            task = await _await_raising("boom", name="my_bg_task")
            orch._bg_task_monitor.on_task_done(task)

        assert orch._bg_task_monitor.bg_pause_state == {}


class TestHandleTurnPauseGuard:
    """Locks in the handle_turn() early-return guard added for the opt-in
    pause-on-critical-failure feature."""

    @pytest.mark.asyncio
    async def test_handle_turn_blocked_when_task_type_paused(self) -> None:
        on_error = MagicMock()
        ctx = _make_ctx()
        orch = _make_orchestrator(
            ctx, on_error=on_error, pause_on_critical_failure=True
        )
        orch._bg_task_monitor.bg_pause_state["my_bg_task"] = True

        await orch.handle_turn("do something")

        on_error.assert_called_once()
        err = on_error.call_args[0][0]
        assert isinstance(err, RuntimeError)
        assert "my_bg_task" in str(err)
        # LLM/workflow engine must not be invoked
        ctx.services_required.llm.assert_not_called()

    @pytest.mark.asyncio
    async def test_handle_turn_not_blocked_when_no_task_type_paused(self) -> None:
        on_error = MagicMock()
        ctx = _make_ctx()
        orch = _make_orchestrator(
            ctx, on_error=on_error, pause_on_critical_failure=True
        )
        orch._bg_task_monitor.bg_pause_state["my_bg_task"] = False

        with patch.object(
            orch._workflow_adapter,
            "_run_execute_stage",
            new=AsyncMock(return_value=("ok", None, False)),
        ):
            await orch.handle_turn("do something")

        for call in on_error.call_args_list:
            err = call[0][0]
            assert "paused due to repeated failures" not in str(err)


# ── _handle_workflow_engine: status preservation ──────────────────────────────


class TestHandleWorkflowEngineStatusPreservation:
    """Tests that _handle_workflow_engine does NOT overwrite terminal statuses
    already persisted by WorkflowEngine.run() when an exception occurs."""

    @pytest.mark.asyncio
    async def test_preserves_halted_status_via_halt_error(
        self, no_workflow_retry_wait: None
    ) -> None:
        """When WorkflowEngine.run() raises WorkflowHaltError after persisting 'halted',
        the finally block must NOT overwrite it."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        mock_store = MagicMock()
        mock_store.update_task_status = MagicMock()
        mock_store.close = MagicMock()

        async def _raise_halt(task, plan_fn, execute_fn, verify_fn):
            mock_store.update_task_status("task-1", "halted")
            raise WorkflowHaltError("halted")

        mock_engine = MagicMock()
        mock_engine.run = AsyncMock(side_effect=_raise_halt)

        with (
            patch.object(
                orch._workflow_adapter,
                "_init_workflow_task",
                return_value=("wf-1", MagicMock(task_id="task-1")),
            ),
            patch.object(orch._workflow_adapter, "_activate_workflow"),
            patch.object(orch._workflow_adapter, "deactivate_workflow"),
            patch("agent.orchestrator.StateStore", return_value=mock_store),
            patch(
                "agent.workflow_engine_adapter.WorkflowEngine", return_value=mock_engine
            ),
        ):
            await orch._workflow_adapter.execute_turn(
                "test line", time.time(), "", boundary=ctx.boundary
            )

        # The finally block should NOT have overwritten halted
        calls = [
            c
            for c in mock_store.update_task_status.call_args_list
            if c[0][1] != "halted"
        ]
        assert len(calls) == 0, (
            f"Unexpected status writes: {mock_store.update_task_status.call_args_list}"
        )

    @pytest.mark.asyncio
    async def test_preserves_halted_status_via_timeout_error(
        self, no_workflow_retry_wait: None
    ) -> None:
        """When WorkflowEngine.run() raises WorkflowTimeoutError after persisting 'halted',
        the finally block must NOT overwrite it."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        mock_store = MagicMock()
        mock_store.update_task_status = MagicMock()
        mock_store.close = MagicMock()

        async def _raise_timeout(task, plan_fn, execute_fn, verify_fn):
            mock_store.update_task_status("task-1", "halted")
            raise WorkflowTimeoutError("timeout")

        mock_engine = MagicMock()
        mock_engine.run = AsyncMock(side_effect=_raise_timeout)

        with (
            patch.object(
                orch._workflow_adapter,
                "_init_workflow_task",
                return_value=("wf-1", MagicMock(task_id="task-1")),
            ),
            patch.object(orch._workflow_adapter, "_activate_workflow"),
            patch.object(orch._workflow_adapter, "deactivate_workflow"),
            patch("agent.orchestrator.StateStore", return_value=mock_store),
            patch(
                "agent.workflow_engine_adapter.WorkflowEngine", return_value=mock_engine
            ),
        ):
            await orch._workflow_adapter.execute_turn(
                "test line", time.time(), "", boundary=ctx.boundary
            )

        # The finally block should NOT have overwritten halted
        calls = [
            c
            for c in mock_store.update_task_status.call_args_list
            if c[0][1] != "halted"
        ]
        assert len(calls) == 0, (
            f"Unexpected status writes: {mock_store.update_task_status.call_args_list}"
        )

    @pytest.mark.asyncio
    async def test_writes_completed_on_normal_success(
        self, tmp_path, monkeypatch
    ) -> None:
        """The engine is the sole writer of 'completed': a clean turn writes it exactly once."""

        async def execute_stage(
            *_a: object, **_k: object
        ) -> tuple[str, str | None, bool]:
            return ("answer", None, False)

        with _status_harness(
            tmp_path, monkeypatch=monkeypatch, execute_stage=execute_stage
        ) as (orch, store):
            await orch._workflow_adapter.execute_turn(
                "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
            )

        assert store.calls == ["running", "completed"]
        assert store.task_status() == "completed"

    @pytest.mark.asyncio
    async def test_execute_failure_returns_typed_tuple_without_adapter_status_write(
        self,
    ) -> None:
        """REQ-008 / AC-8 (wfretry001): a failed execute stage is not rescued here.

        The replaced run() awaits execute_fn, which now enters the engine as a typed
        stage failure (kind 'execute'); the 'failed' write is engine-owned, the
        adapter writes no status on this exit (writes are limited to cancellation),
        and it restores the outward typed tuple instead of the old completed-then-
        failed overwrite.
        """
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        mock_store = MagicMock()
        mock_store.update_task_status = MagicMock()
        mock_store.close = MagicMock()

        async def _execute_fail(task, plan_fn, execute_fn, verify_fn):
            await plan_fn()
            await execute_fn()
            await verify_fn()

        mock_engine = MagicMock()
        mock_engine.run = AsyncMock(side_effect=_execute_fail)

        with (
            patch.object(
                orch._workflow_adapter,
                "_init_workflow_task",
                return_value=("wf-1", MagicMock(task_id="task-1")),
            ),
            patch.object(orch._workflow_adapter, "_activate_workflow"),
            patch.object(orch._workflow_adapter, "deactivate_workflow"),
            patch.object(
                orch._workflow_adapter,
                "_run_execute_stage",
                new=AsyncMock(return_value=("ok", "execute", False)),
            ),
            patch("agent.orchestrator.StateStore", return_value=mock_store),
            patch(
                "agent.workflow_engine_adapter.WorkflowEngine", return_value=mock_engine
            ),
        ):
            orch._state_store = mock_store
            orch._workflow_adapter._state_store = mock_store
            result = await orch._workflow_adapter.execute_turn(
                "test line", time.time(), "", boundary=ctx.boundary
            )

        # The adapter must NOT write 'failed' on this exit — the engine owns it.
        mock_store.update_task_status.assert_not_called()
        assert result == ("ok", "execute", False)


class TestErrorKindPropagation:
    """Tests for error_kind derivation from TurnResult."""

    @pytest.mark.asyncio
    async def test_error_kind_derived_from_reason_on_guard_fail(self) -> None:
        """When guard triggers final-answer fallback that fails, error_kind uses result.reason."""
        ctx = _make_ctx()
        captured_events = attach_audit(ctx).events
        orch = _make_orchestrator(ctx)

        tool_calls = [{"id": "c1"}]
        tool_response = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": tool_calls},
            finish_reason="tool_calls",
        )
        final_response = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": [{"id": "c2"}]},
            finish_reason="tool_calls",
        )

        with (
            patch(
                "agent.llm_turn_runner.LLMTurnRunner._stream_llm",
                AsyncMock(return_value=tool_response),
            ),
            patch(
                "agent.llm_turn_runner.LLMTurnRunner._stream_llm_final_answer",
                AsyncMock(return_value=final_response),
            ),
            patch.object(ToolLoopGuard, "check_all", return_value="Blocked by guard"),
        ):
            await orch.handle_turn("hello")

        assert len(captured_events) > 0
        event_dict = dataclasses.asdict(captured_events[-1])
        assert event_dict["details_json"]["error_kind"] != ""
        assert "tool_loop_guard" in event_dict["details_json"]["error_kind"]

    @pytest.mark.asyncio
    async def test_error_kind_uses_action_when_no_reason(self) -> None:
        """When result.reason is empty, error_kind falls back to result.action."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        stop_response = LLMResponse(
            message=LLMMessage(role="assistant", content="ok", tool_calls=None),
            finish_reason="stop",
        )

        async def _mock_stream(*_args: object, **_kwargs: object) -> LLMResponse:
            return stop_response

        ctx.services_required.llm.stream = _mock_stream

        result = await orch._llm_executor.handle_llm_turn(
            "http://llm-test",
            workflow_id="wf-test",
            task_id="task-test",
            stage_id="execute",
            attempt_id="att-test",
            boundary=ctx.boundary,
        )

        assert result.action == "continue"
        assert result.answer == "ok"

    @pytest.mark.asyncio
    async def test_error_kind_propagates_through_handle_turn_on_transport_error(
        self,
    ) -> None:
        """LLMTransportError during handle_turn must propagate error_kind to audit logger."""
        ctx = _make_ctx()
        captured_events = attach_audit(ctx).events
        orch = _make_orchestrator(ctx)

        err = _make_err(kind="CONNECT_ERROR", partial_text="")

        ctx.services_required.llm.stream = AsyncMock(side_effect=err)
        await orch.handle_turn("hello")

        assert len(captured_events) > 0
        event_dict = dataclasses.asdict(captured_events[-1])
        assert event_dict["details_json"]["error_kind"].startswith("CONNECT_ERROR")


# ── Workflow load failure is fatal (ADR-001 Decision 4, ADR-004 INV-03) ───────


class TestWorkflowLoadFailureIsFatal:
    """A workflow definition that cannot be loaded stops Orchestrator
    construction; there is no fallback mode."""

    @pytest.mark.parametrize(
        "load_error",
        [
            WorkflowLoadError("invalid JSON: unexpected token"),
            FileNotFoundError("default.json is missing"),
        ],
    )
    def test_construction_raises_runtime_error_with_path_and_cause(
        self, load_error: Exception
    ) -> None:
        with patch("agent.orchestrator.WorkflowLoader") as loader_cls:
            loader_cls.return_value.load.side_effect = load_error
            with pytest.raises(RuntimeError) as excinfo:
                Orchestrator(_make_ctx())

        message = str(excinfo.value)
        assert "default.json" in message
        assert str(load_error) in message
        assert excinfo.value.__cause__ is load_error

    def test_no_workflow_engine_is_built_when_loading_fails(self) -> None:
        with (
            patch("agent.orchestrator.WorkflowLoader") as loader_cls,
            patch("agent.orchestrator.WorkflowEngine") as engine_cls,
        ):
            loader_cls.return_value.load.side_effect = WorkflowLoadError("bad")
            with pytest.raises(RuntimeError):
                Orchestrator(_make_ctx())

        engine_cls.assert_not_called()

    def test_startup_surfaces_the_construction_error(self) -> None:
        """The startup component initializer does not swallow the failure, so a
        broken workflow definition aborts startup like a failed preflight."""
        from agent.startup_component_init import ComponentInitializer

        initializer = ComponentInitializer(_make_ctx(), MagicMock())
        initializer._cmds = MagicMock()
        with (
            patch("agent.startup_component_init.init_tracer", return_value=None),
            patch("agent.orchestrator.WorkflowLoader") as loader_cls,
        ):
            loader_cls.return_value.load.side_effect = WorkflowLoadError("bad json")
            with pytest.raises(
                RuntimeError, match="Workflow definition failed to load"
            ):
                initializer._init_orchestrator()


class TestWorkflowStatus:
    """workflow_status() reports a loaded definition even between turns."""

    def test_enabled_when_idle_after_construction(self) -> None:
        ctx = _make_ctx()
        ctx.workflow.active = False
        orch = _make_orchestrator(ctx)

        assert orch.workflow_status() == {"tracking": "enabled"}

    def test_running_while_a_workflow_task_is_active(self) -> None:
        ctx = _make_ctx()
        ctx.workflow.active = True
        orch = _make_orchestrator(ctx)

        assert orch.workflow_status() == {"tracking": "running"}


# ── INV-02: centralized LlmTurnExecutor creation (ADR-014) ───────────────────


class TestSingleLlmTurnExecutorOwnership:
    """INV-02 regression (ADR-014): the Orchestrator centralizes LlmTurnExecutor
    creation — exactly one shared instance, held by no other component."""

    def test_orchestrator_creates_single_shared_llm_turn_executor(self) -> None:
        """The Orchestrator constructs a single LlmTurnExecutor and the workflow
        adapter shares that same instance rather than building its own."""
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)

        assert orch._llm_executor is not None
        assert isinstance(orch._llm_executor, LlmTurnExecutor)
        # Passed by reference to the adapter — no second instance is created.
        assert orch._workflow_adapter._llm_executor is orch._llm_executor

    def test_orchestrator_constructs_llm_executor_exactly_once(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Counting the LlmTurnExecutor constructions inside the Orchestrator
        proves there is exactly one — the INV-02 single-creation contract."""
        ctx = _make_ctx()
        real = LlmTurnExecutor
        constructions: list[LlmTurnExecutor] = []

        def counting_factory(*args: Any, **kwargs: Any) -> LlmTurnExecutor:
            instance = real(*args, **kwargs)
            constructions.append(instance)
            return instance

        monkeypatch.setattr("agent.orchestrator.LlmTurnExecutor", counting_factory)
        orch = _make_orchestrator(ctx)

        assert len(constructions) == 1
        assert constructions[0] is orch._llm_executor
        assert orch._workflow_adapter._llm_executor is orch._llm_executor


# ── INV-03: no server-side safety re-implementation (ADR-014) ────────────────


class TestNoServerSideSafetyReimplementation:
    """INV-03 regression (ADR-014): the Orchestrator/ToolExecutor layers do not
    import or re-define the MCP servers' technical safety entry points
    (`scripts/mcp_servers/tool_validators.py`) and keep delegating to the
    Agent-side boundary checks (`check_allowed_root()`, `check_allowed_repo()`,
    `RepositoryGateway`). Source-boundary scan; the automated gate for the
    invariant ADR-014 previously recorded as Manual Review only."""

    _AGENT_SIDE_MODULES: tuple[str, ...] = (
        "agent/orchestrator.py",
        "agent/llm_turn_executor.py",
        "agent/tool_runner.py",
        "agent/tool_preparation.py",
        "agent/tool_scheduler.py",
    )
    # Public and private helper entry points defined by the server-side validator
    # module; none may be re-defined in the Agent-side layers (ADR-014 INV-03).
    _SERVER_VALIDATOR_SYMBOLS: tuple[str, ...] = (
        "def register_validator",
        "def validate_tool_args",
        "def _assert_absolute_path",
        "def _assert_non_blank_str",
        "def _validate_git_commit",
        "def _validate_git_push",
        "def _validate_trigger_workflow",
        "def _validate_shell_run",
    )

    @staticmethod
    def _scripts_dir() -> Path:
        return Path(__file__).resolve().parents[2] / "scripts"

    @pytest.mark.parametrize("module", _AGENT_SIDE_MODULES)
    def test_no_server_validator_import_or_redefinition(self, module: str) -> None:
        src = (self._scripts_dir() / module).read_text(encoding="utf-8")
        assert "mcp_servers.tool_validators" not in src
        for symbol in self._SERVER_VALIDATOR_SYMBOLS:
            assert symbol not in src

    def test_agent_layers_delegate_to_boundary_checks(self) -> None:
        """Delegation side of INV-03: the Agent-side boundary checks stay the
        single implementation the execution path routes through."""
        scripts = self._scripts_dir()
        policy = (scripts / "agent/tool_policy.py").read_text(encoding="utf-8")
        assert "def check_allowed_root(" in policy
        assert "def check_allowed_repo(" in policy
        # check_preflight() calls both before any tool call proceeds.
        preflight = policy[policy.index("def check_preflight(") :]
        assert "check_allowed_root(cfg, tool_name, args, registry)" in preflight
        assert "check_allowed_repo(cfg, tool_name, args)" in preflight
        gateway = (scripts / "agent/repository_gateway.py").read_text(encoding="utf-8")
        assert "class RepositoryGateway" in gateway
        factory = (scripts / "agent/factory.py").read_text(encoding="utf-8")
        assert "RepositoryGateway(" in factory


# ── Task status per turn outcome (real WorkflowEngine + real StateStore) ──────


class _ProbeStateStore(StateStore):
    """StateStore on a temp workflow.sqlite that records every update_task_status call."""

    def __init__(self, db_path: str) -> None:
        self._db = SQLiteHelper(db_path=db_path)
        # The probe bypasses StateStore.__init__, so it must mirror the two fields the
        # store relies on for offloaded (worker-thread) calls: the connection is
        # cross-thread-capable and operations run behind the instance lock.
        self._op_lock = threading.Lock()
        self._db.open(write_mode=True, row_factory=True, check_same_thread=False)
        # The probe bypasses StateStore.__init__; create_task reads `_capacity`,
        # so the probe states it explicitly: None keeps task writes ungated.
        self._capacity = None
        self.calls: list[str] = []

    def update_task_status(self, task_id: str, status: str) -> None:
        self.calls.append(status)
        super().update_task_status(task_id, status)

    def task_status(self) -> str | None:
        rows = self._db.fetchall("SELECT status FROM tasks")
        return rows[0]["status"] if rows else None

    def attempt_rows(self) -> list[tuple[str, str, str | None]]:
        rows = self._db.fetchall("SELECT stage_id, status, error_kind FROM attempts")
        return [(r["stage_id"], r["status"], r["error_kind"]) for r in rows]


@contextmanager
def _status_harness(
    tmp_path: Path,
    *,
    monkeypatch: pytest.MonkeyPatch,
    execute_stage: Any,
    on_error: Any = None,
    max_attempts: int = 1,
    execute_timeout_sec: int = 5,
    execute_retryable: bool = True,
    store_cls: type[_ProbeStateStore] = _ProbeStateStore,
):
    """Real WorkflowEngine + real StateStore + real adapter on a temp workflow.sqlite.

    Restores the classes the autouse ``_patch_workflow_loader`` fixture patched, points the
    single shared StateStore at a temp DB, installs a real WorkflowDef, and drives the execute
    stage through a controlled ``_run_execute_stage`` replacement so no LLM service is required.
    """
    db_path = str(tmp_path / "workflow.sqlite")
    rag_path = str(tmp_path / "rag.sqlite")
    session_path = str(tmp_path / "session.sqlite")

    cfg = DbConfig(
        rag_db_path=rag_path,
        session_db_path=session_path,
        workflow_db_path=db_path,
    )
    create_workflow_schema(db_config=cfg)

    store = store_cls(db_path)

    # Restore the real classes BEFORE constructing the orchestrator so it builds the real
    # WorkflowEngine and routes its single shared StateStore at our temp DB (factory form so
    # StateStore(...) returns our pre-built probe store rather than opening a second
    # connection; the probe store already points at this test's temp DB, so the config the
    # orchestrator passes from the MagicMock context is not used).
    monkeypatch.setattr("agent.orchestrator.StateStore", lambda **_kwargs: store)
    monkeypatch.setattr("agent.workflow_engine_adapter.WorkflowEngine", WorkflowEngine)

    ctx = _make_ctx()
    orch = _make_orchestrator(ctx, on_error=on_error)

    stages = [
        StageDefinition(id="plan", timeout_sec=5, retryable=False),
        StageDefinition(
            id="execute", timeout_sec=execute_timeout_sec, retryable=execute_retryable
        ),
        StageDefinition(id="verify", timeout_sec=5, retryable=False),
    ]
    policy = RetryPolicy(
        max_attempts=max_attempts, retry_wait_sec=0, retry_on=("exception",)
    )
    wdef = WorkflowDef(
        name="default", version="1.0.0", stages=stages, retry_policy=policy
    )
    orch._workflow_def = wdef
    orch._workflow_adapter._workflow_engine._wdef = wdef

    # Drive the execute stage without the LLM stack.
    monkeypatch.setattr(
        orch._workflow_adapter, "_run_execute_stage", execute_stage, raising=True
    )
    monkeypatch.setattr(
        "agent.workflow_engine_adapter.audit_workflow_start", MagicMock()
    )
    monkeypatch.setattr(
        "agent.workflow_engine_adapter.audit_stage_completed", MagicMock()
    )

    yield orch, store


class TestTaskStatusPerTurnOutcome:
    """Pins tasks.status for every exit path of WorkflowEngineAdapter.execute_turn against a
    real WorkflowEngine and a real StateStore on a temporary workflow.sqlite."""

    @pytest.mark.asyncio
    async def test_success_writes_completed_exactly_once(
        self, tmp_path, monkeypatch
    ) -> None:
        """Case A: a clean turn has the engine write running then completed exactly once."""

        async def execute_stage(
            *_a: object, **_k: object
        ) -> tuple[str, str | None, bool]:
            return ("answer", None, False)

        with _status_harness(
            tmp_path, monkeypatch=monkeypatch, execute_stage=execute_stage
        ) as (orch, store):
            await orch._workflow_adapter.execute_turn(
                "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
            )

        assert store.task_status() == "completed"
        assert store.calls == ["running", "completed"]

    @pytest.mark.asyncio
    async def test_execute_stage_exception_marks_failed(
        self, tmp_path, monkeypatch
    ) -> None:
        """Case B: a non-retryable execute-stage failure has the engine write failed.

        The adapter's verify_fn is a no-op, so the adapter-visible "engine wrote failed" path is
        reproduced here with a non-retryable execute-stage exception (the identical adapter-visible
        outcome a verify-stage failure would produce).
        """

        async def execute_stage(*_a: object, **_k: object) -> object:
            raise RuntimeError("stage failure")

        with _status_harness(
            tmp_path,
            monkeypatch=monkeypatch,
            execute_stage=execute_stage,
            execute_retryable=False,
        ) as (orch, store):
            with pytest.raises(RuntimeError):
                await orch._workflow_adapter.execute_turn(
                    "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
                )

        assert store.task_status() == "failed"
        assert store.calls == ["running", "failed"]
        assert ("execute", "failed", "exception") in store.attempt_rows()

    @pytest.mark.asyncio
    async def test_soft_turn_error_downgrades_to_failed(
        self, tmp_path, monkeypatch
    ) -> None:
        """Case C: a partial answer with an error_kind ends failed (adapter writes it)."""

        async def execute_stage(
            *_a: object, **_k: object
        ) -> tuple[str, str | None, bool]:
            return ("partial", "CONNECT_ERROR", True)

        with _status_harness(
            tmp_path, monkeypatch=monkeypatch, execute_stage=execute_stage
        ) as (orch, store):
            _, error_kind, is_partial = await orch._workflow_adapter.execute_turn(
                "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
            )

        assert is_partial is True
        assert error_kind == "CONNECT_ERROR"
        assert store.task_status() == "failed"
        assert store.calls[-1] == "failed"

    @pytest.mark.asyncio
    async def test_execute_retry_exhaustion_halts(self, tmp_path, monkeypatch) -> None:
        """Case D: a retryable execute stage that fails past max_attempts ends halted."""

        async def execute_stage(*_a: object, **_k: object) -> object:
            raise RuntimeError("always fails")

        with _status_harness(
            tmp_path,
            monkeypatch=monkeypatch,
            execute_stage=execute_stage,
            max_attempts=2,
        ) as (orch, store):
            await orch._workflow_adapter.execute_turn(
                "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
            )

        assert store.task_status() == "halted"
        assert store.calls == ["running", "halted"]
        assert store.attempt_rows().count(("execute", "failed", "exception")) == 2

    @pytest.mark.asyncio
    async def test_execute_stage_timeout_halts(self, tmp_path, monkeypatch) -> None:
        """Case F: an execute stage that exceeds its timeout ends halted with a timeout attempt."""

        async def execute_stage(*_a: object, **_k: object) -> object:
            await asyncio.sleep(1.2)
            return ("", None, False)

        with _status_harness(
            tmp_path,
            monkeypatch=monkeypatch,
            execute_stage=execute_stage,
            execute_timeout_sec=1,
        ) as (orch, store):
            await orch._workflow_adapter.execute_turn(
                "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
            )

        assert store.task_status() == "halted"
        assert ("execute", "failed", "timeout") in store.attempt_rows()

    @pytest.mark.asyncio
    async def test_cancellation_records_halted_and_propagates(
        self, tmp_path, monkeypatch
    ) -> None:
        """Case E: cancelling a running turn records halted, propagates CancelledError, and
        leaves the execute attempt row open (closing it is out of scope)."""

        entered = asyncio.Event()

        async def execute_stage(*_a: object, **_k: object) -> object:
            entered.set()
            while True:
                await asyncio.sleep(0.01)

        with _status_harness(
            tmp_path, monkeypatch=monkeypatch, execute_stage=execute_stage
        ) as (orch, store):
            runner = asyncio.create_task(
                orch._workflow_adapter.execute_turn(
                    "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
                )
            )
            await asyncio.wait_for(entered.wait(), timeout=5)
            runner.cancel()
            with pytest.raises(asyncio.CancelledError):
                await runner

        assert store.task_status() == "halted"
        assert any(
            stage == "execute" and status == "running"
            for stage, status, _ in store.attempt_rows()
        )

    @pytest.mark.asyncio
    @pytest.mark.parametrize("cancel_count", [1, 2])
    async def test_cancellation_during_task_init_records_halted(
        self, tmp_path, monkeypatch, cancel_count: int
    ) -> None:
        """A cancellation that lands while the row is being created still records halted,
        once the creation settles, also when cancel is requested twice."""
        entered = threading.Event()
        release = threading.Event()

        def blocking_audit(*_a: object, **_k: object) -> None:
            entered.set()
            release.wait(5)

        async def execute_stage(*_a: object, **_k: object) -> object:
            raise AssertionError("the engine must not start")

        with _status_harness(
            tmp_path, monkeypatch=monkeypatch, execute_stage=execute_stage
        ) as (orch, store):
            monkeypatch.setattr(
                "agent.workflow_engine_adapter.audit_workflow_start", blocking_audit
            )
            runner = asyncio.create_task(
                orch._workflow_adapter.execute_turn(
                    "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
                )
            )
            try:
                assert await asyncio.to_thread(entered.wait, 5)
                for _ in range(cancel_count):
                    runner.cancel()
                    await asyncio.sleep(0)
                    await asyncio.sleep(0)
                assert not runner.done()
            finally:
                release.set()
            with pytest.raises(asyncio.CancelledError):
                await runner

        assert store.calls == ["halted"]
        assert store.task_status() == "halted"

    @pytest.mark.asyncio
    async def test_cancellation_survives_a_task_init_failure(
        self, tmp_path, monkeypatch, caplog
    ) -> None:
        """An init that fails after the cancellation is logged; the turn stays cancelled
        and the row keeps pending, like any creation failure."""
        entered = threading.Event()
        release = threading.Event()

        def failing_audit(*_a: object, **_k: object) -> None:
            entered.set()
            release.wait(5)
            raise RuntimeError("audit start failed")

        async def execute_stage(*_a: object, **_k: object) -> object:
            raise AssertionError("the engine must not start")

        with _status_harness(
            tmp_path, monkeypatch=monkeypatch, execute_stage=execute_stage
        ) as (orch, store):
            monkeypatch.setattr(
                "agent.workflow_engine_adapter.audit_workflow_start", failing_audit
            )
            runner = asyncio.create_task(
                orch._workflow_adapter.execute_turn(
                    "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
                )
            )
            try:
                assert await asyncio.to_thread(entered.wait, 5)
                runner.cancel()
                await asyncio.sleep(0)
            finally:
                release.set()
            with pytest.raises(asyncio.CancelledError):
                await runner

        assert store.calls == []
        assert store.task_status() == "pending"
        assert "Task init failed during a cancelled turn" in caplog.text

    @pytest.mark.asyncio
    async def test_cancelled_task_init_writes_no_status(
        self, tmp_path, monkeypatch
    ) -> None:
        """Loop teardown can cancel the init task itself: nothing is bound or written."""

        async def cancelled_store_call(*_a: object, **_k: object) -> object:
            raise asyncio.CancelledError

        async def execute_stage(*_a: object, **_k: object) -> object:
            raise AssertionError("the engine must not start")

        with _status_harness(
            tmp_path, monkeypatch=monkeypatch, execute_stage=execute_stage
        ) as (orch, store):
            monkeypatch.setattr(
                "agent.workflow_engine_adapter.run_store_call", cancelled_store_call
            )
            with pytest.raises(asyncio.CancelledError):
                await orch._workflow_adapter.execute_turn(
                    "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
                )

        assert store.calls == []

    @pytest.mark.asyncio
    async def test_failure_before_engine_start_keeps_pending(
        self, tmp_path, monkeypatch
    ) -> None:
        """Case H: a failure inside task creation before the engine starts keeps pending."""

        async def execute_stage(
            *_a: object, **_k: object
        ) -> tuple[str, str | None, bool]:
            return ("", None, False)

        with _status_harness(
            tmp_path, monkeypatch=monkeypatch, execute_stage=execute_stage
        ) as (orch, store):
            monkeypatch.setattr(
                "agent.workflow_engine_adapter.audit_workflow_start",
                MagicMock(side_effect=RuntimeError("audit start failed")),
            )
            with pytest.raises(RuntimeError):
                await orch._workflow_adapter.execute_turn(
                    "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
                )

        assert store.task_status() == "pending"
        assert store.calls == []

    @pytest.mark.asyncio
    async def test_status_write_failure_propagates_from_engine_owned_write(
        self, tmp_path, monkeypatch
    ) -> None:
        """REQ-008 re-spec (wfretry001): the 'failed' write is engine-owned.

        The old adapter-side completed-then-failed rescue write no longer exists, so
        a failing 'failed' write inside WorkflowEngine.run() is not swallowed and
        logged: the RuntimeError propagates out of the turn, the task never reaches
        'completed', and the halt-route on_error is not invoked.
        """

        class _FailingStatusStore(_ProbeStateStore):
            def update_task_status(self, task_id: str, status: str) -> None:
                if status == "failed":
                    raise RuntimeError("db down")
                super().update_task_status(task_id, status)

        async def execute_stage(
            *_a: object, **_k: object
        ) -> tuple[str, str | None, bool]:
            return ("partial", "CONNECT_ERROR", True)

        on_error = MagicMock()
        with _status_harness(
            tmp_path,
            monkeypatch=monkeypatch,
            execute_stage=execute_stage,
            store_cls=_FailingStatusStore,
            on_error=on_error,
        ) as (orch, store):
            with pytest.raises(RuntimeError, match="db down"):
                await orch._workflow_adapter.execute_turn(
                    "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
                )

        assert store.task_status() == "running"
        assert store.calls == ["running"]
        on_error.assert_not_called()

    def test_record_exit_status_reduced_signature(self) -> None:
        """REQ-001: _record_exit_status takes no error_kind parameter."""
        params = inspect.signature(WorkflowEngineAdapter._record_exit_status).parameters
        assert "error_kind" not in params
        assert list(params) == ["self", "exit_reason", "task"]

    def test_status_for_exit_single_parameter_mapping(self) -> None:
        """REQ-001: _status_for_exit maps on exit_reason alone."""
        assert list(inspect.signature(_status_for_exit).parameters) == ["exit_reason"]
        assert _status_for_exit("cancelled") == "halted"
        assert _status_for_exit("completed") is None


class TestTurnFailureKinds:
    """wfretry001 AC-4 / AC-5 / AC-8: typed failure kinds at the turn boundary."""

    @staticmethod
    def _drive_exit_with_fake_engine(orch: Any, exc: BaseException) -> None:
        async def _raise(
            task: Any, plan_fn: Any, execute_fn: Any, verify_fn: Any
        ) -> None:
            raise exc

        adapter: Any = orch._workflow_adapter
        adapter._workflow_engine.run = _raise

    @pytest.mark.asyncio
    async def test_halt_returns_typed_kind_with_callback(
        self, tmp_path: Path, monkeypatch: Any
    ) -> None:
        _temp_workflow_store(monkeypatch, tmp_path)
        ctx = _make_ctx()
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.classify_and_inject_mode", AsyncMock()
        )
        on_error = MagicMock()
        orch = _make_orchestrator(ctx, on_error=on_error)
        monkeypatch.setattr(orch._audit_emitter, "emit_turn_start", AsyncMock())
        self._drive_exit_with_fake_engine(orch, WorkflowHaltError("stage halted"))

        result = await orch._workflow_adapter.execute_turn(
            "halt me", 0.0, "", boundary=ctx.boundary
        )

        assert result == ("", "workflow_halted", False)
        on_error.assert_called_once()
        assert isinstance(on_error.call_args[0][0], WorkflowHaltError)

    @pytest.mark.asyncio
    async def test_halt_returns_typed_kind_without_callback(
        self, tmp_path: Path, monkeypatch: Any
    ) -> None:
        _temp_workflow_store(monkeypatch, tmp_path)
        ctx = _make_ctx()
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.classify_and_inject_mode", AsyncMock()
        )
        orch = _make_orchestrator(ctx)
        monkeypatch.setattr(orch._audit_emitter, "emit_turn_start", AsyncMock())
        self._drive_exit_with_fake_engine(orch, WorkflowHaltError("stage halted"))

        result = await orch._workflow_adapter.execute_turn(
            "halt me", 0.0, "", boundary=ctx.boundary
        )

        assert result == ("", "workflow_halted", False)

    @pytest.mark.asyncio
    async def test_timeout_returns_typed_kind_with_callback(
        self, tmp_path: Path, monkeypatch: Any
    ) -> None:
        _temp_workflow_store(monkeypatch, tmp_path)
        ctx = _make_ctx()
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.classify_and_inject_mode", AsyncMock()
        )
        on_error = MagicMock()
        orch = _make_orchestrator(ctx, on_error=on_error)
        monkeypatch.setattr(orch._audit_emitter, "emit_turn_start", AsyncMock())
        self._drive_exit_with_fake_engine(orch, WorkflowTimeoutError("stage timed out"))

        result = await orch._workflow_adapter.execute_turn(
            "timeout me", 0.0, "", boundary=ctx.boundary
        )

        assert result == ("", "workflow_timeout", False)
        on_error.assert_called_once()
        assert isinstance(on_error.call_args[0][0], WorkflowTimeoutError)

    @pytest.mark.asyncio
    async def test_timeout_returns_typed_kind_without_callback(
        self, tmp_path: Path, monkeypatch: Any
    ) -> None:
        _temp_workflow_store(monkeypatch, tmp_path)
        ctx = _make_ctx()
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.classify_and_inject_mode", AsyncMock()
        )
        orch = _make_orchestrator(ctx)
        monkeypatch.setattr(orch._audit_emitter, "emit_turn_start", AsyncMock())
        self._drive_exit_with_fake_engine(orch, WorkflowTimeoutError("stage timed out"))

        result = await orch._workflow_adapter.execute_turn(
            "timeout me", 0.0, "", boundary=ctx.boundary
        )

        assert result == ("", "workflow_timeout", False)

    @pytest.mark.asyncio
    async def test_timeout_audit_carries_workflow_timeout_kind(self) -> None:
        ctx = _make_ctx()
        orch = _make_orchestrator(ctx)
        captured = attach_audit(ctx).events

        async def _raise_timeout(task, plan_fn, execute_fn, verify_fn) -> None:
            raise WorkflowTimeoutError("stage timed out")

        adapter: Any = orch._workflow_adapter
        adapter._workflow_engine.run = _raise_timeout
        await orch.handle_turn("hello")

        events = [dataclasses.asdict(s) for s in captured if s.event_type == "turn_end"]
        assert len(events) == 1
        assert events[0]["details_json"]["error_kind"] == "workflow_timeout"

    @pytest.mark.asyncio
    async def test_llm_failure_status_written_once_by_engine(
        self, tmp_path, monkeypatch
    ) -> None:
        """AC-5 / REQ-008: a failure result enters the engine as kind llm_failure;
        'failed' is written exactly once (by the engine) and the outward tuple is
        restored unchanged."""

        async def execute_stage(
            *_a: object, **_k: object
        ) -> tuple[str, str | None, bool]:
            return ("partial", "CONNECT_ERROR", True)

        with _status_harness(
            tmp_path, monkeypatch=monkeypatch, execute_stage=execute_stage
        ) as (orch, store):
            answer, error_kind, is_partial = await orch._workflow_adapter.execute_turn(
                "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
            )

        assert (answer, error_kind, is_partial) == ("partial", "CONNECT_ERROR", True)
        assert store.calls == ["running", "failed"]
        assert store.task_status() == "failed"
        assert ("execute", "failed", "llm_failure") in store.attempt_rows()

    @pytest.mark.asyncio
    @pytest.mark.parametrize("scenario", ["halt", "timeout", "llm_failure"])
    async def test_no_silent_failure_outcome(
        self, scenario: str, tmp_path, monkeypatch
    ) -> None:
        """AC-8 / REQ-008: no turn ends with an empty answer, error_kind None, and a
        halted/failed task on any terminal-failure route."""

        async def halting_stage(*_a: object, **_k: object) -> object:
            raise WorkflowHaltError("halt")

        async def timing_stage(*_a: object, **_k: object) -> object:
            await asyncio.sleep(0.2)
            return ("", None, False)

        async def failing_stage(
            *_a: object, **_k: object
        ) -> tuple[str, str | None, bool]:
            return ("partial", "CONNECT_ERROR", True)

        stages: dict[str, tuple[Any, dict[str, Any]]] = {
            "halt": (halting_stage, {}),
            "timeout": (timing_stage, {"execute_timeout_sec": 0.01}),
            "llm_failure": (failing_stage, {}),
        }
        execute_stage, extra = stages[scenario]

        with _status_harness(
            tmp_path, monkeypatch=monkeypatch, execute_stage=execute_stage, **extra
        ) as (orch, store):
            answer, error_kind, _ = await orch._workflow_adapter.execute_turn(
                "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
            )

        status = store.task_status()
        assert status in ("halted", "failed")
        assert error_kind is not None, f"{scenario}: silent error_kind on {status}"
        assert not (answer == "" and error_kind is None)

    @pytest.mark.asyncio
    async def test_cancellation_halt_write_is_adapter_owned(
        self, tmp_path, monkeypatch
    ) -> None:
        """AC-8 / REQ-008: on cancellation the adapter is the sole 'halted' writer
        (its one allowed status write) and no silent tuple escapes."""

        entered = asyncio.Event()

        async def execute_stage(*_a: object, **_k: object) -> object:
            entered.set()
            while True:
                await asyncio.sleep(0.01)

        with _status_harness(
            tmp_path, monkeypatch=monkeypatch, execute_stage=execute_stage
        ) as (orch, store):
            runner = asyncio.create_task(
                orch._workflow_adapter.execute_turn(
                    "hello", time.time(), "sess-1", boundary=orch._ctx.boundary
                )
            )
            await asyncio.wait_for(entered.wait(), timeout=5)
            runner.cancel()
            with pytest.raises(asyncio.CancelledError):
                await runner

        assert store.calls == ["running", "halted"]
        assert store.task_status() == "halted"


# ── Turn-persistence boundary wiring (REQ-001, REQ-004, REQ-007) ───────────────


class TestTurnPersistenceBoundaryWiring:
    @pytest.mark.asyncio
    async def test_boundary_created_once_and_passed_to_execute_turn(self) -> None:
        """A successful turn creates exactly one boundary via turn_boundary() and
        hands it to execute_turn as the boundary= parameter (REQ-001, REQ-002)."""
        ctx = _make_ctx()
        sentinel = object()
        ctx.session.turn_boundary = AsyncMock(return_value=sentinel)
        orch = _make_orchestrator(ctx)
        execute_turn = AsyncMock(return_value=("", None, False))
        orch._workflow_adapter.execute_turn = execute_turn

        await orch._execute_turn("hello")

        ctx.session.turn_boundary.assert_awaited_once_with(ctx.conv)
        assert execute_turn.call_args.kwargs["boundary"] is sentinel

    @pytest.mark.asyncio
    async def test_missing_boundary_is_impossible_by_construction(self) -> None:
        """REQ-006: a degraded session makes turn_boundary() raise before any turn
        work starts, so no code path reaches execute_turn without a boundary."""
        ctx = _make_ctx()
        ctx.session.turn_boundary = AsyncMock(
            side_effect=RuntimeError("session unavailable")
        )
        orch = _make_orchestrator(ctx)
        execute_turn = AsyncMock(return_value=("", None, False))
        orch._workflow_adapter.execute_turn = execute_turn

        with pytest.raises(RuntimeError, match="session unavailable"):
            await orch._execute_turn("hello")

        execute_turn.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_persistence_failure_sets_distinct_error_kind_and_reraises(
        self,
    ) -> None:
        """A ``ConversationPersistenceError`` from the turn sets ``error_kind='persistence'``,
        leaves ``is_partial`` False (nothing was persisted), and re-raises so the REPL can
        surface it distinctly instead of swallowing it under the generic handler (REQ-007)."""
        ctx = _make_ctx()
        ctx.session.turn_boundary = AsyncMock(return_value=object())
        orch = _make_orchestrator(ctx)
        orch._workflow_adapter.execute_turn = AsyncMock(
            side_effect=ConversationPersistenceError(
                "history rolled back", cause=sqlite3.Error("boom")
            )
        )
        emit_end = AsyncMock()
        orch._audit_emitter.emit_turn_end = emit_end

        with pytest.raises(ConversationPersistenceError):
            await orch._execute_turn("hello")

        emit_end.assert_awaited_once()
        call_args = emit_end.call_args[0]
        assert call_args[3] == "persistence"  # error_kind
        assert call_args[4] is False  # is_partial

    @pytest.mark.asyncio
    async def test_persistence_branch_keeps_compensation_status_readable(
        self,
    ) -> None:
        """cliplc010 REQ-003 (AC-2): the branch records ``error_kind`` and passes the
        error's compensation status through to the display path.

        The branch has no recording target inside the plan's target-file table, so it
        is a pass-through: the status stays on the re-raised error for
        ``repl_input_loop`` to surface (procedure 05 note).
        """
        ctx = _make_ctx()
        ctx.session.turn_boundary = AsyncMock(return_value=object())
        orch = _make_orchestrator(ctx)
        err = ConversationPersistenceError(
            "history rolled back",
            cause=sqlite3.Error("boom"),
            compensation=CompensationStatus.FAILED,
        )
        orch._workflow_adapter.execute_turn = AsyncMock(side_effect=err)
        emit_end = AsyncMock()
        orch._audit_emitter.emit_turn_end = emit_end

        with pytest.raises(ConversationPersistenceError) as exc_info:
            await orch._execute_turn("hello")

        emit_end.assert_awaited_once()
        assert emit_end.call_args[0][3] == "persistence"  # error_kind
        assert exc_info.value.compensation is CompensationStatus.FAILED

    @pytest.mark.asyncio
    async def test_real_boundary_compensates_and_restores_through_orchestrator(
        self,
    ) -> None:
        """End-to-end: a real boundary owns the turn. A mid-turn write failure makes the
        boundary compensate (delete only the failed turn's rows; prior-turn rows survive)
        and restore history to its turn-start snapshot, and the orchestrator re-raises the
        single ``ConversationPersistenceError`` (AC-002, AC-004)."""
        conn = sqlite3.connect(":memory:")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(_SCHEMA_SQL)
        conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
        conn.execute(
            "INSERT INTO messages (session_id, role, content) "
            "VALUES (1, 'user', 'prior-1')"
        )
        conn.commit()

        state: dict[str, int] = {"fail_next": 0}

        def _make(target: str = "session", **_kwargs: object) -> _FakeSQLiteHelper:
            fake = _FakeSQLiteHelper(conn)
            fake._state = state
            return fake

        with (
            patch("agent.session_store_repo.SQLiteHelper", side_effect=_make),
            patch("agent.session_message_repo.SQLiteHelper", side_effect=_make),
        ):
            # SQLiteHelper is patched to the fake connection below, so the config
            # values are not read; the typed config is only the constructor contract.
            session = AgentSession(db_config=MIN_DB_CONFIG)
            session.session_id = 1
            session._message_repo = SessionMessageRepository(1, db_config=MIN_DB_CONFIG)

            conv = ConversationState()
            conv.history = [{"role": "user", "content": "prior-1"}]

            ctx = _make_ctx()
            ctx.session = session
            ctx.conv = conv
            ctx.turn = TurnState()

            orch = _make_orchestrator(ctx)

            async def _failing_execute_turn(
                line: str, started_at: float, _session_id: str, *, boundary: object
            ):
                await boundary.save("user", "turn-row")  # phase 1 commits (id 2)
                state["fail_next"] = 1
                await boundary.save_phase_grouped(
                    [("assistant", "answer", None, None)]
                )  # phase 2 fails

            orch._workflow_adapter.execute_turn = AsyncMock(
                side_effect=_failing_execute_turn
            )

            with pytest.raises(ConversationPersistenceError):
                await orch._execute_turn("hello")

            # AC-002: prior-turn row survives; zero of the failed turn's rows remain.
            rows = [
                (mid, role, content)
                for mid, role, content in conn.execute(
                    "SELECT message_id, role, content FROM messages ORDER BY message_id"
                ).fetchall()
            ]
            assert rows == [(1, "user", "prior-1")]

            # AC-004: memory restored element-wise to the turn-start snapshot.
            assert conv.history == [{"role": "user", "content": "prior-1"}]


# ── Turn-level persistence failure through the REAL turn flow ────────────────
# (REQ-001, REQ-002, REQ-003, REQ-004; AC-002, AC-003, AC-004)


class _InjectingSQLiteHelper(_FakeSQLiteHelper):
    """SQLiteHelper stand-in whose guard raises ``sqlite3.DatabaseError`` on any
    INSERT while ``state["fail_inserts"]`` is set.

    Compensation runs a DELETE and the turn-start marker is a SELECT, so the
    guard inspects the statement text and fails only INSERTs. ``save``,
    ``save_phase_grouped``, and ``replace_messages`` all reach the DB through an INSERT,
    so one flag fails every turn write without derailing the compensation
    DELETE or marker capture."""

    _initialized_conns: set[int] = set()

    def _guard(self, sql: str = "") -> None:
        if self._state is not None and self._state.get("fail_inserts"):
            if sql.lstrip().upper().startswith("INSERT"):
                raise sqlite3.DatabaseError("injected turn-persistence failure")

    def execute(self, sql: str, params: tuple | dict = ()) -> sqlite3.Cursor:
        conn_id = id(self._conn)
        if conn_id not in _InjectingSQLiteHelper._initialized_conns:
            with _write_lock:
                if conn_id not in _InjectingSQLiteHelper._initialized_conns:
                    self._conn.executescript(_SCHEMA_SQL)
                    _InjectingSQLiteHelper._initialized_conns.add(conn_id)
        self._guard(sql)
        return self._conn.execute(sql, params)

    def executemany(self, sql: str, params_seq: list) -> sqlite3.Cursor:
        self._guard(sql)
        return self._conn.executemany(sql, params_seq)


class _RealTurnDB:
    """A real ``AgentSession`` bound to an in-memory SQLite DB, wired so both
    ``agent.session_store_repo.SQLiteHelper`` and ``agent.session_message_repo.SQLiteHelper``
    resolve to :class:`_InjectingSQLiteHelper` backed by one shared connection."""

    def __init__(self, prior: list[tuple[str, str]] | None = None) -> None:
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript(_SCHEMA_SQL)
        self.conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
        self.conn.commit()
        if prior:
            self.conn.executemany(
                "INSERT INTO messages (session_id, role, content) VALUES (1, ?, ?)",
                prior,
            )
            self.conn.commit()
        self.state: dict[str, bool] = {"fail_inserts": False}
        # SQLiteHelper is patched by patched(), so this config is never read.
        self.session = AgentSession(db_config=MIN_DB_CONFIG)
        self.session.session_id = 1

    def _make(
        self, target: str = "session", **_kwargs: object
    ) -> _InjectingSQLiteHelper:
        fake = _InjectingSQLiteHelper(self.conn)
        fake._state = self.state
        return fake

    @contextmanager
    def patched(self):
        with (
            patch("agent.session_store_repo.SQLiteHelper", side_effect=self._make),
            patch("agent.session_message_repo.SQLiteHelper", side_effect=self._make),
        ):
            yield


class _RetryThenHaltEngine:
    """Minimal faithful stand-in for ``WorkflowEngine``.

    Mirrors ``workflow_engine._run_stage_with_retry``'s core contract -- retry
    ``execute_fn`` up to ``max_attempts``, then raise ``WorkflowHaltError`` --
    without the DB idempotency machinery (which is irrelevant to the
    persistence-behavior this test asserts). Lets the test drive the real turn
    flow end-to-end while exercising the engine's retry-then-halt conversion."""

    def __init__(self, wdef: Any) -> None:
        self._wdef = wdef

    @property
    def version(self) -> str:
        """Expose the definition version the adapter reads (mirrors WorkflowEngine)."""
        return self._wdef.version

    def build_turn_control_message(self, task_id: str) -> TurnControl | None:
        """Mirror the WorkflowEngine turn-entry detection contract (toolexec001 row 08); no state here."""
        return None

    async def run(
        self, task: Any, plan_fn: Any, execute_fn: Any, verify_fn: Any
    ) -> None:
        await plan_fn()
        policy = self._wdef.retry_policy
        attempt = 0
        while True:
            attempt += 1
            try:
                await execute_fn()
                break
            except Exception as exc:
                if attempt >= policy.max_attempts:
                    raise WorkflowHaltError(
                        f"execute stage halted after {attempt} attempts"
                    ) from exc
                await asyncio.sleep(policy.retry_wait_sec)
        await verify_fn()


class TestTurnLevelPersistenceFailureRealFlow:
    """Drive a full turn through ``Orchestrator._execute_turn`` with a real
    boundary bound to a real in-memory DB, and assert how a genuine DB-write
    failure is compensated, memory-restored, and propagated.

    Entry-prep writes (user-append, history compression) run inside
    ``execute_turn``'s single ``_prepare_turn_input`` try/except, which wraps
    their ``ConversationPersistenceError`` in a ``WorkflowHaltError`` routed to
    ``on_error`` -- the turn halts and ``_execute_turn`` returns normally. An
    execute-stage write (the final assistant save) raises inside the engine's
    retry loop, which converts it to a ``WorkflowHaltError`` after
    ``max_attempts`` -- also routed to ``on_error``. In every case the boundary
    compensates every row after the turn-start marker and restores memory to
    the snapshot."""

    def _wire(
        self,
        db: _RealTurnDB,
        monkeypatch: pytest.MonkeyPatch,
        history: list[LLMMessage],
        on_error: Any,
    ) -> tuple[Orchestrator, ConversationState]:
        conv = ConversationState()
        conv.history = list(history)

        ctx = _make_ctx()
        ctx.session = db.session
        ctx.conv = conv
        ctx.turn = TurnState()

        orch = _make_orchestrator(ctx, on_error=on_error)
        monkeypatch.setattr(orch._audit_emitter, "emit_turn_start", AsyncMock())
        monkeypatch.setattr(orch._audit_emitter, "emit_turn_end", AsyncMock())
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.classify_and_inject_mode", AsyncMock()
        )
        return orch, conv

    @staticmethod
    def _turn_rows(conn: sqlite3.Connection) -> int:
        return conn.execute(
            "SELECT COUNT(*) FROM messages WHERE session_id = 1"
        ).fetchone()[0]

    @pytest.mark.asyncio
    async def test_entry_prep_user_append_failure_halts_and_compensates(
        self, monkeypatch
    ) -> None:
        db = _RealTurnDB()
        orch, conv = self._wire(
            db, monkeypatch, [{"role": "user", "content": "before"}], MagicMock()
        )
        on_error = orch._on_error

        # Fail the first turn write (the user-append INSERT).
        db.state["fail_inserts"] = True
        with db.patched():
            await orch._execute_turn("hello")  # entry-prep halt: no raise

        # AC-003 (entry path): the wrapped failure surfaces via on_error as a
        # WorkflowHaltError, and _execute_turn returns normally (REQ-003).
        assert on_error.call_count == 1
        assert isinstance(on_error.call_args[0][0], WorkflowHaltError)

        # AC-002: the failed turn left zero rows (marker was 0 for this fresh
        # session, so compensation deletes everything).
        assert self._turn_rows(db.conn) == 0

        # AC-004: memory restored element-wise to the turn-start snapshot.
        assert conv.history == [{"role": "user", "content": "before"}]

    @pytest.mark.asyncio
    async def test_entry_prep_compression_failure_halts_and_compensates(
        self, monkeypatch
    ) -> None:
        db = _RealTurnDB()

        async def _compress(history: list[LLMMessage]) -> tuple:
            # Fail the compression snapshot write (replace_messages INSERT), not
            # the earlier user-append.
            db.state["fail_inserts"] = True
            return history, CompressResult(
                compressed_count=3, protected_count=0, summary_added=False
            )

        orch, conv = self._wire(
            db, monkeypatch, [{"role": "user", "content": "before"}], MagicMock()
        )
        on_error = orch._on_error
        orch._ctx.services_required.hist_mgr.compress = AsyncMock(side_effect=_compress)

        with db.patched():
            await orch._execute_turn("hello")

        assert on_error.call_count == 1
        assert isinstance(on_error.call_args[0][0], WorkflowHaltError)
        assert self._turn_rows(db.conn) == 0
        assert conv.history == [{"role": "user", "content": "before"}]

    @pytest.mark.asyncio
    async def test_execute_stage_final_save_failure_retries_then_halts(
        self, monkeypatch
    ) -> None:
        db = _RealTurnDB()

        # Real engine retries execute-stage failures up to max_attempts before
        # halting; force retry_wait_sec=0 so the retries are instant.
        orch, conv = self._wire(
            db, monkeypatch, [{"role": "user", "content": "before"}], MagicMock()
        )
        on_error = orch._on_error
        orch._workflow_def.retry_policy = RetryPolicy(
            max_attempts=3, retry_wait_sec=0, retry_on=("exception",)
        )
        monkeypatch.setattr(
            orch._workflow_adapter,
            "_workflow_engine",
            _RetryThenHaltEngine(orch._workflow_def),
        )

        async def _llm_side(llm_url: str, **kwargs: Any) -> Any:
            # User-append already committed; fail only the final assistant save.
            db.state["fail_inserts"] = True
            return TurnResult(action="continue", answer="hi", persist_as_assistant=True)

        llm_handle = AsyncMock(side_effect=_llm_side)
        monkeypatch.setattr(orch._llm_executor, "handle_llm_turn", llm_handle)

        with db.patched():
            await orch._execute_turn("hello")

        # The execute-stage save fails on every attempt; the engine retries
        # max_attempts times before halting (REQ-003).
        assert llm_handle.await_count == 3

        # AC-003: the halted stage surfaces via on_error as a WorkflowHaltError;
        # _execute_turn returns normally.
        assert on_error.call_count == 1
        assert isinstance(on_error.call_args[0][0], WorkflowHaltError)

        # AC-002: the whole turn rolled back -- the earlier user row too --
        # leaving zero rows despite the retries.
        assert self._turn_rows(db.conn) == 0

        # AC-004: memory restored to the turn-start snapshot.
        assert conv.history == [{"role": "user", "content": "before"}]

    @pytest.mark.asyncio
    async def test_execute_stage_zero_rows_depends_on_compensation(
        self, monkeypatch
    ) -> None:
        """Control for the execute-stage case: the user row is committed during
        entry prep, then the final save fails. With the compensation DELETE
        neutralized the committed user row remains -- proving the positive
        case's zero-rows assertion depends on compensation, not on the writes
        never happening (the append guard raises before any row is written)."""
        db = _RealTurnDB()
        orch, conv = self._wire(
            db, monkeypatch, [{"role": "user", "content": "before"}], MagicMock()
        )
        on_error = orch._on_error
        orch._workflow_def.retry_policy = RetryPolicy(
            max_attempts=3, retry_wait_sec=0, retry_on=("exception",)
        )
        monkeypatch.setattr(
            orch._workflow_adapter,
            "_workflow_engine",
            _RetryThenHaltEngine(orch._workflow_def),
        )

        # Neutralize TurnPersistence._compensate: delete_messages_from removes
        # nothing, so a committed row survives a failed later write.
        monkeypatch.setattr(
            SessionMessageRepository,
            "delete_messages_from",
            lambda self, session_id, marker: 0,
        )

        async def _llm_side(llm_url: str, **kwargs: Any) -> Any:
            # Fail only the final assistant save; the user-append already
            # committed above (fail_inserts still False during entry prep).
            db.state["fail_inserts"] = True
            return TurnResult(action="continue", answer="hi", persist_as_assistant=True)

        monkeypatch.setattr(
            orch._llm_executor, "handle_llm_turn", AsyncMock(side_effect=_llm_side)
        )

        with db.patched():
            await orch._execute_turn("hello")

        # The turn still halts, but without compensation the committed user row
        # persists -- the control proves the positive assertion is non-trivial.
        assert on_error.call_count == 1
        assert isinstance(on_error.call_args[0][0], WorkflowHaltError)
        assert self._turn_rows(db.conn) >= 1


class TestOrchestratorStartupRecoveryRouting:
    """Startup recovery must be a no-argument facade call (REQ-002/REQ-005)."""

    def test_startup_recovery_no_arg_facade_call(self) -> None:
        ctx = MagicMock()
        # The autouse _patch_workflow_loader fixture already patches
        # agent.orchestrator.StateStore; this nested patch shadows it so the
        # code under construction binds to state_store_cls.
        with patch("agent.orchestrator.StateStore") as state_store_cls:
            _make_orchestrator(ctx)
        store_instance = state_store_cls.return_value
        store_instance.recover_stale_attempts.assert_called_once_with()
        assert not [
            call
            for call in store_instance.mock_calls
            if str(call).startswith("call._db")
        ], "construction must not reach the raw database"


class TestStartupRetentionPurge:
    """wfaudit001 (134201_03): construction prunes recovery pairs and purges finished events."""

    def test_purge_runs_once_after_recovery_during_construction(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from agent.workflow.state_store import RecoveryReport, StateStore

        calls: list[str] = []

        class SpyStateStore(StateStore):
            """Real method surface, but no DB: construction order is all we assert."""

            def __init__(
                self,
                *,
                db_config: DbConfig,
                capacity: RevalidationTracker | None = None,
            ) -> None:  # noqa: ARG002 — the config is accepted so the real constructor contract holds; this store has no DB
                self.last_recovery_report = RecoveryReport()

            def recover_stale_attempts(self) -> int:
                calls.append("recover")
                return 0

            def purge_finished_workflow_events(self) -> int:
                calls.append("purge")
                return 0

        # The autouse _patch_workflow_loader fixture swaps StateStore for a
        # MagicMock; restore a real subclass so the construction call order is
        # observable (same bypass pattern as the temp-DB tests above).
        monkeypatch.setattr("agent.orchestrator.StateStore", SpyStateStore)
        _make_orchestrator(_make_ctx())

        assert calls == ["recover", "purge"]


# ── Workflow capacity gate on the production construction path ───────────────

# Synthetic pairs, not shipped magnitudes: a tiny pair forces `critical` on any
# measured store and a huge pair admits `ok`.
_CRITICAL_PAIRS = CapacityThresholds(db_size_warning_mb=0, db_size_critical_mb=0)
_OK_PAIRS = CapacityThresholds(db_size_warning_mb=10_000, db_size_critical_mb=10_001)


class TestWorkflowCapacityGate:
    """The Orchestrator hands the monitor's tracker to the StateStore it builds."""

    def _build(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        thresholds: CapacityThresholds,
    ) -> tuple[MagicMock, Orchestrator, DbConfig]:
        cfg = DbConfig(
            rag_db_path=str(tmp_path / "rag.sqlite"),
            session_db_path=str(tmp_path / "session.sqlite"),
            workflow_db_path=str(tmp_path / "workflow.sqlite"),
        )
        create_workflow_schema(db_config=cfg)
        # Restore the real class that the autouse fixture patched out.
        monkeypatch.setattr("agent.orchestrator.StateStore", StateStore)
        ctx = _make_ctx()
        ctx.cfg.db = cfg
        ctx.capacity_monitor = CapacityMonitor(cfg, thresholds)
        engine = MagicMock()
        engine.version = "1.0.0"
        engine.run = AsyncMock()
        orch = _make_orchestrator(ctx, workflow_engine=engine)
        return ctx, orch, cfg

    def _task_count(self, cfg: DbConfig) -> int:
        db = sqlite3.connect(cfg.workflow_db_path)
        try:
            return int(db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0])
        finally:
            db.close()

    @pytest.mark.asyncio
    async def test_critical_capacity_refuses_the_turn(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ctx, orch, cfg = self._build(tmp_path, monkeypatch, _CRITICAL_PAIRS)
        ctx.capacity_monitor.refresh()
        assert ctx.capacity_monitor.level("workflow") is CapacityLevel.CRITICAL

        with pytest.raises(RuntimeError, match="critical"):
            await orch.handle_turn("hello")

        assert self._task_count(cfg) == 0

    def test_construction_still_recovers_and_purges_at_critical(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with (
            patch.object(
                StateStore, "recover_stale_attempts", autospec=True, return_value=0
            ) as recover,
            patch.object(
                StateStore,
                "purge_finished_workflow_events",
                autospec=True,
                return_value=0,
            ) as purge,
        ):
            self._build(tmp_path, monkeypatch, _CRITICAL_PAIRS)

        recover.assert_called_once()
        purge.assert_called_once()

    @pytest.mark.asyncio
    async def test_ok_capacity_creates_the_task(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _ctx, orch, cfg = self._build(tmp_path, monkeypatch, _OK_PAIRS)

        await orch.handle_turn("hello")

        assert self._task_count(cfg) == 1
