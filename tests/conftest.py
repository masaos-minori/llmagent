"""
Shared pytest fixtures for the llmagent test suite.
Adds scripts/ to sys.path so all project modules are importable without installation.

Isolation from production state: this host's repository configuration points at
/opt/llm, so without isolation the suite writes test data into the production
session database and logs. At import time this module builds a temporary root with a
copy of config/ and schemas/ (writable-state paths rewritten into the root) and sets
LLMAGENT_CONFIG_DIR, EVENTBUS_CONFIG_PATH, EVENTBUS_SCHEMA_PATH, and LLMAGENT_LOG_DIR
(read by shared.logger). An autouse guard fails a test that opens a SQLite database or
a FileHandler under /opt/llm unless the test carries the marker
``production_paths_allowed``. A session-scoped autouse fixture also fingerprints the
files under /opt/llm/db at session start and fails the session at finish, naming each
file, when any of them changed, which covers writes made by a subprocess that the
in-process guard cannot see.
"""

import asyncio
import atexit
import hashlib
import ipaddress
import logging
import os
import re
import shutil
import socket
import sqlite3
import sys
import tempfile
from collections.abc import Callable, Generator, Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any, NamedTuple, cast
from unittest.mock import Mock

import pytest

# scripts/ and tools/ are not installed packages; add them to sys.path for all tests
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

# ── Isolation from production state under /opt/llm ──────────────────────────────
# Set at import time, not in a fixture: Logger instances and several MCP server modules
# read configuration while scripts/ modules are imported during collection.

_PRODUCTION_ROOT = "/opt/llm"
# Only writable-state paths are rewritten; read-only resources (bin, sqlite-vec, docs,
# venv) keep their real paths because tests load the real extension and validate them.
_WRITABLE_STATE_RE = re.compile(
    r"/opt/llm/(db|storage|offsets|deadletter|rag-src|logs|memory)\b"
)
_CREATED_ROOT: Path | None = None
# Read at call time so a test can point the session check at a stand-in directory.
_PRODUCTION_DB_DIR = Path(_PRODUCTION_ROOT) / "db"
# Fingerprints of the production database files, or None when the directory is absent.
_db_baseline: dict[str, tuple[int, int, str]] | None = None
# Set by tools/run_tests_isolated.py when the writable roots are its private tmpfs mounts.
_ISOLATED_RUN_ENV = "LLMAGENT_ISOLATED_RUN"


def _cleanup_isolated_root(root: Path) -> None:
    """Remove the temporary isolation root."""
    shutil.rmtree(root, ignore_errors=True)


def _build_isolated_root() -> Path:
    """Copy config/ and schemas/ into a temporary root with state paths rewritten."""
    repo = Path(__file__).resolve().parent.parent
    root = Path(tempfile.mkdtemp(prefix="llmagent-test-"))
    shutil.copytree(repo / "config", root / "config")
    shutil.copytree(repo / "schemas", root / "schemas")
    rewritten = re.compile(
        re.escape(str(root))
        + r"/(?:db|storage|offsets|deadletter|rag-src|logs|memory)[^\s\"']*"
    )
    for toml_file in (root / "config").rglob("*.toml"):
        text = _WRITABLE_STATE_RE.sub(
            lambda m: f"{root}/{m.group(1)}", toml_file.read_text(encoding="utf-8")
        )
        toml_file.write_text(text, encoding="utf-8")
        for match in rewritten.finditer(text):
            path = Path(match.group(0))
            (path.parent if path.suffix else path).mkdir(parents=True, exist_ok=True)
    # The Git server refuses an allowed root that does not exist at load, and `~/llmagent`
    # exists only on a development host; the checkout is the same directory there and the
    # only one that exists on every host, so the copy names it.
    git_toml = root / "config" / "git_mcp_server.toml"
    git_toml.write_text(
        git_toml.read_text(encoding="utf-8").replace('"~/llmagent"', f'"{repo}"'),
        encoding="utf-8",
    )
    # mdq-mcp refuses to bind unless its allowed directory exists, and
    # `/opt/llm/docs` exists only on a deployed host and in CI.
    mdq_toml = root / "config" / "mdq_mcp_server.toml"
    (root / "docs").mkdir()
    mdq_toml.write_text(
        mdq_toml.read_text(encoding="utf-8").replace(
            '"/opt/llm/docs"', f'"{root}/docs"'
        ),
        encoding="utf-8",
    )
    for name in ("db", "logs", "memory", "storage", "offsets", "deadletter"):
        (root / name).mkdir(exist_ok=True)
    return root


