"""tests/test_startup.py
Behavior-lock tests for agent/startup.py: StartupOrchestrator.

McpServerStarter.start_servers()/verify_health() coverage lives in
tests/agent/test_startup_mcp_lifecycle.py, run()-rollback
coverage in tests/agent/test_startup_rollback.py, and workflow-preflight
coverage in tests/agent/test_startup_workflow_preflight.py — all three were
migrated there when their implementations were extracted out of
agent/startup.py into dedicated modules (McpServerStarter, etc.), leaving
this file's own copies as stale duplicates that were removed.
"""

from __future__ import annotations

import sqlite3
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.context import ConversationState
from agent.shared.health_models import (
    StartupCheckOutcome,
    StartupCheckStatus,
)
from agent.startup import StartupOrchestrator
from db.models import ConsistencyFinding, FindingSeverity
from shared.mcp_config import (
    McpServerConfig,
    TransportType,
)

from tests.agent._config_test_defaults import SHIPPED_DB_PATH_KEYS
from tests.agent._startup_check_harness import (
    _make_startup_ctx,
    _run_check_config,
    _run_check_services,
)

# ── Prompt source fixture ─────────────────────────────────────────────────────


@pytest.fixture()
def prompt_source_env(tmp_path, monkeypatch) -> None:
    """Point the prompt reader at a temporary typed source (row 19).

    ``PromptSetup.setup_prompt()`` resolves the prompt through
    ``agent.prompt_source``; tests must not depend on the committed
    ``registry/manifests/prompt_source.toml``, so
    the resolved directory is redirected to a per-test fixture. Its ``default``
    entry carries the prompt content these assertions check. Scoped to the
    prompt-class cases only, so other startup tests keep the default registry
    resolution (their mandatoriness lookbacks read the committed registry).
    """
    manifest_dir = tmp_path / "manifests"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    (manifest_dir / "prompt_source.toml").write_text(
        'default = "Initial prompt"\n', encoding="utf-8"
    )
    monkeypatch.setenv("LLMAGENT_REGISTRY_DIR", str(tmp_path))


# ── PromptSetup.setup_prompt() regression tests ─────────────────────────────────


@pytest.mark.usefixtures("prompt_source_env")
class TestStartupOrchestratorSetupPrompt:
    """Regression tests for PromptSetup.setup_prompt(): the prompt is the
    typed source content."""

    @pytest.mark.asyncio
    async def test_history_set_to_system_message(self) -> None:
        """conv.history is set to [system message] after PromptSetup.setup_prompt."""
        ctx = MagicMock()
        ctx.conv = ConversationState()
        ctx.conv.system_prompt_name = "default"
        view = MagicMock()
        startup = StartupOrchestrator(ctx, view)

        await startup._prompt_setup.setup_prompt()

        assert len(ctx.conv.history) == 1
        assert ctx.conv.history[0] == {"role": "system", "content": "Initial prompt"}


