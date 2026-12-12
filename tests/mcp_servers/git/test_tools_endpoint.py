"""tests/test_tools_endpoint.py

Live /v1/tools endpoint validation for file-server and git-server MCP tools.

Asserts every tool in GET /v1/tools responses carries enabled: bool and
disabled_reason: str, and that the two correlate (enabled=True <=> disabled_reason == "").
For the git server it also compares the published inputSchema with the request model the
schema is generated from, so a hand-written dictionary cannot drift from the enforced fields.

See also tests/test_mcp_tools_validation.py (requirement 15) for sibling tests
validating exact disabled_reason string values and computation-level correctness;
this file validates the contract shape against malformed-metadata reaching Agent-side discovery.
"""

from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient
from mcp_servers.git import git_models
from mcp_servers.request_contract import build_input_schema
from pydantic import BaseModel

from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS

_FILE_SERVERS: list[tuple[str, str, str]] = [
    ("mcp_servers.file.read_server", "FileReadConfig", "mcp_servers.file.read_models"),
    (
        "mcp_servers.file.write_server",
        "FileWriteConfig",
        "mcp_servers.file.write_models",
    ),
    (
        "mcp_servers.file.delete_server",
        "FileDeleteConfig",
        "mcp_servers.file.delete_models",
    ),
]

# All three file servers now wire include_disabled/disabled_code through
# build_tools_response() (REQ-005: read_server.py, write_server.py, delete_server.py
# all migrated) — the include_disabled/disabled_code-specific tests below can use
# the full _FILE_SERVERS list.
_FILE_SERVERS_REQ_005 = _FILE_SERVERS

# Each published git tool mapped to the request model its inputSchema is generated from
# (REQ-004). The ten names are the tool inventory the endpoint reports.
_GIT_TOOL_MODELS: dict[str, type[BaseModel]] = {
    "git_status": git_models.GitStatusRequest,
    "git_log": git_models.GitLogRequest,
    "git_diff": git_models.GitDiffRequest,
    "git_branch": git_models.GitBranchRequest,
    "git_show": git_models.GitShowRequest,
    "git_add": git_models.GitAddRequest,
    "git_commit": git_models.GitCommitRequest,
    "git_checkout": git_models.GitCheckoutRequest,
    "git_pull": git_models.GitPullRequest,
    "git_push": git_models.GitPushRequest,
}


