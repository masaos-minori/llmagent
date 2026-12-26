"""tests/deploy/test_init_db_eventbus_schema.py

Contract tests for eventbus.sqlite in init_db.sh. init_db.sh validates
workflow/rag/session with the shared fingerprint gate and creates and verifies
eventbus.sqlite through eventbus.db_tools (ensure, then verify), the EventBus-owned
tool that enforces the canonical shape. These tests pin both sides: init_db.sh creates
a missing eventbus database, accepts a canonical one, and aborts on a malformed one,
the script runs the tool in order after create_schema.py, and eventbus.db_tools
verify accepts canonical / refuses malformed databases.

Sandboxing: init_db.sh honors DEPLOY_SCRIPTS/DEPLOY_DB environment overrides, and the
driver points LLMAGENT_CONFIG_DIR at a rewritten copy of config/ whose db paths target a
throwaway directory under tmp_path, so the whole run — including the uv-spawned
create_schema.py subprocess — reads and writes only the sandbox. The subprocess
environment comes from the shared isolated_subprocess_env fixture in tests/conftest.py,
so it also inherits the suite's isolation variables. Nothing under
/opt/llm/db is touched; only /opt/llm's uv project root and the read-only sqlite-vec
extension are used, which is why the module skips when /opt/llm has no pyproject.toml.
"""

import pathlib
import shutil
import sqlite3
import subprocess
from collections.abc import Callable

import pytest
from db.schema_sql import (
    build_rag_schema_sql,
    build_session_schema_sql,
    build_workflow_schema_sql,
)
from eventbus import db_tools
from eventbus.db_tools import schema_sql as eventbus_schema_sql
from shared.vector_validation import get_embedding_dims

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
_INIT_DB = _REPO_ROOT / "deploy" / "init_db.sh"
_UV_PROJECT = pathlib.Path("/opt/llm/pyproject.toml")
_VEC_SO = "/opt/llm/sqlite-vec/vec0"

# Applied to the tests that run the real script only: the call-order test and the
# db_tools tests need no uv project and run on every host.
_REQUIRES_UV_PROJECT = pytest.mark.skipif(
    not _UV_PROJECT.is_file(),
    reason="init_db.sh runs create_schema.py through uv from /opt/llm; hosts "
    "without a deployed uv project cannot run the script",
)

# One extra column added to events on an otherwise canonical database: the deviation
# is one DDL re-apply cannot repair (CREATE ... IF NOT EXISTS re-creates missing
# objects but never removes or alters existing ones).
_MALFORMED_EXTRA = "ALTER TABLE events ADD COLUMN malformed_extra TEXT"
_BANNER = "=== init_db.sh: 完了 ==="


def _provision_databases(
    db_dir: pathlib.Path, *, malformed: bool, with_eventbus: bool = True
) -> None:
    """Create canonical eventbus, workflow, rag, and session databases in the sandbox.

    The fingerprint gate checks every deployed domain init_db.sh owns, so the
    fixture provides rag/session/workflow as well; the eventbus database is the one
    the script's EventBus step creates or verifies, and `with_eventbus=False` leaves
    it absent. rag/session are built from the canonical builders with the sqlite-vec
    extension loaded, exactly as production create_schema.py does. eventbus is built
    from the raw canonical DDL (no normalization) so the file matches the shared
    validator's expected fingerprint exactly.
    """
    db_dir.mkdir(parents=True, exist_ok=True)
    if with_eventbus:
        conn = sqlite3.connect(db_dir / "eventbus.sqlite")
        try:
            conn.executescript(eventbus_schema_sql())
            if malformed:
                conn.execute(_MALFORMED_EXTRA)
            conn.commit()
        finally:
            conn.close()
    conn = sqlite3.connect(db_dir / "workflow.sqlite")
    try:
        conn.executescript(build_workflow_schema_sql())
        conn.commit()
    finally:
        conn.close()
    dims = get_embedding_dims()
    builders = {
        "rag": build_rag_schema_sql(dims),
        "session": build_session_schema_sql(dims),
    }
    for name, ddl in builders.items():
        conn = sqlite3.connect(db_dir / f"{name}.sqlite")
        try:
            conn.enable_load_extension(True)
            conn.load_extension(_VEC_SO)  # nosec B608 — fixed extension path
            conn.enable_load_extension(False)
            conn.executescript(ddl)
            conn.commit()
        finally:
            conn.close()


def _write_config(tmp_path: pathlib.Path, db_dir: pathlib.Path) -> pathlib.Path:
    """Copy config/ into the sandbox with every /opt/llm/db path rewritten to db_dir."""
    cfg_dir = tmp_path / "config"
    shutil.copytree(_REPO_ROOT / "config", cfg_dir)
    for toml_file in cfg_dir.rglob("*.toml"):
        text = toml_file.read_text(encoding="utf-8").replace(
            "/opt/llm/db/", f"{db_dir}/"
        )
        toml_file.write_text(text, encoding="utf-8")
    return cfg_dir


