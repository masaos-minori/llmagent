"""tests/test_repository_gateway.py
Tests for RepositoryGateway: policy enforcement, approval bypass for reads,
audit silence (the runner records every result), and denied results.
"""

from __future__ import annotations

import dataclasses
import logging
import time
from collections.abc import Mapping
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from agent.config_builders import build_agent_config
from agent.repository_gateway import RepositoryGateway
from agent.shared.models import ApprovalGrant
from agent.tool_enums import ApprovalDecisionType, OperationType
from agent.tool_exceptions import PolicyViolationError
from agent.tool_loop_guard import ToolLoopGuard
from agent.tool_preparation import PreparedToolCall, _canonical_args_hash
from agent.tool_runner import execute_one_tool_call
from audit_store.client import AuditUnavailableError
from shared.mcp_config import McpServerConfig, TransportType
from shared.mcp_health import McpServerHealthRegistry
from shared.tool_executor import ToolExecutor
from shared.tool_spec import ToolSpec
from shared.transport_dto import ToolCallResult, ToolExecutionContext
from shared.write_outcome import APPLIED_AUDIT_FAILED

from tests.agent._config_test_defaults import (
    ALL_TOOL_NAMES,
    PERMISSIVE_ALLOWED_ROOT,
    PERMISSIVE_SQLITE_VEC_SO,
    SHIPPED_DB_PATH_KEYS,
)
from tests.conftest import AuditClientFixture, attach_audit


def _make_gateway(
    cfg=None, executor=None, audit_client: AuditClientFixture | None = None
):
    if cfg is None:
        cfg = MagicMock()
    if executor is None:
        executor = AsyncMock()
    return RepositoryGateway(executor=executor, cfg=cfg)


def _make_ctx():
    workflow = SimpleNamespace(workflow_id=None)
    ctx = SimpleNamespace(
        cfg=MagicMock(),
        services=SimpleNamespace(gateway=None, tools=AsyncMock()),
        services_required=SimpleNamespace(
            gateway=None, tools=AsyncMock(), runtime_tools=None
        ),
        turn=SimpleNamespace(current_turn_id="turn-1"),
        workflow=workflow,
    )
    # A gated write is audit-required, so the slot must hold an available client.
    attach_audit(ctx)
    return ctx


_SEAM_CALL_ID = "018f0000-0000-7000-8000-0000000000aa"


def _context(
    name: str, args: dict, execution_mode: str = "applied", call_id: str = _SEAM_CALL_ID
) -> ToolExecutionContext:
    """The logical-call context every gateway call now requires (mcpcallref001 REQ-001)."""
    return ToolExecutionContext(
        call_id=call_id,
        tool=name,
        args_hash=_canonical_args_hash(args),
        operation="call_tool",
        execution_mode=execution_mode,
    )


def _grant(name: str, args: dict) -> ApprovalGrant:
    """ApprovalGrant matching what tool_approval issues for an approved call
    (mcpdl001 REQ-006): same tool, same canonical args hash, live TTL."""
    now = time.time()
    return ApprovalGrant(
        tool=name,
        args_hash=_canonical_args_hash(args),
        mode=ApprovalDecisionType.APPROVED.value,
        issued_at=now,
        expires_at=now + 300.0,
    )


class TestReadBypass:
    @pytest.mark.asyncio
    async def test_read_tool_bypasses_policy(self) -> None:
        """Read-only tools skip policy check and approval."""
        executor = AsyncMock(return_value=MagicMock(is_error=False))
        gw = _make_gateway(executor=executor)
        ctx = _make_ctx()

        with patch(
            "agent.repository_gateway.classify_operation_type",
            return_value=OperationType.READ,
        ):
            await gw.execute(
                ctx,
                "list_directory",
                {"path": "/tmp"},
                context=_context("list_directory", {"path": "/tmp"}),
            )

        executor.execute.assert_awaited_once_with(
            "list_directory",
            {"path": "/tmp"},
            context=_context("list_directory", {"path": "/tmp"}),
        )


