"""tests/test_workflow_engine.py
Unit tests for agent/workflow/workflow_engine.py.
Uses a temp workflow.sqlite and mocks stage callbacks.
"""

from __future__ import annotations

import asyncio
import sqlite3
import time
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from agent.workflow import tool_call_state_ops
from agent.workflow.attempt_ops import is_event_processed
from agent.workflow.models import RetryPolicy, StageDefinition, WorkflowDef
from agent.workflow.task_ops import (
    create_task,
    get_task_by_id,
    get_task_count,
)
from agent.workflow.workflow_engine import (
    WorkflowEngine,
    WorkflowHaltError,
    WorkflowStageFailure,
    WorkflowStageNotFoundError,
    WorkflowTimeoutError,
)
from agent.workflow.workflow_loader import WorkflowLoader
from db.config import DbConfig
from db.create_schema import create_workflow_schema
from db.helper import SQLiteHelper
from shared.capacity_metrics import CapacityLevel, RevalidationTracker
from shared.json_utils import parse_iso_utc

# flowrev017 REQ-002: the window the tests mean; the engine now requires it.
_PENDING_TIMEOUT_MINUTES = 10


def _make_cfg(db_path: str) -> DbConfig:
    return DbConfig(
        rag_db_path="/opt/llm/db/rag.sqlite",
        session_db_path="/opt/llm/db/session.sqlite",
        workflow_db_path=db_path,
    )


def _make_wdef(max_attempts: int = 3, retry_wait_sec: int = 0) -> WorkflowDef:
    stages = [
        StageDefinition(id="plan", timeout_sec=5, retryable=False),
        StageDefinition(id="execute", timeout_sec=5, retryable=True),
        StageDefinition(id="verify", timeout_sec=5, retryable=False),
    ]
    policy = RetryPolicy(
        max_attempts=max_attempts,
        retry_wait_sec=retry_wait_sec,
        retry_on=("exception",),
    )
    return WorkflowDef(
        name="default",
        version="1.0.0",
        stages=stages,
        retry_policy=policy,
    )


@pytest.fixture()
def workflow_db(tmp_path: Path) -> Path:

    from db.config import DbConfig

    db_path = tmp_path / "workflow.sqlite"
    rag_path = tmp_path / "rag.sqlite"
    session_path = tmp_path / "session.sqlite"
    cfg = DbConfig(
        rag_db_path=str(rag_path),
        session_db_path=str(session_path),
        workflow_db_path=str(db_path),
    )
    create_workflow_schema(db_config=cfg)
    return db_path


@pytest.fixture()
def store(workflow_db: Path):
    from agent.workflow.state_store import StateStore

    cfg = _make_cfg(str(workflow_db))
    s = StateStore(db_config=cfg)
    yield s
    s.close()


async def _noop() -> str | None:
    return None


class _RecordingSpan:
    """Span stub that records its name and set_attribute calls (flowrev007)."""

    def __init__(self, name: str, attributes: dict[str, object] | None) -> None:
        self.name = name
        self.attributes = attributes
        self.attrs: dict[str, object] = {}

    def __enter__(self) -> _RecordingSpan:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def set_attribute(self, key: str, value: object) -> None:
        self.attrs[key] = value

    def record_exception(self, exc: BaseException) -> None:
        pass


class _RecordingTracer:
    """Tracer stub collecting every span the engine starts (flowrev007)."""

    def __init__(self) -> None:
        self.spans: list[_RecordingSpan] = []

    def start_as_current_span(self, name: str, **kwargs: Any) -> _RecordingSpan:
        span = _RecordingSpan(name, kwargs.get("attributes"))
        self.spans.append(span)
        return span


def _attempt_lease_rows(
    db_path: Path, task_id: str, stage_id: str
) -> list[sqlite3.Row]:
    """Read persisted attempt rows for a task/stage (AC-5 asserts the stored row)."""
    conn = sqlite3.connect(str(db_path))
    try:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            "SELECT started_at, owner_id, lease_expires_at FROM attempts "
            "WHERE task_id=? AND stage_id=? ORDER BY started_at, attempt_id",
            (task_id, stage_id),
        ).fetchall()
    finally:
        conn.close()


def _attempt_error_kinds(
    db_path: Path, task_id: str, stage_id: str
) -> list[str | None]:
    """Read persisted attempt-row error_kind values for a task/stage in insertion
    order (REQ-007). None = the attempt finished without an error kind (success)."""
    conn = sqlite3.connect(str(db_path))
    try:
        conn.row_factory = sqlite3.Row
        return [
            row["error_kind"]
            for row in conn.execute(
                "SELECT error_kind FROM attempts "
                "WHERE task_id=? AND stage_id=? ORDER BY rowid",
                (task_id, stage_id),
            )
        ]
    finally:
        conn.close()


def _attempt_count(db: SQLiteHelper, task_id: str, stage_id: str) -> int:
    """Count attempts for a task/stage via an inline COUNT query (REQ-001)."""
    rows = db.fetchall(
        "SELECT COUNT(*) as cnt FROM attempts WHERE task_id=? AND stage_id=?",
        (task_id, stage_id),
    )
    return int(rows[0]["cnt"])


def _lease_delta_sec(row: sqlite3.Row) -> float:
    """lease_expires_at minus started_at, both parsed with parse_iso_utc (REQ-009)."""
    return (
        parse_iso_utc(row["lease_expires_at"]) - parse_iso_utc(row["started_at"])
    ).total_seconds()


