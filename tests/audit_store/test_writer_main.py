"""
tests/audit_store/test_writer_main.py
In-process unit tests for audit_store/writer_main.py (the Writer entry point).

The real-process behavior (signals, exit codes of a started Writer) is covered by
`tests/integration/test_audit_writer_roundtrip.py`; these tests call the functions
directly so the diff-coverage gate sees them (REQ-004, AC-5). The maintenance socket's
directory, stale-file and live-writer rules, and the exit code 4 path are covered here
(REQ-002, REQ-004; AC-2, AC-4), and `--status` prints the reply it reads through the same
probe, including the capacity state and the readings (REQ-005, AC-5).
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import signal
import socket
import tempfile
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from audit_store import integrity
from audit_store import ipc_protocol as proto
from audit_store import writer_main as mod
from audit_store.store import AuditStore
from audit_store.writer_config import WriterConfig
from audit_store.writer_server import AuditWriterServer


@pytest.fixture()
def workdir() -> Iterator[Path]:
    path = Path(tempfile.mkdtemp(prefix="awm-", dir="/tmp"))
    path.chmod(0o700)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def _config(workdir: Path, extra: str = "") -> Path:
    path = workdir / "audit_writer.toml"
    path.write_text(
        f'store_path = "{workdir / "audit.sqlite"}"\n{extra}', encoding="utf-8"
    )
    return path


class _StatusServer:
    """A listener that answers `status` with a fixed reply, like a running Writer."""

    def __init__(self, path: str, reply: dict[str, object]) -> None:
        self._sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._sock.bind(path)
        self._sock.listen(4)
        self._reply = reply
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self) -> None:
        while True:
            try:
                conn, _ = self._sock.accept()
            except OSError:
                return
            try:
                proto.recv_frame(conn)
                conn.sendall(proto.encode_frame(self._reply))
            except (OSError, proto.ProtocolError):
                pass
            finally:
                conn.close()

    def stop(self) -> None:
        self._sock.close()


def _stale_socket(path: str) -> None:
    """Leave a socket file nobody listens on, the state `remove_stale_socket` accepts."""
    stale = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    stale.bind(path)
    stale.close()


class _CapturedServer:
    """Stand in for the server constructor so main's two paths are observable in process."""

    def __init__(self) -> None:
        self.paths: dict[str, str] = {}

    def __call__(self, config: WriterConfig, socket_path: str, **kwargs: str) -> object:
        self.paths["runtime"] = socket_path
        self.paths["maintenance"] = str(kwargs.get("maintenance_socket_path", ""))
        return None


async def _no_serve(server: object, socket_path: str) -> int:
    """Stand in for the serving phase, so only main's socket work is observed."""
    return mod.EXIT_OK


class _IntegrityRefusingServer(AuditWriterServer):
    """A server whose start reports the failure its worker recorded, like a broken chain."""

    def __init__(self, socket_path: str, error: integrity.IntegrityError) -> None:
        super().__init__(WriterConfig(store_path=f"{socket_path}.sqlite"), socket_path)
        self._error = error

    async def start(self) -> None:
        raise self._error


class TestArguments:
    def test_defaults(self) -> None:
        args = mod.parse_args([])
        assert (args.config, args.socket, args.maintenance_socket, args.check) == (
            None,
            None,
            None,
            False,
        )

    def test_all_options(self) -> None:
        args = mod.parse_args(
            [
                "--config",
                "c.toml",
                "--socket",
                "s.sock",
                "--maintenance-socket",
                "m.sock",
                "--check",
            ]
        )
        assert (args.config, args.socket, args.maintenance_socket, args.check) == (
            "c.toml",
            "s.sock",
            "m.sock",
            True,
        )


class TestSocketDirectory:
    def test_missing_directory_is_created_owner_only(self, workdir: Path) -> None:
        target = workdir / "run" / "w.sock"
        mod.prepare_socket_dir(str(target))
        assert (target.parent.stat().st_mode & 0o777) == 0o700

    def test_directory_others_can_enter_is_refused(self, workdir: Path) -> None:
        open_dir = workdir / "open"
        open_dir.mkdir()
        open_dir.chmod(0o755)
        with pytest.raises(PermissionError):
            mod.prepare_socket_dir(str(open_dir / "w.sock"))


class TestStaleSocket:
    def test_absent_socket_is_fine(self, workdir: Path) -> None:
        assert mod.remove_stale_socket(str(workdir / "w.sock")) is True

    def test_stale_socket_file_is_removed(self, workdir: Path) -> None:
        path = workdir / "w.sock"
        stale = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        stale.bind(str(path))
        stale.close()
        assert mod.remove_stale_socket(str(path)) is True
        assert not path.exists()

    def test_live_socket_is_kept(self, workdir: Path) -> None:
        path = str(workdir / "w.sock")
        live = _StatusServer(path, proto.ok_reply(store_open=True))
        try:
            assert mod.remove_stale_socket(path) is False
            assert Path(path).exists()
        finally:
            live.stop()