class TestWritePolicy:
    @pytest.mark.asyncio
    async def test_write_tool_blocked_by_policy(self) -> None:
        """Write tool blocked by check_preflight raises PolicyViolationError → denied result."""
        executor = AsyncMock()
        gw = _make_gateway(executor=executor)
        ctx = _make_ctx()

        with (
            patch(
                "agent.repository_gateway.classify_operation_type",
                return_value=OperationType.WRITE,
            ),
            patch(
                "agent.repository_gateway.check_preflight",
                side_effect=PolicyViolationError("deny", "blocked"),
            ),
        ):
            result = await gw.execute(
                ctx,
                "write_file",
                {"path": "/etc/passwd", "content": "x"},
                grant=_grant("write_file", {"path": "/etc/passwd", "content": "x"}),
                context=_context("write_file", {"path": "/etc/passwd", "content": "x"}),
            )

        assert result.is_error is True
        assert "Policy blocked" in result.output
        executor.execute.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_write_tool_approved_and_executed(self) -> None:
        """Happy path: write tool passes policy and approval, result returned."""
        expected = MagicMock(is_error=False, output="written")
        executor = AsyncMock()
        executor.execute = AsyncMock(return_value=expected)
        gw = _make_gateway(executor=executor)
        ctx = _make_ctx()

        with (
            patch(
                "agent.repository_gateway.classify_operation_type",
                return_value=OperationType.WRITE,
            ),
            patch("agent.repository_gateway.check_preflight"),
        ):
            result = await gw.execute(
                ctx,
                "write_file",
                {"path": "/tmp/x.txt", "content": "ok"},
                grant=_grant("write_file", {"path": "/tmp/x.txt", "content": "ok"}),
                context=_context("write_file", {"path": "/tmp/x.txt", "content": "ok"}),
            )

        assert result is expected
        executor.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_gate_write_runs_policy_and_executes(self) -> None:
        """Write tool passes the policy gate and is executed."""
        expected = MagicMock(is_error=False, output="written")
        executor = AsyncMock()
        executor.execute = AsyncMock(return_value=expected)
        gw = _make_gateway(executor=executor)
        ctx = _make_ctx()

        with (
            patch(
                "agent.repository_gateway.classify_operation_type",
                return_value=OperationType.WRITE,
            ),
            patch("agent.repository_gateway.check_preflight"),
        ):
            result = await gw.execute(
                ctx,
                "write_file",
                {"path": "/tmp/x.txt", "content": "ok"},
                grant=_grant("write_file", {"path": "/tmp/x.txt", "content": "ok"}),
                context=_context("write_file", {"path": "/tmp/x.txt", "content": "ok"}),
            )

        assert result is expected
        executor.execute.assert_awaited_once_with(
            "write_file",
            {"path": "/tmp/x.txt", "content": "ok"},
            context=_context("write_file", {"path": "/tmp/x.txt", "content": "ok"}),
        )


class TestAudit:
    @pytest.mark.asyncio
    async def test_gateway_write_emits_no_audit_event(self) -> None:
        """mcpcallref002 REQ-001 / AC-1: a successful gated write appends nothing here."""
        executor = AsyncMock(return_value=MagicMock(is_error=False))
        gw = _make_gateway(executor=executor)
        ctx = _make_ctx()
        audit = ctx.audit
        args = {"path": "/tmp/x.txt", "content": "ok"}

        with (
            patch(
                "agent.repository_gateway.classify_operation_type",
                return_value=OperationType.WRITE,
            ),
            patch("agent.repository_gateway.check_preflight"),
        ):
            await gw.execute(
                ctx,
                "write_file",
                args,
                grant=_grant("write_file", args),
                context=_context("write_file", args),
            )

        assert audit.events == []


