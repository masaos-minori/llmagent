"""tests/shared/test_tool_transport_invoker.py
Tests for ToolTransportInvoker.invoke(): health, lifecycle, semaphore, recording.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from shared.http_transport import HttpTransport, TransportError
from shared.mcp_config import McpServerConfig, StartupMode, TransportType
from shared.mcp_health import (
    HEALTH_REASON_HALF_OPEN_TRIAL_IN_PROGRESS,
    McpServerHealthRegistry,
    McpServerHealthState,
)
from shared.tool_transport_invoker import (
    DEFAULT_PER_SERVER_CONCURRENCY,
    ToolTransportInvoker,
)
from shared.transport_dto import ToolCallResult, ToolExecutionContext


def _http_cfg(
    url: str = "http://127.0.0.1:8000", call_timeout_sec: float = 60.0
) -> McpServerConfig:
    return McpServerConfig(
        transport=TransportType.HTTP,
        url=url,
        call_timeout_sec=call_timeout_sec,
        auth_token="test-token",
        startup_mode=StartupMode.PERSISTENT,
    )


def _make_invoker(
    configs: dict[str, McpServerConfig] | None = None,
    concurrency_limits: dict[str, int] | None = None,
    health_registry: McpServerHealthRegistry | None = None,
) -> ToolTransportInvoker:
    http = MagicMock(spec=httpx.AsyncClient)
    return ToolTransportInvoker(
        http=http,
        server_configs=configs or {"srv": _http_cfg()},
        concurrency_limits=concurrency_limits,
        health_registry=health_registry
        if health_registry is not None
        else McpServerHealthRegistry(),
    )


class TestToolTransportInvoker:
    @pytest.mark.asyncio
    async def test_health_unavailable_returns_error_result(self) -> None:
        registry = McpServerHealthRegistry(failure_threshold=1)
        registry.record_failure(
            "srv"
        )  # state -> UNAVAILABLE immediately at threshold=1
        invoker = _make_invoker(health_registry=registry)

        result = await invoker.invoke("srv", "some_tool", {})

        assert result.is_error is True
        assert result.error_type == "tool"
        assert "unavailable" in result.output.lower()

    @pytest.mark.asyncio
    async def test_lifecycle_ensure_ready_called(self) -> None:
        invoker = _make_invoker()
        lifecycle = AsyncMock()
        invoker.set_lifecycle(lifecycle)

        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="ok", is_error=False, request_id="", server_key="srv"
            )
        )
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        await invoker.invoke("srv", "some_tool", {})

        lifecycle.ensure_ready.assert_awaited_once_with("srv")

    @pytest.mark.asyncio
    async def test_success_records_health_success(self) -> None:
        registry = McpServerHealthRegistry()
        registry.record_success = MagicMock(wraps=registry.record_success)  # type: ignore[method-assign]
        invoker = _make_invoker(health_registry=registry)

        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="ok", is_error=False, request_id="", server_key="srv"
            )
        )
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        await invoker.invoke("srv", "some_tool", {})

        assert registry.record_success.call_count == 1

    @pytest.mark.asyncio
    async def test_tool_error_increments_stat_tool_errors(self) -> None:
        invoker = _make_invoker()

        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="tool err",
                is_error=True,
                request_id="",
                server_key="srv",
                error_type="tool",
            )
        )
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        await invoker.invoke("srv", "some_tool", {})

        assert invoker.stat_tool_errors.get("srv", 0) == 1

    @pytest.mark.asyncio
    async def test_transport_error_increments_stat_transport_errors(self) -> None:
        invoker = _make_invoker()

        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(side_effect=TransportError("failed"))
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        await invoker.invoke("srv", "some_tool", {})

        assert invoker.stat_transport_errors.get("srv", 0) == 1

    @pytest.mark.asyncio
    async def test_transport_error_records_health_failure(self) -> None:
        registry = McpServerHealthRegistry()
        registry.record_failure = MagicMock(wraps=registry.record_failure)  # type: ignore[method-assign]
        invoker = _make_invoker(health_registry=registry)

        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(side_effect=TransportError("failed"))
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        await invoker.invoke("srv", "some_tool", {})

        assert registry.record_failure.call_count == 1

    @pytest.mark.asyncio
    async def test_transport_error_returns_error_type_transport(self) -> None:
        invoker = _make_invoker()

        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(side_effect=TransportError("network down"))
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        result = await invoker.invoke("srv", "some_tool", {})

        assert result.is_error is True
        assert result.error_type == "transport"

    @pytest.mark.asyncio
    async def test_semaphore_applied_with_concurrency_limit(self) -> None:
        invoker = _make_invoker(concurrency_limits={"srv": 1})

        call_count = 0

        async def _slow_call(
            name: str, args: dict[str, Any], context: ToolExecutionContext | None = None
        ) -> ToolCallResult:
            nonlocal call_count
            call_count += 1
            return ToolCallResult(
                output="ok", is_error=False, request_id="", server_key="srv"
            )

        mock_transport = MagicMock(spec=HttpTransport)
        mock_transport.call = _slow_call
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        result = await invoker.invoke("srv", "some_tool", {})

        assert result.output == "ok"
        assert call_count == 1

    def test_call_timeout_sec_zero_means_no_timeout(self) -> None:
        invoker = _make_invoker(configs={"srv": _http_cfg(call_timeout_sec=0)})
        assert invoker._transports["srv"]._timeout == 0

    def test_call_timeout_sec_positive_value_passed_through(self) -> None:
        invoker = _make_invoker(configs={"srv": _http_cfg(call_timeout_sec=30.0)})
        assert invoker._transports["srv"]._timeout == 30.0

    def test_call_timeout_sec_default_unset_falls_back_to_60(self) -> None:
        invoker = _make_invoker(configs={"srv": _http_cfg()})
        assert invoker._transports["srv"]._timeout == 60.0


class TestDisabledServerExclusion:
    @pytest.mark.asyncio
    async def test_disabled_server_transport_not_constructed(self) -> None:
        """Disabled server should not get an HttpTransport entry."""
        from shared.mcp_config import StartupMode

        disabled_cfg = _http_cfg()
        disabled_cfg.startup_mode = StartupMode.NONE
        invoker = _make_invoker(configs={"disabled_srv": disabled_cfg})

        assert "disabled_srv" not in invoker._transports

    @pytest.mark.asyncio
    async def test_invoke_rejects_disabled_server(self) -> None:
        """invoke() should reject disabled servers with an error result."""
        from shared.mcp_config import StartupMode

        disabled_cfg = _http_cfg()
        disabled_cfg.startup_mode = StartupMode.NONE
        invoker = _make_invoker(configs={"disabled_srv": disabled_cfg})

        result = await invoker.invoke("disabled_srv", "some_tool", {})

        assert result.is_error is True
        assert result.error_type == "tool"
        assert "disabled" in result.output.lower()
        assert "cannot be used" in result.output.lower()


class TestInvokeCharacterizationPin:
    """Characterization pins locking invoke()'s observable output after gate-chain unification."""

    @pytest.mark.asyncio
    async def test_invoke_healthy_returns_expected_result(self) -> None:
        """A healthy call through the real gate chain returns the expected ToolCallResult."""
        invoker = _make_invoker()
        lifecycle = AsyncMock()
        invoker.set_lifecycle(lifecycle)
        mock_transport = AsyncMock()
        expected = ToolCallResult(
            output="ok",
            is_error=False,
            request_id="r1",
            server_key="srv",
            source="mcp",
        )
        mock_transport.call = AsyncMock(return_value=expected)
        invoker._transports["srv"] = mock_transport

        result = await invoker.invoke("srv", "some_tool", {})

        assert result.output == "ok"
        assert result.is_error is False
        assert result.server_key == "srv"
        assert lifecycle.ensure_ready.await_count == 1
        assert lifecycle.ensure_ready.await_args_list[-1].args == ("srv",)

    @pytest.mark.asyncio
    async def test_invoke_transport_error_returns_error_result(self) -> None:
        """A transport error through the real gate chain returns an error ToolCallResult."""
        invoker = _make_invoker()
        lifecycle = AsyncMock()
        invoker.set_lifecycle(lifecycle)
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(side_effect=TransportError("network down"))
        invoker._transports["srv"] = mock_transport

        result = await invoker.invoke("srv", "some_tool", {})

        assert result.is_error is True
        assert result.error_type == "transport"
        assert result.server_key == "srv"
        assert invoker.stat_transport_errors.get("srv", 0) == 1


