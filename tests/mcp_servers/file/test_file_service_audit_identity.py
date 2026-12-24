"""Service-layer file audit records carry the dispatched call's identifiers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from mcp_servers import dispatch
from mcp_servers.audit import idempotency_key_hash
from mcp_servers.execution_context import ExecutionContext
from mcp_servers.file import delete_server, delete_service, write_server, write_service


def _context(key: str) -> ExecutionContext:
    # The in-process dedup overlay is shared, so every test needs its own key.
    return ExecutionContext(
        request_id="req-1", session_id="sess-1", idempotency_key=key
    )


def _capture(monkeypatch: pytest.MonkeyPatch, module: Any) -> list[Any]:
    events: list[Any] = []
    monkeypatch.setattr(dispatch, "audit_client_available", lambda: True)
    monkeypatch.setattr(module, "audit_client", lambda: None)
    monkeypatch.setattr(module, "append_event", lambda _c, e: events.append(e))
    return events


def _assert_identity(event: Any, key: str) -> None:
    assert event.session_id == "sess-1"
    assert event.request_id == "req-1"
    assert event.operation_id == key
    assert event.idempotency_key_hash == idempotency_key_hash(key)


async def test_write_completion_record_carries_call_identity(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    events = _capture(monkeypatch, write_service)
    monkeypatch.setattr(
        write_server, "_service", write_service.WriteFileService([tmp_path], 1024)
    )

    result = await write_server._dispatch_write_tool(
        "write_file",
        {"path": str(tmp_path / "a.txt"), "content": "x"},
        context=_context("file-identity-write"),
    )

    assert result.is_error is False, result.output
    assert len(events) == 1
    _assert_identity(events[0], "file-identity-write")


async def test_delete_intent_and_completion_records_carry_call_identity(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    events = _capture(monkeypatch, delete_service)
    monkeypatch.setattr(
        delete_server, "_service", delete_service.DeleteFileService([tmp_path])
    )
    target = tmp_path / "a.txt"
    target.write_text("x")

    result = await delete_server._dispatch_delete_tool(
        "delete_file", {"path": str(target)}, context=_context("file-identity-delete")
    )

    assert result.is_error is False, result.output
    assert len(events) == 2
    for event in events:
        _assert_identity(event, "file-identity-delete")
