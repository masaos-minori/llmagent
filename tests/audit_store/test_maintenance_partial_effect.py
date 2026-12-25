"""tests/audit_store/test_maintenance_partial_effect.py

A maintenance job that fails after it may have taken effect is answered `append_unknown`;
one that fails before any effect is still refused.

Source: issues/done/20261226-010724_auditpartial001_report-a-partly-run.md
(REQ-001, REQ-002).
"""

from __future__ import annotations

import asyncio
import shutil
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from audit_store import ipc_protocol as proto
from audit_store import maintenance_protocol as mp
from audit_store import writer_server as mod
from audit_store.events import AuditEvent
from audit_store.store import AuditStore
from audit_store.writer_config import WriterConfig

pytestmark = pytest.mark.contract

STREAM = "instance-a"


class _FailingMaintenanceRecords(AuditStore):
    """A store that refuses the records a maintenance job appends after its work."""

    def append(self, event: AuditEvent) -> str:
        if event.event_type in {"retention_purged", "maintenance_op"}:
            raise RuntimeError("append failed")
        return super().append(event)


@pytest.fixture
def workdir() -> Iterator[Path]:
    """A short directory: Unix socket paths are limited to about 100 characters."""
    path = Path(tempfile.mkdtemp(prefix="pe-", dir="/tmp"))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


async def _call(path: Path, payload: dict[str, Any]) -> dict[str, Any]:
    reader, writer = await asyncio.open_unix_connection(str(path))
    try:
        writer.write(proto.encode_frame(payload))
        await writer.drain()
        return await proto.read_frame(reader, 1_000_000)
    finally:
        writer.close()


async def _run(workdir: Path, *payloads: dict[str, Any]) -> list[dict[str, Any]]:
    """Append one row, then send each maintenance payload to a failing-record Writer."""
    config = WriterConfig(
        store_path=str(workdir / "audit.sqlite"),
        export_dir=str(workdir / "exports"),
        backup_dir=str(workdir / "backups"),
        request_timeout_seconds=3.0,
    )
    server = mod.AuditWriterServer(
        config, str(workdir / "w.sock"), store_factory=_FailingMaintenanceRecords
    )
    await server.start()
    try:
        event = AuditEvent(
            event_id="0198f3a6-0000-7000-8000-000000000001",
            event_type="turn_start",
            outcome="ok",
            service="agent",
            service_instance_id=STREAM,
            stream_id=STREAM,
        )
        appended = await _call(
            workdir / "w.sock",
            {"kind": proto.KIND_APPEND, **proto.event_to_payload(event)},
        )
        assert appended["ok"] is True
        socket = workdir / f"w.sock{mod.MAINTENANCE_SOCKET_SUFFIX}"
        return [await _call(socket, payload) for payload in payloads]
    finally:
        await server.stop()


def _export_payload(fmt: str) -> dict[str, Any]:
    now = time.time()
    return {
        "kind": mp.KIND_EXPORT,
        "arguments": {
            "period_start": str(now - 3600),
            "period_end": str(now + 3600),
            "format": fmt,
        },
    }


@pytest.mark.parametrize(
    "payload",
    [
        {"kind": mp.KIND_PURGE, "arguments": {}},
        _export_payload("jsonl"),
        {"kind": mp.KIND_BACKUP, "arguments": {}},
    ],
    ids=["purge", "export", "backup"],
)
async def test_a_failure_after_an_effect_is_unknown(
    workdir: Path, payload: dict[str, Any]
) -> None:
    (reply,) = await _run(workdir, payload)

    assert reply == proto.error_reply(proto.ERR_APPEND_UNKNOWN)


async def test_a_failure_before_any_effect_is_still_refused(workdir: Path) -> None:
    hold = {"kind": mp.KIND_HOLD, "arguments": {"hold_id": "h1", "scope": "all"}}
    replies = await _run(workdir, hold, hold, _export_payload("xml"))

    refused = proto.error_reply(proto.ERR_STORE_REFUSED)
    assert replies[1:] == [refused, refused]
    assert not (workdir / "exports").exists()


async def test_a_query_whose_record_fails_is_refused(workdir: Path) -> None:
    payload = _export_payload("jsonl")
    payload["kind"] = mp.KIND_QUERY
    del payload["arguments"]["format"]

    (reply,) = await _run(workdir, payload)

    assert reply == proto.error_reply(proto.ERR_STORE_REFUSED)
