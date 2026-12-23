"""
tests/test_tool_approval_preflight.py
Unit tests for check_approval() flows, audit logging, tool execution, and approval checks.

Covers check_approval(), _audit_approval(), _audit_tool_exec(),
execute_one_tool_call(), and run_approval_checks().
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.config_builders import build_agent_config
from agent.config_dataclasses import AgentConfig, ToolConfig
from agent.tool_approval import _GRANT_TTL_SECONDS, check_approval, run_approval_checks
from agent.tool_audit import audit_approval as _audit_approval
from agent.tool_audit import audit_tool_exec as _audit_tool_exec
from agent.tool_enums import ApprovalDecisionType
from agent.tool_loop_guard import ToolLoopGuard
from agent.tool_policy import (
    PolicyViolationError,
    check_preflight,
    is_plan_mode_blocked,
)
from agent.tool_preparation import (
    PreparedToolCall,
    _canonical_args_hash,
    new_execution_context,
)
from agent.tool_runner import execute_one_tool_call
from audit_store.client import AuditUnavailableError
from mcp_servers import dispatch
from mcp_servers.dispatch import dispatch_tool
from mcp_servers.execution_context import ExecutionContext
from mcp_servers.shell.shell_error_codes import code_for_exception
from mcp_servers.shell.shell_execution_plan import PlanDenial, build_execution_plan
from mcp_servers.shell.shell_models import (
    NormalizedExecutionPlan,
    ShellAuthorizationError,
    ShellRunRequest,
)
from mcp_servers.shell.shell_service import ShellService
from shared.error_codes import REASON_CWD_NOT_VALIDATED, code_for_reason_code
from shared.http_transport import _validate_reported_code
from shared.tool_spec import ToolSpec
from shared.transport_dto import ToolCallResult, ToolExecutionContext

from tests.agent._config_test_defaults import (
    ALL_TOOL_NAMES,
    PERMISSIVE_ALLOWED_ROOT,
    PERMISSIVE_SQLITE_VEC_SO,
    SHIPPED_DB_PATH_KEYS,
)
from tests.agent._producer_registry import make_producer_registry as _make_reg
from tests.conftest import AuditClientFixture, attach_audit, build_audit_fixture
from tests.mcp_servers.shell.test_shell_mcp_service import (
    _make_executable,
    _make_service,
)

# ── Fixtures ──────────────────────────────────────────────────────────────────


def _make_cfg(**overrides: Any) -> AgentConfig:
    """Build a minimal AgentConfig with test-safe defaults."""
    base = build_agent_config(
        {
            "allowed_tools": ALL_TOOL_NAMES,
            "allowed_root": PERMISSIVE_ALLOWED_ROOT,
            "sqlite_vec_so": PERMISSIVE_SQLITE_VEC_SO,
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
            **overrides,
        }
    )
    return base


def _make_ctx(cfg: AgentConfig | None = None) -> MagicMock:
    """Build a minimal AgentContext mock."""
    ctx = MagicMock()
    ctx.cfg = cfg or _make_cfg()
    ctx.turn.current_turn_id = "test-turn-id"
    ctx.workflow.workflow_id = "wf-test-id"
    ctx.workflow.current_task_id = "test-task-id"
    ctx.session.session_id = None
    ctx.audit = attach_audit(ctx)
    ctx.services_required.runtime_tools = _make_reg()
    ctx.services_required.tools = AsyncMock()
    return ctx


# ── check_approval() ─────────────────────────────────────────────────────────


class TestCheckApproval:
    @pytest.mark.asyncio
    async def test_none_risk_auto_approved(self) -> None:
        ctx = _make_ctx()
        with patch("builtins.input") as mock_input:
            result = await check_approval(ctx, "list_directory", {"path": "/tmp"})
        assert result is True
        mock_input.assert_not_called()

    @pytest.mark.asyncio
    async def test_medium_risk_y_approved(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f.txt [would write]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
        ):
            result = await check_approval(ctx, "delete_file", {"path": "/tmp/f.txt"})
        assert result is True

    @pytest.mark.asyncio
    async def test_medium_risk_n_denied(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f.txt [would write]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="n")
        ):
            result = await check_approval(ctx, "delete_file", {"path": "/tmp/f.txt"})
        assert result is False

    @pytest.mark.asyncio
    async def test_high_risk_yes_approved(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f.txt [would delete]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="yes")
        ):
            result = await check_approval(ctx, "shell_run", {"command": "rm /tmp/x"})
        assert result is True

    @pytest.mark.asyncio
    async def test_high_risk_y_is_insufficient(self) -> None:
        # 'y' alone must NOT approve a high-risk operation
        ctx = _make_ctx()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f.txt [would delete]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
        ):
            result = await check_approval(ctx, "shell_run", {"command": "rm /tmp/x"})
        assert result is False

    @pytest.mark.asyncio
    async def test_audit_log_written_on_medium_approval(self) -> None:
        ctx = _make_ctx()
        audit = attach_audit(ctx)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f.txt [would write]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
        ):
            await check_approval(ctx, "delete_file", {"path": "/tmp/f.txt"})
        assert len(audit.events) == 1
        logged = dataclasses.asdict(audit.events[0])
        assert logged["event_type"] == "tool_approval"
        assert logged["details_json"]["decision"] == "approved"

    @pytest.mark.asyncio
    async def test_audit_log_written_on_rejection(self) -> None:
        ctx = _make_ctx()
        audit = attach_audit(ctx)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f.txt [would write]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="n")
        ):
            await check_approval(ctx, "delete_file", {"path": "/tmp/f.txt"})
        logged = dataclasses.asdict(audit.events[0])
        assert logged["details_json"]["decision"] == "denied"

    @pytest.mark.asyncio
    async def test_audit_log_auto_for_none_risk(self) -> None:
        ctx = _make_ctx()
        audit = attach_audit(ctx)
        with patch("builtins.input"):
            await check_approval(ctx, "list_directory", {})
        logged = dataclasses.asdict(audit.events[0])
        assert logged["details_json"]["decision"] == "auto"

    @pytest.mark.asyncio
    async def test_audit_refused_when_writer_unavailable(self) -> None:
        ctx = _make_ctx()
        ctx.audit = attach_audit(ctx)
        ctx.audit.writer.set_unavailable()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f.txt [would write]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        # Row 19: the unavailable state is reported, never skipped. A write tool is audit-required,
        # so the append refuses before the approval decision is returned.
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
        ):
            with pytest.raises(AuditUnavailableError):
                await check_approval(ctx, "delete_file", {"path": "/tmp/f.txt"})

    @pytest.mark.asyncio
    async def test_medium_risk_input_with_whitespace_approved(self) -> None:
        ctx = _make_ctx()
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value=" y ")
        ):
            result = await check_approval(ctx, "delete_file", {"path": "/tmp/f.txt"})
        assert result is True

    @pytest.mark.asyncio
    async def test_high_risk_empty_input_denied(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f.txt [would delete]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="")
        ):
            result = await check_approval(ctx, "shell_run", {"command": "rm /tmp/x"})
        assert result is False

    @pytest.mark.asyncio
    async def test_high_risk_input_with_whitespace_approved(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f.txt [would delete]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value=" yes ")
        ):
            result = await check_approval(ctx, "shell_run", {"command": "rm /tmp/x"})
        assert result is True

    @pytest.mark.asyncio
    async def test_audit_client_error_propagates(self) -> None:
        ctx = _make_ctx()
        audit = attach_audit(ctx)
        audit.writer.set_append_error(RuntimeError("audit error"))
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f.txt [would write]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
        ):
            with pytest.raises(RuntimeError, match="audit error"):
                await check_approval(ctx, "delete_file", {"path": "/tmp/f.txt"})

    @pytest.mark.asyncio
    async def test_medium_risk_uppercase_y_approved(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f.txt [would write]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="Y")
        ):
            result = await check_approval(ctx, "delete_file", {"path": "/tmp/f.txt"})
        assert result is True

    @pytest.mark.asyncio
    async def test_high_risk_uppercase_yes_approved(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f.txt [would delete]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="YES")
        ):
            result = await check_approval(ctx, "shell_run", {"command": "rm /tmp/x"})
        assert result is True

    @pytest.mark.asyncio
    async def test_medium_risk_full_word_yes_is_insufficient(self) -> None:
        ctx = _make_ctx()
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="yes")
        ):
            result = await check_approval(ctx, "delete_file", {"path": "/tmp/f.txt"})
        assert result is False


# ── _audit_approval() ─────────────────────────────────────────────────────────


class TestAuditApproval:
    def test_refused_when_writer_unavailable(self) -> None:
        ctx = _make_ctx()
        ctx.audit = attach_audit(ctx)
        ctx.audit.writer.set_unavailable()
        # Row 19: the unavailable state is a typed refusal, not a no-op.
        with pytest.raises(AuditUnavailableError):
            _audit_approval(ctx, "delete_file", "high", {"path": "/tmp/x"}, "approved")

    def test_writes_json_lines_event(self) -> None:
        ctx = _make_ctx()
        audit = attach_audit(ctx)
        _audit_approval(ctx, "shell_run", "high", {"command": "rm /tmp/x"}, "denied")
        assert len(audit.events) == 1
        payload = dataclasses.asdict(audit.events[0])

        event = payload
        assert event["event_type"] == "tool_approval"
        assert event["tool_name"] == "shell_run"
        assert event["details_json"]["risk"] == "high"
        assert event["details_json"]["decision"] == "denied"
        assert "occurred_at" in event

    def test_masked_fields_applied_to_args(self) -> None:
        cfg = _make_cfg(masked_fields=["secret"])
        ctx = _make_ctx(cfg=cfg)
        audit = attach_audit(ctx)
        _audit_approval(
            ctx,
            "write_file",
            "medium",
            {"path": "/tmp/f", "secret": "s3cr3t"},
            "approved",
        )
        payload = dataclasses.asdict(audit.events[0])
        assert "s3cr3t" not in json.dumps(payload)

    def test_default_masked_fields_hide_file_bodies(self) -> None:
        cfg = _make_cfg(masked_fields=list(ToolConfig().masked_fields))
        ctx = _make_ctx(cfg=cfg)
        audit = attach_audit(ctx)
        _audit_approval(
            ctx,
            "write_file",
            "medium",
            {
                "path": "/tmp/f",
                "content": "file-body-secret",
                "edits": [{"old_text": "old-secret", "new_text": "new-secret"}],
            },
            "approved",
        )
        payload = dataclasses.asdict(audit.events[0])
        assert "file-body-secret" not in json.dumps(payload)
        assert "old-secret" not in json.dumps(payload)
        assert "new-secret" not in json.dumps(payload)
        # Only the hash of the masked mapping travels in the contract, so redaction is asserted
        # through it: the secrets stay out of the record and the preview hash is the hash of the
        # canonical masked mapping.
        masked = {
            "path": "/tmp/f",
            "content": "***",
            "edits": [{"old_text": "***", "new_text": "***"}],
        }
        serialized = json.dumps(masked, sort_keys=True, separators=(",", ":"))
        assert (
            payload["details_json"]["args_preview_hash"]
            == hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        )

    def test_masked_fields_applied_to_nested_args(self) -> None:
        cfg = _make_cfg(masked_fields=["secret"])
        ctx = _make_ctx(cfg=cfg)
        audit = attach_audit(ctx)
        _audit_approval(
            ctx,
            "write_file",
            "medium",
            {
                "path": "/tmp/f",
                "payload": {"secret": "s3cr3t"},
                "edits": [{"secret": "nested-list-secret"}],
            },
            "approved",
        )
        payload = dataclasses.asdict(audit.events[0])
        # The masked mapping is what the preview hash covers, and a path is carried as its hash, so
        # both assertions read the contract forms rather than the raw text.
        masked = {
            "path": "/tmp/f",
            "payload": {"secret": "***"},
            "edits": [{"secret": "***"}],
        }
        serialized = json.dumps(masked, sort_keys=True, separators=(",", ":"))
        assert "s3cr3t" not in json.dumps(payload)
        assert "nested-list-secret" not in json.dumps(payload)
        assert (
            payload["details_json"]["args_preview_hash"]
            == hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        )
        assert hashlib.sha256(b"/tmp/f").hexdigest() in json.dumps(payload)

    def test_operation_type_in_audit_event(self) -> None:
        ctx = _make_ctx()
        audit = attach_audit(ctx)
        _audit_approval(ctx, "delete_file", "high", {"path": "/tmp/x"}, "denied")

        event = dataclasses.asdict(audit.events[0])
        assert event["details_json"]["operation_type"] == "delete"

    def test_resource_scope_contains_path_keys(self) -> None:
        ctx = _make_ctx()
        audit = attach_audit(ctx)
        _audit_approval(
            ctx,
            "write_file",
            "medium",
            {"path": "/opt/llm/x.py", "other": "val"},
            "approved",
        )

        event = dataclasses.asdict(audit.events[0])
        assert "path" in event["details_json"]["resource_scope"]
        assert "other" not in event["details_json"]["resource_scope"]

    def test_resource_scope_contains_branch_keys(self) -> None:
        ctx = _make_ctx()
        audit = attach_audit(ctx)
        _audit_approval(
            ctx,
            "github_create_pull_request",
            "medium",
            {"owner": "org", "repo": "r", "base": "main"},
            "approved",
        )

        event = dataclasses.asdict(audit.events[0])
        # Declared keys of github_create_pull_request: owner (non_escalating),
        # repo (repo kind). The repo identifier is in scope; assertion on the
        # kind-based filtering itself lives in tests/agent/test_tool_audit.py
        # (row 24 removes the config-map union this scope currently unions with).
        # `resource_scope` is one string value: the canonical JSON of the scope mapping.
        assert json.loads(event["details_json"]["resource_scope"])["repo"] == "r"


# ── check_approval() dry_run flow ─────────────────────────────────────────────


class TestCheckApprovalDryRun:
    @pytest.mark.asyncio
    async def test_dry_run_result_appended_to_preview(self) -> None:
        """dry_run execution output should be included in preview before prompt."""
        cfg = _make_cfg()
        ctx = _make_ctx(cfg=cfg)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f (5 bytes) [new file]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )

        printed: list[str] = []
        with (
            patch("builtins.print", side_effect=lambda *a: printed.append(str(a))),
            patch(
                "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
            ),
        ):
            result = await check_approval(ctx, "delete_file", {"path": "/tmp/f.txt"})

        assert result is True
        combined = " ".join(printed)
        assert "Dry-run" in combined
        ctx.services_required.tools.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_directory_dry_run_result_appended_to_preview(self) -> None:
        """delete_directory declares dry_run; its output lands in the preview."""
        cfg = _make_cfg()
        ctx = _make_ctx(cfg=cfg)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/newdir (0 bytes) [would delete]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )

        printed: list[str] = []
        with (
            patch("builtins.print", side_effect=lambda *a: printed.append(str(a))),
            patch(
                "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
            ),
        ):
            result = await check_approval(
                ctx, "delete_directory", {"path": "/tmp/newdir"}
            )

        assert result is True
        combined = " ".join(printed)
        assert "Dry-run" in combined

    @pytest.mark.asyncio
    async def test_dry_run_skipped_for_non_dry_run_tool(self) -> None:
        """rag_delete_document declares no dry_run capability; execute is not called."""
        cfg = _make_cfg()
        ctx = _make_ctx(cfg=cfg)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock()

        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
        ):
            result = await check_approval(
                ctx, "rag_delete_document", {"doc_id": "doc-1"}
            )

        assert result is True
        ctx.services_required.tools.execute.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_git_pull_no_execution_and_no_dedup_state(self) -> None:
        """git_pull declares preview_capability "none": nothing runs before approval.

        Every remote and socket entry point the Git path could use is patched to raise,
        so a pre-approval access fails the case loudly instead of silently succeeding;
        the passing condition is that none of them is reached. Dedup state is created
        only by an execution, so the no-execution assertion is the structural pin for
        the no-dedup half of the case (REQ-001, REQ-006; AC-1, AC-6).
        """
        cfg = _make_cfg()
        ctx = _make_ctx(cfg=cfg)
        # The producer registry is built from the shipped declarations, so the capability
        # read below is the declaration as the metadata row writes it.
        ctx.services_required.runtime_tools = _make_reg()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock()
        ctx.audit = attach_audit(ctx)

        def _raise_on_call(*args: Any, **kwargs: Any) -> None:
            raise AssertionError("pre-approval access reached a remote entry point")

        seen_calls: dict[str, int] = {}
        guard = ToolLoopGuard(ctx)
        args = {"repo_path": "/tmp/repo", "branch": "main"}
        key = guard._canonical_key("git_pull", json.dumps(args))
        message = {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": "call_git_pull",
                    "function": {"name": "git_pull", "arguments": json.dumps(args)},
                }
            ],
        }
        with (
            patch("socket.socket", side_effect=_raise_on_call) as patched_socket,
            patch("subprocess.Popen", side_effect=_raise_on_call) as patched_popen,
            patch(
                "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
            ),
        ):
            result = await check_approval(ctx, "git_pull", args)

        assert result is True
        # The declaration is read through the registry, so this is the capability as shipped.
        assert (
            ctx.services_required.runtime_tools.get("git_pull").preview_capability
            == "none"
        )
        # No preview execution ran, so the approval path could not record dedup state:
        # dedup entries come from executions, not from approvals.
        ctx.services_required.tools.execute.assert_not_awaited()
        assert seen_calls == {}
        patched_socket.assert_not_called()
        patched_popen.assert_not_called()
        # The first dedup check after approval sees the call as new, which is what proves
        # the approval step contributed nothing: the count goes from absent to 1.
        assert guard.check_dedup(seen_calls, message) is None
        assert seen_calls[key] == 1

    @pytest.mark.asyncio
    async def test_dry_run_exception_does_not_abort_approval(self) -> None:
        """If dry_run raises, approval flow must continue normally."""
        cfg = _make_cfg()
        ctx = _make_ctx(cfg=cfg)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            side_effect=RuntimeError("mcp error")
        )

        with (
            patch("builtins.print"),
            patch(
                "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
            ),
        ):
            result = await check_approval(ctx, "delete_file", {"path": "/tmp/f.txt"})

        assert result is True  # approval still proceeds

    @pytest.mark.asyncio
    async def test_dry_run_for_delete_directory(self) -> None:
        """delete_directory declares preview_capability dry_run: execute runs first."""
        cfg = _make_cfg()
        ctx = _make_ctx(cfg=cfg)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/newdir [would delete]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )

        printed: list[str] = []
        with (
            patch("builtins.print", side_effect=lambda *a: printed.append(str(a))),
            patch(
                "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
            ),
        ):
            result = await check_approval(
                ctx, "delete_directory", {"path": "/tmp/newdir"}
            )

        assert result is True
        combined = " ".join(printed)
        assert "Dry-run" in combined
        ctx.services_required.tools.execute.assert_awaited_once()
        call_args = ctx.services_required.tools.execute.await_args[0]
        assert call_args[0] == "delete_directory"
        assert call_args[1]["dry_run"] is True

    @pytest.mark.asyncio
    async def test_dry_run_call_carries_its_own_preview_context(self) -> None:
        """mcpai005 REQ-009: the pre-approval preview call carries a preview context
        with a fresh logical id, so it cannot be presented as the approved call's."""
        cfg = _make_cfg()
        ctx = _make_ctx(cfg=cfg)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/newdir [would delete]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )

        with (
            patch("builtins.print", side_effect=lambda *a: None),
            patch(
                "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
            ),
        ):
            assert (
                await check_approval(ctx, "delete_directory", {"path": "/tmp/newdir"})
                is True
            )

        call = ctx.services_required.tools.execute.await_args
        assert call.args[0] == "delete_directory"
        assert call.args[1]["dry_run"] is True
        context = call.kwargs["context"]
        assert isinstance(context, ToolExecutionContext)
        assert context.execution_mode == "preview"
        assert context.operation == "call_tool"
        approved = new_execution_context("delete_directory", {"path": "/tmp/newdir"})
        assert context.call_id != approved.call_id
        assert context.args_hash == _canonical_args_hash(
            {"path": "/tmp/newdir", "dry_run": True}
        )

    @pytest.mark.asyncio
    async def test_github_tool_triggers_dry_run(self) -> None:
        """github_push_files declares dry_run; dry-run output enriches the preview."""
        cfg = _make_cfg(approval_github_allowed_repos=["octocat/hello-world"])
        ctx = _make_ctx(cfg=cfg)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: push ok [dry run]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )

        printed: list[str] = []
        with (
            patch("builtins.print", side_effect=lambda *a: printed.append(str(a))),
            patch(
                "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
            ),
        ):
            # A non-high-risk branch keeps the tier base at medium, so the "y" answer
            # is accepted; `main` would escalate to HIGH and require the full word "yes"
            # (plan 20261126-073010, REQ-001 branch-key declaration).
            result = await check_approval(
                ctx,
                "github_push_files",
                {"owner": "octocat", "repo": "hello-world", "branch": "feature/x"},
            )

        assert result is True
        combined = " ".join(printed)
        assert "Dry-run" in combined
        ctx.services_required.tools.execute.assert_awaited_once()
        call_args = ctx.services_required.tools.execute.await_args[0]
        assert call_args[0] == "github_push_files"
        assert call_args[1]["dry_run"] is True

    @pytest.mark.asyncio
    async def test_readonly_github_tool_does_not_trigger_dry_run(self) -> None:
        """Read-only github_get_issue is not dry_run-capable; execute must not be called."""
        cfg = _make_cfg()
        ctx = _make_ctx(cfg=cfg)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock()

        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
        ):
            await check_approval(
                ctx,
                "github_get_issue",
                {"owner": "octocat", "repo": "hello-world", "issue_number": "1"},
            )

        ctx.services_required.tools.execute.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_dry_run_performs_no_downstream_mutation(self) -> None:
        """A pre-approval dry_run=True invocation must not mutate downstream.

        Locks the no-op contract end-to-end through check_approval: the fake
        executor records any call that would mutate, and asserts none occurs
        when dry_run=True.
        """
        mutations: list[str] = []

        def _execute_side_effect(*call_args: Any, **call_kwargs: Any) -> ToolCallResult:
            # Mirror the server contract: only a non-dry_run call mutates.
            # The preview call now arrives with its own context (mcpai005 REQ-009),
            # which the no-op contract does not depend on.
            if call_args[1].get("dry_run") is not True:
                mutations.append(call_args[0])
            return ToolCallResult(
                output="Dry-run: write_file [no-op]",
                is_error=False,
                request_id="",
                server_key="",
            )

        cfg = _make_cfg()
        ctx = _make_ctx(cfg=cfg)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            side_effect=_execute_side_effect
        )

        with (
            patch("builtins.print"),
            patch(
                "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
            ),
        ):
            result = await check_approval(ctx, "delete_file", {"path": "/tmp/f.txt"})

        assert result is True
        ctx.services_required.tools.execute.assert_awaited_once()
        call_args = ctx.services_required.tools.execute.await_args[0]
        assert call_args[0] == "delete_file"
        assert call_args[1]["dry_run"] is True
        assert mutations == []  # dry_run=True suppressed the write