def _pending_rows(store, task_id):
    """Return the task's pending tool-call rows, oldest first.

    Test-local helper for the pending-listing assertions, equivalent to the one in
    `test_workflow_state_store.py` and not imported from it: the pending keys are read
    through the store's private helper attribute and each key is mapped with the
    production reader. The oldest-first order comes from `ORDER BY created_at ASC`; the
    `idx_tool_call_state_task_state` index serves the production stale scan, not this path.
    """
    conn = store._db
    keys = [
        row["idempotency_key"]
        for row in conn.execute(
            "SELECT idempotency_key FROM tool_call_state"
            " WHERE task_id=? AND state='pending' ORDER BY created_at ASC",
            (task_id,),
        ).fetchall()
    ]
    return [tool_call_state_ops.get_tool_call_state(conn, key) for key in keys]


class TestWorkflowEngineHappyPath:
    @pytest.mark.asyncio
    async def test_run_sets_task_status_completed(self, store) -> None:
        wdef = _make_wdef()
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        await engine.run(task, _noop, _noop, _noop)
        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.status == "completed"

    @pytest.mark.asyncio
    async def test_all_stages_recorded(self, store) -> None:
        wdef = _make_wdef()
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        await engine.run(task, _noop, _noop, _noop)
        for stage in ("plan", "execute", "verify"):
            event_id = f"{task.task_id}:{stage}:1"
            assert is_event_processed(store._db, event_id)

    def test_engine_exposes_definition_version(self, store) -> None:
        wdef = _make_wdef()
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        assert engine.version == wdef.version


class TestWorkflowEngineRetry:
    @pytest.mark.asyncio
    async def test_retry_succeeds_on_second_attempt(
        self, store, workflow_db: Path
    ) -> None:
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=0)
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        calls = {"n": 0}

        async def flaky_execute() -> str | None:
            calls["n"] += 1
            if calls["n"] < 2:
                raise RuntimeError("first attempt fails")
            return None

        await engine.run(task, _noop, flaky_execute, _noop)
        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.status == "completed"
        assert calls["n"] == 2

        # AC-5: both execute attempts carry an owner stamp and a
        # timeout(5)+margin(30) lease horizon (wflease001 REQ-005).
        rows = _attempt_lease_rows(workflow_db, task.task_id, "execute")
        assert len(rows) == 2
        for row in rows:
            assert row["owner_id"]
            assert _lease_delta_sec(row) == 35

    @pytest.mark.asyncio
    async def test_halt_after_max_attempts(self, store) -> None:
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=0)
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        async def always_fail() -> str | None:
            raise RuntimeError("always fails")

        with pytest.raises(WorkflowHaltError):
            await engine.run(task, _noop, always_fail, _noop)

        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.status == "halted"

    @pytest.mark.asyncio
    async def test_attempt_count_matches_max_attempts(self, store) -> None:
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=0)
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        async def always_fail() -> str | None:
            raise RuntimeError("fail")

        with pytest.raises(WorkflowHaltError):
            await engine.run(task, _noop, always_fail, _noop)

        assert _attempt_count(store._db, task.task_id, "execute") == 3

    @pytest.mark.asyncio
    async def test_unknown_stage_raises_workflow_stage_not_found_error(
        self, store
    ) -> None:
        """REQ-002: a stage_id absent from the definition raises a typed error and
        creates no attempt row (no silent 60-second timeout fallback)."""
        wdef = _make_wdef()
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        with pytest.raises(WorkflowStageNotFoundError, match="nonexistent"):
            await engine._run_stage_with_retry(task, "nonexistent", _noop)

        assert _attempt_count(store._db, task.task_id, "nonexistent") == 0

    @pytest.mark.asyncio
    async def test_retry_wait_constant_across_attempts(self, store) -> None:
        """REQ-004: the wait between retries is the configured value every time
        (no growth): max_attempts=3 sleeps exactly twice, [2, 2] not [2, 4]."""
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=2)
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        async def always_fail() -> str | None:
            raise RuntimeError("always fails")

        with patch("agent.workflow.workflow_engine.asyncio.sleep") as mock_sleep:
            with pytest.raises(WorkflowHaltError):
                await engine.run(task, _noop, always_fail, _noop)

        assert [c.args[0] for c in mock_sleep.await_args_list] == [2, 2]


class TestWorkflowEngineTimeout:
    @pytest.mark.asyncio
    async def test_timeout_raises_workflow_timeout_error(
        self, store, workflow_db: Path
    ) -> None:
        stages = [
            StageDefinition(id="plan", timeout_sec=5, retryable=False),
            StageDefinition(id="execute", timeout_sec=1, retryable=True),
            StageDefinition(id="verify", timeout_sec=5, retryable=False),
        ]
        policy = RetryPolicy(max_attempts=1, retry_wait_sec=0, retry_on=("exception",))
        wdef = WorkflowDef(
            name="default", version="1.0.0", stages=stages, retry_policy=policy
        )
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        async def slow_execute() -> str | None:
            await asyncio.sleep(10)
            return None

        # AC-2: deadline expiry raises exactly WorkflowTimeoutError, not a generic halt.
        with pytest.raises(WorkflowTimeoutError):
            await engine.run(task, _noop, slow_execute, _noop)

        # AC-5: the timed-out attempt row still carries the stamped lease
        # horizon: timeout(1)+margin(30).
        rows = _attempt_lease_rows(workflow_db, task.task_id, "execute")
        assert len(rows) == 1
        assert rows[0]["owner_id"]
        assert _lease_delta_sec(rows[0]) == 31

        # REQ-007: deadline expiry persists kind `timeout` on the attempt row.
        assert _attempt_error_kinds(workflow_db, task.task_id, "execute") == ["timeout"]


