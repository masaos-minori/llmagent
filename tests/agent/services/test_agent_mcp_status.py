"""
tests/test_agent_mcp_status.py
Unit tests for McpStatusService and _tier_for_server.
"""

from __future__ import annotations

import dataclasses
from types import SimpleNamespace
from typing import Any, Literal, cast
from unittest.mock import MagicMock, patch

import httpx
import pytest
from agent.services.config_pending_state import PendingMcpRecord
from agent.services.enums import McpAvailability, McpTier
from agent.services.exceptions import McpProbeError
from agent.services.mcp_status import (
    TIER_LABELS,
    McpPendingRow,
    McpStatusService,
    _interpretation_fields,
    _lifecycle_fields,
    _tier_for_server,
)
from agent.services.models import McpProbeResult
from httpx import AsyncClient
from shared.mcp_config import McpServerConfig, StartupMode, TransportType
from shared.mcp_health_contract import (
    CAPABILITY_STATE_DEGRADED,
    CAPABILITY_STATE_OK,
    CAPABILITY_STATE_UNAVAILABLE,
    READINESS_COUNT_PROVEN,
    parse_health_body,
    readiness_from_report,
)
from shared.security.result_dto import (
    REASON_CAPABILITY_UNAVAILABLE,
    SECURITY_REASON_CODES,
)


class TestTierForServer:
    """Agentcfg003 REQ-004: _tier_for_server consumes the declared tiers of the
    server's registered tools, not a configuration map."""

    def test_no_tools_returns_read_only(self) -> None:
        assert _tier_for_server([]) == McpTier.READ_ONLY

    def test_read_only_tool_returns_read_only(self) -> None:
        assert _tier_for_server(["READ_ONLY"]) == McpTier.READ_ONLY

    def test_write_safe_tool_returns_write_safe(self) -> None:
        assert _tier_for_server(["WRITE_SAFE"]) == McpTier.WRITE_SAFE

    def test_dangerous_tool_returns_write_dangerous(self) -> None:
        assert _tier_for_server(["WRITE_DANGEROUS"]) == McpTier.WRITE_DANGEROUS

    def test_admin_tool_returns_admin(self) -> None:
        assert _tier_for_server(["ADMIN"]) == McpTier.ADMIN

    def test_highest_tier_wins(self) -> None:
        assert (
            _tier_for_server(["READ_ONLY", "WRITE_DANGEROUS"])
            == McpTier.WRITE_DANGEROUS
        )

    def test_admin_beats_dangerous(self) -> None:
        assert _tier_for_server(["ADMIN", "WRITE_DANGEROUS"]) == McpTier.ADMIN

    def test_unknown_declared_tier_raises_mcp_probe_error(self) -> None:
        with pytest.raises(McpProbeError, match="Unknown declared tier"):
            _tier_for_server(["SUPER_DANGEROUS"])


class TestTierLabels:
    def test_tier_labels_cover_all_tiers(self) -> None:
        for tier in McpTier:
            assert tier in TIER_LABELS

    def test_read_only_label_is_no(self) -> None:
        assert TIER_LABELS[McpTier.READ_ONLY] == "no"

    def test_write_safe_label(self) -> None:
        assert TIER_LABELS[McpTier.WRITE_SAFE] == "write-safe"

    def test_write_dangerous_label(self) -> None:
        assert TIER_LABELS[McpTier.WRITE_DANGEROUS] == "dangerous"

    def test_admin_label(self) -> None:
        assert TIER_LABELS[McpTier.ADMIN] == "admin"


