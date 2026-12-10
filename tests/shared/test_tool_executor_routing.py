"""tests/test_tool_executor_routing.py
Unit tests for ToolExecutor: resolver integration, lifecycle injection,
set_lifecycle(), transport-dispatch paths, and auth header injection.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from shared.http_transport import HttpTransport, TransportError
from shared.mcp_config import McpServerConfig, StartupMode, TransportType
from shared.mcp_health import (
    HEALTH_REASON_HALF_OPEN_TRIAL_IN_PROGRESS,
    HEALTH_REASON_SERVER_UNAVAILABLE,
    McpServerHealthRegistry,
    McpServerHealthState,
)
from shared.runtime_tool import build_runtime_tool
from shared.runtime_tool_registry import RuntimeToolRegistry
from shared.tool_executor import LifecycleProtocol, ToolExecutor
from shared.transport_dto import ToolCallResult, ToolExecutionContext


def _http_cfg(url: str = "http://127.0.0.1:8000") -> McpServerConfig:
    return McpServerConfig(
        transport=TransportType.HTTP,
        url=url,
        startup_mode=StartupMode.PERSISTENT,
        auth_token="test-token",
    )


def _ctx(
    name: str, call_id: str = "018f7e2c-1c3d-7abc-8def-0123456789ab"
) -> ToolExecutionContext:
    """Fixture context: the transport now refuses calls without a logical id."""
    return ToolExecutionContext(
        call_id=call_id, tool=name, args_hash="args-hash", operation="call_tool"
    )


def _runtime_registry_for(tool_to_server: dict[str, str]) -> RuntimeToolRegistry:
    """Build a RuntimeToolRegistry covering the given {tool_name: server_key} pairs."""
    tools = {
        name: build_runtime_tool(
            name=name,
            server_key=server_key,
            status="active",
            is_write=False,
            requires_serial=False,
            resource_scope_kind="",
            resource_scope_keys={},
            agent_safety_tier="READ_ONLY",
            policy_version="2.1",
            preview_capability="none",
            idempotency_required=False,
            reconciliation_policy="not_required",
            retry_policy="safe_read_retry",
            side_effect_class="read_only",
            enabled_for_llm=True,
            capabilities=(),
        )
        for name, server_key in tool_to_server.items()
    }
    return RuntimeToolRegistry(
        tools=tools, allowed_servers=frozenset(tool_to_server.values())
    )


# Tool routes this test file exercises via ex.execute()/ex._raw_execute(); wired into
# each executor's resolver via set_runtime_registry() to mirror the production flow
# where ToolExecutor.set_runtime_registry() is called after discovery completes.
_DEFAULT_TEST_TOOL_ROUTES = {
    "read_text_file": "file_read",
    "trigger_workflow": "cicd",
}


def _make_executor(
    configs: dict[str, McpServerConfig] | None = None,
    concurrency_limits: dict[str, int] | None = None,
    health_registry: McpServerHealthRegistry | None = None,
) -> ToolExecutor:
    resolved_configs = configs or {"file_read": _http_cfg()}
    http = MagicMock(spec=httpx.AsyncClient)
    ex = ToolExecutor(
        http,
        server_configs=resolved_configs,
        concurrency_limits=concurrency_limits,
        health_registry=health_registry
        if health_registry is not None
        else McpServerHealthRegistry(),
    )
    routes = {
        tool: server
        for tool, server in _DEFAULT_TEST_TOOL_ROUTES.items()
        if server in resolved_configs
    }
    if routes:
        ex.set_runtime_registry(_runtime_registry_for(routes))
    return ex


class TestResolverIntegration:
    def test_resolver_resolves_via_runtime_registry(self) -> None:
        ex = _make_executor({"file_read": _http_cfg()})
        assert ex._resolver.resolve("read_text_file") == "file_read"

    def test_resolver_raises_for_unknown_tool(self) -> None:
        ex = _make_executor()
        with pytest.raises(ValueError, match="Unknown tool"):
            ex._resolver.resolve("no_such_tool")

    def test_resolver_raises_for_empty_string(self) -> None:
        ex = _make_executor()
        with pytest.raises(ValueError, match="Unknown tool"):
            ex._resolver.resolve("")

    def test_resolver_raises_for_tool_call_id_format(self) -> None:
        ex = _make_executor()
        with pytest.raises(ValueError, match="Unknown tool"):
            ex._resolver.resolve("call_abc123")

    def test_resolver_raises_for_none_input(self) -> None:
        ex = _make_executor()
        with pytest.raises((AttributeError, TypeError, ValueError)):
            ex._resolver.resolve(None)

    def test_concurrency_limits_unknown_key_warns(self, caplog: Any) -> None:
        import logging

        with caplog.at_level(logging.WARNING, logger="shared.tool_executor"):
            _make_executor(
                configs={"file_read": _http_cfg()},
                concurrency_limits={"totally_unknown": 2},
            )
        assert "unknown server key" in caplog.text.lower()
        assert "for these server keys" in caplog.text.lower()

    def test_concurrency_limits_known_key_no_warning(self, caplog: Any) -> None:
        import logging

        with caplog.at_level(logging.WARNING, logger="shared.tool_executor"):
            _make_executor(
                configs={"file_read": _http_cfg()},
                concurrency_limits={"file_read": 2},
            )
        assert "unknown server key" not in caplog.text.lower()


class TestLifecycleProtocolIdentity:
    def test_lifecycle_protocol_is_canonical_reexport(self) -> None:
        from shared.tool_executor import LifecycleProtocol as ExecutorLP
        from shared.tool_lifecycle import LifecycleProtocol as CanonicalLP

        assert ExecutorLP is CanonicalLP


class TestSetLifecycle:
    def test_set_lifecycle_stores_instance(self) -> None:
        ex = _make_executor()
        assert ex._lifecycle is None

        mock_lc = MagicMock(spec=LifecycleProtocol)
        ex.set_lifecycle(mock_lc)
        assert ex._lifecycle is mock_lc

    def test_set_lifecycle_none_clears(self) -> None:
        ex = _make_executor()
        mock_lc = MagicMock(spec=LifecycleProtocol)
        ex.set_lifecycle(mock_lc)
        ex.set_lifecycle(None)
        assert ex._lifecycle is None


class TestRawExecuteWithLifecycle:
    @pytest.mark.asyncio
    async def test_ensure_ready_called_before_transport(self) -> None:
        http = MagicMock(spec=httpx.AsyncClient)
        configs = {"file_read": _http_cfg("http://127.0.0.1:8000")}
        ex = ToolExecutor(
            http, server_configs=configs, health_registry=McpServerHealthRegistry()
        )
        ex.set_runtime_registry(_runtime_registry_for({"read_text_file": "file_read"}))

        call_order: list[str] = []

        mock_lc = AsyncMock(spec=LifecycleProtocol)

        async def fake_ensure(key: str) -> None:
            call_order.append(f"ensure:{key}")

        mock_lc.ensure_ready = fake_ensure
        ex.set_lifecycle(mock_lc)

        # Patch the transport to record call order
        mock_transport = AsyncMock()

        def _record_and_ok(*a: object, **kw: object) -> ToolCallResult:
            call_order.append("call")
            return ToolCallResult(
                output="ok", is_error=False, request_id="", server_key=""
            )

        mock_transport.call = AsyncMock(side_effect=_record_and_ok)
        ex._transports["file_read"] = mock_transport

        await ex._raw_execute("read_text_file", {})
        assert call_order[0] == "ensure:file_read"
        assert call_order[1] == "call"

    @pytest.mark.asyncio
    async def test_no_lifecycle_skips_ensure_ready(self) -> None:
        http = MagicMock(spec=httpx.AsyncClient)
        configs = {"file_read": _http_cfg()}
        ex = ToolExecutor(
            http, server_configs=configs, health_registry=McpServerHealthRegistry()
        )
        ex.set_runtime_registry(_runtime_registry_for({"read_text_file": "file_read"}))
        assert ex._lifecycle is None

        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="result", is_error=False, request_id="", server_key=""
            )
        )
        ex._transports["file_read"] = mock_transport

        res = await ex._raw_execute("read_text_file", {})
        _result, is_err = res.output, res.is_error
        assert not is_err


class TestHttpTransportAuthHeader:
    @pytest.mark.asyncio
    async def test_auth_token_set_sends_bearer_header(self) -> None:
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8000",
            auth_token="my-token",
        )
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = b'{"result":"ok","is_error":false}'
        mock_resp.raise_for_status = MagicMock()
        mock_resp.headers = {}
        mock_http.post = AsyncMock(return_value=mock_resp)

        transport = HttpTransport(mock_http, "http://127.0.0.1:8000", "svc", cfg)
        await transport.call("my_tool", {}, _ctx("my_tool"))

        call_kwargs = mock_http.post.call_args.kwargs
        assert call_kwargs["headers"].get("Authorization") == "Bearer my-token"
        assert "X-Idempotency-Key" in call_kwargs["headers"]

    @pytest.mark.asyncio
    async def test_no_auth_token_sends_empty_headers(self) -> None:
        # A real McpServerConfig can no longer hold an empty auth_token
        # (mcpauth); a stand-in with just the attribute HttpTransport reads
        # exercises the same branch.
        cfg = MagicMock(auth_token="")
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = b'{"result":"ok","is_error":false}'
        mock_resp.raise_for_status = MagicMock()
        mock_resp.headers = {}
        mock_http.post = AsyncMock(return_value=mock_resp)

        transport = HttpTransport(mock_http, "http://127.0.0.1:8000", "svc", cfg)
        await transport.call("my_tool", {}, _ctx("my_tool"))

        call_kwargs = mock_http.post.call_args.kwargs
        assert call_kwargs["headers"].get("Authorization") is None
        assert "X-Idempotency-Key" in call_kwargs["headers"]

    @pytest.mark.asyncio
    async def test_no_cfg_raises_fail_loud(self) -> None:
        """Fail-loud: HttpTransport without cfg arg raises ValueError."""
        mock_http = AsyncMock(spec=httpx.AsyncClient)

        with pytest.raises(ValueError, match="HttpTransport requires a non-None"):
            HttpTransport(mock_http, "http://127.0.0.1:8000", "svc")

    @pytest.mark.asyncio
    async def test_x_request_id_captured_from_response_header(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = b'{"result":"ok","is_error":false}'
        mock_resp.raise_for_status = MagicMock()
        mock_resp.headers = {"x-request-id": "abc-123"}
        mock_http.post = AsyncMock(return_value=mock_resp)

        transport = HttpTransport(
            mock_http, "http://127.0.0.1:8000", "svc", cfg=MagicMock(auth_token="")
        )
        res = await transport.call("my_tool", {}, _ctx("my_tool"))
        x_req_id = res.request_id

        assert x_req_id == "abc-123"

    @pytest.mark.asyncio
    async def test_x_request_id_empty_when_header_absent(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = b'{"result":"ok","is_error":false}'
        mock_resp.raise_for_status = MagicMock()
        mock_resp.headers = {}
        mock_http.post = AsyncMock(return_value=mock_resp)

        transport = HttpTransport(
            mock_http, "http://127.0.0.1:8000", "svc", cfg=MagicMock(auth_token="")
        )
        res = await transport.call("my_tool", {}, _ctx("my_tool"))
        x_req_id = res.request_id

        assert x_req_id == ""


class TestHttpTransportErrors:
    @pytest.mark.asyncio
    async def test_http_status_error_raises_transport_error(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        req = httpx.Request("POST", "http://127.0.0.1:8000/v1/call_tool")
        resp_obj = httpx.Response(500, request=req)
        mock_http.post = AsyncMock(
            side_effect=httpx.HTTPStatusError(
                "server error", request=req, response=resp_obj
            )
        )
        transport = HttpTransport(
            mock_http, "http://127.0.0.1:8000", "svc", cfg=MagicMock(auth_token="")
        )
        with pytest.raises(TransportError) as exc_info:
            await transport.call("my_tool", {}, _ctx("my_tool"))
        assert "[HTTPStatusError]" in str(exc_info.value)
        assert "status=500" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_request_error_raises_transport_error(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        req = httpx.Request("POST", "http://127.0.0.1:8000/v1/call_tool")
        mock_http.post = AsyncMock(
            side_effect=httpx.ConnectError("refused", request=req)
        )
        transport = HttpTransport(
            mock_http, "http://127.0.0.1:8000", "svc", cfg=MagicMock(auth_token="")
        )
        with pytest.raises(TransportError):
            await transport.call("my_tool", {}, _ctx("my_tool"))

    @pytest.mark.asyncio
    async def test_invalid_response_raises_transport_error(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        req = httpx.Request("POST", "http://127.0.0.1:8000/v1/call_tool")
        resp_obj = httpx.Response(200, request=req, content=b"not-json")
        mock_http.post = AsyncMock(return_value=resp_obj)
        transport = HttpTransport(
            mock_http, "http://127.0.0.1:8000", "svc", cfg=MagicMock(auth_token="")
        )
        with pytest.raises(TransportError):
            await transport.call("my_tool", {}, _ctx("my_tool"))


class TestHttpTransportIdempotencyRetry:
    @pytest.mark.asyncio
    async def test_retry_reuses_single_idempotency_key(self) -> None:
        """REQ-005/AC-1 (rewritten for mcpdl001 row 16): the reused
        X-Idempotency-Key is the context's logical call id, not a derived key."""
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8000",
            auth_token="my-token",
        )
        mock_http = AsyncMock(spec=httpx.AsyncClient)

        def _resp(status: int) -> MagicMock:
            m = MagicMock()
            m.status_code = status
            m.content = b'{"result":"ok","is_error":false}'
            m.raise_for_status = MagicMock()
            m.headers = {}
            return m

        # 503 (retryable) then 200 (success)
        mock_http.post = AsyncMock(side_effect=[_resp(503), _resp(200)])

        transport = HttpTransport(mock_http, "http://127.0.0.1:8000", "svc", cfg)
        call_id = "018f0000-0000-7000-8000-0000000000aa"
        with patch("shared.http_transport.asyncio.sleep"):
            await transport.call("my_tool", {}, _ctx("my_tool", call_id))

        keys = [
            c.kwargs["headers"]["X-Idempotency-Key"]
            for c in mock_http.post.call_args_list
        ]
        assert len(keys) == 2
        assert keys == [call_id, call_id]  # the logical id is reused unchanged

    @pytest.mark.asyncio
    async def test_write_and_read_retry_call_counts(self) -> None:
        """REQ-006: write tool retries when a key is present; read retry unchanged.

        The transport always generates a per-call key, so a state-mutating write
        with a present key retries exactly like a read tool: post is called
        _RETRY_MAX times before the exhaustion TransportError is raised.
        """
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8000",
            auth_token="",
        )
        req = httpx.Request("POST", "http://127.0.0.1:8000/v1/call_tool")

        def _always_fail(*args: Any, **kwargs: Any) -> None:
            raise httpx.ConnectError("refused", request=req)

        async def _count_post_calls(name: str) -> int:
            calls: list[int] = []

            def _record(*args: Any, **kwargs: Any) -> None:
                calls.append(1)
                _always_fail(*args, **kwargs)

            mock_http = AsyncMock(spec=httpx.AsyncClient)
            mock_http.post = AsyncMock(side_effect=_record)
            transport = HttpTransport(mock_http, "http://127.0.0.1:8000", "svc", cfg)
            with patch("shared.http_transport.asyncio.sleep"):
                with pytest.raises(TransportError):
                    await transport.call(name, {}, _ctx(name))
            return len(calls)

        write_calls = await _count_post_calls("git_commit")
        read_calls = await _count_post_calls("my_tool")

        assert write_calls == HttpTransport._RETRY_MAX
        assert read_calls == HttpTransport._RETRY_MAX


