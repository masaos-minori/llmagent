"""tests/mcp_servers/test_posture_gate_start_path.py — Posture gate on every MCP server launch path."""

from __future__ import annotations

import importlib
import runpy
import sys
import types
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import shared.security.startup_flow as startup_flow
from mcp_servers.server import MCPServer
from shared.mcp_dedup_config import DEFAULT_DB_PATH

_SERVERS = [
    ("mcp_servers.shell.shell_server", "ShellMCPServer"),
    ("mcp_servers.git.git_server", "GitMCPServer"),
    ("mcp_servers.web_search.web_search_server", "WebSearchMCPServer"),
    ("mcp_servers.file.delete_server", "FileDeleteMCPServer"),
    ("mcp_servers.file.write_server", "FileWriteMCPServer"),
    ("mcp_servers.file.read_server", "FileReadMCPServer"),
    ("mcp_servers.github.github_server", "GithubMCPServer"),
    ("mcp_servers.cicd.cicd_server", "CiCdMCPServer"),
    ("mcp_servers.rag_pipeline.rag_pipeline_server", "RagPipelineMCPServer"),
    ("mcp_servers.mdq.mdq_server", "MdqMCPServer"),
]
_FAILED = SimpleNamespace(validated=False, checks=[])
_OK = SimpleNamespace(validated=True, checks=[])


class _Reached(Exception):
    """Raised by the patched uvicorn.Config to show the gate let the start proceed."""


class _GateCounter:
    """Counts `enforce_posture_gate` calls in place of the pure rule (REQ-001)."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self, posture: object, logger: object, label: str) -> None:
        self.calls += 1


@pytest.fixture(autouse=True)
def clear_gate_record() -> None:
    """Clear the process-global gate-run record before and after every test here.

    The launch-path gate records one run per module per process, so a validated-posture
    test must not leak its record into a failed-posture test (or into another test module
    that consults the record). Named for reuse by later plans' bootstrap tests.
    """
    startup_flow._POSTURE_GATE_RUNS.clear()
    yield
    startup_flow._POSTURE_GATE_RUNS.clear()


def _restore_module(name: str, saved: types.ModuleType | None) -> None:
    """Put `sys.modules[name]` back as it was, removing any fresh copy left behind."""
    if saved is not None:
        sys.modules[name] = saved
    else:
        sys.modules.pop(name, None)


@pytest.mark.parametrize(("module_name", "class_name"), _SERVERS)
def test_failed_posture_exits_before_binding(
    module_name: str, class_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = importlib.import_module(module_name)
    monkeypatch.setattr(module, "_security_posture", _FAILED)
    server = getattr(module, class_name)()
    with (
        patch("shared.config_loader.ConfigLoader.restrict_to"),
        patch("uvicorn.Config", side_effect=AssertionError("uvicorn was built")),
        pytest.raises(SystemExit) as excinfo,
    ):
        server.run_http()
    assert excinfo.value.code == 1


def test_validated_posture_reaches_uvicorn(monkeypatch: pytest.MonkeyPatch) -> None:
    module = importlib.import_module("mcp_servers.shell.shell_server")
    monkeypatch.setattr(module, "_security_posture", _OK)
    with (
        patch("shared.config_loader.ConfigLoader.restrict_to"),
        patch("uvicorn.Config", side_effect=_Reached),
        pytest.raises(_Reached),
    ):
        module.ShellMCPServer().run_http()


def _bootstrap_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the dedup store at `tmp_path` and return the canonical store file path.

    `load_dedup_section` accepts only `dedup_db_dir() / mcp_dedup.sqlite`, so the
    directory is redirected through `LLMAGENT_DB_DIR` and the config carries an empty
    `[dedup]` table, which resolves to that canonical path.
    """
    monkeypatch.setenv("LLMAGENT_DB_DIR", str(tmp_path))
    return tmp_path / Path(DEFAULT_DB_PATH).name


