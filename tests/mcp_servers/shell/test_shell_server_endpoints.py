"""tests/mcp_servers/shell/test_shell_server_endpoints.py

Characterization tests for scripts/mcp_servers/shell/shell_server.py's FastAPI wiring:
  - GET  /v1/tools
  - POST /v1/call_tool (success and unknown-tool paths, and the audit record's
    session_id/request_id field order)
  - ShellMCPServer.dispatch()

These tests lock the current, observed behavior of the thin FastAPI wiring layer before
refactoring. They monkeypatch the module-level `_service` singleton so no real subprocess
or filesystem access occurs. Business logic (ShellService, ShellRunRequest/-Response,
sandboxing) is already covered by tests/mcp_servers/shell/test_shell_mcp_service.py; this
file exists solely to close the coverage gap on shell_server.py's own route/dispatch code.
"""

from __future__ import annotations

import dataclasses
import json
import os
import pathlib
import uuid
from collections.abc import Iterator
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from audit_store.client import AuditUnavailableError
from fastapi.testclient import TestClient
from mcp_servers import dispatch
from mcp_servers.execution_context import ExecutionContext
from mcp_servers.request_contract import build_input_schema
from mcp_servers.shell import server as shell_server
from mcp_servers.shell.shell_execution_plan import PlanDenial, build_execution_plan
from mcp_servers.shell.shell_models import (
    ShellAuthorizationError,
    ShellConfig,
    ShellRunRequest,
    ShellValidationError,
)
from mcp_servers.shell.shell_service import ShellService
from shared import error_codes
from shared.security.result_dto import REASON_CWD_NOT_VALIDATED, REASON_VECTOR_INVALID

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS
from tests.mcp_servers.shell.test_shell_mcp_service import (
    _make_executable,
    _make_service,
)


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    server key as its `service` (Plan row 24, REQ-001). The retired logger capture is the
    recorded event list, so an assertion reads the contract event through the fixture.
    """
    fixture = build_audit_fixture(service="shell")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


class _FakeService:
    """Minimal stand-in for ShellService, exposing only what shell_server.py touches."""

    sandbox_backend = "none"

    def __init__(self) -> None:
        self.run_command = AsyncMock()
        self._dispatch_table: dict[str, Any] = {}

    def get_dispatch_table(self) -> dict[str, Any]:
        return self._dispatch_table


def _enabled_config() -> ShellConfig:
    """A config every shell check passes, so the tool is published as available.

    The allowlist entry is one that has an argument-shape contract entry, and the CWD policy names
    a boundary, so the disabled gate does not refuse the call the tests dispatch.
    """
    return ShellConfig(
        command_allowlist=["git"],
        shell_cwd_allowed_dirs=["/srv/project"],
    )


@pytest.fixture
def fake_service(monkeypatch: pytest.MonkeyPatch) -> _FakeService:
    svc = _FakeService()
    monkeypatch.setattr(shell_server, "_service", svc)
    return svc


@pytest.fixture
def client() -> TestClient:
    return TestClient(shell_server.app, headers=MCP_TEST_AUTH_HEADERS)


class TestToolsListEndpoint:
    def test_lists_shell_run_with_server_key(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        resp = client.get("/v1/tools")
        assert resp.status_code == 200
        body = resp.json()
        assert "schema_version" in body
        names = {t["name"]: t for t in body["tools"]}
        assert "shell_run" in names
        assert names["shell_run"]["server_key"] == "shell"

    def test_empty_command_allowlist_disables_shell_run(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(shell_server, "_cfg", ShellConfig(command_allowlist=[]))
        resp = client.get("/v1/tools?include_disabled=true")
        names = {t["name"]: t for t in resp.json()["tools"]}
        assert names["shell_run"]["enabled"] is False
        assert names["shell_run"]["disabled_reason"] == "command_allowlist is empty"

    def test_include_disabled_false_omits_shell_run_when_disabled(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(shell_server, "_cfg", ShellConfig(command_allowlist=[]))
        resp = client.get("/v1/tools?include_disabled=false")
        assert resp.json()["tools"] == []

    def test_the_published_schema_is_the_generated_model_schema(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-006, REQ-008, AC-4: the wire payload carries the schema the model generates.

        The bounds and the required list are the model's, so a published contract that differs from
        the contract the server enforces fails here at the discovery boundary. Plan row 8 keeps the
        in-process equality as the source pin.
        """
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        body = client.get("/v1/tools").json()
        entry = {t["name"]: t for t in body["tools"]}["shell_run"]
        schema = entry["inputSchema"]
        assert schema == build_input_schema(ShellRunRequest)
        assert schema["required"] == ["argv"]
        properties = schema["properties"]
        assert properties["timeout_sec"]["minimum"] == 1
        assert properties["timeout_sec"]["maximum"] == 3600
        assert properties["max_output_kb"]["minimum"] == 1
        assert properties["max_output_kb"]["maximum"] == 65536
        for name in ("timeout_sec", "cwd", "env", "max_output_kb"):
            assert properties[name]["description"] == (
                ShellRunRequest.model_fields[name].description or ""
            )
        # Tool metadata stays outside the schema, so the entry keeps it as its own fields.
        assert "preview_capability" not in schema
        assert entry["preview_capability"] == "dry_run"