def _provision_databases() -> None:
    """Create empty, initialized databases in the isolation root.

    Production databases exist with their schema (deploy/init_db.sh), and many tests
    were written against that. The isolation root starts empty, so create the same
    schemas the same way. Without the sqlite-vec extension (for example on CI), the
    vec0 tables are skipped so the remaining schemas still exist.

    The mapping passed to `build_db_config()` is the isolated config copy this
    fixture already created, so the values are the isolation-root paths, not the
    production ones.
    """
    from db import create_schema
    from db.config import build_db_config
    from db.schema_sql import build_rag_schema_sql, build_session_schema_sql
    from eventbus import db_tools
    from shared.config_loader import ConfigLoader
    from shared.vector_validation import get_embedding_dims

    cfg = build_db_config(ConfigLoader().load("agent.toml"))
    create_schema.create_workflow_schema(cfg)
    # eventbus.sqlite belongs to the EventBus service: its path is the db_path of the
    # isolated eventbus.toml (EVENTBUS_CONFIG_PATH), created by the EventBus tool.
    db_tools.ensure()
    for create, build_sql, db_path in (
        (
            create_schema.create_session_schema,
            build_session_schema_sql,
            cfg.session_db_path,
        ),
        (create_schema.create_rag_schema, build_rag_schema_sql, cfg.rag_db_path),
    ):
        try:
            create(cfg)
        except sqlite3.OperationalError, ValueError:
            # sqlite-vec is unavailable: create the schema without the vec0 tables.
            from tests.shared.vec0_ddl_helpers import strip_vec0

            sql = strip_vec0(build_sql(get_embedding_dims()))
            conn = sqlite3.connect(db_path)
            try:
                conn.executescript(sql)
            finally:
                conn.close()


def _isolate_db_config(root: Path) -> None:
    """Point every production DB path that DbConfig receives into the isolation root.

    agent.toml sets workflow_db_path to the production path, and tests build DbConfig
    directly with some paths left at their defaults. DbConfig refuses to be built when
    a path's parent directory is missing, which is the case
    on a host without /opt/llm/db (such as the CI runner). The rewrite therefore runs
    inside DbConfig.__post_init__, before that validation, and covers both routes.
    """
    import db.config as db_config

    production_db_dir = "/opt/llm/db/"
    isolated_db_dir = f"{root}/db/"
    original_post_init = db_config.DbConfig.__post_init__

    def post_init_isolated(self: Any) -> None:
        for field in (
            "rag_db_path",
            "session_db_path",
            "workflow_db_path",
        ):
            value = getattr(self, field)
            if isinstance(value, str) and value.startswith(production_db_dir):
                object.__setattr__(
                    self, field, isolated_db_dir + value[len(production_db_dir) :]
                )
        original_post_init(self)

    setattr(db_config.DbConfig, "__post_init__", post_init_isolated)


def _setup_isolation() -> Path:
    """Create the isolation root once per process tree and worker and set the environment.

    A process reuses an inherited root only when the directory exists and its recorded
    owner (``LLMAGENT_TEST_ROOT_OWNER``) equals this process's worker id
    (``PYTEST_XDIST_WORKER``, empty when unset); otherwise it builds a root and records
    itself as owner. A serial run has both values empty and reuses as before; a worker
    builds its own root and its descendants, which inherit the worker id and owner, reuse
    it. This is once per process tree and worker under xdist instead of once per tree.
    """
    global _CREATED_ROOT
    worker_id = os.environ.get("PYTEST_XDIST_WORKER", "")
    existing = os.environ.get("LLMAGENT_TEST_ROOT")
    owner = os.environ.get("LLMAGENT_TEST_ROOT_OWNER", "")
    created = not (existing and Path(existing).is_dir() and owner == worker_id)
    if created:
        root = _build_isolated_root()
        os.environ["LLMAGENT_TEST_ROOT"] = str(root)
        os.environ["LLMAGENT_TEST_ROOT_OWNER"] = worker_id
        _CREATED_ROOT = root
        atexit.register(_cleanup_isolated_root, root)
    else:
        root = Path(str(existing))
    os.environ["LLMAGENT_CONFIG_DIR"] = str(root / "config")
    os.environ["LLMAGENT_DB_DIR"] = str(root / "db")
    os.environ["EVENTBUS_CONFIG_PATH"] = str(root / "config" / "eventbus.toml")
    os.environ["EVENTBUS_SCHEMA_PATH"] = str(root / "schemas" / "event_envelope.json")
    os.environ["LLMAGENT_LOG_DIR"] = str(root / "logs")
    _isolate_db_config(root)
    if created:
        _provision_databases()
    return root