class TestWorkflowEngineRetryKinds:
    """wfretry001 AC-2/AC-3/AC-5/AC-6: kind-based retry semantics (REQ-002/003/005/006)."""

    @pytest.mark.asyncio
    async def test_inner_timeout_error_kind_exception_and_retried(
        self, store, workflow_db: Path
    ) -> None:
        """AC-2: an inner TimeoutError raised by the callback (well before its
        5 s stage deadline) persists kind exception and is retried when
        `exception` is in retry_on, instead of being relabeled WorkflowTimeoutError."""
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=0)  # shipped default retry_on
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        calls = {"n": 0}

        async def inner_timeout_execute() -> str | None:
            calls["n"] += 1
            if calls["n"] == 1:
                raise TimeoutError("inner timeout from callback")
            return None

        await engine.run(task, _noop, inner_timeout_execute, _noop)

        assert calls["n"] == 2
        assert _attempt_error_kinds(workflow_db, task.task_id, "execute") == [
            "exception",
            None,
        ]
        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.status == "completed"

    @pytest.mark.asyncio
    async def test_deadline_timeout_retried_when_kind_in_retry_on(
        self, store, workflow_db: Path
    ) -> None:
        """REQ-003: with `timeout` in retry_on, a deadline expiry consumes one
        budget unit and the retry can succeed."""
        stages = [
            StageDefinition(id="plan", timeout_sec=5, retryable=False),
            StageDefinition(id="execute", timeout_sec=1, retryable=True),
            StageDefinition(id="verify", timeout_sec=5, retryable=False),
        ]
        wdef = WorkflowDef(
            name="default",
            version="1.0.0",
            stages=stages,
            retry_policy=RetryPolicy(
                max_attempts=3, retry_wait_sec=0, retry_on=("exception", "timeout")
            ),
        )
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        calls = {"n": 0}

        async def slow_then_fast() -> str | None:
            calls["n"] += 1
            if calls["n"] == 1:
                await asyncio.sleep(10)
            return None

        await engine.run(task, _noop, slow_then_fast, _noop)

        assert calls["n"] == 2
        assert _attempt_error_kinds(workflow_db, task.task_id, "execute") == [
            "timeout",
            None,
        ]
        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.status == "completed"

    @pytest.mark.asyncio
    async def test_deadline_timeout_terminal_under_shipped_retry_on(
        self, store, workflow_db: Path
    ) -> None:
        """AC-3 / owner decision (Plan UNK-01): under the shipped retry_on
        ("exception",) a deadline expiry is terminal at once — one attempt row,
        no retry, WorkflowTimeoutError propagates, task halted."""
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=0)
        wdef.stages[1] = StageDefinition(id="execute", timeout_sec=1, retryable=True)
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        calls = {"n": 0}

        async def slow_execute() -> str | None:
            calls["n"] += 1
            await asyncio.sleep(10)
            return None

        with pytest.raises(WorkflowTimeoutError):
            await engine.run(task, _noop, slow_execute, _noop)

        assert calls["n"] == 1
        assert _attempt_error_kinds(workflow_db, task.task_id, "execute") == ["timeout"]
        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.status == "halted"

    @pytest.mark.asyncio
    async def test_exception_exhaustion_consumes_full_budget(
        self, store, workflow_db: Path
    ) -> None:
        """REQ-003: exception exhaustion halts only after consuming the full
        budget — attempt-row count equals max_attempts, all kind exception."""
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=0)
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        async def always_fail() -> str | None:
            raise RuntimeError("always fails")

        with pytest.raises(WorkflowHaltError):
            await engine.run(task, _noop, always_fail, _noop)

        assert _attempt_count(store._db, task.task_id, "execute") == 3
        assert (
            _attempt_error_kinds(workflow_db, task.task_id, "execute")
            == ["exception"] * 3
        )
        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.status == "halted"

    @pytest.mark.asyncio
    async def test_terminal_kind_no_backoff_and_single_attempt(
        self, store, workflow_db: Path
    ) -> None:
        """REQ-003: a kind not in retry_on is terminal at once — no backoff
        sleep and exactly one attempt row despite max_attempts=3."""
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=1)  # retry_on ("exception",)
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        async def failing_execute() -> str | None:
            raise WorkflowStageFailure("llm failed")

        with patch("agent.workflow.workflow_engine.asyncio.sleep") as mock_sleep:
            with pytest.raises(WorkflowStageFailure):
                await engine.run(task, _noop, failing_execute, _noop)
        mock_sleep.assert_not_called()

        assert _attempt_count(store._db, task.task_id, "execute") == 1

    @pytest.mark.asyncio
    async def test_llm_failure_persisted_kind_terminal_under_shipped_config(
        self, store, workflow_db: Path
    ) -> None:
        """REQ-005 / REQ-007 / owner decision (Plan UNK-02): a WorkflowStageFailure
        persists kind llm_failure on the attempt row and is terminal under the
        shipped retry_on, leaving the task failed and propagating unchanged."""
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=0)
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        async def failing_execute() -> str | None:
            raise WorkflowStageFailure(
                "llm failed",
                answer="partial",
                error_kind="CONNECT_ERROR",
                is_partial=True,
            )

        with pytest.raises(WorkflowStageFailure) as excinfo:
            await engine.run(task, _noop, failing_execute, _noop)

        assert excinfo.value.error_kind == "CONNECT_ERROR"
        assert excinfo.value.answer == "partial"
        assert excinfo.value.is_partial is True
        assert _attempt_error_kinds(workflow_db, task.task_id, "execute") == [
            "llm_failure"
        ]
        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.status == "failed"

    @pytest.mark.asyncio
    async def test_callback_halt_not_retried_even_when_exception_retryable(
        self, store, workflow_db: Path
    ) -> None:
        """AC-6 (engine half): a WorkflowHaltError raised by the stage callback
        is terminal even when retry_on includes exception — one attempt only."""
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=0)
        wdef.retry_policy = RetryPolicy(
            max_attempts=3, retry_wait_sec=0, retry_on=("exception", "timeout")
        )
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        calls = {"n": 0}

        async def halting_execute() -> str | None:
            calls["n"] += 1
            raise WorkflowHaltError("side effect attempted")

        with pytest.raises(WorkflowHaltError, match="side effect attempted"):
            await engine.run(task, _noop, halting_execute, _noop)

        assert calls["n"] == 1
        assert _attempt_count(store._db, task.task_id, "execute") == 1
        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.status == "halted"


