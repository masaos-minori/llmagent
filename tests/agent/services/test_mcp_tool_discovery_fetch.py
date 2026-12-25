"""tests/agent/services/test_mcp_tool_discovery_fetch.py

Same-named companion module for scripts/agent/services/mcp_tool_discovery_fetch.py
(testgap001 REQ-005): it imports the fetch module directly and pins its public
boundary — the per-server `/v1/tools` round-trip result shape, the rejection
wordings of each fetch branch, the all-or-nothing body-name extraction, the
entry-level schema checks, and the WARNING finding constructors — so a rename or
local behavior change is caught at the module itself, not only through
`tests/agent/services/test_mcp_tool_discovery.py`.

Marker: characterization. The pins record observed fetch/validation behavior.

All fixtures are mock transports: no live MCP server is contacted and no
production config is read.
"""

from __future__ import annotations

from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from agent.services import mcp_tool_discovery_fetch as fetch
from agent.shared.health_models import StartupCheckOutcome, StartupCheckStatus
from shared.mcp_config import McpServerConfig, StartupMode, TransportType

pytestmark = pytest.mark.characterization

_KEY = "svc"
_URL = "http://127.0.0.1:9000"
_ENDPOINT = "/v1/tools"


def _server(url: str = _URL) -> McpServerConfig:
    return McpServerConfig(
        transport=TransportType.HTTP,
        url=url,
        startup_mode=StartupMode.PERSISTENT,
        auth_token="test-token",
        required=True,
    )


def _entry(name: str, **overrides: Any) -> dict[str, Any]:
    """One schema-2.1 tool entry as the producer declares it."""
    entry: dict[str, Any] = {
        "name": name,
        "description": "d",
        "inputSchema": {"type": "object", "properties": {}},
        "is_write": False,
        "requires_serial": False,
        "resource_scope_kind": "",
        "resource_scope_keys": {},
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": "2.1",
        "config_dependent": False,
    }
    entry.update(overrides)
    return entry


def _client(
    resp: MagicMock | None = None, *, error: Exception | None = None
) -> AsyncMock:
    http = AsyncMock(spec=httpx.AsyncClient)
    if error is not None:
        http.get = AsyncMock(side_effect=error)
    else:
        http.get = AsyncMock(return_value=resp)
    return http


def _resp(
    status_code: int = 200, body: object = None, *, json_error: bool = False
) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    if json_error:
        resp.json.side_effect = ValueError("not json")
    else:
        resp.json.return_value = body
    return resp


async def _fetch(
    resp: MagicMock | None = None,
    *,
    error: Exception | None = None,
    server: McpServerConfig | None = None,
) -> tuple[list[Any], list[StartupCheckOutcome], bool, list[str] | None]:
    return await fetch._fetch_server_tools(
        _client(resp, error=error), _KEY, server or _server()
    )


def _body(
    tools: list[object], *, schema: object = fetch.MCP_TOOL_SCHEMA_VERSION
) -> dict[str, object]:
    return {"schema_version": schema, "tools": tools}


class TestModuleSurface:
    """The fetch module's public constants and typed shapes."""

    def test_source_and_endpoint_constants(self) -> None:
        assert fetch._SOURCE == "mcp_tool_discovery"
        assert fetch._TOOLS_ENDPOINT == _ENDPOINT

    def test_validated_tool_entry_declares_its_field_map(self) -> None:
        # Measured under the module's `from __future__ import annotations`: every
        # annotation is a lazy ForwardRef, so the required/NotRequired split is
        # carried in the annotation text, not in TypedDict metadata.
        annotations = fetch.ValidatedToolEntry.__annotations__
        assert len(annotations) == 18
        assert {"name", "description", "inputSchema", "config_dependent"} <= set(
            annotations
        )
        not_required = {k for k, v in annotations.items() if "NotRequired" in str(v)}
        assert not_required == {"status", "enabled", "capabilities"}

    def test_warning_constructors_build_warning_findings(self) -> None:
        entries, findings, unreachable, names = fetch._warning_fetch_result("msg")
        assert entries == []
        assert unreachable is True
        assert names is None
        assert findings == [
            StartupCheckOutcome(
                source=fetch._SOURCE, status=StartupCheckStatus.WARNING, message="msg"
            )
        ]
        entry, finding = fetch._warning_entry("entry msg")
        assert entry is None
        assert finding.status == StartupCheckStatus.WARNING

    def test_unified_findings_wrap_messages_with_the_declared_status(self) -> None:
        findings = fetch._unified_findings(["a", "b"], StartupCheckStatus.FATAL)
        assert [f.status for f in findings] == [StartupCheckStatus.FATAL] * 2
        assert [f.message for f in findings] == ["a", "b"]
        assert all(f.source == fetch._SOURCE for f in findings)