class TestHalfOpenSingleTrialGate:
    """ACC-002/003: exactly one HALF_OPEN trial dispatches; flag released on all paths."""

    def _unavailable_registry(self) -> McpServerHealthRegistry:
        # threshold=1 + cooldown=0 lets a single record_failure() reach
        # UNAVAILABLE; the first invoke() then triggers the HALF_OPEN transition.
        return McpServerHealthRegistry(failure_threshold=1, half_open_cooldown_sec=0.0)

    @pytest.mark.asyncio
    async def test_first_call_after_cooldown_dispatches_as_trial(self) -> None:
        """ACC-002: the call that triggers the UNAVAILABLE->HALF_OPEN transition is the trial; it dispatches and succeeds."""
        registry = self._unavailable_registry()
        invoker = _make_invoker(health_registry=registry)

        mock_transport = AsyncMock()
        call_log: list[int] = []

        async def _rec_call(
            name: str, args: dict[str, Any], context: ToolExecutionContext | None = None
        ) -> ToolCallResult:
            call_log.append(1)
            return ToolCallResult(
                output="ok", is_error=False, request_id="", server_key="srv"
            )

        mock_transport.call = _rec_call
        invoker._transports["srv"] = mock_transport

        result = await invoker.invoke("srv", "tool", {})

        assert result.is_error is False
        assert len(call_log) == 1  # exactly one dispatch
        assert registry.get_state("srv") == McpServerHealthState.HEALTHY
        assert registry.trial_in_flight("srv") is False

    @pytest.mark.asyncio
    async def test_half_open_in_flight_trial_rejects_dispatch(self) -> None:
        """ACC-002: once a trial is in flight (HALF_OPEN + flag set), dispatch is rejected."""
        registry = self._unavailable_registry()
        # Simulate an in-flight trial: transition to HALF_OPEN and acquire the slot.
        registry.record_failure("srv")
        registry.is_unavailable("srv")
        assert registry.get_state("srv") == McpServerHealthState.HALF_OPEN
        assert registry.trial_in_flight("srv") is True
        invoker = _make_invoker(health_registry=registry)

        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="ok", is_error=False, request_id="", server_key="srv"
            )
        )
        invoker._transports["srv"] = mock_transport

        result = await invoker.invoke("srv", "tool", {})

        assert result.is_error is True
        assert result.error_type == "tool"
        assert "trial" in result.output.lower()
        mock_transport.call.assert_not_called()

    @pytest.mark.asyncio
    async def test_successful_trial_releases_flag(self) -> None:
        registry = self._unavailable_registry()
        invoker = _make_invoker(health_registry=registry)
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="ok", is_error=False, request_id="", server_key="srv"
            )
        )
        invoker._transports["srv"] = mock_transport

        result = await invoker.invoke("srv", "tool", {})

        assert result.is_error is False
        assert registry.get_state("srv") == McpServerHealthState.HEALTHY
        assert registry.trial_in_flight("srv") is False

    @pytest.mark.asyncio
    async def test_failed_trial_releases_flag(self) -> None:
        registry = self._unavailable_registry()
        invoker = _make_invoker(health_registry=registry)
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(side_effect=TransportError("down"))
        invoker._transports["srv"] = mock_transport

        result = await invoker.invoke("srv", "tool", {})

        assert result.is_error is True
        assert registry.get_state("srv") == McpServerHealthState.UNAVAILABLE
        assert registry.trial_in_flight("srv") is False

    @pytest.mark.asyncio
    async def test_exceptioned_trial_releases_flag(self) -> None:
        registry = self._unavailable_registry()
        invoker = _make_invoker(health_registry=registry)

        async def _raising(
            name: str, args: dict[str, Any], context: ToolExecutionContext | None = None
        ) -> ToolCallResult:
            raise RuntimeError("boom")

        mock_transport = MagicMock(spec=HttpTransport)
        mock_transport.call = _raising
        invoker._transports["srv"] = mock_transport

        with pytest.raises(RuntimeError):
            await invoker.invoke("srv", "tool", {})

        # No leak: the single-trial slot is freed even though the trial raised.
        assert registry.trial_in_flight("srv") is False


