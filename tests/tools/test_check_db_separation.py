"""Tests for tools/check_db_separation.py."""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

from tools import check_db_separation as mod


def _ddl() -> dict[str, str]:
    return dict(mod._schema_ddl())


def _mdq_config(cfg: Path) -> None:
    """Write the agent.toml and eventbus.toml leaves the MDQ path fixtures share."""
    (cfg / "agent.toml").write_text(
        'rag_db_path = "/d/rag.sqlite"\n'
        'session_db_path = "/d/session.sqlite"\n'
        'workflow_db_path = "/d/workflow.sqlite"\n',
        encoding="utf-8",
    )
    (cfg / "eventbus.toml").write_text(
        'db_path = "/d/eventbus.sqlite"\n', encoding="utf-8"
    )


@pytest.mark.repo_scan
def test_live_repository_has_no_violations() -> None:
    assert mod.run_checks() == []


def test_detects_table_in_wrong_database() -> None:
    ddl = _ddl()
    ddl["eventbus"] += "\nCREATE TABLE IF NOT EXISTS tasks (id INTEGER);"
    problems = mod.check_table_ownership(ddl)
    assert any("belongs to workflow.sqlite" in p for p in problems)


def test_detects_unregistered_table() -> None:
    ddl = _ddl()
    ddl["rag"] += "\nCREATE TABLE IF NOT EXISTS extra (id INTEGER);"
    problems = mod.check_table_ownership(ddl)
    assert any("not in the inventory" in p for p in problems)


def test_detects_cross_db_foreign_key() -> None:
    ddl = _ddl()
    ddl["session"] += (
        "\nCREATE TABLE IF NOT EXISTS x (d INTEGER REFERENCES documents(doc_id));"
    )
    problems = mod.check_table_ownership(ddl)
    assert any("[cross-db-fk]" in p and "rag.sqlite" in p for p in problems)


def test_detects_cross_store_foreign_key_into_mdq() -> None:
    """A REFERENCES into the mdq-only index_state is a cross-store FK; the
    chunks -> documents reference inside MDQ_CANONICAL_DDL stays internal."""
    ddl = _ddl()
    ddl["session"] += (
        "\nCREATE TABLE IF NOT EXISTS x (m INTEGER REFERENCES index_state(k));"
    )
    problems = mod.check_table_ownership(ddl)
    assert any(
        "[cross-db-fk]" in p and "index_state" in p and "mdq.sqlite" in p
        for p in problems
    )
    assert not any(
        "[cross-db-fk]" in p and "mdq.sqlite REFERENCES" in p for p in problems
    )


def test_mcp_dedup_registered_in_inventory_and_ddl() -> None:
    """mcp_dedup owns exactly the ledger/identity tables its canonical DDL creates."""
    expected = frozenset({"dedup_call_state", "store_meta", "call_attempt_history"})
    assert mod.TABLE_OWNERSHIP["mcp_dedup"] == expected
    ddl = _ddl()
    created = {
        m.group("name")
        for m in mod._CREATE_RE.finditer(mod._strip_sql_comments(ddl["mcp_dedup"]))
    }
    assert created == expected
    assert mod.check_table_ownership(ddl) == []


def test_mdq_store_registered_in_ownership_inventory() -> None:
    """mdq owns exactly the tables its canonical DDL creates (ADR-008 :454)."""
    expected = frozenset({"documents", "chunks", "chunks_fts", "index_state"})
    assert mod.TABLE_OWNERSHIP["mdq"] == expected
    ddl = _ddl()
    created = {
        m.group("name")
        for m in mod._CREATE_RE.finditer(mod._strip_sql_comments(ddl["mdq"]))
    }
    assert created == expected
    assert mod.check_table_ownership(ddl) == []


def test_table_name_overlap_outside_allowlist_reported() -> None:
    """documents is allowlisted for the rag/mdq pair only; a third store is a finding."""
    assert mod.check_table_name_overlaps(_ddl()) == []
    ddl = _ddl()
    ddl["workflow"] += "\nCREATE TABLE IF NOT EXISTS documents (doc_id TEXT);"
    problems = mod.check_table_name_overlaps(ddl)
    assert any(
        "[table-name-overlap]" in p
        and "documents" in p
        and "workflow.sqlite" in p
        and "rag.sqlite" in p
        for p in problems
    )