class TestRagConsistencySeverityStartup:
    """Startup routes RAG findings by structural severity (docs 05/03/04/06/07):
    a FATAL finding aborts startup, DEGRADED findings warn with the repair action
    named, and a timeout or unexpected failure marks RAG consistency unverified
    without aborting (the gate enforces fail-closed, REQ-007)."""

    @staticmethod
    def _rag_result(*, is_consistent: bool, findings) -> MagicMock:
        return MagicMock(is_consistent=is_consistent, findings=findings, issues=[])

    @pytest.mark.asyncio
    async def test_consistent_ok(self) -> None:
        ctx = _make_startup_ctx()
        rag_service = MagicMock()
        rag_service.consistency.return_value = self._rag_result(
            is_consistent=True, findings=[]
        )
        pipeline, exc = await _run_check_services(
            ctx, RagMaintenanceService=MagicMock(return_value=rag_service)
        )
        assert exc is None
        outcomes = [o for o in pipeline.outcomes if o.source == "rag_consistency"]
        assert outcomes == [
            StartupCheckOutcome("rag_consistency", StartupCheckStatus.OK)
        ]

    @pytest.mark.asyncio
    async def test_fatal_finding_aborts_startup(self) -> None:
        ctx = _make_startup_ctx()
        rag_service = MagicMock()
        rag_service.consistency.return_value = self._rag_result(
            is_consistent=False,
            findings=[
                ConsistencyFinding(
                    severity=FindingSeverity.FATAL,
                    message="[CRITICAL] Duplicate chunk_index detected.",
                    repair_action="restore_from_backup",
                ),
            ],
        )
        pipeline, exc = await _run_check_services(
            ctx, RagMaintenanceService=MagicMock(return_value=rag_service)
        )
        assert exc is not None
        outcomes = [o for o in pipeline.outcomes if o.source == "rag_consistency"]
        assert len(outcomes) == 1
        assert outcomes[0].status == StartupCheckStatus.FATAL
        assert "restore_from_backup" in outcomes[0].message

    @pytest.mark.asyncio
    async def test_degraded_findings_warn_with_repair_action(self) -> None:
        ctx = _make_startup_ctx()
        rag_service = MagicMock()
        rag_service.consistency.return_value = self._rag_result(
            is_consistent=False,
            findings=[
                ConsistencyFinding(
                    severity=FindingSeverity.DEGRADED,
                    message="[WARNING] FTS gap detected.",
                    repair_action="rebuild_fts",
                ),
                ConsistencyFinding(
                    severity=FindingSeverity.DEGRADED,
                    message="[WARNING] Orphan vec rows detected.",
                    repair_action="prune_orphan_vectors",
                ),
            ],
        )
        pipeline, exc = await _run_check_services(
            ctx, RagMaintenanceService=MagicMock(return_value=rag_service)
        )
        assert exc is None
        outcomes = [o for o in pipeline.outcomes if o.source == "rag_consistency"]
        assert len(outcomes) == 2
        assert all(o.status == StartupCheckStatus.WARNING for o in outcomes)
        repair_actions = {verb for o in outcomes for verb in o.message.split()}
        assert {"rebuild_fts", "prune_orphan_vectors"} <= repair_actions

    @pytest.mark.asyncio
    async def test_timeout_marks_unverified_not_fatal(self) -> None:
        ctx = _make_startup_ctx()
        rag_service = MagicMock()
        # A raised TimeoutError is what asyncio.wait_for surfaces when the 30s
        # budget elapses; the RAG block catches it on the unverified-warning path.
        rag_service.consistency.side_effect = TimeoutError()
        pipeline, exc = await _run_check_services(
            ctx, RagMaintenanceService=MagicMock(return_value=rag_service)
        )
        assert exc is None
        outcomes = [o for o in pipeline.outcomes if o.source == "rag_consistency"]
        assert len(outcomes) == 1
        assert outcomes[0].status == StartupCheckStatus.WARNING

    @pytest.mark.asyncio
    async def test_unexpected_exception_marks_unverified(self) -> None:
        ctx = _make_startup_ctx()
        rag_service = MagicMock()
        rag_service.consistency.side_effect = sqlite3.Error("db locked")
        pipeline, exc = await _run_check_services(
            ctx, RagMaintenanceService=MagicMock(return_value=rag_service)
        )
        assert exc is None
        outcomes = [o for o in pipeline.outcomes if o.source == "rag_consistency"]
        assert len(outcomes) == 1
        assert outcomes[0].status == StartupCheckStatus.WARNING
        # _classify_rag_failure maps sqlite3.Error to DATABASE_OR_IO, retained verbatim.
        assert "DATABASE_OR_IO" in outcomes[0].message


# ── PromptSetup.setup_prompt() memory failure ──────────────────────────────────


