"""tests/agent/workflow/test_adapter_store_ownership.py

The adapter never closes the store it is injected with: the store stays usable
after a turn.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from agent.orchestrator import Orchestrator
from agent.workflow.models import RetryPolicy, StageDefinition, WorkflowDef
from agent.workflow.state_store import StateStore
from agent.workflow.task_ops import create_task
from agent.workflow.workflow_engine import WorkflowEngine
from db.config import DbConfig
from db.create_schema import create_workflow_schema

from tests.agent.test_orchestrator import _make_ctx, _make_orchestrator


def _definition() -> WorkflowDef:
    return WorkflowDef(
        name="default",
        version="1.0.0",
        stages=[
            StageDefinition(id="plan", timeout_sec=5, retryable=False),
            StageDefinition(id="execute", timeout_sec=5, retryable=False),
            StageDefinition(id="verify", timeout_sec=5, retryable=False),
        ],
        retry_policy=RetryPolicy(
            max_attempts=1, retry_wait_sec=0, retry_on=("exception",)
        ),
    )


@pytest.fixture
def ownership(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Orchestrator]:
    """A real orchestrator and adapter over a temporary workflow.sqlite.

    Mirrors the wiring in ``test_session_diagnostics_wiring``: the typed database
    configuration is supplied through the context so every ``StateStore`` opens the same
    temp file, and the execute stage plus audit entry points are stubbed so a full turn
    runs.
    """
    cfg = DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
    )
    with patch("agent.orchestrator.WorkflowLoader") as loader:
        create_workflow_schema(db_config=cfg)
        loader.return_value.load.return_value = _definition()
        monkeypatch.setattr("agent.orchestrator.StateStore", StateStore)
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.WorkflowEngine", WorkflowEngine
        )
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.create_task", create_task, raising=False
        )

        ctx = _make_ctx()
        ctx.cfg.db = cfg
        ctx.session.session_id = "ownership-session"
        ctx.services = None
        ctx.stats.stat_partial_completions = 0
        orch = _make_orchestrator(ctx)

        async def _execute_stage(
            *_a: object, **_k: object
        ) -> tuple[str, str | None, bool]:
            return ("answer", None, False)

        monkeypatch.setattr(
            orch._workflow_adapter, "_run_execute_stage", _execute_stage, raising=True
        )
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.audit_workflow_start", MagicMock()
        )
        monkeypatch.setattr(
            "agent.workflow_engine_adapter.audit_stage_completed", MagicMock()
        )
        try:
            yield orch
        finally:
            orch._state_store.close()


class TestAdapterStoreOwnership:
    @pytest.mark.asyncio
    async def test_injected_store_stays_usable_after_a_turn(
        self, ownership: Orchestrator
    ) -> None:
        orch = ownership
        injected = orch._state_store

        await orch._execute_turn("hello")

        assert injected._db.conn is not None
        rows = injected._db.fetchall("SELECT task_id FROM tasks")
        assert len(rows) >= 1