def test_dedup_ledger_cannot_reuse_workflow_table_name() -> None:
    """One table name maps to exactly one database: dedup_call_state replaced the
    old tool_call_state collision with workflow.sqlite (Plan D-6)."""
    ddl = _ddl()
    ddl["mcp_dedup"] += "\nCREATE TABLE IF NOT EXISTS tool_call_state (key TEXT);"
    problems = mod.check_table_ownership(ddl)
    assert any("belongs to workflow.sqlite" in p for p in problems)


def test_detects_mcp_dedup_path_not_named_after_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = tmp_path / "config"
    cfg.mkdir()
    (cfg / "agent.toml").write_text(
        'rag_db_path = "/d/rag.sqlite"\n'
        'session_db_path = "/d/session.sqlite"\n'
        'workflow_db_path = "/d/workflow.sqlite"\n',
        encoding="utf-8",
    )
    (cfg / "eventbus.toml").write_text(
        'db_path = "/d/eventbus.sqlite"\n', encoding="utf-8"
    )
    (cfg / "shell_mcp_server.toml").write_text(
        '[dedup]\ndb_path = "/d/dedup_store.sqlite"\n', encoding="utf-8"
    )
    monkeypatch.setattr(mod, "CONFIG_DIR", cfg)
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    problems = mod.check_db_paths()
    assert any(
        "shell_mcp_server.toml" in p and "not named mcp_dedup.sqlite" in p
        for p in problems
    )


