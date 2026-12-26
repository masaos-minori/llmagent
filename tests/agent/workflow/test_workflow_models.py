"""tests/test_workflow_models.py
Unit tests for agent/workflow/models.py — dataclass construction and WorkflowDef.get_stage.
"""

from __future__ import annotations

from typing import Any

import pytest
from agent.workflow.models import (
    ArtifactRef,
    AttemptRecord,
    RetryPolicy,
    StageDefinition,
    TaskRecord,
    WorkflowDef,
)


class TestTaskRecord:
    def test_create(self) -> None:
        r = TaskRecord(
            task_id="t1",
            session_id="s1",
            turn_number=3,
            workflow_version="1.0.0",
            status="pending",
            task_nonce="s1:3",
            created_at="2026-01-01T00:00:00+00:00",
            updated_at="2026-01-01T00:00:00+00:00",
        )
        assert r.task_id == "t1"
        assert r.status == "pending"


class TestAttemptRecord:
    def test_create_minimal(self) -> None:
        r = AttemptRecord(
            attempt_id="a1",
            task_id="t1",
            stage_id="plan",
            status="running",
            started_at="2026-01-01T00:00:00+00:00",
            owner_id="host-test",
            lease_expires_at="2026-01-01T01:00:00+00:00",
        )
        assert r.ended_at is None
        assert r.error_msg is None
        assert r.owner_id == "host-test"
        assert r.lease_expires_at == "2026-01-01T01:00:00+00:00"

    def test_create_with_error(self) -> None:
        r = AttemptRecord(
            attempt_id="a1",
            task_id="t1",
            stage_id="execute",
            status="failed",
            started_at="2026-01-01T00:00:00+00:00",
            owner_id="host-test",
            lease_expires_at="2026-01-01T01:00:00+00:00",
            ended_at="2026-01-01T00:01:00+00:00",
            error_msg="timeout",
        )
        assert r.error_msg == "timeout"
        assert r.owner_id == "host-test"
        assert r.lease_expires_at == "2026-01-01T01:00:00+00:00"

    def test_requires_owner_and_lease(self) -> None:
        """REQ-004: owner_id and lease_expires_at are mandatory on AttemptRecord."""
        attempt_ctor: Any = AttemptRecord
        with pytest.raises(TypeError):
            attempt_ctor(
                attempt_id="a1",
                task_id="t1",
                stage_id="plan",
                status="running",
                started_at="2026-01-01T00:00:00+00:00",
            )


class TestArtifactRef:
    def test_create(self) -> None:
        ref = ArtifactRef(
            artifact_id="ar1",
            task_id="t1",
            stage_id="execute",
            uri="file:///tmp/result.json",
            created_at="2026-01-01T00:00:00+00:00",
        )
        assert ref.uri == "file:///tmp/result.json"


class TestWorkflowDef:
    def _make_wdef(self) -> WorkflowDef:
        stages = [
            StageDefinition(id="plan", timeout_sec=30, retryable=False),
            StageDefinition(id="execute", timeout_sec=120, retryable=True),
            StageDefinition(id="verify", timeout_sec=10, retryable=False),
        ]
        policy = RetryPolicy(max_attempts=3, retry_wait_sec=1, retry_on=("exception",))
        return WorkflowDef(
            name="default", version="1.0.0", stages=stages, retry_policy=policy
        )

    def test_get_stage_found(self) -> None:
        wdef = self._make_wdef()
        stage = wdef.get_stage("execute")
        assert stage is not None
        assert stage.id == "execute"
        assert stage.retryable is True

    def test_get_stage_not_found(self) -> None:
        wdef = self._make_wdef()
        assert wdef.get_stage("nonexistent") is None

    def test_retry_on_required(self) -> None:
        policy_ctor: Any = RetryPolicy
        with pytest.raises(TypeError):
            policy_ctor(max_attempts=3, retry_wait_sec=1)

    def test_workflow_def_requires_all_three(self) -> None:
        policy = RetryPolicy(max_attempts=3, retry_wait_sec=1, retry_on=("exception",))
        stages = [StageDefinition(id="plan", timeout_sec=1, retryable=False)]
        # All three supplied constructs.
        WorkflowDef(name="x", version="1.0.0", stages=stages, retry_policy=policy)
        # Omitting stages or retry_policy raises TypeError.
        def_ctor: Any = WorkflowDef
        with pytest.raises(TypeError):
            def_ctor(name="x", version="1.0.0", stages=stages)
        with pytest.raises(TypeError):
            def_ctor(name="x", version="1.0.0", retry_policy=policy)

    def test_empty_stages_raises_value_error(self) -> None:
        policy = RetryPolicy(max_attempts=3, retry_wait_sec=1, retry_on=("exception",))
        with pytest.raises(ValueError, match="at least one stage"):
            WorkflowDef(name="x", version="1.0.0", stages=[], retry_policy=policy)