class TestShippedRetryPolicyPin:
    """REQ-003 / AC-3: the shipped config/workflows/default.json policy pins
    timeout-not-retried / exception-retried behavior."""

    def test_shipped_retry_on_pins_exception_only(self) -> None:
        wdef = WorkflowLoader().load("default")
        assert wdef.retry_policy.retry_on == ("exception",)
        assert "timeout" not in wdef.retry_policy.retry_on
        assert "llm_failure" not in wdef.retry_policy.retry_on

    @pytest.mark.asyncio
    async def test_shipped_policy_timeout_terminal_and_exception_retried(
        self, store, workflow_db: Path
    ) -> None:
        """Engine behavior under the loaded shipped policy (stage timeouts
        shortened to 1 s for test runtime; the retry_policy itself is the shipped one)."""
        shipped = WorkflowLoader().load("default")
        stages = [
            StageDefinition(
                id=s.id,
                timeout_sec=1 if s.id == "execute" else 5,
                retryable=s.retryable,
            )
            for s in shipped.stages
        ]
        wdef = WorkflowDef(
            name=shipped.name,
            version=shipped.version,
            stages=stages,
            retry_policy=shipped.retry_policy,
        )

        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        async def slow_execute() -> str | None:
            await asyncio.sleep(10)
            return None

        with pytest.raises(WorkflowTimeoutError):
            await engine.run(task, _noop, slow_execute, _noop)
        assert _attempt_error_kinds(workflow_db, task.task_id, "execute") == ["timeout"]

        task2 = create_task(store._db, "s", 2, wdef.version, "wf-test")
        engine2 = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        calls = {"n": 0}

        async def flaky_execute() -> str | None:
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("first attempt fails")
            return None

        await engine2.run(task2, _noop, flaky_execute, _noop)
        assert calls["n"] == 2
        assert _attempt_error_kinds(workflow_db, task2.task_id, "execute") == [
            "exception",
            None,
        ]


class TestWorkflowEngineLeaseStamping:
    """AC-5: every engine-started attempt carries owner_id and a timeout+30 lease."""

    @pytest.mark.asyncio
    async def test_attempt_start_stamps_lease(self, store, workflow_db: Path) -> None:
        wdef = _make_wdef()
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        await engine.run(task, _noop, _noop, _noop)

        for stage in ("plan", "execute", "verify"):
            rows = _attempt_lease_rows(workflow_db, task.task_id, stage)
            assert len(rows) == 1, stage
            row = rows[0]
            assert row["owner_id"], stage
            # Stage fixtures use timeout_sec=5; expected horizon 35 s.
            assert _lease_delta_sec(row) == 35, stage


class TestWorkflowEngineIdempotency:
    @pytest.mark.asyncio
    async def test_skip_already_processed_stage(self, store) -> None:
        wdef = _make_wdef()
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        call_count = {"n": 0}

        async def counting_fn() -> str | None:
            call_count["n"] += 1
            return None

        # First run
        await engine.run(task, counting_fn, counting_fn, counting_fn)
        first_count = call_count["n"]

        # Second run — all event_ids already in processed_events → all skipped
        await engine.run(task, counting_fn, counting_fn, counting_fn)
        assert call_count["n"] == first_count  # no additional calls


class TestWorkflowEngineStages:
    """Regression guards for how WorkflowEngine.run() invokes its stages."""

    @pytest.mark.asyncio
    async def test_run_never_invokes_retry_stage(self, store) -> None:
        """Regression guard: WorkflowEngine.run() must never invoke a retry-labeled stage."""
        wdef = _make_wdef()
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        with patch.object(
            engine, "_run_stage", wraps=engine._run_stage
        ) as mock_run_stage:
            await engine.run(task, _noop, _noop, _noop)
            for call_args in mock_run_stage.call_args_list:
                stage_id = (
                    call_args[0][1]
                    if len(call_args[0]) > 1
                    else call_args[1].get("stage_id")
                )
                assert stage_id != "retry", (
                    "_run_stage was called with stage_id='retry' which should never happen"
                )