def test_detects_mcp_dedup_shared_path_with_core_db(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = tmp_path / "config"
    cfg.mkdir()
    (cfg / "agent.toml").write_text(
        'rag_db_path = "/d/rag.sqlite"\n'
        'session_db_path = "/d/session.sqlite"\n'
        'workflow_db_path = "/d/mcp_dedup.sqlite"\n',
        encoding="utf-8",
    )
    (cfg / "eventbus.toml").write_text(
        'db_path = "/d/eventbus.sqlite"\n', encoding="utf-8"
    )
    (cfg / "shell_mcp_server.toml").write_text(
        '[dedup]\ndb_path = "/d/mcp_dedup.sqlite"\n', encoding="utf-8"
    )
    monkeypatch.setattr(mod, "CONFIG_DIR", cfg)
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    problems = mod.check_db_paths()
    assert any("point to the same file" in p and "mcp_dedup" in p for p in problems)


def test_detects_vec0_outside_inventory() -> None:
    ddl = _ddl()
    ddl["workflow"] += (
        "\nCREATE VIRTUAL TABLE IF NOT EXISTS v USING vec0(id INTEGER PRIMARY KEY);"
    )
    problems = mod.check_table_ownership(ddl)
    assert any("[vec-scope] vec0 table 'v'" in p for p in problems)


def test_detects_shared_physical_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = tmp_path / "config"
    cfg.mkdir()
    (cfg / "agent.toml").write_text(
        'rag_db_path = "/d/rag.sqlite"\nsession_db_path = "/d/rag.sqlite"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(mod, "CONFIG_DIR", cfg)
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    problems = mod.check_db_paths()
    assert any("point to the same file" in p for p in problems)
    assert any("session_db_path" in p and "session.sqlite" in p for p in problems)


def test_detects_mdq_shared_physical_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """mdq_mcp_server.toml pointing at another store's file is a shared-path finding."""
    cfg = tmp_path / "config"
    cfg.mkdir()
    _mdq_config(cfg)
    (cfg / "mdq_mcp_server.toml").write_text(
        'db_path = "/d/rag.sqlite"\n', encoding="utf-8"
    )
    monkeypatch.setattr(mod, "CONFIG_DIR", cfg)
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    problems = mod.check_db_paths()
    assert any("point to the same file" in p and "mdq" in p for p in problems)


def test_detects_mdq_path_not_named_after_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The top-level db_path must name the file mdq.sqlite."""
    cfg = tmp_path / "config"
    cfg.mkdir()
    _mdq_config(cfg)
    (cfg / "mdq_mcp_server.toml").write_text(
        'db_path = "/d/mdq.db"\n', encoding="utf-8"
    )
    monkeypatch.setattr(mod, "CONFIG_DIR", cfg)
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    problems = mod.check_db_paths()
    assert any(
        "config/mdq_mcp_server.toml" in p and "not named mdq.sqlite" in p
        for p in problems
    )


def test_detects_mdq_path_key_absent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A file holding only the [dedup] table leaves the mdq store not-configured."""
    cfg = tmp_path / "config"
    cfg.mkdir()
    _mdq_config(cfg)
    (cfg / "mdq_mcp_server.toml").write_text(
        '[dedup]\ndb_path = "/d/mcp_dedup.sqlite"\n', encoding="utf-8"
    )
    monkeypatch.setattr(mod, "CONFIG_DIR", cfg)
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    problems = mod.check_db_paths()
    assert any(
        "config/mdq_mcp_server.toml db_path is not configured" in p for p in problems
    )


def test_detects_attach_and_qualified_access(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "bad.py").write_text(
        '"""Docstring: FROM rag.x is ignored."""\n'
        "A = \"ATTACH DATABASE 'x.db' AS other\"\n"
        'B = "SELECT * FROM rag.documents JOIN session.sessions"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(mod, "SCRIPTS_DIR", scripts)
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    problems = mod.check_cross_db_access()
    assert any("ATTACH statement" in p for p in problems)
    assert any("schema-qualified" in p for p in problems)
    assert len(problems) == 2


def test_detects_qualified_mdq_table_access(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """FROM mdq.<table> in a SQL string is a schema-qualified cross-store access."""
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "mdq_query.py").write_text(
        'A = "SELECT id FROM mdq.chunks"\n', encoding="utf-8"
    )
    monkeypatch.setattr(mod, "SCRIPTS_DIR", scripts)
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    problems = mod.check_cross_db_access()
    assert any("schema-qualified table access" in p for p in problems)


def test_detects_attach_of_mdq_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ATTACH DATABASE 'mdq.sqlite' AS mdqdb in a SQL string is a finding."""
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "mdq_attach.py").write_text(
        "A = \"ATTACH DATABASE 'mdq.sqlite' AS mdqdb\"\n", encoding="utf-8"
    )
    monkeypatch.setattr(mod, "SCRIPTS_DIR", scripts)
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    problems = mod.check_cross_db_access()
    assert any("ATTACH statement" in p for p in problems)


_HELPER_RAG_SESSION = (
    "class H:\n"
    "    def __init__(self, resolved: str) -> None:\n"
    '        self._default_load_vec = resolved in ("rag", "session")\n'
    '        if resolved == "session" and not db_cfg.session_vector_enabled:\n'
    "            self._default_load_vec = False\n"
)


def _fake_scripts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, helper_source: str
) -> None:
    db_dir = tmp_path / "scripts" / "db"
    db_dir.mkdir(parents=True)
    (db_dir / "helper.py").write_text(helper_source, encoding="utf-8")
    monkeypatch.setattr(mod, "SCRIPTS_DIR", tmp_path / "scripts")
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)


def test_default_load_vec_rule_accepts_rag_and_session(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_scripts(tmp_path, monkeypatch, _HELPER_RAG_SESSION)
    assert mod.check_vec_loading() == []


def test_default_load_vec_rule_rejects_rag_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = _HELPER_RAG_SESSION.replace(
        'resolved in ("rag", "session")', 'resolved == "rag"'
    )
    _fake_scripts(tmp_path, monkeypatch, old)
    problems = mod.check_vec_loading()
    assert any("[vec-scope]" in p and "_default_load_vec" in p for p in problems)


def test_default_load_vec_rule_rejects_extra_target(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wide = _HELPER_RAG_SESSION.replace(
        '("rag", "session")', '("rag", "session", "workflow")'
    )
    _fake_scripts(tmp_path, monkeypatch, wide)
    problems = mod.check_vec_loading()
    assert any("[vec-scope]" in p and "_default_load_vec" in p for p in problems)


def test_session_vector_mode_rule_rejects_a_helper_without_the_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plain = (
        "class H:\n"
        "    def __init__(self, resolved: str) -> None:\n"
        '        self._default_load_vec = resolved in ("rag", "session")\n'
    )
    _fake_scripts(tmp_path, monkeypatch, plain)
    problems = mod.check_vec_loading()
    assert any("[vec-scope]" in p and "session_vector_enabled" in p for p in problems)
