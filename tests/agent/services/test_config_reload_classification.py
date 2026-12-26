"""tests/test_config_reload_classification.py
Classification snapshot tests for /reload config fields.

Tests each field's classification bucket: startup_only, applied, deferred, needs_restart.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from agent.config_dataclasses import DiagnosticsConfig
from agent.services.config_outcome_classification import classify_startup_only_fields
from agent.services.config_reload import ConfigReloadService

from tests.agent._config_test_defaults import reload_candidate, reload_fixture_ctx


@pytest.fixture
def ctx() -> MagicMock:
    """Live config built through the startup entry point, as the reload path expects."""
    fixture: MagicMock = reload_fixture_ctx()
    return fixture


@pytest.fixture
def svc(ctx: MagicMock) -> ConfigReloadService:
    return ConfigReloadService(ctx)


# --- Direct unit tests of classify_startup_only_fields ---


def test_classify_startup_only_no_change(ctx: MagicMock) -> None:
    result = classify_startup_only_fields(ctx, reload_candidate(ctx))
    assert result == []


def test_classify_startup_only_hot_fields_not_reported(ctx: MagicMock) -> None:
    """A hot-reloadable change is applied, so it is never a pending startup-only record."""
    result = classify_startup_only_fields(
        ctx,
        reload_candidate(ctx, llm_temperature=0.3, llm_max_tokens=8192),
    )
    assert result == []


def test_classify_startup_only_hot_reload_false_detected(ctx: MagicMock) -> None:
    ctx.cfg.memory.use_memory_layer = False
    result = classify_startup_only_fields(
        ctx, reload_candidate(ctx, use_memory_layer=True)
    )
    assert [record.field_path for record in result] == ["use_memory_layer"]
    assert result[0].reason == "startup_only"


def test_memory_embed_dim_entry_is_startup_only_with_a_validator() -> None:
    """REQ-002: the entry declares the int rule, its validator, and startup-only handling."""
    from agent.services.config_field_registry import CONFIG_FIELD_REGISTRY
    from agent.services.config_validators import validate_memory_embed_dim

    entry = CONFIG_FIELD_REGISTRY["memory_embed_dim"]
    assert entry.section_path == "memory"
    assert entry.hot_reloadable is False
    assert entry.validator_fn is validate_memory_embed_dim
    assert entry.field_type is not None
    assert entry.field_type.name == "int"


def test_classify_startup_only_memory_embed_dim_change_is_pending(
    ctx: MagicMock,
) -> None:
    """A changed dimension is a pending record; the live value stays what startup built."""
    live_before = ctx.cfg.memory.memory_embed_dim
    result = classify_startup_only_fields(
        ctx, reload_candidate(ctx, memory_embed_dim=1536)
    )
    assert [record.field_path for record in result] == ["memory_embed_dim"]
    assert result[0].reason == "startup_only"
    assert ctx.cfg.memory.memory_embed_dim == live_before


def test_diagnostics_change_is_reported_as_restart_required(
    svc: ConfigReloadService, ctx: MagicMock
) -> None:
    """DiagnosticStore keeps its construction snapshot, so a change is pending."""
    from cryptography.fernet import Fernet

    old = DiagnosticsConfig(encryption_key=Fernet.generate_key().decode("utf-8"))
    ctx.cfg.diagnostics = old
    outcome = svc.apply_config_dict(
        {"diagnostics": {"encryption_key": Fernet.generate_key().decode("utf-8")}}
    )
    assert "diagnostics.encryption_key" in outcome.startup_only
    assert ctx.cfg.diagnostics is old
