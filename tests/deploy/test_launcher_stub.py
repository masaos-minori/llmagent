"""tests/deploy/test_launcher_stub.py — deploy/launcher_stub.c and its build script.

REQ-001 (dispatch), REQ-002 (missing path), REQ-003 (isolation), REQ-006 (build).
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from agent.http_lifecycle_command_validator import CommandValidator

REPO_ROOT = Path(__file__).resolve().parents[2]
BUILD = REPO_ROOT / "deploy" / "build_launcher_stub.sh"

_DISPATCH = """
import json
import os
import sys


def launch(argv):
    try:
        import planted
    except ImportError:
        planted = None
    print(json.dumps({
        "argv": argv,
        "exe": os.readlink("/proc/self/exe"),
        "path": sys.path,
        "planted": planted is not None,
        "isolated": sys.flags.isolated,
    }))
    return 3
"""


@pytest.fixture(scope="module")
def stub(tmp_path_factory: pytest.TempPathFactory) -> Path:
    stage = tmp_path_factory.mktemp("stage")
    subprocess.run(
        ["bash", str(BUILD)],
        check=True,
        capture_output=True,
        env={**os.environ, "MODULES_STAGE_DIR": str(stage)},
    )
    return stage / "llmagent-stub"


class Root:
    """An install root with one hard-linked program name."""

    def __init__(self, base: Path, stub: Path, name: str = "mcp_git") -> None:
        self.base = base / "root"
        self.bin = self.base / "bin"
        self.bin.mkdir(parents=True)
        self.bin.chmod(0o755)
        # A copy first: hard links across filesystems are not possible.
        source = self.bin / ".stub"
        source.write_bytes(stub.read_bytes())
        source.chmod(0o755)
        self.program = self.bin / name
        os.link(source, self.program)
        self.python = self.base / "venv" / "bin" / "python"
        self.python.parent.mkdir(parents=True)
        self.python.symlink_to(os.path.realpath(sys.executable))
        self.modules = self.base / "modules" / "set1"
        (self.modules / "entrypoints").mkdir(parents=True)
        (self.modules / "entrypoints" / "__init__.py").write_text("")
        (self.modules / "entrypoints" / "dispatch.py").write_text(_DISPATCH)
        (self.base / "modules" / "current").symlink_to("set1")

    def run(
        self, *args: str, cwd: Path | None = None, **env: str
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(self.program), *args],
            capture_output=True,
            text=True,
            check=False,
            cwd=cwd,
            env={"PATH": "/usr/bin:/bin", **env},
        )


@pytest.fixture
def root(tmp_path: Path, stub: Path) -> Root:
    return Root(tmp_path, stub)


def test_runs_the_interpreter_with_the_invocation_path(root: Root) -> None:
    result = root.run("a b", "--x", "")
    assert result.returncode == 3, result.stderr
    seen = json.loads(result.stdout)
    assert seen["argv"] == [str(root.program), "a b", "--x", ""]
    assert seen["exe"] == os.path.realpath(sys.executable)
    assert seen["path"][0] == str(root.modules)
    assert seen["isolated"] == 1


def test_path_and_working_directory_of_the_caller_are_ignored(
    root: Root, tmp_path: Path
) -> None:
    planted = tmp_path / "planted"
    planted.mkdir()
    (planted / "planted.py").write_text("")
    result = root.run(cwd=planted, PYTHONPATH=str(planted), PYTHONHOME="/nonexistent")
    assert result.returncode == 3, result.stderr
    assert json.loads(result.stdout)["planted"] is False


def test_missing_interpreter(root: Root) -> None:
    root.python.unlink()
    result = root.run()
    assert result.returncode == 127
    assert str(root.python) in result.stderr


def test_missing_module_directory(root: Root) -> None:
    current = root.base / "modules" / "current"
    current.unlink()
    result = root.run()
    assert result.returncode == 127
    assert str(current) in result.stderr

    current.write_text("not a directory")
    assert root.run().returncode == 127


def test_strict_command_validation_accepts_a_hard_linked_name(
    root: Root, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LLMAGENT_COMMAND_MODE", raising=False)
    monkeypatch.setenv("LLMAGENT_BINARY_DIR", str(root.bin))
    path, _ = CommandValidator().validate("git", str(root.program))
    assert path == str(root.program)


def test_build_records_the_stub_info(stub: Path) -> None:
    info = json.loads((stub.parent / "llmagent-stub.build-info.json").read_text())
    assert info["module"] == "launcher_stub"
    assert info["sha256"] == hashlib.sha256(stub.read_bytes()).hexdigest()


def test_build_refuses_a_stage_under_opt_llm() -> None:
    result = subprocess.run(
        ["bash", str(BUILD)],
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "MODULES_STAGE_DIR": "/opt/llm/x"},
    )
    assert result.returncode == 1
    assert "/opt/llm" in result.stderr