def test_gate_refusal_creates_no_store_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store_file = _bootstrap_in(tmp_path, monkeypatch)
    module = importlib.import_module("mcp_servers.shell.shell_server")
    monkeypatch.setattr(module, "_security_posture", _FAILED)
    with (
        patch("shared.config_loader.ConfigLoader.restrict_to"),
        patch("shared.config_loader.ConfigLoader.load", return_value={"dedup": {}}),
        patch("uvicorn.Config", side_effect=AssertionError("uvicorn was built")),
        pytest.raises(SystemExit) as excinfo,
    ):
        module.ShellMCPServer().run_http()
    assert excinfo.value.code == 1
    assert not store_file.exists()
    assert not (tmp_path / ".mcp_dedup_installed").exists()
    assert list(tmp_path.iterdir()) == []


def test_validated_posture_opens_store_eagerly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store_file = _bootstrap_in(tmp_path, monkeypatch)
    module = importlib.import_module("mcp_servers.shell.shell_server")
    monkeypatch.setattr(module, "_security_posture", _OK)
    with (
        patch("shared.config_loader.ConfigLoader.restrict_to"),
        patch("shared.config_loader.ConfigLoader.load", return_value={"dedup": {}}),
        patch("uvicorn.Config", side_effect=_Reached),
        pytest.raises(_Reached),
    ):
        module.ShellMCPServer().run_http()
    assert store_file.exists()


@pytest.mark.parametrize(("module_name", "_class_name"), _SERVERS)
def test_every_server_module_defines_the_gate(
    module_name: str, _class_name: str
) -> None:
    assert callable(importlib.import_module(module_name)._enforce_posture_gate)


def test_module_without_a_gate_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = types.ModuleType("mcp_servers.fake_missing_gate")
    monkeypatch.setitem(sys.modules, "mcp_servers.fake_missing_gate", fake)

    class _NoGate(MCPServer):
        server_name = "no-gate-mcp"
        server_version = "1.0"
        http_port = 9999
        app_module = "mcp_servers.fake_missing_gate:app"
        own_config_file = "test_mcp_server.toml"

    with (
        patch("shared.config_loader.ConfigLoader.restrict_to"),
        pytest.raises(RuntimeError, match="_enforce_posture_gate"),
    ):
        _NoGate().run_http()


def test_importing_the_mdq_entry_module_starts_nothing() -> None:
    with patch.object(MCPServer, "run_http", side_effect=AssertionError("started")):
        sys.modules.pop("mcp_servers.mdq.__main__", None)
        importlib.import_module("mcp_servers.mdq.__main__")


def test_running_the_mdq_entry_module_goes_through_run_http() -> None:
    with patch.object(MCPServer, "run_http", autospec=True) as run_http:
        sys.modules.pop("mcp_servers.mdq.__main__", None)
        runpy.run_module("mcp_servers.mdq", run_name="__main__")
    assert run_http.call_count == 1