class TestGetHttpStatusSandboxBackend:
    @pytest.mark.asyncio
    async def test_reads_sandbox_backend_from_details(self) -> None:
        """_get_http_status_with_interpretation reads sandbox_backend from details dict."""
        service = McpStatusService.__new__(McpStatusService)

        class _FakeResponse:
            status_code = 200

            def json(self):
                return {
                    "status": "ok",
                    "ready": True,
                    "dependencies": {},
                    "details": {"sandbox_backend": "firejail"},
                }

        class _FakeClient:
            async def get(self, url: str, timeout: float = 5.0):
                return _FakeResponse()

        status = await service._get_http_status_with_interpretation(
            cast("AsyncClient", _FakeClient()), "http://localhost:8009"
        )
        assert status.availability == McpAvailability.OK
        assert status.sandbox == "firejail"

    @pytest.mark.asyncio
    async def test_returns_empty_when_sandbox_backend_missing_from_details(
        self,
    ) -> None:
        service = McpStatusService.__new__(McpStatusService)

        class _FakeResponse:
            status_code = 200

            def json(self):
                return {
                    "status": "ok",
                    "ready": True,
                    "dependencies": {},
                    "details": {},
                }

        class _FakeClient:
            async def get(self, url: str, timeout: float = 5.0):
                return _FakeResponse()

        status = await service._get_http_status_with_interpretation(
            cast("AsyncClient", _FakeClient()), "http://localhost:8009"
        )
        assert status.availability == McpAvailability.OK
        assert status.sandbox == ""


class TestGetHttpStatusInterpretation:
    """mcpcallref010: `_get_http_status_with_interpretation()` interprets every
    probed body once and carries the result on the named result (REQ-001/REQ-002)."""

    @staticmethod
    def _service_with_body(
        body: dict[str, object],
    ) -> tuple[McpStatusService, object]:
        service = McpStatusService.__new__(McpStatusService)

        class _FakeResponse:
            status_code = 200

            def json(self):
                return dict(body)

        class _FakeClient:
            async def get(self, url: str, timeout: float = 5.0):
                return _FakeResponse()

        return service, _FakeClient()

    @pytest.mark.asyncio
    async def test_interpretation_filled_for_ok_body(self) -> None:
        service, client = self._service_with_body(
            {"status": "ok", "ready": True, "dependencies": {"db": "up"}}
        )
        status = await service._get_http_status_with_interpretation(
            cast("AsyncClient", client), "http://localhost:8009"
        )
        assert status.availability == McpAvailability.OK
        assert status.interpretation is not None
        assert status.interpretation.self_reported_status == "ok"

    @pytest.mark.asyncio
    async def test_interpretation_filled_for_empty_body(self) -> None:
        """An empty body still interprets (status unknown); the row fields stay
        empty, covered by the probe_all row test below."""
        service, client = self._service_with_body({})
        status = await service._get_http_status_with_interpretation(
            cast("AsyncClient", client), "http://localhost:8009"
        )
        assert status.availability == McpAvailability.OK
        assert status.sandbox == ""
        assert status.interpretation is not None
        assert status.interpretation.self_reported_status == "unknown"
        assert status.interpretation.parse_failure_reason is None

    @pytest.mark.asyncio
    async def test_interpretation_none_when_interpretation_raises(self) -> None:
        """A dict `details` body makes the interpreter raise; interpretation stays
        None while the availability and sandbox values still come through."""
        service, client = self._service_with_body(
            {
                "status": "ok",
                "ready": True,
                "dependencies": {},
                "details": {"sandbox_backend": "firejail"},
            }
        )
        status = await service._get_http_status_with_interpretation(
            cast("AsyncClient", client), "http://localhost:8009"
        )
        assert status.availability == McpAvailability.OK
        assert status.sandbox == "firejail"
        assert status.interpretation is None


class _BodyClient:
    """Async httpx.AsyncClient stand-in whose every GET returns the given body."""

    def __init__(self, body: dict[str, object]) -> None:
        self._body = body

    async def __aenter__(self) -> _BodyClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        pass

    async def get(self, *args: object, **kwargs: object) -> MagicMock:
        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = dict(self._body)
        return resp