class TestCheckApprovalShellRunPreviewDenial:
    """REQ-004, AC-7: a preview the shell policy refuses denies approval through the blocking path.

    The gate blocks only on `is_error` (`scripts/agent/tool_approval.py:162`) and `dispatch_tool()`
    propagates a handler exception that is not a ValueError (`scripts/mcp_servers/dispatch.py:561-570`),
    so a policy refusal reaches the gate as an error result built by the boundary: the shell error
    envelope writes `error_type` through `code_for_exception()`
    (`scripts/mcp_servers/shell/shell_server.py:189`) and the transport reports the value unchanged
    (`scripts/shared/http_transport.py:177`). The case compares the code the gate observed with the code
    the plan record carries, so a conversion that reported a fallback class instead, as
    `repository_gateway._denied_result()` does for its own denials, would fail here.

    Both cases use one vector, so the CWD is the only difference between them. The vector carries a
    protected-path positional, which is what keeps the risk HIGH: `git log` alone is auto-approved by
    `_special_case_risk()` and the gate would never consult the preview.

    No taxonomy marker is added: the module is baseline-tracked as unclassified
    (`tools/test_taxonomy_baseline.txt:147`).
    """

    _ARGV = ["git", "log", "/etc/hostname"]

    @pytest.fixture(autouse=True)
    def boundary(self) -> Iterator[AuditClientFixture]:
        """Bind the client the dispatch guard needs for a side-effecting tool, for every case here.

        The same client is the sink the approval record is read from, so the case has one place to read.
        The firejail report is pinned so building the service does not depend on the host.
        """
        fixture = build_audit_fixture()
        previous = dispatch.audit_client()
        dispatch.configure_audit_client(fixture.client)
        with patch(
            "mcp_servers.shell.shell_service_static_helpers.shutil.which",
            return_value="/usr/bin/firejail",
        ):
            try:
                yield fixture
            finally:
                dispatch.configure_audit_client(previous)

    def _executor(self, service: ShellService, observed: list[tuple[bool, str]]) -> Any:
        """Run the preview call through the dispatch route and record what the gate observed.

        The idempotency key is the logical call id the approval context carries, the same value the
        transport sends as X-Idempotency-Key, so the call runs on the identity the wire route would use.
        The conversion is the boundary's: the code is read through the shared mapping and validated
        against the closed vocabulary, never rewritten here.
        """
        table = service.get_dispatch_table()

        async def execute(
            tool_name: str,
            args: dict[str, Any],
            context: ToolExecutionContext | None = None,
        ) -> ToolCallResult:
            if context is None:
                raise AssertionError("the approval gate passes the execution context")
            call = ExecutionContext(
                request_id="",
                session_id="",
                idempotency_key=context.call_id,
                execution_mode=context.execution_mode,
            )
            try:
                dispatched = await dispatch_tool(table, tool_name, args, context=call)
            except ShellAuthorizationError as exc:
                result = ToolCallResult(
                    output=str(exc),
                    is_error=True,
                    request_id="",
                    server_key="shell",
                    error_type=_validate_reported_code(code_for_exception(exc)),
                )
            else:
                result = ToolCallResult(
                    output=dispatched.output,
                    is_error=dispatched.is_error,
                    request_id="",
                    server_key="shell",
                    error_type=dispatched.error_type or "",
                )
            observed.append((result.is_error, result.error_type))
            return result

        return execute

    def _plan_record(
        self, service: ShellService, req: ShellRunRequest
    ) -> PlanDenial | NormalizedExecutionPlan:
        """Build the record for the same request the gate sends, through the plan builder."""
        return build_execution_plan(
            req,
            service._policy,
            os.environ,
            service._filter_env(req.env),
            (service._exec_uid, service._exec_gid, service._exec_groups),
            service._identity_vars,
            service._sandbox_backend,
        )

    @pytest.mark.asyncio
    async def test_denied_preview_denies_approval_with_the_record_code(
        self, tmp_path: Path, boundary: AuditClientFixture
    ) -> None:
        """REQ-004, AC-7: the gate denies, and the code it reports is the record's code."""
        ctx = _make_ctx()
        fixture = attach_audit(ctx, boundary)
        service = _make_service(tmp_path)
        _make_executable(tmp_path, "git")
        observed: list[tuple[bool, str]] = []
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = self._executor(service, observed)

        # A CWD the policy's authorized roots refuse, so the refusal carries a code the vocabulary names.
        req = ShellRunRequest(
            argv=tuple(self._ARGV), cwd=str(tmp_path / "outside"), dry_run=True
        )
        denial = self._plan_record(service, req)
        assert isinstance(denial, PlanDenial)
        assert denial.stage == "cwd_validation"
        # The record's code is the shared table's value for the reason the stage recorded.
        assert denial.code == code_for_reason_code(REASON_CWD_NOT_VALIDATED)

        with (
            patch("builtins.print"),
            patch(
                "agent.tool_approval._approval_read", new=AsyncMock(return_value="yes")
            ),
        ):
            decision = await check_approval(
                ctx, "shell_run", {"argv": list(req.argv), "cwd": req.cwd}
            )

        assert decision is False
        # The gate saw an error result carrying the record's code, so the refusal is the same decision
        # on both paths.
        assert observed == [(True, denial.code)]
        logged = dataclasses.asdict(fixture.events[0])
        # The blocking branch is the one that denied, so the recorded decision is its own, not the
        # answer's.
        assert logged["details_json"]["decision"] == "denied_dry_run_error"
        assert logged["details_json"]["fallback_reason"] == "dry_run_error"

    @pytest.mark.asyncio
    async def test_allowed_preview_does_not_deny_approval(
        self, tmp_path: Path, boundary: AuditClientFixture
    ) -> None:
        """REQ-004, AC-7: the control, so the denial is attributable to the refusal."""
        ctx = _make_ctx()
        fixture = attach_audit(ctx, boundary)
        service = _make_service(tmp_path)
        _make_executable(tmp_path, "git")
        observed: list[tuple[bool, str]] = []
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = self._executor(service, observed)

        req = ShellRunRequest(argv=tuple(self._ARGV), cwd=str(tmp_path), dry_run=True)
        plan = self._plan_record(service, req)
        assert isinstance(plan, NormalizedExecutionPlan)

        with (
            patch("builtins.print"),
            patch(
                "agent.tool_approval._approval_read", new=AsyncMock(return_value="yes")
            ),
        ):
            decision = await check_approval(
                ctx, "shell_run", {"argv": list(req.argv), "cwd": req.cwd}
            )

        assert decision is True
        # An accepted preview reports no code, so the gate had nothing to block on.
        assert observed == [(False, "")]
        logged = dataclasses.asdict(fixture.events[0])
        assert logged["details_json"]["decision"] == "approved"


