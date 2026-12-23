"""tests/test_lifecycle.py
Unit tests for agent.lifecycle_router _ServerLifecycleRouter and _SubprocessLifecycleManager.
"""

from __future__ import annotations

import contextlib
import os

os.environ["PYTHONPATH"] = "."

import logging
import signal
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import httpx
import pytest
from agent import lifecycle_router
from agent.http_lifecycle import (
    TERMINATE_TIMEOUT_SEC,
    HttpServerLifecycleManager,
    HttpStartupError,
    StartupFailure,
)
from agent.http_lifecycle_errors import (
    EnsureSuppressedError,
    RestartBlockedError,
    RestartSuppressedError,
    TerminationOutcome,
)
from agent.http_lifecycle_process_record import ManagedProcessRecord
from agent.http_lifecycle_process_terminator import ProcessTerminator
from agent.http_lifecycle_stderr_log_manager import StderrLogManager
from agent.lifecycle import LifecycleState, assert_valid_transition
from agent.lifecycle_router import _ServerLifecycleRouter, _SubprocessLifecycleManager
from agent.services.models import ProcessInfoSnapshot
from shared.mcp_config import McpServerConfig, StartupMode, TransportType
from shared.tool_transport_invoker import ServerCooldownError

_TEST_HTTP_URL = "http://127.0.0.1:9999"


@pytest.fixture(autouse=True)
def _permissive_spawn_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    """Opt into the documented permissive mode for these spawn-behavior tests.

    Strict confinement is the production default (cliplc006 REQ-004), and these cases
    characterize the lifecycle router and subprocess manager through fixture commands
    (`uvicorn`, `sys.executable`) that live in the project virtualenv rather than in the
    trusted binary directory. Confinement itself is covered in
    tests/agent/test_http_lifecycle_command_validator.py.
    """
    monkeypatch.setenv("LLMAGENT_COMMAND_MODE", "permissive")


def _wire_http_client(MockClient, status_code: int = 200, body: dict | None = None):
    """Wire up AsyncClient mock to return a response with given status code.

    `body` is the parsed /health body the readiness rule reads (REQ-005). It defaults to an
    unproven body because most call sites here assert a failure path; the tests that assert
    the poll ends ready pass `{"ready": True}` explicitly.
    """
    mock_resp = MagicMock()
    mock_resp.status_code = status_code
    mock_resp.json = Mock(return_value={"ready": False} if body is None else body)
    client_instance = AsyncMock()
    client_instance.get = AsyncMock(return_value=mock_resp)
    MockClient.return_value.__aenter__ = AsyncMock(return_value=client_instance)
    MockClient.return_value.__aexit__ = AsyncMock(return_value=False)
    return client_instance, mock_resp


def _make_mock_proc(exit_code: int | None = None, pid: int = 999999) -> MagicMock:
    """Create a mock subprocess with configurable poll() return value.

    pid defaults to an unlikely real PID so that os.getpgid() raises OSError
    (no such process) unless explicitly overridden by the caller.
    """
    mock_proc = MagicMock()
    mock_proc.poll.return_value = exit_code
    mock_proc.pid = pid
    mock_proc.stderr = None
    return mock_proc


def _make_record(
    proc: MagicMock,
    pgid: int | None = None,
    state: LifecycleState = LifecycleState.RUNNING,
) -> ManagedProcessRecord:
    """Build a ManagedProcessRecord around a mock process (record-registry fixture)."""
    return ManagedProcessRecord(
        process=proc,  # type: ignore[arg-type] — MagicMock stands in for subprocess.Popen
        pid=proc.pid,
        pgid=pgid,
        state=state,
    )


def _http_cfg(url: str = _TEST_HTTP_URL) -> McpServerConfig:
    return McpServerConfig(
        transport=TransportType.HTTP, url=url, auth_token="test-token"
    )


def _http_subprocess_cfg(
    url: str = _TEST_HTTP_URL,
    timeout: int = 5,
) -> McpServerConfig:
    return McpServerConfig(
        transport=TransportType.HTTP,
        url=url,
        auth_token="test-token",
        startup_mode=StartupMode.SUBPROCESS,
        startup_timeout_sec=timeout,
        cmd=["uvicorn", "test:app"],
    )


def _make_test_cfg(
    cmd: list[str] | None = None,
    startup_timeout_sec: int = 5,
    url: str = _TEST_HTTP_URL,
) -> McpServerConfig:
    return McpServerConfig(
        transport=TransportType.HTTP,
        url=url,
        auth_token="test-token",
        startup_mode=StartupMode.SUBPROCESS,
        startup_timeout_sec=startup_timeout_sec,
        cmd=cmd if cmd is not None else ["true"],
    )