@pytest.mark.asyncio
class TestFetchBranches:
    """Each rejection branch of `_fetch_server_tools` is a WARNING + unreachable result."""

    async def test_transport_error_is_a_warning_unreachable_result(self) -> None:
        entries, findings, unreachable, names = await _fetch(
            error=httpx.ConnectError("down")
        )
        assert entries == []
        assert unreachable is True
        assert names is None
        assert len(findings) == 1
        assert findings[0].status == StartupCheckStatus.WARNING
        assert f"{_KEY} unreachable at {_URL}{_ENDPOINT}" in findings[0].message

    async def test_os_error_is_also_caught_as_unreachable(self) -> None:
        _, _, unreachable, _ = await _fetch(error=OSError("socket"))
        assert unreachable is True

    async def test_non_ok_status_is_a_warning(self) -> None:
        entries, findings, unreachable, names = await _fetch(_resp(503))
        assert entries == []
        assert unreachable is True
        assert names is None
        assert findings[0].message == f"{_KEY} {_ENDPOINT} returned HTTP 503"

    async def test_unparseable_json_is_a_warning(self) -> None:
        _, findings, unreachable, names = await _fetch(_resp(json_error=True))
        assert unreachable is True
        assert names is None
        assert "response is not valid JSON" in findings[0].message

    async def test_non_object_body_is_a_warning_with_its_type_name(self) -> None:
        _, findings, _, names = await _fetch(_resp(body=[1]))
        assert names is None
        assert "response is not a JSON object (got list)" in findings[0].message

    async def test_missing_tools_list_is_a_warning(self) -> None:
        _, findings, unreachable, names = await _fetch(
            _resp(body={"schema_version": fetch.MCP_TOOL_SCHEMA_VERSION})
        )
        assert unreachable is True
        assert names is None
        assert (
            f"{_KEY}: {_ENDPOINT} 'tools' field must be a list (got NoneType)"
            in findings[0].message
        )


class TestSchemaVersionGate:
    """Response-level `schema_version` acceptance and its name-carrying rejection."""

    def test_matching_version_is_accepted(self) -> None:
        assert fetch._schema_version_error(_KEY, _body([_entry("a")])) is None

    def test_missing_version_reports_the_expected_value(self) -> None:
        err = fetch._schema_version_error(_KEY, {"tools": []})
        assert err is not None
        assert "missing schema_version" in err
        assert repr(fetch.MCP_TOOL_SCHEMA_VERSION) in err

    def test_unsupported_version_reports_both_values(self) -> None:
        err = fetch._schema_version_error(_KEY, _body([], schema="0.9"))
        assert err is not None
        assert "unsupported schema_version '0.9'" in err

    @pytest.mark.asyncio
    async def test_schema_rejection_still_carries_readable_body_names(self) -> None:
        entries, findings, unreachable, names = await _fetch(
            _resp(body=_body([_entry("a"), _entry("b")], schema="0.9"))
        )
        assert entries == []
        assert unreachable is True
        assert names == ["a", "b"]  # the one rejection branch that reports names
        assert "unsupported schema_version" in findings[0].message

    @pytest.mark.asyncio
    async def test_schema_rejection_with_unreadable_tools_carries_no_names(
        self,
    ) -> None:
        _, _, _, names = await _fetch(
            _resp(body={"schema_version": "0.9", "tools": "nope"})
        )
        assert names is None


class TestBodyToolNames:
    """`_body_tool_names` is all-or-nothing per server."""

    def test_empty_tool_list_is_a_readable_body_with_no_names(self) -> None:
        assert fetch._body_tool_names([]) == []

    def test_every_readable_name_is_kept_even_when_schema_rejects_the_entry(
        self,
    ) -> None:
        assert fetch._body_tool_names(
            [_entry("ok"), _entry("bad", agent_safety_tier="BOGUS")]
        ) == [
            "ok",
            "bad",
        ]

    def test_one_non_object_entry_blanks_the_whole_read(self) -> None:
        assert fetch._body_tool_names([_entry("a"), "not-an-entry"]) is None

    def test_one_blank_name_blanks_the_whole_read(self) -> None:
        assert fetch._body_tool_names([_entry("a"), _entry("  ")]) is None


