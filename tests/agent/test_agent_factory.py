"""
tests/test_agent_factory.py
Unit tests for agent/factory.py and the lifecycle router (agent/lifecycle_router.py):
  - build_agent_context: ctx.services.* にすべてのサービスが注入されること
  - init_tracer: build_tracer を正しく呼ぶこと
"""

from __future__ import annotations

import asyncio
import inspect
import logging
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.factory import (
    _build_tool_executor,
    _resolve_branch_for_memory,
    build_agent_context,
    init_tracer,
)
from agent.http_lifecycle_errors import EnsureSuppressedError, RestartSuppressedError
from agent.http_lifecycle_process_terminator import ProcessTerminator
from agent.lifecycle import LifecycleState
from agent.lifecycle_protocol import LifecycleManagerProtocol
from agent.lifecycle_router import (
    StartSuppressedError,
    _logger,
    _ServerLifecycleRouter,
    _SubprocessLifecycleManager,
)
from agent.services.maintenance_jobs import MaintenanceJobRegistry
from agent.shutdown_budget import ShutdownBudget
from audit_store.client import AuditClient, AuditUnavailableError
from audit_store.events import AuditEvent
from shared.git_helper import FailureReason, RepoInfoResult
from shared.mcp_config import (
    McpServerConfig,
    StartupMode,
    TransportType,
)
from shared.mcp_health import McpServerHealthRegistry, McpServerHealthState

# ── Fixtures ──────────────────────────────────────────────────────────────────


def _make_ctx(*, use_memory_layer: bool = False, otel_enabled: bool = False) -> Any:
    """AgentContext を MagicMock で生成する。cfg の主要フィールドをセットする。"""

    ctx = MagicMock()
    ctx.cfg.memory.use_memory_layer = use_memory_layer
    ctx.cfg.obs.otel_enabled = otel_enabled
    ctx.cfg.obs.otel_service_name = "test-agent"
    ctx.cfg.obs.otel_endpoint = ""
    ctx.cfg.llm.http_timeout = 30.0
    ctx.cfg.llm.llm_retry_base_delay = 1.0
    ctx.cfg.llm.llm_temperature = 0.2
    ctx.cfg.llm.llm_max_tokens = 1024
    ctx.cfg.llm.sse_heartbeat_timeout = 30.0
    ctx.cfg.llm.sse_malformed_retry = False
    ctx.cfg.llm.sse_reconnect_max = 3
    ctx.cfg.llm.llm_stream_retry_on_heartbeat_timeout = True
    ctx.cfg.llm.llm_stream_retry_on_malformed_chunk = True
    ctx.cfg.tool.tool_cache_ttl = 300.0
    ctx.cfg.tool.tool_cache_max_size = 128
    ctx.cfg.tool.tool_concurrency_limits = {}
    ctx.cfg.mcp.mcp_servers = {}
    ctx.cfg.llm.llm_url = "http://localhost:8080"
    ctx.cfg.llm.context_char_limit = 8000
    ctx.cfg.llm.context_compress_turns = 5
    ctx.cfg.llm.history_protect_turns = 2
    ctx.cfg.llm.context_token_limit = 0
    ctx.cfg.llm.tokenize_url = ""
    ctx.cfg.memory.memory_max_inject_episodic = 5
    ctx.cfg.memory.memory_embed_url = ""
    ctx.cfg.memory.memory_embed_enabled = False
    ctx.cfg.memory.memory_dedup_threshold = 0.9
    ctx.cfg.memory.memory_embed_timeout_sec = 5.0
    ctx.cfg.memory.memory_max_content_chars = 2000
    ctx.cfg.memory.memory_max_events_per_session = 20
    # services は初期状態で None
    ctx.services.http = None
    ctx.services.llm = None
    ctx.services.tools = None
    ctx.services.lifecycle = None
    ctx.services.hist_mgr = None
    ctx.services.audit_client = None
    return ctx


def _make_view() -> Any:
    """CLIView を MagicMock で生成する。コールバックはすべてモック。"""
    view = MagicMock()
    return view


# ── build_agent_context ───────────────────────────────────────────────────────

_FACTORY_PATCHES = [
    "agent.factory.httpx.AsyncClient",
    "agent.factory.LLMClient",
    "agent.factory.ToolExecutor",
    "agent.factory._ServerLifecycleRouter",
    "agent.lifecycle_router._SubprocessLifecycleManager",
    "agent.factory.HistoryManager",
    "agent.factory.build_tracer",
]


def _apply_patches(monkeypatch: Any) -> dict[str, Any]:
    """_FACTORY_PATCHES で定義した依存を MonkeyPatch で差し替え、モック辞書を返す。"""
    mocks: dict[str, Any] = {}
    for target in _FACTORY_PATCHES:
        mock = MagicMock()
        monkeypatch.setattr(target, mock)
        mocks[target] = mock
    return mocks


