"""
tests/audit_store/test_socket_writer.py
Unit tests for audit_store/socket_writer.py (the client-side Writer).

Covers: identity learned from `hello`, a reply timeout, a closed connection, each
typed refusal mapped to `AuditUnavailableError`, the fault-injection cases of a lost
acknowledgement (reply lost after the send, a refused reconnection, a persisted resend,
and an `append_unknown` reply) with the unknown error as a subclass of the unavailable
error, the availability cache window, the capacity state carried by the same entry, the
decision that follows from it, and the socket path resolver (REQ-004, REQ-005, REQ-006;
AC-4, AC-6).
"""

from __future__ import annotations

import contextlib
import shutil
import socket
import tempfile
import threading
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from audit_store import ipc_protocol as proto
from audit_store import socket_writer as mod
from audit_store.client import AuditClient, AuditUnavailableError
from audit_store.events import AuditEvent
from shared.capacity_metrics import CapacityLevel

Behavior = Callable[[dict[str, Any]], dict[str, Any] | None]


class _StubServer:
    """A one-thread Writer stand-in: `behavior` maps a request to a reply.

    Returning None closes the connection without a reply; a `hang` reply is never sent.
    """

    def __init__(self, path: str, behavior: Behavior) -> None:
        self.path = path
        self.behavior = behavior
        self.requests: list[dict[str, Any]] = []
        self._sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._sock.bind(path)
        self._sock.listen(8)
        self._stop = threading.Event()
        self._conns: list[socket.socket] = []
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self) -> None:
        self._sock.settimeout(0.1)
        while not self._stop.is_set():
            try:
                conn, _ = self._sock.accept()
            except TimeoutError, OSError:
                continue
            self._conns.append(conn)
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn: socket.socket) -> None:
        conn.settimeout(5)
        try:
            while True:
                frame = proto.recv_frame(conn)
                self.requests.append(frame)
                reply = self.behavior(frame)
                if reply is None:
                    return
                conn.sendall(proto.encode_frame(reply))
        except OSError, proto.ProtocolError:
            return
        finally:
            conn.close()

    def stop(self) -> None:
        """Stop listening and close accepted connections, as a restart does."""
        self._stop.set()
        self._sock.close()
        for conn in self._conns:
            with contextlib.suppress(OSError):
                conn.shutdown(socket.SHUT_RDWR)


def _normal(frame: dict[str, Any]) -> dict[str, Any]:
    kind = frame["kind"]
    if kind == proto.KIND_HELLO:
        return proto.ok_reply(identity="uid:1000", protocol_version=1)
    if kind == proto.KIND_STATUS:
        return proto.ok_reply(store_open=True, queue_depth=0, protocol_version=1)
    return proto.ok_reply(record_hash="h" * 64)


@pytest.fixture()
def workdir() -> Iterator[Path]:
    path = Path(tempfile.mkdtemp(prefix="sw-", dir="/tmp"))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


@pytest.fixture()
def stub(workdir: Path) -> Iterator[Callable[[Behavior], _StubServer]]:
    servers: list[_StubServer] = []

    def _start(behavior: Behavior) -> _StubServer:
        server = _StubServer(str(workdir / "s.sock"), behavior)
        servers.append(server)
        return server

    yield _start
    for server in servers:
        server.stop()


def _event() -> AuditEvent:
    return AuditEvent(
        event_id="0198f3a6-0000-7000-8000-000000000001",
        event_type="turn_start",
        outcome="ok",
        service="agent",
        service_instance_id="i",
        stream_id="i",
    )


class TestIdentity:
    def test_identity_comes_from_hello(self, stub: Any) -> None:
        server = stub(_normal)
        writer = mod.SocketWriter(server.path, timeout=2)
        assert writer.caller_identity() == "uid:1000"
        assert server.requests[0]["kind"] == proto.KIND_HELLO
        writer.close()

    def test_unreachable_writer_has_no_identity(self, workdir: Path) -> None:
        writer = mod.SocketWriter(str(workdir / "absent.sock"), timeout=1)
        assert writer.caller_identity() == ""

    def test_refused_hello_has_no_identity(self, stub: Any) -> None:
        server = stub(lambda frame: proto.error_reply(proto.ERR_UNAUTHORIZED))
        assert mod.SocketWriter(server.path, timeout=2).caller_identity() == ""


