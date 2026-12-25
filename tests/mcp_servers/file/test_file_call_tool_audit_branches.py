"""tests/mcp_servers/file/test_file_call_tool_audit_branches.py

Branch coverage for POST /v1/call_tool on the file-write and file-delete servers
(procedure 20261223-092736_02, REQ-003 and REQ-004).

The characterization part is the record every branch produces on the unchanged tree, so it is
the shape the single emission home in `scripts/mcp_servers/file/common.py` must keep. It runs
before any production edit and must still pass after the servers move to one `AuditEmission`
guard. The part that describes the guard itself is added after procedures 03 and 04 land.

Records are read through the shared stand-in audit client, so the real emission path is
exercised rather than stubbed. The service is a stand-in that only exposes
`get_dispatch_table`, so no filesystem write or delete happens. Each call uses its own
logical-call key so the dedup gate cannot serve a prior test's call.

`event_id`, `occurred_at`, and `service_instance_id` are per-call values the client stamps, so
the assertion helper leaves them out. The store-allocated fields keep the contract default
because the stand-in writer appends without a store transaction.
"""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import uuid
from pathlib import Path
from typing import Any, NamedTuple
from unittest.mock import AsyncMock

import pytest
from audit_store.client import AuditUnavailableError
from fastapi.testclient import TestClient
from mcp_servers import dispatch, models
from mcp_servers.audit import (
    AuditEmission,
    audit_failure_count,
    idempotency_key_hash,
    path_identifier,
)
from mcp_servers.file import delete_server, write_server

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS

SESSION_ID = "sess-branches-0001"
INSTANCE_ID = "instance-branches-0001"
ACTOR_ID_HASH = hashlib.sha256(b"allow-listed-caller").hexdigest()

TARGET_PATH = "/tmp/branch-case.txt"

# (module, server key, tool, args). The tool is the one each server dispatches for a plain
# single-path call, so the same target shape is read on both servers.
CASES = [
    (write_server, "file_write", "write_file", {"path": TARGET_PATH, "content": "x"}),
    (delete_server, "file_delete", "delete_file", {"path": TARGET_PATH}),
]


class _Outcome(NamedTuple):
    """One call's records plus the two per-call identifiers the record must carry."""

    records: list[dict[str, Any]]
    request_id: str
    key: str
    response: Any
    fixture: AuditClientFixture


class _FakeService:
    """Stand-in for the write/delete service, exposing only get_dispatch_table."""

    def __init__(self, tool_names: list[str], handler: AsyncMock) -> None:
        self._table: dict[str, Any] = {name: handler for name in tool_names}

    def get_dispatch_table(self) -> dict[str, Any]:
        return self._table


def _tool_names(module: Any) -> list[str]:
    return [tool["name"] for tool in module.TOOL_LIST]


def _reject_args(tool_name: str, args: dict[str, object]) -> None:
    """Stand in for a registered tool validator that rejects the arguments."""
    raise ValueError("path is required")


def _call(
    module: Any,
    server_key: str,
    tool: str,
    args: dict[str, object],
    handler: AsyncMock,
    monkeypatch: pytest.MonkeyPatch,
    *,
    headers: dict[str, str] | None = None,
    fixture: AuditClientFixture | None = None,
) -> _Outcome:
    """Send one call_tool request and return the records the boundary client appended."""
    key = uuid.uuid4().hex
    monkeypatch.setattr(module, "_service", _FakeService(_tool_names(module), handler))
    fixture = fixture or build_audit_fixture(
        service=server_key, service_instance_id=INSTANCE_ID
    )
    monkeypatch.setattr(dispatch, "_audit_client", fixture.client)
    client = TestClient(
        module.app,
        headers=MCP_TEST_AUTH_HEADERS,
        raise_server_exceptions=False,
    )
    resp = client.post(
        "/v1/call_tool",
        json={"name": tool, "args": dict(args)},
        headers={
            "x-session-id": SESSION_ID,
            "x-idempotency-key": key,
            **(headers or {}),
        },
    )
    return _Outcome(
        records=[dataclasses.asdict(event) for event in fixture.events],
        request_id=resp.headers.get("X-Request-Id", ""),
        key=key,
        response=resp,
        fixture=fixture,
    )