class TestProbeAllRowInterpretationFields:
    """mcpcallref010: the displayed row carries the probe's interpretation, and
    its interpretation-derived fields are copied only for a non-empty dict body."""

    @staticmethod
    def _cfg() -> McpServerConfig:
        return McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8000",
            startup_mode=StartupMode.PERSISTENT,
            auth_token="test-token",
        )

    async def _probe_one(self, body: dict[str, object]) -> McpProbeResult:
        cfg = self._cfg()
        ctx = MagicMock()
        ctx.cfg.mcp.mcp_servers = {"srv": cfg}
        ctx.services_required.runtime_tools = None
        with patch(
            "agent.services.mcp_status.httpx.AsyncClient",
            lambda **kwargs: _BodyClient(body),
        ):
            status = McpStatusService(ctx=ctx)
            results = await status.probe_all()
        return results[0]

    @pytest.mark.asyncio
    async def test_row_fields_stay_empty_for_empty_body(self) -> None:
        row = await self._probe_one({})
        assert row.interpretation is not None
        assert row.interpretation.self_reported_status == "unknown"
        assert row.self_reported_status == ""
        assert row.dependency_summary == []
        assert row.details_summary == []

    @pytest.mark.asyncio
    async def test_row_copies_interpretation_fields_for_ok_body(self) -> None:
        row = await self._probe_one(
            {"status": "ok", "ready": True, "dependencies": {"db": "up"}}
        )
        assert row.interpretation is not None
        assert row.self_reported_status == "ok"
        assert row.dependency_summary == ["db: up"]
        assert row.details_summary == []


class TestProbeAllHealthTimeout:
    def test_zero_health_timeout_is_rejected_at_load(self) -> None:
        """REQ-001/AC-01: health_timeout=0 is rejected at config load, so probe_all never sees it."""
        with pytest.raises(ValueError, match="health_timeout must be > 0"):
            McpServerConfig(
                transport=TransportType.HTTP,
                url="http://127.0.0.1:8000",
                startup_mode=StartupMode.PERSISTENT,
                auth_token="test-token",
                health_timeout=0,
            )

    @pytest.mark.asyncio
    async def test_probe_all_uses_the_effective_timeout_for_the_request(self) -> None:
        """T-01 (REQ-001/AC-01): the per-server value reaches the /mcp status request site."""
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8000",
            startup_mode=StartupMode.PERSISTENT,
            auth_token="test-token",
            health_timeout=12.0,
        )

        captured_kwargs: dict[str, object] = {}
        captured_request_timeouts: list[object] = []
        captured_headers: list[dict[str, str] | None] = []

        class _FakeAsyncClient:
            def __init__(self, **kwargs: object) -> None:
                captured_kwargs.update(kwargs)

            async def __aenter__(self) -> _FakeAsyncClient:
                return self

            async def __aexit__(self, *args: object) -> None:
                pass

            async def get(
                self,
                url: str,
                timeout: object = None,
                headers: dict[str, str] | None = None,
            ) -> MagicMock:
                captured_request_timeouts.append(timeout)
                captured_headers.append(headers)
                resp = MagicMock()
                resp.status_code = 200
                resp.json.return_value = {"tools": []}
                return resp

        ctx = MagicMock()
        ctx.cfg.approval.tool_safety_tiers = {}
        ctx.cfg.mcp.mcp_servers = {"test_server": cfg}

        with patch("agent.services.mcp_status.httpx.AsyncClient", _FakeAsyncClient):
            status = McpStatusService(ctx=ctx)
            await status.probe_all()

        # The client is built with the effective timeout and the request uses the same value.
        assert "timeout" in captured_kwargs
        timeout_val = captured_kwargs["timeout"]
        assert isinstance(timeout_val, httpx.Timeout)
        assert timeout_val.read == 12.0
        assert captured_request_timeouts == [12.0]
        # The health probe authenticates with the server's configured token
        assert captured_headers == [{"Authorization": "Bearer test-token"}]


class _FakeAsyncClient:
    """Minimal async httpx.AsyncClient stand-in returning empty tools."""

    def __init__(self, **kwargs: object) -> None:
        pass

    async def __aenter__(self) -> _FakeAsyncClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        pass

    async def get(self, *args: object, **kwargs: object) -> MagicMock:
        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = {"tools": []}
        return resp