class TestSetSessionId:
    @pytest.mark.asyncio
    async def test_session_id_injected_into_http_transport_header(self) -> None:
        """set_session_id() propagates X-Session-Id to all HttpTransport instances."""
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8000",
            startup_mode=StartupMode.PERSISTENT,
            auth_token="test-token",
        )
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = b'{"result":"ok","is_error":false}'
        mock_resp.raise_for_status = MagicMock()
        mock_resp.headers = {}
        mock_http.post = AsyncMock(return_value=mock_resp)

        ex = ToolExecutor(
            mock_http,
            server_configs={"srv": cfg},
            health_registry=McpServerHealthRegistry(),
        )
        ex.set_session_id("sess-abc")

        # Trigger a call so headers are captured
        transport = ex._transports["srv"]
        assert isinstance(transport, HttpTransport)
        await transport.call("some_tool", {}, _ctx("some_tool"))

        call_kwargs = mock_http.post.call_args.kwargs
        assert call_kwargs["headers"].get("X-Session-Id") == "sess-abc"

    def test_set_session_id_empty_string_does_not_inject_header(self) -> None:
        """Empty session_id must not add X-Session-Id header."""
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8000",
            startup_mode=StartupMode.PERSISTENT,
            auth_token="test-token",
        )
        mock_http = MagicMock(spec=httpx.AsyncClient)
        ex = ToolExecutor(
            mock_http,
            server_configs={"srv": cfg},
            health_registry=McpServerHealthRegistry(),
        )
        ex.set_session_id("")

        transport = ex._transports["srv"]
        assert isinstance(transport, HttpTransport)
        assert transport._session_id == ""


