"""Tests for scripts/shared/schema_fingerprint.py: the shared schema fingerprint
utility (Plan 20261110-095137 rows 01 and 19, REQ-002/REQ-005).

Drift cases use a small canonical DDL fixture and derive variants by string
edits, so each fixture drift is a schema difference and not a mutation that
could trip the comparison for the wrong reason. The canonical builds cover the
real DDL of the rag, session, workflow, and eventbus domains from the
existing builders.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pytest
from eventbus.db_tools import schema_sql as eventbus_schema_sql

from scripts.db.schema_sql import (
    build_rag_schema_sql,
    build_session_schema_sql,
    build_workflow_schema_sql,
)
from scripts.shared import schema_fingerprint

VEC_EXTENSION = "/opt/llm/sqlite-vec/vec0"
DIMS = 1024

REFUSAL_PHRASE = "The database does not match the current schema."

SMALL_CANONICAL = """
CREATE TABLE IF NOT EXISTS widgets (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(name) <= 32),
    qty INTEGER NOT NULL DEFAULT 0,
    UNIQUE (name)
);
CREATE INDEX IF NOT EXISTS idx_widgets_qty ON widgets(qty);
CREATE TABLE IF NOT EXISTS widget_audit (
    id INTEGER PRIMARY KEY,
    widget_id INTEGER NOT NULL REFERENCES widgets(id)
);
CREATE TRIGGER IF NOT EXISTS trg_widgets_audit
AFTER INSERT ON widgets
BEGIN
    INSERT INTO widget_audit (widget_id) VALUES (NEW.id);