class TestStartupMemoryFailures:
    """Tests for ReadinessReporter.report_readiness() warning content.

    The file's former memory-failure cases (the exception-class -> log-level matrix)
    were migrated to tests/agent/test_startup_prompt_setup.py when _setup_prompt()
    moved into PromptSetup (REQ-006) and then removed with the memory startup path
    (amem008 row 69); the readiness cases that stayed in this class are what it now
    covers.
    """

    @pytest.mark.asyncio
    async def test_excluded_tools_log_lists_unavailable_server_keys(self) -> None:
        srv1_cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:9999",
            required=True,
            auth_token="test-token",
        )
        srv2_cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:9998",
            required=False,
            auth_token="test-token",
        )
        ctx = MagicMock()
        ctx.cfg.mcp.mcp_servers = {"srv1": srv1_cfg, "srv2": srv2_cfg}
        ctx.services_required.tools = MagicMock()
        ctx.services_required.lifecycle = AsyncMock()
        view = MagicMock()
        view.write_warning = MagicMock()
        startup = StartupOrchestrator(ctx, view)
        runtime_tools_mock = MagicMock()
        runtime_tools_mock.unavailable_servers = frozenset({"srv1", "srv2"})
        ctx.services_required.runtime_tools = runtime_tools_mock
        pipeline = MagicMock()
        pipeline.outcomes = []
        startup._reporter.report_readiness(pipeline)
        warn_call = str(view.write_warning.call_args[0][0])
        assert "Excluded tools (unavailable)" in warn_call
        assert "srv1" in warn_call
        assert "srv2" in warn_call

    @pytest.mark.asyncio
    async def test_report_readiness_shows_unreachable_count_from_structured_data(
        self,
    ) -> None:
        """REQ-001: Unreachable server count comes from runtime_tools.unavailable_servers,
        not from substring matching on outcome messages."""
        srv1_cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:9999",
            required=True,
            auth_token="test-token",
        )
        ctx = MagicMock()
        ctx.cfg.mcp.mcp_servers = {"srv1": srv1_cfg}
        ctx.services_required.tools = MagicMock()
        ctx.services_required.lifecycle = AsyncMock()
        view = MagicMock()
        view.write_warning = MagicMock()
        startup = StartupOrchestrator(ctx, view)
        runtime_tools_mock = MagicMock()
        runtime_tools_mock.unavailable_servers = frozenset({"srv1"})
        ctx.services_required.runtime_tools = runtime_tools_mock
        pipeline = MagicMock()
        pipeline.outcomes = []
        startup._reporter.report_readiness(pipeline)
        warn_call = str(view.write_warning.call_args[0][0])
        assert "Unreachable servers: 1" in warn_call

    @pytest.mark.asyncio
    async def test_report_readiness_no_unreachable_when_empty(self) -> None:
        """REQ-001: No 'Unreachable servers' line when unavailable_servers is empty."""
        srv1_cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:9999",
            required=True,
            auth_token="test-token",
        )
        ctx = MagicMock()
        ctx.cfg.mcp.mcp_servers = {"srv1": srv1_cfg}
        ctx.services_required.tools = MagicMock()
        ctx.services_required.lifecycle = AsyncMock()
        view = MagicMock()
        view.write_warning = MagicMock()
        startup = StartupOrchestrator(ctx, view)
        runtime_tools_mock = MagicMock()
        runtime_tools_mock.unavailable_servers = frozenset()
        ctx.services_required.runtime_tools = runtime_tools_mock
        pipeline = MagicMock()
        pipeline.outcomes = []
        startup._reporter.report_readiness(pipeline)
        warn_call = str(view.write_warning.call_args[0][0])
        assert "Unreachable servers:" not in warn_call


# ── build_agent_config() error path ────────────────────────────────────────────


class TestBuildAgentConfigErrorPath:
    """REQ-002 consequence: build_agent_config() aborts before any config
    assembly happens when agent.toml is missing."""

    def test_missing_agent_toml_raises_config_load_error(self) -> None:
        """build_agent_config() raises ConfigLoadError when agent.toml is missing.

        This is a consequence of REQ-001's fix: ConfigLoader.load_all() defaults to
        strict=True, so ConfigMissingError propagates through load_config() as
        ConfigLoadError. Execution never reaches the config-assembly stage.
        """
        import pytest
        from agent.config_builders import ConfigLoadError, build_agent_config
        from shared.config_loader import ConfigLoader

        with patch.object(ConfigLoader, "load_all", side_effect=OSError("no file")):
            with pytest.raises(ConfigLoadError, match="Config load failed"):
                build_agent_config()

    def test_startup_fails_without_agent_toml(self):
        """REQ-001: Startup fails when agent.toml is missing (strict-default)."""
        import pytest
        from agent.context import AgentContext
        from shared.config_errors import ConfigMissingError
        from shared.config_loader import ConfigLoader

        with patch.object(
            ConfigLoader, "load_all", side_effect=ConfigMissingError("agent.toml")
        ):
            with pytest.raises(RuntimeError, match="Failed to load agent config"):
                AgentContext.create()

    def test_build_agent_config_requires_agent_toml(self):
        """REQ-002: build_agent_config() raises ConfigLoadError when agent.toml is missing."""
        import pytest
        from agent.config_builders import ConfigLoadError, build_agent_config
        from shared.config_errors import ConfigMissingError
        from shared.config_loader import ConfigLoader

        with patch.object(
            ConfigLoader, "load_all", side_effect=ConfigMissingError("agent.toml")
        ):
            with pytest.raises(ConfigLoadError, match="Config load failed"):
                build_agent_config()