# ── apply_config ──────────────────────────────────────────────────────────────


class TestMcpServerHealthRegistry:
    def test_initial_state_is_healthy(self) -> None:
        r = McpServerHealthRegistry(failure_threshold=3)
        assert r.get_state("srv") == McpServerHealthState.HEALTHY

    def test_first_failure_is_degraded(self) -> None:
        r = McpServerHealthRegistry(failure_threshold=3)
        state = r.record_failure("srv")
        assert state == McpServerHealthState.DEGRADED
        assert r.get_state("srv") == McpServerHealthState.DEGRADED

    def test_failure_at_threshold_is_unavailable(self) -> None:
        r = McpServerHealthRegistry(failure_threshold=3)
        r.record_failure("srv")
        r.record_failure("srv")
        state = r.record_failure("srv")
        assert state == McpServerHealthState.UNAVAILABLE
        assert r.is_unavailable("srv")

    def test_success_resets_to_healthy(self) -> None:
        r = McpServerHealthRegistry(failure_threshold=3)
        r.record_failure("srv")
        r.record_failure("srv")
        r.record_failure("srv")
        r.record_success("srv")
        assert r.get_state("srv") == McpServerHealthState.HEALTHY
        assert not r.is_unavailable("srv")

    def test_success_resets_failure_count(self) -> None:
        r = McpServerHealthRegistry(failure_threshold=2)
        r.record_failure("srv")
        r.record_success("srv")
        # One more failure should be degraded, not unavailable
        r.record_failure("srv")
        assert r.get_state("srv") == McpServerHealthState.DEGRADED

    def test_is_unavailable_false_for_healthy(self) -> None:
        r = McpServerHealthRegistry()
        assert not r.is_unavailable("unknown_server")

    def test_health_registry_transitions_from_validation_plan(self) -> None:
        """Matches the validation plan test spec exactly."""
        r = McpServerHealthRegistry(failure_threshold=3)
        assert r.get_state("srv") == McpServerHealthState.HEALTHY
        r.record_failure("srv")
        assert r.get_state("srv") == McpServerHealthState.DEGRADED
        r.record_failure("srv")
        r.record_failure("srv")
        assert r.get_state("srv") == McpServerHealthState.UNAVAILABLE
        r.record_success("srv")
        assert r.get_state("srv") == McpServerHealthState.HEALTHY

    def test_half_open_cooldown_expiry_allows_trial_probe(self) -> None:
        """After cooldown elapses, is_unavailable returns False and state becomes HALF_OPEN."""
        import time as _time

        r = McpServerHealthRegistry(failure_threshold=3, half_open_cooldown_sec=0.01)
        r.record_failure("srv")
        r.record_failure("srv")
        r.record_failure("srv")
        assert r.get_state("srv") == McpServerHealthState.UNAVAILABLE
        assert r.is_unavailable("srv")
        _time.sleep(0.02)
        assert not r.is_unavailable("srv")
        assert r.get_state("srv") == McpServerHealthState.HALF_OPEN

    def test_half_open_probe_failure_resets_to_unavailable(self) -> None:
        """HALF_OPEN probe failure resets to UNAVAILABLE with fresh cooldown."""
        import time as _time

        r = McpServerHealthRegistry(failure_threshold=3, half_open_cooldown_sec=0.01)
        r.record_failure("srv")
        r.record_failure("srv")
        r.record_failure("srv")
        assert r.get_state("srv") == McpServerHealthState.UNAVAILABLE
        _time.sleep(0.02)
        assert not r.is_unavailable("srv")
        assert r.get_state("srv") == McpServerHealthState.HALF_OPEN
        state = r.record_failure("srv")
        assert state == McpServerHealthState.UNAVAILABLE
        assert r.get_state("srv") == McpServerHealthState.UNAVAILABLE
        assert r.is_unavailable("srv")

    def test_half_open_probe_success_restores_healthy(self) -> None:
        """HALF_OPEN probe success reverts to HEALTHY."""
        import time as _time

        r = McpServerHealthRegistry(failure_threshold=3, half_open_cooldown_sec=0.01)
        r.record_failure("srv")
        r.record_failure("srv")
        r.record_failure("srv")
        assert r.get_state("srv") == McpServerHealthState.UNAVAILABLE
        _time.sleep(0.02)
        assert not r.is_unavailable("srv")
        assert r.get_state("srv") == McpServerHealthState.HALF_OPEN
        r.record_success("srv")
        assert r.get_state("srv") == McpServerHealthState.HEALTHY
        assert not r.is_unavailable("srv")

    def test_half_open_cooldown_not_expired_still_unavailable(self) -> None:
        """Before cooldown elapses, is_unavailable still returns True."""
        r = McpServerHealthRegistry(failure_threshold=3, half_open_cooldown_sec=10.0)
        r.record_failure("srv")
        r.record_failure("srv")
        r.record_failure("srv")
        assert r.get_state("srv") == McpServerHealthState.UNAVAILABLE
        assert r.is_unavailable("srv")


