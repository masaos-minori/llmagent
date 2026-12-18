"""tests/test_workflow_stage_persistence.py
Tests for workflow stage persistence: error_kind, error_detail, workflow_id, attempt_number.
"""

from __future__ import annotations

import uuid

import pytest
from agent.workflow.attempt_ops import finish_attempt
from agent.workflow.idempotency_ops import begin_stage_if_new
from agent.workflow.state_store import StateStore
from db.config import DbConfig
from db.create_schema import create_workflow_schema
from db.helper import SQLiteHelper
from db.schema_sql import build_workflow_schema_sql


@pytest.fixture
def db():
    helper = SQLiteHelper(db_path=":memory:")
    helper.open(write_mode=True)
    helper.executescript(build_workflow_schema_sql())
    yield helper
    helper.close()


@pytest.fixture
def store(tmp_path):
    cfg = DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
    )
    create_workflow_schema(db_config=cfg)
    helper = StateStore(db_config=cfg)
    yield helper
    helper.close()


def _insert_task(db: SQLiteHelper, workflow_id: str = "wf-test-1") -> str:
    task_id = str(uuid.uuid4())
    db.execute(
        "INSERT INTO tasks (task_id, workflow_id, workflow_version, status, task_nonce)"
        " VALUES (?, ?, '1.0.0', 'running', ?)",
        (task_id, workflow_id, task_id),
    )
    db.commit()
    return task_id


# --- error_kind and error_detail in attempts ---


def test_finish_attempt_persists_error_kind(db: SQLiteHelper) -> None:
    task_id = _insert_task(db)
    rec = begin_stage_if_new(db, "evt-ep-1", task_id, "stage1", lease_duration_sec=300)
    assert rec is not None
    finish_attempt(
        db,
        rec.attempt_id,
        "failed",
        error_msg="timed out",
        error_kind="timeout",
        error_detail="TimeoutError()",
    )
    row = db.execute(
        "SELECT error_kind, error_detail FROM attempts WHERE attempt_id=?",
        (rec.attempt_id,),
    ).fetchone()
    assert row[0] == "timeout"
    assert row[1] == "TimeoutError()"


def test_finish_attempt_null_error_kind_by_default(db: SQLiteHelper) -> None:
    task_id = _insert_task(db)
    rec = begin_stage_if_new(db, "evt-ep-2", task_id, "stage1", lease_duration_sec=300)
    assert rec is not None
    finish_attempt(db, rec.attempt_id, "completed")
    row = db.execute(
        "SELECT error_kind, error_detail FROM attempts WHERE attempt_id=?",
        (rec.attempt_id,),
    ).fetchone()
    assert row[0] is None
    assert row[1] is None


def test_finish_attempt_exception_kind(db: SQLiteHelper) -> None:
    task_id = _insert_task(db)
    rec = begin_stage_if_new(db, "evt-ep-3", task_id, "stage1", lease_duration_sec=300)
    assert rec is not None
    finish_attempt(
        db,
        rec.attempt_id,
        "failed",
        error_kind="exception",
        error_detail="ValueError('bad state')",
    )
    row = db.execute(
        "SELECT error_kind FROM attempts WHERE attempt_id=?", (rec.attempt_id,)
    ).fetchone()
    assert row[0] == "exception"


# --- workflow_id and attempt_number in artifacts ---


def test_record_artifact_with_workflow_id_and_attempt(store: StateStore) -> None:
    task_id = _insert_task(store._db, workflow_id="wf-art-test")
    ref = store.record_artifact(
        task_id,
        "stage1",
        "file:///out.txt",
        workflow_id="wf-art-test",
        attempt_number=2,
    )
    row = store._db.execute(
        "SELECT workflow_id, attempt_number FROM artifacts WHERE artifact_id=?",
        (ref.artifact_id,),
    ).fetchone()
    assert row[0] == "wf-art-test"
    assert row[1] == 2


def test_record_artifact_null_fields_by_default(store: StateStore) -> None:
    task_id = _insert_task(store._db)
    ref = store.record_artifact(task_id, "stage1", "file:///out.txt")
    row = store._db.execute(
        "SELECT workflow_id, attempt_number FROM artifacts WHERE artifact_id=?",
        (ref.artifact_id,),
    ).fetchone()
    assert row[0] is None
    assert row[1] is None


# --- workflow_id in processed_events ---


def test_begin_stage_if_new_persists_workflow_id(db: SQLiteHelper) -> None:
    task_id = _insert_task(db, workflow_id="wf-idp-test")
    event_id = str(uuid.uuid4())
    result = begin_stage_if_new(
        db,
        event_id,
        task_id,
        "stage1",
        workflow_id="wf-idp-test",
        lease_duration_sec=300,
    )
    assert result is not None
    row = db.execute(
        "SELECT workflow_id FROM processed_events WHERE event_id=?", (event_id,)
    ).fetchone()
    assert row[0] == "wf-idp-test"


def test_begin_stage_if_new_idempotent(db: SQLiteHelper) -> None:
    task_id = _insert_task(db)
    event_id = str(uuid.uuid4())
    first = begin_stage_if_new(db, event_id, task_id, "stage1", lease_duration_sec=300)
    second = begin_stage_if_new(db, event_id, task_id, "stage1", lease_duration_sec=300)
    assert first is not None
    assert second is None
