"""tests/deploy/test_uv_run_root_pinning.py

The production deploy scripts run Python only through the compiled `llmctl` binary and
never from a source tree. The remaining `uv run` steps (deploy.sh and the development
stand-in dev_ctl.sh) are pinned with `--directory`, so the caller's working directory
selects neither the environment nor the imported modules (plan `deploy002`). Script
sections are extracted into driver scripts whose `LLMCTL_BIN` is a stand-in that
records its arguments.
"""

from __future__ import annotations

import os
import pathlib
import subprocess

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
_DEPLOY_DIR = _REPO_ROOT / "deploy"
_PINNED_FILES = ("dev_ctl.sh", "deploy.sh")
_PRODUCTION_FILES = ("start_agent.sh", "setup_services.sh", "load_env.sh", "init_db.sh")


def _extract(name: str, begin: str, end: str) -> str:
    text = (_DEPLOY_DIR / name).read_text(encoding="utf-8")
    start = text.index(begin)
    return text[start : text.index(end, start) + len(end)]


def _run_driver(
    tmp_path: pathlib.Path, lines: list[str], env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    driver = tmp_path / "driver.sh"
    driver.write_text("\n".join(["set -euo pipefail", *lines, ""]), encoding="utf-8")
    cwd = tmp_path / "elsewhere"
    cwd.mkdir(exist_ok=True)
    return subprocess.run(
        ["bash", str(driver)],
        cwd=cwd,
        capture_output=True,
        text=True,
        env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), **(env or {})},
        timeout=60,
        check=False,
    )


def _recorder(tmp_path: pathlib.Path, record: pathlib.Path) -> pathlib.Path:
    """A stand-in llmctl that records its arguments; `--check` succeeds after a start."""
    script = tmp_path / "fake_llmctl.sh"
    script.write_text(
        "\n".join(
            [
                "#!/bin/bash",
                f'printf "%s\\n" "$*" >> "{record}"',
                f'if [[ "$*" == *"--check"* ]]; then [[ -e "{tmp_path}/ready" ]]; exit; fi',
                f'if [[ "$*" == *"--config"* ]]; then touch "{tmp_path}/ready"; sleep 30; fi',
                "",
            ]
        ),
        encoding="utf-8",
    )
    script.chmod(0o755)
    return script


def test_every_executed_uv_run_line_is_pinned() -> None:
    unpinned: list[str] = []
    for name in _PINNED_FILES:
        for number, line in enumerate(
            (_DEPLOY_DIR / name).read_text(encoding="utf-8").splitlines(), 1
        ):
            code = line.strip()
            if code.startswith(("#", "echo")) or "uv run" not in code:
                continue
            if "uv run --directory " not in code:
                unpinned.append(f"{name}:{number}")
    assert unpinned == []


def test_production_scripts_never_run_python_source() -> None:
    """No `uv run`, PYTHONPATH or scripts/ directory in the production deploy path."""
    offenders: list[str] = []
    for name in _PRODUCTION_FILES:
        for number, line in enumerate(
            (_DEPLOY_DIR / name).read_text(encoding="utf-8").splitlines(), 1
        ):
            code = line.strip()
            if code.startswith("#"):
                continue
            if any(
                token in code
                for token in (
                    "uv run",
                    "PYTHONPATH",
                    "DEPLOY_SCRIPTS",
                    "/opt/llm/scripts",
                )
            ):
                offenders.append(f"{name}:{number}")
    assert offenders == []


def test_audit_writer_relative_overrides_become_absolute(
    tmp_path: pathlib.Path,
) -> None:
    record = tmp_path / "llmctl.args"
    fake = _recorder(tmp_path, record)
    result = _run_driver(
        tmp_path,
        [
            f'REPO_ROOT="{_REPO_ROOT}"',
            f'LLMCTL_BIN="{fake}"',
            'run_ctl() { "${LLMCTL_BIN}" "$@"; }',
            _extract(
                "start_agent.sh",
                "# --- audit-writer:begin ---",
                "# --- audit-writer:end ---",
            ),
        ],
        env={
            "DEPLOY_LOGS": str(tmp_path / "logs"),
            "DEPLOY_RUN": "run",
            "AUDIT_WRITER_CONFIG_PATH": "writer.toml",
            "AUDIT_WRITER_READY_INTERVAL": "0",
            "AUDIT_WRITER_READY_RETRIES": "400",
        },
    )

    assert result.returncode == 0, result.stderr
    calls = record.read_text(encoding="utf-8").splitlines()
    assert all(call.startswith("audit_store.writer_main ") for call in calls)
    base = tmp_path / "elsewhere"
    start = next(call for call in calls if "--config" in call)
    assert f"--config {base / 'writer.toml'} " in start
    assert f"--socket {base / 'run' / 'audit_writer.sock'}" in start


def test_eventbus_preflight_runs_the_token_module_through_llmctl(
    tmp_path: pathlib.Path,
) -> None:
    record = tmp_path / "llmctl.args"
    fake = _recorder(tmp_path, record)
    result = _run_driver(
        tmp_path,
        [
            f'source "{_DEPLOY_DIR / "load_env.sh"}"',
            f'LLMCTL_BIN="{fake}"',
            'EVENTBUS_CONFIG_PATH="/nonexistent/eventbus.toml"',
            "preflight_eventbus_tokens",
        ],
    )

    assert result.returncode == 0, result.stderr
    assert record.read_text(encoding="utf-8").strip() == "eventbus.token_preflight"


def test_missing_llmctl_binary_is_refused_with_the_build_command(
    tmp_path: pathlib.Path,
) -> None:
    result = _run_driver(
        tmp_path,
        [
            f'source "{_DEPLOY_DIR / "load_env.sh"}"',
            f'LLMCTL_BIN="{tmp_path / "absent"}"',
            "require_ctl",
        ],
    )

    assert result.returncode == 1
    assert "deploy/build_modules.sh" in result.stderr
    assert "deploy/build_launcher_stub.sh" in result.stderr
    assert "deploy/deploy.sh" in result.stderr