END;
"""


def _canonical_ddls() -> dict[str, str]:
    return {
        "rag": build_rag_schema_sql(DIMS),
        "session": build_session_schema_sql(DIMS),
        "workflow": build_workflow_schema_sql(),
        "eventbus": eventbus_schema_sql(),
    }


def _extension_available() -> bool:
    try:
        conn = sqlite3.connect(":memory:")
        conn.enable_load_extension(True)
        conn.load_extension(VEC_EXTENSION)
        conn.close()
        return True
    except AttributeError, sqlite3.Error:
        return False


requires_vec_extension = pytest.mark.skipif(
    not _extension_available(), reason="sqlite-vec extension unavailable"
)


def _apply_full_ddl(ddl: str, *, load_vec_extension: bool) -> sqlite3.Connection:
    """Apply DDL verbatim (virtual tables included), mirroring production bootstrap."""
    conn = sqlite3.connect(":memory:")
    if load_vec_extension:
        conn.enable_load_extension(True)
        conn.load_extension(VEC_EXTENSION)
    conn.executescript(ddl)
    return conn


def _virtual_base_names(ddl: str) -> set[str]:
    """Return the virtual bases the canonical DDL declares (plan row 9)."""
    bases = schema_fingerprint._strip_virtual_statements(ddl)[1]
    return {name for name, _definition in bases}


def _fts5_bases(ddl: str) -> set[str]:
    """Return the virtual bases whose module is FTS5, the ones compared by text (row 9)."""
    bases = schema_fingerprint._strip_virtual_statements(ddl)[1]
    return {name for name, definition in bases if definition}


class TestCanonicalBuildsPass:
    @pytest.mark.parametrize("domain", ["rag", "session", "workflow", "eventbus"])
    def test_matching_build_passes_assertion(self, domain: str) -> None:
        ddl = _canonical_ddls()[domain]
        conn = _apply_full_ddl(ddl, load_vec_extension="vec0" in ddl)
        try:
            schema_fingerprint.assert_matches(conn, ddl, label=domain)
        finally:
            conn.close()

    @pytest.mark.parametrize("domain", ["rag", "session"])
    def test_virtual_bases_are_satisfied_without_extension(self, domain: str) -> None:
        """The stdlib-only fallback provisioning shape: an FTS5 base is satisfied by the
        definition text the stdlib module can create, while an extension-backed base is
        satisfied by its name alone."""
        ddl = _canonical_ddls()[domain]
        conn = schema_fingerprint.apply_ddl_in_memory(ddl)
        bases = schema_fingerprint._strip_virtual_statements(ddl)[1]
        try:
            for name, definition in bases:
                if definition:
                    conn.execute(definition)  # nosec B608 — text from the canonical DDL
                else:
                    conn.execute(f"CREATE TABLE {name} (id INTEGER PRIMARY KEY)")  # nosec B608 — names from the canonical DDL
            schema_fingerprint.assert_matches(conn, ddl, label=domain)
        finally:
            conn.close()

    def test_in_memory_apply_honours_an_explicit_pragma_stamp(self) -> None:
        conn = schema_fingerprint.apply_ddl_in_memory(
            "PRAGMA user_version = 6;\nCREATE TABLE t (id INTEGER);"
        )
        try:
            assert conn.execute("PRAGMA user_version").fetchone() == (6,)
        finally:
            conn.close()

    def test_canonical_eventbus_ddl_leaves_the_database_unstamped(self) -> None:
        # REQ-004: the canonical eventbus DDL no longer stamps a version; a fresh
        # apply leaves user_version 0 and the fingerprint gate ignores the value.
        conn = schema_fingerprint.apply_ddl_in_memory(eventbus_schema_sql())
        try:
            assert conn.execute("PRAGMA user_version").fetchone() == (0,)
        finally:
            conn.close()


class TestDomainShape:
    @requires_vec_extension
    def test_assert_matches_works_on_a_file_db_with_real_virtual_tables_without_reloading_extension(
        self, tmp_path: Path
    ) -> None:
        """A database built with real vec0/fts5 tables asserts cleanly when the
        checking connection has no extension loaded: the live virtual tables are
        recorded by name only, so their module is never needed."""
        ddl = build_rag_schema_sql(DIMS)
        db_path = tmp_path / "rag-fixture.sqlite"
        build = sqlite3.connect(db_path)
        build.enable_load_extension(True)
        build.load_extension(VEC_EXTENSION)
        build.executescript(ddl)
        build.close()
        conn = sqlite3.connect(db_path)
        try:
            schema_fingerprint.assert_matches(conn, ddl, label="rag-file")
        finally:
            conn.close()

    def test_eventbus_expected_equals_build(self) -> None:
        """Without virtual tables, expected_fingerprint(ddl) equals
        build_fingerprint(conn) for a database built from the same DDL."""
        ddl = eventbus_schema_sql()
        conn = _apply_full_ddl(ddl, load_vec_extension=False)
        try:
            assert schema_fingerprint.expected_fingerprint(
                ddl
            ) == schema_fingerprint.build_fingerprint(conn)
        finally:
            conn.close()

    def test_rag_fts5_base_carries_text_and_vec0_stays_name_only(self) -> None:
        """The FTS5 base is compared by text, the extension-backed base by name (REQ-001)."""
        expected = schema_fingerprint.expected_fingerprint(build_rag_schema_sql(DIMS))
        names = {str(entry[0]): entry for entry in expected}
        fts = names["chunks_fts"]
        assert "using fts5" in str(fts[1])
        assert fts[2:] == ((), (), (), ())
        assert names["chunks_vec"] == ("chunks_vec", "", (), (), (), ())

    def test_every_domain_compares_its_fts5_bases_by_text(self) -> None:
        """The split is per module: an FTS5 base carries its definition text, every other
        virtual base stays the name-only marker (REQ-001)."""
        for domain, ddl in _canonical_ddls().items():
            entries = schema_fingerprint.expected_fingerprint(ddl)
            names = {str(entry[0]): entry for entry in entries}
            for base in _fts5_bases(ddl):
                assert "using fts5" in str(names[base][1]), f"{domain}:{base}"
            for base in _virtual_base_names(ddl) - _fts5_bases(ddl):
                assert names[base][1] == "", f"{domain}:{base}"

    def test_plain_table_named_chunks_fts_is_refused(self) -> None:
        """AC-1: the name alone no longer satisfies the canonical FTS5 definition."""
        ddl = build_rag_schema_sql(DIMS)
        conn = schema_fingerprint.apply_ddl_in_memory(ddl)
        try:
            conn.execute("CREATE TABLE chunks_vec (id INTEGER PRIMARY KEY)")  # nosec B608 — name from the canonical DDL
            conn.execute("CREATE TABLE chunks_fts (id INTEGER PRIMARY KEY)")
            with pytest.raises(RuntimeError, match="definition differ") as excinfo:
                schema_fingerprint.assert_matches(conn, ddl, label="rag")
            assert "chunks_fts" in str(excinfo.value)
        finally:
            conn.close()

    def test_name_only_base_is_still_satisfied_by_a_plain_stand_in(self) -> None:
        """The pin for the extension-backed case: a stand-in table satisfies `vec0`."""
        ddl = build_rag_schema_sql(DIMS)
        conn = schema_fingerprint.apply_ddl_in_memory(ddl)
        try:
            conn.execute("CREATE TABLE chunks_vec (id INTEGER PRIMARY KEY)")
            conn.execute(
                "CREATE VIRTUAL TABLE chunks_fts USING fts5("
                "content, content = 'chunks', content_rowid = 'chunk_id', "
                "tokenize = 'unicode61')"
            )
            schema_fingerprint.assert_matches(conn, ddl, label="rag")
        finally:
            conn.close()

    @requires_vec_extension
    def test_rag_real_virtual_tables_compare_by_name_and_shadows_are_omitted(
        self,
    ) -> None:
        ddl = build_rag_schema_sql(DIMS)
        conn = _apply_full_ddl(ddl, load_vec_extension=True)
        try:
            live = schema_fingerprint.build_fingerprint(conn)
            live_names = {str(entry[0]) for entry in live}
            assert "chunks_vec" in live_names and "chunks_fts" in live_names
            shadows = {
                n for n in live_names if n.startswith(("chunks_vec_", "chunks_fts_"))
            }
            assert shadows, "the virtual modules create shadow tables"
            schema_fingerprint.assert_matches(
                conn, ddl, label="rag"
            )  # shadows do not refuse
        finally:
            conn.close()

    def test_expected_names_are_tables_plus_virtual_bases_for_every_domain(
        self,
    ) -> None:
        table_re = re.compile(r"CREATE TABLE IF NOT EXISTS (\w+)", re.IGNORECASE)
        for domain, ddl in _canonical_ddls().items():
            declared = set(table_re.findall(ddl)) | _virtual_base_names(ddl)
            expected = {
                str(entry[0]) for entry in schema_fingerprint.expected_fingerprint(ddl)
            }
            assert expected == declared, domain


class TestSmallFixtureDriftRefusals:
    """Each case applies a drifted DDL and asserts refusal against the canonical one."""

    def _refuses(self, drifted_ddl: str, *, label: str = "fixture") -> str:
        conn = _apply_full_ddl(drifted_ddl, load_vec_extension=False)
        try:
            with pytest.raises(RuntimeError) as excinfo:
                schema_fingerprint.assert_matches(conn, SMALL_CANONICAL, label=label)
        finally:
            conn.close()
        message = str(excinfo.value)
        assert label in message
        assert REFUSAL_PHRASE in message
        assert schema_fingerprint.REFUSAL_MESSAGE in message
        return message

    def test_matching_fixture_passes(self) -> None:
        conn = _apply_full_ddl(SMALL_CANONICAL, load_vec_extension=False)
        try:
            schema_fingerprint.assert_matches(conn, SMALL_CANONICAL, label="fixture")
        finally:
            conn.close()

    def test_missing_check_constraint_refuses(self) -> None:
        drifted = SMALL_CANONICAL.replace(
            "CHECK (length(name) <= 32)", "CHECK (length(name) <= 64)"
        )
        assert drifted != SMALL_CANONICAL
        message = self._refuses(drifted)
        assert "constraints differ" in message

    def test_extra_legacy_table_refuses(self) -> None:
        drifted = (
            SMALL_CANONICAL
            + "\nCREATE TABLE IF NOT EXISTS legacy_leftover (id INTEGER PRIMARY KEY);\n"
        )
        message = self._refuses(drifted)
        assert "unexpected table 'legacy_leftover'" in message

    def test_extra_column_refuses(self) -> None:
        drifted = SMALL_CANONICAL.replace(
            "qty INTEGER NOT NULL DEFAULT 0,",
            "qty INTEGER NOT NULL DEFAULT 0,\n    surprise TEXT,",
        )
        assert drifted != SMALL_CANONICAL
        message = self._refuses(drifted)
        assert "columns differ" in message

    def test_missing_index_refuses(self) -> None:
        drifted = SMALL_CANONICAL.replace(
            "CREATE INDEX IF NOT EXISTS idx_widgets_qty ON widgets(qty);", ""
        )
        assert drifted != SMALL_CANONICAL
        message = self._refuses(drifted)
        assert "indexes differ" in message

    def test_trigger_drift_refuses(self) -> None:
        drifted = SMALL_CANONICAL.replace(
            "AFTER INSERT ON widgets", "AFTER UPDATE ON widgets"
        )
        assert drifted != SMALL_CANONICAL
        message = self._refuses(drifted)
        assert "triggers differ" in message

    def test_missing_table_refuses(self) -> None:
        drifted = SMALL_CANONICAL.replace("widget_audit", "widget_auditz")
        assert drifted != SMALL_CANONICAL
        message = self._refuses(drifted)
        assert "missing table 'widget_audit'" in message


class TestDomainDriftRefusals:
    """One drift case per real domain DDL, asserted against the canonical build."""

    def _refuses(self, canonical_ddl: str, drifted_ddl: str, label: str) -> str:
        assert drifted_ddl != canonical_ddl
        conn = _apply_full_ddl(drifted_ddl, load_vec_extension="vec0" in drifted_ddl)
        try:
            with pytest.raises(RuntimeError) as excinfo:
                schema_fingerprint.assert_matches(conn, canonical_ddl, label=label)
        finally:
            conn.close()
        message = str(excinfo.value)
        assert REFUSAL_PHRASE in message
        return message

    def test_eventbus_check_drift_refuses(self) -> None:
        canonical = eventbus_schema_sql()
        drifted = canonical.replace(
            "CHECK (status IN ('pending', 'done', 'failed'))",
            "CHECK (status IN ('pending', 'done'))",
        )
        message = self._refuses(canonical, drifted, "eventbus")
        assert "dlq_outbox" in message

    def test_rag_trigger_drift_refuses(self) -> None:
        canonical = build_rag_schema_sql(DIMS)
        drifted = canonical.replace(
            "COALESCE(new.normalized_content, new.content)", "new.content"
        )
        message = self._refuses(canonical, drifted, "rag")
        assert "triggers differ" in message

    def test_session_index_drift_refuses(self) -> None:
        canonical = build_session_schema_sql(DIMS)
        drifted = canonical.replace(
            "CREATE INDEX IF NOT EXISTS idx_session_diagnostics_session",
            "CREATE INDEX IF NOT EXISTS idx_session_diagnostics_sessionz",
        )
        message = self._refuses(canonical, drifted, "session")
        assert "indexes differ" in message

    def test_workflow_extra_table_refuses(self) -> None:
        canonical = build_workflow_schema_sql()
        drifted = (
            canonical + "\nCREATE TABLE workflow_extra (id INTEGER PRIMARY KEY);\n"
        )
        message = self._refuses(canonical, drifted, "workflow")
        assert "unexpected table 'workflow_extra'" in message


class TestFts5DefinitionDriftRefusals:
    """Each case creates one drifted FTS5 definition on a scratch apply of the canonical
    non-virtual DDL and asserts refusal against the canonical definition (REQ-001, AC-2).
    FTS5 comes from the standard library, so no extension is loaded in this class.
    """

    def _refuses(self, fts_statement: str, *, label: str = "rag") -> str:
        canonical = build_rag_schema_sql(DIMS)
        conn = schema_fingerprint.apply_ddl_in_memory(canonical)
        try:
            # The extension-backed base is satisfied by its name alone, so the refusal
            # under test is the FTS5 definition and nothing else.
            conn.execute("CREATE TABLE chunks_vec (id INTEGER PRIMARY KEY)")  # nosec B608 — name from the canonical DDL
            conn.execute(fts_statement)
            with pytest.raises(RuntimeError) as excinfo:
                schema_fingerprint.assert_matches(conn, canonical, label=label)
        finally:
            conn.close()
        message = str(excinfo.value)
        assert label in message
        assert schema_fingerprint.REFUSAL_MESSAGE in message
        assert "definition differ" in message
        return message

    def test_tokenizer_drift_refuses(self) -> None:
        message = self._refuses(
            "CREATE VIRTUAL TABLE chunks_fts USING fts5(content, content = 'chunks', "
            "content_rowid = 'chunk_id', tokenize = 'porter unicode61')"
        )
        assert "porter unicode61" in message

    def test_column_list_drift_refuses(self) -> None:
        message = self._refuses(
            "CREATE VIRTUAL TABLE chunks_fts USING fts5(normalized_content, "
            "content = 'chunks', content_rowid = 'chunk_id', tokenize = 'unicode61')"
        )
        assert "normalized_content" in message

    def test_option_drift_refuses(self) -> None:
        message = self._refuses(
            "CREATE VIRTUAL TABLE chunks_fts USING fts5(content, content = 'chunks', "
            "content_rowid = 'rowid', tokenize = 'unicode61')"
        )
        assert "content_rowid = 'rowid'" in message

    def test_formatting_only_difference_does_not_refuse(self) -> None:
        """The same definition written with different spacing, comments, or line breaks
        compares equal, so the identity and the comparison agree on formatting (AC-2)."""
        canonical = build_rag_schema_sql(DIMS)
        conn = schema_fingerprint.apply_ddl_in_memory(canonical)
        try:
            conn.execute("CREATE TABLE chunks_vec (id INTEGER PRIMARY KEY)")  # nosec B608 — name from the canonical DDL
            conn.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts  USING fts5(\n"
                "    content,\n"
                "    content = 'chunks',  -- re-written spacing\n"
                "    content_rowid = 'chunk_id',\n"
                "    tokenize = 'unicode61'\n"
                ");"
            )
            schema_fingerprint.assert_matches(conn, canonical, label="rag")
        finally:
            conn.close()

    def test_punctuation_spacing_does_not_refuse(self) -> None:
        """`fts5(content` and `fts5( content` are the same definition, and so are
        `content,` and `content ,` (AC-2)."""
        canonical = build_rag_schema_sql(DIMS)
        conn = schema_fingerprint.apply_ddl_in_memory(canonical)
        try:
            conn.execute("CREATE TABLE chunks_vec (id INTEGER PRIMARY KEY)")  # nosec B608 — name from the canonical DDL
            conn.execute(
                "CREATE VIRTUAL TABLE chunks_fts USING fts5(content , "
                "content = 'chunks' , content_rowid = 'chunk_id' , tokenize = 'unicode61');"
            )
            schema_fingerprint.assert_matches(conn, canonical, label="rag")
        finally:
            conn.close()


class TestStatementSplitting:
    def test_trigger_bodies_survive_splitting(self) -> None:
        fragments = schema_fingerprint._split_statements(SMALL_CANONICAL)
        trigger_fragments = [f for f in fragments if "CREATE TRIGGER" in f]
        assert len(trigger_fragments) == 1
        fragment = trigger_fragments[0]
        assert fragment.count("BEGIN") == 1 and fragment.count("END") == 1
        assert "VALUES (NEW.id);" in fragment

    def test_small_fixture_trigger_fires_after_in_memory_apply(self) -> None:
        conn = schema_fingerprint.apply_ddl_in_memory(SMALL_CANONICAL)
        try:
            conn.execute("INSERT INTO widgets (name) VALUES ('a')")
            rows = conn.execute("SELECT widget_id FROM widget_audit").fetchall()
            assert rows == [(1,)]
        finally:
            conn.close()

    def test_rag_triggers_created_by_virtual_stripped_apply(self) -> None:
        conn = schema_fingerprint.apply_ddl_in_memory(build_rag_schema_sql(DIMS))
        try:
            names = {
                str(row[0])
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='trigger'"
                )
            }
            assert {"chunks_ai", "chunks_ad", "chunks_au", "chunks_vec_ad"} <= names
        finally:
            conn.close()


class TestColumnOnlyTableRefusals:
    """A canonical table with only columns is a real table, not a virtual marker."""

    CANONICAL = "CREATE TABLE t (a TEXT);"

    @pytest.mark.parametrize(
        "extra",
        [
            "CREATE INDEX idx_t_a ON t(a)",
            "CREATE TRIGGER trg_t AFTER INSERT ON t BEGIN SELECT 1; END",
            "CREATE TABLE t_extra (b TEXT)",
        ],
    )
    def test_extra_object_refuses(self, extra: str) -> None:
        conn = _apply_full_ddl(self.CANONICAL, load_vec_extension=False)
        try:
            conn.execute(extra)
            with pytest.raises(RuntimeError, match=REFUSAL_PHRASE):
                schema_fingerprint.assert_matches(conn, self.CANONICAL)
        finally:
            conn.close()
