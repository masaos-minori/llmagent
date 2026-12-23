"""
tests/test_tool_approval_repos.py
Unit tests for GitHub repo allowlist pre-flight and gitops guards.

Covers _decide_approval() GitHub write tool gating via allowed_repos and gitops_push_blocked.
"""

from __future__ import annotations

import dataclasses
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.config_builders import build_agent_config
from agent.config_dataclasses import AgentConfig
from shared.runtime_tool import AgentSafetyTier
from shared.runtime_tool_registry import RuntimeTool, RuntimeToolRegistry
from shared.tool_metadata import (
    TOOL_FIELD_SET_VERSION,
    PreviewCapability,
    ResourceKeyKind,
    SideEffectClass,
)
from shared.transport_dto import ToolCallResult

from tests.agent._approval_decision import approval_allows
from tests.agent._config_test_defaults import (
    ALL_TOOL_NAMES,
    PERMISSIVE_ALLOWED_ROOT,
    PERMISSIVE_SQLITE_VEC_SO,
    SHIPPED_DB_PATH_KEYS,
)
from tests.agent._producer_registry import PRODUCER_TIERS
from tests.conftest import attach_audit

# ── Fixtures ──────────────────────────────────────────────────────────────────


def _make_cfg(**overrides: Any) -> AgentConfig:
    """Build a minimal AgentConfig with test-safe defaults."""
    base = build_agent_config(
        {
            "allowed_tools": ALL_TOOL_NAMES,
            "context_char_limit": 8000,
            "context_compress_turns": 4,
            "llm_retry_base_delay": 1.0,
            "masked_fields": [],
            "plan_blocked_tools": [],
            "llm_temperature": 0.2,
            "llm_max_tokens": 1024,
            "tool_dedup_max_repeats": 3,
            "tool_cycle_detect_window": 2,
            "tool_error_max_consecutive": 3,
            # memory_embed_enabled now defaults to True; memory_embed_url must be non-empty
            # to satisfy MemoryConfig.__post_init__'s cross-field validation.
            "memory_embed_url": "http://127.0.0.1:9999",
            # build_agent_config() resolves the typed DB configuration from the mapping, so the fixture supplies the mirrored path keys.
            **SHIPPED_DB_PATH_KEYS,
            "mcp_servers": {
                "dummy": {
                    "transport": "http",
                    "url": "http://127.0.0.1:9999",
                    "auth_token": "test-token",
                }
            },
            # Standard tier classification; mirrors config/agent.toml defaults
            "allowed_root": PERMISSIVE_ALLOWED_ROOT,
            "sqlite_vec_so": PERMISSIVE_SQLITE_VEC_SO,
            **overrides,
        }
    )
    return base


# Declared metadata mirroring the producers' registration (agentcfg003 REQ-008):
# name -> (resource_scope_keys, side_effect_class, preview_capability). Tiers
# come from the producer-declared tier map (PRODUCER_TIERS).
_DECLARED: dict[str, tuple[dict[str, ResourceKeyKind], str, str]] = {
    "read_text_file": ({"path": "path"}, "read_only", "none"),
    "github_create_or_update_file": (
        {"owner": "non_escalating", "repo": "repo"},
        "external_write",
        "dry_run",
    ),
    "github_push_files": (
        {"owner": "non_escalating", "repo": "repo"},
        "external_write",
        "dry_run",
    ),
    "github_delete_file": (
        {"owner": "non_escalating", "repo": "repo"},
        "external_write",
        "dry_run",
    ),
    "github_create_issue": (
        {"owner": "non_escalating", "repo": "repo"},
        "external_write",
        "dry_run",
    ),
    "github_add_issue_comment": (
        {"owner": "non_escalating", "repo": "repo"},
        "external_write",
        "dry_run",
    ),
    "github_merge_pull_request": (
        {"owner": "non_escalating", "repo": "repo"},
        "external_write",
        "dry_run",
    ),
}