def _write_init_db_driver(
    tmp_path: pathlib.Path, *, db_dir: pathlib.Path, scripts_dir: pathlib.Path
) -> pathlib.Path:
    """Driver script that exports the sandbox overrides and runs the real init_db.sh."""
    cfg_dir = _write_config(tmp_path, db_dir)
    log_dir = tmp_path / "logs"
    log_dir.mkdir(exist_ok=True)
    driver_path = tmp_path / "driver.sh"
    driver_path.write_text(
        "\n".join(
            [
                "set -euo pipefail",
                f'export DEPLOY_SCRIPTS="{scripts_dir}"',
                f'export LLMCTL_BIN="{_REPO_ROOT / "deploy" / "dev_ctl.sh"}"',
                f'export DEPLOY_DB="{db_dir}"',
                f'export LLMAGENT_CONFIG_DIR="{cfg_dir}"',
                # The dedup [dedup] tables' db_path is pinned to the LLMAGENT_DB_DIR
                # contract dir (mcpdl003); point it at the sandbox like the rewritten
                # config copies do.
                f'export LLMAGENT_DB_DIR="{db_dir}"',
                f'export EVENTBUS_CONFIG_PATH="{cfg_dir / "eventbus.toml"}"',
                f'export LLMAGENT_LOG_DIR="{log_dir}"',
                f'bash "{_INIT_DB}"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    return driver_path


def _run(
    driver_path: pathlib.Path, env: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    # The real init_db.sh needs uv, sqlite3, and uv's HOME-cached environment on PATH;
    # the env comes from the isolated_subprocess_env fixture.
    return subprocess.run(
        ["bash", str(driver_path)],
        capture_output=True,
        text=True,
        env=env,
        timeout=180,
        check=False,
    )


def _schema_objects(path: pathlib.Path) -> list[tuple[str, str]]:
    """Return the sorted (type, name) rows of a database file's sqlite_master."""
    conn = sqlite3.connect(path)
    try:
        return sorted(
            (str(row[0]), str(row[1]))
            for row in conn.execute("SELECT type, name FROM sqlite_master")
        )
    finally:
        conn.close()


def _run_init_db(
    tmp_path: pathlib.Path,
    db_dir: pathlib.Path,
    isolated_subprocess_env: Callable[..., dict[str, str]],
) -> subprocess.CompletedProcess[str]:
    return _run(
        _write_init_db_driver(
            tmp_path, db_dir=db_dir, scripts_dir=_REPO_ROOT / "scripts"
        ),
        isolated_subprocess_env(),
    )


@_REQUIRES_UV_PROJECT
def test_init_db_accepts_canonical_eventbus_database(
    tmp_path: pathlib.Path, isolated_subprocess_env: Callable[..., dict[str, str]]
) -> None:
    db_dir = tmp_path / "db"
    _provision_databases(db_dir, malformed=False)
    result = _run_init_db(tmp_path, db_dir, isolated_subprocess_env)
    assert result.returncode == 0
    assert _BANNER in result.stdout


@_REQUIRES_UV_PROJECT
def test_init_db_creates_missing_eventbus_database(
    tmp_path: pathlib.Path, isolated_subprocess_env: Callable[..., dict[str, str]]
) -> None:
    db_dir = tmp_path / "db"
    _provision_databases(db_dir, malformed=False, with_eventbus=False)
    assert not (db_dir / "eventbus.sqlite").exists()
    result = _run_init_db(tmp_path, db_dir, isolated_subprocess_env)
    assert result.returncode == 0
    assert _BANNER in result.stdout
    assert db_tools.verify(db_dir / "eventbus.sqlite") == db_dir / "eventbus.sqlite"


@_REQUIRES_UV_PROJECT
def test_init_db_refuses_malformed_eventbus_database(
    tmp_path: pathlib.Path, isolated_subprocess_env: Callable[..., dict[str, str]]
) -> None:
    db_dir = tmp_path / "db"
    _provision_databases(db_dir, malformed=True)
    before = _schema_objects(db_dir / "eventbus.sqlite")
    result = _run_init_db(tmp_path, db_dir, isolated_subprocess_env)
    assert result.returncode == 1
    assert "eventbus.sqlite" in result.stdout + result.stderr
    assert _BANNER not in result.stdout
    assert _schema_objects(db_dir / "eventbus.sqlite") == before


def test_init_db_runs_eventbus_ensure_then_verify_after_create_schema() -> None:
    """The script text orders db.create_schema, ensure, verify, and the dedup step."""
    lines = [
        line
        for line in _INIT_DB.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith("#")
    ]
    code = "\n".join(lines)
    markers = [
        "run_ctl db.create_schema",
        "run_ctl eventbus.db_tools ensure",
        "run_ctl eventbus.db_tools verify",
        "run_ctl shared.mcp_dedup_init",
    ]
    positions = [code.find(marker) for marker in markers]
    assert all(position >= 0 for position in positions), dict(zip(markers, positions))
    assert positions == sorted(positions), dict(zip(markers, positions))


def test_db_tools_verify_accepts_canonical(tmp_path: pathlib.Path) -> None:
    path = tmp_path / "eventbus.sqlite"
    _provision_databases(tmp_path, malformed=False)
    result = db_tools.verify(tmp_path / "eventbus.sqlite")
    assert result == tmp_path / "eventbus.sqlite"
    assert path.is_file()


def test_db_tools_verify_refuses_malformed(tmp_path: pathlib.Path) -> None:
    _provision_databases(tmp_path, malformed=True)
    with pytest.raises(RuntimeError, match="columns differ"):
        db_tools.verify(tmp_path / "eventbus.sqlite")