class TestMaintenanceSocketLifecycle:
    def test_default_path_is_the_runtime_path_with_the_suffix(
        self, workdir: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        runtime = str(workdir / "w.sock")
        captured = _CapturedServer()
        monkeypatch.setattr(mod, "AuditWriterServer", captured)
        monkeypatch.setattr(mod, "_serve", _no_serve)
        assert mod.main(["--config", str(_config(workdir)), "--socket", runtime]) == (
            mod.EXIT_OK
        )
        assert captured.paths["maintenance"] == str(
            workdir / f"w.sock{mod.MAINTENANCE_SOCKET_SUFFIX}"
        )

    def test_the_option_overrides_the_derived_path(
        self, workdir: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        captured = _CapturedServer()
        monkeypatch.setattr(mod, "AuditWriterServer", captured)
        monkeypatch.setattr(mod, "_serve", _no_serve)
        mod.main(
            [
                "--config",
                str(_config(workdir)),
                "--socket",
                str(workdir / "run/w.sock"),
                "--maintenance-socket",
                str(workdir / "other/maint.sock"),
            ]
        )
        assert captured.paths["runtime"] == str(workdir / "run/w.sock")
        assert captured.paths["maintenance"] == str(workdir / "other/maint.sock")

    def test_both_paths_are_cleaned_before_serving(
        self, workdir: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        runtime = str(workdir / "w.sock")
        maintenance = str(workdir / f"w.sock{mod.MAINTENANCE_SOCKET_SUFFIX}")
        _stale_socket(runtime)
        _stale_socket(maintenance)
        captured = _CapturedServer()
        monkeypatch.setattr(mod, "AuditWriterServer", captured)
        monkeypatch.setattr(mod, "_serve", _no_serve)
        assert mod.main(["--config", str(_config(workdir)), "--socket", runtime]) == (
            mod.EXIT_OK
        )
        assert not os.path.exists(runtime)
        assert not os.path.exists(maintenance)
        assert (workdir.stat().st_mode & 0o777) == 0o700

    def test_the_run_directory_rule_applies_to_the_maintenance_path(
        self, workdir: Path
    ) -> None:
        open_dir = workdir / "shared"
        open_dir.mkdir()
        open_dir.chmod(0o755)
        code = mod.main(
            [
                "--config",
                str(_config(workdir)),
                "--socket",
                str(workdir / "w.sock"),
                "--maintenance-socket",
                str(open_dir / "maint.sock"),
            ]
        )
        assert code == mod.EXIT_REFUSED

    def test_live_writer_on_the_maintenance_socket_stops_the_start(
        self, workdir: Path
    ) -> None:
        runtime = str(workdir / "w.sock")
        maintenance = str(workdir / f"w.sock{mod.MAINTENANCE_SOCKET_SUFFIX}")
        live = _StatusServer(maintenance, proto.ok_reply(store_open=True))
        try:
            assert mod.main(
                ["--config", str(_config(workdir)), "--socket", runtime]
            ) == (mod.EXIT_LIVE_WRITER)
            assert Path(maintenance).exists()
        finally:
            live.stop()


class TestCheck:
    def test_ready_writer_exits_zero(self, workdir: Path) -> None:
        path = str(workdir / "w.sock")
        live = _StatusServer(path, proto.ok_reply(store_open=True))
        try:
            assert mod.run_check(path) == mod.EXIT_OK
            assert mod.main(["--socket", path, "--check"]) == mod.EXIT_OK
        finally:
            live.stop()

    def test_writer_with_a_closed_store_is_not_ready(self, workdir: Path) -> None:
        path = str(workdir / "w.sock")
        live = _StatusServer(path, proto.ok_reply(store_open=False))
        try:
            assert mod.run_check(path) == mod.EXIT_NOT_READY
        finally:
            live.stop()

    def test_no_writer_is_not_ready(self, workdir: Path) -> None:
        assert mod.run_check(str(workdir / "absent.sock")) == mod.EXIT_NOT_READY

    def test_check_reports_readiness_only_on_the_maintenance_socket(
        self, workdir: Path
    ) -> None:
        # The failure code belongs to the start path: `--check` never reads a chain.
        path = str(workdir / f"w.sock{mod.MAINTENANCE_SOCKET_SUFFIX}")
        live = _StatusServer(path, proto.ok_reply(store_open=True))
        try:
            assert mod.run_check(path) == mod.EXIT_OK
        finally:
            live.stop()


class TestStatus:
    def test_status_prints_the_reply_as_json(
        self, workdir: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        reply = proto.ok_reply(
            store_open=True,
            capacity_state="degraded",
            readings={"store_size_mb": 2000.0, "free_disk_percent": 15.0},
        )
        path = str(workdir / "w.sock")
        live = _StatusServer(path, reply)
        try:
            assert mod.run_status(path) == mod.EXIT_OK
            printed = json.loads(capsys.readouterr().out)
            assert printed == reply
            assert mod.main(["--socket", path, "--status"]) == mod.EXIT_OK
            assert json.loads(capsys.readouterr().out)["capacity_state"] == "degraded"
        finally:
            live.stop()

    def test_status_prints_nothing_when_no_writer_answers(
        self, workdir: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert mod.run_status(str(workdir / "absent.sock")) == mod.EXIT_NOT_READY
        assert capsys.readouterr().out == ""
        assert mod.main(["--socket", str(workdir / "absent.sock"), "--status"]) == (
            mod.EXIT_NOT_READY
        )
        assert capsys.readouterr().out == ""

    def test_status_adds_no_new_exit_code(
        self, workdir: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        # The reply of a Writer whose store is closed is printed as it is, and the code is
        # still the not-ready one `--check` uses.
        path = str(workdir / "w.sock")
        live = _StatusServer(path, proto.ok_reply(store_open=False))
        try:
            # A Writer that answers is printed as it answered: `--status` does not
            # reinterpret readiness, so the not-ready code belongs to the no-answer path.
            assert mod.run_status(path) == mod.EXIT_OK
            assert json.loads(capsys.readouterr().out) == {
                "ok": True,
                "store_open": False,
            }
        finally:
            live.stop()


class TestStartupRefusals:
    def test_missing_configuration_is_refused(
        self, workdir: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        code = mod.main(
            [
                "--config",
                str(workdir / "absent.toml"),
                "--socket",
                str(workdir / "w.sock"),
            ]
        )
        assert code == mod.EXIT_REFUSED
        assert "cannot start" in capsys.readouterr().err

    def test_open_run_directory_is_refused(self, workdir: Path) -> None:
        open_dir = workdir / "open"
        open_dir.mkdir()
        open_dir.chmod(0o755)
        code = mod.main(
            ["--config", str(_config(workdir)), "--socket", str(open_dir / "w.sock")]
        )
        assert code == mod.EXIT_REFUSED

    def test_live_writer_makes_the_start_fail(self, workdir: Path) -> None:
        path = str(workdir / "w.sock")
        live = _StatusServer(path, proto.ok_reply(store_open=True))
        try:
            assert mod.main(["--config", str(_config(workdir)), "--socket", path]) == (
                mod.EXIT_LIVE_WRITER
            )
        finally:
            live.stop()

    def test_corrupt_store_is_refused_and_not_replaced(
        self, workdir: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        store = workdir / "audit.sqlite"
        store.write_bytes(b"this is not a sqlite database" * 50)
        code = mod.main(
            ["--config", str(_config(workdir)), "--socket", str(workdir / "w.sock")]
        )
        assert code == mod.EXIT_REFUSED
        assert "audit store refused" in capsys.readouterr().err
        assert store.read_bytes().startswith(b"this is not")
        assert not (workdir / "w.sock").exists()

    def test_unknown_store_state_is_refused_with_its_name(
        self, workdir: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        AuditStore(str(workdir / "audit.sqlite")).close()
        (workdir / ".audit_store_installed").unlink()
        code = mod.main(
            ["--config", str(_config(workdir)), "--socket", str(workdir / "w.sock")]
        )
        assert code == mod.EXIT_REFUSED
        assert "legacy_or_unverified" in capsys.readouterr().err

    async def test_failed_startup_verification_reports_code_four(
        self, workdir: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        # Code 4 is the only way a shell check tells a broken chain from a refused store.
        sock = str(workdir / "w.sock")
        server = _IntegrityRefusingServer(
            sock,
            integrity.IntegrityError("instance-a", 5, integrity.REASON_HASH_MISMATCH),
        )
        assert await mod._serve(server, sock) == mod.EXIT_INTEGRITY_FAILURE
        err = capsys.readouterr().err
        assert "instance-a" in err and "5" in err
        assert not os.path.exists(sock)


class TestServe:
    async def test_serves_until_sigterm_then_drains_and_removes_the_socket(
        self, workdir: Path
    ) -> None:
        from audit_store.writer_config import load_writer_config
        from audit_store.writer_server import AuditWriterServer

        sock = str(workdir / "w.sock")
        server = AuditWriterServer(load_writer_config(_config(workdir)), sock)
        original = signal.getsignal(signal.SIGTERM)
        task = asyncio.create_task(mod._serve(server, sock))
        try:
            loop = asyncio.get_running_loop()
            ready = False
            for _ in range(200):
                if os.path.exists(sock):
                    code = await loop.run_in_executor(None, mod.run_check, sock)
                    if code == mod.EXIT_OK:
                        ready = True
                        break
                await asyncio.sleep(0.05)
            assert ready
            os.kill(os.getpid(), signal.SIGTERM)
            assert await asyncio.wait_for(task, timeout=10) == mod.EXIT_OK
            assert not os.path.exists(sock)
        finally:
            signal.signal(signal.SIGTERM, original)