def _make_reg() -> RuntimeToolRegistry:
    """RuntimeToolRegistry seeded with the tools used in this file."""
    return RuntimeToolRegistry(
        tools={
            name: RuntimeTool(
                name=name,
                server_key="github_server",
                server_url="",
                description="",
                input_schema={},
                raw_definition={},
                status="active",
                is_write=effect != "read_only",
                requires_serial=False,
                resource_scope_kind="github"
                if name.startswith("github_")
                else "filesystem",
                resource_scope_keys=keys,
                agent_safety_tier=cast(AgentSafetyTier, PRODUCER_TIERS[name]),
                side_effect_class=cast(SideEffectClass, effect),
                retry_policy="safe_read_retry"
                if effect == "read_only"
                else "same_logical_call_only",
                reconciliation_policy="not_required"
                if effect == "read_only"
                else "external_state",
                idempotency_required=effect != "read_only",
                preview_capability=cast(PreviewCapability, preview),
                policy_version=TOOL_FIELD_SET_VERSION,
                enabled_for_llm=True,
                capabilities=(),
            )
            for name, (keys, effect, preview) in _DECLARED.items()
        },
        allowed_servers=frozenset({"github_server"}),
    )


def _make_ctx(cfg: AgentConfig | None = None) -> MagicMock:
    """Build a minimal AgentContext mock."""
    ctx = MagicMock()
    ctx.cfg = cfg or _make_cfg()
    ctx.turn.current_turn_id = "test-turn-id"
    ctx.workflow.workflow_id = "wf-test-id"
    ctx.workflow.current_task_id = "test-task-id"
    ctx.session.session_id = None
    ctx.audit = attach_audit(ctx)
    ctx.services_required.tools = AsyncMock()
    ctx.services_required.runtime_tools = _make_reg()
    # A working tools service returns a successful ToolCallResult. Without this,
    # the bare AsyncMock yields a truthy MagicMock for is_error, which trips the
    # HIGH-risk dry-run blocking path for github_push_files (now dry-run-capable).
    ctx.services_required.tools.execute.return_value = ToolCallResult.from_transport(
        output="dry-run preview", is_error=False
    )
    return ctx


class TestMakeCtxDefaults:
    def test_ctx_turn_id_default(self) -> None:
        ctx = _make_ctx()
        assert ctx.turn.current_turn_id == "test-turn-id"

    def test_ctx_workflow_id_default(self) -> None:
        ctx = _make_ctx()
        assert ctx.workflow.workflow_id == "wf-test-id"

    def test_ctx_audit_client_default_is_the_bound_client(self) -> None:
        # Row 8: the helper no longer leaves the slot empty. The no-client state is a client bound
        # to an unavailable Writer, so it is reached through the writer, not through an empty slot.
        ctx = _make_ctx()
        assert ctx.services_required.audit_client is ctx.audit.client
        ctx.audit.writer.set_unavailable()
        assert not ctx.audit.writer.is_available()


# ── _decide_approval(): GitHub repo allowlist pre-flight ───────────────────────


class TestCheckApprovalGitHubAllowlist:
    @pytest.mark.asyncio
    async def test_fail_closed_empty_allowlist_denies_write(self) -> None:
        cfg = _make_cfg(approval_github_allowed_repos=[])
        ctx = _make_ctx(cfg=cfg)
        audit = attach_audit(ctx)

        result = await approval_allows(
            ctx, "github_push_files", {"owner": "org", "repo": "repo"}
        )

        assert result is False
        logged = dataclasses.asdict(audit.events[0])
        assert logged["details_json"]["decision"] == "denied_repo_allowlist"

    @pytest.mark.asyncio
    async def test_repo_in_allowlist_proceeds(self) -> None:
        cfg = _make_cfg(approval_github_allowed_repos=["org/repo"])
        ctx = _make_ctx(cfg=cfg)

        # github_push_files is declared WRITE_DANGEROUS -> MEDIUM risk, which
        # prompts with [y/N] (agentcfg003: the declared tier is the risk source).
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
        ):
            result = await approval_allows(
                ctx, "github_push_files", {"owner": "org", "repo": "repo"}
            )

        assert result is True


# ── gitops / allowed_repos guards ────────────────────────────────────────────