_ISOLATED_ROOT = _setup_isolation()
_ISOLATION_ENV_VARS = (
    "LLMAGENT_CONFIG_DIR",
    "LLMAGENT_DB_DIR",
    "EVENTBUS_CONFIG_PATH",
    "EVENTBUS_SCHEMA_PATH",
    "LLMAGENT_LOG_DIR",
    "LLMAGENT_TEST_ROOT",
    # Forwarded together so a worker's descendants keep ``owner == worker_id`` and reuse
    # the worker's root; in a serial run PYTEST_XDIST_WORKER is unset and not forwarded.
    "LLMAGENT_TEST_ROOT_OWNER",
    "PYTEST_XDIST_WORKER",
)


def _is_production_path(path: object) -> bool:
    """Return True when ``path`` resolves to /opt/llm or below."""
    if not isinstance(path, str | bytes | os.PathLike):
        return False
    text = os.fsdecode(path)
    if not text or text.startswith(("file:", ":memory:")):
        return False
    resolved = os.path.realpath(text)
    return resolved == _PRODUCTION_ROOT or resolved.startswith(_PRODUCTION_ROOT + "/")


def _fingerprint_directory(directory: Path) -> dict[str, tuple[int, int, str]]:
    """Map each file under ``directory`` to (size, st_mtime_ns, sha256 of its bytes).

    Plain file reads only: no SQLite connection is opened, because a connection can
    create -wal/-shm sidecars and would itself touch the production files.
    """
    result: dict[str, tuple[int, int, str]] = {}
    for path in directory.rglob("*"):
        try:
            if not path.is_file():
                continue
            stat = path.stat()
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            # The file vanished between listing and reading (a service rotated it).
            continue
        result[path.relative_to(directory).as_posix()] = (
            stat.st_size,
            stat.st_mtime_ns,
            digest,
        )
    return result


def _changed_files(
    before: dict[str, tuple[int, int, str]], after: dict[str, tuple[int, int, str]]
) -> list[str]:
    """Return sorted "name (changed|added|removed)" entries between two fingerprints."""
    changes = [
        f"{name} (changed)"
        for name in before.keys() & after.keys()
        if before[name] != after[name]
    ]
    changes.extend(f"{name} (added)" for name in after.keys() - before.keys())
    changes.extend(f"{name} (removed)" for name in before.keys() - after.keys())
    return sorted(changes)


def _refresh_db_baseline() -> None:
    """Record the current fingerprint of the production database directory."""
    global _db_baseline
    if _PRODUCTION_DB_DIR.is_dir():
        _db_baseline = _fingerprint_directory(_PRODUCTION_DB_DIR)
    else:
        _db_baseline = None


def _assert_production_db_unchanged() -> None:
    """Fail the session, naming each file, when the production database files changed."""
    if _db_baseline is None or not _PRODUCTION_DB_DIR.is_dir():
        return
    changes = _changed_files(_db_baseline, _fingerprint_directory(_PRODUCTION_DB_DIR))
    if changes:
        pytest.fail(
            "session changed production database files: " + ", ".join(changes),
            pytrace=False,
        )


def _compare_production_db_baseline() -> None:
    """Compare the fingerprints, unless the isolated-run tool set its env var.

    Inside the namespace the tool creates the db directory is an empty tmpfs mount, so
    the baseline recorded at session start is empty and every production-path write
    would be reported as added by the guard, which cannot be attributed to a test. The
    open guard `_forbid_production_paths` stays active during an isolated run; only this
    session-level comparison is skipped, and only when the tool's env var is set.
    """
    if os.environ.get(_ISOLATED_RUN_ENV):
        return
    _assert_production_db_unchanged()


def _production_file_handlers() -> list[logging.FileHandler]:
    """Return FileHandlers of registered loggers whose file is under /opt/llm."""
    loggers: list[logging.Logger] = [logging.getLogger()]
    loggers.extend(
        obj
        for obj in list(logging.Logger.manager.loggerDict.values())
        if isinstance(obj, logging.Logger)
    )
    return [
        handler
        for logger in loggers
        for handler in logger.handlers
        if isinstance(handler, logging.FileHandler)
        and _is_production_path(handler.baseFilename)
    ]