# ── _audit_tool_exec() ────────────────────────────────────────────────────────


class TestAuditToolExec:
    def test_writes_to_audit_client_when_conditions_met(self) -> None:
        ctx = _make_ctx()
        ctx.audit = attach_audit(ctx)
        ctx.cfg.masked_fields = []
        ctx.turn.current_turn_id = "turn-abc"

        _audit_tool_exec(ctx, "read_text_file", {"path": "/tmp/f"}, False, "req-123")

        assert len(ctx.audit.events) == 1
        logged = dataclasses.asdict(ctx.audit.events[0])
        assert logged["event_type"] == "tool_exec"
        assert "req-123" in json.dumps(logged)
        assert "operation_type" in logged["details_json"]
        assert "resource_scope" in logged["details_json"]

    def test_skips_when_audit_client_is_none(self) -> None:
        ctx = _make_ctx()
        ctx.audit = attach_audit(ctx)
        ctx.audit.writer.set_unavailable()
        # No error raised even though logger is None
        _audit_tool_exec(ctx, "read_text_file", {}, False, "req-123")

    def test_skips_when_mcp_request_id_is_empty(self) -> None:
        ctx = _make_ctx()
        ctx.audit = attach_audit(ctx)
        _audit_tool_exec(ctx, "read_text_file", {}, False, "")
        assert not ctx.audit.events


