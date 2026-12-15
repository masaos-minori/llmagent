"""tests/agent/_startup_check_harness.py

Shared harness for the startup check-services tests.
"""

from __future__ import annotations

from contextlib import ExitStack
from unittest.mock import AsyncMock, MagicMock, patch

from agent.shared.health_models import HealthCheckResult, StartupValidationResult
from agent.startup import StartupOrchestrator


def _make_startup_ctx(
    *,
    memory_embed_dim: int = 768,
) -> MagicMock:
    """Return a ctx MagicMock configured for _check_services() tests.

    Both dimension records are written on the ctx, because the `embedding_dimensions` check
    compares `cfg.memory.memory_embed_dim` with `cfg.db.embedding_dims`
    (`scripts/agent/startup_validation.py`); an unset DB side is a MagicMock attribute, which
    compares unequal and records a spurious FATAL.
    """
    ctx = MagicMock()
    ctx.cfg.memory.memory_embed_dim = memory_embed_dim
    ctx.cfg.db.embedding_dims = memory_embed_dim
    return ctx


async def _run_check_services(
    ctx: MagicMock,
    *,
    embedding_dims: int | None = None,
    stage: str = "services",
    **overrides: object,
) -> tuple[StartupValidationResult, Exception | None]:
    """Run StartupOrchestrator._check_services() with clean-pass mocks for all 5 patched checks,
    overridden per-test via kwargs (named after the agent.startup import site), and return
    (captured pipeline outcomes, exception raised by _check_services() or None).
    `stage` selects the config-only stage ("config") or the runtime stage ("services").
    """
    consistent_rag = MagicMock()
    consistent_rag.consistency.return_value = MagicMock(is_consistent=True, issues=[])
    mocks: dict[str, object] = {
        "check_readiness": AsyncMock(return_value=HealthCheckResult()),
        "McpToolDiscoveryService": MagicMock(
            return_value=MagicMock(
                discover_all=AsyncMock(
                    return_value=MagicMock(registry=None, findings=[], unreachable=[])
                )
            )
        ),
        "check_routing_safety_tiers": MagicMock(return_value=[]),
        "RagMaintenanceService": MagicMock(return_value=consistent_rag),
    }
    mocks.update(overrides)

    if embedding_dims is None:
        embedding_dims = (
            ctx.cfg.memory.memory_embed_dim
        )  # clean pass: dims match by default
    ctx.cfg.db.embedding_dims = embedding_dims

    captured: dict[str, StartupValidationResult] = {}

    def _new_pipeline() -> StartupValidationResult:
        pipeline = StartupValidationResult()
        captured["pipeline"] = pipeline
        return pipeline

    startup = StartupOrchestrator(ctx, MagicMock())
    # Wire a real StartupValidationPipeline so the patched functions below are
    # actually invoked by check_services()'s own body, not bypassed by a mock.
    from agent.startup_validation import StartupValidationPipeline

    startup._validation_pipeline = StartupValidationPipeline(ctx, startup._view)
    startup._reporter = MagicMock()

    exc: Exception | None = None
    with ExitStack() as stack:
        # Patch at agent.startup_validation's own namespace: it imports each of
        # these via `from X import Y`, binding its own name, so patching the
        # defining module (e.g. agent.services.mcp_health) would not
        # affect the reference check_services() actually calls.
        for name, mock_obj in mocks.items():
            stack.enter_context(patch(f"agent.startup_validation.{name}", mock_obj))
        stack.enter_context(
            patch(
                "agent.startup_validation.StartupValidationResult",
                side_effect=_new_pipeline,
            )
        )
        try:
            if stage == "config":
                startup._check_config()
            else:
                await startup._check_services()
        except Exception as e:  # noqa: BLE001 — capturing for assertion, not swallowing silently
            exc = e
    return captured["pipeline"], exc


async def _run_check_config(
    ctx: MagicMock, **overrides: object
) -> tuple[StartupValidationResult, Exception | None]:
    """Run StartupOrchestrator._check_config() and return (captured result, exception or None)."""
    return await _run_check_services(ctx, stage="config", **overrides)