class TestRetryGatesRunOnce:
    @pytest.mark.asyncio
    async def test_gates_run_once_across_retries(self, monkeypatch) -> None:
        """A logical call that retries 3 HTTP attempts runs each pre-call gate once."""
        invoker = _make_invoker(concurrency_limits={"srv": 10})
        lifecycle = AsyncMock()
        invoker.set_lifecycle(lifecycle)

        http = MagicMock(spec=httpx.AsyncClient)
        transport = HttpTransport(
            http=http,
            base_url="http://127.0.0.1:8000",
            server_key="srv",
            cfg=_http_cfg(),
        )
        resp = MagicMock()
        resp.status_code = 503  # in _RETRYABLE_STATUS -> retryable on every attempt
        http.post = AsyncMock(return_value=resp)
        invoker._transports["srv"] = transport  # type: ignore[assignment]

        invoker._check_health = MagicMock(wraps=invoker._check_health)  # type: ignore[method-assign]
        invoker._maybe_semaphore = MagicMock(wraps=invoker._maybe_semaphore)  # type: ignore[method-assign]
        monkeypatch.setattr("shared.http_transport.asyncio.sleep", AsyncMock())

        result = await invoker.invoke(
            "srv",
            "some_tool",
            {},
            ToolExecutionContext(
                call_id="018f0000-0000-7000-8000-0000000000cc",
                tool="some_tool",
                args_hash="h",
                operation="call_tool",
            ),
        )

        assert http.post.call_count == 3  # retries exhausted on persistent 503
        assert invoker._check_health.call_count == 1  # health gate runs once
        assert lifecycle.ensure_ready.call_count == 1  # lifecycle gate runs once
        assert invoker._maybe_semaphore.call_count == 1  # semaphore gate runs once
        assert result.is_error is True  # exhaustion -> transport error result


