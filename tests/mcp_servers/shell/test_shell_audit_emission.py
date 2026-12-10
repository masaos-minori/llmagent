"""tests/mcp_servers/shell/test_shell_audit_emission.py

Typed audit-event integration tests for the shell call boundary in
scripts/mcp_servers/shell/shell_server.py: one record for each outcome class and each
early-rejection path, the redacted detail values, the secret-leakage check, exactly one
record per call, the Writer outage, and the allow-list and size limit (REQ-001, REQ-003,
REQ-005, REQ-006, REQ-008, REQ-013; AC-1, AC-2, AC-4, AC-5, AC-8, AC-12, AC-13).

The response-shape half of a refused append is asserted by
tests/mcp_servers/shell/test_shell_server_endpoints.py (plan row 6); this file asserts the
record the guard appends and the failure counter. No taxonomy marker is required:
tools/check_test_taxonomy.py classifies tests/agent, tests/shared, and tests/mcp_servers/mdq
only, so tests/mcp_servers/shell is not a classified area.
"""

from __future__ import annotations

import dataclasses
import json
import logging
import uuid
from collections.abc import Iterator
from typing import Any
from unittest.mock import AsyncMock

import pytest
from audit_store.client import AuditUnavailableError
from audit_store.events import DETAILS_ALLOW_LIST, MAX_EVENT_BYTES
from fastapi.testclient import TestClient
from mcp_servers import dispatch
from mcp_servers.audit import AuditEmission, audit_failure_count
from mcp_servers.dispatch import HandlerExecutionResult
from mcp_servers.shell import server as shell_server
from mcp_servers.shell.shell_models import (
    ShellAuthorizationError,
    ShellConfig,
    ShellValidationError,
)
from shared.security.result_dto import (
    REASON_CONTRACT_ENTRY_MISSING,
    REASON_SYMLINK_ESCAPE,
    REASON_VECTOR_INVALID,
)

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to the shell call boundary (REQ-001).

    The recorded event list is the assertion target, so every case reads the contract event
    through the fixture rather than a log line.
    """
    fixture = build_audit_fixture(service="shell")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


def _enabled_config() -> ShellConfig:
    """A config every shell check passes, so the tool is published as available."""
    return ShellConfig(
        command_allowlist=["git"],
        shell_cwd_allowed_dirs=["/srv/project"],
    )


class _FakeService:
    """Minimal stand-in for ShellService, exposing only what shell_server.py touches."""

    def __init__(self) -> None:
        self._dispatch_table: dict[str, Any] = {}

    def get_dispatch_table(self) -> dict[str, Any]:
        return self._dispatch_table


@pytest.fixture
def fake_service(monkeypatch: pytest.MonkeyPatch) -> _FakeService:
    svc = _FakeService()
    monkeypatch.setattr(shell_server, "_service", svc)
    return svc


@pytest.fixture
def client() -> TestClient:
    return TestClient(shell_server.app, headers=MCP_TEST_AUTH_HEADERS)


def _call_tool(
    client: TestClient,
    args: dict[str, Any],
    headers: dict[str, str] | None = None,
) -> Any:
    """Post one shell call with the key a side-effecting call needs (REQ-011)."""
    call_headers = {"x-idempotency-key": str(uuid.uuid4())}
    call_headers.update(headers or {})
    return client.post(
        "/v1/call_tool",
        json={"name": "shell_run", "args": args},
        headers=call_headers,
    )


def _record(audit: AuditClientFixture, index: int = 0) -> dict[str, Any]:
    """The persisted event as a dict, the shape the assertions read."""
    return dataclasses.asdict(audit.events[index])


class TestOutcomeClasses:
    """One record for each outcome class and each early-rejection path (REQ-006, AC-5)."""

    def test_a_completed_call_records_the_ok_outcome_with_no_code(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The call that ran records `ok` with no code (REQ-006, AC-5)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(return_value="ok: 0")
        resp = _call_tool(client, {"argv": ["git", "log"]})
        assert resp.status_code == 200
        records = [dataclasses.asdict(event) for event in audit.events]
        assert len(records) == 1
        assert records[0]["outcome"] == "ok"
        assert records[0]["error_code"] == ""
        assert records[0]["target_type"] == "command"

    def test_the_disabled_tool_gate_records_a_rejected_call_before_any_command_runs(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A call refused before dispatch is still audited (REQ-002, REQ-006, AC-5)."""
        monkeypatch.setattr(shell_server, "_cfg", ShellConfig(command_allowlist=[]))
        handler = AsyncMock(return_value="ok: 0")
        fake_service._dispatch_table["shell_run"] = handler
        resp = _call_tool(client, {"argv": ["git", "log"]})
        assert resp.status_code == 200
        records = [dataclasses.asdict(event) for event in audit.events]
        assert len(records) == 1
        assert records[0]["outcome"] == "rejected"
        assert records[0]["error_code"] == "tool_disabled"
        handler.assert_not_awaited()

    def test_the_malformed_context_branch_records_a_rejected_call(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A context the resolver refuses is audited with the code the branch reports
        (REQ-002, REQ-006, AC-5)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        handler = AsyncMock(return_value="ok: 0")
        fake_service._dispatch_table["shell_run"] = handler
        resp = _call_tool(
            client,
            {"argv": ["git", "log"]},
            headers={"x-execution-mode": "not_a_claimed_mode"},
        )
        assert resp.status_code == 200
        records = [dataclasses.asdict(event) for event in audit.events]
        assert len(records) == 1
        assert records[0]["outcome"] == "rejected"
        assert records[0]["error_code"] == "validation_error"
        handler.assert_not_awaited()

    def test_a_handler_validation_error_records_the_code_the_dispatcher_classifies(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A `ShellValidationError` is converted by the dispatcher, so the record carries
        the dispatcher's classification rather than the exception's reason code
        (REQ-006, AC-5)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(
            side_effect=ShellValidationError(
                "argv is not the shape the contract entry allows",
                code=REASON_VECTOR_INVALID,
            )
        )
        resp = _call_tool(client, {"argv": ["git", "log"]})
        assert resp.status_code == 200
        records = [dataclasses.asdict(event) for event in audit.events]
        assert len(records) == 1
        assert records[0]["outcome"] == "error"
        assert records[0]["error_code"] == "validation_error"

    def test_a_policy_denial_records_the_code_for_the_refusal_before_the_spawn(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A denial that raises through the dispatcher appends its record and keeps the
        status-code behavior (REQ-006, REQ-011, AC-5)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(
            side_effect=ShellAuthorizationError(
                "command has no contract entry", code=REASON_CONTRACT_ENTRY_MISSING
            )
        )
        resp = _call_tool(client, {"argv": ["git", "log"]})
        assert resp.status_code == 403
        records = [dataclasses.asdict(event) for event in audit.events]
        assert len(records) == 1
        assert records[0]["outcome"] == "rejected"
        assert records[0]["error_code"] == "command_not_allowed"

    def test_a_recorded_timeout_records_the_code_the_mapping_table_decides(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The code is the value the mapping table decided for the recorded result
        (REQ-006, AC-5).

        `outcome` here is the dispatcher's classification of the call, which ran, so the
        record reads `ok` while the write outcome reaches the caller on the response. The
        record's `write_outcome` is empty because the boundary passes the outcome and the
        code only.
        """
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(
            return_value=HandlerExecutionResult(
                text="timed out",
                outcome="partially_applied",
                code="timeout",
                side_effect_applied=True,
            )
        )
        resp = _call_tool(client, {"argv": ["git", "log"]})
        assert resp.status_code == 200
        assert resp.json()["write_outcome"] == "partially_applied"
        records = [dataclasses.asdict(event) for event in audit.events]
        assert len(records) == 1
        assert records[0]["error_code"] == "timeout"
        assert records[0]["outcome"] == "ok"
        assert records[0]["write_outcome"] == ""

    def test_a_reason_code_the_shared_table_does_not_name_records_the_unclassified_code(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """An exception the reason-code table cannot resolve keeps the unclassified code, and
        the outcome the shared rule gives for a failure (REQ-006, REQ-011, AC-5)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(
            side_effect=ShellAuthorizationError(
                "the resolved executable is not the path the caller named",
                code=REASON_SYMLINK_ESCAPE,
            )
        )
        resp = _call_tool(client, {"argv": ["git", "log"]})
        assert resp.status_code == 403
        records = [dataclasses.asdict(event) for event in audit.events]
        assert len(records) == 1
        assert records[0]["outcome"] == "error"
        assert records[0]["error_code"] == "unexpected_error"


class TestRedactedRecord:
    """The persisted values are the ones the redaction module returns (REQ-003, AC-1, AC-3)."""

    def test_the_detail_keys_are_the_three_allow_listed_names_and_hold_identifiers(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The keys are `cmd`, `argv`, and `cwd` and each value is an identifier form, so no
        policy classification is carried as a detail key (REQ-005, AC-1, AC-3).

        A command inside the allow-list keeps its base name as the identity; a value with no
        identifier form is the 16 hexadecimal characters the shared helper produces.
        """
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(return_value="ok: 0")
        resp = _call_tool(client, {"argv": ["git", "log"], "cwd": "/etc/other"})
        assert resp.status_code == 200
        record = _record(audit)
        assert record["target_type"] == "command"
        assert record["target_id"] == "git"
        details = record["details_json"]
        assert sorted(details) == ["argv", "cmd", "cwd"]
        assert all(len(value) == 16 for value in details.values())

    def test_a_secret_in_the_command_arguments_and_working_directory_is_not_persisted(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The test fails if any raw value reaches `details_json` (REQ-003, AC-2)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(return_value="ok: 0")
        secret_command = "curl"
        secret_argument = "token=supersecretvalue"
        secret_directory = "/etc/other"
        resp = _call_tool(
            client,
            {"argv": [secret_command, secret_argument], "cwd": secret_directory},
        )
        assert resp.status_code == 200
        record = _record(audit)
        persisted = json.dumps(record)
        assert secret_command not in persisted
        assert secret_argument not in persisted
        assert secret_directory not in persisted
        assert all(len(value) == 16 for value in record["details_json"].values())

    def test_the_keys_stay_inside_the_allow_list_and_the_record_below_the_size_limit(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A long argument list stays bounded because the persisted value is a hash, not the
        arguments themselves (REQ-003, AC-12)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(return_value="ok: 0")
        args = ["git", "log"] + ["secret" + str(index) for index in range(200)]
        resp = _call_tool(client, {"argv": args, "cwd": "/srv/project"})
        assert resp.status_code == 200
        record = _record(audit)
        assert set(record["details_json"]) <= DETAILS_ALLOW_LIST["mcp_tool_exec"]
        assert len(json.dumps(record)) < MAX_EVENT_BYTES

    def test_a_working_directory_inside_a_root_is_carried_as_the_root_relative_form(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The identifier form is what `path_identifier()` returns inside a root, so the
        absolute path is not persisted (REQ-003, AC-1)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(return_value="ok: 0")
        resp = _call_tool(client, {"argv": ["git"], "cwd": "/srv/project/src"})
        assert resp.status_code == 200
        record = _record(audit)
        assert record["details_json"]["cwd"] == "src"
        assert "/srv/project" not in json.dumps(record)


class TestExactlyOnce:
    """One record per call, and a second append refused by the guard (REQ-001, AC-4)."""

    def test_one_call_appends_one_record_and_no_second_record(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The stand-in service has no writer, so the one record is the boundary's
        (REQ-001, REQ-007, AC-4, AC-6)."""
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(return_value="ok: 0")
        resp = _call_tool(client, {"argv": ["git", "log"]})
        assert resp.status_code == 200
        assert len(audit.events) == 1

    def test_a_second_append_for_the_same_call_is_refused_and_reported(
        self,
        audit: AuditClientFixture,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """The guard lets one call append once and reports the refusal it cannot swallow
        (REQ-001, REQ-007, AC-4, INV-04).

        The guard the handler builds is local to the handler, so the refusal is exercised on a
        guard built here with the same three call values the boundary reads.
        """
        guard = AuditEmission(
            audit.client,
            session_id="s-emission",
            request_id="r-emission",
            action="shell_run",
            target_type="command",
            idempotency_key="key-emission",
        )
        assert guard.emit(target="git", outcome="ok") is True
        with caplog.at_level(logging.WARNING, logger=AuditEmission.__module__):
            assert (
                guard.emit(target="git", outcome="error", error_code="timeout") is False
            )
        assert len(audit.events) == 1
        assert any("second audit emission" in row.message for row in caplog.records)


class TestWriterOutage:
    """The record side of a refused append and the counted failure (REQ-008, AC-8, INV-04)."""

    def test_a_refused_append_leaves_no_record_and_counts_the_failure(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """With no record the response is the only place the failure is visible, and the
        counter still reports it (REQ-008, AC-8, INV-04).

        The response body shape is asserted by plan row 6; this case asserts the absence of
        the record and the counted failure.
        """
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        fake_service._dispatch_table["shell_run"] = AsyncMock(return_value="ok: 0")
        audit.writer.set_append_error(
            AuditUnavailableError("audit Writer is unavailable")
        )
        before = audit_failure_count()
        resp = _call_tool(client, {"argv": ["git", "log"]})
        body = resp.json()
        assert body["is_error"] is True
        assert body["error_type"] == "audit_unavailable"
        assert len(audit.events) == 0
        assert audit_failure_count() == before + 1

    def test_an_unavailable_writer_refuses_the_call_before_the_handler_runs(
        self,
        client: TestClient,
        fake_service: _FakeService,
        audit: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The audit-disabled state has no record to assert, because the call is refused
        before the handler runs, so the assertion is the refusal itself
        (REQ-006, audit_store REQ-002, AC-2).

        Decision recorded 2026-12-09: the refusal is the availability derivation reporting the
        Audit Writer prerequisite as unavailable, because the four readers must agree for the same
        state (AC-8). The code is the derivation's, so the response names it instead of raising the
        typed failure at the boundary, and the handler is still never reached.
        """
        monkeypatch.setattr(shell_server, "_cfg", _enabled_config())
        handler = AsyncMock(return_value="ok: 0")
        fake_service._dispatch_table["shell_run"] = handler
        audit.writer.set_unavailable()
        body = _call_tool(client, {"argv": ["git", "log"]}).json()
        assert body["is_error"] is True
        assert body["result"] == "Tool disabled: capability_unavailable"
        handler.assert_not_awaited()
        assert len(audit.events) == 0
