"""tests/integration/test_shell_audit_correlation.py

Join test for one shell call seen from three stores (REQ-011, AC-11): the audit row the shell
call boundary appended, the Agent record for the same call, and the dedup row the dispatcher
acquired. The join is observed through the stores, so the test reads persisted values.

The join key all three stores can express is the hashed logical call id. `args_hash` is not a
shared join key in the current implementation, and that divergence is asserted as observed
behavior: the shell row carries the empty value, because the MCP-side builder does not fill
`args_hash`, and the two rules the stores that do carry it use produce different hashes for the
same arguments. The shell record's values and the exactly-once assertion belong to plan row 5 and
are not repeated here.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest
from agent.tool_preparation import _canonical_args_hash
from agent.tool_result_audit import record_tool_exec
from audit_store.client import AuditClient
from audit_store.events import AuditEvent
from audit_store.store import AuditStore
from fastapi.testclient import TestClient
from mcp_servers import dispatch
from mcp_servers.shell import server as shell_server
from mcp_servers.shell.shell_models import ShellConfig
from shared.mcp_dedup import DedupStoreConfig, open_dedup_store
from shared.transport_dto import ToolCallResult

from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS

# One shell call seen from three stores. The three rows describe the same call, so the join reads
# contract fields only: no raw command text, argument value, or absolute path links them
# (AC-1, AC-11).
SESSION_ID = "sess-shell-corr"
REQUEST_ID = "req-shell-corr"
CALL_ID = "018f0000-0000-7000-8000-000000000031"
TOOL_NAME = "shell_run"
ARGS: dict[str, Any] = {"argv": ["git", "log"], "cwd": "/srv/project/src"}
ARGS_SECRET: dict[str, Any] = {
    "argv": ["curl", "token=supersecretvalue"],
    "cwd": "/etc/other",
}
ALLOWED_ROOT = "/srv/project"
ALLOWLIST = ["git"]
CALLER_IDENTITY = "shell-corr-caller"


class _StoreWriter:
    """Stand-in Writer on the client seam (SHARED-009), backed by a real store.

    Only the protocol members the client reads are implemented: availability, the capacity
    decision, the peer identity the client hashes into `actor_id_hash`, and the append. The store
    stays the destination, so the stored rows are what the client stamped.

    `AuditStore` keeps one connection per open with the same-thread check, and the test client runs
    the async handler on a worker thread, so the handle is opened per thread. The assertions read
    the committed rows through an independent connection.
    """

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._local = threading.local()
        self.recorded: list[AuditEvent] = []

    def _store(self) -> AuditStore:
        opened = getattr(self._local, "store", None)
        if opened is None:
            opened = AuditStore(self._db_path)
            self._local.store = opened
        return opened

    def append(self, event: AuditEvent) -> str:
        record_hash = self._store().append(event)
        self.recorded.append(event)
        return record_hash

    def is_available(self) -> bool:
        return True

    def capacity_state(self) -> str | None:
        return None

    def accepts_new_operations(self) -> bool:
        return True

    def caller_identity(self) -> str:
        return CALLER_IDENTITY

    def close(self) -> None:
        """Close the store opened on this thread; the other threads' handles go out of scope."""
        opened = getattr(self._local, "store", None)
        if opened is not None:
            opened.close()


def _row(
    db_path: str, table: str, sql: str, params: tuple[object, ...]
) -> dict[str, object]:
    """Read one committed row through an independent connection."""
    conn = sqlite3.connect(db_path)
    try:
        names = [column[1] for column in conn.execute(f"PRAGMA table_info({table})")]
        row = conn.execute(sql, params).fetchone()
        return dict(zip(names, row, strict=True))
    finally:
        conn.close()


def _audit_row(writer: _StoreWriter, event: AuditEvent) -> dict[str, object]:
    """Read the stored row for one appended event."""
    return _row(
        writer._db_path,
        "audit_events",
        "SELECT * FROM audit_events WHERE event_id = ?",
        (event.event_id,),
    )


def _dedup_row(writer: _StoreWriter, db_path: str) -> dict[str, object]:
    """Read the one committed dedup row for the call."""
    return _row(db_path, "dedup_call_state", "SELECT * FROM dedup_call_state", ())


