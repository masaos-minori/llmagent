"""tests/mcp_servers/test_server_key_declaration.py
Every MCPServer subclass declares a non-empty `server_key` tied to its config file name.

`MCPServer.run_http()` binds the audit client with `server_key`, and a subclass without it
takes the `audit_client_bootstrap_missing_server_key` branch. The rule checked here: the key
is a non-empty string and `own_config_file` is `<key>_mcp_server.toml`. The server list comes
from `mcp_launcher.discover_server_metadata()`; each class is imported because four servers
set the key from a module constant that literal evaluation cannot read.

Source plan: plans/done/20261222-220740_mcpconv001_server-key-declaration.md.
"""

from __future__ import annotations

import importlib

import mcp_launcher
import pytest
from mcp_servers.server import MCPServer

_CONFIG_SUFFIX = "_mcp_server.toml"


def check_server_key(cls: type[MCPServer]) -> list[str]:
    """Return the problems of one server class's `server_key` declaration (empty when valid)."""
    key = getattr(cls, "server_key", "")
    if not isinstance(key, str) or not key:
        return [f"{cls.__name__}: server_key is missing or empty"]
    expected = f"{key}{_CONFIG_SUFFIX}"
    if cls.own_config_file != expected:
        return [
            f"{cls.__name__}: own_config_file {cls.own_config_file!r} "
            f"does not match server_key {key!r} (expected {expected!r})"
        ]
    return []


def _discovered() -> list[tuple[str, str, str]]:
    registry = mcp_launcher.discover_server_metadata()
    return [(m.key, m.module, m.class_name) for m in registry.values()]


def test_ten_servers_are_discovered() -> None:
    """The scan covers all ten servers, so an empty discovery cannot pass the check below."""
    assert len(_discovered()) == 10


@pytest.mark.parametrize(
    ("launcher_key", "module", "class_name"),
    sorted(_discovered()),
    ids=lambda value: str(value),
)
def test_server_declares_a_key_tied_to_its_config_file(
    launcher_key: str, module: str, class_name: str
) -> None:
    cls = getattr(importlib.import_module(module), class_name)
    assert check_server_key(cls) == [], launcher_key


def test_file_read_key_is_the_module_constant() -> None:
    """The constant form keeps the launcher key `file-read` (a literal would change it)."""
    from mcp_servers.file import read_server

    assert read_server.FileReadMCPServer.server_key == read_server.FILE_READ_SERVER_KEY
    assert "file-read" in mcp_launcher.discover_server_metadata()


def test_empty_server_key_is_reported() -> None:
    class _NoKey(MCPServer):
        server_name = "x-mcp"
        server_key = ""
        own_config_file = "x_mcp_server.toml"

    problems = check_server_key(_NoKey)
    assert len(problems) == 1
    assert "server_key is missing or empty" in problems[0]


def test_mismatched_config_file_is_reported() -> None:
    class _Mismatch(MCPServer):
        server_name = "x-mcp"
        server_key = "x"
        own_config_file = "y_mcp_server.toml"

    problems = check_server_key(_Mismatch)
    assert len(problems) == 1
    assert "does not match server_key 'x'" in problems[0]