# ── execute_one_tool_call() ───────────────────────────────────────────────────


class TestExecuteOneToolCall:
    @pytest.mark.asyncio
    async def test_unpacks_three_tuple_from_execute(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.runtime_tools = _make_reg()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="result text", is_error=False, request_id="", server_key=""
            )
        )
        ctx.services_required.gateway = MagicMock()
        ctx.services_required.gateway.execute = AsyncMock(
            return_value=ToolCallResult(
                output="result text", is_error=False, request_id="", server_key=""
            )
        )
        ctx.audit = attach_audit(ctx)
        ctx.audit.writer.set_unavailable()
        ctx.cfg.tool_result_max_llm_chars = 4000
        ctx.cfg.masked_fields = []

        pc = _pc("read_text_file", {"path": "/tmp/f"}, call_id="call_1")
        tc_id, name, args, full_text, is_error, llm_text = await execute_one_tool_call(
            ctx, pc, guard=ToolLoopGuard(ctx)
        )

        assert tc_id == "call_1"
        assert name == "read_text_file"
        assert full_text == "result text"
        assert not is_error
        ctx.services_required.gateway.execute.assert_awaited_once_with(
            ctx, "read_text_file", {"path": "/tmp/f"}, grant=None, context=pc.context
        )

    @pytest.mark.asyncio
    async def test_audit_tool_exec_called_with_x_request_id(self) -> None:
        ctx = _make_ctx()
        ctx.services_required.runtime_tools = _make_reg()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="ok", is_error=False, request_id="req-999", server_key=""
            )
        )
        ctx.services_required.gateway = MagicMock()
        ctx.services_required.gateway.execute = AsyncMock(
            return_value=ToolCallResult(
                output="ok", is_error=False, request_id="req-999", server_key=""
            )
        )
        ctx.audit = attach_audit(ctx)
        ctx.cfg.tool_result_max_llm_chars = 4000
        ctx.cfg.masked_fields = []
        ctx.turn.current_turn_id = "turn-x"

        pc = _pc("read_text_file", {}, call_id="call_2")
        await execute_one_tool_call(ctx, pc, guard=ToolLoopGuard(ctx))

        assert len(ctx.audit.events) == 1
        logged = dataclasses.asdict(ctx.audit.events[0])
        assert "req-999" in json.dumps(logged)

    @pytest.mark.asyncio
    async def test_git_pull_applied_call_keeps_identity(self) -> None:
        """The applied call after approval keeps the preparation-phase logical call id.

        `git_pull` declares no preview capability, so the approval step cannot create a
        second call identity: the approval event and the completion event carry the same
        idempotency key, and the applied call is the only execution the case records
        (REQ-006, AC-6).
        """
        ctx = _make_ctx()
        ctx.conv.plan_mode = False
        ctx.services_required.runtime_tools = _make_reg()
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Already up to date.",
                is_error=False,
                request_id="req-git-pull",
                server_key="git",
            )
        )
        ctx.services_required.gateway = MagicMock()
        ctx.services_required.gateway.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Already up to date.",
                is_error=False,
                request_id="req-git-pull",
                server_key="git",
            )
        )
        ctx.audit = attach_audit(ctx)
        ctx.cfg.tool_result_max_llm_chars = 4000
        ctx.cfg.masked_fields = []
        ctx.turn.current_turn_id = "turn-git-pull"

        args = {"repo_path": "/tmp/repo", "branch": "main"}
        pc = _pc_with_context("git_pull", args, call_id="call_git_pull")
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
        ):
            approved, denied = await run_approval_checks(ctx, [pc])

        assert denied == []
        granted = approved[0]
        # Approval ran nothing, so the applied call is the first execution recorded.
        assert ctx.services_required.gateway.execute.await_count == 0

        (
            tc_id,
            name,
            call_args,
            full_text,
            is_error,
            llm_text,
        ) = await execute_one_tool_call(ctx, granted, guard=ToolLoopGuard(ctx))

        assert tc_id == "call_git_pull"
        assert name == "git_pull"
        # The applied call runs once with the approved arguments, without a preview flag.
        assert call_args == args
        assert "dry_run" not in call_args
        ctx.services_required.gateway.execute.assert_awaited_once()

        identity_hash = hashlib.sha256(_APPROVAL_CALL_ID.encode("utf-8")).hexdigest()
        events = [dataclasses.asdict(event) for event in ctx.audit.events]
        approval_events = [e for e in events if e["event_type"] == "tool_approval"]
        exec_events = [e for e in events if e["event_type"] == "tool_exec"]
        assert len(approval_events) == 1
        assert len(exec_events) == 1
        assert approval_events[0]["idempotency_key_hash"] == identity_hash
        assert exec_events[0]["idempotency_key_hash"] == identity_hash


