"""tests/deploy/test_provision_runtime_venv.py — deploy/provision_runtime_venv.sh.

REQ-005: the interpreter and the locked runtime packages under the root.
"""

from __future__ import annotations

import stat
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "deploy" / "provision_runtime_venv.sh"
VERSION = f"{sys.version_info.major}.{sys.version_info.minor}"

_STUB_UV = r"""#!/bin/sh
echo "$* |env=${UV_PROJECT_ENVIRONMENT:-} link=${UV_LINK_MODE:-} pydir=${UV_PYTHON_INSTALL_DIR:-}" >> "$STUB_LOG"
case "$1 $2" in
  "python install") mkdir -p "$UV_PYTHON_INSTALL_DIR/cp/bin"
    ln -sf "$REAL_PY" "$UV_PYTHON_INSTALL_DIR/cp/bin/python3" ;;
  "python find") echo "${FOUND_PY:-$UV_PYTHON_INSTALL_DIR/cp/bin/python3}" ;;
  "sync --frozen")
    "$REAL_PY" -m venv --without-pip "$UV_PROJECT_ENVIRONMENT"
    chmod g+w "$UV_PROJECT_ENVIRONMENT/bin"
    if [ -n "${EXTRA_DIST:-}" ]; then
      info=$(echo "$UV_PROJECT_ENVIRONMENT"/lib/python*/site-packages)/$EXTRA_DIST-1.dist-info
      mkdir -p "$info"
      printf 'Name: %s\nVersion: 1\n' "$EXTRA_DIST" > "$info/METADATA"
    fi ;;
  "export --frozen") printf 'some-package==1.0 ; python_version > "3"\n' ;;
esac
exit 0
"""


class Provision:
    def __init__(self, base: Path, version: str = VERSION) -> None:
        self.base = base
        self.root = base / "root"
        self.log = base / "uv.log"
        self.source = base / "src"
        self.source.mkdir()
        (self.source / ".python-version").write_text(f"{version}\n")
        stub = base / "bin"
        stub.mkdir()
        (stub / "uv").write_text(_STUB_UV)
        (stub / "uv").chmod(0o755)
        self.path = f"{stub}:/usr/bin:/bin"

    def run(self, **env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(SCRIPT)],
            capture_output=True,
            text=True,
            check=False,
            env={
                "PATH": self.path,
                "HOME": str(self.base),
                "LLMAGENT_ROOT": str(self.root),
                "SOURCE_ROOT": str(self.source),
                "STUB_LOG": str(self.log),
                "REAL_PY": sys.executable,
                **env,
            },
        )


def test_provisions_the_interpreter_and_the_locked_packages(tmp_path: Path) -> None:
    provision = Provision(tmp_path)
    result = provision.run(EXTRA_DIST="some_package")
    assert result.returncode == 0, result.stderr
    calls = provision.log.read_text().splitlines()
    assert [c.split()[0] + " " + c.split()[1] for c in calls] == [
        "python install",
        "python find",
        "sync --frozen",
        "export --frozen",
    ]
    root = provision.root
    assert f"pydir={root / 'python'}" in calls[0]
    assert "--no-dev --no-install-project" in calls[2]
    assert f"env={root / 'venv.new'} link=copy" in calls[2]
    assert not (root / "venv" / "bin").stat().st_mode & (stat.S_IWGRP | stat.S_IWOTH)


@pytest.mark.parametrize(
    ("version", "env", "message"),
    [
        ("2.7", {}, "differs from .python-version"),
        (VERSION, {"EXTRA_DIST": "pytest"}, "outside the locked runtime set: pytest"),
        (VERSION, {"FOUND_PY": "/usr/bin/python3"}, "is not under"),
    ],
)
def test_provisioning_fails(
    tmp_path: Path, version: str, env: dict[str, str], message: str
) -> None:
    result = Provision(tmp_path, version).run(**env)
    assert result.returncode != 0
    assert message in result.stderr


def test_a_rerun_drops_files_planted_in_the_venv(tmp_path: Path) -> None:
    provision = Provision(tmp_path)
    assert provision.run().returncode == 0
    planted = provision.root / "venv" / "planted.pth"
    planted.write_text("import os\n")
    assert provision.run().returncode == 0
    assert not planted.exists()
    assert not (provision.root / "venv.new").exists()
    assert not (provision.root / "venv.old").exists()


def test_a_failed_check_keeps_the_current_venv(tmp_path: Path) -> None:
    provision = Provision(tmp_path)
    assert provision.run().returncode == 0
    marker = provision.root / "venv" / "marker"
    marker.write_text("kept")
    assert provision.run(EXTRA_DIST="pytest").returncode != 0
    assert marker.read_text() == "kept"
    assert not (provision.root / "venv.new").exists()


def test_the_install_root_is_not_group_writable(tmp_path: Path) -> None:
    provision = Provision(tmp_path)
    provision.root.mkdir()
    provision.root.chmod(0o775)
    assert provision.run().returncode == 0
    assert not provision.root.stat().st_mode & (stat.S_IWGRP | stat.S_IWOTH)