# ── ToolExecutor startup_mode gate ──────────────────────────────────────────────


class TestToolExecutorStartupModeGate:
    @pytest.mark.asyncio
    async def test_none_mode_server_returns_error_without_transport_call(self) -> None:
        """startup_mode=none short-circuits _raw_execute before health check or transport."""
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8012",
            startup_mode=StartupMode.NONE,
            auth_token="test-token",
        )
        ex = _make_executor(configs={"cicd": cfg})

        with patch.object(ex, "_transports", {}):
            res = await ex._raw_execute("trigger_workflow", {})

        assert res.is_error
        assert "startup_mode=none" in res.output
        assert "cicd" in res.output

    @pytest.mark.asyncio
    async def test_subprocess_mode_server_proceeds_past_gate(self) -> None:
        """startup_mode=subprocess is not blocked by the startup_mode gate."""
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8000",
            startup_mode=StartupMode.SUBPROCESS,
            cmd=["true"],
            auth_token="test-token",
        )
        ex = _make_executor(configs={"file_read": cfg})
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="ok", is_error=False, request_id="req-1", server_key=""
            )
        )
        ex._transports = {"file_read": mock_transport}

        res = await ex._raw_execute("read_text_file", {})

        mock_transport.call.assert_called_once()
        assert not res.is_error

    @pytest.mark.asyncio
    async def test_unknown_server_key_does_not_raise(self) -> None:
        """invoke() returns no-transport error for unknown server key without raising."""
        ex = _make_executor(configs={"file_read": _http_cfg()})
        res = await ex.invoke("nonexistent", "some_tool", {})
        assert res.is_error
        assert "no transport configured" in res.output.lower()


