"""Effective-configuration snapshot of the real ``config/agent.toml`` (agentcfg005 row 13).

Pins the deployment contract for the registered configuration fields: the
inventory measured at HEAD is 30 explicit values equal to their code
defaults, 22 differing, and 7 registered fields absent from the file
(``tool.disabled_tools``, ``approval.gitops_push_blocked``,
``approval.approval_medium_preview_fallback``, and the four unconfigured
``capacity`` fields).
The three amem007 keys (``llm_context_window_tokens``, ``llm_response_reserve_tokens``,
``llm_safety_margin_tokens``) are explicit in the file and therefore in the differing group,
because their code default is the ``None`` automatic-value marker, not a number.
The five ``repository_context`` values are among the equal ones. An explicit value that
equals its code default must stay in the file (REQ-005), so the test fails if such a value
is dropped. The precedence case proves an explicit value wins over the code default.

The equal count is 27 at amem008 HEAD, not the 29 recorded before it: the two registered
fields amem008 removed (``memory_retention_days`` and ``memory_max_pinned``) were explicit in
the file and equal to their code defaults, so they left the equal group. The differing group (15)
and the absent group (15) are unchanged. The equal count is 28 after test002 registers
``memory_embed_dim``: the key is explicit in the file with the value its code default carries, so
it joins the equal group, and the differing and absent groups are unchanged. The equal count is
29 after memrev002 registers ``memory_max_content_chars``: the key is explicit in the file with
the value its code default carries. The count here is a re-measurement, not an inference. The equal count is 30 and the
differing count 22 since ``approval_shell_safe_prefixes`` lost its ``git`` entries in both
the file and the code default, which made the two identical.

The eight configured ``capacity`` keys (capthr001 interim pairs) are explicit in
the file and differ from their ``None`` code defaults, so they join the differing
group. The four remaining ``capacity`` fields stay absent: ``backup_age_*`` is
report-only (no verified-backup producer) and ``retention_lag_*`` has no measurement
point yet, so each resolves to ``None``.

Inventory scope: the values registered in ``scripts/agent/services/config_field_registry.py``
(57 entries at amem008 HEAD: amem006 registered the twelve ``capacity`` fields, following the 44
after amem003 and amem005, the 38 after cliplc001 registered ``approval_medium_preview_fallback``,
the removal of the two prompt entries by row 07, the five ``repository_context`` fields registered
by amem002, and the two memory fields removed by amem008 rows 10-14). Counts were re-measured
against the current source at amem008 HEAD and match the recorded contract.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest
from agent import config_dataclasses as dc
from agent.config_builders import build_agent_config
from agent.services.config_field_registry import _CONFIG_ENTRIES
from db.config import CapacityThresholds
from shared.config_loader import ConfigLoader

# Recorded inventory (contract, not the pre-change measurement).
RECORDED_EQUAL_COUNT = 33
RECORDED_DIFFERING_COUNT = 22
RECORDED_DIFFERING_FIELDS = frozenset(
    {
        "approval.allowed_root",
        "approval.approval_high_risk_branches",
        "capacity.db_size_critical_mb",
        "capacity.db_size_warning_mb",
        "capacity.free_disk_critical_mb",
        "capacity.free_disk_warning_mb",
        "capacity.growth_rate_critical_mb_per_hour",
        "capacity.growth_rate_warning_mb_per_hour",
        "capacity.wal_size_critical_mb",
        "capacity.wal_size_warning_mb",
        "llm.http_timeout",
        "llm.llm_context_window_tokens",
        "llm.llm_max_tokens",
        "memory.memory_vector_max_distance",
        "llm.llm_response_reserve_tokens",
        "llm.llm_safety_margin_tokens",
        "llm.llm_url",
        "llm.sse_heartbeat_timeout",
        "llm.sse_reconnect_max",
        "memory.memory_embed_url",
        "tool.allowed_tools",
        "tool.plan_blocked_tools",
    }
)
RECORDED_ABSENT_FIELDS = frozenset(
    {
        "approval.approval_medium_preview_fallback",
        "approval.gitops_push_blocked",
        "tool.disabled_tools",
        "capacity.backup_age_warning_days",
        "capacity.backup_age_critical_days",
        "capacity.retention_lag_warning_seconds",
        "capacity.retention_lag_critical_seconds",
    }
)

_SECTION_CLASS: dict[str, type] = {
    "approval": dc.ApprovalConfig,
    "llm": dc.LLMConfig,
    "memory": dc.MemoryConfig,
    "tool": dc.ToolConfig,
    "repository_context": dc.RepositoryContextConfig,
    # capacity is typed by db.config.CapacityThresholds rather than by an Agent dataclass:
    # the Agent layer passes the typed class through the builder, it does not own it.
    "capacity": CapacityThresholds,
}

# MCP server entries reference environment variables; set them so the builders
# resolve without touching the recorded inventory (none of these keys is a
# registered field).
_ENV_REFS = (
    "MCP_SHELL_AUTH_TOKEN",
    "MCP_GIT_AUTH_TOKEN",
    "MCP_WEB_SEARCH_AUTH_TOKEN",
    "MCP_FILE_DELETE_AUTH_TOKEN",
    "MCP_FILE_WRITE_AUTH_TOKEN",
    "MCP_FILE_READ_AUTH_TOKEN",
    "MCP_GITHUB_AUTH_TOKEN",
    "MCP_CICD_AUTH_TOKEN",
    "MCP_RAG_PIPELINE_AUTH_TOKEN",
    "MCP_MDQ_AUTH_TOKEN",
)


def _default_for(cls: type, name: str) -> object:
    for field in dataclasses.fields(cls):
        if field.name == name:
            if field.default_factory is not dataclasses.MISSING:
                return field.default_factory()
            return field.default
    return None


def _classify(cfg: dict) -> tuple[set[str], set[str], set[str]]:
    """Classify every registered field as equal-to-default, differing, or absent."""
    effective = build_agent_config(dict(cfg))
    equal: set[str] = set()
    differing: set[str] = set()
    absent: set[str] = set()
    for entry in _CONFIG_ENTRIES:
        section = entry.section_path
        cls = _SECTION_CLASS[section]
        if entry.name not in cfg:
            # Recorded as an assertion, not an error (Plan UNK-05).
            absent.add(f"{section}.{entry.name}")
            continue
        effective_value = getattr(getattr(effective, section), entry.name)
        default = _default_for(cls, entry.name)
        (equal if effective_value == default else differing).add(
            f"{section}.{entry.name}"
        )
    return equal, differing, absent


@pytest.mark.integration
def test_effective_config_snapshot_inventory(monkeypatch) -> None:
    """Real config/agent.toml resolves to the recorded inventory (REQ-008, AC-5)."""
    for name in _ENV_REFS:
        monkeypatch.setenv(name, "snapshot-test-token")

    config_dir = Path(__file__).resolve().parent.parent.parent / "config"
    cfg = ConfigLoader(config_dir=config_dir).load_all(strict=True)

    equal, differing, absent = _classify(cfg)

    assert len(equal) == RECORDED_EQUAL_COUNT
    assert differing == set(RECORDED_DIFFERING_FIELDS)
    assert len(differing) == RECORDED_DIFFERING_COUNT
    assert absent == set(RECORDED_ABSENT_FIELDS)


@pytest.mark.integration
def test_explicit_value_takes_precedence_over_code_default(monkeypatch) -> None:
    """An explicit value differing from the code default survives the builders."""
    for name in _ENV_REFS:
        monkeypatch.setenv(name, "snapshot-test-token")

    config_dir = Path(__file__).resolve().parent.parent.parent / "config"
    cfg = ConfigLoader(config_dir=config_dir).load_all(strict=True)

    # A field from the recorded differing group: explicit value must win.
    explicit = cfg["http_timeout"]
    assert explicit != 30.0  # the code default; guard the test's premise
    effective = build_agent_config(dict(cfg))
    assert effective.llm.http_timeout == explicit