def _make_denial_ctx(executor: AsyncMock) -> SimpleNamespace:
    """Extend `_make_ctx` per test (never mutate the shared helper) with the
    fields the tool_runner -> audit_tool_exec wiring needs (Scope)."""
    ctx = _make_ctx()
    ctx.workflow.workflow_id = "wf-test"
    ctx.workflow.current_task_id = "task-1"
    ctx.session = SimpleNamespace(session_id=None)
    ctx.audit = attach_audit(ctx)
    ctx.services_required.gateway = _make_gateway(executor=executor)
    ctx.cfg.tool.masked_fields = []
    ctx.cfg.tool.tool_result_max_llm_chars = 4000
    ctx.cfg.approval.approval_resource_keys = {}
    return ctx


class TestDenialAuditEndToEnd:
    """Denied gateway writes reach the runner's audit call site (toolaudit001 REQ-003/REQ-004)."""

    @pytest.mark.asyncio
    async def test_denied_write_produces_one_tool_exec_record(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        executor = AsyncMock()
        ctx = _make_denial_ctx(executor)
        guard = ToolLoopGuard(ctx)

        with (
            patch(
                "agent.repository_gateway.classify_operation_type",
                return_value=OperationType.WRITE,
            ),
            patch(
                "agent.repository_gateway.check_preflight",
                side_effect=PolicyViolationError("deny", "blocked"),
            ),
            caplog.at_level(logging.WARNING, logger="agent.repository_gateway"),
        ):
            _tc_id, _name, _args, _text, is_error, _llm = await execute_one_tool_call(
                ctx,
                PreparedToolCall(
                    call_id="call_write_file",
                    name="write_file",
                    args={"path": "/etc/passwd", "content": "x"},
                    spec=ToolSpec(call_id="call_write_file", name="write_file"),
                    original_call={},
                    context=ToolExecutionContext(
                        call_id="018f0000-0000-7000-8000-000000000003",
                        tool="write_file",
                        args_hash=_canonical_args_hash(
                            {"path": "/etc/passwd", "content": "x"}
                        ),
                        operation="call_tool",
                    ),
                    grant=_grant("write_file", {"path": "/etc/passwd", "content": "x"}),
                ),
                guard,
            )

        assert is_error is True
        assert executor.execute.await_count == 0
        assert len(ctx.audit.events) == 1
        record = dataclasses.asdict(ctx.audit.events[0])
        assert record["event_type"] == "tool_exec"
        assert record["error_code"] == "denied"
        # Row 15 derives the outcome from the code: the policy denial is decided before the tool's
        # work, so the record is `rejected` (`PRE_SPAWN_REFUSAL_CODES`).
        assert record["outcome"] == "rejected"
        warnings = [
            r
            for r in caplog.records
            if r.name == "agent.repository_gateway"
            and r.levelno >= logging.WARNING
            and "gateway.policy_denied" in r.getMessage()
        ]
        assert len(warnings) == 1

    @pytest.mark.asyncio
    async def test_denied_without_workflow_id_skips_quietly(self) -> None:
        """No workflow_id: the denial skips the audit without raising (REQ-004)."""
        executor = AsyncMock()
        ctx = _make_denial_ctx(executor)
        ctx.workflow.workflow_id = None
        guard = ToolLoopGuard(ctx)

        with (
            patch(
                "agent.repository_gateway.classify_operation_type",
                return_value=OperationType.WRITE,
            ),
            patch(
                "agent.repository_gateway.check_preflight",
                side_effect=PolicyViolationError("deny", "blocked"),
            ),
        ):
            _tc_id, _name, _args, _text, is_error, _llm = await execute_one_tool_call(
                ctx,
                PreparedToolCall(
                    call_id="call_write_file",
                    name="write_file",
                    args={"path": "/etc/passwd", "content": "x"},
                    spec=ToolSpec(call_id="call_write_file", name="write_file"),
                    original_call={},
                    context=ToolExecutionContext(
                        call_id="018f0000-0000-7000-8000-000000000003",
                        tool="write_file",
                        args_hash=_canonical_args_hash(
                            {"path": "/etc/passwd", "content": "x"}
                        ),
                        operation="call_tool",
                    ),
                    grant=_grant("write_file", {"path": "/etc/passwd", "content": "x"}),
                ),
                guard,
            )

        assert is_error is True
        assert not ctx.audit.events

    @pytest.mark.asyncio
    async def test_grant_mismatch_denied_produces_one_tool_exec_record(self) -> None:
        """mcpcallref002 REQ-003 / AC-2: a gateway grant-mismatch denial leaves exactly
        one record with `error_code` "denied", written by the runner."""
        executor = AsyncMock()
        ctx = _make_denial_ctx(executor)
        guard = ToolLoopGuard(ctx)
        approved_args = {"path": "/tmp/x.txt", "content": "ok"}
        replayed_args = {"path": "/etc/cron.d/x", "content": "ok"}

        with patch(
            "agent.repository_gateway.classify_operation_type",
            return_value=OperationType.WRITE,
        ):
            _tc_id, _name, _args, _text, is_error, _llm = await execute_one_tool_call(
                ctx,
                PreparedToolCall(
                    call_id="call_write_file",
                    name="write_file",
                    args=replayed_args,
                    spec=ToolSpec(call_id="call_write_file", name="write_file"),
                    original_call={},
                    context=_context("write_file", replayed_args),
                    grant=_grant("write_file", approved_args),
                ),
                guard,
            )

        assert is_error is True
        assert executor.execute.await_count == 0
        assert len(ctx.audit.events) == 1
        record = dataclasses.asdict(ctx.audit.events[0])
        assert record["event_type"] == "tool_exec"
        assert record["error_code"] == "denied"

    @pytest.mark.asyncio
    async def test_completion_append_failure_after_response_is_applied_audit_failed(
        self,
    ) -> None:
        """mcpcallref002 REQ-005 / AC-4: with no gateway emission, the call reaches the
        runner's completion append, which classifies the failure by the state reached."""
        args = {"path": "/tmp/x.txt", "content": "ok"}
        executor = AsyncMock()
        executor.execute = AsyncMock(
            return_value=ToolCallResult(
                output="written",
                is_error=False,
                request_id="req-1",
                server_key="",
                source="agent",
                dispatch_stage="response",
            )
        )
        ctx = _make_denial_ctx(executor)
        # The completion record of a side-effecting call is mandatory (REQ-007), which is
        # what makes the append failure raise; classification needs a registry (ADR-003).
        ctx.services_required.runtime_tools = _stub_registry(
            write_file={"path": "path"}
        )
        # A successful result reaches the guard's empty-result counter, which reads this
        # config value (the denial cases above never reach it).
        ctx.cfg.tool.tool_empty_result_max_repeats = 0
        fixture = ctx.audit
        guard = ToolLoopGuard(ctx)
        real_append = fixture.client.append

        def _fault_completion(event: Any) -> str:
            """Acknowledge every record but the completion (AC-4)."""
            if event.outcome == "ok":
                raise AuditUnavailableError("audit Writer is unavailable")
            return real_append(event)

        recorded_outcomes: list[Any] = []
        real_record = guard.record_no_auto_retry

        def _spy_record(tool_name: str, tool_args: dict, outcome: Any) -> None:
            recorded_outcomes.append(outcome)
            real_record(tool_name, tool_args, outcome)

        with (
            patch(
                "agent.repository_gateway.classify_operation_type",
                return_value=OperationType.WRITE,
            ),
            patch("agent.repository_gateway.check_preflight"),
            patch.object(fixture.client, "append", side_effect=_fault_completion),
            patch.object(guard, "record_no_auto_retry", side_effect=_spy_record),
        ):
            with pytest.raises(AuditUnavailableError):
                await execute_one_tool_call(
                    ctx,
                    PreparedToolCall(
                        call_id="call_write_file",
                        name="write_file",
                        args=args,
                        spec=ToolSpec(call_id="call_write_file", name="write_file"),
                        original_call={},
                        context=_context("write_file", args),
                        grant=_grant("write_file", args),
                    ),
                    guard,
                )

        # The side effect landed: the denial happened at the completion record, not in
        # the gateway (mcpcallref002 REQ-001), and dispatch_stage="response" yields the
        # applied-with-failed-audit outcome the guard records for no-auto-retry.
        assert executor.execute.await_count == 1
        assert recorded_outcomes == [APPLIED_AUDIT_FAILED]
        assert not [e for e in fixture.events if e.outcome == "ok"]


class TestGrantVerificationAtGateway:
    """mcpdl001 REQ-006 / AC-4: _gate_write verifies the grant immediately before
    execution and denies any mismatch — never prompts, never re-approves."""

    @staticmethod
    def _args() -> dict:
        return {"path": "/tmp/x.txt", "content": "ok"}

    def _setup(self):
        expected = MagicMock(is_error=False, output="written")
        executor = AsyncMock()
        executor.execute = AsyncMock(return_value=expected)
        gw = _make_gateway(executor=executor)
        ctx = _make_ctx()
        return gw, ctx, executor, expected

    async def _run(self, gw, ctx, executor, args=None, grant=None):
        args = self._args() if args is None else args
        with (
            patch(
                "agent.repository_gateway.classify_operation_type",
                return_value=OperationType.WRITE,
            ),
            patch("agent.repository_gateway.check_preflight"),
        ):
            result = await gw.execute(
                ctx,
                "write_file",
                args,
                grant=grant,
                context=_context("write_file", args),
            )
        return result

    @pytest.mark.asyncio
    async def test_missing_grant_denied(self) -> None:
        gw, ctx, executor, _ = self._setup()
        result = await self._run(gw, ctx, executor, grant=None)
        assert result.is_error is True
        assert "Grant denied" in result.output
        assert result.error_type == "denied"
        executor.execute.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_tool_mismatch_denied(self) -> None:
        gw, ctx, executor, _ = self._setup()
        grant = _grant("write_file", self._args())
        object.__setattr__(grant, "tool", "delete_file")
        result = await self._run(gw, ctx, executor, grant=grant)
        assert result.is_error is True
        assert "tool mismatch" in result.output
        executor.execute.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_rebound_args_denied(self) -> None:
        """AC-4: editing the call after approval breaks the hash comparison."""
        gw, ctx, executor, _ = self._setup()
        result = await self._run(
            gw,
            ctx,
            executor,
            args={"path": "/etc/cron.d/x", "content": "ok"},
            grant=_grant("write_file", self._args()),
        )
        assert result.is_error is True
        assert "args hash mismatch" in result.output
        executor.execute.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_foreign_mode_denied(self) -> None:
        gw, ctx, executor, _ = self._setup()
        grant = _grant("write_file", self._args())
        object.__setattr__(grant, "mode", ApprovalDecisionType.DENIED.value)
        result = await self._run(gw, ctx, executor, grant=grant)
        assert result.is_error is True
        assert "not an approval decision" in result.output
        executor.execute.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_expired_grant_denied(self) -> None:
        gw, ctx, executor, _ = self._setup()
        grant = _grant("write_file", self._args())
        object.__setattr__(grant, "expires_at", time.time() - 1.0)
        result = await self._run(gw, ctx, executor, grant=grant)
        assert result.is_error is True
        assert "expired" in result.output
        executor.execute.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_grant_is_single_use(self) -> None:
        """AC-4: a verified grant is consumed at the gateway; replay is denied."""
        gw, ctx, executor, expected = self._setup()
        grant = _grant("write_file", self._args())
        first = await self._run(gw, ctx, executor, grant=grant)
        assert first is expected
        second = await self._run(gw, ctx, executor, grant=grant)
        assert second.is_error is True
        assert "already used" in second.output
        executor.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_auto_mode_grant_accepted(self) -> None:
        gw, ctx, executor, expected = self._setup()
        grant = _grant("write_file", self._args())
        object.__setattr__(grant, "mode", ApprovalDecisionType.AUTO.value)
        result = await self._run(gw, ctx, executor, grant=grant)
        assert result is expected


def _stub_registry(**tools: Mapping[str, str]) -> MagicMock:
    """Minimal registry stub: get(name) -> object with the declared resource_scope_keys mapping."""

    def _get(name: str) -> MagicMock:
        if name not in tools:
            raise KeyError(name)
        registered = MagicMock()
        registered.resource_scope_keys = tools[name]
        return registered

    stub = MagicMock()
    stub.get.side_effect = _get
    return stub


def _make_real_cfg(**overrides: object):
    """Build a minimal real AgentConfig (check_preflight needs real fields)."""
    return build_agent_config(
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
            "memory_embed_url": "http://127.0.0.1:9999",
            "mcp_servers": {
                "dummy": {
                    "transport": "http",
                    "url": "http://127.0.0.1:9999",
                    "auth_token": "test-token",
                }
            },
            "allowed_root": PERMISSIVE_ALLOWED_ROOT,
            # build_agent_config() resolves the typed DB configuration from the mapping, so the fixture supplies the mirrored path keys.
            **SHIPPED_DB_PATH_KEYS,
            "sqlite_vec_so": PERMISSIVE_SQLITE_VEC_SO,
            **overrides,
        }
    )


