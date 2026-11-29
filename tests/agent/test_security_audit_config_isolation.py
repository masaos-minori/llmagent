"""Static and unit tests for the Agent-side configuration isolation boundary.

Requirement citation: docs/10_adr/adr_02_01_002_platform-config-isolation.md
(ADR-002 INV-04; REQ-001 connection-only Agent configuration, REQ-002 fail-closed
empty secret, REQ-003 contract classification of this module).
"""

from __future__ import annotations

import pathlib
import re
import tomllib
from contextlib import ExitStack
from unittest.mock import MagicMock, patch

import pytest
from agent.shared.health_models import StartupCheckStatus, StartupValidationResult
from agent.startup_validation import StartupValidationPipeline
from shared.config_utils import resolve_env_ref
from shared.mcp_call_state_contract import resolve_control_token
from shared.mcp_config import (
    _MCP_SERVER_KEYS,
    McpServerConfig,
    StartupMode,
    TransportType,
)

pytestmark = [pytest.mark.contract]

_FORBIDDEN_SECURITY_IMPORTS = [
    "from mcp_servers.shell.shell_models",
    "from mcp_servers.git.git_models",
    "from mcp_servers.github.github_models_config",
    "from mcp_servers.cicd.cicd_models",
]
_AGENT_DIR = pathlib.Path("scripts/agent")
_AGENT_CONFIG_PATH = pathlib.Path("config/agent.toml")
_ENV_REF_SHAPE_RE = re.compile(r"^\$\{ENV:[A-Za-z_][A-Za-z0-9_]*\}$")
_SECRET_BEARING_KEYS = ("auth_token", "control_auth_token")


def test_only_audit_module_imports_security_server_config() -> None:
    """ADR-002 INV-01: no Agent module imports an MCP server's config models.

    The name is kept as a stable ADR citation anchor. The exemption this test used to give
    ``security_audit_config.py`` is gone, because the module it exempted no longer exists, so the scan
    now covers every file under ``scripts/agent/``.
    """
    violations: list[str] = []
    for py_file in _AGENT_DIR.rglob("*.py"):
        content = py_file.read_text()
        for pattern in _FORBIDDEN_SECURITY_IMPORTS:
            if pattern in content:
                violations.append(f"{py_file}: {pattern}")
    assert not violations, (
        "Direct security server config imports inside Agent modules:\n"
        + "\n".join(violations)
    )


def test_audit_dtos_hold_no_secret_fields() -> None:
    """ADR-002 Exceptions: the Agent's security DTOs carry posture fields only, never secrets.

    Retargeted from the deleted audit config DTOs to the posture DTOs that replaced them.
    """
    import dataclasses

    from shared.security import posture_contract, result_dto

    secret_fields = {"auth_token", "github_token", "token", "api_key", "password"}
    dto_classes = [
        obj
        for module in (result_dto, posture_contract)
        for obj in vars(module).values()
        if dataclasses.is_dataclass(obj)
    ]
    assert dto_classes, "the security DTO modules expose no dataclasses"
    for cls in dto_classes:
        names = {field.name for field in dataclasses.fields(cls)}
        assert not names & secret_fields, (cls.__name__, names & secret_fields)


def _run_config_stage(mcp_servers: dict[str, object]) -> StartupValidationResult:
    """Run the real check_config() with its two module-level config checks mocked to clean
    passes, leaving the inline mcp_auth check live (same pair ``agent.startup_validation``
    exposes as import sites). check_config() is synchronous, so this helper is too.
    """
    ctx = MagicMock()
    ctx.cfg.mcp.mcp_servers = mcp_servers
    mocks: dict[str, object] = {
        "check_routing_safety_tiers": MagicMock(return_value=[]),
        "_check_component_mandatoriness": MagicMock(),
    }
    with ExitStack() as stack:
        for name, mock_obj in mocks.items():
            stack.enter_context(patch(f"agent.startup_validation.{name}", mock_obj))
        return StartupValidationPipeline(ctx, MagicMock()).check_config()


def _mcp_auth_outcomes(result: StartupValidationResult) -> list[StartupCheckStatus]:
    return [o.status for o in result.outcomes if o.source == "mcp_auth"]


def test_agent_config_holds_only_connection_keys() -> None:
    """ADR-002 INV-04 REQ-001: every [mcp_servers.*] key in config/agent.toml is a
    connection-owned key and secrets appear only as ${ENV:...} references.
    """
    data = tomllib.loads(_AGENT_CONFIG_PATH.read_text(encoding="utf-8"))
    servers = data.get("mcp_servers", {})
    assert servers, "config/agent.toml declares no [mcp_servers.*] tables"

    declared = set(_MCP_SERVER_KEYS)
    foreign_keys = sorted(
        f"mcp_servers.{key}.{name}"
        for key, table in servers.items()
        for name in table
        if name not in declared
    )
    assert not foreign_keys, (
        "Agent configuration holds keys outside the declared connection set "
        "(ADR-002 INV-04): " + ", ".join(foreign_keys)
    )
    literal_secrets = sorted(
        f"mcp_servers.{key}.{name}"
        for key, table in servers.items()
        for name in _SECRET_BEARING_KEYS
        if isinstance(table.get(name), str)
        and not _ENV_REF_SHAPE_RE.fullmatch(table[name])
    )
    assert not literal_secrets, (
        "Agent configuration holds a literal credential value instead of an "
        "${ENV:...} reference (ADR-002 INV-04): " + ", ".join(literal_secrets)
    )


def test_enabled_server_with_empty_auth_token_is_fatal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ADR-002 INV-04 REQ-002: an enabled server whose auth token resolves to an empty
    value aborts startup at every gate that sees it.
    """
    result = _run_config_stage({"web": MagicMock(auth_token="", is_disabled=False)})
    outcomes = [o for o in result.outcomes if o.source == "mcp_auth"]
    assert len(outcomes) == 1
    assert outcomes[0].status == StartupCheckStatus.FATAL
    assert "web" in outcomes[0].message

    with pytest.raises(ValueError, match="auth_token must not be empty"):
        McpServerConfig(
            transport=TransportType.HTTP,
            url="https://example.local/mcp",
            startup_mode=StartupMode.PERSISTENT,
            auth_token="",
        )

    monkeypatch.delenv("ADR002_INV04_UNSET_AUTH_TOKEN", raising=False)
    with pytest.raises(ValueError, match="which is not set"):
        resolve_env_ref("${ENV:ADR002_INV04_UNSET_AUTH_TOKEN}")


def test_empty_control_auth_token_closes_control_paths_without_abort(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ADR-002 INV-04 REQ-002: an empty or unresolved control_auth_token closes the
    control paths but never aborts startup.
    """
    server = MagicMock(auth_token="set-token", control_auth_token="", is_disabled=False)
    result = _run_config_stage({"web": server})
    assert _mcp_auth_outcomes(result) == [StartupCheckStatus.OK]

    monkeypatch.delenv("ADR002_INV04_UNSET_CONTROL_TOKEN", raising=False)
    assert resolve_control_token("${ENV:ADR002_INV04_UNSET_CONTROL_TOKEN}") == ""
    assert resolve_control_token("") == ""
