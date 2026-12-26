"""tests/deploy/test_deploy_module_layout.py — deploy.sh runs the staged module set.

REQ-002 (AC-2): the script checks the stage, copies configuration, provisions the
runtime venv, swaps the set, and records the revision, in that order; a failing
check or provision leaves `modules/current` unchanged. A copy of the real script
runs inside a synthetic repository under `tmp_path` (it derives `REPO_ROOT` from
its own location); the provision script and `uv` are fakes in that repository.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tools import _module_set, manage_binaries

REPO_ROOT = Path(__file__).resolve().parents[2]
PACKAGES = ("alpha", "beta")
SUFFIX = ".cpython-314-x86_64-linux-gnu.so"
CONFIG_TOMLS = (
    "agent.toml",
    "tool_catalog.toml",
    "web_search_mcp_server.toml",
    "github_mcp_server.toml",
    "file_read_mcp_server.toml",
    "file_write_mcp_server.toml",
    "file_delete_mcp_server.toml",
    "shell_mcp_server.toml",
    "rag_pipeline_mcp_server.toml",
    "cicd_mcp_server.toml",
    "mdq_mcp_server.toml",
    "git_mcp_server.toml",
    "audit_writer.toml",
    "crawler.toml",
    "chunk_splitter.toml",
    "ingester.toml",
    "eventbus.toml",
)


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
        check=True,
        capture_output=True,
    )


class Layout:
    """A synthetic repository, a staged module set, and an empty install root."""

    def __init__(self, base: Path) -> None:
        self.repo, self.stage, self.root = base / "repo", base / "stage", base / "root"
        self.uv_dir = base / "uvbin"
        self._build_repo()
        self.stage.mkdir()
        self.build_stage("v1")

    def _build_repo(self) -> None:
        self.repo.mkdir()
        for name in PACKAGES:
            self.write(f"scripts/{name}/__init__.py", "")
        self.write("scripts/alpha/schema.sql", "schema\n")
        self.write("pyproject.toml", '[project]\nname = "t"\n')
        self.write("uv.lock", "lock\n")
        self.write(".python-version", "3.14\n")
        self.write("config/workflows/default.json", '{"stages": []}\n')
        for name in CONFIG_TOMLS:
            self.write(f"config/{name}", "# t\n")
        self.write("registry/tools.json", "{}\n")
        self.write("schemas/event.json", "{}\n")
        # The real deploy script and the real module tools run from the synthetic
        # repository; only the provision step is replaced by a marker script.
        deploy = self.repo / "deploy"
        deploy.mkdir()
        shutil.copy(REPO_ROOT / "deploy" / "deploy.sh", deploy / "deploy.sh")
        self.write("deploy/start_agent.sh", "#!/bin/bash\n")
        self.write(
            "deploy/provision_runtime_venv.sh",
            "#!/bin/bash\n"
            'if [[ "${PROVISION_FAIL:-0}" == "1" ]]; then\n'
            '  echo "[FATAL] provision fails on purpose" >&2\n'
            "  exit 1\n"
            "fi\n"
            'if [[ ! -e "${LLMAGENT_ROOT}/modules" ]]; then absent=yes; else '
            "absent=no; fi\n"
            'if [[ ! -e "${LLMAGENT_ROOT}/DEPLOYED_REV" ]]; then norev=yes; '
            "else norev=no; fi\n"
            'printf "modules_absent=%s deployed_rev_absent=%s\\n" "$absent" '
            '"$norev" > "${LLMAGENT_ROOT}/.provisioned"\n',
        )
        tools_dir = self.repo / "tools"
        tools_dir.mkdir()
        for name in ("manage_binaries.py", "_module_set.py", "_tool_common.py"):
            shutil.copy(REPO_ROOT / "tools" / name, tools_dir / name)
        self.uv_dir.mkdir()
        log = self.uv_dir / "uv.log"
        (self.uv_dir / "uv").write_text(f'#!/bin/bash\necho "$*" >> "{log}"\nexit 0\n')
        (self.uv_dir / "uv").chmod(0o755)
        _git(self.repo, "init", "-q")
        self.commit()

    def write(self, path: str, text: str) -> None:
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def commit(self) -> None:
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-q", "-m", "c")

    def build_stage(self, version: str) -> None:
        artifacts = [(f"{n}{SUFFIX}", n) for n in PACKAGES]
        artifacts.append(("llmagent-stub", "launcher_stub"))
        for filename, module in artifacts:
            path = self.stage / filename
            path.write_bytes(b"\x7fELF" + f"{module} {version}".encode())
            path.chmod(0o755)
            manage_binaries.write_info(path, module, self.repo)
        (self.stage / "alpha").mkdir(exist_ok=True)
        (self.stage / "alpha" / "schema.sql").write_text(version)

    def deploy(self, **extra_env: str) -> subprocess.CompletedProcess[str]:
        env = {
            **os.environ,
            "PATH": f"{self.uv_dir}:/usr/bin:/bin",
            "LLMAGENT_ROOT": str(self.root),
            "MODULES_STAGE_DIR": str(self.stage),
        }
        env.update(extra_env)
        return subprocess.run(
            ["bash", str(self.repo / "deploy" / "deploy.sh")],
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
            check=False,
        )

    def current(self) -> Path:
        return (self.root / "modules" / "current").resolve()

    def sets(self) -> list[str]:
        modules = self.root / "modules"
        return sorted(
            p.name
            for p in modules.iterdir()
            if not p.is_symlink() and not p.name.startswith(".")
        )


@pytest.fixture
def layout(tmp_path: Path) -> Layout:
    return Layout(tmp_path)


def test_a_successful_deploy_provisions_swaps_and_records(layout: Layout) -> None:
    result = layout.deploy()
    assert result.returncode == 0, result.stderr
    current = layout.current()
    for name in PACKAGES:
        assert (current / f"{name}{SUFFIX}").is_file()
    for name in _module_set.PROGRAM_NAMES:
        assert os.path.samefile(layout.root / "bin" / name, current / "llmagent-stub")
    record = json.loads((layout.root / "DEPLOYED_REV").read_text(encoding="utf-8"))
    assert record["module_set"]["id"] == current.name
    # The provision marker proves the venv step ran before the swap and the record.
    marker = (layout.root / ".provisioned").read_text(encoding="utf-8")
    assert "modules_absent=yes" in marker
    assert "deployed_rev_absent=yes" in marker
    uv_log = (layout.uv_dir / "uv.log").read_text(encoding="utf-8")
    assert "agent.workflow.validate" in uv_log
    out = result.stdout
    order = [
        out.index("--- staged module set check ---"),
        out.index("--- runtime venv →"),
        out.index("--- module set swap ---"),
        out.index("--- deployed revision →"),
    ]
    assert order == sorted(order)


def test_a_stale_stage_stops_the_deploy_before_any_write(layout: Layout) -> None:
    layout.write("scripts/beta/new.py", "X = 1\n")
    layout.commit()
    result = layout.deploy()
    assert result.returncode != 0
    assert "staged module check failed" in result.stderr
    assert "deploy/build_modules.sh" in result.stderr
    assert "deploy/build_launcher_stub.sh" in result.stderr
    assert not (layout.root / "modules").exists()
    assert not (layout.root / "config").exists()
    assert not (layout.root / ".provisioned").exists()
    assert not (layout.root / "DEPLOYED_REV").exists()


def test_a_failing_provision_leaves_the_module_set_unchanged(layout: Layout) -> None:
    assert layout.deploy().returncode == 0
    installed = layout.sets()
    layout.build_stage("v2")  # a newer staged set is waiting
    result = layout.deploy(PROVISION_FAIL="1")
    assert result.returncode != 0
    assert (layout.root / "config" / "agent.toml").is_file()  # copies happened
    assert layout.sets() == installed
    assert layout.current() == layout.root / "modules" / installed[0]
    record = json.loads((layout.root / "DEPLOYED_REV").read_text(encoding="utf-8"))
    assert record["module_set"]["id"] == installed[0]