# ── ToolExecutor health gate ──────────────────────────────────────────────────


class TestToolExecutorHealthGate:
    @pytest.mark.asyncio
    async def test_unavailable_server_returns_error_without_transport_call(
        self,
    ) -> None:
        """Unavailable server short-circuits _raw_execute without transport call."""
        registry = McpServerHealthRegistry(failure_threshold=1)
        registry.record_failure("file_read")

        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )

        with patch.object(ex, "_transports", {}):
            res = await ex._raw_execute("read_text_file", {})
        result, is_error = res.output, res.is_error

        assert is_error
        assert "unavailable" in result.lower()

    @pytest.mark.asyncio
    async def test_healthy_server_proceeds_to_transport(self) -> None:
        """Healthy server is not blocked by health gate."""
        registry = McpServerHealthRegistry(failure_threshold=3)
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )

        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="ok", is_error=False, request_id="req-1", server_key=""
            )
        )
        ex._transports = {"file_read": mock_transport}

        res = await ex._raw_execute("read_text_file", {})
        _result, is_error = res.output, res.is_error
        mock_transport.call.assert_called_once()
        assert not is_error

    def test_executor_requires_health_registry(self) -> None:
        http = MagicMock(spec=httpx.AsyncClient)
        with pytest.raises(TypeError):
            ToolExecutor(http, server_configs={})

    def test_set_runtime_registry_rejects_none(self) -> None:
        ex = _make_executor()
        with pytest.raises(TypeError):
            ex.set_runtime_registry(None)

    @pytest.mark.asyncio
    async def test_transport_success_calls_record_success(self) -> None:
        registry = McpServerHealthRegistry(failure_threshold=3)
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="ok", is_error=False, request_id="", server_key="file_read"
            )
        )
        ex._transports["file_read"] = mock_transport
        res = await ex._raw_execute("read_text_file", {})
        assert not res.is_error
        assert registry.get_state("file_read") == McpServerHealthState.HEALTHY

    @pytest.mark.asyncio
    async def test_transport_failure_calls_record_failure(self) -> None:
        registry = McpServerHealthRegistry(failure_threshold=3)
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            side_effect=TransportError("connection refused")
        )
        ex._transports["file_read"] = mock_transport
        res = await ex._raw_execute("read_text_file", {})
        assert res.is_error
        assert "connection refused" in res.output
        assert registry.get_state("file_read") == McpServerHealthState.DEGRADED

    @pytest.mark.asyncio
    async def test_repeated_failures_reach_unavailable(self) -> None:
        registry = McpServerHealthRegistry(failure_threshold=3)
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(side_effect=TransportError("fail"))
        ex._transports["file_read"] = mock_transport
        for _ in range(3):
            await ex._raw_execute("read_text_file", {})
        assert registry.is_unavailable("file_read")

    @pytest.mark.asyncio
    async def test_unavailable_server_blocks_dispatch(self) -> None:
        registry = McpServerHealthRegistry(failure_threshold=1)
        registry.record_failure("file_read")
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="ok", is_error=False, request_id="", server_key=""
            )
        )
        ex._transports["file_read"] = mock_transport
        res = await ex._raw_execute("read_text_file", {})
        assert res.is_error
        assert "unavailable" in res.output.lower()
        mock_transport.call.assert_not_called()

    @pytest.mark.asyncio
    async def test_tool_error_does_not_affect_health(self) -> None:
        """Tool-level error (is_error=true from server) should NOT increment failure counter."""
        registry = McpServerHealthRegistry(failure_threshold=3)
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="tool error",
                is_error=True,
                request_id="",
                server_key="file_read",
            )
        )
        ex._transports["file_read"] = mock_transport
        res = await ex._raw_execute("read_text_file", {})
        assert res.is_error
        assert registry.get_state("file_read") == McpServerHealthState.HEALTHY

    @pytest.mark.asyncio
    async def test_half_open_allows_trial_dispatch(self) -> None:
        """HALF_OPEN server allows trial dispatch; success restores HEALTHY."""
        import time as _time

        registry = McpServerHealthRegistry(
            failure_threshold=1, half_open_cooldown_sec=0.01
        )
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="ok", is_error=False, request_id="", server_key=""
            )
        )
        ex._transports["file_read"] = mock_transport
        registry.record_failure("file_read")
        assert registry.is_unavailable("file_read")
        _time.sleep(0.02)
        # Transitioning to HALF_OPEN now atomically acquires the single-trial
        # slot (acquire-at-transition). Free it here so the following
        # _raw_execute() call — not this setup probe — becomes the trial owner,
        # mirroring production where is_unavailable() is called inside
        # _check_health() rather than as a separate setup step.
        registry.is_unavailable("file_read")
        registry.release_trial("file_read")
        assert registry.get_state("file_read") == McpServerHealthState.HALF_OPEN
        res = await ex._raw_execute("read_text_file", {})
        assert not res.is_error
        assert res.output == "ok"
        mock_transport.call.assert_called_once()
        assert registry.get_state("file_read") == McpServerHealthState.HEALTHY


