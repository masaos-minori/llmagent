"""tests/db/test_schema_validation_per_database.py

Per-database drift matrix (adrrev005 REQ-003/REQ-005, row 20).

For each of rag, session, workflow, eventbus, mcp_dedup, mdq: four drift cases
(missing CHECK, extra legacy table, extra column, missing index) make the
domain's real open/startup entry refuse the database with the explicit
archive-and-recreate error, leaving the file unchanged. A clean baseline
built from the same canonical DDL passes the same entry.

Domains whose canonical schema declares no table CHECK or no CREATE INDEX
(mdq, rag) carry the closest structural substitute, documented per entry:
mdq uses its FOREIGN KEY and its PRIMARY KEY autoindex; rag uses the table-level
UNIQUE that backs its only index. A mutation that changes nothing is caught by
the baseline-vs-mutant fingerprint guard, so a substitute can never silently
degrade into a no-op.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

import pytest
from agent.services.workflow_schema import check_workflow_schema
from db.config import DbConfig
from db.create_schema import create_rag_schema, create_session_schema
from db.helper import SQLiteHelper
from db.schema_sql import (
    build_rag_schema_sql,
    build_session_schema_sql,
    build_workflow_schema_sql,
)
from eventbus.db_tools import ensure as eventbus_ensure
from eventbus.db_tools import schema_sql as eventbus_schema_sql
from mcp_servers.mdq.db_schema import _CREATE_STATEMENTS, create_production_tables
from shared.mcp_dedup import _CANONICAL_DDL as dedup_canonical_ddl
from shared.mcp_dedup import _USER_VERSION as dedup_user_version
from shared.mcp_dedup import DedupStore, DedupStoreError
from shared.schema_fingerprint import REFUSAL_MESSAGE, build_fingerprint

_VEC0_STATEMENT_RE = re.compile(
    r"CREATE VIRTUAL TABLE IF NOT EXISTS \w+ USING vec0\(.*?\);",
    re.DOTALL,
)


def _without_vec0(sql: str) -> str:
    """Return canonical DDL with vec0 statements removed.

    Mirrors tests/db/test_create_schema.py: the fingerprint gate is exercised
    without loading sqlite-vec. fts5 statements stay; fts5 ships with SQLite.
    """
    return _VEC0_STATEMENT_RE.sub("", sql)


def _executescript(path: Path, sql: str) -> None:
    conn = sqlite3.connect(path)
    try:
        conn.executescript(sql)
        conn.commit()
    finally:
        conn.close()


def _fingerprint(path: Path) -> tuple:
    conn = sqlite3.connect(path)
    try:
        return build_fingerprint(conn)
    finally:
        conn.close()


def _append_mutated(canonical: str, extra_sql: str) -> str:
    """Canonical DDL plus a trailing mutation statement."""
    return f"{canonical.rstrip()}\n{extra_sql}"


@dataclass(frozen=True)
class _Domain:
    """One row of the per-database matrix: entry, canonical DDL, drift knobs."""

    name: str
    entry: Callable[[Path], str | None]
    canonical: Callable[[], str]
    primary_table: str
    # Substring removed from the canonical text to produce the "missing CHECK"
    # mutant. mdq declares no CHECK: its FOREIGN KEY is the substitute.
    check_snippet: str
    # For drop_index_by_name domains: the index name whose CREATE is followed
    # by a DROP. Otherwise the substring removed to produce the "missing index"
    # mutant, replaced by index_replacement. Domains without a CREATE INDEX
    # (rag, mdq) remove the constraint that backs their only index.
    index_snippet: str
    index_replacement: str = ""
    drop_index_by_name: bool = True
    # Extra step applied to a freshly DDL-built file before the entry runs.
    # mcp_dedup needs it: the store open (REQ-006) requires the identity a real
    # first-initialization writes (store_meta row, user_version stamp,
    # installation marker), which raw DDL alone does not produce.
    post_build: Callable[[Path], None] | None = None
    # Table planted by the "extra legacy table" mutant. Defaults to a generic
    # throwaway; mcp_dedup pins the real pre-change table name so the mutant
    # models the migration this release actually replaced.
    extra_table_ddl: str = "CREATE TABLE drift_legacy (id INTEGER PRIMARY KEY);"


def _refusal(entry: Callable[[], object]) -> str | None:
    """Run an open/startup entry; return its refusal text, or None when accepted."""
    try:
        result = entry()
    except (RuntimeError, DedupStoreError) as exc:
        # DedupStoreError wraps the fingerprint refusal for the dedup store open
        # (the typed start-state taxonomy added for store identity continuity).
        return str(exc)
    if isinstance(result, tuple) and hasattr(result, "valid"):
        # SchemaCheckResult: preflight entries report refusals, not raises.
        return None if result.valid else result.error
    return None


@contextmanager
def _rag_entry_patches(db_file: Path, canonical: str):
    """Yield the typed configuration the entry point is given; no configuration file is read."""
    cfg = DbConfig(rag_db_path=str(db_file), session_db_path=str(db_file.parent / "s"))
    with (
        patch("db.create_schema.build_rag_schema_sql", return_value=canonical),
        patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
    ):
        yield cfg


@contextmanager
def _session_entry_patches(db_file: Path, canonical: str):
    """Yield the typed configuration the entry point is given; no configuration file is read."""
    cfg = DbConfig(rag_db_path=str(db_file.parent / "r"), session_db_path=str(db_file))
    with (
        patch("db.create_schema.build_session_schema_sql", return_value=canonical),
        patch.object(SQLiteHelper, "_load_vec_extension", return_value=None),
    ):
        yield cfg


_RAG_CANONICAL = _without_vec0(build_rag_schema_sql(8))
_SESSION_CANONICAL = _without_vec0(build_session_schema_sql(8))
_MDQ_CANONICAL = ";\n".join(_CREATE_STATEMENTS) + ";"


def _entry_rag(path: Path) -> str | None:
    with _rag_entry_patches(path, _RAG_CANONICAL) as cfg:
        return _refusal(lambda: create_rag_schema(cfg))


def _entry_session(path: Path) -> str | None:
    with _session_entry_patches(path, _SESSION_CANONICAL) as cfg:
        return _refusal(lambda: create_session_schema(cfg))


def _entry_workflow(path: Path) -> str | None:
    """The typed configuration the workflow entry is given; no configuration file is read."""
    cfg = DbConfig(
        rag_db_path=str(path.parent / "r"),
        session_db_path=str(path.parent / "s"),
        workflow_db_path=str(path),
    )
    result = check_workflow_schema(cfg)
    return None if result.valid else result.error


def _entry_eventbus(path: Path) -> str | None:
    return _refusal(lambda: eventbus_ensure(path))


def _entry_dedup(path: Path) -> str | None:
    def _open() -> None:
        store = DedupStore(str(path))
        store.close()

    return _refusal(_open)


_DEDUP_UUID = "00000000-0000-4000-8000-000000000001"
_DEDUP_MARKER_NAME = ".mcp_dedup_installed"


def _stamp_dedup_identity(path: Path) -> None:
    """Give a DDL-built dedup file the identity a real store initialization writes.

    Without this the store open would refuse on a missing identity row or the
    user_version stamp before the fingerprint gate under test is reached, and
    the drift refusal would name the wrong check.
    """
    conn = sqlite3.connect(path)
    try:
        conn.execute(
            "INSERT INTO store_meta (store_uuid, generation, schema_fingerprint,"
            " config_fingerprint, created_epoch) VALUES (?, 1, ?, ?, ?)",
            (_DEDUP_UUID, "0" * 64, "1" * 64, 1700000000.0),
        )
        conn.execute(f"PRAGMA user_version = {dedup_user_version}")
        conn.commit()
    finally:
        conn.close()
    (path.parent / _DEDUP_MARKER_NAME).write_text(
        f"{_DEDUP_UUID}\n1\n", encoding="utf-8"
    )


def _entry_mdq(path: Path) -> str | None:
    def _open() -> None:
        conn = sqlite3.connect(path)
        try:
            create_production_tables(conn, str(path), 5000)
        finally:
            conn.close()

    return _refusal(_open)


_DOMAINS: tuple[_Domain, ...] = (
    _Domain(
        name="rag",
        entry=_entry_rag,
        canonical=lambda: _RAG_CANONICAL,
        primary_table="chunks",
        check_snippet="CHECK (chunk_index >= 0),",
        # rag declares no CREATE INDEX; the table-level UNIQUE is its only
        # index (sqlite_autoindex_chunks_1).
        index_snippet="UNIQUE (doc_id, chunk_index),",
        drop_index_by_name=False,
    ),
    _Domain(
        name="session",
        entry=_entry_session,
        canonical=lambda: _SESSION_CANONICAL,
        primary_table="messages",
        # The retired memory table carried this CHECK, so the substitute is a CHECK the canonical
        # DDL still declares, on the canonical event row. The trailing comma is dropped because the
        # CHECK is inline in the column definition; keeping it would make the mutant invalid SQL.
        check_snippet="CHECK (recurrence >= 1)",
        index_snippet="idx_session_diagnostics_session",
    ),
    _Domain(
        name="workflow",
        entry=_entry_workflow,
        canonical=build_workflow_schema_sql,
        primary_table="tasks",
        check_snippet="CHECK (status IN ('pending', 'running', 'completed', 'failed', 'halted'))",
        index_snippet="idx_tool_call_state_task_state",
    ),
    _Domain(
        name="eventbus",
        entry=_entry_eventbus,
        canonical=eventbus_schema_sql,
        primary_table="events",
        check_snippet="CHECK (status IN ('pending', 'done', 'failed'))",
        index_snippet="idx_events_topic",
    ),
    _Domain(
        name="mcp_dedup",
        entry=_entry_dedup,
        canonical=lambda: dedup_canonical_ddl,
        primary_table="dedup_call_state",
        check_snippet="CHECK (status IN ('pending', 'completed', 'failed', 'interrupted'))",
        index_snippet="idx_dcs_updated",
        post_build=_stamp_dedup_identity,
        # The pre-change store was a single tool_call_state table; planting it
        # as the extra table models the real stale-file collision, not a generic
        # throwaway.
        extra_table_ddl=(
            "CREATE TABLE tool_call_state ("
            "key TEXT PRIMARY KEY, tool_name TEXT NOT NULL, args_hash TEXT NOT NULL,"
            " status TEXT NOT NULL, snapshot_json TEXT NOT NULL,"
            " created_epoch REAL NOT NULL, updated_epoch REAL NOT NULL);"
        ),
    ),
    _Domain(
        name="mdq",
        entry=_entry_mdq,
        canonical=lambda: _MDQ_CANONICAL,
        primary_table="chunks",
        # mdq declares no CHECK: removing the chunks FK is the constraint case.
        check_snippet=" REFERENCES documents(doc_id) ON DELETE CASCADE",
        # mdq declares no CREATE INDEX: dropping the documents PRIMARY KEY
        # removes its only index (sqlite_autoindex_documents_1).
        index_snippet="doc_id TEXT PRIMARY KEY",
        index_replacement="doc_id TEXT NOT NULL",
        drop_index_by_name=False,
    ),
)

_DOMAIN_IDS = [d.name for d in _DOMAINS]


def _mutate_missing_check(domain: _Domain, canonical: str) -> str:
    assert domain.check_snippet in canonical, (
        f"{domain.name}: CHECK substitute no longer in the canonical DDL"
    )
    return canonical.replace(domain.check_snippet, "", 1)


def _mutate_missing_index(domain: _Domain, canonical: str) -> str:
    assert domain.index_snippet in canonical, (
        f"{domain.name}: index (or index-backing constraint) no longer in the "
        "canonical DDL"
    )
    if domain.drop_index_by_name:
        return _append_mutated(canonical, f"DROP INDEX {domain.index_snippet};")
    return canonical.replace(domain.index_snippet, domain.index_replacement, 1)


def _mutate_extra_table(domain: _Domain, canonical: str) -> str:
    return _append_mutated(canonical, domain.extra_table_ddl)


def _mutate_extra_column(domain: _Domain, canonical: str) -> str:
    return _append_mutated(
        canonical, f"ALTER TABLE {domain.primary_table} ADD COLUMN drift_column TEXT;"
    )


def _build(tmp_path: Path, domain: _Domain, ddl: str, label: str) -> Path:
    path = tmp_path / f"{domain.name}-{label}.sqlite"
    _executescript(path, ddl)
    if domain.post_build is not None:
        domain.post_build(path)
    return path


def _assert_refused(tmp_path: Path, domain: _Domain, mutated_ddl: str) -> None:
    canonical = domain.canonical()
    baseline = _build(tmp_path, domain, canonical, "baseline")
    mutant = _build(tmp_path, domain, mutated_ddl, "mutant")
    # A mutation that does not actually change the shape cannot pass the gate;
    # guard against a silently degraded mutation before blaming the gate.
    assert _fingerprint(mutant) != _fingerprint(baseline), (
        f"{domain.name}: mutation produced no schema change"
    )

    before = _fingerprint(mutant)
    error = domain.entry(mutant)
    assert error is not None, f"{domain.name}: drifted database was accepted"
    assert REFUSAL_MESSAGE in error
    assert _fingerprint(mutant) == before, f"{domain.name}: entry modified the file"


class TestCleanBaseline:
    """The gate accepts what the same canonical DDL built."""

    @pytest.mark.parametrize("domain", _DOMAINS, ids=_DOMAIN_IDS)
    def test_baseline_passes(self, tmp_path: Path, domain: _Domain) -> None:
        baseline = _build(tmp_path, domain, domain.canonical(), "clean")
        assert domain.entry(baseline) is None


class TestFourDrifts:
    """Each drift case refuses the domain's real open/startup entry."""

    @pytest.mark.parametrize("domain", _DOMAINS, ids=_DOMAIN_IDS)
    def test_missing_check(self, tmp_path: Path, domain: _Domain) -> None:
        _assert_refused(
            tmp_path, domain, _mutate_missing_check(domain, domain.canonical())
        )

    @pytest.mark.parametrize("domain", _DOMAINS, ids=_DOMAIN_IDS)
    def test_extra_legacy_table(self, tmp_path: Path, domain: _Domain) -> None:
        _assert_refused(
            tmp_path, domain, _mutate_extra_table(domain, domain.canonical())
        )

    @pytest.mark.parametrize("domain", _DOMAINS, ids=_DOMAIN_IDS)
    def test_extra_column(self, tmp_path: Path, domain: _Domain) -> None:
        _assert_refused(
            tmp_path, domain, _mutate_extra_column(domain, domain.canonical())
        )

    @pytest.mark.parametrize("domain", _DOMAINS, ids=_DOMAIN_IDS)
    def test_missing_index(self, tmp_path: Path, domain: _Domain) -> None:
        _assert_refused(
            tmp_path, domain, _mutate_missing_index(domain, domain.canonical())
        )


