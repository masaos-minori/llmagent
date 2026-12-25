"""tests/agent/commands/test_cmd_config_display.py

Same-named companion module for scripts/agent/commands/cmd_config_display.py
(testgap001 REQ-003): it imports `_ConfigDisplayMixin` directly and pins the
display output shape through the module's public entry points — the section
headers and key/value lines of `/config`, the display redaction boundary (the
config model keeps the real URL/path; only the printed form is masked), the
fail-closed fallback wordings, the item-list formatter, and the pending-restart
section — so a rename or local behavior change is caught at the module itself,
not only through `tests/agent/commands/test_agent_cmd_config.py`.

Marker: characterization. The pins record observed output shape; the module's
own cited behaviors (for example the pending section, REQ-009) are pinned as
observed output, not re-derived from a requirement source here.

All fixtures are tmp-safe: no live service is wired and no production config is
read.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest
from agent.commands.cmd_config_display import _ConfigDisplayMixin
from agent.commands.mixin_base import MixinBase
from agent.output_port import CliOutputPort
from agent.services.config_pending_state import PendingConfigState
from shared.config_loader import base_config_files

from tests.agent._config_test_defaults import reload_fixture_config

pytestmark = pytest.mark.characterization


class _DisplayCmd(_ConfigDisplayMixin):
    """Minimal host for the display mixin: a ctx and the real CLI output port."""

    def __init__(self, ctx: Any) -> None:
        self._ctx = ctx
        self._out = CliOutputPort()


def _make_ctx(**overrides: Any) -> MagicMock:
    """A ctx whose live config is startup-built, with stat/service fields set."""
    ctx = MagicMock()
    ctx.cfg = reload_fixture_config(**overrides)
    ctx.conv.plan_mode = False
    ctx.session.session_id = "test-session"
    ctx.services = MagicMock()
    ctx.services.pending_config = PendingConfigState()
    return ctx


def _run(capsys: Any, ctx: Any, method: str, *, with_ctx: bool = False) -> str:
    cmd = _DisplayCmd(ctx)
    if with_ctx:
        getattr(cmd, method)(ctx)
    else:
        getattr(cmd, method)()
    return str(capsys.readouterr().out)


class TestModuleSurface:
    """The mixin's place in the command-mixin family."""

    def test_mixin_derives_from_mixin_base(self) -> None:
        assert issubclass(_ConfigDisplayMixin, MixinBase)

    def test_public_display_entry_points_exist(self) -> None:
        for name in (
            "_cmd_config",
            "_print_config_values",
            "_print_llm_settings",
            "_print_sse_settings",
            "_print_execution_settings",
            "_print_approval_settings",
            "_print_tool_safety_settings",
            "_print_memory_settings",
            "_print_rag_config",
            "_print_pending_config",
            "_write_item_list",
        ):
            assert callable(getattr(_ConfigDisplayMixin, name))


class TestSectionShape:
    """Section headers and aligned key/value lines of the config display."""

    def test_llm_settings_header_and_key_width(self, capsys: Any) -> None:
        out = _run(capsys, _make_ctx(), "_print_llm_settings", with_ctx=True)
        assert out.startswith("Settings:")
        assert "  llm_url                 :" in out  # key_width=24
        assert "  max_tool_turns          :" in out
        assert "  llm_max_tokens          :" in out

    def test_sse_settings_header_and_key_width(self, capsys: Any) -> None:
        out = _run(capsys, _make_ctx(), "_print_sse_settings", with_ctx=True)
        assert out.startswith("SSE stream settings:")
        assert "  sse_heartbeat_timeout              :" in out  # key_width=35
        assert "  llm_stream_retry_on_malformed_chunk:" in out

    def test_execution_and_memory_headers(self, capsys: Any) -> None:
        ctx = _make_ctx()
        out = _run(capsys, ctx, "_print_execution_settings", with_ctx=True)
        assert out == "Execution settings:\n  serial_tool_calls   : False\n"
        out = _run(capsys, ctx, "_print_memory_settings", with_ctx=True)
        assert out.startswith("Memory layer settings:")
        assert "  use_memory_layer    :" in out
        assert "  max_inject_episodic :" in out

    def test_config_values_section_order(self, capsys: Any) -> None:
        cmd = _DisplayCmd(_make_ctx())
        cmd._print_config_values()
        out = capsys.readouterr().out
        headers = [
            "Settings:",
            "SSE stream settings:",
            "Execution settings:",
            "Approval settings:",
            "Security settings (tool safety):",
            "Memory layer settings:",
        ]
        positions = [out.index(h) for h in headers]
        assert positions == sorted(positions)


class TestRedactionBoundary:
    """The display boundary: the model keeps real values, the print masks them."""

    def test_llm_url_print_is_redacted_model_stays_real(self, capsys: Any) -> None:
        url = "http://user:sekret@llm.local:8000/v1?token=abc#frag"
        ctx = _make_ctx(llm_url=url)
        out = _run(capsys, ctx, "_print_llm_settings", with_ctx=True)
        assert "http://llm.local:8000/v1" in out
        assert "sekret" not in out
        assert "token=abc" not in out
        assert str(ctx.cfg.llm.llm_url) == url  # only the printed form is masked

    def test_rag_db_paths_print_as_logical_ids(self, capsys: Any) -> None:
        out = _run(capsys, _make_ctx(), "_print_rag_config")
        assert out.startswith("Search settings:")
        assert "  rag_db_path         :" in out
        assert "  session_db_path     :" in out
        assert "/opt/llm" not in out  # never the absolute path


