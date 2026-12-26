"""tests/db/test_session_vector_mode.py

Mode matrix for the vector-disabled session database (ADR-008 DD-09, DD-24, INV-21).

Every case runs without the sqlite-vec extension: the configuration's `sqlite_vec_so`
points at a path that does not exist, so any attempt to load it fails the case. The
cases prove that a vector-disabled `session.sqlite` is created, opened, read, written,
retained, checked and recovered FTS-only, that both modes reject a database of the other
mode, and that Episodic tables belong to `session.sqlite` only.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest
from agent.commands.command_defs_list import _COMMANDS
from agent.memory import write_ops
from agent.memory.enums import EventType
from agent.memory.models import EpisodicEvent
from db.config import DbConfig
from db.create_schema import create_session_schema
from db.episodic_retention import EpisodicRetentionPolicy, run_retention
from db.helper import SQLiteHelper
from db.recovery_verification import _run_logical_verification
from db.schema_sql import (
    build_rag_schema_sql,
    build_session_schema_sql,
    build_workflow_schema_sql,
)
from db.session_consistency import check_session_consistency, is_consistent
from shared.vector_validation import get_embedding_dims

_EPISODIC_TABLES = ("episodic_events", "episodic_events_fts", "episodic_relations")

_POLICY = EpisodicRetentionPolicy(
    periods={
        "failure": 180,
        "resolution": 180,
        "review_finding": 180,
        "investigation_result": 90,
        "work_result": 90,
        "decision_history": 365,
    },
    batch_size=500,
    max_rows_per_cycle=1000,
    importance_threshold=0.8,
    recurrence_step=0,
)


@pytest.fixture
def disabled_cfg(tmp_path: Path) -> DbConfig:
    """A vector-disabled configuration whose extension path cannot be loaded."""
    return DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
        sqlite_vec_so="/nonexistent/vec0.so",
        session_vector_enabled=False,
    )


def _event(event_id: str) -> EpisodicEvent:
    return EpisodicEvent(
        event_id=event_id,
        event_type=EventType.FAILURE,
        content=f"alpha beta {event_id}",
        summary=f"summary {event_id}",
        branch="main",
    )


def _tables(cfg: DbConfig) -> set[str]:
    with SQLiteHelper("session", db_config=cfg).open() as db:
        return {
            row[0]
            for row in db.fetchall("SELECT name FROM sqlite_master WHERE type='table'")
        }


class TestVectorDisabledLifecycle:
    def test_create_open_read_write_without_the_extension(
        self, disabled_cfg: DbConfig
    ) -> None:
        create_session_schema(disabled_cfg)
        tables = _tables(disabled_cfg)
        assert set(_EPISODIC_TABLES) <= tables
        assert "episodic_events_vec" not in tables

        write_ops.save_event(
            _event("e1"), [0.1, 0.2, 0.3, 0.4], 4, db_config=disabled_cfg
        )
        with SQLiteHelper("session", db_config=disabled_cfg).open() as db:
            assert db.fetchall("SELECT event_id FROM episodic_events") == [("e1",)]
            hits = db.fetchall(
                "SELECT event_id FROM episodic_events_fts WHERE episodic_events_fts MATCH ?",
                ("alpha",),
            )
        assert [row[0] for row in hits] == ["e1"]

    def test_retention_runs_without_the_vector_table(
        self, disabled_cfg: DbConfig
    ) -> None:
        create_session_schema(disabled_cfg)
        write_ops.save_event(_event("old"), None, None, db_config=disabled_cfg)
        with SQLiteHelper("session", db_config=disabled_cfg).open(
            write_mode=True
        ) as db:
            db.execute(
                "UPDATE episodic_events SET resolution_state = 'resolved', "
                "event_time = strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-400 days') "
                "WHERE event_id = ?",
                ("old",),
            )
            db.commit()
            result = run_retention(db, _POLICY)
        assert result.deleted == 1

    def test_consistency_check_passes_in_the_disabled_mode(
        self, disabled_cfg: DbConfig
    ) -> None:
        create_session_schema(disabled_cfg)
        write_ops.save_event(_event("e1"), None, None, db_config=disabled_cfg)
        with SQLiteHelper("session", db_config=disabled_cfg).open() as db:
            report = check_session_consistency(
                db, vector_enabled=db.session_vector_enabled
            )
        assert is_consistent(report) is True

    def test_restore_verification_accepts_a_disabled_database(
        self, disabled_cfg: DbConfig
    ) -> None:
        create_session_schema(disabled_cfg)
        consistent, detail = _run_logical_verification(
            disabled_cfg, Path(disabled_cfg.session_db_path), "session"
        )
        assert consistent is True
        assert detail is None


class TestBothModesRejectAnIncompatibleSchema:
    def test_disabled_database_is_refused_by_the_enabled_mode(
        self, disabled_cfg: DbConfig
    ) -> None:
        create_session_schema(disabled_cfg)
        enabled = replace(disabled_cfg, session_vector_enabled=True)
        consistent, _detail = _run_logical_verification(
            enabled, Path(disabled_cfg.session_db_path), "session"
        )
        assert consistent is False

    def test_enabled_shaped_database_is_refused_by_the_disabled_mode(
        self, tmp_path: Path, disabled_cfg: DbConfig
    ) -> None:
        path = Path(disabled_cfg.session_db_path)
        conn = sqlite3.connect(str(path))
        conn.executescript(
            build_session_schema_sql(get_embedding_dims(), vector_enabled=False)
            + "CREATE TABLE episodic_events_vec (event_id TEXT PRIMARY KEY, embedding BLOB);"
        )
        conn.commit()
        conn.close()
        consistent, _detail = _run_logical_verification(disabled_cfg, path, "session")
        assert consistent is False


class TestEpisodicTableOwnership:
    """ADR-008 INV-21: Episodic Memory tables exist only in `session.sqlite`."""

    @pytest.mark.parametrize("vector_enabled", [True, False])
    def test_session_ddl_declares_the_episodic_tables(
        self, vector_enabled: bool
    ) -> None:
        ddl = build_session_schema_sql(4, vector_enabled=vector_enabled)
        for name in _EPISODIC_TABLES:
            assert name in ddl
        assert ("episodic_events_vec" in ddl) is vector_enabled

    def test_no_other_store_declares_an_episodic_table(self) -> None:
        for ddl in (build_rag_schema_sql(4), build_workflow_schema_sql()):
            assert "episodic_" not in ddl


_MEMORY_NAME = re.compile(r"memor|semantic|pinned", re.IGNORECASE)
_TABLE_NAME = re.compile(
    r"CREATE\s+(?:VIRTUAL\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)", re.IGNORECASE
)


class TestEpisodicMemoryModel:
    """ADR-008 INV-21 memory-model scope: no second long-term memory store, no user CRUD."""

    @pytest.mark.parametrize("vector_enabled", [True, False])
    def test_no_store_declares_a_long_term_memory_table_besides_episodic(
        self, vector_enabled: bool
    ) -> None:
        ddls = (
            build_rag_schema_sql(4),
            build_workflow_schema_sql(),
            build_session_schema_sql(4, vector_enabled=vector_enabled),
        )
        tables = {name for ddl in ddls for name in _TABLE_NAME.findall(ddl)}
        assert "episodic_events" in tables  # the regex really reads the DDL
        assert [t for t in tables if _MEMORY_NAME.search(t)] == []

    def test_episodic_memory_slash_commands_are_list_delete_and_rebuild(self) -> None:
        # INV-21 permits operator list and delete but no add or edit. Rebuilding the
        # derived full-text index reads the events only.
        usages = [u for command in _COMMANDS for u in command.usages()]
        assert usages  # the registry is not empty
        assert [
            u for u in usages if re.search(r"memor|episodic", u, re.IGNORECASE)
        ] == [
            "/session memory-list [query]",
            "/session memory-delete <event_id>",
            "/session memory-rebuild-fts",
        ]