def pytest_configure(config: pytest.Config) -> None:
    """Register the opt-out marker for tests that must use a real production path."""
    config.addinivalue_line(
        "markers",
        "production_paths_allowed: skip the guard that fails a test opening a "
        "database or log file under /opt/llm",
    )


def pytest_collection_finish(session: pytest.Session) -> None:
    """Stop the run if a logger created during collection points at production."""
    offenders = _production_file_handlers()
    if offenders:
        files = ", ".join(sorted({h.baseFilename for h in offenders}))
        pytest.exit(
            f"Loggers created during collection write to production files: {files}",
            returncode=3,
        )


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Remove the isolation root created by this process."""
    if _CREATED_ROOT is not None:
        _cleanup_isolated_root(_CREATED_ROOT)


# config/agent.toml's own [mcp.mcp_servers.*] table references the same
# ${ENV:...} pattern for every subprocess-started server's auth_token,
# resolved by build_agent_config() -> shared.mcp_config._build_single_server().
# McpServerConfig requires a non-empty auth_token (production-strict validation),
# and every MCP server module refuses to import with an empty token, so all ten
# tokens need a real (dummy) value rather than "". web_search shares its variable
# with the agent configuration, like git and cicd. Tests that call
# build_agent_config() against the real agent.toml (e.g.
# tests/agent/test_mcp_server_cmd_paths.py) need all of these set.
for _mcp_env_var in (
    "MCP_SHELL_AUTH_TOKEN",
    "MCP_FILE_DELETE_AUTH_TOKEN",
    "MCP_FILE_WRITE_AUTH_TOKEN",
    "MCP_FILE_READ_AUTH_TOKEN",
    "MCP_GITHUB_AUTH_TOKEN",
    "MCP_RAG_PIPELINE_AUTH_TOKEN",
    "MCP_MDQ_AUTH_TOKEN",
    "MCP_GIT_AUTH_TOKEN",
    "MCP_CICD_AUTH_TOKEN",
    "MCP_WEB_SEARCH_AUTH_TOKEN",
):
    os.environ.setdefault(_mcp_env_var, "test-token")

# shell-mcp builds its sandbox when mcp_servers.shell is first imported (the package
# __init__ imports shell_server, which calls build_service()), and that raises
# RuntimeError when the firejail binary is not in PATH. Hosts without firejail (the CI
# runner) therefore fail at collection, before any fixture can patch it. Report firejail
# as present only when it is really absent, so the import succeeds and no test depends
# on the host; tests that exercise the missing-binary path patch shutil.which themselves.
# Production code is unchanged, so the fail-closed startup rule (ADR-004) still holds.
# `shutil.which` is an overloaded function, so mypy pins any name first bound to it to that
# overload; the cast states the runtime callable shape for the exposed name, which is what the
# skip decision needs, and no suppression is added (rules/coding.md:42).
_real_which: Callable[[str], str | None] = cast(
    "Callable[[str], str | None]", shutil.which
)

# The pre-shim lookup, exposed at module level (plan row 14, AC-9). The shim below deliberately
# reports the binary present so collection succeeds on a host without it, so a skip decision that
# reads `shutil.which` after the patch is false; the integration module reads this instead,
# through `real_firejail_binary`. On a host that has the binary the shim never runs, so the
# pre-shim lookup is the patched one and both names are the same function.
real_which = _real_which

if shutil.which("firejail") is None:

    def _which_with_firejail_present(cmd: str, *args: Any, **kwargs: Any) -> str | None:
        if cmd == "firejail":
            return "/usr/bin/firejail"
        return _real_which(cmd, *args, **kwargs)

    setattr(shutil, "which", _which_with_firejail_present)


@pytest.fixture
def real_firejail_binary() -> str | None:
    """The host's real firejail path, or None when the host has no binary (plan row 14, AC-9).

    The integration module's skip decision comes from this, not from the patched `shutil.which`,
    so a skip reason names what the host actually lacks. The path is used only for the decision;
    no test value, requirement, or report carries it (AC-5).
    """
    return real_which("firejail")


@pytest.fixture
def firejail_on_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Put a stub firejail first in PATH so child interpreters need no host binary.

    shell-mcp only looks the binary up at import (never runs it), and the in-process
    shutil.which shim above does not reach a fresh interpreter. Tests that start a real
    shell-mcp child process opt in with `pytest.mark.usefixtures("firejail_on_path")`.
    """
    stub = tmp_path / "firejail"
    stub.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    stub.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ.get('PATH', '')}")