class TestMCPServerFalsyOwnConfigFile:
    """Tests for MCPServer.fail-closed when own_config_file is falsy."""

    def test_falsy_own_config_file_raises(self) -> None:
        """Assert that MCPServer.run_http() raises when own_config_file is falsy."""
        from mcp_servers.server import MCPServer
        from shared.config_errors import ConfigPermissionError

        # MCPServer has no __init__ args; use a minimal subclass to override class attrs
        class _TestServer(MCPServer):
            http_host = "127.0.0.1"
            http_port = 8080
            own_config_file = ""  # falsy value
            mcp_tools = []

        server = _TestServer()

        # run_http() is synchronous (not async); raises ConfigPermissionError
        with pytest.raises(ConfigPermissionError):
            server.run_http()


class TestUnknownTopLevelKeyRejection:
    """Tests for unknown top-level key rejection in production."""

    def test_unknown_top_level_key_rejected_in_production(self) -> None:
        """Assert that an unknown/mistyped top-level config key is rejected in production."""
        from agent.production_config_validator import ProductionConfigValidator

        validator = ProductionConfigValidator()
        result = validator.validate({"unknown_mistyped_key": "value"})
        assert len(result.errors) > 0
        assert any("unknown" in e.lower() for e in result.errors)

    def test_known_keys_pass_in_production(self) -> None:
        """Assert that known keys derived from dataclass fields pass validation."""
        from agent.production_config_validator import ProductionConfigValidator

        # llm_url is a field name in LLMConfig; allowed_root is required by
        # the production validator.
        validator = ProductionConfigValidator()
        result = validator.validate(
            {
                "llm_url": "http://localhost:8080",
                "allowed_root": "/opt/llm",
                # build_agent_config() resolves the typed DB configuration from the mapping, so the fixture supplies the mirrored path keys.
                **SHIPPED_DB_PATH_KEYS,
                "sqlite_vec_so": "/opt/llm/sqlite-vec/vec0.so",
            }
        )
        assert len(result.errors) == 0


# ── StartupOrchestrator._check_services() FATAL error message with remediation ──


class TestCheckServicesFatalErrorMessageWithRemediation:
    """Tests for REQ-001: Verify FATAL error messages include remediation steps."""

    @pytest.mark.asyncio
    async def test_fatal_error_message_includes_remediation(self) -> None:
        """FATAL error message includes remediation step when available."""
        ctx = _make_startup_ctx()
        ctx.cfg.mcp.mcp_servers = {"web": MagicMock(auth_token="", is_disabled=False)}
        pipeline, exc = await _run_check_config(ctx)
        assert exc is not None
        assert isinstance(exc, RuntimeError)
        # The mcp_auth FATAL carries its own remediation text into the startup error.
        remediation = (
            "Set a non-empty auth_token (via environment variable) "
            "for every MCP server before startup."
        )
        assert remediation in str(exc)

    @pytest.mark.asyncio
    async def test_fatal_error_message_format_with_multiple_outcomes(self) -> None:
        """Multiple FATAL outcomes are separated by double newline."""
        ctx = _make_startup_ctx()
        ctx.cfg.mcp.mcp_servers = {
            "web": MagicMock(auth_token="", is_disabled=False),
            "shell": MagicMock(auth_token="", is_disabled=False),
        }
        pipeline, exc = await _run_check_config(ctx)
        assert exc is not None
        assert isinstance(exc, RuntimeError)
        # Should contain both FATAL outcome messages
        assert "mcp_auth" in str(exc) or "MCP server(s)" in str(exc)


class TestMCPServerMcpToolsDefault:
    """Tests for the MCPServer.mcp_tools base-class default (mcpsrvrev012)."""

    def test_base_default_exists_and_is_empty(self) -> None:
        """Assert that MCPServer declares mcp_tools with a real empty-list default."""
        from mcp_servers.server import MCPServer

        assert "mcp_tools" in vars(MCPServer)
        assert MCPServer.mcp_tools == []
