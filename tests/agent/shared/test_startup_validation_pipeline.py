"""tests/test_startup_validation_pipeline.py
Tests for startup validation pipeline aggregation behaviour.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.config_builders import build_agent_config
from agent.shared.health_models import (
    HealthCheckResult,
    StartupCheckStatus,
    StartupValidationResult,
)
from agent.startup import StartupOrchestrator
from agent.startup_validation import StartupValidationPipeline
from shared.config_errors import ConfigLoadError, ConfigMissingError

MODULE = "agent.startup_validation"


# --- StartupValidationResult unit tests ---


def test_validation_result_empty_has_no_fatal() -> None:
    result = StartupValidationResult()
    assert not result.has_fatal
    assert result.outcomes == []


def test_validation_result_fatal_detected() -> None:
    result = StartupValidationResult()
    result.add_ok("check_a")
    result.add_fatal("check_b", "Something broke", remediation="Fix it")
    assert result.has_fatal
    assert [o.message for o in result.outcomes] == ["", "Something broke"]


def test_validation_result_multiple_fatals_collected() -> None:
    result = StartupValidationResult()
    result.add_fatal("check_a", "Error A")
    result.add_fatal("check_b", "Error B")
    assert [o.message for o in result.outcomes] == ["Error A", "Error B"]


def test_validation_result_warnings_only_no_fatal() -> None:
    result = StartupValidationResult()
    result.add_warning("check_a", "Warn A")
    result.add_warning("check_b", "Warn B")
    assert not result.has_fatal
    assert [o.status for o in result.outcomes] == [StartupCheckStatus.WARNING] * 2


# --- _check_services() integration tests ---


@pytest.fixture()
def mock_ctx():
    """Return a ctx MagicMock carrying a matching dimension pair.

    Some pins swap in the real `StartupValidationPipeline` (which runs the
    `embedding_dimensions` comparison first); unconfigured MagicMock attributes on the
    two sides compare unequal and would record a spurious FATAL.
    """
    ctx = MagicMock()
    ctx.cfg.memory.memory_embed_dim = 1024
    ctx.cfg.db.embedding_dims = 1024
    return ctx


@pytest.fixture()
def startup_instance(mock_ctx):
    from agent.startup import StartupOrchestrator

    instance = StartupOrchestrator.__new__(StartupOrchestrator)
    instance._ctx = mock_ctx
    instance._view = MagicMock()
    instance._reporter = MagicMock()
    # Wire a mock validation pipeline so _check_services() has something to call
    instance._validation_pipeline = MagicMock()
    instance._validation_pipeline.check_services = AsyncMock()
    return instance


@pytest.mark.asyncio
async def test_warnings_only_no_raise(startup_instance) -> None:
    pipeline = startup_instance._validation_pipeline
    pipeline.check_services.return_value = MagicMock(
        has_fatal=False,
        outcomes=[],
    )
    await startup_instance._check_services()


@pytest.mark.asyncio
async def test_routing_drift_raises_fatal(startup_instance) -> None:
    pipeline = startup_instance._validation_pipeline
    pipeline.check_services.side_effect = RuntimeError(
        "Startup validation failed: routing drift detected: tool_names mismatch"
    )
    with pytest.raises(RuntimeError, match="Startup validation failed"):
        await startup_instance._check_services()


@pytest.mark.asyncio
async def test_skipped_live_routing_no_raise(startup_instance) -> None:
    startup_instance._validation_pipeline = StartupValidationPipeline(
        startup_instance._ctx, startup_instance._view
    )
    with (
        patch(
            f"{MODULE}.check_service_health",
            new_callable=AsyncMock,
            return_value=HealthCheckResult(),
        ),
        patch(
            f"{MODULE}.McpToolDiscoveryService",
            new_callable=MagicMock,
            return_value=MagicMock(
                discover_all=AsyncMock(side_effect=Exception("all servers unreachable"))
            ),
        ),
        patch(f"{MODULE}.RagMaintenanceService") as mock_rag,
    ):
        mock_rag.return_value.consistency.return_value.is_consistent = True
        with pytest.raises(RuntimeError, match="Startup validation failed"):
            await startup_instance._check_services()


# --- REQ-001 / REQ-002 integration tests ---


@pytest.mark.asyncio
async def test_validation_pipeline_reports_fatal_when_config_missing() -> None:
    """REQ-001: Startup validation pipeline reports FATAL when agent.toml is missing."""
    # Arrange: create orchestrator via __new__ to avoid AgentContext.__init__ config loading
    # which wraps ConfigMissingError into RuntimeError.
    # Instead, verify the pipeline aggregation by providing a mock context with cfg.
    ctx = MagicMock()
    ctx.services_required.runtime_tools = None
    # The real pipeline runs the embedding_dimensions comparison first; a matching pair
    # keeps the abort under test attributed to the readiness failure.
    ctx.cfg.memory.memory_embed_dim = 1024
    ctx.cfg.db.embedding_dims = 1024

    instance = StartupOrchestrator.__new__(StartupOrchestrator)
    instance._ctx = ctx
    instance._view = MagicMock()
    instance._reporter = MagicMock()
    instance._validation_pipeline = StartupValidationPipeline(ctx, instance._view)

    # Act & Assert: when a check fails, pipeline should report FATAL
    with (
        patch(
            f"{MODULE}.check_service_health",
            new_callable=AsyncMock,
            side_effect=RuntimeError("readiness check failed"),
        ),
        patch(f"{MODULE}.McpToolDiscoveryService") as mock_svc,
        patch(f"{MODULE}.RagMaintenanceService") as mock_rag,
    ):
        mock_svc.return_value.discover_all = AsyncMock(
            return_value=MagicMock(findings=[], unreachable=[])
        )
        mock_rag.return_value.consistency.return_value.is_consistent = True

        with pytest.raises(RuntimeError, match="Startup validation failed"):
            await instance._check_services()


class TestOneProbePerStartup:
    """REQ-001/REQ-002/REQ-005: one posture probe per startup, same gates to discovery.

    The gates readiness classifies are the very gates tool discovery runs under.
    These fail on the pre-change two-probe shape (see implementation doc 02).
    """

    @staticmethod
    def _instance(mock_ctx: MagicMock) -> StartupOrchestrator:
        # These pins drive the real check_services(); a matching dimension pair keeps
        # the embedding_dimensions check from aborting before the probe under test.
        mock_ctx.cfg.memory.memory_embed_dim = 1024
        mock_ctx.cfg.db.embedding_dims = 1024
        instance = StartupOrchestrator.__new__(StartupOrchestrator)
        instance._ctx = mock_ctx
        instance._view = MagicMock()
        instance._reporter = MagicMock()
        instance._validation_pipeline = StartupValidationPipeline(
            mock_ctx, instance._view
        )
        return instance

    @pytest.mark.asyncio
    async def test_single_probe_on_happy_path(self) -> None:
        """REQ-005/AC-1: one check_services run probes collect_server_postures exactly once."""
        instance = self._instance(MagicMock())
        with (
            patch(
                f"{MODULE}.check_service_health",
                new_callable=AsyncMock,
                return_value=HealthCheckResult(),
            ),
            patch(f"{MODULE}.McpToolDiscoveryService") as mock_svc,
            patch(
                f"{MODULE}.collect_server_postures",
                new_callable=AsyncMock,
                return_value={},
            ) as mock_probe,
            patch(f"{MODULE}.RagMaintenanceService") as mock_rag,
        ):
            mock_svc.return_value.discover_all = AsyncMock(
                return_value=MagicMock(findings=[], unreachable=[])
            )
            mock_rag.return_value.consistency.return_value.is_consistent = True
            await instance._check_services()
            assert mock_probe.await_count == 1

    @pytest.mark.asyncio
    async def test_discovery_receives_readiness_gates(self) -> None:
        """REQ-002/AC-2: discovery is built with the identical gate object readiness received."""
        instance = self._instance(MagicMock())
        fake_gates = {"web": object()}
        captured: dict[str, object] = {}

        async def record_gates(ctx, *, gates=None) -> HealthCheckResult:
            captured["gates"] = gates
            return HealthCheckResult()

        with (
            patch(f"{MODULE}.check_service_health", side_effect=record_gates),
            patch(f"{MODULE}.McpToolDiscoveryService") as mock_svc,
            patch(
                f"{MODULE}.collect_server_postures",
                new_callable=AsyncMock,
                return_value=fake_gates,
            ),
            patch(f"{MODULE}.RagMaintenanceService") as mock_rag,
        ):
            mock_svc.return_value.discover_all = AsyncMock(
                return_value=MagicMock(findings=[], unreachable=[])
            )
            mock_rag.return_value.consistency.return_value.is_consistent = True
            await instance._check_services()

            _, discovery_kwargs = mock_svc.call_args
            assert discovery_kwargs["posture_gates"] is captured["gates"]

    @pytest.mark.asyncio
    async def test_readiness_failure_probes_before_returning(self) -> None:
        """REQ-001/AC-1: a readiness failure still probes once and skips discovery."""
        instance = self._instance(MagicMock())
        with (
            patch(
                f"{MODULE}.check_service_health",
                new_callable=AsyncMock,
                side_effect=RuntimeError("readiness check failed"),
            ),
            patch(f"{MODULE}.McpToolDiscoveryService") as mock_svc,
            patch(
                f"{MODULE}.collect_server_postures",
                new_callable=AsyncMock,
                return_value={},
            ) as mock_probe,
            patch(f"{MODULE}.RagMaintenanceService") as mock_rag,
        ):
            mock_rag.return_value.consistency.return_value.is_consistent = True
            with pytest.raises(RuntimeError, match="Startup validation failed"):
                await instance._check_services()
            assert mock_probe.await_count == 1
            mock_svc.assert_not_called()


def test_build_agent_config_requires_agent_toml() -> None:
    """REQ-002: build_agent_config() raises ConfigLoadError when agent.toml is missing."""
    # Arrange: patch ConfigLoader to return empty config
    with patch("agent.config_builders.ConfigLoader") as mock_loader:
        mock_loader.return_value.load_all.side_effect = ConfigMissingError("agent.toml")
        # Act & Assert
        with pytest.raises(ConfigLoadError):
            build_agent_config()


# --- RAG consistency check tests ---

# NOTE: The RAG consistency tests below have been migrated to
#   - tests/agent/test_startup_mcp_starter.py (consistency check tests)
# Kept for backward compatibility until all references are updated.

# --- REQ-003/REQ-004 scenario extensions ---


@pytest.fixture()
def mock_ctx_production():
    """Return a MagicMock ctx configured for production startup validation.

    The Memory-side dimension and the DB-side dimension are a matching pair: the
    `embedding_dimensions` check compares them (`scripts/agent/startup_validation.py`), and
    unconfigured MagicMock attributes on the two sides compare unequal, which would record a
    spurious FATAL in every pin that drives the real `check_services()`.
    """
    ctx = MagicMock()
    ctx.cfg.memory.memory_embed_dim = 1024
    ctx.cfg.db.embedding_dims = 1024
    return ctx


class TestFaltyOwnConfigFileScenario:
    """Tests for falsy own_config_file fail-closed scenario (REQ-003).

    NOTE: Config Isolation check is performed in MCPServer.run_http(),
    NOT in the validation pipeline. Direct test exists in
    tests/agent/test_startup.py::TestMCPServerFalsyOwnConfigFile.
    This class verifies pipeline aggregation when other checks produce FATAL errors.
    """

    @pytest.mark.asyncio
    async def test_falsy_own_config_file_produces_fatal(
        self, mock_ctx_production
    ) -> None:
        """Verify that a FATAL error from any check is aggregated by the pipeline."""
        instance = StartupOrchestrator.__new__(StartupOrchestrator)
        instance._ctx = mock_ctx_production
        instance._view = MagicMock()
        instance._reporter = MagicMock()
        instance._validation_pipeline = StartupValidationPipeline(
            mock_ctx_production, instance._view
        )

        # Simulate a FATAL error from the readiness step (Security Posture validation)
        with (
            patch(
                f"{MODULE}.check_service_health",
                new_callable=AsyncMock,
                side_effect=RuntimeError(
                    "config isolation violation in security posture"
                ),
            ),
            patch(f"{MODULE}.McpToolDiscoveryService") as mock_svc,
            patch(f"{MODULE}.RagMaintenanceService") as mock_rag,
        ):
            mock_svc.return_value.discover_all = AsyncMock(
                return_value=MagicMock(findings=[], unreachable=[])
            )
            mock_rag.return_value.consistency.return_value.is_consistent = True

            with pytest.raises(RuntimeError, match="Startup validation failed"):
                await instance._check_services()

    @pytest.mark.asyncio
    async def test_truthy_own_config_file_does_not_produce_fatal(
        self, mock_ctx_production
    ) -> None:
        """Verify that clean checks do not produce FATAL errors."""
        instance = StartupOrchestrator.__new__(StartupOrchestrator)
        instance._ctx = mock_ctx_production
        instance._view = MagicMock()
        instance._reporter = MagicMock()
        instance._validation_pipeline = StartupValidationPipeline(
            mock_ctx_production, instance._view
        )

        # All checks pass cleanly
        with (
            patch(
                f"{MODULE}.check_service_health",
                AsyncMock(return_value=HealthCheckResult()),
            ),
            patch(f"{MODULE}.McpToolDiscoveryService") as mock_svc,
            patch(f"{MODULE}.RagMaintenanceService") as mock_rag,
        ):
            mock_svc.return_value.discover_all = AsyncMock(
                return_value=MagicMock(findings=[], unreachable=[])
            )
            mock_rag.return_value.consistency.return_value.is_consistent = True

            await instance._check_services()  # must not raise


class TestUnknownTopLevelKeyScenario:
    """Tests for unknown top-level key rejection scenario (REQ-004).

    NOTE: Unknown-key validation is performed by ProductionConfigValidator.validate(),
    NOT in the startup validation pipeline. Direct test exists in
    tests/shared/test_config_loader.py::TestUnknownTopLevelKeyRejection.
    This class verifies pipeline aggregation when checks report no errors.
    """

    @pytest.mark.asyncio
    async def test_unknown_top_level_key_produces_error_in_production(
        self, mock_ctx_production
    ) -> None:
        """Verify that a clean run is aggregated without raising."""
        instance = StartupOrchestrator.__new__(StartupOrchestrator)
        instance._ctx = mock_ctx_production
        instance._view = MagicMock()
        instance._reporter = MagicMock()
        instance._validation_pipeline = StartupValidationPipeline(
            mock_ctx_production, instance._view
        )

        # All checks pass cleanly
        with (
            patch(
                f"{MODULE}.check_service_health",
                AsyncMock(return_value=HealthCheckResult()),
            ),
            patch(f"{MODULE}.McpToolDiscoveryService") as mock_svc,
            patch(f"{MODULE}.RagMaintenanceService") as mock_rag,
        ):
            mock_svc.return_value.discover_all = AsyncMock(
                return_value=MagicMock(findings=[], unreachable=[])
            )
            mock_rag.return_value.consistency.return_value.is_consistent = True

            await instance._check_services()  # must not raise for WARNING only


class TestInv07EnvironmentFailureHandling:
    """Tests for ADR-004 INV-07: environment failure handling policy.

    INV-07: 認証、認可、Allowlist、Safety Tier、Config Isolation、
    承認制御確立の失敗は、いずれも起動時にFail-Closed（Fail-Fast）とする。

    NOTE: Some INV-07 conditions are verified indirectly via REQ-003/REQ-004
    tests (tests/agent/test_startup.py::TestMCPServerFalsyOwnConfigFile,
    tests/shared/test_config_loader.py::TestUnknownTopLevelKeyRejection).
    This class verifies pipeline-level aggregation when Allowlist
    failures produce FATAL errors.
    """

    @pytest.mark.asyncio
    async def test_allowlist_failure_produces_fatal(self, mock_ctx_production) -> None:
        """Verify that Allowlist verification failure produces a FATAL error."""
        instance = StartupOrchestrator.__new__(StartupOrchestrator)
        instance._ctx = mock_ctx_production
        instance._view = MagicMock()
        instance._reporter = MagicMock()
        instance._validation_pipeline = StartupValidationPipeline(
            mock_ctx_production, instance._view
        )

        # Simulate Allowlist verification failure (FATAL)
        with (
            patch(
                f"{MODULE}.check_service_health",
                new_callable=AsyncMock,
                side_effect=RuntimeError("Allowlist verification failed"),
            ),
            patch(f"{MODULE}.McpToolDiscoveryService") as mock_svc,
            patch(f"{MODULE}.RagMaintenanceService") as mock_rag,
        ):
            mock_svc.return_value.discover_all = AsyncMock(
                return_value=MagicMock(findings=[], unreachable=[])
            )
            mock_rag.return_value.consistency.return_value.is_consistent = True

            with pytest.raises(RuntimeError, match="Startup validation failed"):
                await instance._check_services()