class TestProbeAllTierDerivation:
    """REQ-003: probe_all derives each server's tier from the RuntimeToolRegistry
    (the ADR-003 sole tool authority), not the removed cfg.tool_names field."""

    @pytest.mark.asyncio
    async def test_probe_all_falls_back_to_read_only_when_registry_absent(
        self,
    ) -> None:
        """A server absent from the runtime registry degrades to READ_ONLY when
        the registry itself is None (no static-catalog fallback remains)."""
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8000",
            startup_mode=StartupMode.PERSISTENT,
            auth_token="test-token",
        )
        ctx = MagicMock()
        ctx.cfg.mcp.mcp_servers = {"srv": cfg}
        ctx.services_required.runtime_tools = None

        with patch("agent.services.mcp_status.httpx.AsyncClient", _FakeAsyncClient):
            status = McpStatusService(ctx=ctx)
            results = await status.probe_all()

        assert results[0].tier == McpTier.READ_ONLY

    @pytest.mark.asyncio
    async def test_probe_all_uses_registry_tier_for_populated_server(
        self,
    ) -> None:
        """A server whose tools live in the runtime registry takes the highest
        risk tier among those tools (READ_ONLY when unclassified)."""
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8000",
            startup_mode=StartupMode.PERSISTENT,
            auth_token="test-token",
        )
        ctx = MagicMock()
        ctx.cfg.mcp.mcp_servers = {"srv": cfg}
        ctx.services_required.runtime_tools = MagicMock()
        ctx.services_required.runtime_tools.all_tools.return_value = [
            SimpleNamespace(
                name="write_file", server_key="srv", agent_safety_tier="WRITE_SAFE"
            ),
        ]

        with patch("agent.services.mcp_status.httpx.AsyncClient", _FakeAsyncClient):
            status = McpStatusService(ctx=ctx)
            results = await status.probe_all()

        assert results[0].tier == McpTier.WRITE_SAFE


class TestProbeAllEndpointRedaction:
    """REQ-005 (AC-1): the probe result stores the redacted endpoint, not the configured URL."""

    @pytest.mark.asyncio
    async def test_endpoint_has_no_userinfo_query_or_fragment(self) -> None:
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="https://admin:s3cr3tpw@db.example.com:8080/health?token=abc#frag",
            startup_mode=StartupMode.PERSISTENT,
            auth_token="test-token",
        )
        ctx = MagicMock()
        ctx.cfg.mcp.mcp_servers = {"srv": cfg}
        ctx.services_required.runtime_tools = None

        with patch("agent.services.mcp_status.httpx.AsyncClient", _FakeAsyncClient):
            status = McpStatusService(ctx=ctx)
            results = await status.probe_all()

        endpoint = results[0].endpoint
        assert endpoint == "https://db.example.com:8080/health"
        assert "s3cr3tpw" not in endpoint
        assert "token=abc" not in endpoint
        assert "#frag" not in endpoint
        # The configured URL is not mutated; only the value in the result is redacted.
        assert (
            cfg.url
            == "https://admin:s3cr3tpw@db.example.com:8080/health?token=abc#frag"
        )