class TestFallbackWordings:
    """The fail-closed and disabled fallback wordings."""

    def test_approval_masked_fields_list_and_none_fallback(self, capsys: Any) -> None:
        out = _run(capsys, _make_ctx(), "_print_approval_settings", with_ctx=True)
        assert out.startswith("Approval settings:")
        assert "  masked_fields       : content, old_text, new_text" in out
        ctx = _make_ctx(masked_fields=[])
        out = _run(capsys, ctx, "_print_approval_settings", with_ctx=True)
        assert "  masked_fields       : (none)" in out

    def test_tool_safety_disabled_and_fail_closed(self, capsys: Any) -> None:
        ctx = _make_ctx()
        ctx.cfg.approval.allowed_root = None
        ctx.cfg.approval.approval_github_allowed_repos = []
        ctx.cfg.tool.allowed_tools = []
        ctx.cfg.tool.tool_policy_mode = "pinned"
        ctx.cfg.tool.plan_blocked_tools = []
        out = _run(capsys, ctx, "_print_tool_safety_settings", with_ctx=True)
        assert "  allowed_root        : (disabled)" in out
        assert "  github_allowed_repos: (Fail-Closed — all write ops denied)" in out
        assert "  allowed_tools       : (none: all tools denied)" in out
        assert "  plan_mode           : OFF" in out
        assert "  plan_blocked_tools  : (none)" in out

    def test_discovered_mode_allowed_tools_wording(self, capsys: Any) -> None:
        ctx = _make_ctx()
        ctx.cfg.approval.allowed_root = None
        ctx.cfg.approval.approval_github_allowed_repos = []
        ctx.cfg.tool.allowed_tools = []
        ctx.cfg.tool.tool_policy_mode = "discovered"
        out = _run(capsys, ctx, "_print_tool_safety_settings", with_ctx=True)
        assert (
            "  allowed_tools       : (none: discovered mode — base visibility applies)"
            in out
        )

    def test_plan_blocked_tools_list_form(self, capsys: Any) -> None:
        ctx = _make_ctx()
        ctx.cfg.approval.allowed_root = None
        ctx.cfg.approval.approval_github_allowed_repos = []
        ctx.cfg.tool.allowed_tools = []
        ctx.cfg.tool.tool_policy_mode = "pinned"
        ctx.cfg.tool.plan_blocked_tools = ["write_file", "delete_file"]
        out = _run(capsys, ctx, "_print_tool_safety_settings", with_ctx=True)
        assert "  plan_blocked_tools  :\n    - write_file\n    - delete_file" in out


class TestItemListFormatter:
    """`_write_item_list` shape: header with count, then one labeled line per item."""

    def test_item_list_format(self, capsys: Any) -> None:
        cmd = _DisplayCmd(_make_ctx())
        cmd._write_item_list(["a.field", "b.field"], "Header", "LABEL")
        out = capsys.readouterr().out
        assert out == "Header: [2 items]\n  [LABEL] - a.field\n  [LABEL] - b.field\n"


class TestPendingSection:
    """The pending-restart section: field paths only, separated from live values."""

    def test_no_pending_prints_nothing(self, capsys: Any) -> None:
        ctx = _make_ctx()
        out = _run(capsys, ctx, "_print_pending_config", with_ctx=True)
        assert out == ""

    def test_pending_startup_only_fields_render_as_startup_only(
        self, capsys: Any
    ) -> None:
        ctx = _make_ctx()
        ctx.services.pending_config.set_startup_only(["use_memory_layer"])
        cmd = _DisplayCmd(ctx)
        cmd._print_pending_config(ctx)
        out = capsys.readouterr().out
        assert out.startswith(
            "\nPending restart (not applied to the running process): [1 items]"
        )
        assert "  [STARTUP-ONLY] - use_memory_layer" in out

    def test_pending_carries_no_configured_value(self, capsys: Any) -> None:
        ctx = _make_ctx()
        state = ctx.services.pending_config
        state.set_startup_only(["use_memory_layer"])
        _DisplayCmd(ctx)._print_pending_config(ctx)
        out = capsys.readouterr().out
        assert "use_memory_layer" in out
        assert (
            str(ctx.cfg.memory.use_memory_layer) not in out
        )  # paths only (REQ-011 pin)


class TestCmdConfigDispatch:
    """`_cmd_config` composes the config-file line, the values, and the RAG section."""

    def test_cmd_config_composes_all_sections(self, capsys: Any) -> None:
        ctx = _make_ctx()
        out = _run(capsys, ctx, "_cmd_config")
        assert out.startswith("Config files:")
        assert f"({', '.join(base_config_files())})" in out
        assert "Settings:" in out
        assert "Search settings:" in out
        assert "Pending restart" not in out  # nothing pending on a fresh state