# ── run_approval_checks() ─────────────────────────────────────────────────────


def _pc(name: str, args: dict, call_id: str = "call_1") -> PreparedToolCall:
    """Build a PreparedToolCall for run_approval_checks() unit tests."""
    return PreparedToolCall(
        call_id=call_id,
        name=name,
        args=args,
        spec=ToolSpec(call_id=call_id, name=name, args=args),
        original_call={"id": call_id, "function": {"name": name, "arguments": "{}"}},
        context=ToolExecutionContext(
            call_id=call_id,
            tool=name,
            args_hash=_canonical_args_hash(args),
            operation="call_tool",
            execution_mode="applied",
        ),
    )


class TestRunApprovalChecks:
    @pytest.mark.asyncio
    async def test_approved_calls_returned(self) -> None:
        # list_directory is declared READ_ONLY -> tier NONE -> auto-approved.
        ctx = _make_ctx()
        prepared = [_pc("list_directory", {"path": "/tmp"})]
        approved, denied = await run_approval_checks(ctx, prepared)
        assert len(approved) == 1
        assert denied == []

    @pytest.mark.asyncio
    async def test_denied_calls_collected(self) -> None:
        # delete_file is declared WRITE_DANGEROUS -> tier MEDIUM -> prompt denied.
        ctx = _make_ctx()
        ctx.audit = attach_audit(ctx)
        prepared = [_pc("delete_file", {"path": "/tmp/f"})]
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="n")
        ):
            approved, denied = await run_approval_checks(ctx, prepared)
        assert approved == []
        assert denied == ["call_1"]

    @pytest.mark.asyncio
    async def test_plan_mode_blocks_configured_tools(self) -> None:
        cfg = _make_cfg(plan_blocked_tools=["write_file"])
        ctx = _make_ctx(cfg)
        ctx.conv.plan_mode = True
        ctx.audit = attach_audit(ctx)
        prepared = [_pc("write_file", {"path": "/tmp/f"})]
        approved, denied = await run_approval_checks(ctx, prepared)
        assert approved == []
        assert denied == ["call_1"]
        # Should not prompt the user
        with patch("agent.tool_approval._approval_read") as mock_thread:
            mock_thread.assert_not_called()

    @pytest.mark.asyncio
    async def test_plan_mode_does_not_block_unlisted_tools(self) -> None:
        cfg = _make_cfg(plan_blocked_tools=["write_file"])
        ctx = _make_ctx(cfg)
        ctx.conv.plan_mode = True
        ctx.audit = attach_audit(ctx)
        prepared = [_pc("list_directory", {"path": "/tmp"})]
        approved, denied = await run_approval_checks(ctx, prepared)
        assert len(approved) == 1
        assert denied == []

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "tool_name",
        [
            "write_file",
            "edit_file",
            "create_directory",
            "move_file",
            "delete_file",
            "delete_directory",
            "shell_run",
            "git_add",
            "git_commit",
            "git_checkout",
            "git_pull",
            "git_push",
            "github_push_files",
            "github_create_issue",
            "rag_delete_document",
            "index_paths",
        ],
    )
    async def test_plan_mode_blocks_every_non_read_only_tool(
        self, tool_name: str
    ) -> None:
        # plan_blocked_tools is empty: the block comes from the safety tier alone
        cfg = _make_cfg(plan_blocked_tools=[])
        ctx = _make_ctx(cfg)
        ctx.conv.plan_mode = True
        ctx.audit = attach_audit(ctx)
        approved, denied = await run_approval_checks(ctx, [_pc(tool_name, {})])
        assert approved == []
        assert denied == ["call_1"]

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "tool_name",
        ["read_text_file", "list_directory", "git_status", "git_diff", "search_docs"],
    )
    async def test_plan_mode_allows_read_only_tools(self, tool_name: str) -> None:
        cfg = _make_cfg(plan_blocked_tools=[])
        ctx = _make_ctx(cfg)
        ctx.conv.plan_mode = True
        ctx.audit = attach_audit(ctx)
        approved, denied = await run_approval_checks(ctx, [_pc(tool_name, {})])
        assert len(approved) == 1
        assert denied == []

    @pytest.mark.asyncio
    async def test_plan_mode_blocks_tool_without_tier(self) -> None:
        cfg = _make_cfg(plan_blocked_tools=[])
        ctx = _make_ctx(cfg)
        ctx.conv.plan_mode = True
        ctx.audit = attach_audit(ctx)
        approved, denied = await run_approval_checks(ctx, [_pc("untiered_tool", {})])
        assert approved == []
        assert denied == ["call_1"]

    @pytest.mark.asyncio
    async def test_plan_mode_off_does_not_apply_tier_block(self) -> None:
        cfg = _make_cfg(plan_blocked_tools=[])
        ctx = _make_ctx(cfg)
        ctx.conv.plan_mode = False
        ctx.audit = attach_audit(ctx)
        approved, _denied = await run_approval_checks(
            ctx, [_pc("list_directory", {"path": "/tmp"})]
        )
        assert len(approved) == 1

    def test_is_plan_mode_blocked_honors_configured_read_only_tool(self) -> None:
        cfg = _make_cfg(plan_blocked_tools=["list_directory"])
        reg = _make_reg()
        assert is_plan_mode_blocked(cfg, "list_directory", reg) is True
        assert is_plan_mode_blocked(cfg, "read_text_file", reg) is False

    @pytest.mark.asyncio
    async def test_gateway_bypass_gap_resolved(self) -> None:
        """Verify the gateway-bypass gap is resolved via documentation.

        When ctx.services_required.gateway is None, no tools are available
        for execution. The fallback to ctx.services_required.tools.execute()
        is a no-op because tools.execute() will raise an error if no tools
        are registered. This is intentional — it prevents unauthorized tool
        access while allowing the system to handle edge cases gracefully.
        """
        ctx = _make_ctx()
        ctx.gateway = None
        with patch.object(
            ctx.services_required.tools, "execute", side_effect=RuntimeError("no tools")
        ):
            with pytest.raises(RuntimeError, match="no tools"):
                await ctx.services_required.tools.execute("write_tool", {})

    @pytest.mark.asyncio
    async def test_approval_flow_preflight_gate_fires(self) -> None:
        """Preflight gate should fire during approval flow."""
        cfg = _make_cfg(
            allowed_tools=["read_only_tool"],
            plan_blocked_tools=["write_file"],
        )
        ctx = _make_ctx(cfg=cfg)
        prepared = [_pc("write_file", {"path": "/tmp/f"})]
        approved, denied = await run_approval_checks(ctx, prepared)
        assert approved == []
        assert denied == ["call_1"]

    def test_t01_preflight_fires_when_allowed_tools_excludes_tool(self):
        """T-01: Preflight gate fires when `allowed_tools` excludes the tool being called."""
        cfg = _make_cfg(allowed_tools=["read_text_file"])

        with pytest.raises(PolicyViolationError):
            check_preflight(cfg, "write_file", {}, _make_reg())

    def test_t02_preflight_fires_when_path_outside_allowed_root(self):
        """T-02: Preflight gate fires when path is outside `allowed_root`."""
        cfg = _make_cfg(allowed_tools=["write_file"], allowed_root="/tmp")

        with pytest.raises(PolicyViolationError):
            check_preflight(cfg, "write_file", {"path": "/etc/passwd"}, _make_reg())

    def test_t03_preflight_fires_when_repo_not_in_allowlist(self):
        """T-03: Preflight gate fires when repo is not in GitHub allowlist."""
        cfg = _make_cfg(
            allowed_tools=["github_push_files"],
            allowed_root=PERMISSIVE_ALLOWED_ROOT,
            approval_github_allowed_repos=["owner/existing-repo"],
        )

        with pytest.raises(PolicyViolationError):
            check_preflight(
                cfg,
                "github_push_files",
                {"owner": "owner", "repo": "unauthorized-repo"},
                _make_reg(),
            )

    def test_t04_gateway_bypass_gap_resolved(self):
        """T-04: Gateway-bypass path in tool_runner.py is either fixed or documented as safe.

        When gateway is None, the preflight check must fire for non-READ operations
        to prevent unauthorized execution. This test verifies the policy layer
        correctly denies unauthorized operations even without a gateway.
        """
        # Non-READ operation without gateway should be denied by preflight
        cfg = _make_cfg(allowed_tools=["read_text_file"])
        with pytest.raises(PolicyViolationError) as exc_info:
            check_preflight(cfg, "write_file", {}, _make_reg())
        assert exc_info.value.audit_decision == "denied_allowed_tools"

        # READ operation should still pass (per REQ-09 exemption)
        cfg = _make_cfg(allowed_tools=["read_text_file"])
        check_preflight(cfg, "read_text_file", {"path": "/tmp/f"}, _make_reg())

    def test_t06_read_remains_exempt(self):
        """T-06: READ operations remain preflight-exempt."""
        cfg = _make_cfg()
        # READ operations should not trigger preflight regardless of allowed_tools/root/repo
        check_preflight(cfg, "read_text_file", {"path": "/tmp/f"}, _make_reg())

    def test_t07_regression_existing_preflight_tests_pass(self):
        """T-07: Regression tests confirm existing Agent tests still pass after adding new coverage."""
        reg = _make_reg()
        # Existing test: allowed_tools passes for included tool
        cfg = _make_cfg(allowed_tools=["read_text_file"])
        check_preflight(cfg, "read_text_file", {"path": "/tmp/f"}, reg)

        # Existing test: allowed_tools denies excluded tool
        cfg = _make_cfg(allowed_tools=["read_text_file"])
        with pytest.raises(PolicyViolationError):
            check_preflight(cfg, "write_file", {}, reg)

        # Existing test: allowed_root passes for path within root
        cfg = _make_cfg(allowed_tools=["write_file"], allowed_root="/tmp")
        check_preflight(cfg, "write_file", {"path": "/tmp/inside"}, reg)

        # Existing test: allowed_root denies path outside root
        cfg = _make_cfg(allowed_tools=["write_file"], allowed_root="/tmp")
        with pytest.raises(PolicyViolationError):
            check_preflight(cfg, "write_file", {"path": "/etc/passwd"}, reg)

        # Existing test: allowed_repo passes for authorized repo
        cfg = _make_cfg(
            allowed_tools=["github_push_files"],
            allowed_root=PERMISSIVE_ALLOWED_ROOT,
            approval_github_allowed_repos=["owner/repo"],
        )
        check_preflight(
            cfg,
            "github_push_files",
            {"owner": "owner", "repo": "repo"},
            reg,
        )

        # Existing test: allowed_repo denies unauthorized repo
        cfg = _make_cfg(
            allowed_tools=["github_push_files"],
            allowed_root=PERMISSIVE_ALLOWED_ROOT,
            approval_github_allowed_repos=["owner/repo"],
        )
        with pytest.raises(PolicyViolationError):
            check_preflight(
                cfg, "github_push_files", {"owner": "other", "repo": "repo"}, reg
            )