class TestDisplayReadsCodesCountsAndPrivacy:
    """REQ-006, REQ-008, AC-5, AC-7: the row reports the route's code and numbers.

    Each case builds one display row through `probe_all()` with a fake client, so the
    assertion runs the display's own path: `health_reason` is the first code the route
    assigns for the parsed body (the display declares no required capability), counts
    reach the row as numbers through the body field, and no rendered field carries a
    path or a user name.
    """

    async def _display_row(
        self, body: dict[str, object], *, disabled: bool = False
    ) -> McpProbeResult:
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8000",
            startup_mode=StartupMode.NONE if disabled else StartupMode.PERSISTENT,
            auth_token="test-token",
        )
        ctx = MagicMock()
        ctx.cfg.mcp.mcp_servers = {"srv": cfg}
        ctx.services_required.runtime_tools = None

        class _FakeResponse:
            status_code = 200

            def json(self) -> dict[str, object]:
                return body

        class _FakeClient:
            def __init__(self, **kwargs: object) -> None:
                pass

            async def __aenter__(self) -> _FakeClient:
                return self

            async def __aexit__(self, *args: object) -> None:
                pass

            async def get(self, *args: object, **kwargs: object) -> _FakeResponse:
                return _FakeResponse()

        with patch("agent.services.mcp_status.httpx.AsyncClient", _FakeClient):
            status = McpStatusService(ctx=ctx)
            results = await status.probe_all()
        return results[0]

    @pytest.mark.parametrize(
        "state",
        [CAPABILITY_STATE_OK, CAPABILITY_STATE_DEGRADED, CAPABILITY_STATE_UNAVAILABLE],
    )
    async def test_displayed_reason_is_a_vocabulary_code_for_each_state(
        self, state: str
    ) -> None:
        """REQ-006, AC-5: the displayed reason is the route's code, never a composed string.

        The entry carries no code, so the code the route assigns for the state is the one
        the row shows: none for a proven prerequisite, `REASON_CAPABILITY_UNAVAILABLE` for
        an unproven one. A proven prerequisite shows no reason value, which is the row's
        shape for the empty code list.
        """
        body: dict[str, object] = {
            "health_schema_version": 1,
            "liveness": True,
            "ready": True,
            "capabilities": {"audit_writer_readiness": {"state": state}},
        }
        row = await self._display_row(body)
        derivation = readiness_from_report(parse_health_body(body))

        assert row.health_reason == (derivation.codes[0] if derivation.codes else "")
        if derivation.codes:
            assert row.health_reason == REASON_CAPABILITY_UNAVAILABLE
            assert row.health_reason in SECURITY_REASON_CODES

    async def test_counts_reach_the_row_as_numbers(self) -> None:
        """REQ-006, AC-5, AC-8: the row carries the derivation's counts as numbers.

        The body's counts are the per-prerequisite input, and `prerequisites_proven` is the
        derivation's own computed member, so this case asserts the input numbers reach the
        row unchanged and the proven count is the derivation's, read through the route.
        """
        body: dict[str, object] = {
            "health_schema_version": 1,
            "liveness": True,
            "ready": True,
            "capabilities": {"audit_writer_readiness": {"state": CAPABILITY_STATE_OK}},
            "counts": {"command_contract_coverage": 5},
        }
        row = await self._display_row(body)
        derivation = readiness_from_report(parse_health_body(body))

        counts_field = row.body["counts"]
        assert isinstance(counts_field, dict)
        assert all(isinstance(value, int) for value in counts_field.values())
        assert counts_field == {"command_contract_coverage": 5}
        assert derivation.counts == {
            "command_contract_coverage": 5,
            READINESS_COUNT_PROVEN: 1,
        }

    async def test_no_path_or_username_reaches_a_rendered_field(self) -> None:
        """REQ-006, AC-5: the control that keeps an operational value out of the row.

        Path-shaped and user-shaped values sit in the raw `reason` display field, the
        composition risk this case guards; the row must report the route's code instead of
        copying them. The raw `body` field is excluded from the scan because the row
        transports it unchanged; the scan covers the rendered string fields.
        """
        path_value = "/opt/llm/sqlite-vec/vec0.so"
        user_value = "sugimoto"
        body: dict[str, object] = {
            "health_schema_version": 1,
            "liveness": True,
            "ready": False,
            "status": "degraded",
            "reason": f"backend at {path_value} for user {user_value}",
            "capabilities": {
                "audit_writer_readiness": {"state": CAPABILITY_STATE_UNAVAILABLE}
            },
        }
        row = await self._display_row(body)

        assert row.health_reason == REASON_CAPABILITY_UNAVAILABLE
        assert row.health_reason in SECURITY_REASON_CODES
        rendered = [
            field.name for field in dataclasses.fields(row) if field.name != "body"
        ]
        for name in rendered:
            value = getattr(row, name)
            if isinstance(value, str):
                assert path_value not in value, name
                assert user_value not in value, name

    async def test_disabled_tool_row_is_not_llm_visible_by_default(self) -> None:
        """REQ-008, AC-7: the display half of the agreement with the gate.

        The row reports `static_visibility` False for a disabled config by default, which
        is the display side of the gate's default exclusion; the gate decision itself is
        pinned by plan row 26.
        """
        body: dict[str, object] = {
            "health_schema_version": 1,
            "liveness": True,
            "ready": True,
            "capabilities": {"audit_writer_readiness": {"state": CAPABILITY_STATE_OK}},
        }
        disabled_row = await self._display_row(body, disabled=True)
        enabled_row = await self._display_row(body, disabled=False)

        assert disabled_row.static_visibility is False
        assert enabled_row.static_visibility is True


