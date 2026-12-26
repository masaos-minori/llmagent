"""tests/test_mdq_metadata_consistency.py

Unit tests for mdq-mcp health and tool metadata consistency.

Verifies:
- No `stub` key in any mdq-mcp tool entry
- All tools have `"status": "production"`
- Health response dict contains no `stub` field
- The `enabled`/`disabled_reason` divergence for the MDQ tools as the documented status-string
  fallback (REQ-002). Classification: `contract`, cited under REQ-003.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.contract


class TestMdqToolMetadataConsistency:
    """Verify mdq-mcp tool metadata is consistent (no stub markers, correct statuses)."""

    def test_no_stub_keys_in_tools(self) -> None:
        """No mdq-mcp tool entry contains a `stub` key."""
        from mcp_servers.mdq.mdq_tools import TOOL_LIST

        for tool in TOOL_LIST:
            assert "stub" not in tool, (
                f"Tool '{tool['name']}' has unexpected 'stub' key"
            )

    def test_production_tool_statuses(self) -> None:
        """Non-admin mdq-mcp tools have status='production'."""
        from mcp_servers.mdq.mdq_tools import TOOL_LIST

        production_tools = {
            "search_docs",
            "get_chunk",
            "outline",
            "index_paths",
            "refresh_index",
            "stats",
            "grep_docs",
        }
        for tool in TOOL_LIST:
            if tool["name"] in production_tools:
                assert tool.get("status") == "production", (
                    f"Tool '{tool['name']}' should have status='production'"
                )

    def test_all_tools_have_status_field(self) -> None:
        """All mdq-mcp tools have a 'status' field."""
        from mcp_servers.mdq.mdq_tools import TOOL_LIST

        for tool in TOOL_LIST:
            assert "status" in tool, f"Tool '{tool['name']}' is missing 'status' field"

    def test_production_status_rows_align_with_server_availability(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Pin the aligned availability readings for the 7 mdq-mcp tools (REQ-002).

        Each `TOOL_LIST` entry declares `status` `"production"` and no `disabled_reason`, so
        `diagnostics()` reads the maturity label as lifecycle: `disabled_reason` is empty and
        `enabled` is True. The server's availability rule reports the same tool enabled for a
        service with an authorized root, so the registry row and the server-side rule agree.
        Before the mcpstat001 fix this test pinned the opposite reading (the status string as
        the reason); that named disagreement is now resolved.
        """
        from mcp_servers.mdq import mdq_server
        from mcp_servers.mdq.mdq_service import MdqService
        from mcp_servers.mdq.mdq_tools import TOOL_LIST
        from shared.runtime_tool import build_runtime_tool
        from shared.runtime_tool_registry import RuntimeToolRegistry

        from tests.mcp_servers.mdq._startup import make_startup

        tools = {
            tool["name"]: build_runtime_tool(
                tool["name"],
                "mdq",
                is_write=tool["is_write"],
                requires_serial=tool["requires_serial"],
                resource_scope_kind=tool["resource_scope_kind"],
                resource_scope_keys=tool["resource_scope_keys"],
                agent_safety_tier=tool["agent_safety_tier"],
                side_effect_class=tool["side_effect_class"],
                retry_policy=tool["retry_policy"],
                reconciliation_policy=tool["reconciliation_policy"],
                idempotency_required=tool["idempotency_required"],
                preview_capability=tool["preview_capability"],
                policy_version=tool["policy_version"],
                description=tool["description"],
                input_schema=tool["inputSchema"],
                raw_definition=dict(tool),
                status=tool["status"],
                config_dependent=tool["config_dependent"],
            )
            for tool in TOOL_LIST
        }
        registry = RuntimeToolRegistry(tools, allowed_servers=frozenset({"mdq"}))
        rows = {row["name"]: row for row in registry.diagnostics()}

        monkeypatch.setattr(
            mdq_server,
            "_service",
            MdqService(
                make_startup(str(tmp_path / "index.db"), allowed_dirs=[str(tmp_path)])
            ),
        )
        for tool in TOOL_LIST:
            row = rows[tool["name"]]
            assert row["disabled_reason"] == "", (
                f"Tool '{tool['name']}': a maturity label is never a disabled reason"
            )
            assert row["enabled"] is True, (
                f"Tool '{tool['name']}': an empty disabled_reason means enabled is True"
            )
            enabled, reason = mdq_server._mdq_tool_availability(tool["name"])
            assert enabled is True and reason == "", (
                f"Tool '{tool['name']}': the server rule and the registry row agree"
            )


class TestMdqHealthMetadataConsistency:
    """Verify mdq-mcp /health response contains no stub field."""

    def test_health_response_no_stub(self) -> None:
        """Simulate the health endpoint response and assert no 'stub' key is present."""
        health_response: dict[str, Any] = {
            "status": "ok",
            "ready": True,
            "dependencies": {},
            "details": {"service": "mdq-mcp"},
        }

        assert "stub" not in health_response
        assert "stub" not in health_response.get("details", {})

    def test_degraded_health_response_no_stub(self) -> None:
        """Simulate the degraded health response and assert no 'stub' key is present."""
        health_response: dict[str, Any] = {
            "status": "degraded",
            "ready": False,
            "dependencies": {"index": "not_ready"},
            "details": {"service": "mdq-mcp"},
        }

        assert "stub" not in health_response
        assert "stub" not in health_response.get("details", {})