class TestRunStageWithRetryGeneralization:
    """_run_stage_with_retry gates retries on stage_def.retryable, not on stage_id.

    config/workflows/default.json declares retryable=false for plan/verify and
    retryable=true for execute — these tests lock that behavior in under the
    generalized wrapper (replacing the old hardcoded _run_execute_with_retry).
    """

    @pytest.mark.asyncio
    async def test_non_retryable_plan_stage_does_not_retry_on_failure(
        self, store
    ) -> None:
        """A retryable=false stage (plan) must fail on the first attempt, no retry loop."""
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=0)
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        calls = {"n": 0}

        async def failing_plan() -> str | None:
            calls["n"] += 1
            raise RuntimeError("plan always fails")

        with pytest.raises(RuntimeError, match="plan always fails"):
            await engine.run(task, failing_plan, _noop, _noop)

        assert calls["n"] == 1, "non-retryable stage must not be retried"
        assert _attempt_count(store._db, task.task_id, "plan") == 1

    @pytest.mark.asyncio
    async def test_non_retryable_verify_stage_does_not_retry_on_failure(
        self, store
    ) -> None:
        """A retryable=false stage (verify) must fail on the first attempt, no retry loop."""
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=0)
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        calls = {"n": 0}

        async def failing_verify() -> str | None:
            calls["n"] += 1
            raise RuntimeError("verify always fails")

        with pytest.raises(RuntimeError, match="verify always fails"):
            await engine.run(task, _noop, _noop, failing_verify)

        assert calls["n"] == 1, "non-retryable stage must not be retried"
        assert _attempt_count(store._db, task.task_id, "verify") == 1

    @pytest.mark.asyncio
    async def test_execute_success_verify_failure_marks_task_failed(
        self, store
    ) -> None:
        """INV-03: execute success then verify failure must leave task status as 'failed', not 'completed'."""
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=0)
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        async def failing_verify() -> str | None:
            raise RuntimeError("verify always fails")

        with pytest.raises(RuntimeError, match="verify always fails"):
            await engine.run(task, _noop, _noop, failing_verify)

        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.status == "failed"

    @pytest.mark.asyncio
    async def test_execute_retry_behavior_unchanged_under_generalized_wrapper(
        self, store
    ) -> None:
        """execute (retryable=true) still retries up to max_attempts via the shared wrapper."""
        wdef = _make_wdef(max_attempts=3, retry_wait_sec=0)
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )

        calls = {"n": 0}

        async def flaky_execute() -> str | None:
            calls["n"] += 1
            if calls["n"] < 2:
                raise RuntimeError("first attempt fails")
            return None

        await engine.run(task, _noop, flaky_execute, _noop)
        assert calls["n"] == 2
        assert _attempt_count(store._db, task.task_id, "execute") == 2