@pytest.fixture
def audit_db(tmp_path: Path) -> Iterator[str]:
    db_path = str(tmp_path / "audit.sqlite")
    store = AuditStore(db_path)
    try:
        yield db_path
    finally:
        store.close()


@pytest.fixture
def writer(audit_db: str) -> Iterator[_StoreWriter]:
    fixture = _StoreWriter(audit_db)
    try:
        yield fixture
    finally:
        fixture.close()


@pytest.fixture
def shell_audit_client(writer: _StoreWriter) -> Iterator[AuditClient]:
    """Bind the store-backed client to the shell call boundary with the server key (REQ-001)."""
    client = AuditClient(writer, service="shell", service_instance_id="shell-instance")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(client)
    try:
        yield client
    finally:
        dispatch.configure_audit_client(previous)


@pytest.fixture
def agent_ctx(writer: _StoreWriter) -> Any:
    """The Agent-side context with the call identity the join compares.

    The record is appended through the Agent bridge on the same store, so the two records are two
    rows of one destination.
    """
    ctx = SimpleNamespace()
    agent_client = AuditClient(
        writer, service="agent", service_instance_id="agent-instance"
    )
    ctx.services_required = SimpleNamespace(
        audit_client=agent_client, runtime_tools=None
    )
    ctx.cfg = SimpleNamespace(tool=SimpleNamespace(masked_fields=[]))
    ctx.session = SimpleNamespace(session_id=SESSION_ID)
    ctx.turn = SimpleNamespace(current_turn_id="turn-shell-corr")
    ctx.workflow = SimpleNamespace(
        workflow_id="workflow-shell-corr", current_task_id="task-shell-corr"
    )
    return ctx


@pytest.fixture
def dedup_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    """Give the dispatcher the durable store the join reads, through the configure seam.

    `shell_run` is a side-effecting tool, so the acquisition writes a row for the call.
    """
    db_path = str(tmp_path / "dedup.sqlite")
    config = DedupStoreConfig(db_path=db_path, retention_days=14)
    opened = open_dedup_store(config)
    monkeypatch.setattr(dispatch, "_dedup_store", opened)
    monkeypatch.setattr(dispatch, "_dedup_config", config)
    monkeypatch.setattr(dispatch, "_dedup_disabled", False)
    monkeypatch.setattr(dispatch, "_dedup_start_state", None)
    try:
        yield db_path
    finally:
        opened.close()


@pytest.fixture
def shell_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """The shell app at the HTTP boundary with a stand-in service, so no command runs."""
    monkeypatch.setattr(
        shell_server,
        "_cfg",
        ShellConfig(
            command_allowlist=ALLOWLIST,
            shell_cwd_allowed_dirs=[ALLOWED_ROOT],
        ),
    )
    service = SimpleNamespace(
        get_dispatch_table=lambda: {TOOL_NAME: AsyncMock(return_value="ok: 0")}
    )
    monkeypatch.setattr(shell_server, "_service", service)
    return TestClient(shell_server.app, headers=MCP_TEST_AUTH_HEADERS)


def _run_shell_call(
    client: TestClient, writer: _StoreWriter, args: dict[str, Any]
) -> tuple[dict[str, object], str]:
    """Post one shell call with the three request values and read its row.

    The persisted `request_id` is the id the boundary's auth middleware generates, which the caller
    receives as `X-Request-Id`; the header value a caller sends is not the stored one.
    """
    resp = client.post(
        "/v1/call_tool",
        json={"name": TOOL_NAME, "args": args},
        headers={
            "x-session-id": SESSION_ID,
            "x-request-id": REQUEST_ID,
            "x-idempotency-key": CALL_ID,
        },
    )
    assert resp.status_code == 200
    event = writer.recorded[0]
    return _audit_row(writer, event), resp.headers["X-Request-Id"]


def _append_agent_record(
    writer: _StoreWriter, ctx: Any, request_id: str
) -> dict[str, object]:
    """Append the Agent record for the same call through the bridge and read its row."""
    record_tool_exec(
        ctx,
        TOOL_NAME,
        ARGS,
        ToolCallResult(
            output="ok: 0",
            is_error=False,
            request_id=request_id,
            server_key="shell",
            source="mcp",
        ),
        CALL_ID,
    )
    return _audit_row(writer, writer.recorded[1])


