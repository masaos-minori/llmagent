"""
tests/audit_store/test_maintenance_cli.py
Unit tests for audit_store/maintenance_cli.py (the operator commands).

Covers: each command's request payload against a stand-in maintenance server, the
refusals that happen before any connection, the printed reply fields, the exit code for
each error reply code, an unreachable socket, the frame limit the reply is read with, the
offline `restore` command (its refusal while the socket answers, its refusal of a store it
would have to recreate, its pre-open refusal of a stale `-wal` sibling, and what it prints),
and the path resolver (REQ-008, AC-8; AC-2, AC-3, AC-5).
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
from audit_store import writer_config as wc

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
            except TimeoutError, OSError:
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
        except OSError, proto.ProtocolError:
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
        request = mod.parse_command(["purge"])
        assert isinstance(request, mp.MaintenanceRequest)
        reply = mod.run_command(request, socket_path=str(server.path))
        assert reply == {
            "ok": True,
            "kind": "purge",
            "deleted": 1,
            "blocked": 0,
            "batches": 1,
        }
        assert server.requests == [{"kind": "purge", "arguments": {}}]

    def test_query_sends_its_period_and_prints_the_counts(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        row: dict[str, object] = {name: "x" for name in mp.QUERY_ROW_FIELDS}
        row["event_seq"] = 1
        server = stub(_answers("query", rows=[row], truncated=True))
        assert (
            mod.main(
                ["query", "--period-start", "1", "--period-end", "2", "--limit", "1"]
            )
            == mod.EXIT_OK
        )
        assert server.requests == [
            {
                "kind": "query",
                "arguments": {"period_start": "1", "period_end": "2", "limit": "1"},
            }
        ]
        assert capsys.readouterr().out == "query: rows=1 truncated=true\n"

    def test_export_prints_the_manifest_it_reported(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # The reply for export is the manifest object, not rows (owner decision of 2026-12-08).
        manifest = {
            "op": "export",
            "format": "csv",
            "rows_returned": "2",
            "truncated": "false",
            "path_hash": "a" * 64,
            "backup_id": "job-1",
        }
        server = stub(_answers("export", manifest=manifest))
        assert (
            mod.main(
                [
                    "export",
                    "--period-start",
                    "1",
                    "--period-end",
                    "2",
                    "--format",
                    "csv",
                ]
            )
            == mod.EXIT_OK
        )
        assert server.requests == [
            {
                "kind": "export",
                "arguments": {
                    "period_start": "1",
                    "period_end": "2",
                    "format": "csv",
                },
            }
        ]
        assert capsys.readouterr().out == (
            f"export: format=csv rows=2 truncated=false path_hash={'a' * 64}\n"
        )

    def test_backup_prints_the_manifest_identifier(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        manifest = {
            "backup_id": "job-1",
            "store_uuid": "u",
            "generation": 1,
            "user_version": 4,
            "schema_fingerprint": "f",
            "row_count": 12,
            "verified_at": 1.0,
            "source_store_path_hash": "h",
        }
        server = stub(_answers("backup", manifest=manifest))
        assert mod.main(["backup"]) == mod.EXIT_OK
        assert server.requests == [{"kind": "backup", "arguments": {}}]
        assert capsys.readouterr().out == "backup: backup_id=job-1 rows=12\n"

    def test_resolve_sends_its_operation_and_prints_the_line(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        server = stub(_answers("resolve", resolved=1))
        assert mod.main(["resolve", "--operation-id", "op-1"]) == mod.EXIT_OK
        assert server.requests == [
            {"kind": "resolve", "arguments": {"operation_id": "op-1"}}
        ]
        assert capsys.readouterr().out == "resolve: op-1 resolved=1\n"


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

    def test_resolve_without_the_operation_identifier_is_refused_before_connecting(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # The refusal happens before the connection is opened, which is what this class pins.
        server = stub(_answers("resolve", resolved=1))
        assert mod.main(["resolve"]) == mod.EXIT_REFUSED
        assert "operation_id" in capsys.readouterr().err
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

    def test_query_without_its_period_is_refused_before_connecting(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # AC-3: the mandatory period is refused by the protocol rule, before any connection.
        server = stub(_answers("query", rows=[], truncated=False))
        assert mod.main(["query", "--period-end", "2"]) == mod.EXIT_REFUSED
        assert "period_start" in capsys.readouterr().err
        assert server.requests == []

    def test_export_format_outside_the_closed_set_is_refused(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        server = stub(_answers("export", manifest={}))
        assert (
            mod.main(
                [
                    "export",
                    "--period-start",
                    "1",
                    "--period-end",
                    "2",
                    "--format",
                    "xml",
                ]
            )
            == mod.EXIT_REFUSED
        )
        assert "--format" in capsys.readouterr().err
        assert server.requests == []

    def test_restore_without_a_generation_is_refused_before_connecting(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        server = stub(_answers("backup", manifest={}))
        assert mod.main(["restore"]) == mod.EXIT_REFUSED
        assert "backup_id" in capsys.readouterr().err
        assert server.requests == []


class TestErrorReplies:
    # `append_unknown` is an unknown outcome, not a refusal.
    @pytest.mark.parametrize(
        "code", sorted(proto.REPLY_ERRORS - {proto.ERR_APPEND_UNKNOWN})
    )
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
        assert "outcome unknown" in capsys.readouterr().err

    def test_a_hang_past_the_timeout_exits_two(
        self, stub: Callable[[Behavior], _StubServer]
    ) -> None:
        # A hung Writer must not hold an operator command open past its timeout.
        hang = stub(lambda frame: time.sleep(2))
        with pytest.raises(mod.MaintenanceOutcomeUnknownError):
            request = mod.parse_command(["verify"])
            assert isinstance(request, mp.MaintenanceRequest)
            mod.run_command(request, socket_path=str(hang.path), timeout=0.1)

    def test_the_default_wait_exceeds_the_configured_server_wait(
        self,
        stub: Callable[[Behavior], _StubServer],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        server = stub(_answers("verify"))
        monkeypatch.setattr(
            mod, "resolve_config", lambda: wc.WriterConfig(request_timeout_seconds=30.0)
        )
        waits: list[float | None] = []

        class _Recording(socket.socket):
            def settimeout(self, value: float | None) -> None:
                waits.append(value)
                super().settimeout(value)

        monkeypatch.setattr(mod.socket, "socket", _Recording)
        request = mod.parse_command(["verify"])
        assert isinstance(request, mp.MaintenanceRequest)
        mod.run_command(request, socket_path=str(server.path))
        assert max(w for w in waits if w is not None) > 30.0

    def test_an_unreachable_socket_says_so(self, workdir: Path) -> None:
        with pytest.raises(mod.MaintenanceUnreachableError, match="cannot be reached"):
            request = mod.parse_command(["verify"])
            assert isinstance(request, mp.MaintenanceRequest)
            mod.run_command(request, socket_path=str(workdir / "no.sock"))

    def test_an_unknown_reply_is_not_printed_as_refused(
        self,
        stub: Callable[[Behavior], _StubServer],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        stub(lambda frame: proto.error_reply(proto.ERR_APPEND_UNKNOWN))
        assert mod.main(["purge"]) == mod.EXIT_UNREACHABLE
        err = capsys.readouterr().err
        assert "outcome unknown" in err
        assert "refused" not in err


class TestReplyFrameLimit:
    def test_the_reply_is_read_with_the_configured_maintenance_limit(
        self,
        workdir: Path,
        stub: Callable[[Behavior], _StubServer],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # The configured limit governs the reply read, so a reply that the protocol default
        # would accept is refused when the configuration names a smaller one (AC-3).
        config = workdir / "writer.toml"
        config.write_text(
            f'maintenance_frame_bytes = 128\nstore_path = "{workdir / "audit.sqlite"}"\n'
        )
        monkeypatch.setenv(mod.CONFIG_ENV_VAR, str(config))
        row = {name: "x" * 20 for name in mp.QUERY_ROW_FIELDS}
        server = stub(_answers("query", rows=[row], truncated=False))
        assert mod.main(["query", "--period-start", "1", "--period-end", "2"]) == (
            mod.EXIT_UNREACHABLE
        )
        assert "outcome unknown" in capsys.readouterr().err
        # The refusal happened at the reply read: the request itself was sent.
        assert len(server.requests) == 1

    def test_no_configuration_file_leaves_the_writer_default(
        self, workdir: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # The configured limit is the authority; the default is used only when no file is present.
        monkeypatch.setenv(mod.CONFIG_ENV_VAR, str(workdir / "absent.toml"))
        assert mod.resolve_config().maintenance_frame_bytes == (
            wc.DEFAULT_MAINTENANCE_FRAME_BYTES
        )


class _StandInStore:
    """The store the offline command opens: it records what the run appended through it."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self.appended: list[Any] = []
        self.closed = False

    def append(self, event: Any) -> str:
        self.appended.append(event)
        return "record-hash"

    def close(self) -> None:
        self.closed = True