class TestEntryValidation:
    """`_validate_entry` rejects per-entry shapes with the declared wordings."""

    def _validate(self, entry: object) -> tuple[Any, StartupCheckOutcome | None]:
        return fetch._validate_entry(_KEY, _URL, entry)

    def test_valid_entry_returns_the_entry_with_no_finding(self) -> None:
        entry = _entry("read_file")
        normalized, finding = self._validate(entry)
        assert normalized is entry
        assert finding is None

    def test_non_object_entry_is_rejected_with_its_type_name(self) -> None:
        _, finding = self._validate("string entry")
        assert finding is not None
        assert "tool entry is not an object (got str)" in finding.message

    def test_blank_or_foreign_name_is_rejected(self) -> None:
        for bad in (_entry(""), _entry("   "), _entry(cast(str, 7))):
            _, finding = self._validate(bad)
            assert finding is not None
            assert "entry has invalid name" in finding.message

    def test_missing_or_foreign_required_fields_are_rejected(self) -> None:
        _, finding = self._validate(_entry("a", description=None))
        assert finding is not None
        assert "invalid description None" in finding.message
        _, finding = self._validate(_entry("a", inputSchema=None))
        assert finding is not None
        assert "invalid inputSchema None" in finding.message

    def test_schema_vocabulary_violation_is_a_schema_2_rejection(self) -> None:
        _, finding = self._validate(_entry("a", agent_safety_tier="BOGUS"))
        assert finding is not None
        assert "failed schema-2.0 validation" in finding.message

    def test_missing_config_dependent_is_rejected(self) -> None:
        entry = _entry("a")
        del entry["config_dependent"]
        _, finding = self._validate(entry)
        assert finding is not None
        assert "is missing config_dependent" in finding.message

    def test_optional_typed_fields_reject_foreign_types_without_coercion(self) -> None:
        _, finding = self._validate(_entry("a", status=123))
        assert finding is not None
        assert "invalid status 123 (expected str)" in finding.message
        _, finding = self._validate(_entry("a", enabled="yes"))
        assert finding is not None
        assert "invalid enabled 'yes' (expected bool)" in finding.message
        _, finding = self._validate(_entry("a", config_dependent="true"))
        assert finding is not None
        assert "invalid config_dependent 'true' (expected bool)" in finding.message

    def test_valid_optional_fields_are_accepted(self) -> None:
        normalized, finding = self._validate(
            _entry("a", status="active", enabled=True, capabilities=["search"])
        )
        assert normalized is not None
        assert finding is None

    def test_capabilities_rejections_carry_the_server_url(self) -> None:
        _, finding = self._validate(_entry("a", capabilities="x"))
        assert finding is not None
        assert f"on server {_URL!r}: capabilities must be a list" in finding.message
        _, finding = self._validate(_entry("a", capabilities=[1]))
        assert finding is not None
        assert "capabilities must contain only strings" in finding.message


class TestNormalizeEntries:
    """`_normalize_entries` pairs accepted entries with per-entry findings."""

    def test_accepted_and_rejected_entries_split_into_entries_and_findings(
        self,
    ) -> None:
        tools: list[object] = [_entry("ok"), _entry("bad", description=None)]
        entries, findings = fetch._normalize_entries(_KEY, _URL, tools)
        assert entries == [(_KEY, _URL, tools[0])]
        assert len(findings) == 1
        assert "invalid description None" in findings[0].message

    @pytest.mark.asyncio
    async def test_fetch_happy_path_returns_typed_entries_and_all_body_names(
        self,
    ) -> None:
        tools: list[object] = [_entry("ok"), _entry("bad", description=None)]
        entries, findings, unreachable, names = await _fetch(_resp(body=_body(tools)))
        assert entries == [(_KEY, _URL, tools[0])]
        assert len(findings) == 1
        assert unreachable is False
        assert names == ["ok", "bad"]  # schema-rejected but readable names survive