@pytest.mark.integration
class TestShellAuditCorrelationJoin:
    """The shell row, the Agent row, and the dedup row describe one call identity."""

    def test_the_shell_row_and_the_agent_row_join_on_the_hashed_call_id(
        self,
        writer: _StoreWriter,
        shell_audit_client: AuditClient,
        agent_ctx: Any,
        shell_client: TestClient,
        dedup_db: str,
    ) -> None:
        """The join key all three stores can express is the hashed logical call id
        (REQ-011, AC-11)."""
        shell_row, boundary_request_id = _run_shell_call(shell_client, writer, ARGS)
        # The runner carries the request id the boundary returned, so the Agent record for the
        # same call carries the stored value, not the header value the caller sent.
        agent_row = _append_agent_record(writer, agent_ctx, boundary_request_id)
        key_hash = hashlib.sha256(CALL_ID.encode("utf-8")).hexdigest()

        assert shell_row["idempotency_key_hash"] == key_hash
        assert agent_row["idempotency_key_hash"] == key_hash
        assert shell_row["session_id"] == agent_row["session_id"] == SESSION_ID
        assert shell_row["request_id"] == agent_row["request_id"] == boundary_request_id
        # Shell writes only the completion record, so `operation_id` stays empty on the shell row
        # and the intent record is the Agent-side one (REQ-010, REQ-011).
        assert shell_row["operation_id"] == ""
        assert shell_row["event_type"] == "mcp_tool_exec"
        assert agent_row["event_type"] == "tool_exec"

    def test_the_dedup_row_joins_through_the_hash_of_its_key(
        self,
        writer: _StoreWriter,
        shell_audit_client: AuditClient,
        shell_client: TestClient,
        dedup_db: str,
    ) -> None:
        """The ledger stores the logical call id as it arrived, so the join recomputes the hash
        instead of comparing two stored hashes (REQ-011, AC-11)."""
        shell_row = _run_shell_call(shell_client, writer, ARGS)[0]
        dedup_row = _dedup_row(writer, dedup_db)

        assert dedup_row["key"] == CALL_ID
        assert dedup_row["tool_name"] == TOOL_NAME
        assert (
            hashlib.sha256(str(dedup_row["key"]).encode("utf-8")).hexdigest()
            == shell_row["idempotency_key_hash"]
        )

    def test_args_hash_is_not_a_shared_join_key_across_the_three_stores(
        self,
        writer: _StoreWriter,
        shell_audit_client: AuditClient,
        agent_ctx: Any,
        shell_client: TestClient,
        dedup_db: str,
    ) -> None:
        """What AC-11 names as the second join key is not available on the shell row, and the two
        stores that do carry it use two canonicalization rules.

        Asserted as observed behavior so the gap stays visible until the owner decides which rule
        is the join rule. Nothing here needs a raw value: the three stored values are hashes or the
        empty value.
        """
        shell_row, boundary_request_id = _run_shell_call(shell_client, writer, ARGS)
        agent_row = _append_agent_record(writer, agent_ctx, boundary_request_id)
        dedup_row = _dedup_row(writer, dedup_db)

        # The MCP-side builder carries no `args_hash`, so the shell row holds the empty value.
        assert shell_row["args_hash"] == ""
        # The rule the ledger acquires with, and the rule the Agent builder uses, each read through
        # the production helper so the test does not re-implement either.
        dispatcher_hash = dispatch._normalize_args_hash(ARGS)
        agent_hash = _canonical_args_hash(ARGS)
        assert dedup_row["args_hash"] == dispatcher_hash
        assert agent_row["args_hash"] == agent_hash
        assert agent_hash != dispatcher_hash

    def test_the_join_needs_no_raw_command_argument_or_path(
        self,
        writer: _StoreWriter,
        shell_audit_client: AuditClient,
        shell_client: TestClient,
        dedup_db: str,
    ) -> None:
        """The three rows link through hashed identifiers only (AC-1, AC-11)."""
        shell_row = _run_shell_call(shell_client, writer, ARGS_SECRET)[0]
        dedup_row = _dedup_row(writer, dedup_db)

        persisted = json.dumps({"audit": shell_row, "dedup": dedup_row}, default=str)
        for raw in ("curl", "token=supersecretvalue", "/etc/other"):
            assert raw not in persisted
        details = json.loads(str(shell_row["details_json"]))
        assert all(len(value) == 16 for value in details.values())
