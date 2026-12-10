#!/usr/bin/env python3
"""scripts/shared/tool_transport_invoker.py — MCP transport invocation layer.

Per-server concurrency admission, stated once as the shared-layer rule (the
canonical statement of the cases lives in the agent configuration page):
  - a configured positive cap caps that server at the configured value;
  - a server with no entry gets the process-wide ceiling
    ``DEFAULT_PER_SERVER_CONCURRENCY``;
  - a limit of ``0`` opts out and stays unlimited, with one warning per key;
  - a negative limit opts out and stays unlimited, with one warning per key;
  - a key naming no configured server is reported once at construction and
    never applied.
"""

from __future__ import annotations

import asyncio
import contextlib
import dataclasses
import logging
from typing import Any

import httpx

from shared.config_field_types import strict_int
from shared.http_transport import HttpTransport, TransportError
from shared.logger import attach_redaction_filter
from shared.mcp_config import McpServerConfig, StartupMode
from shared.mcp_health import (
    HEALTH_REASON_HALF_OPEN_TRIAL_IN_PROGRESS,
    HEALTH_REASON_SERVER_UNAVAILABLE,
    McpServerHealthRegistry,
    McpServerHealthState,
)
from shared.tool_lifecycle import _PERMITTED_LIFECYCLE_EXCEPTIONS, LifecycleProtocol
from shared.transport_dto import (
    DynamicAvailabilityHint,
    ToolCallResult,
    ToolExecutionContext,
)

logger = logging.getLogger(__name__)
attach_redaction_filter(logger)

# Process-wide default per-server concurrency ceiling. Sized from repo facts:
# the highest configured production limit is 4 (config/agent.toml) and 10
# configured servers x 8 = 80 stays under the shared httpx.AsyncClient default
# pool ceiling of 100 connections (factory.py builds that client with timeout
# only; no limits= override exists anywhere in scripts/).
DEFAULT_PER_SERVER_CONCURRENCY: int = 8


