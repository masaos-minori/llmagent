"""tests/test_call_tool_validation.py

Disabled-tool gate + validate_args coverage for POST /v1/call_tool on
file-read/write/delete and git servers.

Wire-level unknown-field coverage for every File tool (REQ-005, AC-3, AC-5):
the registered request-model validators reject an extra key on the wire, and a
rejected call reaches neither the dedup ledger nor the service handler. The
model boundary itself is asserted in
`tests/mcp_servers/file/test_file_schema_consistency.py` Group 2; this module
proves the wire path that boundary now enforces.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import sqlite3
import uuid
from collections.abc import Iterator
from typing import Any
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from mcp_servers import dispatch as dispatch_mod
from shared.mcp_dedup import DedupStore, DedupStoreConfig

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS
from tests.mcp_servers.file.test_file_schema_consistency import (
    FAMILIES,
    VALID_ARGS,
)


class TestFileReadCallToolDisabledGate:
    def test_disabled_when_allowed_dirs_empty(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file import read_server
        from mcp_servers.file.read_models import FileReadConfig

        monkeypatch.setattr(read_server, "_cfg", FileReadConfig(allowed_dirs=[]))
        client = TestClient(read_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool", json={"name": "list_directory", "args": {"path": "/tmp"}}
        )
        data = resp.json()
        assert data["is_error"] is True
        assert data["result"] == "Tool disabled: allowed_dirs is empty"

    def test_dispatch_not_reached_when_disabled(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file import read_server
        from mcp_servers.file.read_models import FileReadConfig

        def _spy(name: str, args: object) -> None:
            raise AssertionError("dispatch must not be called for a disabled tool")

        monkeypatch.setattr(read_server, "_cfg", FileReadConfig(allowed_dirs=[]))
        monkeypatch.setattr(read_server, "_dispatch_read_tool", _spy)
        client = TestClient(read_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool", json={"name": "list_directory", "args": {"path": "/tmp"}}
        )
        data = resp.json()
        assert data["is_error"] is True

    def test_enabled_with_nonempty_allowed_dirs_does_not_get_disabled_gate(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file import read_server
        from mcp_servers.file.read_models import FileReadConfig

        monkeypatch.setattr(read_server, "_cfg", FileReadConfig(allowed_dirs=["/tmp"]))
        client = TestClient(read_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool", json={"name": "list_directory", "args": {"path": "/tmp"}}
        )
        data = resp.json()
        assert "Tool disabled" not in data.get("result", "")


class TestFileWriteCallToolDisabledGate:
    def test_disabled_when_allowed_dirs_empty(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file import write_server
        from mcp_servers.file.write_models import FileWriteConfig

        monkeypatch.setattr(write_server, "_cfg", FileWriteConfig(allowed_dirs=[]))
        client = TestClient(write_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "write_file", "args": {"path": "/tmp/x", "content": ""}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        data = resp.json()
        assert data["is_error"] is True
        assert data["result"] == "Tool disabled: allowed_dirs is empty"

    def test_dispatch_not_reached_when_disabled(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file import write_server
        from mcp_servers.file.write_models import FileWriteConfig

        def _spy(name: str, args: object) -> None:
            raise AssertionError("dispatch must not be called for a disabled tool")

        monkeypatch.setattr(write_server, "_cfg", FileWriteConfig(allowed_dirs=[]))
        monkeypatch.setattr(write_server, "_dispatch_write_tool", _spy)
        client = TestClient(write_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "write_file", "args": {"path": "/tmp/x", "content": ""}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        data = resp.json()
        assert data["is_error"] is True

    def test_enabled_with_nonempty_allowed_dirs_does_not_get_disabled_gate(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file import write_server
        from mcp_servers.file.write_models import FileWriteConfig

        monkeypatch.setattr(
            write_server, "_cfg", FileWriteConfig(allowed_dirs=["/tmp"])
        )
        client = TestClient(write_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "write_file", "args": {"path": "/tmp/x", "content": ""}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        data = resp.json()
        assert "Tool disabled" not in data.get("result", "")


class TestFileDeleteCallToolDisabledGate:
    def test_disabled_when_allowed_dirs_empty(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file import delete_server
        from mcp_servers.file.delete_models import FileDeleteConfig

        monkeypatch.setattr(delete_server, "_cfg", FileDeleteConfig(allowed_dirs=[]))
        client = TestClient(delete_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "delete_file", "args": {"path": "/tmp/x"}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        data = resp.json()
        assert data["is_error"] is True
        assert data["result"] == "Tool disabled: allowed_dirs is empty"

    def test_dispatch_not_reached_when_disabled(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file import delete_server
        from mcp_servers.file.delete_models import FileDeleteConfig

        def _spy(name: str, args: object) -> None:
            raise AssertionError("dispatch must not be called for a disabled tool")

        monkeypatch.setattr(delete_server, "_cfg", FileDeleteConfig(allowed_dirs=[]))
        monkeypatch.setattr(delete_server, "_dispatch_delete_tool", _spy)
        client = TestClient(delete_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "delete_file", "args": {"path": "/tmp/x"}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        data = resp.json()
        assert data["is_error"] is True

    def test_enabled_with_nonempty_allowed_dirs_does_not_get_disabled_gate(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file import delete_server
        from mcp_servers.file.delete_models import FileDeleteConfig

        monkeypatch.setattr(
            delete_server, "_cfg", FileDeleteConfig(allowed_dirs=["/tmp"])
        )
        client = TestClient(delete_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "delete_file", "args": {"path": "/tmp/x"}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        data = resp.json()
        assert "Tool disabled" not in data.get("result", "")


class TestGitCallToolDisabledGate:
    def test_disabled_when_repo_paths_empty_even_if_read_only_false(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.git import server as git_server
        from mcp_servers.git.git_models import GitConfig

        monkeypatch.setattr(
            git_server, "_cfg", GitConfig(allowed_repo_paths=[], read_only=False)
        )
        client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool", json={"name": "git_status", "args": {"repo_path": "/tmp"}}
        )
        data = resp.json()
        assert data["is_error"] is True
        assert data["result"] == "Tool disabled: allowed_repo_paths is empty"

    def test_disabled_when_repo_paths_empty_and_read_only_true(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.git import server as git_server
        from mcp_servers.git.git_models import GitConfig

        monkeypatch.setattr(
            git_server, "_cfg", GitConfig(allowed_repo_paths=[], read_only=True)
        )
        client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "git_commit", "args": {"repo_path": "/tmp", "message": "x"}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        data = resp.json()
        assert data["is_error"] is True
        assert data["result"] == "Tool disabled: allowed_repo_paths is empty"

    def test_write_tool_disabled_when_read_only(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.git import server as git_server
        from mcp_servers.git.git_models import GitConfig

        monkeypatch.setattr(
            git_server, "_cfg", GitConfig(allowed_repo_paths=["/tmp"], read_only=True)
        )
        client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "git_commit", "args": {"repo_path": "/tmp", "message": "x"}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        data = resp.json()
        assert data["is_error"] is True
        assert data["result"] == "Tool disabled: read_only=true"

    def test_read_tool_not_disabled_when_read_only(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.git import server as git_server
        from mcp_servers.git.git_models import GitConfig

        monkeypatch.setattr(
            git_server, "_cfg", GitConfig(allowed_repo_paths=["/tmp"], read_only=True)
        )
        client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool", json={"name": "git_status", "args": {"repo_path": "/tmp"}}
        )
        data = resp.json()
        assert "Tool disabled:" not in data.get("result", "")

    def test_enabled_with_nonempty_repo_paths_and_read_only_false(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.git import server as git_server
        from mcp_servers.git.git_models import GitConfig

        monkeypatch.setattr(
            git_server, "_cfg", GitConfig(allowed_repo_paths=["/tmp"], read_only=False)
        )
        client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "git_commit", "args": {"repo_path": "/tmp", "message": "x"}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        data = resp.json()
        assert "Tool disabled:" not in data.get("result", "")


_SERVERS = {
    "read": ("read_server", "FileReadConfig"),
    "write": ("write_server", "FileWriteConfig"),
    "delete": ("delete_server", "FileDeleteConfig"),
}


def _client(family: str, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """A TestClient for one file server with validation reachable.

    The disabled gate runs before validate_args, so allowed_dirs must be
    non-empty for the unknown-field rejection to be the response cause.
    """
    import importlib

    module_name, config_name = _SERVERS[family]
    server = importlib.import_module(f"mcp_servers.file.{module_name}")
    models = importlib.import_module(
        f"mcp_servers.file.{module_name.replace('_server', '_models')}"
    )
    config = getattr(models, config_name)
    monkeypatch.setattr(server, "_cfg", config(allowed_dirs=["/tmp"]))
    return TestClient(server.app, headers=MCP_TEST_AUTH_HEADERS)


class TestWireUnknownFieldRejection:
    """Every File tool rejects an extra top-level key over direct HTTP (REQ-005).

    The arguments are the minimal valid set from the schema-consistency module
    plus one extra key, so the rejection is attributable to the extra field
    alone. The response keeps the handler-level failure shape: HTTP 200 with
    is_error=True and a result naming the request model and the offending field.
    """

    @pytest.mark.parametrize(
        ("family", "tool"),
        [(family, tool) for family, _, models in FAMILIES for tool in models],
    )
    def test_extra_top_level_field_rejected(
        self, family: str, tool: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        models_by_tool = {f: models for f, _, models in FAMILIES}
        args = dict(VALID_ARGS[tool])
        # Distinctive values so the "no value is echoed" assertion cannot collide
        # with field names that appear in the message.
        args = {
            k: ("pattern-value" if k == "pattern" else "value") for k, v in args.items()
        }
        args["extra_key"] = "leaked-value"
        client = _client(family, monkeypatch)
        # Side-effecting tools are refused earlier by the REQ-004 keyless gate,
        # so the key header keeps validation the response cause (mirrors the
        # existing write/delete cases above).
        headers = (
            {"x-idempotency-key": str(uuid.uuid4())}
            if dispatch_mod._is_side_effecting(tool)
            else {}
        )
        resp = client.post(
            "/v1/call_tool", json={"name": tool, "args": args}, headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_error"] is True
        result = data["result"]
        model_name = models_by_tool[family][tool].__name__
        assert result.startswith("Validation error: ")
        assert model_name in result
        assert "extra_key" in result
        # Values are not echoed: arguments can carry paths that must not be
        # reproduced in the response (mcp_04_01 error-shape note).
        assert "leaked-value" not in result
        echoed_values = [str(v) for v in args.values() if v != ""]
        assert not any(v in result for v in echoed_values)

    def test_nested_unknown_key_in_edit_operation(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # AC-5: an unknown key inside an edit_file operation item is rejected.
        args = {
            "path": "/tmp/schema-consistency",
            "edits": [{"old_text": "a", "new_text": "b", "extra_key": "leaked-value"}],
        }
        client = _client("write", monkeypatch)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "edit_file", "args": args},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        data = resp.json()
        assert data["is_error"] is True
        result = data["result"]
        assert "EditFileRequest" in result
        assert "edits" in result
        assert "leaked-value" not in result

    def test_list_entry_case_read_multiple_files(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # A dict entry in the paths list is an unknown structure for list[str].
        args = {
            "paths": [{"path": "/tmp/schema-consistency", "extra_key": "leaked-value"}]
        }
        client = _client("read", monkeypatch)
        resp = client.post(
            "/v1/call_tool", json={"name": "read_multiple_files", "args": args}
        )
        data = resp.json()
        assert data["is_error"] is True
        result = data["result"]
        assert "ReadMultipleFilesRequest" in result
        assert "paths" in result
        assert "leaked-value" not in result


class _StandInService:
    """Stand-in for the write service, exposing only get_dispatch_table."""

    def __init__(self, handler: AsyncMock) -> None:
        self.handler = handler
        self._table: dict[str, Any] = {"write_file": handler}

    def get_dispatch_table(self) -> dict[str, Any]:
        return self._table


class TestRejectedCallOrdering:
    """AC-3: a rejected write call produces no dedup ledger row and no handler
    execution. Only the write and delete servers are exercised here: read tools
    are not side-effecting and do not take a dedup lease.

    Dedup reachability is asserted through the isolated store seam, following
    tests/mcp_servers/test_mcp_dispatch.py. The server-level mcp_tool_exec
    rejection record is still emitted for a rejected write call, so this test
    does not assert its absence.
    """

    EXTRA_VALUE = "12345"

    @pytest.fixture()
    def store(
        self, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
    ) -> Iterator[dict[str, Any]]:
        import mcp_servers.file.write_server as write_server

        db_path = str(tmp_path / "mcp_dedup.sqlite")
        dedup_store = DedupStore(db_path)
        config = DedupStoreConfig(
            db_path=db_path,
            retention_days=14,
            pending_timeout_minutes=10,
        )
        dispatch_mod._duplicate_cache.clear()
        monkeypatch.setattr(dispatch_mod, "_dedup_store", dedup_store)
        monkeypatch.setattr(dispatch_mod, "_dedup_config", config)
        monkeypatch.setattr(dispatch_mod, "_dedup_disabled", False)
        monkeypatch.setattr(dispatch_mod, "_purge_done", False)
        monkeypatch.setattr(
            dispatch_mod,
            "_tool_retry_policies",
            {"write_file": "same_logical_call_only"},
        )
        handler = AsyncMock(return_value="wrote")
        monkeypatch.setattr(write_server, "_service", _StandInService(handler))
        state = {"store": dedup_store, "db_path": db_path, "handler": handler}
        yield state
        dedup_store.close()
        dispatch_mod._duplicate_cache.clear()

    def _ledger_rows(self, db_path: str) -> list[tuple[str, str]]:
        conn = sqlite3.connect(db_path)
        try:
            return [
                (str(r[0]), str(r[1]))
                for r in conn.execute("SELECT key, args_hash FROM dedup_call_state")
            ]
        finally:
            conn.close()

    def test_rejected_call_reaches_neither_ledger_nor_handler(
        self, store: dict[str, Any], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import mcp_servers.file.write_server as write_server

        from tests.mcp_servers.file.test_file_schema_consistency import VALID_ARGS

        args = dict(VALID_ARGS["write_file"])
        args["extra_key"] = self.EXTRA_VALUE
        client = TestClient(write_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "write_file", "args": args},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        data = resp.json()
        assert data["is_error"] is True
        assert "WriteFileRequest" in data["result"]
        assert self.EXTRA_VALUE not in data["result"]
        assert store["handler"].await_count == 0
        assert self._ledger_rows(store["db_path"]) == []

    def test_valid_call_hashes_the_validated_dump(
        self, store: dict[str, Any], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Plan Risks pin: the MCP ledger hash is now the validated-dump hash.
        # A call that omits the defaulted dry_run field hashes as if the field
        # were present with its default, which differs from the raw-args hash.
        import mcp_servers.file.write_server as write_server
        from mcp_servers.file.write_models import WriteFileRequest

        raw = {"path": "/tmp/schema-consistency", "content": "x"}
        raw_hash = hashlib.sha256(
            json.dumps(raw, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()
        # The validated dump carries the default, so its hash differs from the
        # raw-args hash (Plan Risks behavior change, pinned here).
        validated_dump = WriteFileRequest(
            path=raw["path"], content=raw["content"]
        ).model_dump()
        validated_hash = hashlib.sha256(
            json.dumps(validated_dump, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()
        assert validated_hash != raw_hash

        client = TestClient(write_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.post(
            "/v1/call_tool",
            json={"name": "write_file", "args": raw},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        data = resp.json()
        assert data["is_error"] is False
        assert store["handler"].await_count == 1
        rows = self._ledger_rows(store["db_path"])
        assert len(rows) == 1
        assert rows[0][1] == validated_hash


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    server key as its `service` (Plan row 24, REQ-001). The boundary refuses a side-effecting
    call with no client bound, so the wire tests need one.
    """
    fixture = build_audit_fixture(service="file")
    previous = dispatch_mod.audit_client()
    dispatch_mod.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch_mod.configure_audit_client(previous)


def records(fixture: AuditClientFixture) -> list[dict[str, str]]:
    """The recorded events as contract dict views."""
    return [dataclasses.asdict(event) for event in fixture.events]


class TestAuditFailureIsReported:
    """Plan row 35: the file-write wrapper no longer hides a refused append.

    A refused append writes no record, so the shared counter and the report line are the only
    evidence the call had. The wrapper is called directly so the delta is exactly this reporter's
    contribution; the wire path adds the service's own reporter on top.
    """

    def test_refused_append_is_counted_and_reported(
        self, audit: AuditClientFixture, caplog: pytest.LogCaptureFixture
    ) -> None:
        from mcp_servers import audit as audit_module
        from mcp_servers.audit import AuditUnavailableError
        from mcp_servers.file import write_server

        audit.writer.set_append_error(AuditUnavailableError("writer unavailable"))
        before = audit_module.audit_failure_count()

        write_server._emit_audit_event(
            session_id="row-35-session",
            request_id="row-35-request",
            action="write_file",
            target="/tmp/allowed/a.txt",
            outcome="ok",
        )

        assert not audit.events
        assert audit_module.audit_failure_count() == before + 1
        assert "audit failure counted" in caplog.text
