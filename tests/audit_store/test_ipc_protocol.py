"""
tests/audit_store/test_ipc_protocol.py
Unit tests for audit_store/ipc_protocol.py (Audit Writer frame protocol).

Covers: frame round trip, the size limit checked before the body is read, malformed
and truncated frames, the event payload round trip, and the closed reply-code set
(REQ-001, AC-1).
"""

from __future__ import annotations

import asyncio
import socket
import struct

import pytest
from audit_store import ipc_protocol as mod
from audit_store.events import AuditEvent


def _event() -> AuditEvent:
    return AuditEvent(
        event_id="0198f3a6-0000-7000-8000-000000000001",
        event_type="turn_start",
        outcome="ok",
        service="agent",
        details_json={"k": "v"},
    )


def _stream_reader(data: bytes) -> asyncio.StreamReader:
    reader = asyncio.StreamReader()
    reader.feed_data(data)
    reader.feed_eof()
    return reader


class TestFraming:
    def test_round_trip(self) -> None:
        frame = mod.encode_frame({"kind": mod.KIND_STATUS})
        assert frame[:4] == struct.pack(">I", len(frame) - 4)
        assert mod.decode_payload(frame[4:]) == {"kind": "status"}

    def test_encode_refuses_oversized_payload(self) -> None:
        with pytest.raises(mod.FrameTooLargeError):
            mod.encode_frame({"x": "a" * 100}, max_bytes=50)

    def test_decode_refuses_non_object(self) -> None:
        with pytest.raises(mod.ProtocolError):
            mod.decode_payload(b"[1, 2]")

    def test_decode_refuses_invalid_json(self) -> None:
        with pytest.raises(mod.ProtocolError):
            mod.decode_payload(b"{not json")

    async def test_async_reader_round_trip(self) -> None:
        frame = mod.encode_frame({"kind": mod.KIND_HELLO})
        payload = await mod.read_frame(_stream_reader(frame))
        assert payload == {"kind": "hello"}

    async def test_async_reader_refuses_oversized_before_reading_body(self) -> None:
        # Only the header is present: reading the body would raise a truncation error,
        # so a FrameTooLargeError proves the check ran first.
        header = struct.pack(">I", 99999)
        with pytest.raises(mod.FrameTooLargeError):
            await mod.read_frame(_stream_reader(header), max_bytes=100)

    async def test_async_reader_refuses_empty_frame(self) -> None:
        with pytest.raises(mod.ProtocolError):
            await mod.read_frame(_stream_reader(struct.pack(">I", 0)))

    async def test_async_reader_refuses_truncated_frame(self) -> None:
        frame = mod.encode_frame({"kind": mod.KIND_STATUS})
        with pytest.raises(mod.ProtocolError):
            await mod.read_frame(_stream_reader(frame[:-2]))

    def test_blocking_reader_round_trip_and_limit(self) -> None:
        left, right = socket.socketpair()
        try:
            left.sendall(mod.encode_frame({"kind": mod.KIND_STATUS}))
            assert mod.recv_frame(right) == {"kind": "status"}
            left.sendall(struct.pack(">I", 99999))
            with pytest.raises(mod.FrameTooLargeError):
                mod.recv_frame(right, max_bytes=100)
        finally:
            left.close()
            right.close()

    def test_blocking_reader_refuses_closed_connection(self) -> None:
        left, right = socket.socketpair()
        left.close()
        try:
            with pytest.raises(mod.ProtocolError):
                mod.recv_frame(right)
        finally:
            right.close()


class TestEventPayload:
    def test_event_round_trip(self) -> None:
        event = _event()
        assert mod.event_from_payload(mod.event_to_payload(event)) == event

    def test_unknown_field_is_refused(self) -> None:
        payload = mod.event_to_payload(_event())
        payload["extra"] = "x"
        with pytest.raises(mod.ProtocolError):
            mod.event_from_payload(payload)

    def test_payload_survives_the_frame_codec(self) -> None:
        event = _event()
        frame = mod.encode_frame(
            {"kind": mod.KIND_APPEND, **mod.event_to_payload(event)}
        )
        payload = mod.decode_payload(frame[4:])
        payload.pop("kind")
        assert mod.event_from_payload(payload) == event


class TestReplies:
    def test_ok_reply_carries_fields(self) -> None:
        assert mod.ok_reply(record_hash="h") == {"ok": True, "record_hash": "h"}

    def test_persisted_reply_carries_the_field(self) -> None:
        # The success field marking a resend of a committed event is named by the module
        # constant rather than spelled on each side (REQ-001, AC-1).
        assert mod.FIELD_PERSISTED == "persisted"
        assert mod.ok_reply(record_hash="h", **{mod.FIELD_PERSISTED: True}) == {
            "ok": True,
            "record_hash": "h",
            "persisted": True,
        }

    @pytest.mark.parametrize("code", sorted(mod.REPLY_ERRORS))
    def test_every_code_builds_an_error_reply(self, code: str) -> None:
        assert mod.error_reply(code) == {"ok": False, "error": code}

    def test_unknown_code_is_refused(self) -> None:
        with pytest.raises(mod.ProtocolError):
            mod.error_reply("nope")

    def test_capacity_refusal_builds_an_error_reply(self) -> None:
        # A capacity refusal must be distinguishable from `queue_full` (REQ-003, AC-3).
        assert mod.error_reply(mod.ERR_CAPACITY_CRITICAL) == {
            "ok": False,
            "error": "capacity_critical",
        }

    def test_unknown_append_code_builds_an_error_reply(self) -> None:
        # An unknown append outcome must stay distinguishable from a refusal (REQ-001, AC-1).
        assert mod.error_reply(mod.ERR_APPEND_UNKNOWN) == {
            "ok": False,
            "error": "append_unknown",
        }

    def test_reply_set_is_exactly_the_typed_codes(self) -> None:
        assert mod.REPLY_ERRORS == {
            "queue_full",
            "unauthorized",
            "frame_too_large",
            "invalid_event",
            "store_refused",
            "bad_request",
            "capacity_critical",
            "append_unknown",
        }

    def test_request_kinds_are_append_only(self) -> None:
        assert mod.REQUEST_KINDS == {"hello", "append", "status"}
