"""
tests/audit_store/test_maintenance_cli.py
Unit tests for audit_store/maintenance_cli.py (the operator commands).

Covers: each command's request payload against a stand-in maintenance server, the
refusals that happen before any connection, the printed reply fields, the exit code for
each error reply code, an unreachable socket, and the path resolver
(REQ-008, AC-8; AC-2).
"""

from __future__ import annotations

import shutil
import socket
import tempfile
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from audit_store import ipc_protocol as proto
from audit_store import maintenance_cli as mod
from audit_store import maintenance_protocol as mp

Behavior = Callable[[dict[str, Any]], dict[str, Any] | None]


class _StubServer:
    """A one-thread maintenance Writer stand-in: `behavior` maps a request to a reply.

    Returning None closes the connection without a reply, the state the module reports as
    unreachable.
    """

    def __init__(self, path: str, behavior: Behavior) -> None:
        self.path = path
        self.behavior = behavior
        self.requests: list[dict[str, Any]] = []
        self._sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._sock.bind(path)
        self._sock.listen(8)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self) -> None:
        self._sock.settimeout(0.1)
        while not self._stop.is_set():
            try:
                conn, _ = self._sock.accept()
            except (TimeoutError, OSError):
                continue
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
        except (OSError, proto.ProtocolError):
            return
        finally:
            conn.close()

    def stop(self) -> None:
        self._stop.set()
        self._sock.close()


@pytest.fixture()
def workdir() -> Iterator[Path]:
    path = Path(tempfile.mkdtemp(prefix="mcli-", dir="/tmp"))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


@pytest.fixture()
def stub(
    workdir: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Callable[[Behavior], _StubServer]]:
    """Bind the stand-in at the path the resolver derives from the environment override."""
    servers: list[_StubServer] = []
    monkeypatch.setenv(proto.SOCKET_ENV_VAR, str(workdir / "m.sock"))

    def _start(behavior: Behavior) -> _StubServer:
        server = _StubServer(
            str(workdir / f"m.sock{mod.MAINTENANCE_SOCKET_SUFFIX}"), behavior
        )
        servers.append(server)
        return server

    yield _start
    for server in servers:
        server.stop()


def _answers(kind: str, **fields: Any) -> Behavior:
    """A stand-in that answers every request with the reply of that command."""
    return lambda frame: mp.maintenance_reply(kind, **fields)