class TestBuildAgentContext:
    def test_audit_client_is_set(self, monkeypatch: Any) -> None:
        _apply_patches(monkeypatch)
        ctx = _make_ctx()
        view = _make_view()

        build_agent_context(ctx, view)

        # The slot carries the audit client bound to the unavailable Writer (REQ-013,
        # SHARED-009): no file-path sink, and an audit-required append is refused (INV-04).
        client = ctx.services.audit_client
        assert isinstance(client, AuditClient)
        with pytest.raises(AuditUnavailableError):
            client.append(AuditEvent(event_type="turn_start", outcome="ok"))

    def test_http_client_is_set(self, monkeypatch: Any) -> None:
        mocks = _apply_patches(monkeypatch)
        ctx = _make_ctx()
        view = _make_view()

        build_agent_context(ctx, view)

        # httpx.AsyncClient が作成されて ctx.services.http にセットされること
        mocks["agent.factory.httpx.AsyncClient"].assert_called_once()
        assert ctx.services.http is not None

    def test_llm_client_is_set(self, monkeypatch: Any) -> None:
        mocks = _apply_patches(monkeypatch)
        ctx = _make_ctx()
        view = _make_view()

        build_agent_context(ctx, view)

        mocks["agent.factory.LLMClient"].assert_called_once()
        assert ctx.services.llm is not None

    def test_tool_executor_is_set(self, monkeypatch: Any) -> None:
        mocks = _apply_patches(monkeypatch)
        ctx = _make_ctx()
        view = _make_view()

        build_agent_context(ctx, view)

        mocks["agent.factory.ToolExecutor"].assert_called_once()
        assert ctx.services.tools is not None

    def test_lifecycle_is_set(self, monkeypatch: Any) -> None:
        mocks = _apply_patches(monkeypatch)
        ctx = _make_ctx()
        view = _make_view()

        build_agent_context(ctx, view)

        mocks["agent.factory._ServerLifecycleRouter"].assert_called_once()
        assert ctx.services.lifecycle is not None

    def test_history_manager_is_set(self, monkeypatch: Any) -> None:
        mocks = _apply_patches(monkeypatch)
        ctx = _make_ctx()
        view = _make_view()

        build_agent_context(ctx, view)

        mocks["agent.factory.HistoryManager"].assert_called_once()
        assert ctx.services.hist_mgr is not None

    def test_memory_layer_not_set_when_disabled(self, monkeypatch: Any) -> None:
        # use_memory_layer=False（既定）: factory は memory services を構築しない
        _apply_patches(monkeypatch)
        ctx = _make_ctx(use_memory_layer=False)
        view = _make_view()

        build_agent_context(ctx, view)

        assert ctx.cfg.memory.use_memory_layer is False

    def test_build_agent_context_has_health_registry(self, monkeypatch: Any) -> None:
        _apply_patches(monkeypatch)
        ctx = _make_ctx()
        view = _make_view()
        build_agent_context(ctx, view)
        assert ctx.services.health_registry is not None
        assert isinstance(ctx.services.health_registry, McpServerHealthRegistry)

    def test_health_registry_shared_between_tool_executor_and_services(
        self, monkeypatch: Any
    ) -> None:
        mocks = _apply_patches(monkeypatch)
        ctx = _make_ctx()
        view = _make_view()
        build_agent_context(ctx, view)
        executor_call = mocks["agent.factory.ToolExecutor"].call_args
        assert executor_call.kwargs["health_registry"] is ctx.services.health_registry
        assert isinstance(ctx.services.health_registry, McpServerHealthRegistry)

    def test_health_state_shared_via_registry(self, monkeypatch: Any) -> None:
        _apply_patches(monkeypatch)
        ctx = _make_ctx()
        view = _make_view()
        build_agent_context(ctx, view)
        registry = ctx.services.health_registry
        assert isinstance(registry, McpServerHealthRegistry)
        assert registry.get_state("test_server") == McpServerHealthState.HEALTHY
        for _ in range(3):
            registry.record_failure("test_server")
        assert registry.get_state("test_server") != McpServerHealthState.HEALTHY

    def test_job_registry_is_constructed_and_injected(self, monkeypatch: Any) -> None:
        # REQ-001/REQ-005: the factory builds the registry and the context receives it
        _apply_patches(monkeypatch)
        ctx = _make_ctx()
        view = _make_view()
        build_agent_context(ctx, view)
        assert isinstance(ctx.services.job_registry, MaintenanceJobRegistry)

    def test_job_registry_has_one_owner_per_context(self, monkeypatch: Any) -> None:
        # Two contexts are two processes' worth of state: each gets its own registry,
        # so the one-writer-per-store guard is not shared between them.
        _apply_patches(monkeypatch)
        view = _make_view()
        first = _make_ctx()
        second = _make_ctx()
        build_agent_context(first, view)
        build_agent_context(second, view)
        assert first.services.job_registry is not second.services.job_registry

    def test_on_llm_usage_callback_accumulates_tokens(self, monkeypatch: Any) -> None:
        # _on_llm_usage コールバックが stat_input/output_tokens を正しく蓄積すること
        mocks = _apply_patches(monkeypatch)
        ctx = _make_ctx()
        view = _make_view()
        ctx.stats.stat_input_tokens = None
        ctx.stats.stat_output_tokens = None

        # LLMClient のコンストラクタに渡された on_usage コールバックを取り出して直接呼ぶ
        build_agent_context(ctx, view)
        llm_client_call_kwargs = mocks["agent.factory.LLMClient"].call_args.kwargs
        on_usage = llm_client_call_kwargs["on_usage"]

        on_usage(100, 50)
        assert ctx.stats.stat_input_tokens == 100
        assert ctx.stats.stat_output_tokens == 50

        on_usage(200, 80)
        assert ctx.stats.stat_input_tokens == 300
        assert ctx.stats.stat_output_tokens == 130

    def test_hook_called_with_client_before_later_builders(
        self, monkeypatch: Any
    ) -> None:
        # The on_client_created hook fires with the freshly constructed client
        # before LLMClient and ToolExecutor are built (REQ-001).
        order: list[str] = []
        client = MagicMock(name="created_http_client")

        mocks = _apply_patches(monkeypatch)
        mocks["agent.factory.httpx.AsyncClient"].side_effect = lambda *args, **kwargs: (
            order.append("AsyncClient"),
            client,
        )[1]
        mocks["agent.factory.LLMClient"].side_effect = lambda *args, **kwargs: (
            order.append("LLMClient"),
            MagicMock(),
        )[1]
        mocks["agent.factory.ToolExecutor"].side_effect = lambda *args, **kwargs: (
            order.append("ToolExecutor"),
            MagicMock(),
        )[1]

        hook = MagicMock()
        ctx = _make_ctx()
        view = _make_view()

        build_agent_context(ctx, view, on_client_created=hook)

        hook.assert_called_once_with(client)
        assert order.index("AsyncClient") < order.index("LLMClient")
        assert order.index("LLMClient") < order.index("ToolExecutor")

    def test_later_builder_failure_exposes_hooked_client(
        self, monkeypatch: Any
    ) -> None:
        # A builder failing after the client exists still surfaces the error to
        # the caller while the hook has already received the client (REQ-004).
        client = MagicMock(name="created_http_client")

        mocks = _apply_patches(monkeypatch)
        mocks["agent.factory.httpx.AsyncClient"].return_value = client
        mocks["agent.factory.ToolExecutor"].side_effect = RuntimeError("builder failed")

        hook = MagicMock()
        ctx = _make_ctx()
        view = _make_view()

        with pytest.raises(RuntimeError, match="builder failed"):
            build_agent_context(ctx, view, on_client_created=hook)

        hook.assert_called_once_with(client)


