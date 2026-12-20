"""tests/test_cmd_config_char.py
Characterization tests for _ConfigMixin output methods.
Captures exact current output strings to preserve behavior during refactoring.
"""

from __future__ import annotations

import os
import tempfile
from typing import Any
from unittest.mock import MagicMock

from agent.commands.cmd_config import _ConfigMixin
from agent.commands.command_defs_list import _COMMANDS
from agent.config_dataclasses import (
    ApprovalConfig,
    LLMConfig,
    MCPConfig,
    MemoryConfig,
    ObservabilityConfig,
    ToolConfig,
)
from agent.repository_context import RepositoryContextSnapshot, SnapshotSourceEntry

from tests.agent._config_test_defaults import SHIPPED_MEMORY_EMBED_URL


class _Config(_ConfigMixin):
    def __init__(self, ctx: Any) -> None:
        self._ctx = ctx


def _make_ctx(**overrides: Any) -> Any:
    ctx = MagicMock()
    ctx.cfg.llm = overrides.get("llm", LLMConfig())
    ctx.cfg.tool = overrides.get("tool", ToolConfig())
    ctx.cfg.mcp = overrides.get("mcp", MCPConfig())
    ctx.cfg.approval = overrides.get("approval", ApprovalConfig())
    # MemoryConfig rejects an empty endpoint while embedding is enabled, so the
    # characterization fixture carries the shipped one; no output assertion reads it.
    ctx.cfg.memory = overrides.get(
        "memory", MemoryConfig(memory_embed_url=SHIPPED_MEMORY_EMBED_URL)
    )
    ctx.cfg.observability = overrides.get("observability", ObservabilityConfig())
    ctx.conv.plan_mode = overrides.get("plan_mode", False)
    return ctx


def _make_stats_ctx(*, enabled: bool, snapshot: Any) -> Any:
    """Build the minimal ctx `/stats` needs, with plain ints so the printed line is exact.

    Only the fields `_collect_stats` and the Repository Context line read are set; the
    memory service is None so the memory degradation lines do not appear.
    """
    ctx = _make_ctx()
    ctx.session.session_id = "s1"
    ctx.stats.stat_turns = 0
    ctx.stats.stat_tool_calls = 0
    ctx.stats.stat_tool_errors = 0
    ctx.stats.stat_partial_completions = 0
    ctx.stats.stat_parse_errors = 0
    ctx.stats.stat_input_tokens = None
    ctx.stats.stat_output_tokens = None
    ctx.stats.stat_latency = {}
    ctx.conv.debug_mode = False
    ctx.services_required.memory = None
    ctx.services_required.llm.stat_reconnects = 0
    ctx.services_required.llm.stat_heartbeat_timeouts = 0
    ctx.services_required.hist_mgr.stat_compress_count = 0
    ctx.services_required.hist_mgr.stat_fallback_truncate_count = 0
    ctx.cfg.repository_context.repository_context_enabled = enabled
    ctx.repository_context = snapshot
    return ctx