class TestCommands:
    def test_purge_sends_its_kind_and_prints_the_counts(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        server = stub(_answers("purge", deleted=2, blocked=1, batches=1))
        assert mod.main(["purge"]) == mod.EXIT_OK
        assert mod.main(["purge", "--stream-id", "instance-a"]) == mod.EXIT_OK
        # One request per command: no `hello` is sent, the maintenance vocabulary has no such kind.
        assert server.requests == [
            {"kind": "purge", "arguments": {}},
            {"kind": "purge", "arguments": {"stream_id": "instance-a"}},
        ]
        assert capsys.readouterr().out == (
            "purge: deleted=2 blocked=1 batches=1\n"
            "purge: deleted=2 blocked=1 batches=1\n"
        )

    def test_verify_prints_one_line_per_finding(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        finding = {"stream_id": "instance-a", "event_seq": 7, "reason": "hash_mismatch"}
        server = stub(_answers("verify", findings=[finding]))
        assert mod.main(["verify", "--stream-id", "instance-a"]) == mod.EXIT_OK
        assert server.requests == [
            {"kind": "verify", "arguments": {"stream_id": "instance-a"}}
        ]
        assert capsys.readouterr().out == "verify: instance-a 7 hash_mismatch\n"

    def test_verify_says_when_it_found_nothing(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        stub(_answers("verify", findings=[]))
        assert mod.main(["verify"]) == mod.EXIT_OK
        assert capsys.readouterr().out == "verify: no finding\n"

    def test_hold_prints_its_identifier_scope_and_count(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        server = stub(_answers("hold", created=1))
        assert mod.main(
            ["hold", "--scope", "stream:instance-a", "--hold-id", "h1"]
        ) == (mod.EXIT_OK)
        assert server.requests == [
            {
                "kind": "hold",
                "arguments": {"scope": "stream:instance-a", "hold_id": "h1"},
            }
        ]
        assert capsys.readouterr().out == "hold: h1 scope=stream:instance-a created=1\n"

    def test_hold_names_the_writer_when_it_sends_no_identifier(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # The reply carries a count only, so a name the command did not give cannot be printed.
        stub(_answers("hold", created=1))
        assert mod.main(["hold", "--scope", "all"]) == mod.EXIT_OK
        assert (
            capsys.readouterr().out
            == "hold: assigned by the Writer scope=all created=1\n"
        )

    def test_release_prints_the_removed_identifier_and_count(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        server = stub(_answers("release", released=1))
        assert mod.main(["release", "--hold-id", "h1"]) == mod.EXIT_OK
        assert server.requests == [{"kind": "release", "arguments": {"hold_id": "h1"}}]
        assert capsys.readouterr().out == "release: h1 released=1\n"

    def test_run_command_sends_one_request_and_reads_one_reply(
        self, stub: Callable[[Behavior], _StubServer]
    ) -> None:
        server = stub(_answers("purge", deleted=1, blocked=0, batches=1))
        reply = mod.run_command(
            mod.parse_command(["purge"]), socket_path=str(server.path)
        )
        assert reply == {
            "ok": True,
            "kind": "purge",
            "deleted": 1,
            "blocked": 0,
            "batches": 1,
        }
        assert server.requests == [{"kind": "purge", "arguments": {}}]


class TestRefusedBeforeConnecting:
    def test_unknown_command_is_refused_by_the_protocol_rule(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        server = stub(_answers("purge", deleted=0, blocked=0, batches=0))
        assert mod.main(["delete"]) == mod.EXIT_REFUSED
        assert "delete" in capsys.readouterr().err
        assert server.requests == []

    def test_missing_required_argument_is_refused(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        server = stub(_answers("hold", created=1))
        assert mod.main(["hold"]) == mod.EXIT_REFUSED
        assert "scope" in capsys.readouterr().err
        assert mod.main(["release"]) == mod.EXIT_REFUSED
        assert "hold_id" in capsys.readouterr().err
        assert server.requests == []

    def test_scope_outside_the_grammar_is_refused(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # AC-8: the accepted scope is `all` or `stream:<stream_id>`, never a statement.
        server = stub(_answers("hold", created=1))
        assert (
            mod.main(["hold", "--scope", "DELETE FROM audit_events"])
            == mod.EXIT_REFUSED
        )
        assert "grammar" in capsys.readouterr().err
        assert server.requests == []

    def test_argument_outside_the_command_is_refused(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        server = stub(_answers("release", released=1))
        assert mod.main(["release", "--scope", "all"]) == mod.EXIT_REFUSED
        assert "outside the allowed names" in capsys.readouterr().err
        assert server.requests == []


class TestErrorReplies:
    @pytest.mark.parametrize("code", sorted(proto.REPLY_ERRORS))
    def test_every_error_reply_exits_one_and_names_the_code(
        self,
        code: str,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        stub(lambda frame: proto.error_reply(code))
        assert mod.main(["verify"]) == mod.EXIT_REFUSED
        assert code in capsys.readouterr().err

    def test_unknown_reply_code_is_reported_as_unknown(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        stub(lambda frame: {"ok": False, "error": "other"})
        assert mod.main(["verify"]) == mod.EXIT_REFUSED
        assert "unknown" in capsys.readouterr().err


class TestUnreachableSocket:
    def test_absent_socket_exits_two(
        self,
        workdir: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # The resolver derives the path, so the message names the derived file, not the override.
        monkeypatch.setenv(proto.SOCKET_ENV_VAR, str(workdir / "absent.sock"))
        assert mod.main(["verify"]) == mod.EXIT_UNREACHABLE
        err = capsys.readouterr().err
        assert "absent.sock" in err and "cannot be reached" in err

    def test_peer_that_answers_nothing_exits_two(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        stub(lambda frame: None)
        assert mod.main(["verify"]) == mod.EXIT_UNREACHABLE
        assert "cannot be reached" in capsys.readouterr().err

    def test_a_hang_past_the_timeout_exits_two(
        self, stub: Callable[[Behavior], _StubServer]
    ) -> None:
        # A hung Writer must not hold an operator command open past its timeout.
        hang = stub(lambda frame: time.sleep(2))
        with pytest.raises(mod.MaintenanceUnreachableError):
            mod.run_command(
                mod.parse_command(["verify"]), socket_path=str(hang.path), timeout=0.1
            )


class TestSocketPathResolver:
    def test_environment_override_is_used(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv(proto.SOCKET_ENV_VAR, "/tmp/mcli-test/run/m.sock")
        assert mod.resolve_maintenance_socket_path() == (
            f"/tmp/mcli-test/run/m.sock{mod.MAINTENANCE_SOCKET_SUFFIX}"
        )

    def test_default_is_the_constant_with_the_suffix(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv(proto.SOCKET_ENV_VAR, raising=False)
        assert mod.resolve_maintenance_socket_path() == (
            f"{proto.DEFAULT_SOCKET_PATH}{mod.MAINTENANCE_SOCKET_SUFFIX}"
        )
