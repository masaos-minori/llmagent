"""tests/mcp_servers/test_tools_endpoint_annotation.py

Characterization pins for the exact parsed body of ``GET /v1/tools`` on the four
config-annotated MCP servers (`file_read`, `file_write`, `file_delete`, `git`).

Unlike `tests/mcp_servers/git/test_tools_endpoint.py`, which asserts the shape and
correlation of the availability fields, this file compares the whole parsed body against
an expectation built independently of the annotation code: the module's own `TOOL_LIST`
item plus `enabled`, `disabled_reason`, and `server_key` equal to the module's key
constant. The comparison is on parsed JSON objects, so it pins the field set and values
without pinning the key order each entry is built in (plan mcpconv008 UNK-01).

The pins are written to pass on the unchanged tree and to keep passing after the shared
availability helper lands, which is what makes them a pre-refactor characterization guard.
"""

from __future__ import annotations

import dataclasses
import importlib
from collections.abc import Callable
from types import ModuleType

import pytest
from fastapi.testclient import TestClient
from mcp_servers.server import MCP_TOOL_SCHEMA_VERSION, with_availability
from shared.tool_constants import GIT_WRITE_TOOLS

from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS

pytestmark = pytest.mark.characterization

_AVAILABILITY_KEYS = frozenset({"enabled", "disabled_reason"})


@dataclasses.dataclass(frozen=True)
class _ServerCase:
    """One server endpoint, its key constant, and the two config states to patch."""

    module_path: str
    key_attr: str
    config_module_path: str
    config_cls_name: str
    disabled_kwargs: dict[str, object]
    enabled_kwargs: dict[str, object]
    disabled_reason: str


_SERVER_CASES: tuple[_ServerCase, ...] = (
    _ServerCase(
        module_path="mcp_servers.file.read_server",
        key_attr="FILE_READ_SERVER_KEY",
        config_module_path="mcp_servers.file.read_models",
        config_cls_name="FileReadConfig",
        disabled_kwargs={"allowed_dirs": []},
        enabled_kwargs={"allowed_dirs": ["/tmp"]},
        disabled_reason="allowed_dirs is empty",
    ),
    _ServerCase(
        module_path="mcp_servers.file.write_server",
        key_attr="FILE_WRITE_SERVER_KEY",
        config_module_path="mcp_servers.file.write_models",
        config_cls_name="FileWriteConfig",
        disabled_kwargs={"allowed_dirs": []},
        enabled_kwargs={"allowed_dirs": ["/tmp"]},
        disabled_reason="allowed_dirs is empty",
    ),
    _ServerCase(
        module_path="mcp_servers.file.delete_server",
        key_attr="FILE_DELETE_SERVER_KEY",
        config_module_path="mcp_servers.file.delete_models",
        config_cls_name="FileDeleteConfig",
        disabled_kwargs={"allowed_dirs": []},
        enabled_kwargs={"allowed_dirs": ["/tmp"]},
        disabled_reason="allowed_dirs is empty",
    ),
    _ServerCase(
        module_path="mcp_servers.git.git_server",
        key_attr="GIT_SERVER_KEY",
        config_module_path="mcp_servers.git.git_models",
        config_cls_name="GitConfig",
        disabled_kwargs={"allowed_repo_paths": [], "read_only": True},
        enabled_kwargs={"allowed_repo_paths": ["/tmp"], "read_only": False},
        disabled_reason="allowed_repo_paths is empty",
    ),
)


def _patch_cfg(
    case: _ServerCase, monkeypatch: pytest.MonkeyPatch, **kwargs: object
) -> ModuleType:
    """Replace the server module's loaded config singleton and return the module."""
    module = importlib.import_module(case.module_path)
    config_cls = getattr(
        importlib.import_module(case.config_module_path), case.config_cls_name
    )
    monkeypatch.setattr(module, "_cfg", config_cls(**kwargs))
    return module


def _body(module: ModuleType) -> dict:
    """Return the parsed body of the endpoint's `include_disabled=true` request."""
    client = TestClient(module.app, headers=MCP_TEST_AUTH_HEADERS)
    resp = client.get("/v1/tools?include_disabled=true")
    resp.raise_for_status()
    return dict(resp.json())


def _default_body(module: ModuleType) -> dict:
    """Return the parsed body of the default request, which omits disabled tools."""
    client = TestClient(module.app, headers=MCP_TEST_AUTH_HEADERS)
    resp = client.get("/v1/tools")
    resp.raise_for_status()
    return dict(resp.json())


