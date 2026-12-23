"""scripts/agent/services/mcp_tool_discovery_fetch.py — per-server /v1/tools fetch and entry validation.

Fetch and validation layer for agent/services/mcp_tool_discovery.py. One HTTP round-trip
per HTTP-transport MCP server, plus every response-level and entry-level rejection that a
round-trip can produce:
  _fetch_server_tools: one server's /v1/tools round-trip, returning entries, findings, an
    unreachable flag and the response body's tool names
  _body_tool_names: all-or-nothing name extraction from a response body's tool list
  _schema_version_error: response-level schema_version acceptance
  _normalize_entries: response body to raw (server_key, server_url, entry) tuples
  ValidatedToolEntry: the typed entry shape `_validate_entry` returns once the checks pass
  _validate_entry / _entry_schema_error / _entry_optional_field_error: the schema-2.0
    contract check for a single tool entry
  _warning_fetch_result / _warning_entry: WARNING findings for a rejected fetch or entry
  _SOURCE / _unified_findings: the startup source id and StartupCheckOutcome construction
    shared with the service

Severity escalation, duplicate exclusion, registry building and drift findings stay on the
service side. Nothing here probes `/health` (`shared/mcp_config.py`'s
`get_effective_health_timeout()` is used only as the request timeout), it never decides a
Security Posture gate, and it never contacts a server other than the one it was given.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from http import HTTPStatus
from logging import getLogger
from typing import Any, NotRequired, TypedDict, cast

import httpx
from mcp_servers.server import MCP_TOOL_SCHEMA_VERSION
from shared.mcp_config import McpServerConfig, get_effective_health_timeout
from shared.resource_scope import validate_tool_schema_v2
from shared.runtime_tool import AgentSafetyTier
from shared.tool_metadata import (
    PreviewCapability,
    ReconciliationPolicy,
    ResourceKeyKind,
    RetryPolicy,
    SideEffectClass,
)

from agent.shared.health_models import StartupCheckOutcome, StartupCheckStatus

logger = getLogger(__name__)

_SOURCE = "mcp_tool_discovery"

_TOOLS_ENDPOINT = "/v1/tools"


class ValidatedToolEntry(TypedDict):
    """A tool entry whose declared field types the fetch layer has verified.

    Required fields are the facts `_entry_schema_error`, `_entry_optional_field_error`, and
    `shared.resource_scope.validate_tool_schema_v2` establish, plus `name` checked directly in
    `_validate_entry`. `capabilities`, when present, is a list of `str`, checked by
    `_entry_optional_field_error`.
    """

    name: str
    description: str
    inputSchema: dict[str, Any]
    is_write: bool
    requires_serial: bool
    resource_scope_kind: str
    resource_scope_keys: Mapping[str, ResourceKeyKind]
    agent_safety_tier: AgentSafetyTier
    side_effect_class: SideEffectClass
    retry_policy: RetryPolicy
    reconciliation_policy: ReconciliationPolicy
    idempotency_required: bool
    preview_capability: PreviewCapability
    policy_version: str
    config_dependent: bool

    status: NotRequired[str]
    enabled: NotRequired[bool]
    capabilities: NotRequired[list[str]]


# Raw tool entry as received from a server's /v1/tools response, tagged with
# the owning server's key and base URL: (server_key, server_url, entry).
_RawEntry = tuple[str, str, ValidatedToolEntry]


async def _fetch_server_tools(
    http_client: httpx.AsyncClient, server_key: str, cfg: McpServerConfig
) -> tuple[list[_RawEntry], list[StartupCheckOutcome], bool, list[str] | None]:
    """Fetch one server's /v1/tools response.

    Returns (entries, findings, is_unreachable, body_names). `body_names` is every
    entry name of a readable response body (see `_body_tool_names`), or None when the
    response was rejected or the names cannot be read. Every rejection branch carries
    None except a response-level `schema_version` rejection, which still yields its
    names when every entry is named.
    """
    try:
        resp = await http_client.get(
            f"{cfg.url}{_TOOLS_ENDPOINT}",
            headers=cfg.auth_headers(),
            timeout=httpx.Timeout(timeout=get_effective_health_timeout(cfg)),
        )
    except (httpx.HTTPError, OSError) as e:
        return _warning_fetch_result(
            f"{server_key} unreachable at {cfg.url}{_TOOLS_ENDPOINT}: {e}"
        )

    if resp.status_code != HTTPStatus.OK:
        return _warning_fetch_result(
            f"{server_key} {_TOOLS_ENDPOINT} returned HTTP {resp.status_code}"
        )

    try:
        body: object = resp.json()
    except ValueError as e:
        return _warning_fetch_result(
            f"{server_key}: {_TOOLS_ENDPOINT} response is not valid JSON: {e}"
        )

    if not isinstance(body, dict):
        return _warning_fetch_result(
            f"{server_key}: {_TOOLS_ENDPOINT} response is not a JSON object "
            f"(got {type(body).__name__})"
        )

    schema_error = _schema_version_error(server_key, body)
    if schema_error is not None:
        raw_tools = body.get("tools")
        return _warning_fetch_result(
            schema_error,
            _body_tool_names(raw_tools) if isinstance(raw_tools, list) else None,
        )

    tools = body.get("tools")
    if not isinstance(tools, list):
        return _warning_fetch_result(
            f"{server_key}: {_TOOLS_ENDPOINT} 'tools' field must be a list "
            f"(got {type(tools).__name__})"
        )

    entries, entry_findings = _normalize_entries(server_key, cfg.url, tools)
    return entries, entry_findings, False, _body_tool_names(tools)


def _validate_entry(
    server_key: str, server_url: str, entry: object
) -> tuple[ValidatedToolEntry | None, StartupCheckOutcome | None]:
    """Validate one raw /v1/tools entry. Returns (normalized_entry_or_None, finding_or_None).

    The final `cast` is the only narrowing boundary: the concrete type of every field
    `ValidatedToolEntry` declares is established here by `_validate_entry` itself (`name`),
    `_entry_schema_error` (`description`, `inputSchema`, and the schema-2.0 contract), and
    `_entry_optional_field_error` (`status`, `enabled`, `config_dependent`), with
    `shared.resource_scope.validate_tool_schema_v2` proving the policy fields.
    `_entry_optional_field_error` also requires `config_dependent` and checks that
    `capabilities` is a list of `str`.
    """
    if not isinstance(entry, dict):
        return _warning_entry(
            f"{server_key}: {_TOOLS_ENDPOINT} tool entry is not an object "
            f"(got {type(entry).__name__})"
        )

    name = entry.get("name")
    if not isinstance(name, str) or not name.strip():
        return _warning_entry(
            f"{server_key}: {_TOOLS_ENDPOINT} entry has invalid name {name!r}"
        )

    schema_error = _entry_schema_error(server_key, name, entry)
    if schema_error is not None:
        return _warning_entry(schema_error)

    field_error = _entry_optional_field_error(server_key, server_url, name, entry)
    if field_error is not None:
        return _warning_entry(field_error)

    return cast(ValidatedToolEntry, entry), None


def _unified_findings(
    messages: Iterable[str], status: StartupCheckStatus
) -> list[StartupCheckOutcome]:
    """Wrap already-formatted messages as findings carrying the unified severity status."""
    return [
        StartupCheckOutcome(source=_SOURCE, status=status, message=message)
        for message in messages
    ]


def _warning_fetch_result(
    msg: str, body_names: list[str] | None = None
) -> tuple[list[_RawEntry], list[StartupCheckOutcome], bool, list[str] | None]:
    """Build a (no entries, one WARNING finding, unreachable=True, body_names) result."""
    return (
        [],
        [
            StartupCheckOutcome(
                source=_SOURCE, status=StartupCheckStatus.WARNING, message=msg
            )
        ],
        True,
        body_names,
    )


def _warning_entry(msg: str) -> tuple[None, StartupCheckOutcome]:
    """Build a (rejected entry, one WARNING finding) validation result."""
    return None, StartupCheckOutcome(
        source=_SOURCE, status=StartupCheckStatus.WARNING, message=msg
    )


def _schema_version_error(server_key: str, body: dict[str, object]) -> str | None:
    """Return the response-level schema_version error, or None when it is accepted.

    Logs a WARNING for a missing or unsupported `schema_version` and a DEBUG line
    when it matches `mcp_servers.server.MCP_TOOL_SCHEMA_VERSION`.
    """
    schema_version = body.get("schema_version")
    if schema_version is None:
        logger.warning(
            "mcp_tool_discovery: server_key=%s missing schema_version in %s response",
            server_key,
            _TOOLS_ENDPOINT,
        )
        return (
            f"{server_key}: {_TOOLS_ENDPOINT} response is missing schema_version "
            f"(expected {MCP_TOOL_SCHEMA_VERSION!r})"
        )
    if schema_version != MCP_TOOL_SCHEMA_VERSION:
        logger.warning(
            "mcp_tool_discovery: server_key=%s unsupported schema_version=%s",
            server_key,
            schema_version,
        )
        return (
            f"{server_key}: {_TOOLS_ENDPOINT} response has unsupported schema_version "
            f"{schema_version!r} (expected {MCP_TOOL_SCHEMA_VERSION!r})"
        )
    logger.debug(
        "mcp_tool_discovery: server_key=%s schema_version=%s",
        server_key,
        schema_version,
    )
    return None


def _normalize_entries(
    server_key: str, server_url: str, tools: list[object]
) -> tuple[list[_RawEntry], list[StartupCheckOutcome]]:
    """Validate one server's raw tool entries into (accepted entries, findings)."""
    entries: list[_RawEntry] = []
    findings: list[StartupCheckOutcome] = []
    for raw_entry in tools:
        normalized, finding = _validate_entry(server_key, server_url, raw_entry)
        if finding is not None:
            findings.append(finding)
        if normalized is not None:
            entries.append((server_key, server_url, normalized))
    return entries, findings


