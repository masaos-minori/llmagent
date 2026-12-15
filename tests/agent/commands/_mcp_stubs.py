"""tests/agent/commands/_mcp_stubs.py — shared AgentContext and mixin stubs for the /mcp tests."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from agent.commands.cmd_mcp import _McpMixin
from agent.lifecycle import LifecycleState
from shared.mcp_config import McpServerConfig


class _Ctx:
    """Minimal stub for AgentContext."""

    def __init__(
        self,
        mcp_servers: dict[str, McpServerConfig] | None = None,
        tool_defs: list | None = None,
        stdio_procs: dict | None = None,
        tool_safety_tiers: dict | None = None,
    ) -> None:
        self.cfg = MagicMock()
        self.cfg.tool.tool_definitions = tool_defs or []
        self.cfg.mcp.mcp_servers = mcp_servers or {}
        self.cfg.approval.tool_safety_tiers = (
            tool_safety_tiers if tool_safety_tiers is not None else {}
        )
        self.services = MagicMock()
        self.services.stdio_procs = stdio_procs or {}
        self.services_required = MagicMock()
        self.services_required.health_registry = None
        self.services_required.audit_client = None
        self.services_required.runtime_tools = None
        self.services_required.lifecycle = MagicMock()
        self.services_required.lifecycle.get_transport_state.return_value = (
            LifecycleState.UNKNOWN
        )
        self.services_required.lifecycle.get_process_info.return_value = None
        self.stats = MagicMock()
        self.stats.stat_serialization_events = []
        self.session = SimpleNamespace(session_id="test-session")


class _Mcp(_McpMixin):
    """Concrete mixin over the stub context; `out` replaces the class-default port."""

    def __init__(self, ctx: _Ctx, out: object | None = None) -> None:
        self._ctx = ctx  # type: ignore[assignment] — the stub stands in for AgentContext
        if out is not None:
            self._out = out  # type: ignore[assignment] — any object with the port methods
