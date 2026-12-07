"""
tests/audit_store/test_writer_main.py
In-process unit tests for audit_store/writer_main.py (the Writer entry point).

The real-process behavior (signals, exit codes of a started Writer) is covered by
`tests/integration/test_audit_writer_roundtrip.py`; these tests call the functions
directly so the diff-coverage gate sees them (REQ-004, AC-5).
"""

from __future__ import annotations

import asyncio
import os
import shutil
import signal
import socket
import tempfile
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from audit_store import ipc_protocol as proto
from audit_store import writer_main as mod
from audit_store.store import AuditStore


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


class TestArguments:
    def test_defaults(self) -> None:
        args = mod.parse_args([])
        assert (args.config, args.socket, args.check) == (None, None, False)

    def test_all_options(self) -> None:
        args = mod.parse_args(["--config", "c.toml", "--socket", "s.sock", "--check"])
        assert (args.config, args.socket, args.check) == ("c.toml", "s.sock", True)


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