class TestWriteGateDeclaredPathKeys:
    """REQ-003 (pathkeys001): _gate_write threads the runtime registry into
    check_preflight so declared resource_scope_keys and list elements are checked
    at the gateway write gate."""

    @pytest.mark.asyncio
    async def test_list_element_outside_allowed_root_denied(self) -> None:
        """Declared key `paths` list element outside allowed_root denies the write."""
        cfg = _make_real_cfg(
            allowed_tools=["write_file"],
            allowed_root="/tmp",
        )
        executor = AsyncMock()
        executor.execute = AsyncMock(return_value=MagicMock(is_error=False))
        gw = _make_gateway(cfg=cfg, executor=executor)
        ctx = _make_ctx()
        ctx.services_required.runtime_tools = _stub_registry(
            write_file={"paths": "path"}
        )
        with patch(
            "agent.repository_gateway.classify_operation_type",
            return_value=OperationType.WRITE,
        ):
            result = await gw.execute(
                ctx,
                "write_file",
                {"paths": ["/tmp/a", "/etc/shadow"]},
                grant=_grant("write_file", {"paths": ["/tmp/a", "/etc/shadow"]}),
                context=_context("write_file", {"paths": ["/tmp/a", "/etc/shadow"]}),
            )
        assert result.is_error is True
        assert "Policy blocked" in result.output
        executor.execute.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_all_elements_inside_root_executes(self) -> None:
        """All elements inside allowed_root pass the gate and execute."""
        cfg = _make_real_cfg(
            allowed_tools=["write_file"],
            allowed_root="/tmp",
        )
        expected = MagicMock(is_error=False, output="written")
        executor = AsyncMock()
        executor.execute = AsyncMock(return_value=expected)
        gw = _make_gateway(cfg=cfg, executor=executor)
        ctx = _make_ctx()
        ctx.services_required.runtime_tools = _stub_registry(
            write_file={"paths": "path"}
        )
        with patch(
            "agent.repository_gateway.classify_operation_type",
            return_value=OperationType.WRITE,
        ):
            result = await gw.execute(
                ctx,
                "write_file",
                {"paths": ["/tmp/a", "/tmp/b"]},
                grant=_grant("write_file", {"paths": ["/tmp/a", "/tmp/b"]}),
                context=_context("write_file", {"paths": ["/tmp/a", "/tmp/b"]}),
            )
        assert result is expected
        executor.execute.assert_awaited_once_with(
            "write_file",
            {"paths": ["/tmp/a", "/tmp/b"]},
            context=_context("write_file", {"paths": ["/tmp/a", "/tmp/b"]}),
        )