class TestCanonicalSessionShape:
    """The canonical Episodic shape the session domain declares (amem003 REQ-001).

    The drift matrix already refuses a missing CHECK or a missing index for whatever
    snippet the session entry names, so this class pins the canonical entries
    themselves: the event, relation, FTS, and Vector declarations, the canonical index
    set, and the refusal for a canonical CHECK, index, or FTS definition mutation.
    """

    _SESSION = next(d for d in _DOMAINS if d.name == "session")

    _TABLES = (
        "episodic_events",
        "episodic_relations",
        "episodic_events_fts",
        "episodic_events_vec",
    )
    _INDEXES = (
        "idx_episodic_events_type",
        "idx_episodic_events_repository",
        "idx_episodic_events_branch",
        "idx_episodic_events_event_time",
        "idx_episodic_events_session",
        "idx_episodic_events_turn",
        "idx_episodic_events_tool_call",
    )
    _EVENT_TYPE_CHECK = (
        "CHECK (event_type IN ('failure', 'resolution', 'review_finding', "
        "'investigation_result', 'work_result', 'decision_history'))"
    )
    _FTS_TOKENIZER = "tokenize      = 'unicode61'"

    def test_canonical_entries_are_declared(self) -> None:
        """Every canonical table and index the Plan names is in the Session DDL."""

        ddl = build_session_schema_sql(8)
        for name in self._TABLES:
            assert f"IF NOT EXISTS {name}" in ddl, f"canonical table {name} missing"
        for name in self._INDEXES:
            assert f"CREATE INDEX IF NOT EXISTS {name}" in ddl, (
                f"canonical index {name} missing"
            )

    def test_canonical_event_type_check_drift_refused(self, tmp_path: Path) -> None:
        assert self._EVENT_TYPE_CHECK in _SESSION_CANONICAL
        _assert_refused(
            tmp_path,
            self._SESSION,
            _SESSION_CANONICAL.replace(self._EVENT_TYPE_CHECK, "", 1),
        )

    def test_canonical_index_drift_refused(self, tmp_path: Path) -> None:
        _assert_refused(
            tmp_path,
            self._SESSION,
            _append_mutated(
                _SESSION_CANONICAL, "DROP INDEX idx_episodic_events_event_time;"
            ),
        )

    def test_canonical_fts_definition_drift_refused(self, tmp_path: Path) -> None:
        """An FTS5 entry is compared by statement text, so a tokenizer change refuses."""

        assert self._FTS_TOKENIZER in _SESSION_CANONICAL
        _assert_refused(
            tmp_path,
            self._SESSION,
            _SESSION_CANONICAL.replace(self._FTS_TOKENIZER, "tokenize = 'ascii'", 1),
        )

    def test_canonical_vector_entry_is_name_only(self) -> None:
        """The optional Vector entry is compared by name only (UNK-01 in the fingerprint
        module), so this test pins its declaration, not its shape."""

        ddl = build_session_schema_sql(8)
        assert (
            "CREATE VIRTUAL TABLE IF NOT EXISTS episodic_events_vec USING vec0(" in ddl
        )
        assert "embedding float[8] distance_metric=L2" in ddl