@pytest.fixture(autouse=True)
def _restore_rag_package_logger() -> Generator[None]:
    """Undo the handler wiring an entry point leaves on the "rag" package logger.

    The entry scripts and the RAG server set that logger to INFO, which would drop
    the DEBUG records later tests capture, in tests/rag or elsewhere.
    """
    package = logging.getLogger("rag")
    handlers, level = list(package.handlers), package.level
    yield
    package.handlers[:] = handlers
    package.setLevel(level)


@pytest.fixture(autouse=True)
def _reset_tool_registry() -> Generator[None]:
    """Reset the global ToolRegistry singleton before and after every test.

    Several tests across the suite register throwaway tool names (e.g.
    "tool_a") into shared.tool_registry's process-wide singleton via
    get_registry(). Without a session-wide reset, a registration left behind
    by one test file leaks into another depending on test collection order,
    causing ValueError: "Tool already registered" or stale-drift false
    positives in unrelated tests.
    """
    from shared.tool_registry import _reset_registry_for_testing

    _reset_registry_for_testing()
    yield
    _reset_registry_for_testing()


@pytest.fixture(autouse=True)
def _reset_db_write_gate() -> Generator[None]:
    """Reset the process-wide db write gate before and after every test.

    ResourceShutdownCoordinator closes the gate as its first shutdown step, and
    db.write_gate is a module-level singleton on purpose (one gate per process).
    Without a per-test reset, a shutdown path in one test file leaves the gate
    closed and every later test that writes through SQLiteHelper is refused with
    WriteGateClosed, depending on collection order (scripts/db/write_gate.py).
    """
    from db.write_gate import get_write_gate

    get_write_gate().reset()
    yield
    get_write_gate().reset()


@pytest.fixture(autouse=True)
def _reset_web_search_health_and_metrics() -> Generator[None]:
    """Reset web-search-mcp's in-process health/metrics singletons per test.

    mcp_servers.web_search.health and mcp_servers.web_search.metrics track
    state (e.g. consecutive_failures) in module-level singletons by design
    (single-worker process, no persistence). Without a session-wide reset,
    a failure recorded by one test file leaks into unrelated tests depending
    on test collection order, e.g. flipping web_search's /health to 503 in
    an unrelated test.

    browser_fetch's health/metrics tracking (merged into web-search-mcp from
    the retired standalone browser-mcp server) is a second, independent pair
    of module-level singletons (_browser_health/_browser_metrics) — reset
    those too for the same reason.
    """
    from mcp_servers.web_search import health, metrics

    health.reset()
    metrics.reset()
    health.reset_browser()
    metrics.reset_browser()
    yield
    health.reset()
    metrics.reset()
    health.reset_browser()
    metrics.reset_browser()


@pytest.fixture(scope="session", autouse=True)
def _guard_production_db_files() -> Generator[None]:
    """Fail the session when a file under /opt/llm/db changed while the tests ran.

    The per-test guard patches sqlite3 and logging in the test process only; a test
    that runs a subprocess bypasses it. This check compares byte-level fingerprints
    taken at session start and finish, and is skipped when the directory is absent.
    The comparison is also skipped for an isolated run, where the db directory is the
    tool's empty tmpfs mount.
    """
    _refresh_db_baseline()
    yield
    _compare_production_db_baseline()


@pytest.fixture
def isolated_subprocess_env() -> Callable[..., dict[str, str]]:
    """Return a builder for a subprocess environment that keeps the test isolation.

    Only PATH, HOME, and the isolation variables are forwarded, so other secrets in
    os.environ do not reach the child; ``extra`` is applied last and may override.
    """

    def build(extra: Mapping[str, str] | None = None) -> dict[str, str]:
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": os.environ.get("HOME", ""),
        }
        for name in _ISOLATION_ENV_VARS:
            if name in os.environ:
                env[name] = os.environ[name]
        env.update(extra or {})
        return env

    return build