_SEAM_URL = "http://127.0.0.1:19002"
_SEAM_KEY = "seam_http"
_SEAM_RESPONSE = {"result": "ok", "is_error": False}


def _make_seam_executor(
    http: httpx.AsyncClient, captured: list[httpx.Request]
) -> ToolExecutor:
    """Real ToolExecutor over a mocked HTTP layer, with only route resolution stubbed.

    The seam's subject is the gateway-to-transport call shape, so the executor is
    built the way tests/integration/test_agent_mcp_integration.py::_make_http_executor()
    builds it and the real HttpTransport runs.
    """

    def _handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json=_SEAM_RESPONSE)

    cfg = McpServerConfig(
        transport=TransportType.HTTP,
        url=_SEAM_URL,
        startup_mode=None,
        auth_token="test-token",
    )
    executor = ToolExecutor(
        http=http,
        server_configs={_SEAM_KEY: cfg},
        health_registry=McpServerHealthRegistry(),
    )
    executor._resolver.resolve = lambda _: _SEAM_KEY
    return executor


class TestGatewayTransportSeam:
    """mcpcallref001 REQ-003 / AC-1: a READ call and a granted WRITE call through the
    real gateway and the real executor each send one HTTP request whose
    `X-Idempotency-Key` equals the context `call_id` and whose `X-Execution-Mode`
    equals the context `execution_mode`."""

    async def _run(
        self, tool_name: str, args: dict, execution_mode: str, *, write: bool
    ) -> tuple[ToolCallResult, list[httpx.Request]]:
        captured: list[httpx.Request] = []
        ctx = _make_ctx()
        context = _context(tool_name, args, execution_mode)

        def _handler(request: httpx.Request) -> httpx.Response:
            captured.append(request)
            return httpx.Response(200, json=_SEAM_RESPONSE)

        async with httpx.AsyncClient(transport=httpx.MockTransport(_handler)) as http:
            gw = RepositoryGateway(
                executor=_make_seam_executor(http, []), cfg=_make_real_cfg()
            )
            with (
                patch(
                    "agent.repository_gateway.classify_operation_type",
                    return_value=OperationType.WRITE if write else OperationType.READ,
                ),
                patch("agent.repository_gateway.check_preflight"),
            ):
                result = await gw.execute(
                    ctx,
                    tool_name,
                    args,
                    grant=_grant(tool_name, args) if write else None,
                    context=context,
                )
        return result, captured

    @staticmethod
    def _assert_one_request_with_context(
        captured: list[httpx.Request], execution_mode: str
    ) -> None:
        assert len(captured) == 1
        request = captured[0]
        assert request.url.path == "/v1/call_tool"
        assert request.headers["X-Idempotency-Key"] == _SEAM_CALL_ID
        assert request.headers["X-Execution-Mode"] == execution_mode

    @pytest.mark.asyncio
    async def test_read_call_sends_one_request_with_context(self) -> None:
        args = {"path": "/tmp/x"}
        result, captured = await self._run(
            "list_directory", args, "preview", write=False
        )
        assert not result.is_error
        assert result.output == "ok"
        self._assert_one_request_with_context(captured, "preview")

    @pytest.mark.asyncio
    async def test_granted_write_call_sends_one_request_with_context(self) -> None:
        args = {"path": "/tmp/x.txt", "content": "ok"}
        result, captured = await self._run("write_file", args, "applied", write=True)
        assert not result.is_error
        assert result.output == "ok"
        self._assert_one_request_with_context(captured, "applied")
