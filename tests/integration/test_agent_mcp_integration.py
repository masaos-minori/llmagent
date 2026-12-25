"""Integration tests: Agent Loop <-> MCP Servers (TC-A01 through TC-A12).

Tests exercise ToolExecutor and HttpTransport at the integration boundary.
HTTP calls use respx for transport-level mocking.

Custom tool names (prefixed with _int_) are used so that ToolRouteResolver
config_map takes priority over the tool registry (which knows only the
production tool names in tool_constants.py).
"""

from __future__ import annotations

import asyncio
from typing import Any, cast

import httpx
import pytest
import respx
from shared.mcp_config import McpServerConfig, TransportType
from shared.mcp_health import McpServerHealthRegistry, McpServerHealthState
from shared.tool_executor import ToolExecutor
from shared.transport_dto import ToolExecutionContext

_TEST_URL = "http://127.0.0.1:19001"
_HTTP_KEY = "int_http"
_HTTP_TOOL = "_int_http_tool"


def _ctx(call_id: str = "018f7e2c-1c3d-7abc-8def-0123456789ab") -> ToolExecutionContext:
    """Call context: the HTTP transport refuses calls with no logical call id (AC-3)."""
    return ToolExecutionContext(
        call_id=call_id, tool=_HTTP_TOOL, args_hash="args-hash", operation="call_tool"
    )


def _make_http_executor(
    http: httpx.AsyncClient,
    health_registry: McpServerHealthRegistry | None = None,
) -> ToolExecutor:
    cfg = McpServerConfig(
        transport=TransportType.HTTP,
        url=_TEST_URL,
        startup_mode=cast("Any", None),
        auth_token="test-token",
    )
    executor = ToolExecutor(
        http=http,
        server_configs={_HTTP_KEY: cfg},
        health_registry=health_registry or McpServerHealthRegistry(),
    )
    setattr(executor._resolver, "resolve", lambda _: _HTTP_KEY)
    return executor


# ── TC-A01: HTTP tool call succeeds ──────────────────────────────────────────


@pytest.mark.asyncio
async def test_a01_http_tool_call_succeeds():
    with respx.mock(base_url=_TEST_URL) as mock:
        mock.post("/v1/call_tool").respond(
            200, json={"result": "ok", "is_error": False}
        )
        async with httpx.AsyncClient() as http:
            executor = _make_http_executor(http)
            result = await executor.execute(
                _HTTP_TOOL, {"path": "/tmp/x"}, context=_ctx()
            )

    assert not result.is_error
    assert result.output == "ok"
    assert result.server_key == _HTTP_KEY


# ── TC-A02: HTTP 504 gateway timeout → TransportError ───────────────────────


@pytest.mark.asyncio
async def test_a02_http_504_returns_transport_error(http_retry_delays):
    registry = McpServerHealthRegistry()
    with respx.mock(base_url=_TEST_URL, assert_all_called=False) as mock:
        mock.post("/v1/call_tool").respond(504)
        async with httpx.AsyncClient() as http:
            executor = _make_http_executor(http, registry)
            result = await executor.execute(_HTTP_TOOL, {}, context=_ctx())

    assert result.is_error
    assert result.error_type == "transport"
    assert registry.get_state(_HTTP_KEY) == McpServerHealthState.DEGRADED


# ── TC-A03: HTTP timeout → TransportError, no retry ─────────────────────────


@pytest.mark.asyncio
async def test_a03_http_timeout_returns_transport_error():
    with respx.mock(base_url=_TEST_URL, assert_all_called=False) as mock:
        mock.post("/v1/call_tool").mock(side_effect=httpx.TimeoutException("timed out"))
        async with httpx.AsyncClient() as http:
            executor = _make_http_executor(http)
            result = await executor.execute(_HTTP_TOOL, {}, context=_ctx())

    assert result.is_error
    assert result.error_type == "transport"


# ── TC-A04: HTTP 503 → retry → success ──────────────────────────────────────


