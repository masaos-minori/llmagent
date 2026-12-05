"""tests/agent/test_removed_config_keys_rejected.py

Regression coverage for REQ-009/AC-7: the Agent config-loading path rejects
removed SemanticCache-related keys (use_semantic_cache, semantic_cache_threshold,
semantic_cache_max_size) with the REQ-003 migration error, individually and in
combination, and the three retired Memory keys (memory_jsonl_dir,
memory_retention_days, memory_max_pinned), which are no longer fields of any
sub-config and are therefore unknown production keys rather than fields.

AC-6 extends the same rejection to the reload path: the reload candidate is built
through `build_agent_config`, so a removed or moved key is rejected by both paths
before anything live is mutated.
"""

from __future__ import annotations

from typing import Any

import pytest
from agent.config_builders import build_agent_config
from agent.services.exceptions import ConfigReloadValidationError

# Minimal config satisfying _build_mcp_servers (needs at least one HTTP server
# with url). Every case here builds a payload that carries a retired key, so the
# production key check refuses it before MemoryConfig.__post_init__ runs; the
# memory_embed_enabled check is not what makes these builds raise.
_MIN_CFG_EQUIVALENT: dict = {
    "mcp_servers": {
        "test-server": {
            "transport": "http",
            "url": "http://127.0.0.1:9999",
            "auth_token": "test-token",
        }
    },
    "embed_url": "http://127.0.0.1:9999",
}

REMOVED_KEYS = frozenset(
    ("use_semantic_cache", "semantic_cache_threshold", "semantic_cache_max_size")
)

# The retired Memory keys (amem008 REQ-004): their fields are gone, so the valid
# production-key set no longer contains them and both paths refuse them.
RETIRED_MEMORY_KEYS = frozenset(
    ("memory_jsonl_dir", "memory_retention_days", "memory_max_pinned")
)

# Keys the per-tool maps were replaced by the declared tool metadata (agentcfg003
# REQ-005); they are no longer read by any section builder, so they are unknown
# production keys rather than fields.
MOVED_MAP_KEYS = frozenset(("tool_safety_tiers", "approval_risk_rules"))

_REJECTED_VALUES: dict[str, Any] = {
    "use_semantic_cache": True,
    "semantic_cache_threshold": 0.5,
    "semantic_cache_max_size": 50,
    "tool_safety_tiers": {"read_text_file": "SUPERUSER"},
    "approval_risk_rules": {"write_file": "extreme"},
    "memory_jsonl_dir": "/opt/llm/memory",
    "memory_retention_days": 90,
    "memory_max_pinned": 10,
}

for _k in REMOVED_KEYS | MOVED_MAP_KEYS:
    _MIN_CFG_EQUIVALENT[_k] = _REJECTED_VALUES[_k]


@pytest.mark.parametrize(
    "key,value",
    [
        ("use_semantic_cache", True),
        ("semantic_cache_threshold", 0.5),
        ("semantic_cache_max_size", 50),
        ("tool_safety_tiers", {"read_text_file": "SUPERUSER"}),
        ("approval_risk_rules", {"write_file": "extreme"}),
        ("memory_jsonl_dir", "/opt/llm/memory"),
        ("memory_retention_days", 90),
        ("memory_max_pinned", 10),
    ],
)
def test_individual_removed_key_rejected(key: str, value: object) -> None:
    """Each individually-present removed key raises ValueError."""
    merged = {**_MIN_CFG_EQUIVALENT, key: value}
    with pytest.raises(ValueError, match=key):
        build_agent_config(merged)


def test_all_three_removed_keys_rejected() -> None:
    """All three removed keys together also raise ValueError."""
    merged = {**_MIN_CFG_EQUIVALENT}
    for k in REMOVED_KEYS:
        merged[k] = True  # type: ignore[literal-required] — literal-required false positive on dynamic dict assignment in loop
    with pytest.raises(ValueError):
        build_agent_config(merged)


def test_all_retired_memory_keys_rejected_together() -> None:
    """The three retired Memory keys present together also raise ValueError."""
    merged = {**_MIN_CFG_EQUIVALENT}
    for k in RETIRED_MEMORY_KEYS:
        merged[k] = _REJECTED_VALUES[k]
    with pytest.raises(ValueError):
        build_agent_config(merged)


@pytest.mark.parametrize(
    "key,value",
    [
        ("use_semantic_cache", True),
        ("semantic_cache_threshold", 0.5),
        ("semantic_cache_max_size", 50),
        ("tool_safety_tiers", {"read_text_file": "SUPERUSER"}),
        ("approval_risk_rules", {"write_file": "extreme"}),
        ("memory_jsonl_dir", "/opt/llm/memory"),
        ("memory_retention_days", 90),
        ("memory_max_pinned", 10),
    ],
)
def test_removed_key_rejected_by_reload_path(key: str, value: object) -> None:
    """AC-6: the reload candidate runs the same key check, so the reload path rejects
    the key the startup path rejects, and nothing live is mutated."""
    from agent.services.config_reload import ConfigReloadService

    from tests.agent._config_test_defaults import reload_fixture_ctx

    ctx = reload_fixture_ctx()
    live_cfg = ctx.cfg
    live_prompt = ctx.conv.system_prompt_content

    with pytest.raises(ConfigReloadValidationError, match=key):
        ConfigReloadService(ctx).apply_config_dict({key: value})

    assert ctx.cfg is live_cfg  # the candidate is a separate object, never installed
    assert ctx.conv.system_prompt_content == live_prompt
    assert not hasattr(ctx.cfg.approval, key)
    assert not hasattr(ctx.cfg.tool, key)
    assert not hasattr(ctx.cfg.memory, key)