def _assert_record(
    outcome: _Outcome,
    *,
    module: Any,
    server_key: str,
    tool: str,
    target: str,
    outcome_name: str,
    error_code: str,
) -> None:
    """Assert every contract field the boundary owns, on top of the ones the client stamps.

    `target_id` is the hashed identifier for a path-shaped target and empty for an empty target,
    while `details_json` keeps `requested_target` even for an empty target (REQ-009).
    """
    record = outcome.records[0]
    roots = module._cfg.allowed_dirs
    identifier = path_identifier(target, roots)
    assert record["schema_version"] == 1
    assert record["event_type"] == "mcp_tool_exec"
    assert record["source"] == "mcp_server"
    assert record["service"] == server_key
    assert record["stream_id"] == INSTANCE_ID
    assert record["actor_type"] == "service"
    assert record["actor_id_hash"] == ACTOR_ID_HASH
    assert record["session_id"] == SESSION_ID
    if outcome.request_id:
        assert record["request_id"] == outcome.request_id
    else:
        # Starlette's error middleware builds the 500 response after the auth middleware has
        # already generated the request id, so the response carries no header to compare with.
        uuid.UUID(record["request_id"])
    assert record["turn_id"] == ""
    assert record["workflow_id"] == ""
    assert record["task_id"] == ""
    assert record["operation_id"] == ""
    assert record["idempotency_key_hash"] == idempotency_key_hash(outcome.key)
    assert record["args_hash"] == ""
    assert record["tool_name"] == tool
    assert record["target_type"] == "file"
    assert record["outcome"] == outcome_name
    assert record["write_outcome"] == ""
    assert record["error_code"] == error_code
    assert record["recorded_at"] == 0.0
    assert record["event_seq"] == 0
    assert record["previous_hash"] == ""
    assert record["target_id"] == (identifier if target else "")
    assert record["details_json"] == {
        "pre_condition": "",
        "post_condition": "",
        "requested_target": identifier,
    }