def _body_tool_names(tools: list[object]) -> list[str] | None:
    """Return every entry name of a response body, or None when one name is unreadable.

    All-or-nothing per server: the body counts as readable only when every entry is
    an object with a non-blank string `name`; otherwise the whole server is treated
    as unanswered. An entry rejected only by schema validation stays in the list as
    long as its name is readable. An empty tool list is a readable body with no names.
    """
    names: list[str] = []
    for entry in tools:
        if not isinstance(entry, dict):
            return None
        name = entry.get("name")
        if not isinstance(name, str) or not name.strip():
            return None
        names.append(name)
    return names


def _entry_schema_error(
    server_key: str, name: str, entry: dict[str, object]
) -> str | None:
    """Return the first error for the entry's required fields and schema-2.0 contract."""
    for field_name, expected_type in (
        ("description", str),
        ("inputSchema", dict),
    ):
        value = entry.get(field_name)
        if not isinstance(value, expected_type):
            return f"{server_key}: tool {name!r} has invalid {field_name} {value!r}"

    schema_errors = validate_tool_schema_v2(entry)
    if schema_errors:
        return (
            f"{server_key}: tool {name!r} failed schema-2.0 validation: "
            f"{'; '.join(schema_errors)}"
        )
    return None


def _entry_optional_field_error(
    server_key: str, server_url: str, name: str, entry: dict[str, object]
) -> str | None:
    """Return the first error for the entry's optional typed fields and capabilities.

    `config_dependent` is Required in the producer's entry shape
    (`scripts/mcp_servers/models.py`): an entry without it is rejected, and a present value
    must be an actual `bool`, with no truthy coercion. `capabilities`, when present, must be
    a list of `str`.
    """
    if "config_dependent" not in entry:
        return f"{server_key}: tool {name!r} is missing config_dependent"
    for field_name, expected_type in (
        ("status", str),
        ("enabled", bool),
        ("config_dependent", bool),
    ):
        if field_name in entry and not isinstance(entry[field_name], expected_type):
            return (
                f"{server_key}: tool {name!r} has invalid {field_name} "
                f"{entry[field_name]!r} (expected {expected_type.__name__})"
            )

    return _capabilities_error(server_key, server_url, name, entry.get("capabilities"))


def _capabilities_error(
    server_key: str, server_url: str, name: str, capabilities: object
) -> str | None:
    """Return the error for a malformed `capabilities` value, or None when it is valid."""
    if capabilities is None:
        return None
    if not isinstance(capabilities, list):
        return (
            f"{server_key}: tool {name!r} on server {server_url!r}: "
            "capabilities must be a list"
        )
    if not all(isinstance(item, str) for item in capabilities):
        return (
            f"{server_key}: tool {name!r} on server {server_url!r}: "
            "capabilities must contain only strings"
        )
    return None