class TestCallToolDisabledGate:
    def test_disabled_tool_returns_error_without_dispatch(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(shell_server, "_cfg", ShellConfig(command_allowlist=[]))
        handler = AsyncMock(return_value="ok: 0")
        fake_service._dispatch_table["shell_run"] = handler
        resp = client.post(
            "/v1/call_tool",
            json={"name": "shell_run", "args": {"argv": ["git", "log"]}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_error"] is True
        assert "command_allowlist is empty" in body["result"]
        handler.assert_not_awaited()


class TestCallToolEndpoint:
    def test_dispatches_known_tool_and_audit_logs(
        self,
        client: TestClient,
        fake_service: _FakeService,
        isolated_dedup,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        handler = AsyncMock(return_value="ok: 0")
        fake_service._dispatch_table["shell_run"] = handler
        resp = client.post(
            "/v1/call_tool",
            json={"name": "shell_run", "args": {"argv": ["git", "log"]}},
            headers={
                "x-session-id": "sess-1",
                "x-request-id": "req-1",
                "x-idempotency-key": "shell-test-1",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body == {
            "result": "ok: 0",
            "is_error": False,
            "dedup_state": "",
            "execution_mode": "applied",
            "side_effect_applied": True,
            "write_outcome": "",
            "error_type": "",
        }
        handler.assert_awaited_once_with({"argv": ["git", "log"]})

    def test_audit_record_keeps_session_and_request_context_in_order(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
        audit: AuditClientFixture,
    ) -> None:
        """The record's `session_id` / `request_id` must match the order documented by
        `extract_request_context` (session_id, request_id, idempotency_key).

        The agent-side `tool_exec` record correlates to this record through
        `mcp_request_id`, so swapping the two fields breaks correlation. `session_id`
        comes from the x-session-id header; `request_id` is generated by the auth
        middleware and echoed in the X-Request-Id response header, because
        `request.state` wins over the header fallback in `extract_request_context`.
        """
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(return_value="ok: 0")
        resp = client.post(
            "/v1/call_tool",
            json={"name": "shell_run", "args": {"argv": ["git", "log"]}},
            headers={
                "x-session-id": "sess-ctx",
                "x-request-id": "req-ctx",
                "x-idempotency-key": str(uuid.uuid4()),
            },
        )
        assert resp.status_code == 200
        records = [dataclasses.asdict(call) for call in audit.events]
        assert len(records) == 1
        assert records[0]["session_id"] == "sess-ctx"
        assert records[0]["request_id"] == resp.headers["x-request-id"]

    def test_unknown_tool_returns_error_result(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        resp = client.post("/v1/call_tool", json={"name": "not_a_tool", "args": {}})
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_error"] is True
        assert "Unknown tool" in body["result"]


class TestCallToolAuditRecord:
    """The record the handler appends for a call: the shell kind, the redacted values, the path
    that raises, and the response a refused append decides (REQ-003, REQ-004, AC-1, AC-2, AC-3, AC-8)."""

    def test_the_record_carries_the_shell_kind_and_the_redacted_values(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The values the record carries are the ones `shell_audit_details` returns, so the request
        text is not persisted (REQ-003, AC-1, AC-2).

        The command is outside the allowlist and the working directory is outside an authorized
        root, so both have no identifier form and the module hashes them.
        """
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(return_value="ok: 0")
        secret = "token=supersecretvalue"
        resp = client.post(
            "/v1/call_tool",
            json={
                "name": "shell_run",
                "args": {"argv": ["curl", secret], "cwd": "/etc/other"},
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.status_code == 200
        records = [dataclasses.asdict(event) for event in audit.events]
        assert len(records) == 1
        record = records[0]
        assert record["target_type"] == "command"
        details = record["details_json"]
        assert sorted(details) == ["argv", "cmd", "cwd"]
        assert all(len(value) == 16 for value in details.values())
        assert len(record["target_id"]) == 16
        persisted = json.dumps(record)
        assert secret not in persisted
        assert "/etc/other" not in persisted
        assert "curl" not in persisted

    def test_a_working_directory_inside_a_root_stays_root_relative(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The `cwd` value identifies the path relative to the authorized root, never as the
        absolute path (REQ-003, AC-1)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(return_value="ok: 0")
        resp = client.post(
            "/v1/call_tool",
            json={
                "name": "shell_run",
                "args": {"argv": ["git"], "cwd": "/srv/project/src"},
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.status_code == 200
        record = dataclasses.asdict(audit.events[0])
        assert record["details_json"]["cwd"] == "src"
        assert "/srv/project" not in json.dumps(record)

    def test_a_refused_append_reports_the_audit_failure_response(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A Writer that cannot be reached is reported on the result contract, because with no
        record the response is the only place the failure is visible (REQ-008, AC-8).

        The code and the write outcome are the vocabulary source and the mapping table, read
        through `shell_outcome_mapping`, not values the handler names.
        """
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(return_value="ok: 0")
        audit.writer.set_append_error(
            AuditUnavailableError("audit Writer is unavailable")
        )
        resp = client.post(
            "/v1/call_tool",
            json={"name": "shell_run", "args": {"argv": ["git"]}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_error"] is True
        assert body["error_type"] == "audit_unavailable"
        assert body["write_outcome"] == "applied_audit_failed"
        assert len(audit.events) == 0

    def test_a_path_that_raises_still_appends_one_record(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The record is appended before the handler re-raises, so a call refused by the
        authorization path is audited with the outcome the shared rule derives from its code
        (REQ-001, REQ-006, AC-5)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        exc = ShellAuthorizationError(
            "cwd is outside the allowed boundary", code=REASON_CWD_NOT_VALIDATED
        )
        fake_service._dispatch_table["shell_run"] = AsyncMock(side_effect=exc)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "shell_run", "args": {"argv": ["git"]}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.status_code == 403
        records = [dataclasses.asdict(event) for event in audit.events]
        assert len(records) == 1
        record = records[0]
        assert record["outcome"] == "rejected"
        assert record["error_code"] == "cwd_not_allowed"
        assert record["target_type"] == "command"


class TestErrorEnvelope:
    """The handlers report the closed code, so `detail` stays display text (REQ-004, REQ-010)."""

    @pytest.mark.contract
    def test_auth_envelope_reports_the_code_the_mapping_decides(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A reason code that names one condition is reported as its vocabulary code (REQ-009)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        exc = ShellAuthorizationError(
            "cwd is outside the allowed boundary", code=REASON_CWD_NOT_VALIDATED
        )
        fake_service._dispatch_table["shell_run"] = AsyncMock(side_effect=exc)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "shell_run", "args": {"argv": ["git", "log"]}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.status_code == 403
        body = resp.json()
        assert body["detail"] == str(exc)
        assert body["error_type"] == "cwd_not_allowed"
        assert body["error_type"] in error_codes.ERROR_CODES

    @pytest.mark.contract
    @pytest.mark.asyncio
    async def test_validation_handler_reports_the_code_the_mapping_decides(
        self,
    ) -> None:
        """An argument-shape violation is reported as its vocabulary code, not as message text (REQ-004).

        The handler is called directly, because `dispatch_tool` intercepts a `ValueError` before
        the exception handler runs (`scripts/mcp_servers/dispatch.py:621-634`) and reports the
        dispatcher's own `validation_error` value, so the endpoint path cannot reach this handler.
        """
        exc = ShellValidationError(
            "argv contains a control character", code=REASON_VECTOR_INVALID
        )
        resp = await shell_server._on_shell_validation_error(None, exc)
        assert resp.status_code == 422
        body = json.loads(resp.body)
        assert body["detail"] == str(exc)
        assert body["error_type"] == "argument_shape_not_allowed"
        assert body["error_type"] in error_codes.ERROR_CODES

    @pytest.mark.contract
    def test_an_error_with_no_recorded_code_keeps_the_current_body(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """No code is written when the raise site recorded none, so the transport keeps its fallback (row 14)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        exc = ShellAuthorizationError("policy check failed")
        fake_service._dispatch_table["shell_run"] = AsyncMock(side_effect=exc)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "shell_run", "args": {"argv": ["git", "log"]}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.status_code == 403
        body = resp.json()
        assert body == {"detail": str(exc)}

    @pytest.mark.contract
    def test_a_denied_preview_reports_the_denial_the_plan_builder_returns(
        self,
        client: TestClient,
        tmp_path: pathlib.Path,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """REQ-004, AC-2: the wire reports the same code and outcome as the applied path.

        The real service is bound so the refusal is the plan builder's record, not a stand-in's value.
        No preview is produced: the handler raises, so the route reports the error shape and the audit
        record carries the outcome the shared rule derives from the same code.
        """
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        svc = _make_service(tmp_path)
        _make_executable(tmp_path, "git")
        monkeypatch.setattr(shell_server, "_service", svc)
        # A request the CWD stage refuses, because the stage records a reason code the mapping resolves.
        req = ShellRunRequest(argv=("git", "log"), cwd="/etc/other", dry_run=True)
        denial = build_execution_plan(
            req.model_copy(update={"dry_run": False}),
            svc._policy,
            os.environ,
            svc._filter_env(req.env),
            (svc._exec_uid, svc._exec_gid, svc._exec_groups),
            svc._identity_vars,
            svc._sandbox_backend,
        )
        assert isinstance(denial, PlanDenial)
        assert denial.stage == "cwd_validation"
        resp = client.post(
            "/v1/call_tool",
            json={
                "name": "shell_run",
                "args": {"argv": list(req.argv), "cwd": req.cwd, "dry_run": True},
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.status_code == 403
        body = resp.json()
        # The code and the outcome are the record's, so the route states the same decision the applied path makes.
        assert body["error_type"] == denial.code
        assert body["detail"] == str(denial.error)
        record = dataclasses.asdict(audit.events[0])
        assert record["outcome"] == denial.audit_outcome
        assert record["error_code"] == denial.code


class TestShellMCPServerDispatch:
    @pytest.mark.asyncio
    async def test_dispatch_routes_through_service_table(
        self, fake_service: _FakeService
    ) -> None:
        handler = AsyncMock(return_value="dispatched")
        fake_service._dispatch_table["shell_run"] = handler
        server = shell_server.ShellMCPServer()
        # shell_run is side-effecting: the programmatic path needs a keyed context.
        result = await server.dispatch(
            "shell_run",
            {"argv": ["git", "log"]},
            context=ExecutionContext.for_programmatic_call(
                "shell_run",
                {"argv": ["git", "log"]},
                idempotency_key="shell-dispatch-1",
            ),
        )
        assert result.output == "dispatched"
        assert result.is_error is False

    @pytest.mark.contract
    @pytest.mark.asyncio
    async def test_preview_call_reports_the_plan_record_and_takes_no_acquisition(
        self,
        tmp_path: pathlib.Path,
        isolated_dedup: pathlib.Path,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """REQ-010, REQ-005, AC-4, AC-3: the dispatch route reports the record the service builds.

        A stand-in cannot show this, so the real service is bound and the subprocess-creation boundary
        is patched. The branch is asserted through the mode the resolver decided, so the call-count
        assertions cannot be satisfied by a call that never reached the preview path.
        """
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        svc = _make_service(tmp_path, default_cwd=str(tmp_path))
        _make_executable(tmp_path, "git")
        monkeypatch.setattr(shell_server, "_service", svc)
        key = "preview-dispatch-1"
        req = ShellRunRequest(
            argv=("git", "log"),
            cwd=str(tmp_path),
            env={"HOME": "/home/agent"},
            dry_run=True,
        )
        args: dict[str, object] = {
            "argv": list(req.argv),
            "cwd": req.cwd,
            "env": dict(req.env),
            "dry_run": True,
        }
        with patch(
            "mcp_servers.shell.subprocess_runner.asyncio.create_subprocess_exec",
            side_effect=RuntimeError("a preview must not create a process"),
        ):
            result = await shell_server.ShellMCPServer().dispatch(
                "shell_run",
                args,
                context=ExecutionContext.for_programmatic_call("shell_run", args, key),
            )
        assert result.execution_mode == "preview"
        assert result.side_effect_applied is False
        assert result.is_error is False
        payload = json.loads(result.output)
        assert payload["dry_run"] is True
        # The text is the record's rendering, so the reported values are the ones the applied path uses.
        assert payload["preview"] == ShellService._format_plan_preview(
            svc._build_execution_plan(req)
        )
        # The preview branch takes no acquisition, so the ledger stays empty for the key.
        assert len(dispatch._duplicate_cache) == 0
        store = dispatch._dedup_store
        assert store is not None
        assert store.get_execution(key) is None
        assert audit.events == []