@pytest.fixture(autouse=True)
def _forbid_production_paths(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> Generator[None]:
    """Fail a test that opens a SQLite database or a FileHandler under /opt/llm.

    Tests that must use a real production path opt out with the marker
    ``production_paths_allowed``. Loggers created at import time are covered by the
    LLMAGENT_LOG_DIR redirect and the collection-time check above.
    """
    if request.node.get_closest_marker("production_paths_allowed") is not None:
        yield
        _refresh_db_baseline()
        return
    real_connect = sqlite3.connect
    real_init = logging.FileHandler.__init__

    def guarded_connect(database: Any, *args: Any, **kwargs: Any) -> Any:
        if _is_production_path(database):
            raise AssertionError(
                f"{request.node.nodeid} opened production database {database!r}"
            )
        return real_connect(database, *args, **kwargs)

    def guarded_init(
        self: logging.FileHandler, filename: Any, *args: Any, **kwargs: Any
    ) -> None:
        if _is_production_path(filename):
            raise AssertionError(
                f"{request.node.nodeid} opened production log file {filename!r}"
            )
        real_init(self, filename, *args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", guarded_connect)
    monkeypatch.setattr(logging.FileHandler, "__init__", guarded_init)
    yield


@pytest.fixture(autouse=True)
def _reset_config_loader_state() -> Generator[None]:
    """Reset ConfigLoader's allowed-file state after every test.

    This is necessary because REQ-001 makes AgentContext.__init__ set
    ConfigLoader._allowed_files unconditionally for the remainder of any
    pytest process that constructs one. Without this fixture, cross-test
    ConfigLoader state leakage would occur.
    """
    from shared.config_loader import ConfigLoader

    ConfigLoader._reset_for_testing()
    yield
    try:
        ConfigLoader._reset_for_testing()
    except ImportError:
        pass


# ── Shared audit-client fixture (Plan auditsql003 row 1) ─────────────────────────
# SHARED-009 records that the Audit Writer and audit.sqlite are not implemented, so the
# audit tests assert against this stand-in writer, not a real store. It is the single
# fixture for the whole suite: no unit test builds its own fake sink. Memory only, no
# file write, and no SQL reaches it.


class _StandInAuditWriter:
    """Stand-in audit Writer for the shared fixture, reached only through the client seam."""

    def __init__(self, caller_identity: str = "allow-listed-caller") -> None:
        self.events: list[Any] = []
        self._available = True
        self._caller_identity = caller_identity
        self._append_error: BaseException | None = None
        self._capacity_state: str | None = None

    def append(self, event: Any) -> str:
        if self._append_error is not None:
            raise self._append_error
        if not self._available:
            raise AssertionError("the stand-in writer cannot be reached")
        self.events.append(event)
        return hashlib.sha256(repr(event).encode("utf-8")).hexdigest()

    def is_available(self) -> bool:
        return self._available

    def capacity_state(self) -> str | None:
        """The state the fixture was told to report; None means the writer reported none."""
        return self._capacity_state

    def accepts_new_operations(self) -> bool:
        """False only at the critical state, which is the gate the call boundary reads."""
        from shared.capacity_metrics import CapacityLevel

        return self._available and self._capacity_state != CapacityLevel.CRITICAL

    def caller_identity(self) -> str:
        return self._caller_identity

    def set_unavailable(self, available: bool = False) -> None:
        """Put the stand-in in the unavailable state the client must report (AC-2)."""
        self._available = available

    def set_append_error(self, error: BaseException) -> None:
        """Make every append fail with `error`, the failure state a consumer must report."""
        self._append_error = error

    def set_caller_identity(self, identity: str) -> None:
        """Change the peer identity, as a different connection presents it (INV-03)."""
        self._caller_identity = identity

    def set_capacity_state(self, state: str | None) -> None:
        """Put the stand-in in a capacity state the consumer must report (REQ-004, AC-4)."""
        self._capacity_state = state


class AuditClientFixture(NamedTuple):
    """The shared audit-client fixture: the stand-in client and the events it recorded."""

    client: Any
    events: list[Any]
    writer: _StandInAuditWriter


def build_audit_fixture(
    caller_identity: str = "allow-listed-caller",
    service: str = "agent",
    service_instance_id: str = "instance-a",
) -> AuditClientFixture:
    """Build one stand-in fixture instance (Plan row 1); the fixture below is its pytest seam.

    `service` is the identity the client stamps on every event it appends, so a consumer that is
    not the Agent passes its own service name; the default is the Agent's.
    """
    from audit_store import client as audit_client

    writer = _StandInAuditWriter(caller_identity)
    client = audit_client.AuditClient(
        writer, service=service, service_instance_id=service_instance_id
    )
    return AuditClientFixture(client=client, events=writer.events, writer=writer)


CONTEXT_FIELD_DEFAULTS: dict[str, dict[str, str]] = {
    "session": {"session_id": "test-session-id"},
    "turn": {"current_turn_id": "test-turn-id"},
    "workflow": {"workflow_id": "test-workflow-id", "current_task_id": "test-task-id"},
}


def _fill_contract_context_fields(ctx: Any) -> None:
    """Give a mock context the contract context fields `build_event()` reads.

    A test that already names a value keeps it: only an unset attribute, or the auto-created child
    of a mock namespace, is filled, so an assertion that reads a test-specific value of any type
    still sees that value. A string-only check would overwrite a test that names an int session id.
    """
    for namespace, attributes in CONTEXT_FIELD_DEFAULTS.items():
        holder = getattr(ctx, namespace, None)
        if holder is None:
            holder = SimpleNamespace()
            setattr(ctx, namespace, holder)
        for name, value in attributes.items():
            current = getattr(holder, name, None)
            if current is not None and not isinstance(current, Mock):
                continue
            setattr(holder, name, value)


def attach_audit(
    ctx: Any, fixture: AuditClientFixture | None = None
) -> AuditClientFixture:
    """Bind a fixture to a mock context: the service slot gets the client, `ctx.audit` the fixture.

    `ctx.audit` is where a test reads the events the client recorded, so a test that builds its
    own context still reaches the single shared sink rather than a private one. A context built as
    a plain namespace gets the slot it is missing, the same way the contract fields below are given.
    """
    fixture = fixture or build_audit_fixture()
    slot = getattr(ctx, "services_required", None)
    if slot is None:
        slot = SimpleNamespace()
        setattr(ctx, "services_required", slot)
    slot.audit_client = fixture.client
    ctx.audit = fixture
    _fill_contract_context_fields(ctx)
    return fixture


@pytest.fixture
def audit_client_fixture() -> Callable[..., AuditClientFixture]:
    """Return the factory that builds the shared audit-client fixture (Plan row 1).

    The factory is the assertion target of `tests/audit_store/test_client.py` and of the
    Phase 7 test rows, so its name and shape are the names those rows use.
    """

    def build(caller_identity: str = "allow-listed-caller") -> AuditClientFixture:
        return build_audit_fixture(caller_identity)

    return build


# ── Shared resolver stub (plan test004, REQ-001) ────────────────────────────


class StubDns(NamedTuple):
    """The shared resolver stub's per-test view: the host map and the call record."""

    dns: dict[str, list[str]]
    calls: list[str]


@pytest.fixture
def stub_dns(monkeypatch: pytest.MonkeyPatch) -> StubDns:
    """Resolve hosts through a controllable map; literal IPs pass through.

    Records every host the stub was asked about, per test. The patch lands on
    BaseEventLoop.getaddrinfo, the method resolve_and_classify actually resolves
    through; unknown non-literal hosts resolve to nothing (fail
    closed). Opt in by naming the fixture; it is not autouse.
    """

    dns: dict[str, list[str]] = {}
    calls: list[str] = []

    async def fake_getaddrinfo(self, host: str, *args, **kwargs):
        calls.append(host)
        if host in dns:
            addresses = dns[host]
        else:
            try:
                ipaddress.ip_address(host)
            except ValueError:
                return []
            addresses = [host]
        return [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 0)) for ip in addresses
        ]

    monkeypatch.setattr(
        asyncio.base_events.BaseEventLoop, "getaddrinfo", fake_getaddrinfo
    )
    return StubDns(dns, calls)


@pytest.fixture(autouse=True)
def _release_session_locks(monkeypatch: pytest.MonkeyPatch) -> Generator[None]:
    """Release every session lock a test took.

    Tests share one isolated session database per process and reuse small session ids,
    so a lock kept alive by one test's objects would refuse the next test's claim.
    """
    from shared.session_lock import SessionLock

    created: list[SessionLock] = []
    original = SessionLock.__init__

    def tracking_init(self: SessionLock, fd: int | None) -> None:
        original(self, fd)
        created.append(self)

    monkeypatch.setattr(SessionLock, "__init__", tracking_init)
    yield
    for lock in created:
        lock.close()