class TestPrintConfigValues:
    """Characterization: _print_config_values output must not change."""

    def test_sse_settings_section_is_printed(self, capsys: Any) -> None:
        cmd = _Config(_make_ctx())
        cmd._print_config_values()
        out = capsys.readouterr().out
        assert "SSE stream settings" in out
        assert "sse_heartbeat_timeout" in out
        assert "sse_malformed_retry" in out
        assert "sse_reconnect_max" in out
        assert "llm_stream_retry_on_heartbeat_timeout" in out
        assert "llm_stream_retry_on_malformed_chunk" in out

    def test_llm_url_prints_without_credentials(self, capsys: Any) -> None:
        """Display boundary: a credential-bearing URL renders without userinfo, query, or fragment."""
        url = "https://admin:s3cr3tpw@llm.example.com:8443/v1?key=abc#frag"
        llm = LLMConfig(llm_url=url)
        ctx = _make_ctx(llm=llm)
        cmd = _Config(ctx)
        cmd._print_config_values()
        out = capsys.readouterr().out
        assert "https://llm.example.com:8443/v1" in out
        assert "s3cr3tpw" not in out
        assert "key=abc" not in out
        # The config model itself is not modified.
        assert ctx.cfg.llm.llm_url == url

    def test_protected_paths_print_as_logical_identifiers(self, capsys: Any) -> None:
        """Display boundary: configured absolute paths render as logical identifiers, not as paths."""
        root = os.path.join(tempfile.gettempdir(), "mcp_server_logs")
        approval = ApprovalConfig()
        approval.approval_protected_paths = [
            os.path.join(root, "srv", "srv.stderr.log"),
            "/etc/hosts",
        ]
        cmd = _Config(_make_ctx(approval=approval))
        cmd._print_config_values()
        out = capsys.readouterr().out
        assert "srv/srv.stderr.log, hosts" in out
        assert root not in out
        assert "/etc/hosts" not in out

    def test_default_output(self, capsys: Any) -> None:
        ctx = _make_ctx()
        cmd = _Config(ctx)
        cmd._print_config_values()
        out = capsys.readouterr().out
        assert "Settings:" in out
        assert "llm_url" in out
        assert "SSE stream settings:" in out
        assert "Execution settings:" in out
        assert "Approval settings:" in out
        assert "Security settings (tool safety):" in out
        assert "plan_mode           : OFF" in out
        # agentcfg003 REQ-011: the removed risk_rules map is no longer displayed.
        assert "risk_rules" not in out
        assert "allowed_root        : (disabled)" in out

    def test_default_output_full(self, capsys: Any) -> None:
        ctx = _make_ctx()
        cmd = _Config(ctx)
        cmd._print_config_values()
        out = capsys.readouterr().out
        lines = [ln for ln in out.split("\n") if ln.strip()]
        assert len(lines) > 30
        assert lines[0] == "Settings:"
        assert "llm_url             :" in lines[1]

    def test_with_plan_mode_on(self, capsys: Any) -> None:
        ctx = _make_ctx(plan_mode=True)
        cmd = _Config(ctx)
        cmd._print_config_values()
        out = capsys.readouterr().out
        assert "plan_mode           : ON" in out

    def test_with_risk_rules_empty(self, capsys: Any) -> None:
        """agentcfg003 REQ-011: the removed risk_rules/dry_run_tools/
        tool_safety_tiers maps have no display line at all."""
        approval = ApprovalConfig()
        ctx = _make_ctx(approval=approval)
        cmd = _Config(ctx)
        cmd._print_config_values()
        out = capsys.readouterr().out
        assert "risk_rules" not in out
        assert "dry_run_tools" not in out
        assert "tool_safety_tiers" not in out

    def test_with_allowed_repos(self, capsys: Any) -> None:
        approval = ApprovalConfig()
        approval.approval_github_allowed_repos = ["owner/repo"]
        ctx = _make_ctx(approval=approval)
        cmd = _Config(ctx)
        cmd._print_config_values()
        out = capsys.readouterr().out
        assert "github_allowed_repos:" in out
        assert "Fail-Closed" not in out

    def test_with_allowed_tools(self, capsys: Any) -> None:
        tool = ToolConfig()
        tool.allowed_tools = ["read_file", "write_file"]
        ctx = _make_ctx(tool=tool)
        cmd = _Config(ctx)
        cmd._print_config_values()
        out = capsys.readouterr().out
        assert "allowed_tools" in out
        assert "unrestricted" not in out

    def test_empty_allowed_tools_discovered_mode_message(self, capsys: Any) -> None:
        """REQ-007: an empty allowed_tools shows the discovered-mode message
        (base visibility applies), not the explicit_allowlist denial."""
        tool = ToolConfig()
        tool.allowed_tools = []
        tool.tool_policy_mode = "discovered"
        ctx = _make_ctx(tool=tool)
        cmd = _Config(ctx)
        cmd._print_config_values()
        out = capsys.readouterr().out
        assert "allowed_tools       : (none: discovered mode" in out

    def test_with_plan_blocked_tools(self, capsys: Any) -> None:
        tool = ToolConfig()
        tool.plan_blocked_tools = ["write_file", "delete_file"]
        ctx = _make_ctx(tool=tool)
        cmd = _Config(ctx)
        cmd._print_config_values()
        out = capsys.readouterr().out
        assert "plan_blocked_tools  :" in out
        assert "    - write_file" in out

    def test_with_allowed_root(self, capsys: Any) -> None:
        approval = ApprovalConfig()
        approval.allowed_root = "/home/user/project"
        ctx = _make_ctx(approval=approval)
        cmd = _Config(ctx)
        cmd._print_config_values()
        out = capsys.readouterr().out
        assert "allowed_root        : '/home/user/project'" in out

    def test_output_lines_match_snapshot(self, capsys: Any) -> None:
        ctx = _make_ctx()
        cmd = _Config(ctx)
        cmd._print_config_values()
        out = capsys.readouterr().out
        expected_snippets = [
            "Settings:",
            "  llm_url             : ",
            "  max_tool_turns      : 5",
            "  http_timeout        : 30.0s",
            "  context_char_limit  : 8000",
            "  context_compress    : 4 turn pairs",
            "  llm_temperature     : 0.2",
            "SSE stream settings:",
            "  sse_heartbeat_timeout              : 30.0s",
            "  sse_malformed_retry                : 2",
            "Execution settings:",
            "  serial_tool_calls   : False",
            "Approval settings:",
            "  protected_paths     :",
            "  high_risk_branches  :",
            "  masked_fields       :",
            "Security settings (tool safety):",
            "  allowed_root        : (disabled)",
            "  github_allowed_repos: (Fail-Closed",
            "  allowed_tools       : (none: all tools denied)",
            "  plan_mode           : OFF",
            "  plan_blocked_tools  :",
            "    - write_file",
            "    - delete_file",
        ]
        for snippet in expected_snippets:
            assert snippet in out, f"expected {snippet!r} in output"