class TestToolExecutorHealthTransitions:
    """End-to-end health-state transitions through ToolExecutor for specific error classes."""

    @pytest.mark.asyncio
    async def test_http_4xx_triggers_record_failure(self) -> None:
        """HTTP 4xx transport error triggers record_failure() at ToolExecutor level."""
        registry = McpServerHealthRegistry(failure_threshold=3)
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            side_effect=TransportError("HTTPStatusError: 401 Unauthorized")
        )
        ex._transports["file_read"] = mock_transport
        res = await ex._raw_execute("read_text_file", {})

        assert res.is_error
        assert registry.get_state("file_read") == McpServerHealthState.DEGRADED
        assert "401" in res.output

    @pytest.mark.asyncio
    async def test_http_5xx_triggers_record_failure(self) -> None:
        """HTTP 5xx transport error triggers record_failure() at ToolExecutor level."""
        registry = McpServerHealthRegistry(failure_threshold=3)
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            side_effect=TransportError("HTTPStatusError: 500 Internal Server Error")
        )
        ex._transports["file_read"] = mock_transport
        res = await ex._raw_execute("read_text_file", {})

        assert res.is_error
        assert registry.get_state("file_read") == McpServerHealthState.DEGRADED
        assert "500" in res.output

    @pytest.mark.asyncio
    async def test_timeout_triggers_record_failure(self) -> None:
        """Timeout transport error triggers record_failure() at ToolExecutor level."""
        registry = McpServerHealthRegistry(failure_threshold=3)
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            side_effect=TransportError("timeout: request exceeded time limit")
        )
        ex._transports["file_read"] = mock_transport
        res = await ex._raw_execute("read_text_file", {})

        assert res.is_error
        assert registry.get_state("file_read") == McpServerHealthState.DEGRADED
        assert "timeout" in res.output.lower()

    @pytest.mark.asyncio
    async def test_connection_refused_triggers_record_failure(self) -> None:
        """Connection refused transport error triggers record_failure() at ToolExecutor level."""
        registry = McpServerHealthRegistry(failure_threshold=3)
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            side_effect=TransportError("ConnectError: connection refused")
        )
        ex._transports["file_read"] = mock_transport
        res = await ex._raw_execute("read_text_file", {})

        assert res.is_error
        assert registry.get_state("file_read") == McpServerHealthState.DEGRADED
        assert "refused" in res.output.lower()

    @pytest.mark.asyncio
    async def test_malformed_response_triggers_record_failure(self) -> None:
        """Malformed response transport error triggers record_failure() at ToolExecutor level."""
        registry = McpServerHealthRegistry(failure_threshold=3)
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            side_effect=TransportError("malformed response: expected dict, got str")
        )
        ex._transports["file_read"] = mock_transport
        res = await ex._raw_execute("read_text_file", {})

        assert res.is_error
        assert registry.get_state("file_read") == McpServerHealthState.DEGRADED

    @pytest.mark.asyncio
    async def test_tool_error_does_not_trigger_record_failure(self) -> None:
        """Tool-level error (HTTP 200 with is_error=True) calls record_success(), not record_failure()."""
        registry = McpServerHealthRegistry(failure_threshold=3)
        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="tool error",
                is_error=True,
                request_id="req-1",
                server_key="file_read",
            )
        )
        ex._transports["file_read"] = mock_transport
        res = await ex._raw_execute("read_text_file", {})

        assert res.is_error
        # Tool-level error should NOT increment failure count — record_success() is called
        assert registry.get_state("file_read") == McpServerHealthState.HEALTHY


class TestExecuteRoutingResults:
    """execute() converts every ToolRoutingError kind to a normalized routing result."""

    @staticmethod
    def _postured_registry() -> RuntimeToolRegistry:
        tool = build_runtime_tool(
            name="postured_tool",
            server_key="postured_srv",
            status="active",
            is_write=False,
            requires_serial=False,
            resource_scope_kind="",
            resource_scope_keys={},
            agent_safety_tier="READ_ONLY",
            policy_version="2.1",
            preview_capability="none",
            idempotency_required=False,
            reconciliation_policy="not_required",
            retry_policy="safe_read_retry",
            side_effect_class="read_only",
            enabled_for_llm=True,
            capabilities=(),
        )
        return RuntimeToolRegistry(
            tools={"postured_tool": tool},
            allowed_servers=frozenset({"other_srv"}),
        )

    @staticmethod
    def _unavailable_registry() -> RuntimeToolRegistry:
        tool = build_runtime_tool(
            name="unavailable_tool",
            server_key="unavailable_srv",
            status="active",
            is_write=False,
            requires_serial=False,
            resource_scope_kind="",
            resource_scope_keys={},
            agent_safety_tier="READ_ONLY",
            policy_version="2.1",
            preview_capability="none",
            idempotency_required=False,
            reconciliation_policy="not_required",
            retry_policy="safe_read_retry",
            side_effect_class="read_only",
            enabled_for_llm=True,
            capabilities=(),
        )
        return RuntimeToolRegistry(
            tools={"unavailable_tool": tool},
            unavailable_servers=frozenset({"unavailable_srv"}),
            allowed_servers=frozenset({"unavailable_srv"}),
        )

    @pytest.mark.asyncio
    async def test_execute_returns_routing_not_ready_result_before_wiring(self) -> None:
        http = MagicMock(spec=httpx.AsyncClient)
        ex = ToolExecutor(
            http,
            server_configs={},
            health_registry=McpServerHealthRegistry(),
        )
        result = await ex.execute("read_text_file", {})
        assert result.is_error is True
        assert result.error_type == "routing"
        assert "routing:not_ready:" in result.output

    @pytest.mark.asyncio
    async def test_execute_returns_routing_unknown_tool_result(self) -> None:
        ex = _make_executor()
        result = await ex.execute("totally_unknown_tool", {})
        assert result.is_error is True
        assert result.error_type == "routing"
        assert "routing:unknown_tool:" in result.output

    @pytest.mark.asyncio
    async def test_execute_returns_routing_posture_excluded_result(self) -> None:
        ex = _make_executor()
        ex.set_runtime_registry(self._postured_registry())
        result = await ex.execute("postured_tool", {})
        assert result.is_error is True
        assert result.error_type == "routing"
        assert "routing:posture_excluded:" in result.output

    @pytest.mark.asyncio
    async def test_execute_returns_routing_server_unavailable_result(self) -> None:
        ex = _make_executor()
        ex.set_runtime_registry(self._unavailable_registry())
        result = await ex.execute("unavailable_tool", {})
        assert result.is_error is True
        assert result.error_type == "routing"
        assert "routing:server_unavailable:" in result.output