class TestConcurrencyLimitZeroSemantics:
    @pytest.mark.asyncio
    async def test_zero_limit_is_unlimited_and_warns(self, caplog) -> None:
        invoker = _make_invoker(concurrency_limits={"srv": 0})
        with caplog.at_level(logging.WARNING, logger="shared.tool_transport_invoker"):
            invoker._ensure_semaphores()
            assert invoker._semaphores.get("srv") is None
            assert any("unlimited" in r.getMessage() for r in caplog.records)

    @pytest.mark.asyncio
    async def test_positive_limit_bounds_semaphore(self) -> None:
        invoker = _make_invoker(concurrency_limits={"srv": 3})
        invoker._ensure_semaphores()
        sem = invoker._semaphores.get("srv")
        assert sem is not None
        assert sem._value == 3


class _ConcurrencyProbe:
    """Fake transport recording peak simultaneous in-flight calls.

    Holds every call open on ``gate`` until the test releases it, so the
    observed peak is deterministic (no wall-clock sleeps). Sets ``reached``
    once expected_peak calls are simultaneously in flight."""

    def __init__(self, expected_peak: int) -> None:
        self.current = 0
        self.peak = 0
        self.expected_peak = expected_peak
        self.reached = asyncio.Event()
        self.gate = asyncio.Event()

    async def call(
        self,
        tool_name: str,
        args: dict[str, Any],
        context: ToolExecutionContext | None = None,
    ) -> ToolCallResult:
        self.current += 1
        self.peak = max(self.peak, self.current)
        if self.current == self.expected_peak:
            self.reached.set()
        await self.gate.wait()
        self.current -= 1
        return ToolCallResult(
            output="ok", is_error=False, request_id="", server_key="srv"
        )