class TestIdentityMismatch:
    """mcp_dedup only (REQ-005/REQ-006): the identity stamp and the store_meta
    row are part of the canonical shape. A stamped, identity-bearing baseline
    is accepted; a store missing the stamp or the identity row is refused with
    the archive-and-recreate guidance and left byte-identical."""

    _DEDUP = next(d for d in _DOMAINS if d.name == "mcp_dedup")

    def test_baseline_carries_identity_stamp_and_row(self, tmp_path: Path) -> None:
        baseline = _build(tmp_path, self._DEDUP, self._DEDUP.canonical(), "identity")
        assert self._DEDUP.entry(baseline) is None
        conn = sqlite3.connect(baseline)
        try:
            assert (
                int(conn.execute("PRAGMA user_version").fetchone()[0])
                == dedup_user_version
            )
            assert conn.execute("SELECT 1 FROM store_meta").fetchone() is not None
        finally:
            conn.close()
        assert (baseline.parent / _DEDUP_MARKER_NAME).is_file()

    def test_missing_stamp_refused(self, tmp_path: Path) -> None:
        store = _build(tmp_path, self._DEDUP, self._DEDUP.canonical(), "nostamp")
        conn = sqlite3.connect(store)
        conn.execute("PRAGMA user_version = 0")
        conn.commit()
        conn.close()
        before = _fingerprint(store)
        error = self._DEDUP.entry(store)
        assert error is not None, "an unstamped store was accepted"
        assert REFUSAL_MESSAGE in error
        assert _fingerprint(store) == before

    def test_missing_identity_row_refused(self, tmp_path: Path) -> None:
        store = _build(tmp_path, self._DEDUP, self._DEDUP.canonical(), "norow")
        conn = sqlite3.connect(store)
        conn.execute("DELETE FROM store_meta")
        conn.commit()
        conn.close()
        before = _fingerprint(store)
        error = self._DEDUP.entry(store)
        assert error is not None, "an identity-row-less store was accepted"
        assert REFUSAL_MESSAGE in error
        assert _fingerprint(store) == before
