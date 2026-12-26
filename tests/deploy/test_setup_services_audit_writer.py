"""tests/deploy/test_setup_services_audit_writer.py

Tests for the Audit Writer section of deploy/start_agent.sh (ADR-018 Decision 3: Agent
startup starts the Writer, reuses one that already answers, and stops one it started), the
absence of that section from deploy/setup_services.sh, the configuration copy line and the
owner-only backup directory of deploy/deploy.sh (plan `auditwriter001`, REQ-007; plan
`auditops003`, REQ-005).

`start_agent.sh` cannot run as a whole, so the section between the two `audit-writer`
marker comments is extracted into a driver script whose `uv` is a shell function standing
in for the real Writer and its readiness check.
"""

from __future__ import annotations

import os
import pathlib
import stat
import subprocess
import tomllib

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
_START = _REPO_ROOT / "deploy" / "start_agent.sh"
_SETUP = _REPO_ROOT / "deploy" / "setup_services.sh"
_DEPLOY = _REPO_ROOT / "deploy" / "deploy.sh"
_AUDIT_CONFIG = _REPO_ROOT / "config" / "audit_writer.toml"
_BEGIN = "# --- audit-writer:begin ---"
_END = "# --- audit-writer:end ---"


def _section() -> str:
    text = _START.read_text(encoding="utf-8")
    return text[text.index(_BEGIN) : text.index(_END) + len(_END)]


def _run_section(
    tmp_path: pathlib.Path,
    *,
    answering: bool = False,
    never_ready: bool = False,
    retries: int = 400,
) -> subprocess.CompletedProcess[str]:
    """Run the extracted section with a stand-in `llmctl` binary.

    The readiness check succeeds when the flag file exists. A start (no `--check`)
    creates the flag and stays alive, unless `never_ready` keeps the flag away.
    """
    run_dir = tmp_path / "run"
    logs = tmp_path / "logs"
    flag = tmp_path / "ready.flag"
    if answering:
        flag.write_text("up", encoding="utf-8")
    started = tmp_path / "started.marker"
    start_body = "sleep 30" if never_ready else f'touch "{flag}"; sleep 30'
    fake = tmp_path / "fake_llmctl.sh"
    fake.write_text(
        "\n".join(
            [
                "#!/bin/bash",
                'if [[ "$*" == *"--check"* ]]; then',
                f'    [[ -e "{flag}" ]]; exit',
                "fi",
                f'touch "{started}"',
                start_body,
                "",
            ]
        ),
        encoding="utf-8",
    )
    fake.chmod(0o755)
    driver = tmp_path / "driver.sh"
    driver.write_text(
        "\n".join(
            [
                "set -euo pipefail",
                f'REPO_ROOT="{_REPO_ROOT}"',
                f'LLMCTL_BIN="{fake}"',
                'run_ctl() { "${LLMCTL_BIN}" "$@"; }',
                f'DEPLOY_LOGS="{logs}"',
                f'DEPLOY_RUN="{run_dir}"',
                f"AUDIT_WRITER_READY_RETRIES={retries}",
                "AUDIT_WRITER_READY_INTERVAL=0",
                _section(),
                'echo "SECTION_DONE"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    env = {"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin")}
    return subprocess.run(
        ["bash", str(driver)],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
        check=False,
    )


class TestStaticOrder:
    def test_writer_section_precedes_the_agent_launch(self) -> None:
        text = _START.read_text(encoding="utf-8")
        assert text.index(_BEGIN) < text.index(
            "UV_SYSTEM_CERTS=true /opt/llm/bin/agent"
        )

    def test_setup_services_no_longer_starts_the_writer(self) -> None:
        text = _SETUP.read_text(encoding="utf-8")
        assert _BEGIN not in text
        assert "audit_store.writer_main" not in text
        assert "AUDIT_WRITER_START" not in text

    def test_agent_is_not_exec_replaced_so_a_started_writer_can_be_stopped(
        self,
    ) -> None:
        text = _START.read_text(encoding="utf-8")
        assert "exec /opt/llm/bin/agent" not in text
        assert "trap aw_stop EXIT" in _section()

    def test_run_directory_is_created_owner_only(self) -> None:
        assert 'chmod 700 "${DEPLOY_RUN}"' in _section()

    def test_deploy_script_copies_the_writer_configuration(self) -> None:
        text = _DEPLOY.read_text(encoding="utf-8")
        assert (
            'cp "${REPO_ROOT}/config/audit_writer.toml"              "${DEPLOY_CONFIG}/"'
            in text
        )

    def test_backup_directory_is_created_owner_only(self) -> None:
        text = _DEPLOY.read_text(encoding="utf-8")
        declared = next(
            line.split("=", 1)[1].strip('"')
            for line in text.splitlines()
            if line.startswith("DEPLOY_BACKUP=")
        )
        # `deploy.sh` derives the path from LLMAGENT_ROOT (default /opt/llm) and does not
        # read the configuration, so at the default root the two must state the same path.
        assert (
            declared.replace("${ROOT}", "/opt/llm")
            == tomllib.loads(_AUDIT_CONFIG.read_text(encoding="utf-8"))["backup_dir"]
        )
        assert 'mkdir -p "${DEPLOY_BACKUP}"' in text
        assert 'chmod 700 "${DEPLOY_BACKUP}"' in text


class TestBehavior:
    def test_not_running_writer_is_started_waited_for_and_stopped_on_exit(
        self, tmp_path: pathlib.Path
    ) -> None:
        result = _run_section(tmp_path)
        assert result.returncode == 0, result.stderr
        assert (tmp_path / "started.marker").exists()
        assert "Audit Writer: READY" in result.stdout
        assert "SECTION_DONE" in result.stdout
        # The EXIT trap stops the Writer this shell started.
        assert "Audit Writer: stopped" in result.stdout
        mode = stat.S_IMODE((tmp_path / "run").stat().st_mode)
        assert mode == 0o700

    def test_answering_writer_is_reused_and_never_started_or_stopped(
        self, tmp_path: pathlib.Path
    ) -> None:
        result = _run_section(tmp_path, answering=True)
        assert result.returncode == 0, result.stderr
        assert "already running, reusing" in result.stdout
        assert not (tmp_path / "started.marker").exists()
        assert "Audit Writer: stopped" not in result.stdout
        assert "SECTION_DONE" in result.stdout

    def test_writer_that_never_becomes_ready_aborts_with_a_fatal_message(
        self, tmp_path: pathlib.Path
    ) -> None:
        result = _run_section(tmp_path, never_ready=True, retries=2)
        assert result.returncode == 1
        assert "[FATAL] Audit Writer did not become ready" in result.stderr
        assert "Audit Writer: stopped" in result.stdout
        assert "SECTION_DONE" not in result.stdout