class TestStatsRepositoryContextLine:
    """Row 15: `/stats` prints the aggregate Repository Context state, counts only (REQ-004)."""

    def test_disabled_section_prints_disabled(self, capsys: Any) -> None:
        cmd = _Config(_make_stats_ctx(enabled=False, snapshot=None))
        cmd._cmd_stats()
        out = capsys.readouterr().out
        assert "  Repo context  : disabled" in out

    def test_enabled_before_first_turn_prints_empty_form(self, capsys: Any) -> None:
        cmd = _Config(_make_stats_ctx(enabled=True, snapshot=None))
        cmd._cmd_stats()
        out = capsys.readouterr().out
        assert "  Repo context  : enabled (not loaded)" in out

    def test_loaded_snapshot_prints_counts_and_sizes_only(self, capsys: Any) -> None:
        snapshot = RepositoryContextSnapshot(
            sources=(
                SnapshotSourceEntry(
                    path="docs/private-note.md",
                    authority="canonical",
                    content="token-shaped content",
                    content_hash="h",
                ),
            ),
            source_count=1,
            aggregate_size=120,
        )
        cmd = _Config(_make_stats_ctx(enabled=True, snapshot=snapshot))
        cmd._cmd_stats()
        out = capsys.readouterr().out
        assert "  Repo context  : enabled (sources=1, chars=120)" in out
        assert "private-note.md" not in out
        assert "token-shaped" not in out


class TestStatsHelpNamesPrintedRows:
    """Help and docstring name only groups the handler prints (REQ-004)."""

    # Group name in the help string or the docstring -> the printed row marker.
    _GROUP_ROWS = {
        "turns": "  Turns         :",
        "tool calls": "  Tool calls    :",
        "error counts": "  Tool errors   :",
        "token counts": "  Input tokens  :",
        "memory embedding state": "  Memory mode   :",
        "Repository Context aggregate state": "  Repo context  :",
    }

    def _stats_command(self) -> Any:
        return next(cmd for cmd in _COMMANDS if cmd.name == "/stats")

    def _help_groups(self) -> list[str]:
        inner = self._stats_command().help.split("(", 1)[1].rstrip(")")
        return [" ".join(group.split()) for group in inner.split(",")]

    def _docstring_groups(self) -> list[str]:
        doc = _Config._cmd_stats.__doc__
        assert doc is not None
        named = doc.split(":", 1)[1].strip().rstrip(".")
        return [" ".join(group.split()) for group in named.split(",")]

    def _stats_ctx_with_memory(self) -> Any:
        """The `/stats` fixture with live counters so the memory rows print."""
        from agent.memory.services import MemoryCounters

        ctx = _make_stats_ctx(enabled=True, snapshot=None)
        ctx.services_required.memory = MagicMock()
        ctx.services_required.memory.get_counters.return_value = MemoryCounters(
            mode="vector",
            circuit_open=False,
            fts_fallback_count=0,
            embed_skip_count=0,
        )
        return ctx

    def _printed_output(self, capsys: Any) -> str:
        cmd = _Config(self._stats_ctx_with_memory())
        cmd._cmd_stats()
        return capsys.readouterr().out

    def test_help_groups_all_have_printed_rows(self, capsys: Any) -> None:
        out = self._printed_output(capsys)
        for group in self._help_groups():
            marker = self._GROUP_ROWS.get(group)
            assert marker is not None, f"{group!r} is not a printed group"
            assert marker in out, f"{group!r} has no printed row {marker!r}"

    def test_docstring_groups_all_have_printed_rows(self, capsys: Any) -> None:
        out = self._printed_output(capsys)
        for group in self._docstring_groups():
            marker = self._GROUP_ROWS.get(group)
            assert marker is not None, f"{group!r} is not a printed group"
            assert marker in out, f"{group!r} has no printed row {marker!r}"

    def test_no_unprinted_group_is_named(self) -> None:
        texts = [self._stats_command().help, _Config._cmd_stats.__doc__ or ""]
        for text in texts:
            assert "RAG hits" not in text
            assert "cache hits" not in text
