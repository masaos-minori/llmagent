"""tests/deploy/test_setup_services_llm_gate.py

Script-level tests of the LLM readiness gate in deploy/setup_services.sh.

The script runs from a tmp_path sandbox copy (REPO_ROOT derives from the script's
location) against loopback stub servers. Every directory the script touches is a
sandbox path, so no real host is contacted and nothing under /opt/llm is written.
The workflow pre-flight runs before the gate and needs a canonical workflow.sqlite.
After a passing gate the script stops at the Event Bus credential check
(EVENTBUS_AUTH_TOKEN is unset), before any service starts.
"""

from __future__ import annotations

import http.server
import os
import pathlib
import shutil
import socket
import sqlite3
import subprocess
import threading

from db.schema_sql import build_workflow_schema_sql

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
_GATE_FATAL = "[FATAL] LLM services did not become ready"
_GATE_OK = "OK: remote LLM services healthy"


def _free_port() -> int:
    """A loopback port with nothing listening (connection refused)."""
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = int(sock.getsockname()[1])
    sock.close()
    return port


def _start_ok() -> http.server.HTTPServer:
    """Serve HTTP 200 on an ephemeral loopback port (stub /health)."""

    class _Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *args: object) -> None:
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _agent_toml(embed_port: int, llm_port: int) -> str:
    return (
        f'memory_embed_url = "http://127.0.0.1:{embed_port}"\n'
        f'llm_url = "http://127.0.0.1:{llm_port}"\n'
    )


def _make_sandbox(
    tmp_path: pathlib.Path, checkout: tuple[int, int]
) -> tuple[pathlib.Path, pathlib.Path]:
    """Sandbox tree; returns (sandbox root, empty deployed config directory)."""
    sb = tmp_path
    for sub in ("deploy", "config/workflows", "db", "logs", "deployed"):
        (sb / sub).mkdir(parents=True)
    for name in ("setup_services.sh", "load_env.sh"):
        shutil.copyfile(_REPO_ROOT / "deploy" / name, sb / "deploy" / name)
    shutil.copyfile(
        _REPO_ROOT / "config" / "workflows" / "default.json",
        sb / "config" / "workflows" / "default.json",
    )
    shutil.copyfile(
        _REPO_ROOT / "config" / "eventbus.toml", sb / "config" / "eventbus.toml"
    )
    (sb / "config" / "agent.toml").write_text(_agent_toml(*checkout), encoding="utf-8")
    conn = sqlite3.connect(sb / "db" / "workflow.sqlite")
    conn.executescript(build_workflow_schema_sql())
    conn.commit()
    conn.close()
    return sb, sb / "deployed"


def _run_setup(
    sb: pathlib.Path, config_dir: pathlib.Path, *, strict: bool = False
) -> subprocess.CompletedProcess[str]:
    env: dict[str, str] = {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": os.environ.get("HOME", str(pathlib.Path.home())),
        "DEPLOY_ROOT": str(_REPO_ROOT),
        "DEPLOY_SCRIPTS": str(_REPO_ROOT / "scripts"),
        "LLMCTL_BIN": str(_REPO_ROOT / "deploy" / "dev_ctl.sh"),
        "DEPLOY_DB": str(sb / "db"),
        "DEPLOY_LOGS": str(sb / "logs"),
        "WORKFLOW_JSON": str(sb / "config" / "workflows" / "default.json"),
        "LLMAGENT_CONFIG_DIR": str(config_dir),
        "EVENTBUS_CONFIG_PATH": str(sb / "config" / "eventbus.toml"),
        "LLM_HEALTH_RETRIES": "2",
        "LLM_HEALTH_INTERVAL": "0",
    }
    if strict:
        env["LLM_GATE_STRICT"] = "1"
    return subprocess.run(
        ["bash", str(sb / "deploy" / "setup_services.sh")],
        cwd=_REPO_ROOT,
        capture_output=True,
        text=True,
        env=env,
        timeout=180,
        check=False,
        start_new_session=True,
    )


def test_gate_both_healthy_passes(tmp_path: pathlib.Path) -> None:
    embed, llm = _start_ok(), _start_ok()
    try:
        sb, deployed = _make_sandbox(
            tmp_path, (embed.server_address[1], llm.server_address[1])
        )
        result = _run_setup(sb, deployed)
    finally:
        embed.shutdown()
        llm.shutdown()
    assert _GATE_OK in result.stdout
    assert _GATE_FATAL not in result.stderr


def test_gate_agent_llm_down_aborts(tmp_path: pathlib.Path) -> None:
    embed = _start_ok()
    try:
        sb, deployed = _make_sandbox(tmp_path, (embed.server_address[1], _free_port()))
        result = _run_setup(sb, deployed)
    finally:
        embed.shutdown()
    assert result.returncode == 1
    assert _GATE_FATAL in result.stderr
    assert "agent-llm" in result.stderr


def test_gate_embed_llm_down_warns_and_continues(tmp_path: pathlib.Path) -> None:
    llm = _start_ok()
    try:
        sb, deployed = _make_sandbox(tmp_path, (_free_port(), llm.server_address[1]))
        result = _run_setup(sb, deployed)
    finally:
        llm.shutdown()
    assert "[WARN] embed-llm unreachable" in result.stderr
    assert _GATE_FATAL not in result.stderr


def test_gate_embed_llm_down_strict_aborts(tmp_path: pathlib.Path) -> None:
    llm = _start_ok()
    try:
        sb, deployed = _make_sandbox(tmp_path, (_free_port(), llm.server_address[1]))
        result = _run_setup(sb, deployed, strict=True)
    finally:
        llm.shutdown()
    assert result.returncode == 1
    assert _GATE_FATAL in result.stderr


def test_deployed_config_wins_over_checkout(tmp_path: pathlib.Path) -> None:
    embed, llm = _start_ok(), _start_ok()
    try:
        # The checkout copy points at closed ports; only the deployed file is healthy.
        sb, deployed = _make_sandbox(tmp_path, (_free_port(), _free_port()))
        (deployed / "agent.toml").write_text(
            _agent_toml(embed.server_address[1], llm.server_address[1]),
            encoding="utf-8",
        )
        result = _run_setup(sb, deployed)
    finally:
        embed.shutdown()
        llm.shutdown()
    assert _GATE_OK in result.stdout
    assert str(deployed / "agent.toml") in result.stdout


def test_checkout_config_used_when_deployed_absent(tmp_path: pathlib.Path) -> None:
    embed, llm = _start_ok(), _start_ok()
    try:
        sb, deployed = _make_sandbox(
            tmp_path, (embed.server_address[1], llm.server_address[1])
        )
        result = _run_setup(sb, deployed)
    finally:
        embed.shutdown()
        llm.shutdown()
    assert _GATE_OK in result.stdout
    assert str(sb / "config" / "agent.toml") in result.stdout
