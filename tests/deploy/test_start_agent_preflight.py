"""tests/deploy/test_start_agent_preflight.py

Behavior tests for the compiled-agent pre-flight in deploy/start_agent.sh:
the presence/executable check that fails fast before launch.
"""

import os
import pathlib
import subprocess

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
_SCRIPT = _REPO_ROOT / "deploy" / "start_agent.sh"
_AGENT = "agent"


def _write_driver(tmp_path: pathlib.Path, *, binary_present: bool) -> pathlib.Path:
    """Isolated bin dir plus a driver that sources the real script."""
    bin_dir = tmp_path / "bin"
    agent = bin_dir / _AGENT
    if binary_present:
        bin_dir.mkdir(parents=True)
        agent.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
        agent.chmod(0o755)
    driver_path = tmp_path / "driver.sh"
    driver_path.write_text(
        "\n".join(
            [
                "set -euo pipefail",
                f'source "{_SCRIPT}"',
                f'check_agent_binary "{agent}"',
                "echo PRESENT_OK",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return driver_path


def _run(driver_path: pathlib.Path) -> subprocess.CompletedProcess[str]:
    env: dict[str, str] = {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin")
    }
    return subprocess.run(
        ["bash", str(driver_path)],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
        check=False,
    )


def test_missing_binary_aborts_and_names_recovery(tmp_path: pathlib.Path) -> None:
    driver = _write_driver(tmp_path, binary_present=False)
    result = _run(driver)
    assert result.returncode == 1
    assert "[FATAL]" in result.stderr
    assert "Agent binary not found or not executable" in result.stderr
    assert "deploy/build_binaries.sh" in result.stderr
    assert "deploy/deploy.sh" in result.stderr
    assert "PRESENT_OK" not in result.stdout


def test_present_binary_proceeds(tmp_path: pathlib.Path) -> None:
    driver = _write_driver(tmp_path, binary_present=True)
    result = _run(driver)
    assert result.returncode == 0
    assert result.stdout.strip().endswith("PRESENT_OK")


def _write_writer_driver(tmp_path: pathlib.Path, *command: str) -> pathlib.Path:
    """A driver that sources the real script and runs the Writer pre-flight."""
    driver_path = tmp_path / "writer_driver.sh"
    driver_path.write_text(
        "\n".join(
            [
                "set -euo pipefail",
                f'source "{_SCRIPT}"',
                f"check_audit_writer {' '.join(command)}",
                "echo WRITER_OK",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return driver_path


def test_unreachable_audit_writer_aborts_and_names_recovery(
    tmp_path: pathlib.Path,
) -> None:
    result = _run(_write_writer_driver(tmp_path, "false"))
    assert result.returncode == 1
    assert "[FATAL]" in result.stderr
    assert "Audit Writer is not reachable" in result.stderr
    assert "deploy/setup_services.sh" in result.stderr
    assert "WRITER_OK" not in result.stdout


def test_reachable_audit_writer_proceeds(tmp_path: pathlib.Path) -> None:
    result = _run(_write_writer_driver(tmp_path, "true"))
    assert result.returncode == 0
    assert result.stdout.strip().endswith("WRITER_OK")


def test_main_body_checks_the_writer_before_launching_the_agent() -> None:
    text = _SCRIPT.read_text(encoding="utf-8")
    assert "check_audit_writer env" in text
    assert "audit_store.writer_main --check" in text
    assert text.index('check_agent_binary "/opt/llm/bin/agent"') < text.index(
        "check_audit_writer env"
    )