def _expected_body(
    module: ModuleType, key: str, availability: Callable[[str], tuple[bool, str]]
) -> dict:
    """Build the expected body from the module's `TOOL_LIST`, not from its annotation code."""
    tools = []
    for tool in module.TOOL_LIST:
        enabled, disabled_reason = availability(str(tool["name"]))
        tools.append(
            {
                **tool,
                "enabled": enabled,
                "disabled_reason": disabled_reason,
                "server_key": key,
            }
        )
    return {"schema_version": MCP_TOOL_SCHEMA_VERSION, "tools": tools}


@pytest.mark.parametrize("case", _SERVER_CASES, ids=[c.key_attr for c in _SERVER_CASES])
def test_disabled_body_is_the_annotated_tool_list(
    case: _ServerCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every tool of a fully disabled server is reported with its disabled reason."""
    module = _patch_cfg(case, monkeypatch, **case.disabled_kwargs)
    expected = _expected_body(
        module,
        getattr(module, case.key_attr),
        lambda name: (False, case.disabled_reason),
    )
    assert _body(module) == expected


@pytest.mark.parametrize("case", _SERVER_CASES, ids=[c.key_attr for c in _SERVER_CASES])
def test_enabled_body_is_the_annotated_tool_list(
    case: _ServerCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every tool of a fully enabled server carries an empty reason and the module key."""
    module = _patch_cfg(case, monkeypatch, **case.enabled_kwargs)
    expected = _expected_body(
        module, getattr(module, case.key_attr), lambda name: (True, "")
    )
    body = _body(module)
    assert body == expected
    for entry in body["tools"]:
        assert isinstance(entry["server_key"], str), entry["name"]


@pytest.mark.parametrize("case", _SERVER_CASES, ids=[c.key_attr for c in _SERVER_CASES])
def test_default_request_omits_disabled_tools(
    case: _ServerCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The default request publishes no tool at all when the server is fully disabled."""
    module = _patch_cfg(case, monkeypatch, **case.disabled_kwargs)
    assert _default_body(module) == {
        "schema_version": MCP_TOOL_SCHEMA_VERSION,
        "tools": [],
    }


def test_git_read_only_body_disables_only_write_tools(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`read_only=true` disables exactly the write tools, with its own reason string."""
    case = next(c for c in _SERVER_CASES if c.key_attr == "GIT_SERVER_KEY")
    module = _patch_cfg(case, monkeypatch, allowed_repo_paths=["/tmp"], read_only=True)
    expected = _expected_body(
        module,
        getattr(module, case.key_attr),
        lambda name: (
            (False, "read_only=true") if name in GIT_WRITE_TOOLS else (True, "")
        ),
    )
    body = _body(module)
    assert body == expected
    assert {entry["name"] for entry in body["tools"] if not entry["enabled"]} == set(
        GIT_WRITE_TOOLS
    )


def test_with_availability_attaches_only_the_availability_fields() -> None:
    """The shared helper attaches the pair and leaves `server_key` to the caller (REQ-002)."""
    tool = importlib.import_module("mcp_servers.file.read_tools").TOOL_LIST[0]
    result = with_availability(
        tool, enabled=False, disabled_reason="allowed_dirs is empty"
    )
    assert result["enabled"] is False
    assert result["disabled_reason"] == "allowed_dirs is empty"
    assert "server_key" not in result
    rest = {
        key: value for key, value in result.items() if key not in _AVAILABILITY_KEYS
    }
    assert rest == dict(tool)
    assert "enabled" not in tool, "the input tool must not be mutated"


def test_git_read_only_default_request_keeps_only_read_tools(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Under `read_only=true` the default request publishes the read tools only."""
    case = next(c for c in _SERVER_CASES if c.key_attr == "GIT_SERVER_KEY")
    module = _patch_cfg(case, monkeypatch, allowed_repo_paths=["/tmp"], read_only=True)
    body = _default_body(module)
    assert body["schema_version"] == MCP_TOOL_SCHEMA_VERSION
    published = {entry["name"] for entry in body["tools"]}
    assert published == {str(tool["name"]) for tool in module.TOOL_LIST} - set(
        GIT_WRITE_TOOLS
    )
    assert published, "an empty publish list would satisfy the comparison vacuously"