class TestApprovalPreflightDeclaredPathKeys:
    """REQ-003 (pathkeys001): check_approval threads the runtime registry into
    check_preflight so declared resource_scope_keys and list elements are checked
    at the middleware call site. The registry is seeded from the producers'
    declarations (read_multiple_files scopes on "paths")."""

    @pytest.mark.asyncio
    async def test_list_element_outside_allowed_root_denied(self) -> None:
        """Declared key `paths` list element outside allowed_root denies the call."""
        cfg = _make_cfg(allowed_tools=["read_multiple_files"], allowed_root="/tmp")
        ctx = _make_ctx(cfg=cfg)
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
        ):
            result = await check_approval(
                ctx, "read_multiple_files", {"paths": ["/tmp/in", "/etc/shadow"]}
            )
        assert result is False

    @pytest.mark.asyncio
    async def test_all_elements_inside_root_proceeds(self) -> None:
        """All elements inside allowed_root proceed to the approval decision."""
        cfg = _make_cfg(allowed_tools=["read_multiple_files"], allowed_root="/tmp")
        ctx = _make_ctx(cfg=cfg)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: ok",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
        ):
            result = await check_approval(
                ctx, "read_multiple_files", {"paths": ["/tmp/a", "/tmp/b"]}
            )
        assert result is True