class TestNoContextRefusalAtRoutingLayer:
    """AC-3 via ToolExecutor: a call whose context lacks the logical id is
    refused at the transport gate (row 16) and never hits the wire."""

    @pytest.mark.asyncio
    async def test_execute_without_context_is_refused(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        ex = ToolExecutor(
            mock_http,
            server_configs={"file_read": _http_cfg()},
            health_registry=McpServerHealthRegistry(),
        )
        ex.set_runtime_registry(_runtime_registry_for({"read_text_file": "file_read"}))
        res = await ex.execute("read_text_file", {"path": "/x"})
        assert res.is_error is True
        assert res.error_type == "routing"
        assert res.dispatch_stage == ""
        assert "no logical call id" in res.output
        assert mock_http.post.await_count == 0

    @pytest.mark.asyncio
    async def test_execute_with_context_forwards_it_to_the_transport(self) -> None:
        """Row 14 companion: execute() forwards the context unchanged down the chain."""
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.content = b'{"result":"ok","is_error":false}'
        mock_resp.raise_for_status = MagicMock()
        mock_resp.headers = {}
        mock_http.post = AsyncMock(return_value=mock_resp)
        ex = ToolExecutor(
            mock_http,
            server_configs={"file_read": _http_cfg()},
            health_registry=McpServerHealthRegistry(),
        )
        ex.set_runtime_registry(_runtime_registry_for({"read_text_file": "file_read"}))
        ctx = _ctx("read_text_file", "018f0000-0000-7000-8000-0000000000bb")
        res = await ex.execute("read_text_file", {"path": "/x"}, ctx)
        assert res.is_error is False
        assert res.context is ctx
        assert res.dispatch_stage == "response"
        assert (
            mock_http.post.call_args.kwargs["headers"]["X-Idempotency-Key"]
            == ctx.call_id
        )


class TestCircuitOpenKeepsLlmVisibility:
    """ADR-003 INV-07: a Circuit-Open server keeps its tools in
    `llm_tool_definitions()` with `enabled_for_llm` intact.

    Health state gates dispatch only; it never writes `enabled_for_llm`. The
    assertion is made on the registry (the authority for LLM visibility), not on
    the executor, so any health-driven path that writes the flag is caught.
    """

    def test_health_state_does_not_change_llm_tool_definitions(self) -> None:
        # half_open_cooldown_sec=0.0 opens the HALF_OPEN window without sleeping.
        registry = McpServerHealthRegistry(
            failure_threshold=1, half_open_cooldown_sec=0.0
        )
        runtime = _runtime_registry_for({"read_text_file": "file_read"})
        definitions_before = runtime.llm_tool_definitions()
        flags_before = {tool.name: tool.enabled_for_llm for tool in runtime.all_tools()}

        assert registry.record_failure("file_read") == McpServerHealthState.UNAVAILABLE
        assert runtime.llm_tool_definitions() == definitions_before
        assert {
            tool.name: tool.enabled_for_llm for tool in runtime.all_tools()
        } == flags_before

        # The cooldown has already elapsed, so the next availability check opens
        # the single-trial HALF_OPEN window; visibility is still unchanged.
        assert registry.is_unavailable("file_read") is False
        assert registry.get_state("file_read") == McpServerHealthState.HALF_OPEN
        assert runtime.llm_tool_definitions() == definitions_before
        assert runtime.get("read_text_file").enabled_for_llm is True

    @pytest.mark.asyncio
    async def test_open_circuit_refuses_before_any_transport_call(self) -> None:
        """The tool stays visible to the LLM while the refusal comes from the
        health gate, ahead of any dispatch."""
        registry = McpServerHealthRegistry(failure_threshold=1)
        runtime = _runtime_registry_for({"read_text_file": "file_read"})
        assert [d["name"] for d in runtime.llm_tool_definitions()] == ["read_text_file"]

        ex = _make_executor(
            configs={"file_read": _http_cfg()}, health_registry=registry
        )
        registry.record_failure("file_read")

        mock_transport = AsyncMock()
        with patch.object(ex, "_transports", {"file_read": mock_transport}):
            res = await ex._raw_execute("read_text_file", {})

        mock_transport.call.assert_not_called()
        assert res.is_error
        assert "unavailable" in res.output.lower()
        assert res.availability_hint is not None
        assert res.availability_hint.reason == HEALTH_REASON_SERVER_UNAVAILABLE
        assert res.availability_hint.circuit_state == McpServerHealthState.UNAVAILABLE
        # Routing still resolves the tool while the circuit is open.
        assert ex._resolver.resolve("read_text_file") == "file_read"
        assert [d["name"] for d in runtime.llm_tool_definitions()] == ["read_text_file"]


class TestErrorClassTaxonomy:
    """One test per failure class: error_type, dispatch_stage, health record, hint."""

    @pytest.mark.asyncio
    async def test_routing_failure_shape(self) -> None:
        """Unknown tool: routing class, empty stage, no health record, no hint."""
        registry = McpServerHealthRegistry()
        ex = _make_executor(health_registry=registry)
        result = await ex.execute("totally_unknown_tool", {})
        assert result.error_type == "routing"
        assert result.dispatch_stage == ""
        assert registry.get_state("file_read") == McpServerHealthState.HEALTHY
        assert result.availability_hint is None

    @pytest.mark.asyncio
    async def test_health_gate_rejection_shape(self) -> None:
        """UNAVAILABLE server: tool class, unavailable hint, no failure recorded."""
        registry = McpServerHealthRegistry(failure_threshold=1)
        ex = _make_executor(health_registry=registry)
        registry.record_failure("file_read")  # -> UNAVAILABLE
        mock_transport = AsyncMock()
        with patch.object(ex, "_transports", {"file_read": mock_transport}):
            result = await ex.execute("read_text_file", {})
        mock_transport.call.assert_not_called()
        assert result.error_type == "tool"
        assert result.dispatch_stage == ""
        assert result.availability_hint is not None
        assert result.availability_hint.reason == HEALTH_REASON_SERVER_UNAVAILABLE
        assert (
            result.availability_hint.circuit_state == McpServerHealthState.UNAVAILABLE
        )
        assert registry.get_state("file_read") == McpServerHealthState.UNAVAILABLE
        assert "file_read" not in ex.stat_transport_errors
        assert "file_read" not in ex.stat_tool_errors

    @pytest.mark.asyncio
    async def test_half_open_busy_rejection_shape(self) -> None:
        """Trial already in flight: tool class, half-open-busy hint, circuit HALF_OPEN."""
        registry = McpServerHealthRegistry(
            failure_threshold=1, half_open_cooldown_sec=0.0
        )
        registry.record_failure("file_read")  # -> UNAVAILABLE
        assert (
            registry.is_unavailable("file_read") is False
        )  # cooldown elapsed -> HALF_OPEN
        registry.release_trial("file_read")  # free the transition-claimed slot
        assert registry.acquire_trial("file_read") is True  # claim it for another call
        ex = _make_executor(health_registry=registry)
        mock_transport = AsyncMock()
        with patch.object(ex, "_transports", {"file_read": mock_transport}):
            result = await ex.execute("read_text_file", {})
        mock_transport.call.assert_not_called()
        assert result.error_type == "tool"
        assert result.dispatch_stage == ""
        assert result.availability_hint is not None
        assert (
            result.availability_hint.reason == HEALTH_REASON_HALF_OPEN_TRIAL_IN_PROGRESS
        )
        assert result.availability_hint.circuit_state == McpServerHealthState.HALF_OPEN

    @pytest.mark.asyncio
    async def test_disabled_server_rejection_shape(self) -> None:
        """startup_mode=none: tool class, no health record, no hint."""
        registry = McpServerHealthRegistry()
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8012",
            startup_mode=StartupMode.NONE,
            auth_token="test-token",
        )
        ex = _make_executor(configs={"cicd": cfg}, health_registry=registry)
        result = await ex.execute("trigger_workflow", {})
        assert result.is_error is True
        assert result.error_type == "tool"
        assert result.dispatch_stage == ""
        assert registry.get_state("cicd") == McpServerHealthState.HEALTHY
        assert result.availability_hint is None

    @pytest.mark.asyncio
    async def test_missing_transport_rejection_shape(self) -> None:
        """Configured server with no transport entry: tool class, no health record."""
        registry = McpServerHealthRegistry()
        ex = _make_executor(health_registry=registry)
        with patch.object(ex, "_transports", {}):
            result = await ex.execute("read_text_file", {})
        assert result.is_error is True
        assert result.error_type == "tool"
        assert result.dispatch_stage == ""
        assert registry.get_state("file_read") == McpServerHealthState.HEALTHY
        assert result.availability_hint is None

    @pytest.mark.asyncio
    async def test_lifecycle_failure_shape(self) -> None:
        """Lifecycle OSError: transport class, empty stage, health failure recorded."""
        registry = McpServerHealthRegistry(failure_threshold=2)
        ex = _make_executor(health_registry=registry)
        mock_lc = AsyncMock(spec=LifecycleProtocol)
        mock_lc.ensure_ready = AsyncMock(side_effect=OSError("boom"))
        ex.set_lifecycle(mock_lc)
        mock_transport = AsyncMock()
        with patch.object(ex, "_transports", {"file_read": mock_transport}):
            result = await ex.execute("read_text_file", {})
        mock_transport.call.assert_not_called()
        assert result.error_type == "transport"
        assert result.dispatch_stage == ""
        assert registry.get_state("file_read") == McpServerHealthState.DEGRADED
        assert result.availability_hint is None

    @pytest.mark.asyncio
    async def test_transport_failure_shape(self) -> None:
        """TransportError with a stage: transport class, reported stage, health failure."""
        registry = McpServerHealthRegistry(failure_threshold=2)
        ex = _make_executor(health_registry=registry)
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            side_effect=TransportError("connection refused", stage="sent")
        )
        with patch.object(ex, "_transports", {"file_read": mock_transport}):
            result = await ex.execute("read_text_file", {})
        assert result.error_type == "transport"
        assert result.dispatch_stage == "sent"
        assert registry.get_state("file_read") == McpServerHealthState.DEGRADED
        assert result.availability_hint is None

    @pytest.mark.asyncio
    async def test_tool_outcome_shape(self) -> None:
        """Server-reported error payload: tool class, success recorded, no hint."""
        registry = McpServerHealthRegistry()
        ex = _make_executor(health_registry=registry)
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="bad input",
                is_error=True,
                error_type="tool",
                request_id="",
                server_key="file_read",
            )
        )
        with patch.object(ex, "_transports", {"file_read": mock_transport}):
            result = await ex.execute("read_text_file", {})
        assert result.error_type == "tool"
        assert result.dispatch_stage == ""
        assert registry.get_state("file_read") == McpServerHealthState.HEALTHY
        assert result.availability_hint is None
        assert "file_read" not in ex.stat_transport_errors