def test_running_the_mdq_entry_module_goes_through_real_run_http(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The mdq entry point runs the REAL run_http() (not stubbed): with a validated
    posture the gate passes and run_http() reaches uvicorn.Config, proving the gate
    gates the served instance on the ``python -m mcp_servers.mdq`` path (REQ-001,
    REQ-002). mdq_server is re-imported fresh so the forced-valid posture applies.
    """
    monkeypatch.setattr(
        "shared.security.startup_flow.run_startup_validation",
        lambda *a, **k: _OK,
    )
    saved = sys.modules.pop("mcp_servers.mdq.mdq_server", None)
    try:
        with (
            patch("shared.config_loader.ConfigLoader.restrict_to"),
            patch("uvicorn.Config", side_effect=_Reached),
            pytest.raises(_Reached),
        ):
            sys.modules.pop("mcp_servers.mdq.__main__", None)
            runpy.run_module("mcp_servers.mdq", run_name="__main__")
    finally:
        if saved is not None:
            sys.modules["mcp_servers.mdq.mdq_server"] = saved


def test_main_block_gates_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """`python -m` (runpy body copy as `__main__`) gates exactly once, on the rag module.

    CPython's `-m` registers the running copy only as `__main__`; the gate resolves it
    through that fallback and registers it under its real name via `setdefault`, so the
    fresh body copy reaches uvicorn without a second gate run (REQ-001).
    """
    name = "mcp_servers.rag_pipeline.rag_pipeline_server"
    counter = _GateCounter()
    monkeypatch.setattr("shared.security.startup_flow.enforce_posture_gate", counter)
    saved = sys.modules.pop(name, None)
    running = importlib.import_module(name)
    sys.modules.pop(name, None)
    monkeypatch.setitem(sys.modules, "__main__", running)
    try:
        with (
            patch("shared.config_loader.ConfigLoader.restrict_to"),
            patch("uvicorn.Config", side_effect=_Reached),
            pytest.raises(_Reached),
        ):
            runpy.run_module(name, run_name="__main__")
        assert counter.calls == 1
        assert startup_flow.posture_gate_has_run(name)
    finally:
        _restore_module(name, saved)


def test_mdq_entry_gates_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """`python -m mcp_servers.mdq` (gate-less entry module) gates exactly once (REQ-001)."""
    name = "mcp_servers.mdq.mdq_server"
    counter = _GateCounter()
    monkeypatch.setattr("shared.security.startup_flow.enforce_posture_gate", counter)
    saved = sys.modules.pop(name, None)
    try:
        with (
            patch("shared.config_loader.ConfigLoader.restrict_to"),
            patch("uvicorn.Config", side_effect=_Reached),
            pytest.raises(_Reached),
        ):
            sys.modules.pop("mcp_servers.mdq.__main__", None)
            runpy.run_module("mcp_servers.mdq", run_name="__main__")
        assert counter.calls == 1
        assert startup_flow.posture_gate_has_run(name)
    finally:
        _restore_module(name, saved)


def test_launcher_run_http_gates_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """The launcher path `<Cls>().run_http()` gates exactly once and records the run."""
    name = "mcp_servers.shell.shell_server"
    saved = sys.modules.pop(name, None)
    try:
        module = importlib.import_module(name)
        counter = _GateCounter()
        monkeypatch.setattr(module, "enforce_posture_gate", counter)
        monkeypatch.setattr(module, "_security_posture", _OK)
        with (
            patch("shared.config_loader.ConfigLoader.restrict_to"),
            patch("uvicorn.Config", side_effect=_Reached),
            pytest.raises(_Reached),
        ):
            module.ShellMCPServer().run_http()
        assert counter.calls == 1
        assert startup_flow.posture_gate_has_run(name)
    finally:
        _restore_module(name, saved)


async def test_rag_served_path_lifespan_skips_after_run_http(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """On the rag served path the lifespan consults the record `run_http` wrote and skips."""
    name = "mcp_servers.rag_pipeline.rag_pipeline_server"
    saved = sys.modules.pop(name, None)
    try:
        module = importlib.import_module(name)
        counter = _GateCounter()
        monkeypatch.setattr(module, "enforce_posture_gate", counter)
        monkeypatch.setattr(module, "_security_posture", _OK)
        svc = MagicMock()
        svc.start = AsyncMock()
        svc.stop = AsyncMock()
        monkeypatch.setattr(module, "_service", svc)
        with (
            patch("shared.config_loader.ConfigLoader.restrict_to"),
            patch("uvicorn.Config", side_effect=_Reached),
            pytest.raises(_Reached),
        ):
            module.RagPipelineMCPServer().run_http()
        assert counter.calls == 1
        assert startup_flow.posture_gate_has_run(name)
        async with module._lifespan(module.app):
            pass
        assert counter.calls == 1
        assert svc.start.await_count == 1
        assert svc.stop.await_count == 1
    finally:
        _restore_module(name, saved)


def test_launcher_second_run_http_gates_no_op(monkeypatch: pytest.MonkeyPatch) -> None:
    """A second `run_http` in one process skips the gate through the record (REQ-001)."""
    name = "mcp_servers.shell.shell_server"
    saved = sys.modules.pop(name, None)
    try:
        module = importlib.import_module(name)
        counter = _GateCounter()
        monkeypatch.setattr(module, "enforce_posture_gate", counter)
        monkeypatch.setattr(module, "_security_posture", _OK)
        server = module.ShellMCPServer()
        with (
            patch("shared.config_loader.ConfigLoader.restrict_to"),
            patch("uvicorn.Config", side_effect=_Reached),
            pytest.raises(_Reached),
        ):
            server.run_http()
        assert counter.calls == 1
        with (
            patch("shared.config_loader.ConfigLoader.restrict_to"),
            patch("uvicorn.Config", side_effect=_Reached),
            pytest.raises(_Reached),
        ):
            server.run_http()
        assert counter.calls == 1
    finally:
        _restore_module(name, saved)