class TestOfflineRestore:
    def test_restore_refuses_while_the_maintenance_socket_answers(
        self,
        stub: Callable[[Behavior], _StubServer],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # AC-5: the offline command refuses before it opens the store for write.
        opened: list[str] = []

        def _store(path: str) -> _StandInStore:
            opened.append(path)
            return _StandInStore(path)

        monkeypatch.setattr(mod, "AuditStore", _store)
        server = stub(_answers("backup", manifest={}))
        assert mod.main(["restore", "--backup-id", "job-1"]) == mod.EXIT_REFUSED
        err = capsys.readouterr().err
        assert "answers" in err and "Writer stopped" in err
        assert opened == []
        # The liveness check only connects; the offline command sends no request.
        assert server.requests == []

    def test_restore_refused_before_opening_a_store_that_does_not_exist(
        self,
        workdir: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # REQ-007: an empty recreation is prohibited, so a missing store is a refusal.
        monkeypatch.setenv(proto.SOCKET_ENV_VAR, str(workdir / "absent.sock"))
        monkeypatch.setenv(mod.CONFIG_ENV_VAR, str(workdir / "writer.toml"))
        absent_store = workdir / "absent.sqlite"
        (workdir / "writer.toml").write_text(f'store_path = "{absent_store}"\n')
        opened: list[str] = []

        def _store(path: str) -> _StandInStore:
            opened.append(path)
            return _StandInStore(path)

        monkeypatch.setattr(mod, "AuditStore", _store)
        assert mod.main(["restore", "--backup-id", "job-1"]) == mod.EXIT_REFUSED
        assert "recreates" in capsys.readouterr().err
        assert opened == []

    def test_restore_refused_before_opening_a_store_left_with_a_stale_sidecar(
        self,
        workdir: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # The sidecar refusal is the offline command's pre-open step: once it opens the append
        # connection the sidecar exists by the documented durability setting, so the check has to
        # run before the open (owner decision of 2026-12-08).
        monkeypatch.setenv(proto.SOCKET_ENV_VAR, str(workdir / "absent.sock"))
        store_path = workdir / "audit.sqlite"
        store_path.touch()
        store_path.with_name(store_path.name + "-wal").write_bytes(b"stale frames")
        monkeypatch.setenv(mod.CONFIG_ENV_VAR, str(workdir / "writer.toml"))
        (workdir / "writer.toml").write_text(f'store_path = "{store_path}"\n')
        opened: list[str] = []

        def _store(path: str) -> _StandInStore:
            opened.append(path)
            return _StandInStore(path)

        monkeypatch.setattr(mod, "AuditStore", _store)
        assert mod.main(["restore", "--backup-id", "job-1"]) == mod.EXIT_REFUSED
        err = capsys.readouterr().err
        assert "-wal" in err and "refuses before any filesystem change" in err
        assert opened == []

    def test_the_record_is_appended_through_a_connection_opened_after_activation(
        self,
        workdir: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setenv(proto.SOCKET_ENV_VAR, str(workdir / "absent.sock"))
        store_path = workdir / "audit.sqlite"
        store_path.touch()
        monkeypatch.setenv(mod.CONFIG_ENV_VAR, str(workdir / "writer.toml"))
        (workdir / "writer.toml").write_text(f'store_path = "{store_path}"\n')
        recorder = _StandInStore(str(store_path))
        order: list[str] = []

        def _store(path: str) -> _StandInStore:
            order.append("open")
            return recorder

        monkeypatch.setattr(mod, "AuditStore", _store)

        def _fake_run(
            config: Any, backup_id: str, append: Any, socket_path: str
        ) -> Any:
            # The record goes through the store the append callable opens, so the open has to come
            # after activation: a connection opened before the swap keeps writing to the file that
            # was moved aside (owner decision of 2026-12-08).
            order.append("activate")
            append({"event_type": "maintenance_op"})
            order.append("appended")
            return mod.maintenance_restore.RestoreResult(
                backup_id=backup_id,
                store_path=str(store_path),
                aside_path=f"{store_path}.pre-restore",
                rows_returned=12,
            )

        monkeypatch.setattr(mod.maintenance_restore, "run_restore", _fake_run)
        assert mod.main(["restore", "--backup-id", "job-1"]) == mod.EXIT_OK
        assert capsys.readouterr().out == (
            f"restore: backup_id=job-1 rows=12 activated={store_path} "
            f"replaced={store_path}.pre-restore\n"
        )
        assert order == ["activate", "open", "appended"]
        assert recorder.appended == [{"event_type": "maintenance_op"}]
        assert recorder.closed is True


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