class ToolTransportInvoker:
    """Handles transport-level MCP invocation: health, lifecycle, semaphore, call, and recording."""

    def __init__(
        self,
        http: httpx.AsyncClient,
        server_configs: dict[str, McpServerConfig],
        concurrency_limits: dict[str, int] | None = None,
        lifecycle: LifecycleProtocol | None = None,
        *,
        health_registry: McpServerHealthRegistry,
    ) -> None:
        """Initialize with HTTP client, server configs, optional concurrency limits, and a required health registry.

        Each configured server is capped at its configured positive limit, or at
        DEFAULT_PER_SERVER_CONCURRENCY when no positive limit is set; an explicit
        0/negative limit opts out (unlimited). A limit value that is not an
        ``int``, including ``bool`` and ``float``, is refused at construction."""
        self._lifecycle = lifecycle
        self._health_registry = health_registry
        self.stat_tool_errors: dict[str, int] = {}
        self.stat_transport_errors: dict[str, int] = {}
        self._concurrency_limits: dict[str, int] = dict(concurrency_limits or {})
        self._validate_concurrency_limits()
        self._semaphores: dict[str, asyncio.Semaphore] | None = None

        known_keys = set(server_configs.keys())
        unknown_keys = set(self._concurrency_limits) - known_keys
        if unknown_keys:
            logger.warning(
                "tool_concurrency_limits: unknown server key(s) %r;"
                " Semaphore will not be applied for these server keys.",
                sorted(unknown_keys),
            )

        self._server_configs = server_configs
        self._transports: dict[str, HttpTransport] = {}
        for key, cfg in server_configs.items():
            if cfg.is_disabled:
                continue
            timeout_sec = cfg.call_timeout_sec
            self._transports[key] = HttpTransport(
                http, cfg.url, key, cfg, timeout_sec=timeout_sec
            )

    def set_lifecycle(self, lifecycle: LifecycleProtocol | None) -> None:
        """Attach a lifecycle protocol for pre-call readiness checks."""
        self._lifecycle = lifecycle

    def set_session_id(self, session_id: str) -> None:
        """Propagate the current session ID to all transports."""
        for transport in self._transports.values():
            if isinstance(transport, HttpTransport):
                transport.set_session_id(session_id)

    def get_error_counters(self) -> dict[str, dict[str, int]]:
        """Return per-server transport and tool error counts."""
        all_keys = set(self.stat_transport_errors) | set(self.stat_tool_errors)
        return {
            k: {
                "transport": self.stat_transport_errors.get(k, 0),
                "tool": self.stat_tool_errors.get(k, 0),
            }
            for k in all_keys
        }

    def _validate_concurrency_limits(self) -> None:
        """Refuse a non-``int`` concurrency limit value at construction.

        Each value passes `shared.config_field_types.strict_int`, which rejects
        ``bool`` and ``float`` and names the key path, the expected type, and
        the received type name — never the value.
        """
        for key, value in self._concurrency_limits.items():
            strict_int(value, f"tool_concurrency_limits.{key}")

    def _ensure_semaphores(self) -> None:
        """Lazily create one concurrency semaphore per configured server.

        Every key in ``self._server_configs`` gets a semaphore capped at its
        effective limit: the configured positive value when present, otherwise
        the process-wide DEFAULT_PER_SERVER_CONCURRENCY ceiling. An
        explicit ``0`` or negative limit opts out of the default and stays
        unlimited (no semaphore entry); such a known key is warned about once
        per process so the chosen meaning is visible instead of a silent drop.
        """
        if self._semaphores is None:
            semaphores: dict[str, asyncio.Semaphore] = {}
            for key in self._server_configs:
                configured = self._concurrency_limits.get(key)
                if configured is not None and configured <= 0:
                    logger.warning(
                        "tool_concurrency_limits: %r is %d; treated as unlimited "
                        "(no semaphore created).",
                        key,
                        configured,
                    )
                    continue
                limit = (
                    configured
                    if configured is not None
                    else DEFAULT_PER_SERVER_CONCURRENCY
                )
                semaphores[key] = asyncio.Semaphore(limit)
            self._semaphores = semaphores

    @staticmethod
    def _maybe_semaphore(
        sem: asyncio.Semaphore | None,
    ) -> contextlib.AbstractAsyncContextManager[None]:
        """Return the semaphore as an async context manager, or nullcontext if None."""
        # Note: contextlib.nullcontext is safe to use with `async with` even though
        # it's not an AbstractAsyncContextManager. Python 3.7+ falls back to the
        # sync context manager protocol when __aenter__/__aexit__ are missing.
        if sem is not None:
            return sem
        return contextlib.nullcontext()

    def _transport_missing_msg(self, server_key: str) -> str:
        """Build an error message for a missing transport by server key."""
        return f"No transport configured for server {server_key!r}"

    def _error_result(
        self,
        server_key: str,
        output: str,
        error_type: str = "tool",
        availability_hint: DynamicAvailabilityHint | None = None,
        context: ToolExecutionContext | None = None,
    ) -> ToolCallResult:
        """Construct a ToolCallResult indicating a tool-level error.

        ``availability_hint`` is advisory data carried on the result; only
        the health-gate rejections pass one (see ``_check_health``).
        ``dispatch_stage`` is always ``""`` here: these results are built
        before anything was dispatched.
        """
        return ToolCallResult(
            output=output,
            is_error=True,
            request_id="",
            server_key=server_key,
            source="mcp",
            error_type=error_type,
            availability_hint=availability_hint,
            context=context,
            dispatch_stage="",
        )

    def _check_health(
        self, server_key: str, context: ToolExecutionContext | None = None
    ) -> tuple[ToolCallResult | None, bool]:
        """Return (error_result_or_None, owns_half_open_trial).

        `owns_half_open_trial` is True when this call became the HALF_OPEN trial
        owner — either by triggering the UNAVAILABLE->HALF_OPEN transition or by
        claiming a free trial slot after a cancelled trial — and must therefore
        release the trial flag on every exit path.
        """
        state = self._health_registry.get_state(server_key)
        if state == McpServerHealthState.HALF_OPEN:
            # A single trial is allowed per server while HALF_OPEN. If a trial is
            # already in flight, reject concurrent dispatch; otherwise claim the
            # free slot for this call.
            if self._health_registry.acquire_trial(server_key):
                logger.info("Health: %r claimed free HALF_OPEN trial slot", server_key)
                return None, True
            logger.warning("Health: %r HALF_OPEN trial already in progress", server_key)
            return (
                self._error_result(
                    server_key,
                    f"MCP server {server_key!r} has a HALF_OPEN trial already "
                    "in progress",
                    error_type="tool",
                    availability_hint=DynamicAvailabilityHint(
                        reason=HEALTH_REASON_HALF_OPEN_TRIAL_IN_PROGRESS,
                        circuit_state=McpServerHealthState.HALF_OPEN,
                        retry_after_seconds=None,
                    ),
                    context=context,
                ),
                False,
            )
        before_flight = self._health_registry.trial_in_flight(server_key)
        if self._health_registry.is_unavailable(server_key):
            msg = f"MCP server {server_key!r} is currently unavailable (health check failed)"
            logger.warning(msg)
            # is_unavailable() returned True: state is still UNAVAILABLE (the
            # HALF_OPEN transition only happens on a False return). Compute
            # the retry timing at this same instant; it is advisory only.
            return (
                self._error_result(
                    server_key,
                    msg,
                    error_type="tool",
                    availability_hint=DynamicAvailabilityHint(
                        reason=HEALTH_REASON_SERVER_UNAVAILABLE,
                        circuit_state=McpServerHealthState.UNAVAILABLE,
                        retry_after_seconds=self._health_registry.retry_after_seconds(
                            server_key
                        ),
                    ),
                    context=context,
                ),
                False,
            )
        # is_unavailable() returned False. It only acquires a trial when it
        # transitions UNAVAILABLE->HALF_OPEN; a newly-set flag means this call is
        # the trial owner.
        owns_trial = (
            self._health_registry.trial_in_flight(server_key) and not before_flight
        )
        return None, owns_trial

    @staticmethod
    def _increment_counter(counter: dict[str, int], key: str) -> None:
        """Increment the count for a key in a get-or-default error counter dict."""
        counter[key] = counter.get(key, 0) + 1

    def _record_success(self, server_key: str, result: ToolCallResult) -> None:
        """Record a successful call for health tracking; increment tool error counter on tool errors."""
        self._health_registry.record_success(server_key)
        if result.is_error and result.error_type == "tool":
            self._increment_counter(self.stat_tool_errors, server_key)

    def _record_transport_error(
        self,
        server_key: str,
        e: TransportError,
        context: ToolExecutionContext | None = None,
    ) -> ToolCallResult:
        """Record a transport-layer error and return an error result.

        The error result carries the call's context and the `stage` the
        transport recorded on the exception: a `\"sent\"`/`\"response\"` failure
        result is the signal the agent-side intent writer uses to leave the row
        at a dispatch-stage state (never replayed, AC-6).
        """
        self._increment_counter(self.stat_transport_errors, server_key)
        state = self._health_registry.record_failure(server_key)
        logger.warning(
            "transport failure for %r: %s (state=%s)", server_key, e, state.value
        )
        result = self._error_result(server_key, str(e), error_type="transport")
        return dataclasses.replace(result, context=context, dispatch_stage=e.stage)

    def _handle_lifecycle_error(
        self,
        server_key: str,
        e: Exception,
        context: ToolExecutionContext | None = None,
    ) -> ToolCallResult:
        """Handle a lifecycle failure: record health failure and return normalized error result."""
        msg = f"Lifecycle ensure_ready failed for {server_key!r}: {e}"
        logger.error(msg)
        self._health_registry.record_failure(server_key)
        return self._error_result(
            server_key, msg, error_type="transport", context=context
        )

    async def _execute_with_semaphore(
        self,
        transport: HttpTransport,
        tool_name: str,
        args: dict[str, Any],
        sem: asyncio.Semaphore | None,
        context: ToolExecutionContext | None = None,
    ) -> ToolCallResult:
        """Execute a transport call under optional concurrency semaphore."""
        async with self._maybe_semaphore(sem):
            return await transport.call(tool_name, args, context=context)

    async def _invoke_and_record(
        self,
        server_key: str,
        transport: HttpTransport,
        tool_name: str,
        args: dict[str, Any],
        sem: asyncio.Semaphore | None,
        context: ToolExecutionContext | None = None,
    ) -> ToolCallResult:
        """Execute the transport call under the semaphore and record success/transport-error; shared by invoke() and ToolExecutor._raw_execute."""
        try:
            result = await self._execute_with_semaphore(
                transport, tool_name, args, sem, context
            )
            self._record_success(server_key, result)
            return result
        except TransportError as e:
            return self._record_transport_error(server_key, e, context)

    async def _run_precall_gates(
        self,
        server_key: str,
        tool_name: str,
        args: dict[str, Any],
        context: ToolExecutionContext | None = None,
    ) -> ToolCallResult:
        """Run the pre-call gate chain once per logical call: health → disabled →
        lifecycle → transport → semaphore → dispatch.

        The chain runs exactly once per logical call. In-call HTTP retries inside
        HttpTransport.call (the retry loop in scripts/shared/http_transport.py::call)
        intentionally bypass these gates; they are NOT re-evaluated between attempts.
        Per-logical-call gating is enforced by the single HALF_OPEN trial
        (_check_health) and the per-call semaphore (_execute_with_semaphore).

        `context` is the call's logical identity (row 13): every gate rejection
        and every transport failure result carries it so the agent-side intent
        writer can key the state row.
        """
        health_err, owns_half_open_trial = self._check_health(server_key, context)
        if health_err is not None:
            return health_err

        try:
            # reject disabled servers at the shared invocation boundary
            cfg = self._server_configs.get(server_key)
            if cfg is not None and cfg.startup_mode == StartupMode.NONE:
                msg = (
                    f"MCP server {server_key!r} is disabled "
                    "(startup_mode=none) and cannot be used"
                )
                logger.warning(msg)
                return self._error_result(
                    server_key, msg, error_type="tool", context=context
                )

            if self._lifecycle is not None:
                try:
                    await self._lifecycle.ensure_ready(server_key)
                except Exception as e:
                    if isinstance(e, _PERMITTED_LIFECYCLE_EXCEPTIONS):
                        return self._handle_lifecycle_error(server_key, e, context)
                    raise

            transport = self._transports.get(server_key)
            if transport is None:
                msg = self._transport_missing_msg(server_key)
                logger.error(msg)
                return self._error_result(
                    server_key, msg, error_type="tool", context=context
                )

            self._ensure_semaphores()
            sem = (self._semaphores or {}).get(server_key)
            return await self._invoke_and_record(
                server_key, transport, tool_name, args, sem, context
            )
        finally:
            # Release the HALF_OPEN trial flag on every exit path so a cancelled
            # or errored trial never leaks the single-trial slot. Success/failure
            # paths also release via record_success/record_failure; this backstop
            # covers exceptions and early returns. Idempotent.
            if owns_half_open_trial:
                self._health_registry.release_trial(server_key)

    async def invoke(
        self,
        server_key: str,
        tool_name: str,
        args: dict[str, Any],
        context: ToolExecutionContext | None = None,
    ) -> ToolCallResult:
        """Invoke tool via transport; applies health check, lifecycle, semaphore, and
        recording exactly once per logical call. In-call HTTP retries inside
        HttpTransport.call do not re-enter these gates."""
        return await self._run_precall_gates(server_key, tool_name, args, context)