class TestPendingRows:
    """REQ-008, AC-4: pending rows are a separate model, built from records only."""

    @staticmethod
    def _record(
        server_key: str,
        change: Literal["added", "changed", "removed"],
        field_paths: tuple[str, ...],
    ) -> PendingMcpRecord:
        return PendingMcpRecord(
            server_key=server_key, change=change, field_paths=field_paths
        )

    def test_one_record_becomes_one_row(self) -> None:
        rows = McpStatusService.pending_rows(
            (self._record("svc", "added", ("mcp_servers/svc",)),)
        )

        assert rows == [
            McpPendingRow(
                server_key="svc", change="added", field_paths=("mcp_servers/svc",)
            )
        ]

    def test_a_pending_row_is_not_a_probe_result(self) -> None:
        """The two row types are distinct, so a pending definition cannot be rendered live."""
        rows = McpStatusService.pending_rows(
            (self._record("svc", "changed", ("mcp_servers/svc.url",)),)
        )

        assert not isinstance(rows[0], McpProbeResult)

    def test_no_records_means_no_rows(self) -> None:
        assert McpStatusService.pending_rows(()) == []

    def test_the_row_names_field_paths_and_no_value(self) -> None:
        rows = McpStatusService.pending_rows(
            (self._record("svc", "changed", ("mcp_servers/svc.auth_token",)),)
        )

        assert rows[0].field_paths == ("mcp_servers/svc.auth_token",)
        assert "secret-value" not in repr(rows[0])

    def test_building_rows_reads_no_lifecycle_or_probe_state(self) -> None:
        """`pending_rows` is a static mapping: it reaches no ctx, probe, or registry."""
        ctx = MagicMock()
        service = McpStatusService(ctx=ctx)

        rows = service.pending_rows(
            (self._record("svc", "removed", ("mcp_servers/svc",)),)
        )

        assert rows[0].change == "removed"
        assert ctx.method_calls == []


class TestRowFieldHelpers:
    def test_unmanaged_server_has_no_process_fields(self) -> None:
        fields = _lifecycle_fields(None)

        assert dataclasses.astuple(fields) == (False, None, None, None, None, "")

    def test_managed_server_copies_the_snapshot(self) -> None:
        snapshot: Any = SimpleNamespace(
            pid=1, pgid=2, running=True, last_exit_code=0, termination_outcome=None
        )

        fields = _lifecycle_fields(snapshot)

        assert dataclasses.astuple(fields) == (True, 1, 2, True, 0, "")

    @pytest.mark.parametrize("body", [None, {}, "text"])
    def test_interpretation_is_ignored_without_a_dict_body(self, body: object) -> None:
        interp: Any = SimpleNamespace(
            self_reported_status="ok",
            dependency_summary=["d"],
            details_summary=["x"],
        )

        assert _interpretation_fields(interp, body) == ("", [], [])
        assert _interpretation_fields(None, {"a": 1}) == ("", [], [])
        assert _interpretation_fields(interp, {"a": 1}) == ("ok", ["d"], ["x"])