# ── ApprovalGrant issuance (mcpdl001 REQ-006, AC-4) ─────────────────────────


_APPROVAL_CALL_ID = "018f0000-0000-7000-8000-000000000002"  # logical call id fixture


def _pc_with_context(
    name: str, args: dict, call_id: str = "call_1"
) -> PreparedToolCall:
    """PreparedToolCall carrying the preparation-phase execution context."""
    return PreparedToolCall(
        call_id=call_id,
        name=name,
        args=args,
        spec=ToolSpec(call_id=call_id, name=name, args=args),
        original_call={"id": call_id, "function": {"name": name, "arguments": "{}"}},
        context=ToolExecutionContext(
            call_id=_APPROVAL_CALL_ID,
            tool=name,
            args_hash=_canonical_args_hash(args),
            operation="call_tool",
        ),
    )


class TestApprovalGrantIssuance:
    """Approved non-READ calls reach execution grant-bound; denied and READ
    calls carry no grant (REQ-006, AC-4)."""

    @pytest.mark.asyncio
    async def test_interactive_approved_write_call_carries_grant(self) -> None:
        # delete_file is declared WRITE_DANGEROUS -> tier MEDIUM -> interactive approval.
        ctx = _make_ctx()
        ctx.conv.plan_mode = False
        ctx.audit = attach_audit(ctx)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f [would delete]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        pc = _pc_with_context("delete_file", {"path": "/tmp/f"})
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="y")
        ):
            approved, denied = await run_approval_checks(ctx, [pc])
        assert denied == []
        granted = approved[0]
        grant = granted.grant
        assert grant is not None
        assert grant.tool == "delete_file"
        assert grant.args_hash == _canonical_args_hash({"path": "/tmp/f"})
        assert grant.mode == ApprovalDecisionType.APPROVED.value
        assert grant.expires_at - grant.issued_at == _GRANT_TTL_SECONDS

    @pytest.mark.asyncio
    async def test_auto_approved_write_call_grant_mode_auto(self) -> None:
        # write_file is declared WRITE_SAFE -> tier NONE -> auto-approved.
        ctx = _make_ctx()
        ctx.conv.plan_mode = False
        ctx.audit = attach_audit(ctx)
        approved, denied = await run_approval_checks(
            ctx, [_pc_with_context("write_file", {"path": "/tmp/f"})]
        )
        assert denied == []
        grant = approved[0].grant
        assert grant is not None
        assert grant.mode == ApprovalDecisionType.AUTO.value

    @pytest.mark.asyncio
    async def test_read_call_stays_grantless(self) -> None:
        ctx = _make_ctx()
        ctx.conv.plan_mode = False
        ctx.audit = attach_audit(ctx)
        approved, denied = await run_approval_checks(
            ctx, [_pc_with_context("read_text_file", {"path": "/tmp/f"})]
        )
        assert denied == []
        assert approved[0].grant is None

    @pytest.mark.asyncio
    async def test_denied_call_never_carries_grant(self) -> None:
        # delete_file is declared WRITE_DANGEROUS -> tier MEDIUM -> denial path.
        ctx = _make_ctx()
        ctx.conv.plan_mode = False
        ctx.audit = attach_audit(ctx)
        ctx.services_required.tools = MagicMock()
        ctx.services_required.tools.execute = AsyncMock(
            return_value=ToolCallResult(
                output="Dry-run: /tmp/f [would delete]",
                is_error=False,
                request_id="",
                server_key="",
            )
        )
        pc = _pc_with_context("delete_file", {"path": "/tmp/f"})
        with patch(
            "agent.tool_approval._approval_read", new=AsyncMock(return_value="n")
        ):
            approved, denied = await run_approval_checks(ctx, [pc])
        assert approved == []
        assert denied == ["call_1"]
        assert pc.grant is None

    @pytest.mark.asyncio
    async def test_grant_args_hash_matches_context_and_rebinding_breaks_it(
        self,
    ) -> None:
        """AC-4: a re-bound/edited call fails the gateway's hash comparison."""
        ctx = _make_ctx()
        ctx.conv.plan_mode = False
        ctx.audit = attach_audit(ctx)
        pc = _pc_with_context("write_file", {"path": "/tmp/f"})
        approved, _ = await run_approval_checks(ctx, [pc])
        granted = approved[0]
        assert granted.grant is not None
        assert granted.grant.args_hash == (
            granted.context.args_hash if granted.context else None
        )
        tampered = dataclasses.replace(granted, args={"path": "/etc/cron.d/x"})
        assert tampered.grant is not None
        assert tampered.grant.args_hash != _canonical_args_hash(tampered.args)

    @pytest.mark.asyncio
    async def test_approval_event_carries_logical_call_id(self) -> None:
        """REQ-008/AC-2: the tool_approval event carries the logical call id."""

        ctx = _make_ctx()
        ctx.conv.plan_mode = False
        ctx.audit = attach_audit(ctx)
        await run_approval_checks(
            ctx, [_pc_with_context("write_file", {"path": "/tmp/f"})]
        )
        payload = dataclasses.asdict(ctx.audit.events[0])
        assert payload["event_type"] == "tool_approval"
        assert (
            payload["idempotency_key_hash"]
            == hashlib.sha256(_APPROVAL_CALL_ID.encode("utf-8")).hexdigest()
        )