class TestGitopsGuards:
    @pytest.mark.asyncio
    async def test_github_push_blocked_when_flag_set(self) -> None:
        """gitops_push_blocked=True denies GitHub write tools immediately."""
        cfg = _make_cfg(gitops_push_blocked=True)
        ctx = _make_ctx(cfg)
        result = await approval_allows(ctx, "github_push_files", {})
        assert result is False

    @pytest.mark.asyncio
    async def test_github_push_blocked_false_does_not_block_by_flag(self) -> None:
        """gitops_push_blocked=False: the flag itself does not deny the call."""
        cfg = _make_cfg(
            gitops_push_blocked=False,
            approval_github_allowed_repos=["myorg/allowed-repo"],
        )
        ctx = _make_ctx(cfg)
        with patch(
            "agent.tool_approval._prompt_user_approval", AsyncMock(return_value=True)
        ):
            result = await approval_allows(
                ctx, "github_push_files", {"owner": "myorg", "repo": "allowed-repo"}
            )
        assert result is True

    @pytest.mark.asyncio
    async def test_non_github_tool_not_blocked_by_gitops(self) -> None:
        """gitops_push_blocked only affects GitHub write tools."""
        cfg = _make_cfg(gitops_push_blocked=True)
        ctx = _make_ctx(cfg)
        result = await approval_allows(ctx, "read_text_file", {"path": "/tmp/f"})
        assert result is True

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "tool_name",
        [
            "github_push_files",
            "github_create_or_update_file",
            "github_delete_file",
            "github_merge_pull_request",
            "github_create_branch",
            "github_create_pull_request",
            "github_update_pull_request",
        ],
    )
    async def test_gitops_blocks_all_mutation_tools(self, tool_name: str) -> None:
        """gitops_push_blocked=True denies every repo/PR-mutating GitHub tool."""
        cfg = _make_cfg(gitops_push_blocked=True)
        ctx = _make_ctx(cfg)
        result = await approval_allows(ctx, tool_name, {})
        assert result is False

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "tool_name", ["github_create_issue", "github_add_issue_comment"]
    )
    async def test_gitops_does_not_block_issue_tools(self, tool_name: str) -> None:
        """gitops_push_blocked=True does not block issue-tracker mutations."""
        cfg = _make_cfg(
            gitops_push_blocked=True, approval_github_allowed_repos=["any/issue"]
        )
        ctx = _make_ctx(cfg)
        with patch(
            "agent.tool_approval._prompt_user_approval", AsyncMock(return_value=True)
        ):
            result = await approval_allows(
                ctx, tool_name, {"owner": "any", "repo": "issue"}
            )
        assert result is True

    @pytest.mark.asyncio
    async def test_allowed_repos_rejects_unlisted_repo(self) -> None:
        """approval_github_allowed_repos non-empty: unlisted owner/repo is denied."""
        cfg = _make_cfg(approval_github_allowed_repos=["myorg/allowed-repo"])
        ctx = _make_ctx(cfg)
        result = await approval_allows(
            ctx, "github_push_files", {"owner": "myorg", "repo": "other-repo"}
        )
        assert result is False

    @pytest.mark.asyncio
    async def test_allowed_repos_permits_listed_repo(self) -> None:
        """Repo matching allowed_repos entry is not denied by the repo check."""
        cfg = _make_cfg(approval_github_allowed_repos=["myorg/allowed-repo"])
        ctx = _make_ctx(cfg)
        with patch(
            "agent.tool_approval._prompt_user_approval", AsyncMock(return_value=True)
        ):
            result = await approval_allows(
                ctx, "github_push_files", {"owner": "myorg", "repo": "allowed-repo"}
            )
        assert result is True

    @pytest.mark.asyncio
    async def test_allowed_repos_empty_denies_all_github_write(self) -> None:
        """Empty allowed_repos list is fail-closed: all GitHub write tools are denied."""
        cfg = _make_cfg(approval_github_allowed_repos=[])
        ctx = _make_ctx(cfg)
        result = await approval_allows(
            ctx, "github_push_files", {"owner": "any", "repo": "repo"}
        )
        assert result is False