class TestDefaultPerServerConcurrency:
    @staticmethod
    async def _measure_peak(
        concurrency_limits: dict[str, int] | None,
        expected_peak: int,
        n_calls: int = 20,
    ) -> int:
        invoker = _make_invoker(concurrency_limits=concurrency_limits)
        probe = _ConcurrencyProbe(expected_peak=expected_peak)
        invoker._transports["srv"] = probe  # type: ignore[assignment]
        tasks = [
            asyncio.create_task(invoker.invoke("srv", "tool", {}))
            for _ in range(n_calls)
        ]
        try:
            await asyncio.wait_for(probe.reached.wait(), timeout=10)
        finally:
            probe.gate.set()
            await asyncio.gather(*tasks)
        return probe.peak

    @pytest.mark.asyncio
    async def test_unconfigured_server_uses_default_cap(self) -> None:
        peak = await TestDefaultPerServerConcurrency._measure_peak(
            None, DEFAULT_PER_SERVER_CONCURRENCY
        )
        assert peak == DEFAULT_PER_SERVER_CONCURRENCY

    @pytest.mark.asyncio
    async def test_configured_positive_limit_overrides_default(self) -> None:
        peak = await TestDefaultPerServerConcurrency._measure_peak({"srv": 2}, 2)
        assert peak == 2

    @pytest.mark.asyncio
    async def test_zero_limit_opts_out_of_default(self) -> None:
        peak = await TestDefaultPerServerConcurrency._measure_peak({"srv": 0}, 20)
        assert peak == 20


class TestAvailabilityHintAttachment:
    """Hints attach on exactly the two health-gate rejections and nowhere else.

    Contract owner for "free text preserved": the legacy rejection strings are
    asserted byte-identically alongside the new structured hint.
    """

    @pytest.mark.asyncio
    async def test_unavailable_rejection_carries_hint(self) -> None:
        registry = McpServerHealthRegistry(failure_threshold=1)
        registry.record_failure("srv")  # UNAVAILABLE, cooldown 30s default
        invoker = _make_invoker(health_registry=registry)

        result = await invoker.invoke("srv", "some_tool", {})

        assert result.is_error is True
        assert (
            result.output
            == "MCP server 'srv' is currently unavailable (health check failed)"
        )
        hint = result.availability_hint
        assert hint is not None
        assert hint.reason == "server_unavailable"
        assert hint.circuit_state == McpServerHealthState.UNAVAILABLE
        assert isinstance(hint.retry_after_seconds, int)
        assert 0 <= hint.retry_after_seconds <= 30

    @pytest.mark.asyncio
    async def test_half_open_busy_rejection_carries_hint(self) -> None:
        registry = McpServerHealthRegistry(
            failure_threshold=1, half_open_cooldown_sec=0.0
        )
        registry.record_failure("srv")
        registry.is_unavailable("srv")  # -> HALF_OPEN with trial acquired
        assert registry.trial_in_flight("srv") is True
        invoker = _make_invoker(health_registry=registry)

        result = await invoker.invoke("srv", "some_tool", {})

        assert result.is_error is True
        assert (
            result.output
            == "MCP server 'srv' has a HALF_OPEN trial already in progress"
        )
        hint = result.availability_hint
        assert hint is not None
        assert hint.reason == "half_open_trial_in_progress"
        assert hint.circuit_state == McpServerHealthState.HALF_OPEN
        assert hint.retry_after_seconds is None

    @pytest.mark.asyncio
    async def test_healthy_call_carries_no_hint(self) -> None:
        invoker = _make_invoker()
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult(
                output="ok", is_error=False, request_id="", server_key="srv"
            )
        )
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        result = await invoker.invoke("srv", "some_tool", {})

        assert result.is_error is False
        assert result.availability_hint is None

    @pytest.mark.asyncio
    async def test_tool_error_result_carries_no_hint(self) -> None:
        invoker = _make_invoker()
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            return_value=ToolCallResult.from_transport(
                output="boom", is_error=True, request_id="r1"
            )
        )
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        result = await invoker.invoke("srv", "some_tool", {})

        assert result.is_error is True
        assert result.error_type == "tool"
        assert result.availability_hint is None

    @pytest.mark.asyncio
    async def test_transport_failure_result_carries_no_hint(self) -> None:
        invoker = _make_invoker()
        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(side_effect=TransportError("network down"))
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        result = await invoker.invoke("srv", "some_tool", {})

        assert result.is_error is True
        assert result.error_type == "transport"
        assert result.availability_hint is None