def _patch_open_to_tmp(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def patched_open_log(
        self: StderrLogManager,
        server_key: str,
        cfg: McpServerConfig | None = None,
    ) -> object:
        log_path = tmp_path / f"{server_key}.stderr.log"
        fh = log_path.open("ab")
        self._log_paths[server_key] = str(log_path)
        return fh

    monkeypatch.setattr(StderrLogManager, "open_log", patched_open_log)


class TestEnsureReady:
    @pytest.mark.asyncio
    async def test_http_server_noop(self) -> None:
        configs = {"web": _http_cfg()}
        mgr = _ServerLifecycleRouter(configs)
        # Must not raise and must not attempt subprocess startup
        await mgr.ensure_ready("web")

    @pytest.mark.asyncio
    async def test_unknown_server_key_noop(self) -> None:
        configs: dict[str, McpServerConfig] = {}
        mgr = _ServerLifecycleRouter(configs)
        await mgr.ensure_ready("nonexistent")


class TestEnsureReadySubprocess:
    @pytest.mark.asyncio
    async def test_subprocess_http_already_running_noop(self) -> None:
        """Verify that if a process is already running, ensure_ready does nothing."""
        proc = MagicMock()
        proc.poll.return_value = None  # still alive
        cfg = _http_subprocess_cfg()
        mgr = _ServerLifecycleRouter({"srv": cfg})
        mgr._subprocess_mgr._http_mgr._records["srv"] = _make_record(proc)

        with (
            patch(
                "agent.http_lifecycle.subprocess.Popen", return_value=_make_mock_proc()
            ),
            patch("os.getpgid", return_value=9999),
        ):
            mgr._subprocess_mgr._http_mgr.verify_running_async = AsyncMock(
                return_value=True
            )
            await mgr.ensure_ready("srv")
        await mgr.ensure_ready("srv")
        # verify no attempt to start a new process

    @pytest.mark.asyncio
    async def test_subprocess_http_dead_attempts_restart(self) -> None:
        from unittest.mock import AsyncMock as _AsyncMock

        cfg = _http_subprocess_cfg()
        mgr = _ServerLifecycleRouter({"srv": cfg})
        mock_mgr = _AsyncMock()
        mock_mgr.verify_running = MagicMock(return_value=False)
        mock_mgr._records = {}
        mock_mgr.iter_records = MagicMock(
            side_effect=lambda: iter(mock_mgr._records.items())
        )
        mgr._subprocess_mgr._http_mgr = mock_mgr
        await mgr.ensure_ready("srv")
        mock_mgr.start.assert_awaited_once()


class TestStartHttpSubprocess:
    @pytest.mark.asyncio
    async def test_starts_process_and_polls_health(self) -> None:
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL)
        mgr = _ServerLifecycleRouter({"s": cfg})

        mock_proc = _make_mock_proc()

        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            patch(
                "os.getpgid",
                return_value=9999,
            ),
            patch("os.killpg"),
        ):
            _wire_http_client(MockClient, status_code=200, body={"ready": True})
            await mgr.start_http_subprocess("s", cfg)

        assert mgr._subprocess_mgr._http_mgr._records["s"].process is mock_proc

    @pytest.mark.asyncio
    async def test_reuses_alive_proc(self) -> None:
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL)
        mgr = _ServerLifecycleRouter({"s": cfg})
        existing = MagicMock()
        existing.poll.return_value = None
        mgr._subprocess_mgr._http_mgr._records["s"] = _make_record(existing)

        with patch("agent.http_lifecycle.subprocess.Popen") as mock_popen:
            await mgr.start_http_subprocess("s", cfg)
        mock_popen.assert_not_called()

    @pytest.mark.asyncio
    async def test_raises_on_early_exit(self) -> None:
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL)
        mgr = _ServerLifecycleRouter({"s": cfg})

        mock_proc = _make_mock_proc(exit_code=1)

        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            patch(
                "os.getpgid",
                return_value=9999,
            ),
            patch("os.killpg"),
            pytest.raises(RuntimeError, match="exited early"),
        ):
            _wire_http_client(MockClient, status_code=503)
            await mgr.start_http_subprocess("s", cfg)

    @pytest.mark.asyncio
    async def test_raises_on_timeout(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # The mocked process never exits and os.killpg is mocked, so both the SIGTERM
        # wait and the post-SIGKILL confirmation window would run to full length.
        monkeypatch.setattr("agent.http_lifecycle.TERMINATE_TIMEOUT_SEC", 0.05)
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL, timeout=1)
        mgr = _ServerLifecycleRouter({"s": cfg})
        mgr._subprocess_mgr._http_mgr._process_terminator = ProcessTerminator(
            terminate_poll_interval_sec=0.01, kill_confirm_timeout_sec=0.05
        )

        mock_proc = _make_mock_proc()

        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            patch(
                "os.getpgid",
                return_value=9999,
            ),
            patch("os.killpg"),
            pytest.raises(RuntimeError, match="did not become healthy"),
        ):
            client_instance, mock_resp = _wire_http_client(MockClient)
            client_instance.get = AsyncMock(
                side_effect=httpx.ConnectError("connect refused")
            )
            await mgr.start_http_subprocess("s", cfg)

    @pytest.mark.asyncio
    async def test_zero_timeout_skips_health_polls(self) -> None:
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL, timeout=0)
        mgr = _ServerLifecycleRouter({"s": cfg})

        mock_proc = _make_mock_proc()

        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            patch(
                "os.getpgid",
                return_value=9999,
            ),
            patch("os.killpg"),
            patch.object(
                mgr._subprocess_mgr._http_mgr._process_terminator,
                "terminate_with_timeout",
            ),
        ):
            client_instance, _ = _wire_http_client(MockClient)
            await mgr.start_http_subprocess("s", cfg)

        client_instance.get.assert_not_called()

    @pytest.mark.asyncio
    async def test_health_poll_retries_before_success(self) -> None:
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL, timeout=5)
        mgr = _ServerLifecycleRouter({"s": cfg})

        mock_proc = _make_mock_proc()

        fail_resp = MagicMock()
        fail_resp.status_code = 503
        fail_resp.json = Mock(return_value={"ready": False})
        ok_resp = MagicMock()
        ok_resp.status_code = 200
        ok_resp.json = Mock(return_value={"ready": True})

        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch("agent.http_lifecycle.asyncio.sleep", new=AsyncMock()),
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            patch(
                "os.getpgid",
                return_value=9999,
            ),
            patch("os.killpg"),
        ):
            client_instance, _ = _wire_http_client(MockClient)
            client_instance.get = AsyncMock(side_effect=[fail_resp, ok_resp])
            await mgr.start_http_subprocess("s", cfg)

        assert client_instance.get.call_count == 2

    @pytest.mark.asyncio
    async def test_timeout_boundary_fires_after_controlled_time(self) -> None:
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL, timeout=1)
        mgr = _ServerLifecycleRouter({"s": cfg})

        mock_proc = _make_mock_proc()

        T = 1000.0
        # One request is issued while time remains, then the boundary is crossed before
        # the next poll: deadline, first check, remaining for the capped request, second
        # check past the deadline, and the router's failure timestamp.
        monotonic_values = [T, T + 0.1, T + 0.1, T + 1.1, T + 1.1]

        fail_resp = MagicMock()
        fail_resp.status_code = 503

        with (
            # A real thread hop would let the event loop read the patched clock.
            patch(
                "agent.http_lifecycle_subprocess_launcher.asyncio.to_thread",
                new=AsyncMock(),
            ),
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch("agent.http_lifecycle.asyncio.sleep", new=AsyncMock()),
            patch("agent.http_lifecycle.time.monotonic", side_effect=monotonic_values),
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            patch(
                "os.getpgid",
                return_value=9999,
            ),
            patch("os.killpg"),
            patch.object(
                mgr._subprocess_mgr._http_mgr._process_terminator,
                "terminate_with_timeout",
            ),
            pytest.raises(RuntimeError, match="did not become healthy"),
        ):
            client_instance, _ = _wire_http_client(MockClient)
            client_instance.get = AsyncMock(return_value=fail_resp)
            await mgr.start_http_subprocess("s", cfg)

        assert client_instance.get.call_count == 1

    @pytest.mark.asyncio
    async def test_merges_env_vars(self) -> None:
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL)
        # Override env to exercise the env-merge branch
        cfg.env = {"MY_VAR": "val"}
        mgr = _ServerLifecycleRouter({"s": cfg})

        mock_proc = _make_mock_proc()

        with (
            patch(
                "agent.http_lifecycle.subprocess.Popen", return_value=mock_proc
            ) as mock_popen,
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            patch(
                "os.getpgid",
                return_value=9999,
            ),
            patch("os.killpg"),
        ):
            client_instance, mock_resp = _wire_http_client(
                MockClient, status_code=200, body={"ready": True}
            )
            client_instance.get = AsyncMock(return_value=mock_resp)
            await mgr.start_http_subprocess("s", cfg)

        # Verify Popen received an env dict (not None)
        call_kwargs = mock_popen.call_args.kwargs
        assert call_kwargs["env"] is not None
        assert call_kwargs["env"].get("MY_VAR") == "val"

    @pytest.mark.asyncio
    async def test_starts_rejects_symlink_to_unauthorized_target(self) -> None:
        """Verify that symlinked commands are correctly identified and blocked if they point to unauthorized targets."""
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL)
        mgr = _ServerLifecycleRouter({"s": cfg})

        with (
            patch(
                "agent.http_lifecycle.subprocess.Popen", return_value=_make_mock_proc()
            ),
            patch(
                "os.path.realpath",
                return_value="/usr/bin/malicious",
            ),
            patch("os.path.isfile", return_value=True),
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            patch("os.getpgid", return_value=9999),
            patch("os.killpg"),
        ):
            _wire_http_client(MockClient, status_code=200)
            with pytest.raises(
                HttpStartupError, match="is not in the allowed commands list"
            ):
                await mgr.start_http_subprocess("s", cfg)

    @pytest.mark.asyncio
    async def test_starts_rejects_empty_command(self) -> None:
        """Verify that empty cmd results in a HttpStartupError."""
        cfg = MagicMock(spec=McpServerConfig)
        cfg.cmd = []
        cfg.startup_mode = StartupMode.SUBPROCESS
        cfg.env = {}
        cfg.url = ""
        cfg.auth_token = ""
        mgr = _ServerLifecycleRouter({"s": cfg})

        with pytest.raises(HttpStartupError, match="Empty command configuration"):
            await mgr.start_http_subprocess("s", cfg)

    @pytest.mark.asyncio
    async def test_starts_rejects_non_existent_command(self) -> None:
        """Verify that non-existent commands result in a HttpStartupError."""
        cfg = _make_test_cfg(cmd=["nonexistent_cmd"])
        mgr = _ServerLifecycleRouter({"s": cfg})

        with (
            patch(
                "agent.http_lifecycle_command_validator.shutil.which",
                return_value="/usr/bin/nonexistent_cmd",
            ),
            patch("os.path.isfile", return_value=False),
        ):
            with pytest.raises(HttpStartupError, match="not a regular file"):
                await mgr.start_http_subprocess("s", cfg)

    @pytest.mark.asyncio
    async def test_getpgid_failure_releases_stderr_and_retains_record(self) -> None:
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL)
        mgr = _ServerLifecycleRouter({"s": cfg})

        mock_proc = _make_mock_proc()
        # After terminate() is called, poll() should return exit code 1. The mock's
        # pid is not an int, so ProcessTerminator resolves no pgid and takes its
        # no-pgid fallback path instead of a killpg wait.
        mock_proc.poll.side_effect = lambda: 1 if mock_proc.terminate.called else None

        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch(
                "os.getpgid",
                side_effect=OSError("no such process"),
            ),
            patch("os.killpg", side_effect=OSError("no such process")),
        ):
            with pytest.raises(OSError, match="no such process"):
                await mgr.start_http_subprocess("s", cfg)

        # No pgid to probe: the no-pgid fallback cannot observe the exit, so the
        # record stays retained with its outcome while stderr is always released
        # (REQ-002).
        record = mgr._subprocess_mgr._http_mgr._records["s"]
        assert record.last_outcome is TerminationOutcome.EXIT_UNCONFIRMED
        assert "s" not in mgr._subprocess_mgr._http_mgr._stderr_files
        assert (
            mgr._subprocess_mgr._http_mgr._stderr_log_manager.get_log_path("s") is None
        )
        mock_proc.terminate.assert_called_once()

    async def test_getpgid_failure_undeliverable_signal_retains_record(self) -> None:
        """No pgid and terminate() itself fails: SIGNAL_NOT_DELIVERED, record retained."""
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL)
        mgr = _ServerLifecycleRouter({"s": cfg})

        mock_proc = _make_mock_proc()
        # poll() always returns None — process never exits; terminate() fails outright.
        mock_proc.poll.return_value = None
        mock_proc.terminate.side_effect = OSError("cannot terminate")

        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch(
                "os.getpgid",
                side_effect=OSError("no such process"),
            ),
            patch("os.killpg", side_effect=OSError("no such process")),
        ):
            with pytest.raises(OSError, match="no such process"):
                await mgr.start_http_subprocess("s", cfg)

        record = mgr._subprocess_mgr._http_mgr._records["s"]
        assert record.last_outcome is TerminationOutcome.SIGNAL_NOT_DELIVERED
        assert "s" not in mgr._subprocess_mgr._http_mgr._stderr_files
        assert (
            mgr._subprocess_mgr._http_mgr._stderr_log_manager.get_log_path("s") is None
        )
        mock_proc.terminate.assert_called_once()

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "case", ["unconfirmed", "undeliverable", "terminator_raises"]
    )
    async def test_getpgid_failure_flags_the_retained_record(self, case: str) -> None:
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL)
        mgr = _ServerLifecycleRouter({"s": cfg})
        http_mgr = mgr._subprocess_mgr._http_mgr
        mock_proc = _make_mock_proc()
        mock_proc.poll.return_value = None
        expected: type[Exception] = OSError
        if case == "undeliverable":
            mock_proc.terminate.side_effect = OSError("cannot terminate")
        if case == "terminator_raises":
            expected = RuntimeError
            terminate = patch.object(
                http_mgr._process_terminator,
                "terminate_with_timeout",
                AsyncMock(side_effect=RuntimeError("boom")),
            )
        else:
            terminate = contextlib.nullcontext()

        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch("os.getpgid", side_effect=OSError("no such process")),
            patch("os.killpg", side_effect=OSError("no such process")),
            terminate,
            pytest.raises(expected),
        ):
            await mgr.start_http_subprocess("s", cfg)

        assert http_mgr._records["s"].failed_start is True

    @pytest.mark.asyncio
    async def test_start_after_getpgid_failure_launches_only_after_a_confirmed_exit(
        self,
    ) -> None:
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL)
        mgr = _ServerLifecycleRouter({"s": cfg})
        http_mgr = mgr._subprocess_mgr._http_mgr
        first = _make_mock_proc()
        first.poll.return_value = None
        second = _make_mock_proc(pid=4321)
        popen = MagicMock(side_effect=[first, second])

        with (
            patch("agent.http_lifecycle.subprocess.Popen", popen),
            patch("os.getpgid", side_effect=OSError("no such process")),
            patch("os.killpg", side_effect=OSError("no such process")),
            pytest.raises(OSError, match="no such process"),
        ):
            await mgr.start_http_subprocess("s", cfg)
        assert popen.call_count == 1

        terminate = AsyncMock(return_value=TerminationOutcome.EXITED)
        with (
            patch("agent.http_lifecycle.subprocess.Popen", popen),
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            patch("os.getpgid", return_value=9999),
            patch("os.killpg"),
            patch.object(
                http_mgr._process_terminator, "terminate_with_timeout", terminate
            ),
        ):
            _wire_http_client(MockClient, status_code=200, body={"ready": True})
            await http_mgr.start("s", cfg)

        terminate.assert_awaited_once()
        assert popen.call_count == 2
        assert http_mgr._records["s"].process is second

    @pytest.mark.asyncio
    async def test_start_after_getpgid_failure_raises_when_exit_stays_unconfirmed(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL)
        mgr = _ServerLifecycleRouter({"s": cfg})
        http_mgr = mgr._subprocess_mgr._http_mgr
        first = _make_mock_proc(pid=4321)
        first.poll.return_value = None
        popen = MagicMock(return_value=first)

        with (
            patch("agent.http_lifecycle.subprocess.Popen", popen),
            patch("os.getpgid", side_effect=OSError("no such process")),
            patch("os.killpg", side_effect=OSError("no such process")),
            pytest.raises(OSError, match="no such process"),
        ):
            await mgr.start_http_subprocess("s", cfg)

        terminate = AsyncMock(return_value=TerminationOutcome.EXIT_UNCONFIRMED)
        with (
            patch("agent.http_lifecycle.subprocess.Popen", popen),
            patch.object(
                http_mgr._process_terminator, "terminate_with_timeout", terminate
            ),
            caplog.at_level(logging.ERROR),
            pytest.raises(HttpStartupError),
        ):
            await http_mgr.start("s", cfg)

        assert popen.call_count == 1
        assert "kill -TERM 4321" in caplog.text
        assert "kill -TERM -None" not in caplog.text

    @pytest.mark.asyncio
    async def test_getpgid_failure_with_confirmed_exit_leaves_no_record(self) -> None:
        cfg = _http_subprocess_cfg(url=_TEST_HTTP_URL)
        mgr = _ServerLifecycleRouter({"s": cfg})
        http_mgr = mgr._subprocess_mgr._http_mgr
        mock_proc = _make_mock_proc()
        mock_proc.poll.return_value = None
        terminate = AsyncMock(return_value=TerminationOutcome.EXITED)

        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch("os.getpgid", side_effect=OSError("no such process")),
            patch.object(
                http_mgr._process_terminator, "terminate_with_timeout", terminate
            ),
            pytest.raises(OSError, match="no such process"),
        ):
            await mgr.start_http_subprocess("s", cfg)

        assert "s" not in http_mgr._records


