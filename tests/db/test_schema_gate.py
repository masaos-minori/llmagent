"""tests/db/test_schema_gate.py
Unit tests for the db.schema_gate CLI used by deploy/init_db.sh and setup_services.sh.
"""

import sqlite3
from pathlib import Path

import pytest
from db import schema_gate
from db.schema_sql import build_workflow_schema_sql


def _make(path: Path, ddl: str) -> None:
    conn = sqlite3.connect(path)
    try:
        conn.executescript(ddl)
    finally:
        conn.close()


def test_workflow_matching_database_passes(tmp_path: Path) -> None:
    db_file = tmp_path / "workflow.sqlite"
    _make(db_file, build_workflow_schema_sql())
    assert schema_gate.check_workflow(db_file) == 0


def test_workflow_missing_database_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert schema_gate.check_workflow(tmp_path / "absent.sqlite") == 1
    assert "[gate] missing database" in capsys.readouterr().err


def test_workflow_extra_table_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    db_file = tmp_path / "workflow.sqlite"
    _make(db_file, build_workflow_schema_sql() + "\nCREATE TABLE extra (x INTEGER);")
    assert schema_gate.check_workflow(db_file) == 1
    assert "[gate]" in capsys.readouterr().err


def _agent_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, vector: bool
) -> None:
    """Point the gate at a throwaway agent.toml; vec0 DDL is replaced by plain DDL.

    The canonical rag/session DDL needs the sqlite-vec extension, so the gate's DDL
    lookup returns the workflow DDL for every domain (the gate logic is unchanged).
    """
    cfg_dir = tmp_path / "config"
    cfg_dir.mkdir(exist_ok=True)
    (cfg_dir / "agent.toml").write_text(
        "\n".join(
            [
                'sqlite_vec_so = "/unused/vec0.so"',
                f'rag_db_path = "{tmp_path / "db" / "rag.sqlite"}"',
                f'session_db_path = "{tmp_path / "db" / "session.sqlite"}"',
                f'workflow_db_path = "{tmp_path / "db" / "workflow.sqlite"}"',
                f"session_vector_enabled = {str(vector).lower()}",
                "",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("LLMAGENT_CONFIG_DIR", str(cfg_dir))
    monkeypatch.setattr(
        schema_gate, "canonical_ddl", lambda *_a, **_k: build_workflow_schema_sql()
    )


def test_agent_databases_pass_when_all_match(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _agent_config(tmp_path, monkeypatch, vector=False)
    db_dir = tmp_path / "db"
    db_dir.mkdir()
    for name in ("workflow.sqlite", "rag.sqlite", "session.sqlite"):
        _make(db_dir / name, build_workflow_schema_sql())
    assert schema_gate.check_agent_databases(db_dir) == 0


def test_agent_databases_fail_when_one_is_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _agent_config(tmp_path, monkeypatch, vector=False)
    db_dir = tmp_path / "db"
    db_dir.mkdir()
    _make(db_dir / "workflow.sqlite", build_workflow_schema_sql())
    assert schema_gate.check_agent_databases(db_dir) == 1
    err = capsys.readouterr().err
    assert "rag.sqlite" in err
    assert "session.sqlite" in err


def test_main_dispatches_both_targets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []

    def _record(tag: str, p: Path, code: int) -> int:
        calls.append(f"{tag}:{p.name}")
        return code

    monkeypatch.setattr(schema_gate, "check_workflow", lambda p: _record("w", p, 0))
    monkeypatch.setattr(
        schema_gate, "check_agent_databases", lambda p: _record("a", p, 3)
    )
    assert schema_gate.main(["workflow", str(tmp_path / "x.sqlite")]) == 0
    assert schema_gate.main(["agent", str(tmp_path / "dbdir")]) == 3
    assert calls == ["w:x.sqlite", "a:dbdir"]