class TestBuildTurnControlMessage:
    """Turn-entry replay detection (toolexec001 REQ-008, row 08)."""

    def _stale_row(
        self,
        store,
        task_id: str,
        key: str,
        tool: str,
        retry_class: str,
        args_hash: str = "hash-1",
    ):
        store.record_tool_call(task_id, key, tool, retry_class, args_hash)
        store._db.execute(
            "UPDATE tool_call_state SET created_at=? WHERE idempotency_key=?",
            (time.time() - 3600, key),
        )
        store._db.commit()

    def test_retryable_interrupted_yields_replay_section(self, store) -> None:
        task = create_task(store._db, "s1", 1, "1.0.0", "wf")
        self._stale_row(store, task.task_id, "k1", "calculator__calculate", "retryable")
        engine = WorkflowEngine(
            _make_wdef(), store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        control = engine.build_turn_control_message(task.task_id)
        assert control is not None
        assert (
            "replay: tool=calculator__calculate args_hash=hash-1 state=interrupted"
            in control.text
        )
        assert "unreplayable" not in control.text
        # AC-004: the LLM-facing text names tool and hash, never the logical id.
        assert "k1" not in control.text
        # AC-003: the replayable row is the one row that produces a directive.
        (directive,) = control.directives
        assert directive.original_call_id == "k1"
        assert directive.args_hash == "hash-1"
        # Row was classified interrupted exactly once.
        row = store._db.execute(
            "SELECT state FROM tool_call_state WHERE idempotency_key='k1'"
        ).fetchone()
        assert row["state"] == "interrupted"

    def test_non_retryable_yields_unreplayable_section_not_replay(self, store) -> None:
        task = create_task(store._db, "s1", 1, "1.0.0", "wf")
        self._stale_row(
            store,
            task.task_id,
            "k2",
            "filesystem__write_file",
            "non_retryable",
            args_hash="hash-2",
        )
        engine = WorkflowEngine(
            _make_wdef(), store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        control = engine.build_turn_control_message(task.task_id)
        assert control is not None
        assert (
            "unreplayable: tool=filesystem__write_file args_hash=hash-2" in control.text
        )
        assert "replay: tool=filesystem__write_file" not in control.text
        assert "k2" not in control.text
        # AC-003: a non-retryable row produces no directive.
        assert control.directives == []

    def test_dispatched_stale_row_is_outcome_unknown_not_replay(self, store) -> None:
        """AC-6 (mcpdl001 REQ-009): a stale dispatched row becomes outcome_unknown
        and lands in the unreplayable section even when its retry_class is
        retryable — its request may already have executed server-side."""
        task = create_task(store._db, "s1", 1, "1.0.0", "wf")
        self._stale_row(
            store,
            task.task_id,
            "kd",
            "filesystem__write_file",
            "retryable",
            args_hash="hash-3",
        )
        store.finalize_tool_call("kd", "dispatched")
        store._db.execute(
            "UPDATE tool_call_state SET created_at=? WHERE idempotency_key='kd'",
            (time.time() - 3600,),
        )
        store._db.commit()
        engine = WorkflowEngine(
            _make_wdef(), store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        control = engine.build_turn_control_message(task.task_id)
        assert control is not None
        assert "replay:" not in control.text
        assert (
            "unreplayable: tool=filesystem__write_file args_hash=hash-3"
            " state=outcome_unknown" in control.text
        )
        assert "kd" not in control.text
        # AC-003: an outcome-unknown row joins the text but produces no directive.
        assert control.directives == []
        row = store._db.execute(
            "SELECT state FROM tool_call_state WHERE idempotency_key='kd'"
        ).fetchone()
        assert row["state"] == "outcome_unknown"

    def test_dispatch_starting_stale_row_stays_interrupted_replayable(
        self, store
    ) -> None:
        """REQ-009: dispatch_starting means nothing reached the wire — the row
        keeps today's interrupted replay semantics."""
        task = create_task(store._db, "s1", 1, "1.0.0", "wf")
        self._stale_row(store, task.task_id, "ks", "calculator__calculate", "retryable")
        store.finalize_tool_call("ks", "dispatch_starting")
        store._db.execute(
            "UPDATE tool_call_state SET created_at=? WHERE idempotency_key='ks'",
            (time.time() - 3600,),
        )
        store._db.commit()
        engine = WorkflowEngine(
            _make_wdef(), store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        control = engine.build_turn_control_message(task.task_id)
        assert control is not None
        assert (
            "replay: tool=calculator__calculate args_hash=hash-1 state=interrupted"
            in control.text
        )
        assert "ks" not in control.text
        assert [d.original_call_id for d in control.directives] == ["ks"]

    def test_no_rows_yields_none(self, store) -> None:
        task = create_task(store._db, "s1", 1, "1.0.0", "wf")
        engine = WorkflowEngine(
            _make_wdef(), store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        assert engine.build_turn_control_message(task.task_id) is None

    def test_fresh_pending_is_not_listed(self, store) -> None:
        task = create_task(store._db, "s1", 1, "1.0.0", "wf")
        store.record_tool_call(
            task.task_id, "k3", "calculator__calculate", "retryable", "hash-4"
        )
        engine = WorkflowEngine(
            _make_wdef(), store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        assert engine.build_turn_control_message(task.task_id) is None
        assert len(_pending_rows(store, task.task_id)) == 1

    def test_interrupted_rows_are_consumed_once(self, store) -> None:
        """Plan Design D1: consumption is the row's state transition, not a flag.
        The persisted `interrupted` row keeps producing the same directive until the
        replay moves it out of the replayable states; a row the replay left at
        `dispatch_starting` is still replayable (mcpdl001 REQ-009), so durable
        one-time consumption is recorded by the terminal state the replay reaches."""
        task = create_task(store._db, "s1", 1, "1.0.0", "wf")
        self._stale_row(store, task.task_id, "k4", "calculator__calculate", "retryable")
        engine = WorkflowEngine(
            _make_wdef(), store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        first = engine.build_turn_control_message(task.task_id)
        assert first is not None
        # Second turn-entry: the row is still `interrupted`, so the same directive
        # is reconstructed from the persisted row (the process may have restarted).
        second = engine.build_turn_control_message(task.task_id)
        assert second is not None
        assert [d.original_call_id for d in second.directives] == ["k4"]
        # The replay consumed the row: it reached a terminal state, so the next
        # turn entry lists nothing.
        store.finalize_tool_call("k4", "completed")
        assert engine.build_turn_control_message(task.task_id) is None

    def test_store_failure_returns_none_not_raise(self, store) -> None:
        task = create_task(store._db, "s1", 1, "1.0.0", "wf")
        engine = WorkflowEngine(
            _make_wdef(), store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        with patch.object(
            type(store),
            "classify_stale_pending",
            side_effect=sqlite3.OperationalError("boom"),
        ):
            assert engine.build_turn_control_message(task.task_id) is None

    def test_call_state_resolver_is_forwarded_to_the_store(self, store) -> None:
        """mcpdl004 REQ-005: turn entry hands the engine's resolver to stale
        classification. An engine built without one forwards None, so existing
        constructions classify rows exactly as before."""
        task = create_task(store._db, "s1", 1, "1.0.0", "wf")
        resolver: Any = object()
        seen: list[object] = []

        def fake(task_id, timeout_seconds, resolver=None):
            seen.append(resolver)
            return []

        with patch.object(type(store), "classify_stale_pending", side_effect=fake):
            engine = WorkflowEngine(
                _make_wdef(),
                store,
                call_state_resolver=resolver,
                pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES,
            )
            assert engine.build_turn_control_message(task.task_id) is None
        assert seen == [resolver]

        seen.clear()
        with patch.object(type(store), "classify_stale_pending", side_effect=fake):
            plain = WorkflowEngine(
                _make_wdef(), store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
            )
            assert plain.build_turn_control_message(task.task_id) is None
        assert seen == [None]

    def test_pending_timeout_constructor_larger_window(self, store) -> None:
        """SEQ-03: the constructor's pending_timeout_minutes sets the stale window —
        a 2h-old row stays 'pending' (not listed) when the configured window is 4h."""
        task = create_task(store._db, "s1", 1, "1.0.0", "wf")
        store.record_tool_call(
            task.task_id, "kt", "calculator__calculate", "retryable", "hash-5"
        )
        store._db.execute(
            "UPDATE tool_call_state SET created_at=? WHERE idempotency_key=?",
            (time.time() - 2 * 3600, "kt"),
        )
        store._db.commit()
        engine = WorkflowEngine(_make_wdef(), store, pending_timeout_minutes=240)
        # 4h window > 2h age -> still pending, so nothing is listed.
        assert engine.build_turn_control_message(task.task_id) is None

    def test_pending_timeout_constructor_smaller_window(self, store) -> None:
        """SEQ-03: a small configured window classifies an old row as interrupted —
        a 2h-old row is listed when the window is 1m."""
        task = create_task(store._db, "s1", 1, "1.0.0", "wf")
        store.record_tool_call(
            task.task_id, "kx", "calculator__calculate", "retryable", "hash-6"
        )
        store._db.execute(
            "UPDATE tool_call_state SET created_at=? WHERE idempotency_key=?",
            (time.time() - 2 * 3600, "kx"),
        )
        store._db.commit()
        engine = WorkflowEngine(_make_wdef(), store, pending_timeout_minutes=1)
        # 1m window << 2h age -> interrupted -> replay section present.
        control = engine.build_turn_control_message(task.task_id)
        assert control is not None
        assert "replay: tool=calculator__calculate args_hash=hash-6" in control.text
        assert "kx" not in control.text

    def test_pending_timeout_constructor_is_required(self, store) -> None:
        """flowrev017 REQ-002: the engine carries no default, so omitting the window
        raises TypeError naming pending_timeout_minutes."""
        engine_ctor: Any = WorkflowEngine
        with pytest.raises(TypeError, match="pending_timeout_minutes"):
            engine_ctor(_make_wdef(), store)


class TestEngineFacadeRouting:
    """Engine must route stage-start and artifact writes through the store facade.

    wfaudit015: the engine must never fetch a raw connection; every store
    interaction goes through the StateStore facade (document 02).
    """

    def _routing_wdef(self) -> WorkflowDef:
        # run() iterates plan -> execute -> verify; a missing stage is a typed
        # error (REQ-002), so every stage the engine visits must be defined.
        return WorkflowDef(
            name="default",
            version="1.0.0",
            stages=[
                StageDefinition(id="plan", timeout_sec=5, retryable=False),
                StageDefinition(id="execute", timeout_sec=5, retryable=False),
                StageDefinition(id="verify", timeout_sec=5, retryable=False),
            ],
            retry_policy=RetryPolicy(
                max_attempts=3, retry_wait_sec=0, retry_on=("exception",)
            ),
        )

    @pytest.mark.asyncio
    async def test_engine_stage_start_routes_through_facade(self, store) -> None:
        """Patching StateStore.begin_stage_if_new intercepts the engine's stage
        start; the engine composes the `{task_id}:plan:1` event id (REQ-005)."""
        wdef = self._routing_wdef()
        task = create_task(store._db, "s-routing", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        with patch(
            "agent.workflow.state_store.StateStore.begin_stage_if_new",
            return_value=None,
        ) as facade:
            await engine.run(task, _noop, _noop, _noop)
        # run() iterates plan -> execute -> verify; the plan stage-start is one
        # of the facade calls and carries the engine-composed event id (REQ-005).
        # The patched mock does not bind self, so args[0] is the event id.
        assert facade.called
        plan_event_ids = [
            c.args[0]
            for c in facade.call_args_list
            if c.args and c.args[0].endswith(":plan:1")
        ]
        assert f"{task.task_id}:plan:1" in plan_event_ids

    @pytest.mark.asyncio
    async def test_engine_never_arms_writer_interrupt(self, store) -> None:
        """A full engine run completes while StateStore.interrupt_when raises;
        the attempt row still exists, proving the engine stays on facade calls."""
        wdef = self._routing_wdef()
        task = create_task(store._db, "s-routing2", 1, wdef.version, "wf-test")
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        with patch(
            "agent.workflow.state_store.StateStore.interrupt_when",
            side_effect=AssertionError("engine must not arm a writer interrupt"),
        ):
            await engine.run(task, _noop, _noop, _noop)
        assert _attempt_count(store._db, task.task_id, "plan") == 1


class TestCapacityAdmissionAtTaskCreation:
    """REQ-005, AC-4: new task creation is refused at critical; existing tasks stay usable."""

    def _critical(self) -> RevalidationTracker:
        tracker = RevalidationTracker()
        tracker.record("workflow", CapacityLevel.CRITICAL, integrity_ok=True)
        return tracker

    def test_new_task_is_refused_at_critical(self, store, caplog) -> None:
        wdef = _make_wdef()
        with pytest.raises(RuntimeError, match="critical"):
            create_task(
                store._db, "s-cap", 1, wdef.version, "wf-cap", capacity=self._critical()
            )
        assert "refused" in caplog.text
        # No result is returned, so the caller cannot observe a created task, and no row exists.
        assert get_task_count(store._db, "s-cap") == 0

    def test_new_task_is_created_when_the_level_is_not_critical(self, store) -> None:
        wdef = _make_wdef()
        tracker = RevalidationTracker()
        tracker.record("workflow", CapacityLevel.WARNING, integrity_ok=True)
        task = create_task(
            store._db, "s-cap-warn", 1, wdef.version, "wf-cap", capacity=tracker
        )
        assert get_task_by_id(store._db, task.task_id) is not None
        assert get_task_count(store._db, "s-cap-warn") == 1

    def test_new_task_is_created_when_no_tracker_is_supplied(self, store) -> None:
        """A process that does not pass the tracker keeps the previous behavior."""
        wdef = _make_wdef()
        task = create_task(store._db, "s-cap-none", 1, wdef.version, "wf-cap")
        assert get_task_count(store._db, "s-cap-none") == 1
        assert task.status == "pending"

    def test_an_existing_task_is_still_readable_at_critical(self, store) -> None:
        """Only new creation is refused, so resume across a retained store keeps working."""
        wdef = _make_wdef()
        task = create_task(store._db, "s-cap-existing", 1, wdef.version, "wf-cap")
        with pytest.raises(RuntimeError, match="critical"):
            create_task(
                store._db,
                "s-cap-existing",
                2,
                wdef.version,
                "wf-cap",
                capacity=self._critical(),
            )
        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.task_id == task.task_id
        assert get_task_count(store._db, "s-cap-existing") == 1


class TestWorkflowEngineSpanOwnership:
    """flowrev007: engine spans come from the injected tracer or the shared no-op."""

    @pytest.mark.asyncio
    async def test_successful_run_records_run_and_stage_spans(self, store) -> None:
        wdef = _make_wdef()
        task = create_task(store._db, "s", 1, wdef.version, "wf-test")
        tracer = _RecordingTracer()
        engine = WorkflowEngine(
            wdef, store, tracer=tracer, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        await engine.run(task, _noop, _noop, _noop)
        assert [span.name for span in tracer.spans] == [
            "workflow.run",
            "workflow.stage",
            "workflow.stage",
            "workflow.stage",
        ]
        assert tracer.spans[0].attrs["workflow.task_id"] == task.task_id
        assert tracer.spans[0].attrs["workflow.version"] == wdef.version
        for index, stage_id in enumerate(("plan", "execute", "verify")):
            assert tracer.spans[1 + index].attrs["workflow.stage_id"] == stage_id
            assert tracer.spans[1 + index].attrs["workflow.attempt"] == 1

    def test_no_tracer_span_ctx_gives_shared_noop_span(self, store) -> None:
        from shared.otel_tracer import NoOpSpan

        wdef = _make_wdef()
        engine = WorkflowEngine(
            wdef, store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        with engine._span_ctx("workflow.stage") as span:
            assert isinstance(span, NoOpSpan)


class TestSessionScopedReplay:
    """Stale rows are read for the current task's session, not only the current task."""

    def _task(self, store, session_id: str | None, status: str | None = None) -> str:
        task = create_task(store._db, session_id, 1, "1.0.0", "wf")
        if status is not None:
            store.update_task_status(task.task_id, status)
        return task.task_id

    def _row(self, store, task_id: str, key: str, *, age_sec: float = 0.0) -> None:
        store.record_tool_call(task_id, key, "calc", "retryable", "hash-1")
        store._db.execute(
            "UPDATE tool_call_state SET created_at=? WHERE idempotency_key=?",
            (time.time() - age_sec, key),
        )
        store._db.commit()

    def _control(self, store, task_id: str):
        engine = WorkflowEngine(
            _make_wdef(), store, pending_timeout_minutes=_PENDING_TIMEOUT_MINUTES
        )
        return engine.build_turn_control_message(task_id)

    def _state(self, store, key: str) -> str:
        row = tool_call_state_ops.get_tool_call_state(store._db, key)
        assert row is not None
        return row.state

    @pytest.mark.parametrize("status", ["completed", "failed", "halted"])
    def test_ended_task_row_is_classified_without_timeout(
        self, store, status: str
    ) -> None:
        earlier = self._task(store, "s1", status)
        self._row(store, earlier, "k-early")
        current = self._task(store, "s1")

        control = self._control(store, current)

        assert control is not None
        (directive,) = control.directives
        assert directive.original_call_id == "k-early"
        assert directive.task_id == current

    def test_non_terminal_other_task_keeps_the_timeout(self, store) -> None:
        earlier = self._task(store, "s1", "running")
        self._row(store, earlier, "k-live")
        current = self._task(store, "s1")

        assert self._control(store, current) is None
        assert self._state(store, "k-live") == "pending"

        self._row(store, earlier, "k-old", age_sec=3600)
        control = self._control(store, current)
        assert control is not None
        assert [d.original_call_id for d in control.directives] == ["k-old"]

    def test_current_task_row_keeps_the_timeout(self, store) -> None:
        current = self._task(store, "s1")
        self._row(store, current, "k-now")

        assert self._control(store, current) is None

    def test_other_session_is_never_reported(self, store) -> None:
        other = self._task(store, "s2", "completed")
        self._row(store, other, "k-other", age_sec=3600)
        current = self._task(store, "s1")

        assert self._control(store, current) is None
        assert self._state(store, "k-other") == "pending"

    @pytest.mark.parametrize("session_id", ["", None])
    def test_empty_session_sees_only_its_own_rows(
        self, store, session_id: str | None
    ) -> None:
        other = self._task(store, session_id, "completed")
        self._row(store, other, "k-anon", age_sec=3600)
        current = self._task(store, session_id)

        assert self._control(store, current) is None
        assert self._state(store, "k-anon") == "pending"

    def test_dispatched_row_of_ended_task_is_unreplayable_only(self, store) -> None:
        earlier = self._task(store, "s1", "halted")
        self._row(store, earlier, "k-sent")
        store.finalize_tool_call("k-sent", "dispatched")
        current = self._task(store, "s1")

        control = self._control(store, current)

        assert control is not None
        assert control.directives == []
        assert "state=outcome_unknown" in control.text

    def test_reissued_key_moves_the_row_to_the_new_task(self, store) -> None:
        earlier = self._task(store, "s1", "completed")
        self._row(store, earlier, "k-move")
        current = self._task(store, "s1")

        store.record_tool_call(current, "k-move", "calc", "retryable", "hash-other")

        row = tool_call_state_ops.get_tool_call_state(store._db, "k-move")
        assert row is not None
        assert (row.task_id, row.args_hash) == (current, "hash-1")

    def test_retirement_moves_only_interrupted_rows(self, store) -> None:
        current = self._task(store, "s1")
        self._row(store, current, "k-int")
        self._row(store, current, "k-done")
        store.finalize_tool_call("k-int", "interrupted")
        store.finalize_tool_call("k-done", "completed")

        assert store.retire_replay_directives(["k-int", "k-done"]) == 1
        assert self._state(store, "k-int") == "reconciliation_required"
        assert self._state(store, "k-done") == "completed"
