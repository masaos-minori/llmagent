"""
tests/test_regression_diagnostic_persist.py
Regression tests: diagnostic persistence isolation.

Locks down:
  - DiagnosticStore.fetch() excludes rows from a different session_id.
  - Entries saved with session_id=None are stored and retrievable via direct query.
  - AgentSession.save_diagnostic() routes to session_diagnostics, not messages.
"""

from __future__ import annotations

import sqlite3
from unittest.mock import patch

import pytest
from agent.config_dataclasses import DiagnosticsConfig
from agent.diagnostic_store import DiagnosticStore

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import FakeSQLiteHelper as _FakeSQLiteHelper
from tests.agent._session_test_store import session_ddl

_SCHEMA_SQL = session_ddl()


@pytest.fixture
def fake_db() -> _FakeSQLiteHelper:
    conn = sqlite3.connect(":memory:")
    conn.executescript(_SCHEMA_SQL)
    return _FakeSQLiteHelper(conn)


class TestDiagnosticCrossSessionIsolation:
    def test_fetch_excludes_different_session(self, fake_db: _FakeSQLiteHelper) -> None:
        """fetch(session_id=2) returns empty when only session_id=1 has diagnostics."""
        with patch("agent.diagnostic_store.SQLiteHelper", return_value=fake_db):
            store = DiagnosticStore(
                session_id=1,
                diagnostics_cfg=DiagnosticsConfig(),
                db_config=MIN_DB_CONFIG,
            )
            store.save(session_id=1, kind="session_summary", content="session 1 entry")

            results = store.fetch(session_id=2)

        assert results == []

    def test_fetch_returns_own_session_entries(
        self, fake_db: _FakeSQLiteHelper
    ) -> None:
        """fetch(session_id=1) returns entries saved for session_id=1."""
        with patch("agent.diagnostic_store.SQLiteHelper", return_value=fake_db):
            store = DiagnosticStore(
                session_id=1,
                diagnostics_cfg=DiagnosticsConfig(),
                db_config=MIN_DB_CONFIG,
            )
            store.save(session_id=1, kind="session_summary", content="session 1 entry")

            results = store.fetch(session_id=1)

        assert len(results) == 1
        assert results[0]["content"] == "session 1 entry"

    def test_fetch_two_stores_same_db_isolation(
        self, fake_db: _FakeSQLiteHelper
    ) -> None:
        """Two stores sharing DB: each sees only its own session's diagnostics."""
        with patch("agent.diagnostic_store.SQLiteHelper", return_value=fake_db):
            store1 = DiagnosticStore(
                session_id=1,
                diagnostics_cfg=DiagnosticsConfig(),
                db_config=MIN_DB_CONFIG,
            )
            store2 = DiagnosticStore(
                session_id=2,
                diagnostics_cfg=DiagnosticsConfig(),
                db_config=MIN_DB_CONFIG,
            )

            store1.save(session_id=1, kind="session_summary", content="for session 1")

            assert store2.fetch(session_id=2) == []
            assert len(store1.fetch(session_id=1)) == 1


class TestDiagnosticNullSessionId:
    def test_null_session_id_entry_stored(self, fake_db: _FakeSQLiteHelper) -> None:
        """Diagnostics saved with session_id=None are stored and retrievable."""
        with patch("agent.diagnostic_store.SQLiteHelper", return_value=fake_db):
            store = DiagnosticStore(
                session_id=None,
                diagnostics_cfg=DiagnosticsConfig(),
                db_config=MIN_DB_CONFIG,
            )
            store.save(
                kind="llm_transport_error", session_id=None, content="conn error"
            )

            rows = fake_db._conn.execute(
                "SELECT id, session_id, kind, content, created_at FROM session_diagnostics WHERE session_id IS NULL"
            ).fetchall()

        assert len(rows) == 1
        assert rows[0][1] is None


class TestSaveDiagnosticRoutesToDiagnosticsTable:
    def test_save_diagnostic_does_not_write_to_messages(
        self, fake_db: _FakeSQLiteHelper
    ) -> None:
        """AgentSession.save_diagnostic() must not insert into the messages table."""
        from agent.session import AgentSession

        fake_db._conn.executescript(_SCHEMA_SQL)

        with (
            patch("agent.session.SQLiteHelper", return_value=fake_db),
            patch("agent.session_message_repo.SQLiteHelper", return_value=fake_db),
            patch("agent.diagnostic_store.SQLiteHelper", return_value=fake_db),
        ):
            session = AgentSession(db_config=MIN_DB_CONFIG)
            session.start()
            session.save_diagnostic("transport error")

        rows = fake_db.fetchall(
            "SELECT COUNT(*) FROM messages WHERE session_id = ?", (session.session_id,)
        )
        assert rows[0][0] == 0

    def test_save_diagnostic_writes_to_session_diagnostics(
        self, fake_db: _FakeSQLiteHelper
    ) -> None:
        """AgentSession.save_diagnostic() writes to session_diagnostics."""
        from agent.session import AgentSession

        fake_db._conn.executescript(_SCHEMA_SQL)

        with (
            patch("agent.session.SQLiteHelper", return_value=fake_db),
            patch("agent.session_message_repo.SQLiteHelper", return_value=fake_db),
            patch("agent.diagnostic_store.SQLiteHelper", return_value=fake_db),
        ):
            session = AgentSession(db_config=MIN_DB_CONFIG)
            session.start()
            session.save_diagnostic("transport error")

        rows = fake_db.fetchall(
            "SELECT kind, content FROM session_diagnostics WHERE session_id = ?",
            (session.session_id,),
        )
        assert len(rows) == 1
        assert rows[0][0] == "llm_transport_error"
