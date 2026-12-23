"""tests/deploy/test_uv_run_root_pinning.py

Every `uv run` step of the deploy scripts is pinned with `--directory`, so the caller's
working directory selects neither the environment nor the imported modules (plan
`deploy002`). Script sections are extracted into driver scripts whose `uv` is a shell
function that records its arguments.
"""

from __future__ import annotations

import os
import pathlib
import subprocess

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
_DEPLOY_DIR = _REPO_ROOT / "deploy"
_PINNED_FILES = (
    "start_agent.sh",
    "setup_services.sh",
    "load_env.sh",
    "init_db.sh",
    "deploy.sh",
)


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


def test_audit_writer_is_pinned_and_relative_overrides_become_absolute(
    tmp_path: pathlib.Path,
) -> None:
    record = tmp_path / "uv.args"
    result = _run_driver(
        tmp_path,
        [
            f'REPO_ROOT="{_REPO_ROOT}"',
            f'DEPLOY_SCRIPTS="{_REPO_ROOT / "scripts"}"',
            "UV_PROD_FLAGS=(--frozen --no-dev)",
            "uv() {",
            f'    printf "%s\\n" "$*" >> "{record}"',
            f'    if [[ "$*" == *"--check"* ]]; then [[ -e "{tmp_path}/ready" ]]; return; fi',
            f'    touch "{tmp_path}/ready"; sleep 30',
            "}",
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
    assert all(call.startswith(f"run --directory {_REPO_ROOT} ") for call in calls)
    base = tmp_path / "elsewhere"
    start = next(call for call in calls if "--config" in call)
    assert f"--config {base / 'writer.toml'} " in start
    assert f"--socket {base / 'run' / 'audit_writer.sock'}" in start


def test_eventbus_preflight_uses_the_given_deploy_root(tmp_path: pathlib.Path) -> None:
    record = tmp_path / "uv.args"
    result = _run_driver(
        tmp_path,
        [
            f'source "{_DEPLOY_DIR / "load_env.sh"}"',
            f'uv() {{ printf "%s\\n" "$*" > "{record}"; }}',
            f'DEPLOY_ROOT="{tmp_path}"',
            'DEPLOY_SCRIPTS="/nonexistent"',
            'EVENTBUS_CONFIG_PATH="/nonexistent/eventbus.toml"',
            "UV_PROD_FLAGS=(--frozen --no-dev)",
            "preflight_eventbus_tokens",
        ],
    )

    assert result.returncode == 0, result.stderr
    assert record.read_text(encoding="utf-8").startswith(f"run --directory {tmp_path} ")


def test_setup_services_deploy_root_default_and_override(
    tmp_path: pathlib.Path,
) -> None:
    block = _extract(
        "setup_services.sh",
        'if [[ -z "${DEPLOY_ROOT:-}" ]]; then',
        'DEPLOY_ROOT="$(realpath -m "${DEPLOY_ROOT}")"',
    )
    lines = [f'REPO_ROOT="{tmp_path}"', block, 'echo "${DEPLOY_ROOT}"']
    installed = pathlib.Path("/opt/llm/pyproject.toml").is_file()

    default = _run_driver(tmp_path, lines)
    override = _run_driver(tmp_path, lines, env={"DEPLOY_ROOT": "custom"})

    assert default.stdout.strip() == ("/opt/llm" if installed else str(tmp_path))
    assert override.stdout.strip() == str(tmp_path / "elsewhere" / "custom")