class TestToolLevelHealthCascade:
    """Tool-level results must not trip the health circuit (healthcascade001 REQ-002/REQ-007)."""

    @pytest.mark.asyncio
    async def test_three_tool_level_results_keep_server_healthy(self) -> None:
        registry = McpServerHealthRegistry()
        invoker = _make_invoker(health_registry=registry)

        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(
            side_effect=[
                ToolCallResult(
                    output="no such file",
                    is_error=True,
                    request_id="",
                    server_key="srv",
                    error_type="tool",
                ),
                ToolCallResult(
                    output="no such file",
                    is_error=True,
                    request_id="",
                    server_key="srv",
                    error_type="tool",
                ),
                ToolCallResult(
                    output="no such file",
                    is_error=True,
                    request_id="",
                    server_key="srv",
                    error_type="tool",
                ),
                ToolCallResult(
                    output="ok", is_error=False, request_id="", server_key="srv"
                ),
            ]
        )
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        for _ in range(4):
            await invoker.invoke("srv", "some_tool", {})

        assert registry.get_state("srv") == McpServerHealthState.HEALTHY
        assert invoker.stat_tool_errors.get("srv", 0) == 3
        assert invoker.stat_transport_errors.get("srv", 0) == 0
        assert mock_transport.call.await_count == 4

    @pytest.mark.asyncio
    async def test_transport_statuses_still_record_failure(self) -> None:
        registry = McpServerHealthRegistry(failure_threshold=1)
        invoker = _make_invoker(health_registry=registry)

        mock_transport = AsyncMock()
        mock_transport.call = AsyncMock(side_effect=TransportError("401 unauthorized"))
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        result = await invoker.invoke("srv", "some_tool", {})

        assert registry.get_state("srv") != McpServerHealthState.HEALTHY
        assert invoker.stat_transport_errors.get("srv", 0) == 1
        assert result.error_type == "transport"


class TestExecutionContextPropagation:
    """mcpdl001 row 15 (REQ-002/REQ-005, AC-6): the invoker forwards the
    context verbatim to the transport and stamps every result it builds."""

    _CTX = ToolExecutionContext(
        call_id="018f0000-0000-7000-8000-0000000000dd",
        tool="some_tool",
        args_hash="args-hash",
        operation="call_tool",
    )

    @pytest.mark.asyncio
    async def test_context_reaches_transport_and_result(self) -> None:
        invoker = _make_invoker()
        seen: list[ToolExecutionContext | None] = []

        async def _capture(
            name: str,
            args: dict[str, Any],
            context: ToolExecutionContext | None = None,
        ) -> ToolCallResult:
            seen.append(context)
            # mirrors HttpTransport.call: the transport stamps the context and
            # dispatch_stage="response" on every returned result (AC-2).
            return ToolCallResult(
                output="ok",
                is_error=False,
                request_id="",
                server_key="srv",
                context=context,
                dispatch_stage="response",
            )

        mock_transport = MagicMock(spec=HttpTransport)
        mock_transport.call = _capture
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        result = await invoker.invoke("srv", "some_tool", {}, self._CTX)

        assert seen == [self._CTX]  # verbatim, unchanged
        assert result.context is self._CTX

    @pytest.mark.asyncio
    async def test_transport_failure_result_carries_stage_and_context(self) -> None:
        """TransportError.stage lands on the error result's dispatch_stage (AC-6)."""
        invoker = _make_invoker()
        mock_transport = MagicMock(spec=HttpTransport)
        mock_transport.call = AsyncMock(
            side_effect=TransportError("post-send", stage="sent")
        )
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        result = await invoker.invoke("srv", "some_tool", {}, self._CTX)

        assert result.is_error is True
        assert result.error_type == "transport"
        assert result.context is self._CTX
        assert result.dispatch_stage == "sent"

    @pytest.mark.asyncio
    async def test_response_stage_failure_result(self) -> None:
        invoker = _make_invoker()
        mock_transport = MagicMock(spec=HttpTransport)
        mock_transport.call = AsyncMock(
            side_effect=TransportError("bad response", stage="response")
        )
        invoker._transports["srv"] = mock_transport  # type: ignore[assignment]

        result = await invoker.invoke("srv", "some_tool", {}, self._CTX)

        assert result.dispatch_stage == "response"
        assert result.context is self._CTX

    @pytest.mark.asyncio
    async def test_gate_rejection_results_carry_context_and_empty_stage(self) -> None:
        """Health-gate rejection happens before dispatch: context carried,
        dispatch_stage="" (nothing was sent)."""
        registry = McpServerHealthRegistry(failure_threshold=1)
        registry.record_failure("srv")
        invoker = _make_invoker(health_registry=registry)

        result = await invoker.invoke("srv", "some_tool", {}, self._CTX)

        assert result.is_error is True
        assert result.context is self._CTX
        assert result.dispatch_stage == ""


