"""scripts/audit_store/ipc_protocol.py — Frame protocol of the Audit Writer socket.

One definition shared by the Writer server and the socket-backed client Writer
(ADR-018 Decision 4). A frame is a 4-byte big-endian unsigned length followed by an
`orjson` payload; the declared length is checked against the maximum before the body
is read, so an oversized frame is refused without buffering it.

The request set is closed: `hello` (learn the peer identity), `append` (one event) and
`status` (store state and queue depth). There is no delete, update, query or
maintenance kind, which keeps the runtime path append-only by construction.

A reply carries either success fields or one code of the closed error set. For an append
the reply names one of three states: persisted, refused, or unknown.
"""

from __future__ import annotations

import asyncio
import dataclasses
import socket
import struct
from typing import Any

import orjson

from audit_store.events import AuditEvent

PROTOCOL_VERSION = 1
DEFAULT_SOCKET_PATH = "/opt/llm/run/audit_writer.sock"
SOCKET_ENV_VAR = "AUDIT_WRITER_SOCKET"
DEFAULT_MAX_FRAME_BYTES = 16384
DEFAULT_REQUEST_TIMEOUT_SECONDS = 5.0

KIND_HELLO = "hello"
KIND_APPEND = "append"
KIND_STATUS = "status"
REQUEST_KINDS = frozenset({KIND_HELLO, KIND_APPEND, KIND_STATUS})

ERR_QUEUE_FULL = "queue_full"
ERR_UNAUTHORIZED = "unauthorized"
ERR_FRAME_TOO_LARGE = "frame_too_large"
ERR_INVALID_EVENT = "invalid_event"
ERR_STORE_REFUSED = "store_refused"
ERR_BAD_REQUEST = "bad_request"
ERR_CAPACITY_CRITICAL = "capacity_critical"
ERR_APPEND_UNKNOWN = "append_unknown"
REPLY_ERRORS = frozenset(
    {
        ERR_QUEUE_FULL,
        ERR_UNAUTHORIZED,
        ERR_FRAME_TOO_LARGE,
        ERR_INVALID_EVENT,
        ERR_STORE_REFUSED,
        ERR_BAD_REQUEST,
        ERR_CAPACITY_CRITICAL,
        ERR_APPEND_UNKNOWN,
    }
)

# Success field marking a resend of an event the Writer had already committed.
FIELD_PERSISTED = "persisted"

_HEADER = struct.Struct(">I")
_EVENT_FIELDS = tuple(f.name for f in dataclasses.fields(AuditEvent))


class ProtocolError(RuntimeError):
    """A frame or payload that does not follow the protocol."""


class FrameTooLargeError(ProtocolError):
    """A frame whose declared or encoded size exceeds the configured maximum."""


def decode_payload(data: bytes) -> dict[str, Any]:
    """Parse one payload; it must be a JSON object."""
    try:
        payload = orjson.loads(data)
    except orjson.JSONDecodeError as exc:
        raise ProtocolError("payload is not valid JSON") from exc
    if not isinstance(payload, dict):
        raise ProtocolError("payload is not a JSON object")
    return payload


def encode_frame(
    payload: dict[str, Any], max_bytes: int = DEFAULT_MAX_FRAME_BYTES
) -> bytes:
    """Encode one payload as a length-prefixed frame within the size limit."""
    body = orjson.dumps(payload)
    if len(body) > max_bytes:
        raise FrameTooLargeError(f"frame of {len(body)} bytes exceeds {max_bytes}")
    return _HEADER.pack(len(body)) + body


def ok_reply(**fields: object) -> dict[str, Any]:
    """Build a success reply."""
    return {"ok": True, **fields}


def error_reply(code: str) -> dict[str, Any]:
    """Build a refusal reply carrying one code of the closed set."""
    if code not in REPLY_ERRORS:
        raise ProtocolError(f"unknown reply code: {code}")
    return {"ok": False, "error": code}


def event_to_payload(event: AuditEvent) -> dict[str, Any]:
    """Return the event as a JSON-ready dictionary of its contract fields."""
    return {name: getattr(event, name) for name in _EVENT_FIELDS}


def event_from_payload(payload: dict[str, Any]) -> AuditEvent:
    """Rebuild an event; unknown fields are refused, missing fields take defaults."""
    unknown = set(payload) - set(_EVENT_FIELDS)
    if unknown:
        raise ProtocolError(f"unknown event fields: {sorted(unknown)}")
    try:
        return AuditEvent(**payload)
    except TypeError as exc:
        raise ProtocolError("event fields do not match the contract") from exc


def _check_declared(length: int, max_bytes: int) -> None:
    if length == 0:
        raise ProtocolError("empty frame")
    if length > max_bytes:
        raise FrameTooLargeError(f"declared {length} bytes exceeds {max_bytes}")


async def read_frame(
    reader: asyncio.StreamReader, max_bytes: int = DEFAULT_MAX_FRAME_BYTES
) -> dict[str, Any]:
    """Read one frame from an asyncio stream; the size is checked before the body."""
    try:
        header = await reader.readexactly(_HEADER.size)
        (length,) = _HEADER.unpack(header)
        _check_declared(length, max_bytes)
        body = await reader.readexactly(length)
    except asyncio.IncompleteReadError as exc:
        raise ProtocolError("connection closed inside a frame") from exc
    return decode_payload(body)


def _recv_exact(sock: socket.socket, count: int) -> bytes:
    chunks: list[bytes] = []
    remaining = count
    while remaining:
        chunk = sock.recv(remaining)
        if not chunk:
            raise ProtocolError("connection closed inside a frame")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def recv_frame(
    sock: socket.socket, max_bytes: int = DEFAULT_MAX_FRAME_BYTES
) -> dict[str, Any]:
    """Read one frame from a blocking socket; the size is checked before the body."""
    (length,) = _HEADER.unpack(_recv_exact(sock, _HEADER.size))
    _check_declared(length, max_bytes)
    return decode_payload(_recv_exact(sock, length))
