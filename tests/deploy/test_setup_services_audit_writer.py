"""tests/deploy/test_setup_services_audit_writer.py

Tests for the Audit Writer section of deploy/setup_services.sh, the configuration
copy line and the owner-only backup directory of deploy/deploy.sh (plan `auditwriter001`,
REQ-007; plan `auditops003`, REQ-005).

`setup_services.sh` cannot be sourced as a whole, so the section between the two
`audit-writer` marker comments is extracted into a driver script whose `uv` is a shell
function standing in for the real Writer and its readiness check.
"""

from __future__ import annotations

import os
import pathlib
import stat
import subprocess
import tomllib

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
_SETUP = _REPO_ROOT / "deploy" / "setup_services.sh"
_DEPLOY = _REPO_ROOT / "deploy" / "deploy.sh"
_AUDIT_CONFIG = _REPO_ROOT / "config" / "audit_writer.toml"
_BEGIN = "# --- audit-writer:begin ---"
_END = "# --- audit-writer:end ---"


def _section() -> str:
    text = _SETUP.read_text(encoding="utf-8")
    return text[text.index(_BEGIN) : text.index(_END) + len(_END)]


def _run_section(
    tmp_path: pathlib.Path, *, check_rc: int, start: str = "1", retries: int = 2
) -> subprocess.CompletedProcess[str]:
    """Run the extracted section with a stand-in `uv`."""
    run_dir = tmp_path / "run"
    logs = tmp_path / "logs"
    logs.mkdir(exist_ok=True)
    driver = tmp_path / "driver.sh"
    driver.write_text(
        "\n".join(
            [
                "set -euo pipefail",
                f'REPO_ROOT="{_REPO_ROOT}"',
                f'DEPLOY_SCRIPTS="{_REPO_ROOT / "scripts"}"',
                f'DEPLOY_LOGS="{logs}"',
                f'DEPLOY_RUN="{run_dir}"',
                f'AUDIT_WRITER_START="{start}"',
                f"LLM_HEALTH_RETRIES={retries}",
                "LLM_HEALTH_INTERVAL=0",
                "UV_PROD_FLAGS=(--frozen --no-dev)",
                "uv() {",
                '    if [[ "$*" == *"--check"* ]]; then return '
                + str(check_rc)
                + "; fi",
                "    sleep 30",
                "}",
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
    def test_writer_section_precedes_the_event_bus_start(self) -> None:
        text = _SETUP.read_text(encoding="utf-8")
        assert text.index(_BEGIN) < text.index("python -m eventbus.app")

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
        # `deploy.sh` does not read the configuration, so the two must state the same path.
        assert (
            declared
            == tomllib.loads(_AUDIT_CONFIG.read_text(encoding="utf-8"))["backup_dir"]
        )
        assert 'mkdir -p "${DEPLOY_BACKUP}"' in text
        assert 'chmod 700 "${DEPLOY_BACKUP}"' in text

    def test_only_the_exact_value_zero_skips_the_section(self) -> None:
        section = _section()
        assert 'if [ "${AUDIT_WRITER_START}" = "0" ]; then' in section


class TestBehavior:
    def test_ready_writer_passes_and_the_run_directory_is_owner_only(
        self, tmp_path: pathlib.Path
    ) -> None:
        result = _run_section(tmp_path, check_rc=0)
        assert result.returncode == 0, result.stderr
        assert "Audit Writer: READY" in result.stdout
        assert "SECTION_DONE" in result.stdout
        mode = stat.S_IMODE((tmp_path / "run").stat().st_mode)
        assert mode == 0o700

    def test_failing_check_aborts_with_a_fatal_message(
        self, tmp_path: pathlib.Path
    ) -> None:
        result = _run_section(tmp_path, check_rc=1)
        assert result.returncode == 1
        assert "[FATAL] Audit Writer did not become ready" in result.stderr
        assert "SECTION_DONE" not in result.stdout

    def test_exact_zero_skips_the_section(self, tmp_path: pathlib.Path) -> None:
        result = _run_section(tmp_path, check_rc=1, start="0")
        assert result.returncode == 0
        assert "skipped" in result.stdout
        assert not (tmp_path / "run").exists()

    def test_other_values_do_not_skip(self, tmp_path: pathlib.Path) -> None:
        result = _run_section(tmp_path, check_rc=1, start="false")
        assert result.returncode == 1