class TestRestart:
    @pytest.mark.asyncio
    async def test_restart_non_subprocess_mode_warns(self) -> None:
        cfg = _http_cfg()  # no startup_mode="subprocess"
        mgr = _ServerLifecycleRouter({"srv": cfg})
        # Must log warning and return without raising
        await mgr.restart("srv")


class TestHttpManagerRestart:
    """HttpServerLifecycleManager.restart() keeps the process record intact until
    the termination attempt completes: the record (with its recorded pgid) is
    released only after a confirmed exit, and an unconfirmed exit blocks the
    restart instead of starting a second live process (REQ-005)."""

    @pytest.mark.asyncio
    async def test_restart_record_still_present_during_terminate(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:

        _patch_open_to_tmp(monkeypatch, tmp_path)
        monkeypatch.setattr(os, "getpgid", lambda pid: 9999)
        monkeypatch.setattr(os, "killpg", MagicMock())

        mgr = HttpServerLifecycleManager()
        proc = _make_running_proc(pid=42)
        mgr._records["srv"] = _make_record(
            proc, pgid=7777
        )  # pgid differs from proc.pid

        seen_pgid: dict[str, int] = {}
        seen_timeout: dict[str, float] = {}

        async def fake_terminate(
            p: object, key: str, timeout: float
        ) -> TerminationOutcome:
            seen_pgid[key] = mgr._records[key].pgid or -1
            seen_timeout[key] = timeout
            return TerminationOutcome.EXITED

        monkeypatch.setattr(
            mgr._process_terminator, "terminate_with_timeout", fake_terminate
        )

        cfg = _make_test_cfg(
            cmd=["python", "-c", "import time; time.sleep(60)"],
            startup_timeout_sec=1,
        )
        monkeypatch.setattr(mgr, "start", AsyncMock())

        await mgr.restart("srv", cfg)

        assert seen_pgid["srv"] == 7777
        assert seen_timeout["srv"] == TERMINATE_TIMEOUT_SEC  # stated, not defaulted
        assert "srv" not in mgr._records  # released only after terminate completes

    @pytest.mark.asyncio
    async def test_restart_unconfirmed_exit_blocks_restart(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog
    ) -> None:
        """REQ-005, AC-2: an unconfirmed exit retains the record and blocks the restart."""
        _patch_open_to_tmp(monkeypatch, tmp_path)
        mgr = HttpServerLifecycleManager()
        mgr._records["srv"] = _make_record(_make_running_proc(pid=42))
        monkeypatch.setattr(
            mgr._process_terminator,
            "terminate_with_timeout",
            AsyncMock(return_value=TerminationOutcome.EXIT_UNCONFIRMED),
        )
        start = AsyncMock()
        monkeypatch.setattr(mgr, "start", start)

        with pytest.raises(RestartBlockedError):
            await mgr.restart("srv", _make_test_cfg(cmd=["python", "-c", "pass"]))

        assert "not confirmed stopped before restart" in caplog.text
        assert "pid=42" in caplog.text
        start.assert_not_awaited()
        record = mgr._records["srv"]
        assert record.state is LifecycleState.EXIT_UNCONFIRMED
        assert record.last_outcome is TerminationOutcome.EXIT_UNCONFIRMED


class TestRestartBlockedStateMapping:
    @pytest.mark.parametrize(
        ("outcome", "state"),
        [
            (
                TerminationOutcome.SIGNAL_NOT_DELIVERED,
                LifecycleState.SIGNAL_NOT_DELIVERED,
            ),
            (TerminationOutcome.EXIT_UNCONFIRMED, LifecycleState.EXIT_UNCONFIRMED),
            (None, LifecycleState.EXIT_UNCONFIRMED),
        ],
    )
    async def test_router_state_follows_the_error_outcome(
        self, outcome: TerminationOutcome | None, state: LifecycleState
    ) -> None:
        router = _ServerLifecycleRouter({})
        op = AsyncMock(side_effect=RestartBlockedError("blocked", outcome))

        with pytest.raises(RestartBlockedError):
            await router._run_lifecycle_transition("srv", op)

        assert router._states["srv"] is state


class TestShutdownAll:
    @pytest.mark.asyncio
    async def test_shutdown_terminates_managed_process(self) -> None:
        proc = MagicMock()
        proc.poll.return_value = None  # running
        configs: dict[str, McpServerConfig] = {}
        mgr = _ServerLifecycleRouter(configs)
        mgr._subprocess_mgr._http_mgr._records["srv"] = _make_record(proc)
        await mgr.shutdown_all()
        proc.terminate.assert_called_once()
        proc.wait.assert_not_called()

    @pytest.mark.asyncio
    async def test_shutdown_skips_already_dead_http_proc(self) -> None:
        proc = MagicMock()
        proc.poll.return_value = 1  # already dead
        configs: dict[str, McpServerConfig] = {}
        mgr = _ServerLifecycleRouter(configs)
        mgr._subprocess_mgr._http_mgr._records["srv"] = _make_record(proc)
        await mgr.shutdown_all()
        proc.terminate.assert_not_called()

    @pytest.mark.asyncio
    async def test_shutdown_tolerates_stop_errors(self) -> None:
        t1 = MagicMock()
        t1.is_alive.return_value = True
        t1.stop = AsyncMock(side_effect=OSError("crash"))
        configs: dict[str, McpServerConfig] = {}
        mgr = _ServerLifecycleRouter(configs)
        # Must not propagate the exception
        await mgr.shutdown_all()

    @pytest.mark.asyncio
    async def test_shutdown_tolerates_http_terminate_errors(self) -> None:
        proc = MagicMock()
        proc.poll.return_value = None
        proc.terminate.side_effect = OSError("cannot terminate")
        configs: dict[str, McpServerConfig] = {}
        mgr = _ServerLifecycleRouter(configs)
        mgr._subprocess_mgr._http_mgr._records["srv"] = _make_record(proc)
        # Must not propagate the exception
        await mgr.shutdown_all()


# ---------------------------------------------------------------------------
# Integration tests — real subprocess via echo_server.py
# ---------------------------------------------------------------------------

_ECHO_SERVER = (
    Path(__file__).parent.parent.parent / "scripts" / "mcp" / "echo_server.py"
)


def _echo_cmd() -> list[str]:
    return [sys.executable, str(_ECHO_SERVER)]


def _ondemand_echo_cfg(working_dir: str = "") -> McpServerConfig:
    return McpServerConfig(
        transport=TransportType.STDIO,
        url="",
        auth_token="",
        startup_mode=StartupMode.ONDEMAND,
    )


# ── LifecycleState / HttpStartupError / TransportHandle ──────────────────────


class TestLifecycleState:
    def test_lifecycle_state_values(self) -> None:
        assert LifecycleState.RUNNING.value == "running"
        assert LifecycleState.STOPPED.value == "stopped"
        assert LifecycleState.FAILED.value == "failed"
        assert LifecycleState.UNKNOWN.value == "unknown"

    def test_shutdown_outcome_state_values(self) -> None:
        assert LifecycleState.STOPPING.value == "stopping"
        assert LifecycleState.EXIT_UNCONFIRMED.value == "exit_unconfirmed"
        assert LifecycleState.SIGNAL_NOT_DELIVERED.value == "signal_not_delivered"

    def test_get_transport_state_unknown_server(self) -> None:
        mgr = _ServerLifecycleRouter({})
        assert mgr.get_transport_state("nonexistent") == LifecycleState.UNKNOWN

    def test_get_transport_state_http_server_returns_unknown(self) -> None:
        cfg = McpServerConfig(
            transport=TransportType.HTTP, url=_TEST_HTTP_URL, auth_token="svc"
        )
        mgr = _ServerLifecycleRouter({"svc": cfg})
        assert mgr.get_transport_state("svc") == LifecycleState.UNKNOWN


class TestAssertValidTransition:
    def test_invalid_transition_from_failed_shows_targets(self) -> None:
        with pytest.raises(ValueError) as exc_info:
            assert_valid_transition(LifecycleState.FAILED, LifecycleState.RUNNING)
        msg = str(exc_info.value)
        assert "Invalid lifecycle transition" in msg
        assert "Valid targets from" in msg
        assert "STARTING" in msg
        assert "STOPPED" in msg

    def test_invalid_transition_from_stopped_shows_targets(self) -> None:
        with pytest.raises(ValueError) as exc_info:
            assert_valid_transition(LifecycleState.STOPPED, LifecycleState.RUNNING)
        msg = str(exc_info.value)
        assert "Invalid lifecycle transition" in msg
        assert "Valid targets from" in msg
        assert "STARTING" in msg
        assert "FAILED" in msg
        assert "STOPPED" in msg

    def test_valid_transition_does_not_raise(self) -> None:
        assert_valid_transition(LifecycleState.FAILED, LifecycleState.STARTING)
        assert_valid_transition(LifecycleState.STOPPED, LifecycleState.FAILED)
        assert_valid_transition(LifecycleState.RUNNING, LifecycleState.STOPPED)

    def test_shutdown_outcome_transitions_are_valid(self) -> None:
        assert_valid_transition(LifecycleState.RUNNING, LifecycleState.STOPPING)
        assert_valid_transition(LifecycleState.STOPPING, LifecycleState.STOPPED)
        assert_valid_transition(
            LifecycleState.STOPPING, LifecycleState.EXIT_UNCONFIRMED
        )
        assert_valid_transition(
            LifecycleState.STOPPING, LifecycleState.SIGNAL_NOT_DELIVERED
        )
        assert_valid_transition(
            LifecycleState.EXIT_UNCONFIRMED, LifecycleState.STARTING
        )
        assert_valid_transition(LifecycleState.EXIT_UNCONFIRMED, LifecycleState.STOPPED)
        assert_valid_transition(
            LifecycleState.SIGNAL_NOT_DELIVERED, LifecycleState.STARTING
        )
        assert_valid_transition(
            LifecycleState.SIGNAL_NOT_DELIVERED, LifecycleState.STOPPED
        )

    def test_shutdown_outcome_invalid_transitions_raise(self) -> None:
        invalid_pairs = [
            (LifecycleState.STOPPED, LifecycleState.STOPPING),
            (LifecycleState.STARTING, LifecycleState.STOPPING),
            (LifecycleState.STOPPING, LifecycleState.RUNNING),
            (LifecycleState.STOPPING, LifecycleState.STARTING),
            (LifecycleState.STOPPING, LifecycleState.FAILED),
            (LifecycleState.EXIT_UNCONFIRMED, LifecycleState.RUNNING),
            (LifecycleState.EXIT_UNCONFIRMED, LifecycleState.STOPPING),
            (LifecycleState.SIGNAL_NOT_DELIVERED, LifecycleState.RUNNING),
            (LifecycleState.SIGNAL_NOT_DELIVERED, LifecycleState.STOPPING),
        ]
        for from_state, to_state in invalid_pairs:
            with pytest.raises(ValueError):
                assert_valid_transition(from_state, to_state)

    def test_transition_from_unknown_never_raises(self) -> None:
        for target in LifecycleState:
            if target != LifecycleState.UNKNOWN:
                assert_valid_transition(LifecycleState.UNKNOWN, target)

    def test_transition_from_unregistered_state_shows_none(self) -> None:
        mock_state = object()
        with pytest.raises(ValueError) as exc_info:
            assert_valid_transition(mock_state, LifecycleState.RUNNING)  # type: ignore[arg-type] — mock_state intentionally invalid to exercise error path
        msg = str(exc_info.value)
        assert "(none)" in msg


class TestHttpStartupError:
    def test_is_runtime_error_subclass(self) -> None:
        failure = StartupFailure(server_key="svc", reason="timeout", stderr_full="")
        err = HttpStartupError(failure)
        assert isinstance(err, RuntimeError)
        assert err.failure is failure

    def test_str_includes_server_key_and_reason(self) -> None:
        failure = StartupFailure(
            server_key="svc", reason="exited early", stderr_full=""
        )
        err = HttpStartupError(failure)
        assert str(err) == "svc: general: exited early"

    def test_str_includes_truncated_stderr_tail(self) -> None:
        failure = StartupFailure(
            server_key="svc",
            reason="crashed",
            stderr_full="a" * 1000,
        )
        err = HttpStartupError(failure)
        s = str(err)
        assert "svc: general: crashed" in s
        assert "(stderr_tail:" in s
        # Extract the part inside (stderr_tail: ...)
        tail_part = s.split("(stderr_tail:")[1].rstrip(")")
        # The masked content should be at most 512 chars (the original truncation limit)
        masked_content = tail_part.replace(" ", "", 1)  # remove leading space
        assert len(masked_content) <= 512

    def test_str_no_stderr_tail_when_empty(self) -> None:
        failure = StartupFailure(server_key="svc", reason="ok", stderr_full="")
        err = HttpStartupError(failure)
        assert str(err) == "svc: general: ok"
        assert "stderr_tail" not in str(err)

    def test_caught_by_runtime_error(self) -> None:
        failure = StartupFailure(server_key="svc", reason="x", stderr_full="")
        with pytest.raises(HttpStartupError) as exc_info:
            raise HttpStartupError(failure)
        assert exc_info.value.failure is failure


class TestHttpLifecycleStderrLog:
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_start_large_stderr_does_not_block(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _patch_open_to_tmp(monkeypatch, tmp_path)
        stderr_path = tmp_path / "test_server.stderr.log"
        stderr_path.write_text("x" * 200_000)
        mgr = HttpServerLifecycleManager()
        cfg = _make_test_cfg(
            cmd=[
                sys.executable,
                "-c",
                "import sys; sys.stderr.write('x' * 200_000); sys.exit(1)",
            ],
            startup_timeout_sec=5,
        )
        mock_proc = _make_mock_proc(exit_code=1)
        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            patch(
                "os.getpgid",
                return_value=9999,
            ),
            patch("os.killpg"),
            pytest.raises(HttpStartupError) as exc_info,
        ):
            client_instance, _ = _wire_http_client(MockClient)
            await mgr.start("test_server", cfg)
        assert len(exc_info.value.failure.stderr_full) <= 64 * 1024 + 10

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_start_early_exit_stderr_from_log(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _patch_open_to_tmp(monkeypatch, tmp_path)
        stderr_path = tmp_path / "test_server.stderr.log"
        stderr_path.write_text("BOOT_FAIL")
        mgr = HttpServerLifecycleManager()
        cfg = _make_test_cfg(
            cmd=[
                sys.executable,
                "-c",
                "import sys; sys.stderr.write('BOOT_FAIL'); sys.exit(1)",
            ],
            startup_timeout_sec=5,
        )
        mock_proc = _make_mock_proc(exit_code=1)
        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            patch(
                "os.getpgid",
                return_value=9999,
            ),
            patch("os.killpg"),
            pytest.raises(HttpStartupError) as exc_info,
        ):
            client_instance, _ = _wire_http_client(MockClient)
            await mgr.start("test_server", cfg)
        assert "BOOT_FAIL" in exc_info.value.failure.stderr_full

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_start_timeout_stderr_from_log(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:

        _patch_open_to_tmp(monkeypatch, tmp_path)
        stderr_path = tmp_path / "test_server.stderr.log"
        stderr_path.write_text("NEVER_READY")
        mgr = HttpServerLifecycleManager()
        cfg = _make_test_cfg(
            cmd=[
                sys.executable,
                "-c",
                "import sys, time; sys.stderr.write('NEVER_READY'); sys.stderr.flush(); time.sleep(60)",
            ],
            startup_timeout_sec=1,
        )
        mock_proc = _make_mock_proc(exit_code=None)  # stays alive
        monkeypatch.setattr(os, "killpg", MagicMock())
        monkeypatch.setattr(os, "getpgid", lambda pid: 9999)
        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            pytest.raises(HttpStartupError) as exc_info,
        ):
            client_instance = AsyncMock()
            client_instance.get = AsyncMock(
                side_effect=httpx.ConnectError("connect refused")
            )
            MockClient.return_value.__aenter__ = AsyncMock(return_value=client_instance)
            MockClient.return_value.__aexit__ = AsyncMock(return_value=False)
            await mgr.start("test_server", cfg)
        assert "NEVER_READY" in exc_info.value.failure.stderr_full

    @pytest.mark.asyncio
    async def test_restart_closes_old_stderr_handle(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _patch_open_to_tmp(monkeypatch, tmp_path)
        mgr = HttpServerLifecycleManager()
        mock_proc = _make_mock_proc(exit_code=None)
        mgr._records["srv"] = _make_record(mock_proc)
        fh = (tmp_path / "srv.stderr.log").open("ab")
        mgr._stderr_files["srv"] = fh
        mgr._stderr_log_manager._log_paths["srv"] = str(tmp_path / "srv.stderr.log")

        async def fake_start(server_key: str, cfg: McpServerConfig) -> None:
            pass

        monkeypatch.setattr(mgr, "start", fake_start)
        monkeypatch.setattr(
            mgr._process_terminator,
            "terminate_with_timeout",
            AsyncMock(return_value=TerminationOutcome.EXITED),
        )
        await mgr.restart("srv", _make_test_cfg())
        assert fh.closed
        assert "srv" not in mgr._stderr_files
        assert "srv" not in mgr._records

    def test_snapshot_field_holds_the_documented_logical_identifier(self) -> None:
        """ProcessInfoSnapshot.stderr_log contract: identifier, never the tracked path."""
        mgr = HttpServerLifecycleManager()
        root = os.path.join(tempfile.gettempdir(), "mcp_server_logs")
        path = os.path.join(root, "srv", "srv.stderr.log")
        mgr._stderr_log_manager._log_paths["srv"] = path
        mgr._records["srv"] = _make_record(_make_mock_proc(exit_code=None))

        snap = mgr.get_process_info("srv")

        assert snap is not None
        assert snap.stderr_log == "srv/srv.stderr.log"
        # The manager still owns the real path for the writer and the tail reader.
        assert mgr._stderr_log_manager.get_log_path("srv") == path


# ── H-7: shutdown_all() cleanup ──────────────────────────────────────────────


class TestShutdownAllCleanup:
    """shutdown_all() releases process records only when their exit is confirmed."""

    @pytest.mark.asyncio
    async def test_shutdown_all_releases_confirmed_records(self) -> None:
        mgr = HttpServerLifecycleManager()
        mgr._records["srv1"] = _make_record(_make_mock_proc(exit_code=None))
        mgr._records["srv2"] = _make_record(_make_mock_proc(exit_code=None))
        mgr._process_terminator.terminate_with_timeout = AsyncMock(
            return_value=TerminationOutcome.EXITED
        )

        await mgr.shutdown_all()

        assert len(mgr._records) == 0
        assert len(mgr._stderr_files) == 0

    @pytest.mark.asyncio
    async def test_shutdown_all_removes_exited_proc_without_terminate(self) -> None:
        mgr = HttpServerLifecycleManager()
        mgr._records["exited"] = _make_record(_make_mock_proc(exit_code=0))
        mgr._process_terminator.terminate_with_timeout = AsyncMock()

        await mgr.shutdown_all()

        assert len(mgr._records) == 0
        mgr._process_terminator.terminate_with_timeout.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_shutdown_all_continues_after_terminate_error(self) -> None:
        mgr = HttpServerLifecycleManager()
        mgr._records["srv1"] = _make_record(_make_mock_proc(exit_code=None))
        mgr._records["srv2"] = _make_record(_make_mock_proc(exit_code=None))

        call_count = 0

        async def flaky_terminate(
            proc: MagicMock, key: str, timeout: float, *, budget: object = None
        ) -> TerminationOutcome:
            nonlocal call_count
            call_count += 1
            if key == "srv1":
                raise OSError("terminate failed")
            return TerminationOutcome.EXITED

        with patch.object(
            mgr._process_terminator,
            "terminate_with_timeout",
            side_effect=flaky_terminate,
        ):
            unconfirmed = await mgr.shutdown_all()

        # srv1's exit was never proved: its record stays retained (REQ-002, REQ-003).
        assert "srv1" in mgr._records
        assert mgr._records["srv1"].last_outcome is TerminationOutcome.EXIT_UNCONFIRMED
        assert "srv2" not in mgr._records
        assert call_count == 2
        assert unconfirmed == [("srv1", TerminationOutcome.EXIT_UNCONFIRMED)]

    @pytest.mark.asyncio
    async def test_shutdown_all_forwards_the_budget_it_is_given(self) -> None:
        """The facade hands the budget it is given down to the termination call."""
        from agent.shutdown_budget import ShutdownBudget

        mgr = HttpServerLifecycleManager()
        mgr._records["srv"] = _make_record(_make_mock_proc(exit_code=None))
        budget = ShutdownBudget(total_seconds=15.0)
        budget.arm()
        term = AsyncMock(return_value=TerminationOutcome.EXITED)
        mgr._process_terminator.terminate_with_timeout = term

        unconfirmed = await mgr.shutdown_all(budget=budget)

        call = term.await_args
        assert call is not None
        assert call.kwargs["budget"] is budget
        assert call.kwargs["timeout"] <= 15.0
        assert unconfirmed == []

    @pytest.mark.asyncio
    async def test_shutdown_all_twice_is_safe(self) -> None:
        mgr = HttpServerLifecycleManager()
        mgr._records["srv"] = _make_record(_make_mock_proc(exit_code=None))
        mgr._process_terminator.terminate_with_timeout = AsyncMock(
            return_value=TerminationOutcome.EXITED
        )

        await mgr.shutdown_all()
        await mgr.shutdown_all()

        assert len(mgr._records) == 0

    @pytest.mark.asyncio
    async def test_shutdown_all_survives_second_sigint(self) -> None:
        mgr = HttpServerLifecycleManager()
        mgr._records["srv1"] = _make_record(_make_mock_proc(exit_code=None))
        mgr._records["srv2"] = _make_record(_make_mock_proc(exit_code=None))

        original_handler = signal.getsignal(signal.SIGINT)
        call_count = 0

        async def terminate_and_interrupt(
            proc: MagicMock, key: str, timeout: float, *, budget: object = None
        ) -> TerminationOutcome:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # Simulate a second Ctrl-C arriving mid-loop by invoking whatever
                # handler shutdown_all() has currently installed for SIGINT.
                current_handler = signal.getsignal(signal.SIGINT)
                assert callable(current_handler)
                current_handler(signal.SIGINT, None)
            return TerminationOutcome.EXITED

        with patch.object(
            mgr._process_terminator,
            "terminate_with_timeout",
            side_effect=terminate_and_interrupt,
        ):
            await mgr.shutdown_all()

        assert (
            call_count == 2
        )  # both servers still processed despite the mid-loop "interrupt"
        assert len(mgr._records) == 0
        assert signal.getsignal(signal.SIGINT) is original_handler


# ── H-8: process group shutdown ───────────────────────────────────────────────


def _make_running_proc(pid: int = 99999) -> MagicMock:
    """Create a running mock process with a controllable wait() call."""
    proc = _make_mock_proc(exit_code=None)
    proc.pid = pid
    proc.wait = MagicMock(return_value=0)
    return proc


class TestProcessGroupShutdown:
    """_process_terminator.terminate_with_timeout() uses os.killpg(SIGTERM/SIGKILL) with proc fallback."""

    @pytest.mark.asyncio
    async def test_terminate_uses_killpg_sigterm(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import signal as _signal

        killed: list[tuple[int, int]] = []
        monkeypatch.setattr(os, "killpg", lambda pgid, sig: killed.append((pgid, sig)))
        monkeypatch.setattr(os, "getpgid", lambda pid: pid)

        mgr = HttpServerLifecycleManager()
        proc = _make_running_proc(pid=42)
        # Still running until SIGTERM has been recorded, then reports exited.
        # ProcessTerminator's wait loop probes os.killpg(pgid, 0), which this
        # stub never reports as gone, so the loop runs the given timeout out.
        proc.poll = MagicMock(side_effect=lambda: 0 if killed else None)
        mgr._process_terminator = ProcessTerminator(kill_confirm_timeout_sec=0.02)

        outcome = await mgr._process_terminator.terminate_with_timeout(
            proc, "srv", timeout=0.05
        )

        assert (42, _signal.SIGTERM) in killed
        proc.terminate.assert_not_called()
        # The stub's liveness probe never reports the group gone: no exit proof.
        assert outcome is TerminationOutcome.EXIT_UNCONFIRMED

    @pytest.mark.asyncio
    async def test_terminate_fallback_on_process_lookup_error(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:

        def raise_lookup(pgid: int, sig: int) -> None:
            raise ProcessLookupError("no such process")

        monkeypatch.setattr(os, "killpg", raise_lookup)
        monkeypatch.setattr(os, "getpgid", lambda pid: pid)

        mgr = HttpServerLifecycleManager()
        proc = _make_running_proc(pid=42)
        # Still running until proc.terminate() (the killpg fallback) has been
        # called, then reports exited — same rationale as the test above.
        proc.poll = MagicMock(side_effect=lambda: 0 if proc.terminate.called else None)

        outcome = await mgr._process_terminator.terminate_with_timeout(
            proc, "srv", timeout=1.0
        )

        proc.terminate.assert_called_once()
        assert outcome is TerminationOutcome.ALREADY_EXITED

    @pytest.mark.asyncio
    async def test_terminate_sigkill_on_second_timeout(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import signal as _signal

        killed: list[tuple[int, int]] = []
        monkeypatch.setattr(os, "killpg", lambda pgid, sig: killed.append((pgid, sig)))
        monkeypatch.setattr(os, "getpgid", lambda pid: pid)

        mgr = HttpServerLifecycleManager()
        proc = _make_running_proc(pid=55)
        # Reports exited only once SIGKILL has been sent. The killpg probe never
        # raises ProcessLookupError here, so the SIGTERM deadline must elapse for
        # the terminator to escalate; timeout=0.05 keeps that cost tens of ms.
        proc.poll = MagicMock(
            side_effect=lambda: (
                0 if any(sig == _signal.SIGKILL for _, sig in killed) else None
            )
        )
        mgr._process_terminator = ProcessTerminator(kill_confirm_timeout_sec=0.02)

        outcome = await mgr._process_terminator.terminate_with_timeout(
            proc, "srv", timeout=0.05
        )

        assert any(sig == _signal.SIGKILL for _, sig in killed)
        assert outcome is TerminationOutcome.EXIT_UNCONFIRMED

    @pytest.mark.asyncio
    async def test_terminate_never_uses_thread_even_when_process_never_exits(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Regression test for issue 1-b: _process_terminator.terminate_with_timeout must not leak a
        non-daemon ThreadPoolExecutor worker via asyncio.to_thread, even when the
        target process never exits (simulating an uninterruptible/D-state process).
        """
        import signal as _signal

        from agent import http_lifecycle as mod

        killed: list[tuple[int, int]] = []
        monkeypatch.setattr(os, "killpg", lambda pgid, sig: killed.append((pgid, sig)))
        monkeypatch.setattr(os, "getpgid", lambda pid: pid)
        monkeypatch.setattr(
            mod.asyncio,
            "to_thread",
            MagicMock(side_effect=AssertionError("to_thread must not be used")),
        )

        mgr = HttpServerLifecycleManager()
        proc = _make_running_proc(pid=77)
        proc.poll = MagicMock(return_value=None)  # never exits
        mgr._process_terminator = ProcessTerminator(kill_confirm_timeout_sec=0.02)

        # Small real timeouts so this test costs ~tens of ms, not the 5.0s production default.
        outcome = await mgr._process_terminator.terminate_with_timeout(
            proc, "srv", timeout=0.02
        )

        assert (77, _signal.SIGTERM) in killed
        assert (77, _signal.SIGKILL) in killed
        assert outcome is TerminationOutcome.EXIT_UNCONFIRMED

    @pytest.mark.asyncio
    async def test_terminate_skips_killpg_when_already_exited(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Guard against resolving a reaped pid to an unrelated process's pgid.

        If proc has already exited, killpg must not be attempted at all —
        os.getpgid(proc.pid) on a reaped pid can resolve to a completely
        different process that has since reused the same pid.
        """

        killed: list[tuple[int, int]] = []
        monkeypatch.setattr(os, "killpg", lambda pgid, sig: killed.append((pgid, sig)))

        mgr = HttpServerLifecycleManager()
        proc = _make_mock_proc(exit_code=0)  # already exited

        outcome = await mgr._process_terminator.terminate_with_timeout(
            proc, "srv", timeout=1.0
        )

        assert outcome is TerminationOutcome.ALREADY_EXITED
        assert killed == []
        proc.terminate.assert_not_called()
        proc.wait.assert_not_called()

    @pytest.mark.asyncio
    async def test_start_records_pgid_in_record_before_health_poll(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """start() must record the pgid in the process record before the health poll begins.

        subprocess.Popen is mocked (not spawned for real): the health poll always
        times out here (no real server), and with os.killpg mocked to a no-op, a
        real subprocess would never actually be terminated — leaking a background
        thread blocked in proc.wait() that Python's ThreadPoolExecutor atexit hook
        then waits on, hanging the whole test process for up to the process's
        lifetime instead of just this test's timeout.
        """

        killpg_mock = MagicMock()
        monkeypatch.setattr(os, "getpgid", lambda pid: 9999)
        monkeypatch.setattr(os, "killpg", killpg_mock)
        _patch_open_to_tmp(monkeypatch, tmp_path)

        mock_proc = _make_mock_proc(exit_code=None)
        mock_proc.pid = 12345
        # Still running until killpg has been invoked (the poll-timeout cleanup
        # path), then reports exited. The terminator's killpg probe never raises
        # ProcessLookupError with this stub, so its wait loop runs the terminate
        # timeout out before escalating to SIGKILL.
        mock_proc.poll = MagicMock(
            side_effect=lambda: 0 if killpg_mock.called else None
        )
        mgr = HttpServerLifecycleManager()
        cfg = _make_test_cfg(cmd=["python", "-c", "pass"], startup_timeout_sec=1)

        with (
            patch("agent.http_lifecycle.subprocess.Popen", return_value=mock_proc),
            patch("agent.http_lifecycle.httpx.AsyncClient") as MockClient,
            pytest.raises(HttpStartupError),
        ):
            seen_pgid: dict[str, object] = {}

            async def _get(*args: object, **kwargs: object) -> None:
                record = mgr._records.get("srv")
                seen_pgid["pgid"] = record.pgid if record is not None else None
                raise httpx.ConnectError("connect refused")

            client_instance = AsyncMock()
            client_instance.get = AsyncMock(side_effect=_get)
            MockClient.return_value.__aenter__ = AsyncMock(return_value=client_instance)
            MockClient.return_value.__aexit__ = AsyncMock(return_value=False)
            await mgr.start("srv", cfg)

        assert seen_pgid["pgid"] == 9999  # the record carried the pgid during the poll
        # The stub's killpg probe never reports the group gone: the termination is
        # not confirmed, so the record stays retained and flagged failed_start
        # for shutdown_all() and the next start() to re-terminate (REQ-002).
        record = mgr._records["srv"]
        assert record.failed_start is True

    @pytest.mark.asyncio
    async def test_shutdown_all_restores_sigint_handler_when_signal_signal_fails(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """shutdown_all() must restore the original SIGINT handler even when
        signal.signal() fails after signals.getsignal() succeeds."""

        original_handler = object()
        call_count = 0

        def mock_getsig(sig):
            if sig == signal.SIGINT:
                return original_handler
            raise ValueError("not main thread")

        def mock_sigsig(sig, handler):
            nonlocal call_count, last_call_args
            call_count += 1
            last_call_args = (sig, handler)
            if sig == signal.SIGINT and call_count <= 1:
                # First call (install guard) raises; finally block restore succeeds
                raise ValueError("not main thread")
            return object()

        last_call_args: tuple[int, object] | None = None

        with (
            patch.object(signal, "getsignal", side_effect=mock_getsig),
            patch.object(signal, "signal", side_effect=mock_sigsig),
        ):
            mgr = HttpServerLifecycleManager()
            mgr._records["srv"] = _make_record(
                MagicMock(poll=MagicMock(return_value=0))
            )

            await mgr.shutdown_all()

        # Verify the final signal.signal() call restored the original handler
        assert call_count >= 2
        assert last_call_args[0] == signal.SIGINT
        assert last_call_args[1] is original_handler


class TestCleanupServerResources:
    def test_removes_last_health_check_entry(self) -> None:
        mgr = HttpServerLifecycleManager()
        mgr._last_health_check["srv"] = time.monotonic()
        mgr._stderr_files["srv"] = MagicMock()
        mgr._stderr_log_manager._log_paths["srv"] = "/tmp/test.log"

        result = mgr.cleanup_server_resources("srv")

        assert "srv" not in mgr._last_health_check
        assert "srv" not in mgr._stderr_files
        assert mgr._stderr_log_manager.get_log_path("srv") is None
        assert result == ""

    def test_removes_stderr_file_handle_and_closes_it(self) -> None:
        mgr = HttpServerLifecycleManager()
        mock_fh = MagicMock()
        mgr._stderr_files["srv"] = mock_fh
        mgr._stderr_log_manager._log_paths["srv"] = "/tmp/test.log"

        mgr.cleanup_server_resources("srv")

        mock_fh.close.assert_called_once_with()

    def test_returns_empty_string_when_no_stderr_tail(self) -> None:
        mgr = HttpServerLifecycleManager()
        mgr._stderr_files["srv"] = MagicMock()
        mgr._stderr_log_manager._log_paths["srv"] = "/tmp/test.log"

        result = mgr.cleanup_server_resources("srv")

        assert result == ""

    def test_graceful_on_missing_keys(self) -> None:
        mgr = HttpServerLifecycleManager()

        result = mgr.cleanup_server_resources("nonexistent")

        assert result == ""


class TestCooldownCharacterization:
    """Characterization tests for _in_cooldown() and the cooldown-aware entry points."""

    def _mgr(self) -> _ServerLifecycleRouter:
        return _ServerLifecycleRouter({"s": _http_subprocess_cfg()})

    def test_no_failure_entry_is_not_in_cooldown(self) -> None:
        assert self._mgr()._in_cooldown("s") is False

    def test_unknown_server_key_is_not_in_cooldown(self) -> None:
        assert self._mgr()._in_cooldown("missing") is False

    def test_recent_failure_is_in_cooldown_and_keeps_entry(self) -> None:
        mgr = self._mgr()
        mgr._failed_starts["s"] = time.monotonic()

        assert mgr._in_cooldown("s") is True
        assert "s" in mgr._failed_starts

    def test_expired_failure_is_not_in_cooldown_and_clears_entry(self) -> None:
        mgr = self._mgr()
        mgr._failed_starts["s"] = time.monotonic() - (
            lifecycle_router._COOLDOWN_SECONDS + 1.0
        )

        assert mgr._in_cooldown("s") is False
        assert "s" not in mgr._failed_starts

    @pytest.mark.asyncio
    async def test_ensure_ready_raises_cooldown_error(self) -> None:
        mgr = self._mgr()
        mgr._failed_starts["s"] = time.monotonic()
        mgr._subprocess_mgr.verify_running = MagicMock(return_value=False)

        with pytest.raises(ServerCooldownError) as excinfo:
            await mgr.ensure_ready("s")

        assert "is restarting" in str(excinfo.value)
        mgr._subprocess_mgr.verify_running.assert_not_called()

    @pytest.mark.asyncio
    async def test_start_http_subprocess_ignores_cooldown(self) -> None:
        mgr = self._mgr()
        mgr._failed_starts["s"] = time.monotonic()
        proc = MagicMock()
        start = AsyncMock(return_value=proc)
        mgr._subprocess_mgr.start_http_subprocess = start

        result = await mgr.start_http_subprocess("s", _http_subprocess_cfg())

        assert result is proc
        start.assert_awaited_once()
        assert "s" not in mgr._failed_starts

    @pytest.mark.asyncio
    async def test_restart_skips_when_in_cooldown(self) -> None:
        mgr = self._mgr()
        mgr._failed_starts["s"] = time.monotonic()
        restart = AsyncMock()
        mgr._subprocess_mgr.restart = restart

        await mgr.restart("s")

        restart.assert_not_awaited()


class TestCooldownRemainingCharacterization:
    """Characterization tests for _cooldown_remaining()."""

    def _mgr(self) -> _ServerLifecycleRouter:
        return _ServerLifecycleRouter({"s": _http_subprocess_cfg()})

    def test_no_failure_entry_returns_zero(self) -> None:
        assert self._mgr()._cooldown_remaining("s") == 0.0

    def test_unknown_server_key_returns_zero(self) -> None:
        assert self._mgr()._cooldown_remaining("missing") == 0.0

    def test_recent_failure_returns_positive_remaining(self) -> None:
        mgr = self._mgr()
        mgr._failed_starts["s"] = time.monotonic()

        remaining = mgr._cooldown_remaining("s")

        assert 0 < remaining <= lifecycle_router._COOLDOWN_SECONDS

    def test_expired_failure_returns_non_positive(self) -> None:
        mgr = self._mgr()
        mgr._failed_starts["s"] = time.monotonic() - (
            lifecycle_router._COOLDOWN_SECONDS + 1.0
        )

        assert mgr._cooldown_remaining("s") < 0


class TestSubprocessManagerGuardAndDelegation:
    """Characterization tests for _SubprocessLifecycleManager guards and delegation."""

    @pytest.mark.asyncio
    async def test_restart_ignores_unknown_server_key(self) -> None:
        mgr = _SubprocessLifecycleManager({})
        restart = AsyncMock()
        mgr._http_mgr.restart = restart

        await mgr.restart("missing")

        restart.assert_not_awaited()

    def test_cleanup_server_resources_delegates(self) -> None:
        mgr = _SubprocessLifecycleManager({"s": _http_subprocess_cfg()})
        cleanup = MagicMock(return_value="cleaned s")
        mgr._http_mgr.cleanup_server_resources = cleanup

        assert mgr.cleanup_server_resources("s") == "cleaned s"
        cleanup.assert_called_once_with("s")

    def test_get_process_info_delegates(self) -> None:
        mgr = _SubprocessLifecycleManager({"s": _http_subprocess_cfg()})
        expected = ProcessInfoSnapshot(
            server_key="s",
            managed=True,
            pid=4242,
            pgid=4242,
            running=True,
            last_exit_code=None,
            stderr_log="",
        )
        info = MagicMock(return_value=expected)
        mgr._http_mgr.get_process_info = info

        assert mgr.get_process_info("s") is expected
        info.assert_called_once_with("s")


class TestRouterObservabilityDelegation:
    """Characterization tests for the router's process-observability delegation."""

    def _mgr(self) -> _ServerLifecycleRouter:
        return _ServerLifecycleRouter({"s": _http_subprocess_cfg()})

    def _snapshot(self) -> ProcessInfoSnapshot:
        return ProcessInfoSnapshot(
            server_key="s",
            managed=True,
            pid=4242,
            pgid=4242,
            running=True,
            last_exit_code=None,
            stderr_log="",
        )

    def test_get_process_info_delegates(self) -> None:
        mgr = self._mgr()
        expected = self._snapshot()
        mgr._subprocess_mgr.get_process_info = MagicMock(return_value=expected)

        assert mgr.get_process_info("s") is expected


# ── cliplc007: state-machine rejection and shutdown suppression ───────────────


class TestRouterSetStateNoMutation:
    """_set_state logs and leaves the state unchanged on a rejected transition
    (REQ-007, AC-3): a rejected transition never mutates the tracked state."""

    def _mgr(self) -> _ServerLifecycleRouter:
        return _ServerLifecycleRouter({"s": _http_subprocess_cfg()})

    def test_invalid_transition_is_rejected_without_mutation(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        mgr = self._mgr()
        mgr._states["s"] = LifecycleState.STOPPED

        with caplog.at_level(logging.WARNING, logger="agent.lifecycle_router"):
            mgr._set_state("s", LifecycleState.STOPPING)

        assert any("invalid state transition" in r.message for r in caplog.records)
        assert mgr._states["s"] is LifecycleState.STOPPED

    def test_valid_transition_stores_and_logs_nothing(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        mgr = self._mgr()
        mgr._states["s"] = LifecycleState.STOPPED

        with caplog.at_level(logging.WARNING, logger="agent.lifecycle_router"):
            mgr._set_state("s", LifecycleState.STARTING)

        assert not any("invalid state transition" in r.message for r in caplog.records)
        assert mgr._states["s"] is LifecycleState.STARTING


class TestRouterShutdownSuppression:
    """Shutdown guards raise typed suppression errors instead of returning
    silently (REQ-008, AC-4)."""

    def _mgr(self) -> _ServerLifecycleRouter:
        return _ServerLifecycleRouter({"s": _http_subprocess_cfg()})

    @pytest.mark.asyncio
    async def test_ensure_ready_raises_ensure_suppressed_error(self) -> None:
        mgr = self._mgr()
        await mgr.shutdown_all()

        with pytest.raises(EnsureSuppressedError):
            await mgr.ensure_ready("s")

    @pytest.mark.asyncio
    async def test_restart_raises_restart_suppressed_error(self) -> None:
        mgr = self._mgr()
        await mgr.shutdown_all()

        with pytest.raises(RestartSuppressedError):
            await mgr.restart("s")