@pytest.mark.asyncio
async def test_a04_http_503_retry_then_success(http_retry_delays):
    call_count = 0

    def _side_effect(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            return httpx.Response(503)
        return httpx.Response(200, json={"result": "recovered", "is_error": False})

    registry = McpServerHealthRegistry()
    with respx.mock(base_url=_TEST_URL, assert_all_called=False) as mock:
        mock.post("/v1/call_tool").mock(side_effect=_side_effect)
        async with httpx.AsyncClient() as http:
            executor = _make_http_executor(http, registry)
            result = await executor.execute(_HTTP_TOOL, {}, context=_ctx())

    assert not result.is_error
    assert result.output == "recovered"
    assert registry.get_state(_HTTP_KEY) == McpServerHealthState.HEALTHY
    assert http_retry_delays == [1, 2]  # backoff before the second and third attempt


# ── TC-A05: HTTP tool error (is_error=True) → health success ──


@pytest.mark.asyncio
async def test_a05_http_tool_error_keeps_server_healthy():
    registry = McpServerHealthRegistry()
    with respx.mock(base_url=_TEST_URL) as mock:
        mock.post("/v1/call_tool").respond(
            200, json={"result": "file not found", "is_error": True}
        )
        async with httpx.AsyncClient() as http:
            executor = _make_http_executor(http, registry)
            result = await executor.execute(_HTTP_TOOL, {}, context=_ctx())

    assert result.is_error
    assert result.error_type == "tool"
    assert registry.get_state(_HTTP_KEY) == McpServerHealthState.HEALTHY


# ── TC-A10: Health check fails → call rejected without transport call ─────────


@pytest.mark.asyncio
async def test_a10_health_check_unavailable_rejects_call():
    with respx.mock(base_url=_TEST_URL, assert_all_called=False) as mock:
        transport_route = mock.post("/v1/call_tool").respond(
            200, json={"result": "ok", "is_error": False}
        )
        async with httpx.AsyncClient() as http:
            health = McpServerHealthRegistry()
            executor = _make_http_executor(http, health_registry=health)
            for _ in range(3):
                health.record_failure(_HTTP_KEY)

            result = await executor.execute(_HTTP_TOOL, {}, context=_ctx())

    assert result.is_error
    assert not transport_route.called


# ── TC-A12: Concurrent HTTP calls — all 5 complete ───────────────────────────


@pytest.mark.asyncio
async def test_a12_concurrent_http_calls_all_complete():
    with respx.mock(base_url=_TEST_URL) as mock:
        mock.post("/v1/call_tool").respond(
            200, json={"result": "ok", "is_error": False}
        )
        async with httpx.AsyncClient() as http:
            executor = _make_http_executor(http)
            results = await asyncio.gather(
                *[
                    executor.execute(
                        _HTTP_TOOL, {"n": i}, context=_ctx(call_id=f"call-{i}")
                    )
                    for i in range(5)
                ]
            )

    assert len(results) == 5
    assert all(not r.is_error for r in results)


# ── TC-A13: HTTP 429 → retry → TransportError after 3 attempts ───────────────


@pytest.mark.asyncio
async def test_a13_http_429_retry_then_transport_error(http_retry_delays):
    call_count = 0

    def _side_effect(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(429)

    with respx.mock(base_url=_TEST_URL, assert_all_called=False) as mock:
        mock.post("/v1/call_tool").mock(side_effect=_side_effect)
        async with httpx.AsyncClient() as http:
            executor = _make_http_executor(http)
            result = await executor.execute(_HTTP_TOOL, {}, context=_ctx())

    assert result.is_error
    assert result.error_type == "transport"
    assert call_count == 3  # 3 attempts before TransportError
    assert http_retry_delays == [1, 2]  # no backoff after the last attempt


# ── TC-A14: HTTP 502 → retry → TransportError after 3 attempts ───────────────


@pytest.mark.asyncio
async def test_a14_http_502_retry_then_transport_error(http_retry_delays):
    call_count = 0

    def _side_effect(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(502)

    with respx.mock(base_url=_TEST_URL, assert_all_called=False) as mock:
        mock.post("/v1/call_tool").mock(side_effect=_side_effect)
        async with httpx.AsyncClient() as http:
            executor = _make_http_executor(http)
            result = await executor.execute(_HTTP_TOOL, {}, context=_ctx())

    assert result.is_error
    assert result.error_type == "transport"
    assert call_count == 3
    assert http_retry_delays == [1, 2]


# ── TC-A15: HTTP 400 → tool-level error result, no retry (healthcascade001) ──


@pytest.mark.asyncio
async def test_a15_http_400_non_retryable():
    registry = McpServerHealthRegistry()
    with respx.mock(base_url=_TEST_URL, assert_all_called=False) as mock:
        mock.post("/v1/call_tool").respond(400)
        async with httpx.AsyncClient() as http:
            executor = _make_http_executor(http, registry)
            result = await executor.execute(_HTTP_TOOL, {}, context=_ctx())

    assert result.is_error
    # 400 is tool-level (REQ-001): tool error result, not a transport failure.
    assert result.error_type == "tool"
    # 400 is not in the retryable set — no retry occurs
    assert registry.get_state(_HTTP_KEY) == McpServerHealthState.HEALTHY


# ── TC-A16: HTTP 500 → immediate TransportError (non-retryable) ──────────────


@pytest.mark.asyncio
async def test_a16_http_500_non_retryable():
    registry = McpServerHealthRegistry()
    with respx.mock(base_url=_TEST_URL, assert_all_called=False) as mock:
        mock.post("/v1/call_tool").respond(500)
        async with httpx.AsyncClient() as http:
            executor = _make_http_executor(http, registry)
            result = await executor.execute(_HTTP_TOOL, {}, context=_ctx())

    assert result.is_error
    assert result.error_type == "transport"
    # 500 is not in the retryable set — no retry occurs
    assert registry.get_state(_HTTP_KEY) == McpServerHealthState.DEGRADED


# ── TC-A17: HTTP 503 → retry → success on 2nd attempt ────────────────────────


@pytest.mark.asyncio
async def test_a17_http_503_retry_then_success(http_retry_delays):
    call_count = 0

    def _side_effect(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return httpx.Response(503)
        return httpx.Response(200, json={"result": "recovered", "is_error": False})

    with respx.mock(base_url=_TEST_URL, assert_all_called=False) as mock:
        mock.post("/v1/call_tool").mock(side_effect=_side_effect)
        async with httpx.AsyncClient() as http:
            executor = _make_http_executor(http)
            result = await executor.execute(_HTTP_TOOL, {}, context=_ctx())

    assert not result.is_error
    assert result.output == "recovered"
    assert call_count == 2  # retry succeeded on 2nd attempt
    assert http_retry_delays == [1]