@pytest.mark.parametrize("server_mod_path, cfg_cls_name, cfg_mod_path", _FILE_SERVERS)
def test_file_server_tools_disabled_when_allowed_dirs_empty(
    server_mod_path: str,
    cfg_cls_name: str,
    cfg_mod_path: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """All tools are disabled when allowed_dirs is empty.

    include_disabled=true: once a file server switches its /v1/tools handler to
    build_tools_response() (REQ-005), the default include_disabled=False would
    filter this response down to an empty list and this assertion would pass
    vacuously instead of exercising the disabled state.
    """
    server_mod = importlib.import_module(server_mod_path)
    cfg_mod = importlib.import_module(cfg_mod_path)
    cfg_cls = getattr(cfg_mod, cfg_cls_name)
    monkeypatch.setattr(server_mod, "_cfg", cfg_cls(allowed_dirs=[]))
    client = TestClient(server_mod.app, headers=MCP_TEST_AUTH_HEADERS)
    data = client.get("/v1/tools?include_disabled=true").json()
    assert data["tools"]
    for tool in data["tools"]:
        assert tool["enabled"] is False
        assert (
            isinstance(tool["disabled_reason"], str) and tool["disabled_reason"] != ""
        )


@pytest.mark.parametrize("server_mod_path, cfg_cls_name, cfg_mod_path", _FILE_SERVERS)
def test_file_server_tools_enabled_when_allowed_dirs_set(
    server_mod_path: str,
    cfg_cls_name: str,
    cfg_mod_path: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """All tools are enabled when allowed_dirs is non-empty."""
    server_mod = importlib.import_module(server_mod_path)
    cfg_mod = importlib.import_module(cfg_mod_path)
    cfg_cls = getattr(cfg_mod, cfg_cls_name)
    monkeypatch.setattr(server_mod, "_cfg", cfg_cls(allowed_dirs=["/tmp"]))
    client = TestClient(server_mod.app, headers=MCP_TEST_AUTH_HEADERS)
    data = client.get("/v1/tools").json()
    for tool in data["tools"]:
        assert tool["enabled"] is True
        assert (
            isinstance(tool["disabled_reason"], str) and tool["disabled_reason"] == ""
        )


@pytest.mark.parametrize(
    "server_mod_path, cfg_cls_name, cfg_mod_path", _FILE_SERVERS_REQ_005
)
def test_file_server_include_disabled_false_omits_disabled_tools(
    server_mod_path: str,
    cfg_cls_name: str,
    cfg_mod_path: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """include_disabled=false (the default) omits disabled tools (REQ-005)."""
    server_mod = importlib.import_module(server_mod_path)
    cfg_mod = importlib.import_module(cfg_mod_path)
    cfg_cls = getattr(cfg_mod, cfg_cls_name)
    monkeypatch.setattr(server_mod, "_cfg", cfg_cls(allowed_dirs=[]))
    client = TestClient(server_mod.app, headers=MCP_TEST_AUTH_HEADERS)
    data = client.get("/v1/tools?include_disabled=false").json()
    assert data["tools"] == []


@pytest.mark.parametrize(
    "server_mod_path, cfg_cls_name, cfg_mod_path", _FILE_SERVERS_REQ_005
)
def test_file_server_disabled_code_filters_to_matching_tools(
    server_mod_path: str,
    cfg_cls_name: str,
    cfg_mod_path: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """disabled_code filters the response to tools matching that reason (REQ-005)."""
    server_mod = importlib.import_module(server_mod_path)
    cfg_mod = importlib.import_module(cfg_mod_path)
    cfg_cls = getattr(cfg_mod, cfg_cls_name)
    monkeypatch.setattr(server_mod, "_cfg", cfg_cls(allowed_dirs=[]))
    client = TestClient(server_mod.app, headers=MCP_TEST_AUTH_HEADERS)
    data = client.get(
        "/v1/tools?include_disabled=true&disabled_code=allowed_dirs+is+empty"
    ).json()
    assert data["tools"]
    for tool in data["tools"]:
        assert tool["disabled_reason"] == "allowed_dirs is empty"


def test_git_tools_all_disabled_when_allowed_repo_paths_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """All git tools are disabled when allowed_repo_paths is empty.

    include_disabled=true: since REQ-005, git_server.py's /v1/tools now filters
    out disabled tools by default (via build_tools_response()) — without this
    parameter the response would be an empty list and this assertion would pass
    vacuously instead of exercising the disabled state.
    """
    from mcp_servers.git import server as git_server
    from mcp_servers.git.git_models import GitConfig

    monkeypatch.setattr(
        git_server, "_cfg", GitConfig(allowed_repo_paths=[], read_only=True)
    )
    client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
    data = client.get("/v1/tools?include_disabled=true").json()
    assert {tool["name"] for tool in data["tools"]} == set(_GIT_TOOL_MODELS), (
        "every git tool must be reported; a bare truthiness check passes on an empty list"
    )
    for tool in data["tools"]:
        assert tool["enabled"] is False
        assert (
            isinstance(tool["disabled_reason"], str) and tool["disabled_reason"] != ""
        )


def test_git_write_tools_disabled_when_read_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Only write tools are disabled when read_only=true with valid repo paths.

    include_disabled=true: see test_git_tools_all_disabled_when_allowed_repo_paths_empty
    for why this is required post-REQ-005.
    """
    from mcp_servers.git import server as git_server
    from mcp_servers.git.git_models import GitConfig
    from shared.tool_constants import GIT_WRITE_TOOLS

    monkeypatch.setattr(
        git_server, "_cfg", GitConfig(allowed_repo_paths=["/tmp"], read_only=True)
    )
    client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
    data = client.get("/v1/tools?include_disabled=true").json()
    assert data["tools"]
    for tool in data["tools"]:
        expect_disabled = tool["name"] in GIT_WRITE_TOOLS
        assert tool["enabled"] is (not expect_disabled)
        assert (tool["disabled_reason"] != "") is expect_disabled


def test_git_tools_all_enabled_when_repo_paths_set_and_not_read_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """All git tools are enabled when allowed_repo_paths is set and read_only=false."""
    from mcp_servers.git import server as git_server
    from mcp_servers.git.git_models import GitConfig

    monkeypatch.setattr(
        git_server, "_cfg", GitConfig(allowed_repo_paths=["/tmp"], read_only=False)
    )
    client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
    data = client.get("/v1/tools").json()
    for tool in data["tools"]:
        assert tool["enabled"] is True
        assert (
            isinstance(tool["disabled_reason"], str) and tool["disabled_reason"] == ""
        )


def test_git_include_disabled_false_omits_disabled_tools(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """include_disabled=false (the default) omits disabled tools (REQ-005)."""
    from mcp_servers.git import server as git_server
    from mcp_servers.git.git_models import GitConfig

    monkeypatch.setattr(
        git_server, "_cfg", GitConfig(allowed_repo_paths=[], read_only=True)
    )
    client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
    data = client.get("/v1/tools?include_disabled=false").json()
    assert data["tools"] == []


def test_git_disabled_code_filters_to_matching_tools(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """disabled_code filters the response to tools matching that reason (REQ-005)."""
    from mcp_servers.git import server as git_server
    from mcp_servers.git.git_models import GitConfig

    monkeypatch.setattr(
        git_server, "_cfg", GitConfig(allowed_repo_paths=[], read_only=True)
    )
    client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
    data = client.get(
        "/v1/tools?include_disabled=true&disabled_code=allowed_repo_paths+is+empty"
    ).json()
    assert data["tools"]
    for tool in data["tools"]:
        assert tool["disabled_reason"] == "allowed_repo_paths is empty"


def test_git_pull_declares_no_preview_capability(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """git_pull declares preview_capability none, so no tool execution runs pre-approval.

    The assertion reads the full entry the response carries, because build_tools_response()
    spreads the tool dict, so the published declaration is the one the Agent classifies against.
    """
    from mcp_servers.git import server as git_server
    from mcp_servers.git.git_models import GitConfig
    from shared.tool_constants import GIT_WRITE_TOOLS

    monkeypatch.setattr(
        git_server, "_cfg", GitConfig(allowed_repo_paths=["/tmp"], read_only=False)
    )
    client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
    data = client.get("/v1/tools?include_disabled=true").json()
    entries = {tool["name"]: tool for tool in data["tools"]}
    assert set(entries) == set(_GIT_TOOL_MODELS)

    entry = entries["git_pull"]
    assert entry["preview_capability"] == "none"
    assert "fast-forward" in entry["description"]
    assert "read_only=false" in entry["description"]
    # The published schema has no dry_run property, per the companion model row.
    assert "dry_run" not in entry["inputSchema"]["properties"]

    # The other write tools keep the capability: only git_pull moved to none.
    for name, other in entries.items():
        if name in GIT_WRITE_TOOLS and name != "git_pull":
            assert other["preview_capability"] == "dry_run", name


def test_enabled_and_disabled_reason_types_across_all_servers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Assert type-correctness of enabled/disabled_reason across all four servers' fully-enabled state."""
    from mcp_servers.git import server as git_server
    from mcp_servers.git.git_models import GitConfig

    # File servers
    for server_mod_path, cfg_cls_name, cfg_mod_path in _FILE_SERVERS:
        server_mod = importlib.import_module(server_mod_path)
        cfg_mod = importlib.import_module(cfg_mod_path)
        cfg_cls = getattr(cfg_mod, cfg_cls_name)
        monkeypatch.setattr(server_mod, "_cfg", cfg_cls(allowed_dirs=["/tmp"]))
        client = TestClient(server_mod.app, headers=MCP_TEST_AUTH_HEADERS)
        data = client.get("/v1/tools").json()
        for tool in data["tools"]:
            assert isinstance(tool["enabled"], bool)
            assert isinstance(tool["disabled_reason"], str)

    # Git server
    monkeypatch.setattr(
        git_server, "_cfg", GitConfig(allowed_repo_paths=["/tmp"], read_only=False)
    )
    client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
    data = client.get("/v1/tools").json()
    for tool in data["tools"]:
        assert isinstance(tool["enabled"], bool)
        assert isinstance(tool["disabled_reason"], str)


def test_git_published_schema_equals_the_request_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-004: the schema a client discovers is the constraint set the model enforces.

    The comparison is against `build_input_schema(model)` for every git tool, so a
    hand-written dictionary that omits a constraint fails here; the tool-name set is
    asserted explicitly because a bare truthiness check passes on an empty response.
    """
    from mcp_servers.git import server as git_server
    from mcp_servers.git.git_models import GitConfig

    monkeypatch.setattr(
        git_server, "_cfg", GitConfig(allowed_repo_paths=["/tmp"], read_only=False)
    )
    client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
    data = client.get("/v1/tools").json()
    published = {tool["name"]: tool["inputSchema"] for tool in data["tools"]}
    assert set(published) == set(_GIT_TOOL_MODELS)

    for name, model in _GIT_TOOL_MODELS.items():
        schema = published[name]
        assert schema == build_input_schema(model), f"{name}: schema is not the model's"
        # Every model constraint is published, not only the property names.
        required = [
            field_name
            for field_name, field in model.model_fields.items()
            if field.is_required()
        ]
        assert sorted(schema.get("required", [])) == sorted(required), name
        assert schema.get("additionalProperties") is False, name
        properties = schema["properties"]
        for field_name, field in model.model_fields.items():
            property_schema = properties[field_name]
            assert property_schema.get("description") == field.description, (
                f"{name}.{field_name}: published description is not the model's"
            )
            constraints = field.metadata
            for constraint in constraints:
                if hasattr(constraint, "min_length"):
                    key = (
                        "minItems"
                        if property_schema.get("type") == "array"
                        else "minLength"
                    )
                    assert property_schema.get(key) == constraint.min_length, (
                        f"{name}.{field_name}: {key} is not published"
                    )
                if hasattr(constraint, "ge"):
                    assert property_schema.get("minimum") == constraint.ge, (
                        f"{name}.{field_name}: minimum is not published"
                    )
                if hasattr(constraint, "le"):
                    assert property_schema.get("maximum") == constraint.le, (
                        f"{name}.{field_name}: maximum is not published"
                    )
