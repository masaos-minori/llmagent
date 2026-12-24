"""scripts/audit_store/socket_writer.py — The socket-backed `AuditWriter` of a client.

Implements the `AuditWriter` protocol of `audit_store.client` over the Audit Writer's
Unix socket, so the Agent and every MCP process append through the Writer with no SQL
access and no store path key (ADR-018 INV-02). Every refusal, timeout and transport
failure raises `AuditUnavailableError`, so an audit-required operation is denied
whenever the Writer cannot be reached; an unreachable Writer reads as unavailable
(`is_available()` is false, `caller_identity()` is empty), never as success. A request
whose send completed and whose reply was lost raises the subclass
`AuditAppendUnknownError`, because the record may already exist.

The socket path is a fixed constant with an environment override for tests and
sandboxes. MCP child processes do not inherit the override (their environment is a
fixed allow-list), so they always use the constant.
"""

from __future__ import annotations

import contextlib
import os
import socket
import threading
import time
from collections.abc import Callable
from typing import Any

from shared.capacity_metrics import CapacityLevel

from audit_store import ipc_protocol as proto
from audit_store.client import AuditAppendUnknownError, AuditUnavailableError
from audit_store.events import AuditEvent

STATUS_CACHE_SECONDS = 1.0


def resolve_socket_path() -> str:
    """The Writer socket path: the environment override, otherwise the constant."""
    return os.environ.get(proto.SOCKET_ENV_VAR) or proto.DEFAULT_SOCKET_PATH


# One retry, for a reused socket that the Writer may have closed
_SEND_ATTEMPTS = 2


class SocketWriter:
    """Connect on demand to the Writer socket and speak the frame protocol."""

    def __init__(
        self,
        socket_path: str | None = None,
        *,
        timeout: float = proto.DEFAULT_REQUEST_TIMEOUT_SECONDS,
        max_frame_bytes: int = proto.DEFAULT_MAX_FRAME_BYTES,
        cache_seconds: float = STATUS_CACHE_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Bind to a socket path (resolved at use time when none is given)."""
        self._path = socket_path
        self._timeout = timeout
        self._max_frame = max_frame_bytes
        self._cache_seconds = cache_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._sock: socket.socket | None = None
        self._identity = ""
        # One entry per window answers both reads: the availability answer and the state the
        # same `status` reply carried. Both parts expire together.
        self._available: tuple[float, bool, str | None] | None = None

    # -- connection -------------------------------------------------------------

    def _drop(self) -> None:
        if self._sock is not None:
            with contextlib.suppress(OSError):
                self._sock.close()
        self._sock = None
        self._identity = ""

    def _send_receive(
        self, sock: socket.socket, payload: dict[str, Any]
    ) -> dict[str, Any]:
        sock.sendall(proto.encode_frame(payload, self._max_frame))
        return proto.recv_frame(sock, self._max_frame)

    def _sent_receive(
        self, sock: socket.socket, payload: dict[str, Any]
    ) -> tuple[dict[str, Any], bool]:
        """`_send_receive` with the send state of the attempt that failed.

        The flag is true once the frame has been handed to the socket, so a failure
        after the send may still have been committed by the Writer (REQ-004, AC-5);
        the exceptions are the same as `_send_receive` raises.
        """
        try:
            sock.sendall(proto.encode_frame(payload, self._max_frame))
        except OSError:
            return {}, False
        try:
            return proto.recv_frame(sock, self._max_frame), True
        except OSError, proto.ProtocolError:
            return {}, True

    def _open(self) -> socket.socket:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(self._timeout)
        try:
            sock.connect(self._path or resolve_socket_path())
            reply = self._send_receive(sock, {"kind": proto.KIND_HELLO})
        except OSError, proto.ProtocolError:
            sock.close()
            raise
        if reply.get("ok") is not True or not reply.get("identity"):
            sock.close()
            raise proto.ProtocolError("hello was refused")
        self._sock = sock
        self._identity = str(reply["identity"])
        return sock

    def _exchange(self, payload: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        """One request and its reply, with the send state of the attempt that failed.

        A stale connection is retried at most once. The flag reports whether the send
        completed in the attempt that produced the reply or the failure, so the caller
        can tell a request that may have been committed from one that never left.
        """
        with self._lock:
            for attempt in range(1, _SEND_ATTEMPTS + 1):
                reused = self._sock is not None
                try:
                    sock = self._sock or self._open()
                    return self._sent_receive(sock, payload)
                except OSError, proto.ProtocolError:
                    self._drop()
                    if attempt == _SEND_ATTEMPTS or not reused:
                        break
        raise AuditUnavailableError("audit Writer is unreachable")

    # -- AuditWriter protocol ---------------------------------------------------

    def append(self, event: AuditEvent) -> str:
        """Append one event and return its record hash, or raise the typed refusal.

        A persisted resend is a success reply, so the same return path answers it with
        the stored hash. An unknown outcome, either the `append_unknown` code or a lost
        reply after the send completed, raises `AuditAppendUnknownError`; a request that
        never reached the Writer keeps the plain error (REQ-004, AC-5).
        """
        payload = {"kind": proto.KIND_APPEND, **proto.event_to_payload(event)}
        reply, sent = self._exchange(payload)
        if reply.get("ok") is True and isinstance(reply.get("record_hash"), str):
            return str(reply["record_hash"])
        code = reply.get("error")
        if code == proto.ERR_APPEND_UNKNOWN:
            raise AuditAppendUnknownError(f"audit append outcome unknown: {code}")
        if not reply and sent:
            raise AuditAppendUnknownError(
                "audit append has no reply: the record may already exist"
            )
        raise AuditUnavailableError(
            f"audit Writer refused the append: {code if code in proto.REPLY_ERRORS else 'unknown'}"
        )

    def is_available(self) -> bool:
        """Whether the Writer answers and its store is open (cached briefly)."""
        return self._status_entry()[1]

    def capacity_state(self) -> str | None:
        """The state the Writer reported for its store, read from the same cached entry.

        None when the reply carried no state or the Writer is unreachable, so a consumer can
        tell "no state reported" from a healthy state. The entry is not read longer than the
        availability window, so the state is never older than the availability answer.
        """
        return self._status_entry()[2]

    def accepts_new_operations(self) -> bool:
        """Whether a new operation may start here (REQ-004, AC-4).

        Read from the cache, so a consumer that checks availability and then this decision
        does not send two requests inside one window. A completion record is appended
        regardless, which is why this is not the same question as `is_available`: an
        unreachable Writer answers false, the same fail-closed reading availability has.
        """
        _, available, state = self._status_entry()
        return available and state != CapacityLevel.CRITICAL

    def _status_entry(self) -> tuple[float, bool, str | None]:
        """The cached status entry, refreshed by one `status` exchange when it is stale."""
        now = self._clock()
        cached = self._available
        if cached is not None and now - cached[0] < self._cache_seconds:
            return cached
        try:
            reply, _ = self._exchange({"kind": proto.KIND_STATUS})
            available = reply.get("ok") is True and reply.get("store_open") is True
            state = reply.get("capacity_state")
        except AuditUnavailableError:
            available = False
            state = None
        entry = (now, available, state if isinstance(state, str) else None)
        self._available = entry
        return entry

    def caller_identity(self) -> str:
        """The identity the Writer derived for this connection; empty when unreachable."""
        with self._lock:
            if self._sock is not None and self._identity:
                return self._identity
            try:
                self._open()
            except OSError, proto.ProtocolError:
                self._drop()
                return ""
            return self._identity

    def close(self) -> None:
        """Close the connection; the next call reconnects."""
        with self._lock:
            self._drop()