class TestCharacterizedBranches:
    """The record each branch produces today, asserted for both file servers."""

    @pytest.mark.parametrize("module,server_key,tool,args", CASES)
    def test_disabled_allowed_dirs(
        self,
        module: Any,
        server_key: str,
        tool: str,
        args: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        handler = AsyncMock(return_value="must not run")
        monkeypatch.setattr(
            module,
            "_cfg",
            dataclasses.replace(module._cfg, allowed_dirs=[]),
        )
        outcome = _call(
            module,
            server_key,
            tool,
            args,
            handler,
            monkeypatch,
        )
        assert outcome.response.status_code == 200
        assert outcome.response.json()["is_error"] is True
        assert len(outcome.records) == 1
        _assert_record(
            outcome,
            module=module,
            server_key=server_key,
            tool=tool,
            target=str(args["path"]),
            outcome_name="rejected",
            error_code="tool_disabled",
        )
        handler.assert_not_awaited()

    @pytest.mark.parametrize("module,server_key,tool,args", CASES)
    def test_validate_args_failure(
        self,
        module: Any,
        server_key: str,
        tool: str,
        args: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        handler = AsyncMock(return_value="must not run")
        monkeypatch.setattr(models, "validate_tool_args", _reject_args)
        outcome = _call(
            module,
            server_key,
            tool,
            args,
            handler,
            monkeypatch,
        )
        assert outcome.response.status_code == 200
        assert outcome.response.json()["result"].startswith("Validation error:")
        assert len(outcome.records) == 1
        _assert_record(
            outcome,
            module=module,
            server_key=server_key,
            tool=tool,
            target=str(args["path"]),
            outcome_name="rejected",
            error_code="validation_error",
        )
        handler.assert_not_awaited()

    @pytest.mark.parametrize("module,server_key,tool,args", CASES)
    def test_execution_mode_disagreement(
        self,
        module: Any,
        server_key: str,
        tool: str,
        args: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        handler = AsyncMock(return_value="must not run")
        outcome = _call(
            module,
            server_key,
            tool,
            args,
            handler,
            monkeypatch,
            headers={"x-execution-mode": "preview"},
        )
        assert outcome.response.status_code == 200
        assert outcome.response.json()["result"].startswith("Validation error:")
        assert len(outcome.records) == 1
        _assert_record(
            outcome,
            module=module,
            server_key=server_key,
            tool=tool,
            target=str(args["path"]),
            outcome_name="rejected",
            error_code="validation_error",
        )
        handler.assert_not_awaited()

    @pytest.mark.parametrize("module,server_key,tool,args", CASES)
    def test_authorization_error(
        self,
        module: Any,
        server_key: str,
        tool: str,
        args: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        from mcp_servers.file.common import FileAuthorizationError

        handler = AsyncMock(
            side_effect=FileAuthorizationError("path is outside allowed_dirs")
        )
        outcome = _call(
            module,
            server_key,
            tool,
            args,
            handler,
            monkeypatch,
        )
        assert outcome.response.status_code == 403
        assert len(outcome.records) == 1
        _assert_record(
            outcome,
            module=module,
            server_key=server_key,
            tool=tool,
            target=str(args["path"]),
            outcome_name="rejected",
            error_code="authorization_error",
        )

    @pytest.mark.parametrize("module,server_key,tool,args", CASES)
    def test_other_exception_records_the_default(
        self,
        module: Any,
        server_key: str,
        tool: str,
        args: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        handler = AsyncMock(side_effect=RuntimeError("handler failed"))
        outcome = _call(
            module,
            server_key,
            tool,
            args,
            handler,
            monkeypatch,
        )
        assert outcome.response.status_code == 500
        assert len(outcome.records) == 1
        _assert_record(
            outcome,
            module=module,
            server_key=server_key,
            tool=tool,
            target=str(args["path"]),
            outcome_name="error",
            error_code="unexpected_error",
        )

    @pytest.mark.parametrize("module,server_key,tool,args", CASES)
    def test_handler_validation_error_stays_rejected(
        self,
        module: Any,
        server_key: str,
        tool: str,
        args: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        from mcp_servers.file.common import FileValidationError

        handler = AsyncMock(side_effect=FileValidationError("not a file"))
        outcome = _call(
            module,
            server_key,
            tool,
            args,
            handler,
            monkeypatch,
        )
        assert outcome.response.status_code == 200
        assert outcome.response.json()["is_error"] is True
        assert len(outcome.records) == 1
        _assert_record(
            outcome,
            module=module,
            server_key=server_key,
            tool=tool,
            target=str(args["path"]),
            outcome_name="rejected",
            error_code="",
        )

    @pytest.mark.parametrize("module,server_key,tool,args", CASES)
    def test_success(
        self,
        module: Any,
        server_key: str,
        tool: str,
        args: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        handler = AsyncMock(return_value="done")
        outcome = _call(
            module,
            server_key,
            tool,
            args,
            handler,
            monkeypatch,
        )
        assert outcome.response.status_code == 200
        assert outcome.response.json()["is_error"] is False
        assert len(outcome.records) == 1
        _assert_record(
            outcome,
            module=module,
            server_key=server_key,
            tool=tool,
            target=str(args["path"]),
            outcome_name="ok",
            error_code="",
        )


class TestWriteRequestedTargetKeys:
    """The write server's own target keys: `path`, then `source`, then `destination`."""

    def test_source_key_is_the_target(self, monkeypatch: pytest.MonkeyPatch) -> None:
        handler = AsyncMock(return_value="moved")
        args: dict[str, object] = {
            "source": TARGET_PATH,
            "destination": "/tmp/branch-case-2.txt",
        }
        outcome = _call(
            write_server,
            "file_write",
            "move_file",
            args,
            handler,
            monkeypatch,
        )
        assert len(outcome.records) == 1
        _assert_record(
            outcome,
            module=write_server,
            server_key="file_write",
            tool="move_file",
            target=str(args["source"]),
            outcome_name="ok",
            error_code="",
        )

    def test_destination_key_is_used_when_source_is_empty(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        handler = AsyncMock(return_value="moved")
        args: dict[str, object] = {"source": "", "destination": TARGET_PATH}
        outcome = _call(
            write_server,
            "file_write",
            "move_file",
            args,
            handler,
            monkeypatch,
        )
        assert len(outcome.records) == 1
        _assert_record(
            outcome,
            module=write_server,
            server_key="file_write",
            tool="move_file",
            target=str(args["destination"]),
            outcome_name="ok",
            error_code="",
        )

    def test_empty_target_records_an_empty_target_id(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        handler = AsyncMock(return_value="done")
        args: dict[str, object] = {"path": "", "content": "x"}
        outcome = _call(
            write_server,
            "file_write",
            "write_file",
            args,
            handler,
            monkeypatch,
        )
        assert len(outcome.records) == 1
        record = outcome.records[0]
        assert record["target_id"] == ""
        assert record["details_json"]["requested_target"] == path_identifier(
            "", write_server._cfg.allowed_dirs
        )


class TestGuardShape:
    """The shared-span shape: one `AuditSpan` per `call_tool`, emission owned by the helper.

    These tests describe the span boundary, not branch-by-branch emission; both file servers
    emit through it (procedures 03 and 04).
    """

    @pytest.mark.parametrize("module", [write_server, delete_server])
    def test_call_tool_emits_through_one_audit_span(self, module: Any) -> None:
        tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
        func = next(
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.AsyncFunctionDef) and node.name == "call_tool"
        )
        withs = [node for node in ast.walk(func) if isinstance(node, ast.With)]
        assert len(withs) == 1
        (item,) = withs[0].items
        context = item.context_expr
        assert isinstance(context, ast.Call)
        assert isinstance(context.func, ast.Name)
        assert context.func.id == "AuditSpan"
        calls = [
            node
            for node in ast.walk(func)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "_emit_audit_event"
        ]
        assert len(calls) == 0
        finalbodies = [
            node.finalbody
            for node in ast.walk(func)
            if isinstance(node, ast.Try) and node.finalbody
        ]
        assert len(finalbodies) == 0

    @pytest.mark.parametrize("module,server_key,tool,args", CASES)
    def test_validator_exception_uses_the_default_and_propagates(
        self,
        module: Any,
        server_key: str,
        tool: str,
        args: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        def reject(tool_name: str, tool_args: dict[str, object]) -> None:
            raise RuntimeError("validator failed")

        handler = AsyncMock(return_value="must not run")
        monkeypatch.setattr(models, "validate_tool_args", reject)
        outcome = _call(module, server_key, tool, args, handler, monkeypatch)

        assert outcome.response.status_code == 500
        assert len(outcome.records) == 1
        _assert_record(
            outcome,
            module=module,
            server_key=server_key,
            tool=tool,
            target=str(args["path"]),
            outcome_name="error",
            error_code="unexpected_error",
        )
        handler.assert_not_awaited()

    @pytest.mark.parametrize("module,server_key,tool,args", CASES)
    def test_second_emit_appends_nothing(
        self,
        module: Any,
        server_key: str,
        tool: str,
        args: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        handler = AsyncMock(return_value="done")
        outcome = _call(module, server_key, tool, args, handler, monkeypatch)
        guard = AuditEmission(
            outcome.fixture.client,
            session_id=SESSION_ID,
            request_id=outcome.request_id,
            action=tool,
            target_type="file",
            idempotency_key=outcome.key,
        )
        assert len(outcome.fixture.events) == 1
        assert (
            guard.emit(
                target=path_identifier(str(args["path"]), module._cfg.allowed_dirs),
                outcome="ok",
            )
            is True
        )
        assert len(outcome.fixture.events) == 2
        assert (
            guard.emit(
                target=path_identifier(str(args["path"]), module._cfg.allowed_dirs),
                outcome="ok",
            )
            is False
        )
        assert len(outcome.fixture.events) == 2

    @pytest.mark.parametrize("module,server_key,tool,args", CASES)
    def test_refused_append_is_counted_and_not_raised(
        self,
        module: Any,
        server_key: str,
        tool: str,
        args: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        handler = AsyncMock(return_value="done")
        monkeypatch.setattr(models, "validate_tool_args", lambda name, tool_args: None)
        fixture = build_audit_fixture(
            service=server_key, service_instance_id=INSTANCE_ID
        )
        fixture.writer.set_append_error(AuditUnavailableError("writer unavailable"))
        before = audit_failure_count()
        outcome = _call(
            module,
            server_key,
            tool,
            args,
            handler,
            monkeypatch,
            fixture=fixture,
        )

        # The refusal is reported rather than raised over the handler's result, so the response
        # still completes and the missing record shows up in the shared counter.
        assert outcome.response.status_code == 200
        assert outcome.records == []
        assert audit_failure_count() == before + 1

    @pytest.mark.parametrize("module,server_key,tool,args", CASES)
    def test_non_string_target_records_an_empty_target(
        self,
        module: Any,
        server_key: str,
        tool: str,
        args: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        handler = AsyncMock(return_value="done")
        monkeypatch.setattr(models, "validate_tool_args", lambda name, tool_args: None)
        outcome = _call(
            module,
            server_key,
            tool,
            {"path": 123},
            handler,
            monkeypatch,
        )
        assert len(outcome.records) == 1
        record = outcome.records[0]
        assert record["target_id"] == ""
        assert record["details_json"]["requested_target"] == path_identifier(
            "", module._cfg.allowed_dirs
        )