class TestConcurrencyLimitValueRefusal:
    """AC-02: a non-int concurrency limit value is refused at construction."""

    @pytest.mark.parametrize(
        ("bad_value", "type_name"),
        [(True, "bool"), (1.5, "float"), ("4", "str")],
    )
    def test_non_int_limit_raises_value_error_at_construction(
        self, bad_value: object, type_name: str
    ) -> None:
        """Construction refuses the value before any semaphore or dispatch."""
        with pytest.raises(ValueError) as exc_info:
            _make_invoker(concurrency_limits={"srv": bad_value})  # type: ignore[dict-item]
        message = str(exc_info.value)
        assert "srv" in message
        assert "int" in message
        assert type_name in message
        assert repr(bad_value) not in message


class TestNegativeLimitUnlimited:
    """AC-01: a negative limit opts out and stays unlimited, warned once."""

    def test_negative_limit_warns_once_and_creates_no_semaphore(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """One warning per key naming the unlimited meaning; no semaphore entry."""
        invoker = _make_invoker(concurrency_limits={"srv": -1})
        with caplog.at_level(logging.WARNING, logger="shared.tool_transport_invoker"):
            invoker._ensure_semaphores()
        assert invoker._semaphores.get("srv") is None
        warnings = [
            r
            for r in caplog.records
            if "unlimited" in r.getMessage() and "srv" in r.getMessage()
        ]
        assert len(warnings) == 1


class TestUnknownKeyWarning:
    """AC-01: an unknown limit key is reported once at construction, never applied."""

    def test_ghost_key_warns_once_and_gets_no_semaphore(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """One construction-time warning naming the ghost key."""
        with caplog.at_level(logging.WARNING, logger="shared.tool_transport_invoker"):
            invoker = _make_invoker(concurrency_limits={"ghost": 2, "srv": 2})
        warnings = [
            r
            for r in caplog.records
            if "ghost" in r.getMessage() and "unknown server key" in r.getMessage()
        ]
        assert len(warnings) == 1
        invoker._ensure_semaphores()
        assert invoker._semaphores.get("ghost") is None
        sem = invoker._semaphores.get("srv")
        assert sem is not None
        assert sem._value == 2


class TestDegradedDispatchAdmission:
    """DEGRADED admits dispatch: an observation below the failure threshold gates nothing."""

    @pytest.mark.asyncio
    async def test_degraded_state_still_dispatches(self) -> None:
        """One failure under threshold=2 leaves DEGRADED and dispatch proceeds."""
        registry = McpServerHealthRegistry(failure_threshold=2)
        assert registry.record_failure("srv") == McpServerHealthState.DEGRADED
        invoker = _make_invoker(health_registry=registry)

        call_log: list[int] = []

        async def _rec_call(
            name: str, args: dict[str, Any], context: ToolExecutionContext | None = None
        ) -> ToolCallResult:
            call_log.append(1)
            return ToolCallResult(
                output="ok", is_error=False, request_id="", server_key="srv"
            )

        mock_transport = AsyncMock()
        mock_transport.call = _rec_call
        invoker._transports["srv"] = mock_transport

        result = await invoker.invoke("srv", "tool", {})
        assert result.is_error is False
        assert len(call_log) == 1


class TestCancellationReleasesTrial:
    """AC-06: cancelling a trial releases the slot with no health failure recorded."""

    @pytest.mark.asyncio
    async def test_cancelled_trial_releases_slot_without_health_failure(self) -> None:
        """Cancellation from inside the gate chain releases the trial flag."""
        registry = McpServerHealthRegistry(
            failure_threshold=1, half_open_cooldown_sec=0.0
        )
        registry.record_failure("srv")  # -> UNAVAILABLE
        invoker = _make_invoker(health_registry=registry)

        started = asyncio.Event()
        never = asyncio.Event()
        call_log: list[int] = []

        async def _blocking_call(
            name: str, args: dict[str, Any], context: ToolExecutionContext | None = None
        ) -> ToolCallResult:
            call_log.append(1)
            started.set()
            await never.wait()  # never resolves; the task is cancelled
            return ToolCallResult(
                output="ok", is_error=False, request_id="", server_key="srv"
            )

        mock_transport = AsyncMock()
        mock_transport.call = _blocking_call
        invoker._transports["srv"] = mock_transport

        task = asyncio.create_task(invoker.invoke("srv", "tool", {}))
        await asyncio.wait_for(started.wait(), timeout=5)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

        assert registry.trial_in_flight("srv") is False
        assert registry.get_state("srv") is not McpServerHealthState.UNAVAILABLE
        assert "srv" not in invoker.stat_transport_errors
        assert "srv" not in invoker.stat_tool_errors

        # The next call is admitted as the new trial and dispatches.
        async def _ok_call(
            name: str, args: dict[str, Any], context: ToolExecutionContext | None = None
        ) -> ToolCallResult:
            call_log.append(1)
            return ToolCallResult(
                output="ok", is_error=False, request_id="", server_key="srv"
            )

        mock_transport.call = _ok_call
        result = await invoker.invoke("srv", "tool", {})
        assert result.is_error is False
        assert len(call_log) == 2
        assert "srv" not in invoker.stat_transport_errors
        assert "srv" not in invoker.stat_tool_errors


class TestConcurrentHalfOpenWindow:
    """AC-06: under true concurrency the HALF_OPEN window admits exactly one trial."""

    @pytest.mark.asyncio
    async def test_second_concurrent_call_is_refused_with_hint(self) -> None:
        """One dispatch reaches the transport; the concurrent call gets the busy hint."""
        registry = McpServerHealthRegistry(
            failure_threshold=1, half_open_cooldown_sec=0.0
        )
        registry.record_failure("srv")  # -> UNAVAILABLE
        invoker = _make_invoker(health_registry=registry)

        started = asyncio.Event()
        release = asyncio.Event()
        call_log: list[int] = []

        async def _held_call(
            name: str, args: dict[str, Any], context: ToolExecutionContext | None = None
        ) -> ToolCallResult:
            call_log.append(1)
            started.set()
            await release.wait()
            return ToolCallResult(
                output="ok", is_error=False, request_id="", server_key="srv"
            )

        mock_transport = AsyncMock()
        mock_transport.call = _held_call
        invoker._transports["srv"] = mock_transport

        trial_task = asyncio.create_task(invoker.invoke("srv", "tool", {}))
        await asyncio.wait_for(started.wait(), timeout=5)

        refused = await invoker.invoke("srv", "tool", {})
        assert refused.is_error is True
        assert refused.error_type == "tool"
        assert refused.dispatch_stage == ""
        assert refused.availability_hint is not None
        assert (
            refused.availability_hint.reason
            == HEALTH_REASON_HALF_OPEN_TRIAL_IN_PROGRESS
        )
        assert refused.availability_hint.circuit_state == McpServerHealthState.HALF_OPEN

        release.set()
        trial_result = await trial_task
        assert trial_result.is_error is False
        assert len(call_log) == 1