# ── init_tracer ───────────────────────────────────────────────────────────────


class TestInitTracer:
    def test_calls_build_tracer_with_cfg_fields(self, monkeypatch: Any) -> None:
        mock_build_tracer = MagicMock(return_value="mock_tracer")
        monkeypatch.setattr("agent.factory.build_tracer", mock_build_tracer)

        ctx = _make_ctx(otel_enabled=True)
        result = init_tracer(ctx)

        mock_build_tracer.assert_called_once_with(
            enabled=True,
            service_name="test-agent",
            otlp_endpoint="",
        )
        assert result == "mock_tracer"

    def test_otel_disabled_passes_false(self, monkeypatch: Any) -> None:
        mock_build_tracer = MagicMock(return_value="noop_tracer")
        monkeypatch.setattr("agent.factory.build_tracer", mock_build_tracer)

        ctx = _make_ctx(otel_enabled=False)
        result = init_tracer(ctx)

        mock_build_tracer.assert_called_once_with(
            enabled=False,
            service_name="test-agent",
            otlp_endpoint="",
        )
        assert result == "noop_tracer"


# ── _ServerLifecycleRouter shutdown guard ────────────────────────────────────


def _make_router(
    server_key: str = "srv",
) -> tuple[_ServerLifecycleRouter, _SubprocessLifecycleManager]:
    cfg = McpServerConfig(
        transport=TransportType.HTTP,
        url="http://localhost:9999",
        auth_token="test-token",
        startup_mode=StartupMode.SUBPROCESS,
        cmd=["echo", "hi"],
    )
    subprocess_mgr = _SubprocessLifecycleManager(
        server_configs={server_key: cfg},
        tool_executor=MagicMock(),
    )
    router = _ServerLifecycleRouter(
        server_configs={server_key: cfg},
        tool_executor=MagicMock(),
    )
    router._subprocess_mgr = subprocess_mgr
    subprocess_mgr._http_mgr = AsyncMock()
    subprocess_mgr._http_mgr._records = {}
    subprocess_mgr._http_mgr.iter_records = MagicMock(
        side_effect=lambda: iter(subprocess_mgr._http_mgr._records.items())
    )
    subprocess_mgr._http_mgr.shutdown_all = AsyncMock(return_value=[])
    return router, subprocess_mgr