class TestAppend:
    def test_append_returns_the_record_hash(self, stub: Any) -> None:
        server = stub(_normal)
        writer = mod.SocketWriter(server.path, timeout=2)
        assert writer.append(_event()) == "h" * 64
        assert [r["kind"] for r in server.requests] == ["hello", "append"]

    @pytest.mark.parametrize("code", sorted(proto.REPLY_ERRORS))
    def test_every_typed_refusal_is_an_unavailable_error(
        self, stub: Any, code: str
    ) -> None:
        def behavior(frame: dict[str, Any]) -> dict[str, Any]:
            if frame["kind"] == proto.KIND_APPEND:
                return proto.error_reply(code)
            return _normal(frame)

        writer = mod.SocketWriter(stub(behavior).path, timeout=2)
        with pytest.raises(AuditUnavailableError, match=code):
            writer.append(_event())

    def test_reply_lost_after_the_send_raises_the_unknown_error(
        self, stub: Any
    ) -> None:
        # The frame reached the Writer, so the record may already exist.
        def behavior(frame: dict[str, Any]) -> dict[str, Any] | None:
            return None if frame["kind"] == proto.KIND_APPEND else _normal(frame)

        writer = mod.SocketWriter(stub(behavior).path, timeout=2)
        with pytest.raises(mod.AuditAppendUnknownError):
            writer.append(_event())

    def test_reconnect_failure_raises_the_plain_error(
        self, stub: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # The second attempt never sends, so nothing could have been written.
        attempts = 0

        def refusing_socket(family: int = -1, kind: int = -1) -> socket.socket:
            nonlocal attempts
            attempts += 1
            if attempts > 1:
                raise OSError("reconnect refused")
            return real_socket(family, kind)

        real_socket = socket.socket
        monkeypatch.setattr(socket, "socket", refusing_socket)
        writer = mod.SocketWriter(stub(_normal).path, timeout=2)
        with pytest.raises(AuditUnavailableError) as exc:
            writer.append(_event())
        assert not isinstance(exc.value, mod.AuditAppendUnknownError)
        assert attempts == 2

    def test_persisted_resend_returns_the_stored_hash(self, stub: Any) -> None:
        def behavior(frame: dict[str, Any]) -> dict[str, Any]:
            if frame["kind"] == proto.KIND_APPEND:
                return proto.ok_reply(record_hash="h" * 64, persisted=True)
            return _normal(frame)

        writer = mod.SocketWriter(stub(behavior).path, timeout=2)
        assert writer.append(_event()) == "h" * 64

    def test_unknown_reply_raises_the_unknown_error(self, stub: Any) -> None:
        def behavior(frame: dict[str, Any]) -> dict[str, Any]:
            if frame["kind"] == proto.KIND_APPEND:
                return proto.error_reply(proto.ERR_APPEND_UNKNOWN)
            return _normal(frame)

        writer = mod.SocketWriter(stub(behavior).path, timeout=2)
        with pytest.raises(mod.AuditAppendUnknownError):
            writer.append(_event())

    def test_unknown_error_is_catchable_as_the_unavailable_error(
        self, stub: Any
    ) -> None:
        def behavior(frame: dict[str, Any]) -> dict[str, Any]:
            if frame["kind"] == proto.KIND_APPEND:
                return proto.error_reply(proto.ERR_APPEND_UNKNOWN)
            return _normal(frame)

        writer = mod.SocketWriter(stub(behavior).path, timeout=2)
        # A caller that catches the parent keeps working (REQ-004, AC-5).
        with pytest.raises(AuditUnavailableError):
            writer.append(_event())

    def test_unreachable_writer_raises_the_typed_error(self, workdir: Path) -> None:
        writer = mod.SocketWriter(str(workdir / "absent.sock"), timeout=1)
        with pytest.raises(AuditUnavailableError):
            writer.append(_event())

    def test_reply_timeout_raises_the_unknown_error(self, stub: Any) -> None:
        # The send completed before the timeout, so the append may have committed.
        def behavior(frame: dict[str, Any]) -> dict[str, Any] | None:
            if frame["kind"] == proto.KIND_APPEND:
                threading.Event().wait(1.5)
                return None
            return _normal(frame)

        writer = mod.SocketWriter(stub(behavior).path, timeout=0.3)
        with pytest.raises(mod.AuditAppendUnknownError):
            writer.append(_event())

    def test_closed_connection_raises_the_unknown_error(self, stub: Any) -> None:
        def behavior(frame: dict[str, Any]) -> dict[str, Any] | None:
            return None if frame["kind"] == proto.KIND_APPEND else _normal(frame)

        writer = mod.SocketWriter(stub(behavior).path, timeout=2)
        with pytest.raises(mod.AuditAppendUnknownError):
            writer.append(_event())

    def test_a_restarted_writer_is_reconnected_once(
        self, stub: Any, workdir: Path
    ) -> None:
        first = stub(_normal)
        writer = mod.SocketWriter(first.path, timeout=2)
        assert writer.append(_event()) == "h" * 64
        first.stop()
        Path(first.path).unlink()
        second = _StubServer(first.path, _normal)
        try:
            assert writer.append(_event()) == "h" * 64
        finally:
            second.stop()

    def test_a_late_reply_is_not_read_by_the_next_append(self, stub: Any) -> None:
        replied = threading.Event()
        appends = 0

        def behavior(frame: dict[str, Any]) -> dict[str, Any]:
            nonlocal appends
            if frame["kind"] != proto.KIND_APPEND:
                return _normal(frame)
            appends += 1
            if appends == 1:
                replied.wait(1.0)
                return proto.ok_reply(record_hash="a" * 64)
            return proto.ok_reply(record_hash="b" * 64)

        writer = mod.SocketWriter(stub(behavior).path, timeout=0.3)
        with pytest.raises(mod.AuditAppendUnknownError):
            writer.append(_event())
        replied.set()
        assert writer.append(_event()) == "b" * 64

    def test_a_sent_request_without_a_reply_is_not_resent(self, stub: Any) -> None:
        def behavior(frame: dict[str, Any]) -> dict[str, Any] | None:
            return None if frame["kind"] == proto.KIND_APPEND else _normal(frame)

        server = stub(behavior)
        writer = mod.SocketWriter(server.path, timeout=2)
        assert writer.caller_identity() == "uid:1000"
        with pytest.raises(mod.AuditAppendUnknownError):
            writer.append(_event())
        assert [r["kind"] for r in server.requests] == ["hello", "append"]

    def test_an_interrupted_exchange_drops_the_connection(
        self, stub: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        server = stub(_normal)
        writer = mod.SocketWriter(server.path, timeout=2)
        assert writer.append(_event()) == "h" * 64
        real_recv = proto.recv_frame

        def interrupted(*_: object) -> dict[str, Any]:
            raise KeyboardInterrupt

        monkeypatch.setattr(mod.proto, "recv_frame", interrupted)
        with pytest.raises(KeyboardInterrupt):
            writer.append(_event())
        monkeypatch.setattr(mod.proto, "recv_frame", real_recv)
        assert writer.append(_event()) == "h" * 64
        assert [r["kind"] for r in server.requests].count(proto.KIND_HELLO) == 2

    def test_malformed_success_reply_is_a_refusal(self, stub: Any) -> None:
        def behavior(frame: dict[str, Any]) -> dict[str, Any]:
            if frame["kind"] == proto.KIND_APPEND:
                return proto.ok_reply()
            return _normal(frame)

        with pytest.raises(AuditUnavailableError):
            mod.SocketWriter(stub(behavior).path, timeout=2).append(_event())


class TestAvailability:
    def test_available_when_the_store_is_open(self, stub: Any) -> None:
        assert mod.SocketWriter(stub(_normal).path, timeout=2).is_available() is True

    def test_unavailable_when_the_store_is_closed(self, stub: Any) -> None:
        def behavior(frame: dict[str, Any]) -> dict[str, Any]:
            if frame["kind"] == proto.KIND_STATUS:
                return proto.ok_reply(store_open=False)
            return _normal(frame)

        assert mod.SocketWriter(stub(behavior).path, timeout=2).is_available() is False

    def test_unavailable_when_unreachable(self, workdir: Path) -> None:
        writer = mod.SocketWriter(str(workdir / "absent.sock"), timeout=1)
        assert writer.is_available() is False

    def test_answer_is_cached_inside_the_window(self, stub: Any) -> None:
        now = [100.0]
        server = stub(_normal)
        writer = mod.SocketWriter(
            server.path, timeout=2, cache_seconds=1.0, clock=lambda: now[0]
        )
        assert writer.is_available() is True
        status_count = sum(r["kind"] == proto.KIND_STATUS for r in server.requests)
        assert writer.is_available() is True
        assert (
            sum(r["kind"] == proto.KIND_STATUS for r in server.requests) == status_count
        )
        now[0] += 5
        assert writer.is_available() is True
        assert (
            sum(r["kind"] == proto.KIND_STATUS for r in server.requests)
            == status_count + 1
        )


class TestCapacityState:
    def test_state_comes_from_the_status_reply(self, stub: Any) -> None:
        def behavior(frame: dict[str, Any]) -> dict[str, Any]:
            if frame["kind"] == proto.KIND_STATUS:
                return proto.ok_reply(
                    store_open=True, capacity_state=CapacityLevel.CRITICAL.value
                )
            return _normal(frame)

        writer = mod.SocketWriter(stub(behavior).path, timeout=2)
        assert writer.capacity_state() == CapacityLevel.CRITICAL

    def test_no_state_is_reported_as_none_not_as_healthy(self, stub: Any) -> None:
        # A Writer that predates the reply change answers without the key; that is no state,
        # not a healthy state, so the two readings stay distinguishable.
        writer = mod.SocketWriter(stub(_normal).path, timeout=2)
        assert writer.capacity_state() is None
        assert writer.accepts_new_operations() is True

    def test_state_is_cached_with_the_availability_answer(self, stub: Any) -> None:
        def behavior(frame: dict[str, Any]) -> dict[str, Any]:
            if frame["kind"] == proto.KIND_STATUS:
                state = critical[0]
                return proto.ok_reply(store_open=True, capacity_state=state)
            return _normal(frame)

        critical = [CapacityLevel.WARNING.value]
        server = stub(behavior)
        now = [100.0]
        writer = mod.SocketWriter(
            server.path, timeout=2, cache_seconds=1.0, clock=lambda: now[0]
        )
        assert writer.is_available() is True
        assert writer.capacity_state() == CapacityLevel.WARNING
        # Inside the window the cached entry answers both reads, so no second request runs.
        critical[0] = CapacityLevel.CRITICAL.value
        assert writer.capacity_state() == CapacityLevel.WARNING
        assert writer.accepts_new_operations() is True
        assert sum(frame["kind"] == proto.KIND_STATUS for frame in server.requests) == 1
        now[0] += 5
        assert writer.capacity_state() == CapacityLevel.CRITICAL
        assert sum(frame["kind"] == proto.KIND_STATUS for frame in server.requests) == 2

    @pytest.mark.parametrize(
        ("level", "accepts"),
        [
            (CapacityLevel.OK, True),
            (CapacityLevel.WARNING, True),
            (CapacityLevel.CRITICAL, False),
        ],
    )
    def test_new_operations_are_refused_only_at_critical(
        self, stub: Any, level: CapacityLevel, accepts: bool
    ) -> None:
        def behavior(frame: dict[str, Any]) -> dict[str, Any]:
            if frame["kind"] == proto.KIND_STATUS:
                return proto.ok_reply(store_open=True, capacity_state=level.value)
            return _normal(frame)

        writer = mod.SocketWriter(stub(behavior).path, timeout=2)
        assert writer.accepts_new_operations() is accepts

    def test_accepts_new_operations_is_false_at_critical(self, stub: Any) -> None:
        def behavior(frame: dict[str, Any]) -> dict[str, Any]:
            if frame["kind"] == proto.KIND_STATUS:
                return proto.ok_reply(
                    store_open=True, capacity_state=CapacityLevel.CRITICAL.value
                )
            return _normal(frame)

        server = stub(behavior)
        writer = mod.SocketWriter(server.path, timeout=2)
        assert writer.is_available() is True
        assert writer.accepts_new_operations() is False
        # AC-4: the decision stops new work, but an append still goes through.
        assert writer.append(_event()) == "h" * 64

    def test_accepts_new_operations_is_false_for_an_unreachable_writer(
        self, workdir: Path
    ) -> None:
        writer = mod.SocketWriter(str(workdir / "absent.sock"), timeout=1)
        assert writer.is_available() is False
        assert writer.capacity_state() is None
        assert writer.accepts_new_operations() is False


class TestWithAuditClient:
    def test_client_appends_through_the_socket_writer(self, stub: Any) -> None:
        server = stub(_normal)
        client = AuditClient(
            mod.SocketWriter(server.path, timeout=2),
            service="agent",
            service_instance_id="i",
        )
        assert client.append(_event()) == "h" * 64

    def test_client_refuses_when_the_writer_is_down(self, workdir: Path) -> None:
        client = AuditClient(
            mod.SocketWriter(str(workdir / "absent.sock"), timeout=1),
            service="agent",
            service_instance_id="i",
        )
        with pytest.raises(AuditUnavailableError):
            client.append(_event())


class TestResolver:
    def test_environment_override_wins(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv(proto.SOCKET_ENV_VAR, "/tmp/x.sock")
        assert mod.resolve_socket_path() == "/tmp/x.sock"

    def test_default_is_the_shared_constant(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv(proto.SOCKET_ENV_VAR, raising=False)
        assert mod.resolve_socket_path() == proto.DEFAULT_SOCKET_PATH
        assert proto.DEFAULT_SOCKET_PATH == "/opt/llm/run/audit_writer.sock"