class TestShutdownGuard:
    @pytest.mark.asyncio
    async def test_shutdown_guard_blocks_restart(self) -> None:
        router, _ = _make_router()
        await router.shutdown_all()
        with pytest.raises(RestartSuppressedError):
            await router.restart("srv")
        router._subprocess_mgr._http_mgr.restart.assert_not_called()

    @pytest.mark.asyncio
    async def test_shutdown_guard_blocks_ensure_ready(self) -> None:
        router, _ = _make_router()
        await router.shutdown_all()
        with pytest.raises(EnsureSuppressedError):
            await router.ensure_ready("srv")
        router._subprocess_mgr._http_mgr.start.assert_not_called()

    @pytest.mark.asyncio
    async def test_repeated_shutdown_all_is_idempotent(self) -> None:
        router, _ = _make_router()
        await router.shutdown_all()
        await router.shutdown_all()

    @pytest.mark.asyncio
    async def test_shutdown_guard_restart_emits_warning(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        router, _ = _make_router()
        await router.shutdown_all()
        with (
            caplog.at_level(logging.WARNING, logger="agent.lifecycle_router"),
            pytest.raises(RestartSuppressedError),
        ):
            await router.restart("srv")
        assert any("shutting down" in r.message for r in caplog.records)
        assert any(r.levelno == logging.WARNING for r in caplog.records)


# ── ensure_ready() auto-start behavior ───────────────────────────────────────


def _make_router_with_mock_mgr(
    startup_mode: StartupMode = StartupMode.SUBPROCESS,
    verify_running_result: bool = False,
) -> tuple[_ServerLifecycleRouter, AsyncMock]:
    cfg = McpServerConfig(
        transport=TransportType.HTTP,
        url="http://localhost:9999",
        auth_token="test-token",
        startup_mode=startup_mode,
        cmd=["echo", "hi"],
    )
    router = _ServerLifecycleRouter(
        server_configs={"srv": cfg},
        tool_executor=MagicMock(),
    )
    mock_mgr = AsyncMock()
    mock_mgr.verify_running = MagicMock(return_value=verify_running_result)
    mock_mgr._records = {}
    mock_mgr.iter_records = MagicMock(
        side_effect=lambda: iter(mock_mgr._records.items())
    )
    router._subprocess_mgr._http_mgr = mock_mgr
    return router, mock_mgr


class TestLifecycleShutdownSurfaceAcceptsBudget:
    """REQ-010: the lifecycle surface the factory assembles accepts the shutdown budget.

    The factory wires `_ServerLifecycleRouter` as `ctx.services.lifecycle`, and the
    shutdown sequence calls it with the budget. The doubles other files use cannot prove
    the real surface has that parameter, so it is asserted here against the real classes.
    """

    @pytest.mark.parametrize(
        "lifecycle_class",
        [_ServerLifecycleRouter, _SubprocessLifecycleManager, LifecycleManagerProtocol],
    )
    def test_shutdown_all_declares_an_optional_budget(
        self, lifecycle_class: Any
    ) -> None:
        param = inspect.signature(lifecycle_class.shutdown_all).parameters["budget"]
        assert param.kind is inspect.Parameter.KEYWORD_ONLY
        assert param.default is None

    @pytest.mark.asyncio
    async def test_assembled_router_forwards_the_budget_it_is_given(self) -> None:
        """Acceptance only: the behavior behind it is covered by the lifecycle tests."""
        router, subprocess_mgr = _make_router()
        subprocess_mgr._http_mgr.shutdown_all.return_value = []
        budget = ShutdownBudget(total_seconds=15.0)
        budget.arm()

        unconfirmed = await router.shutdown_all(budget=budget)

        subprocess_mgr._http_mgr.shutdown_all.assert_awaited_once_with(budget=budget)
        assert unconfirmed == []


class TestTerminatorConfirmWindowWiring:
    """REQ-002: the configured confirm window reaches the process terminator.

    The factory is the only place that reads AgentConfig, so it injects the
    terminator; the router and the manager keep their own defaults when none is given.
    """

    def test_router_forwards_an_injected_terminator_to_the_manager(self) -> None:
        terminator = ProcessTerminator(kill_confirm_timeout_sec=3.0)
        router = _ServerLifecycleRouter(
            server_configs={}, tool_executor=MagicMock(), process_terminator=terminator
        )
        assert router._subprocess_mgr._http_mgr._process_terminator is terminator

    def test_router_without_an_injection_keeps_the_terminator_default(self) -> None:
        router = _ServerLifecycleRouter(server_configs={}, tool_executor=MagicMock())
        manager_terminator = router._subprocess_mgr._http_mgr._process_terminator
        assert manager_terminator._kill_confirm_timeout_sec == 2.0

    def test_build_tool_executor_injects_the_configured_confirm_window(self) -> None:
        ctx = _make_ctx()
        ctx.cfg.shutdown_termination_confirm_seconds = 7.5
        result = _build_tool_executor(ctx, MagicMock())
        terminator = result.lifecycle._subprocess_mgr._http_mgr._process_terminator
        assert terminator._kill_confirm_timeout_sec == 7.5


class TestEnsureReadyAutoStart:
    @pytest.mark.asyncio
    async def test_ensure_ready_starts_when_not_running(self) -> None:
        router, mock_mgr = _make_router_with_mock_mgr(verify_running_result=False)
        await router.ensure_ready("srv")
        mock_mgr.start.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_ensure_ready_skips_start_when_running(self) -> None:
        router, mock_mgr = _make_router_with_mock_mgr(verify_running_result=True)
        await router.ensure_ready("srv")
        mock_mgr.start.assert_not_called()

    @pytest.mark.asyncio
    async def test_ensure_ready_skips_persistent_mode(self) -> None:
        router, mock_mgr = _make_router_with_mock_mgr(
            startup_mode=StartupMode.PERSISTENT
        )
        await router.ensure_ready("srv")
        mock_mgr.start.assert_not_called()
        mock_mgr.verify_running.assert_not_called()

    @pytest.mark.asyncio
    async def test_ensure_ready_unknown_key_no_error(self) -> None:
        router, mock_mgr = _make_router_with_mock_mgr()
        await router.ensure_ready("unknown_key")
        mock_mgr.start.assert_not_called()

    @pytest.mark.asyncio
    async def test_ensure_ready_respects_shutdown_guard(self) -> None:
        router, mock_mgr = _make_router_with_mock_mgr(verify_running_result=False)
        router._shutting_down = True
        with pytest.raises(EnsureSuppressedError):
            await router.ensure_ready("srv")
        mock_mgr.start.assert_not_called()


# ── H-9: LifecycleState tracking ─────────────────────────────────────────────


class TestLifecycleStateTracking:
    @pytest.mark.asyncio
    async def test_state_running_after_start(self) -> None:
        router, _ = _make_router()
        cfg = router._server_configs["srv"]
        await router.start_http_subprocess("srv", cfg)
        assert router.get_transport_state("srv") == LifecycleState.RUNNING

    @pytest.mark.asyncio
    async def test_state_failed_when_start_raises(self) -> None:
        router, _ = _make_router()
        router._subprocess_mgr._http_mgr.start.side_effect = RuntimeError(
            "startup error"
        )
        cfg = router._server_configs["srv"]
        with pytest.raises(RuntimeError):
            await router.start_http_subprocess("srv", cfg)
        assert router.get_transport_state("srv") == LifecycleState.FAILED

    @pytest.mark.asyncio
    async def test_state_running_after_restart(self) -> None:
        router, _ = _make_router()
        await router.restart("srv")
        assert router.get_transport_state("srv") == LifecycleState.RUNNING

    @pytest.mark.asyncio
    async def test_state_stopped_after_shutdown(self) -> None:
        router, _ = _make_router()
        await router.shutdown_all()
        assert router.get_transport_state("srv") == LifecycleState.STOPPED

    def test_state_unknown_for_unknown_key(self) -> None:
        router, _ = _make_router()
        assert router.get_transport_state("nonexistent") == LifecycleState.UNKNOWN

    @pytest.mark.asyncio
    async def test_state_starting_before_start_completes(self) -> None:
        router, _ = _make_router()
        states_during_start: list[LifecycleState] = []

        async def capture_state_start(
            server_key: str,
            cfg: McpServerConfig,
            shutdown_event: asyncio.Event | None = None,
        ) -> None:
            states_during_start.append(router.get_transport_state(server_key))

        router._subprocess_mgr._http_mgr.start.side_effect = capture_state_start
        cfg = router._server_configs["srv"]

        await router.start_http_subprocess("srv", cfg)

        assert LifecycleState.STARTING in states_during_start
        assert router.get_transport_state("srv") == LifecycleState.RUNNING

    @pytest.mark.asyncio
    async def test_first_time_server_initialization_logs_info(self) -> None:
        """First-time server initialization emits an INFO-level log."""
        router, _ = _make_router()
        cfg = router._server_configs["srv"]

        with patch.object(_logger, "info") as mock_info:
            await router.start_http_subprocess("srv", cfg)

        # The first call should be the INFO-level initialization log
        init_call = mock_info.call_args_list[0]
        assert "initializing state" in str(init_call).lower()
        assert "srv" in str(init_call)


# ── _ServerLifecycleRouter.get_subprocess_server_configs ──────────────────────


def _make_lifecycle_router(
    configs: dict[str, McpServerConfig] | None = None,
) -> _ServerLifecycleRouter:
    if configs is None:
        configs = {}
    return _ServerLifecycleRouter(
        server_configs=configs,
        tool_executor=MagicMock(),
    )


class TestGetSubprocessServerConfigs:
    """Tests for _ServerLifecycleRouter.get_subprocess_server_configs()."""

    def test_returns_empty_when_no_servers(self) -> None:
        router = _make_lifecycle_router()
        result = router.get_subprocess_server_configs()
        assert result == []

    def test_returns_http_subprocess_servers_only(self) -> None:
        router = _make_lifecycle_router(
            {
                "subprocess": McpServerConfig(
                    transport=TransportType.HTTP,
                    url="http://127.0.0.1:1111",
                    startup_mode=StartupMode.SUBPROCESS,
                    cmd=["echo", "test"],
                    auth_token="test-token",
                ),
                "persistent": McpServerConfig(
                    transport=TransportType.HTTP,
                    url="http://127.0.0.1:8888",
                    startup_mode=StartupMode.PERSISTENT,
                    auth_token="test-token",
                ),
            }
        )
        result = router.get_subprocess_server_configs()
        assert len(result) == 1
        key, cfg = result[0]
        assert key == "subprocess"
        assert cfg.transport == TransportType.HTTP
        assert cfg.startup_mode == StartupMode.SUBPROCESS

    def test_returns_multiple_http_subprocess_servers(self) -> None:
        router = _make_lifecycle_router(
            {
                "web": McpServerConfig(
                    transport=TransportType.HTTP,
                    url="http://127.0.0.1:2222",
                    startup_mode=StartupMode.SUBPROCESS,
                    cmd=["python", "-m", "mcp.server.stdio"],
                    auth_token="test-token",
                ),
                "shell": McpServerConfig(
                    transport=TransportType.HTTP,
                    url="http://127.0.0.1:3333",
                    startup_mode=StartupMode.SUBPROCESS,
                    cmd=["python", "-m", "mcp.server.stdio"],
                    auth_token="test-token",
                ),
            }
        )
        result = router.get_subprocess_server_configs()
        keys = {k for k, _ in result}
        assert keys == {"web", "shell"}


# ── Path C migration characterization: guards, transitions, delegations ──────


class TestRouterInvalidTransitionLogging:
    """_set_state logs and leaves the state unchanged on a rejected transition."""

    def test_set_state_logs_warning_and_keeps_state_on_invalid_transition(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        router, _ = _make_router()
        router._states["srv"] = LifecycleState.STOPPED

        with caplog.at_level(logging.WARNING, logger="agent.lifecycle_router"):
            router._set_state("srv", LifecycleState.STOPPING)

        assert any("invalid state transition" in r.message for r in caplog.records)
        assert router._states["srv"] == LifecycleState.STOPPED


class TestRouterAppUnhealthyPath:
    """ensure_ready() restarts an OS-alive but app-unhealthy subprocess server."""

    @pytest.mark.asyncio
    async def test_ensure_ready_restarts_when_os_alive_but_app_unhealthy(self) -> None:
        router, mock_mgr = _make_router_with_mock_mgr(verify_running_result=True)
        mock_mgr.verify_running_async = AsyncMock(return_value=False)

        await router.ensure_ready("srv")

        mock_mgr.restart.assert_awaited_once_with("srv", router._server_configs["srv"])

    @pytest.mark.asyncio
    async def test_ensure_ready_does_not_restart_when_app_healthy(self) -> None:
        router, mock_mgr = _make_router_with_mock_mgr(verify_running_result=True)
        mock_mgr.verify_running_async = AsyncMock(return_value=True)

        await router.ensure_ready("srv")

        mock_mgr.restart.assert_not_called()


class TestRouterPostShutdownGuards:
    """start_http_subprocess() and shutdown_idle() are inert once shutdown started."""

    @pytest.mark.asyncio
    async def test_start_http_subprocess_raises_after_shutdown_all(self) -> None:
        router, subprocess_mgr = _make_router()
        await router.shutdown_all()
        cfg = router._server_configs["srv"]

        with pytest.raises(StartSuppressedError):
            await router.start_http_subprocess("srv", cfg)

        subprocess_mgr._http_mgr.start.assert_not_called()

    @pytest.mark.asyncio
    async def test_shutdown_idle_after_shutdown_all_performs_no_extra_shutdown(
        self,
    ) -> None:
        router, subprocess_mgr = _make_router()
        await router.shutdown_all()

        await router.shutdown_idle()

        subprocess_mgr._http_mgr.shutdown_all.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_shutdown_idle_without_shutdown_all_is_noop(self) -> None:
        router, subprocess_mgr = _make_router()

        await router.shutdown_idle()

        subprocess_mgr._http_mgr.shutdown_all.assert_not_called()


class TestRouterCleanupDelegation:
    """cleanup_server_resources() delegates through the subprocess manager."""

    def test_cleanup_server_resources_delegates_to_http_manager(self) -> None:
        router, subprocess_mgr = _make_router()
        cleanup = MagicMock(return_value="cleaned srv")
        subprocess_mgr._http_mgr.cleanup_server_resources = cleanup

        assert router.cleanup_server_resources("srv") == "cleaned srv"
        cleanup.assert_called_once_with("srv")


# ── plain-REPL intent store wiring (mcpdl001 REQ-007) ────────────────────────


class TestMemoryServicesWiring:
    """`build_agent_context` constructs the Episodic Memory facade only when enabled."""

    @staticmethod
    def _enable_memory(ctx: Any, *, url: str = "http://localhost:8081/embed") -> None:
        ctx.cfg.memory.use_memory_layer = True
        ctx.cfg.memory.memory_embed_url = url
        ctx.cfg.memory.memory_embed_enabled = True
        ctx.cfg.memory.memory_embed_timeout_sec = 3.5
        ctx.cfg.memory.memory_local_only = False
        ctx.cfg.memory.memory_max_inject_episodic = 4
        ctx.cfg.memory.memory_max_content_chars = 300
        ctx.cfg.memory.memory_max_events_per_session = 25
        ctx.cfg.memory.memory_dedup_threshold = 0.2
        ctx.cfg.memory.memory_fts_limit = 80
        ctx.cfg.memory.memory_rrf_k = 70
        ctx.cfg.memory.memory_recency_days = 9.0

    def test_memory_is_none_when_disabled(self, monkeypatch: Any) -> None:
        _apply_patches(monkeypatch)
        ctx = _make_ctx(use_memory_layer=False)

        build_agent_context(ctx, _make_view())

        assert ctx.services.memory is None

    def test_memory_is_a_facade_when_enabled(self, monkeypatch: Any) -> None:
        from agent.memory.services import MemoryServices

        _apply_patches(monkeypatch)
        monkeypatch.setattr(
            "agent.factory.get_repo_info",
            lambda: RepoInfoResult(success=True, data={"branch": "feat-x"}),
        )
        ctx = _make_ctx()
        self._enable_memory(ctx)

        build_agent_context(ctx, _make_view())

        assert isinstance(ctx.services.memory, MemoryServices)
        assert ctx.services.memory.injection._branch == "feat-x"
        assert ctx.services.memory.ingestion._branch == "feat-x"
        assert ctx.services.memory.ingestion._repo == ""

    def test_embedding_client_receives_the_memory_configuration(
        self, monkeypatch: Any
    ) -> None:
        _apply_patches(monkeypatch)
        monkeypatch.setattr(
            "agent.factory.get_repo_info",
            lambda: RepoInfoResult(success=False),
        )
        ctx = _make_ctx()
        self._enable_memory(ctx)

        build_agent_context(ctx, _make_view())

        client = ctx.services.memory.embedding_client
        assert client is not None
        status = client.get_status()
        assert status.enabled is True
        assert client._config.embed_url.startswith("http://localhost:8081")
        assert client._config.timeout == 3.5
        assert client._config.local_only is False

    def test_configured_values_reach_the_memory_components(
        self, monkeypatch: Any
    ) -> None:
        """Each retained `MemoryConfig` key changes what the constructed layer does."""
        _apply_patches(monkeypatch)
        monkeypatch.setattr(
            "agent.factory.get_repo_info",
            lambda: RepoInfoResult(success=False),
        )
        ctx = _make_ctx()
        self._enable_memory(ctx)

        build_agent_context(ctx, _make_view())

        memory = ctx.services.memory
        injection_policy = memory.injection._policy
        assert injection_policy.max_episodic == 4
        assert injection_policy.max_snippet_length == 300
        ingestion = memory.ingestion
        assert ingestion._max_content_chars == 300
        assert ingestion._extraction_policy.max_events_per_session == 25
        assert ingestion._extraction_policy.max_entries == 25
        assert ingestion._dedup_policy.threshold == 0.2
        fts = memory.retriever._fts
        assert fts._fts_limit == 80
        assert fts._recency_days == 9.0
        assert memory.retriever._rrf_k == 70

    def test_local_only_rejects_a_non_local_url(self, monkeypatch: Any) -> None:
        _apply_patches(monkeypatch)
        ctx = _make_ctx()
        self._enable_memory(ctx, url="http://embed.example.com/embed")
        ctx.cfg.memory.memory_local_only = True

        with pytest.raises(ValueError, match="memory_local_only"):
            build_agent_context(ctx, _make_view())

    def test_branch_resolution_success(self, monkeypatch: Any) -> None:
        monkeypatch.setattr(
            "agent.factory.get_repo_info",
            lambda: RepoInfoResult(success=True, data={"branch": "master"}),
        )
        assert _resolve_branch_for_memory() == "master"

    def test_branch_resolution_detached_head_is_global_scope(
        self, monkeypatch: Any
    ) -> None:
        monkeypatch.setattr(
            "agent.factory.get_repo_info",
            lambda: RepoInfoResult(success=True, data={"branch": "HEAD (detached)"}),
        )
        assert _resolve_branch_for_memory() == ""

    def test_branch_resolution_failure_is_global_scope(self, monkeypatch: Any) -> None:
        monkeypatch.setattr(
            "agent.factory.get_repo_info",
            lambda: RepoInfoResult(
                success=False, failure_reason=FailureReason.NOT_A_GIT_REPO
            ),
        )
        assert _resolve_branch_for_memory() == ""


class TestPlainReplIntentStoreWiring:
    """build_agent_context wires a session-scoped StateStore recorder so
    plain-REPL side-effecting calls have a durable intent row (AC-5)."""

    def test_recorder_and_pseudo_task_id_are_wired(self, monkeypatch: Any) -> None:
        _apply_patches(monkeypatch)
        store_cls = MagicMock(name="StateStore")
        monkeypatch.setattr("agent.factory.StateStore", store_cls)
        ctx = _make_ctx()
        # The MagicMock context auto-creates non-None workflow fields; the real
        # startup state is unwired, so pin the unwired shape explicitly.
        ctx.workflow.tool_call_recorder = None
        ctx.workflow.current_task_id = None

        build_agent_context(ctx, _make_view())

        # StateStore takes the typed configuration from the process that owns it, so the
        # recorder is constructed with the context's DbConfig.
        store_cls.assert_called_once_with(db_config=ctx.cfg.db)
        assert ctx.workflow.tool_call_recorder is store_cls.return_value
        assert str(ctx.workflow.current_task_id).startswith("repl-session-")
        # Close hook reaches ResourceShutdownCoordinator through AppServices.
        assert ctx.services.session_intent_close is store_cls.return_value.close

    def test_existing_recorder_is_not_overwritten(self, monkeypatch: Any) -> None:
        """Idempotency detail: only set the recorder while it is still None."""
        _apply_patches(monkeypatch)
        store_cls = MagicMock(name="StateStore")
        monkeypatch.setattr("agent.factory.StateStore", store_cls)
        ctx = _make_ctx()
        sentinel = MagicMock(name="existing-recorder")
        ctx.workflow.tool_call_recorder = sentinel

        build_agent_context(ctx, _make_view())

        store_cls.assert_not_called()
        assert ctx.workflow.tool_call_recorder is sentinel
        assert ctx.services.session_intent_close is None

    def test_store_construction_failure_surfaces(self, monkeypatch: Any) -> None:
        """Fail-closed: a recorder construction failure is raised here, not
        swallowed — the call is then denied at execution time via tool_runner."""
        _apply_patches(monkeypatch)
        store_cls = MagicMock(name="StateStore", side_effect=OSError("db down"))
        monkeypatch.setattr("agent.factory.StateStore", store_cls)
        ctx = _make_ctx()
        ctx.workflow.tool_call_recorder = None
        ctx.workflow.current_task_id = None

        with pytest.raises(OSError, match="db down"):
            build_agent_context(ctx, _make_view())
        assert ctx.workflow.tool_call_recorder is None
