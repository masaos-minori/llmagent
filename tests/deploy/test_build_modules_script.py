"""tests/deploy/test_build_modules_script.py — deploy/build_modules.sh with a stubbed uv.

REQ-004 (one build per package), REQ-005 (skip unchanged), REQ-006 (smoke check).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "deploy" / "build_modules.sh"
PACKAGES = ("alpha", "beta")
SUFFIX = ".cpython-314-x86_64-linux-gnu.so"

_STUB_UV = r"""#!/bin/sh
echo "$*" >> "$STUB_LOG"
case "$*" in
  *"python find"*|*"python dir"*|sync*) exit 0 ;;
  *--version*) echo "4.2.2"; exit 0 ;;
  *" --module "*)
    out=""; pkg=""
    for a in "$@"; do
      case "$a" in
        --output-dir=*) out="${a#--output-dir=}" ;;
        --include-package=*) pkg="${a#--include-package=}" ;;
      esac
    done
    case ",${FAIL_PKGS:-}," in *",$pkg,"*) exit 1 ;; esac
    echo "$pkg $(date +%s%N)" > "$out/$pkg.cpython-314-x86_64-linux-gnu.so"
    exit 0 ;;
  *" -I -c "*)
    echo "config=${LLMAGENT_CONFIG_DIR:-}" >> "$STUB_LOG"
    [ -z "${SMOKE_FAIL:-}" ] || exit 1; exit 0 ;;
esac
exit 0
"""


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
        check=True,
        capture_output=True,
    )


class Build:
    """A temporary source tree and a stub `uv`."""

    def __init__(self, root: Path) -> None:
        self.source = root / "src"
        self.stage = root / "stage"
        self.log = root / "uv.log"
        self.home = root
        stub = root / "bin"
        stub.mkdir()
        (stub / "uv").write_text(_STUB_UV, encoding="utf-8")
        (stub / "uv").chmod(0o755)
        self.path = f"{stub}:/usr/bin:/bin"
        for name in PACKAGES:
            package = self.source / "scripts" / name
            package.mkdir(parents=True)
            (package / "__init__.py").write_text("", encoding="utf-8")
        (self.source / "uv.lock").write_text("lock\n", encoding="utf-8")
        _git(self.source, "init", "-q")
        self.commit()

    def commit(self) -> None:
        _git(self.source, "add", "-A")
        _git(self.source, "commit", "-q", "-m", "c")

    def run(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        self.log.write_text("", encoding="utf-8")
        return subprocess.run(
            ["bash", str(SCRIPT), *args],
            capture_output=True,
            text=True,
            check=False,
            env={
                "PATH": self.path,
                "HOME": str(self.home),
                "CCACHE_DISABLE": "1",
                "UV_PYTHON": sys.executable,
                "SOURCE_ROOT": str(self.source),
                "MODULES_STAGE_DIR": str(self.stage),
                "STUB_LOG": str(self.log),
                **env,
            },
        )

    def built(self) -> list[str]:
        return re.findall(r"--include-package=(\w+)", self.log.read_text())


@pytest.fixture
def build(tmp_path: Path) -> Build:
    return Build(tmp_path)


def test_one_build_per_package_into_the_staging_directory(build: Build) -> None:
    result = build.run()
    assert result.returncode == 0, result.stderr
    assert build.built() == list(PACKAGES)
    for name in PACKAGES:
        assert (build.stage / f"{name}{SUFFIX}").is_file()
        assert (build.stage / f"{name}{SUFFIX}.build-info.json").is_file()
    assert re.search(r"built 2, skipped 0, wall time \d+ s", result.stdout)
    assert not (build.stage / ".work").exists()
    log = build.log.read_text()
    assert log.index("sync --frozen --no-dev --group build") < log.index("--version")
    assert not list((build.source / "scripts").rglob("*.so"))
    assert f"config={build.source / 'config'}" in log


def test_unchanged_packages_are_skipped_and_changes_rebuild(build: Build) -> None:
    assert build.run().returncode == 0
    assert "built 0, skipped 2" in build.run().stdout
    assert build.built() == []

    (build.source / "scripts" / "beta" / "__init__.py").write_text("X = 1\n")
    build.commit()
    assert build.run().returncode == 0
    assert build.built() == ["beta"]

    (build.source / "scripts" / "alpha" / "new.py").write_text("Y = 1\n")
    assert build.run().returncode == 0
    assert build.built() == ["alpha"]
    assert build.run().returncode == 0
    assert build.built() == ["alpha"], "a dirty package never matches its stamp"


def test_a_changed_lock_and_force_rebuild_everything(build: Build) -> None:
    assert build.run().returncode == 0
    (build.source / "uv.lock").write_text("other\n")
    assert build.run().returncode == 0
    assert build.built() == list(PACKAGES)
    assert build.run("--force").returncode == 0
    assert build.built() == list(PACKAGES)


def test_data_files_are_copied_beside_the_modules(build: Build) -> None:
    package = build.source / "scripts" / "alpha"
    (package / "schema.sql").write_text("CREATE TABLE t (x);\n")
    (package / "README.md").write_text("doc\n")
    build.commit()
    assert build.run().returncode == 0
    assert (build.stage / "alpha" / "schema.sql").is_file()
    assert not (build.stage / "alpha" / "README.md").exists()
    assert not (build.stage / "alpha" / "__init__.py").exists()

    (package / "schema.sql").unlink()
    build.commit()
    assert build.run().returncode == 0
    assert not (build.stage / "alpha" / "schema.sql").exists()


def test_named_packages_only_and_unknown_name(build: Build) -> None:
    assert build.run("beta").returncode == 0
    assert build.built() == ["beta"]
    result = build.run("nope")
    assert result.returncode == 2
    assert "not a package" in result.stderr


def test_a_failing_build_stops_and_keeps_the_previous_module(build: Build) -> None:
    assert build.run().returncode == 0
    previous = (build.stage / f"alpha{SUFFIX}").read_bytes()
    result = build.run("--force", FAIL_PKGS="alpha")
    assert result.returncode == 1
    assert "build failed for package alpha" in result.stderr
    assert (build.stage / f"alpha{SUFFIX}").read_bytes() == previous


def test_a_failing_smoke_check_fails_the_build(build: Build) -> None:
    result = build.run(SMOKE_FAIL="1")
    assert result.returncode == 1
    assert "smoke check failed" in result.stderr


def test_a_staging_directory_under_opt_llm_is_refused(build: Build) -> None:
    result = build.run(MODULES_STAGE_DIR="/opt/llm/x")
    assert result.returncode == 1
    assert "/opt/llm" in result.stderr
    assert build.log.read_text() == ""


def _smoke(
    stage: Path, scripts: Path, *names: str, config: Path | None = None
) -> subprocess.CompletedProcess[str]:
    code = re.search(r"<<'SMOKE_PY'\n(.*?)\nSMOKE_PY\n", SCRIPT.read_text(), re.DOTALL)
    assert code is not None
    return subprocess.run(
        [sys.executable, "-I", "-c", code[1], str(stage), str(scripts), *names],
        capture_output=True,
        text=True,
        check=False,
        env={} if config is None else {"LLMAGENT_CONFIG_DIR": str(config)},
    )


def _package(root: Path, name: str, **modules: str) -> None:
    (root / name).mkdir(parents=True)
    (root / name / "__init__.py").write_text("", encoding="utf-8")
    for module, body in modules.items():
        (root / name / f"{module}.py").write_text(body, encoding="utf-8")


@pytest.mark.parametrize(
    ("failures", "missing_from_stage", "code"),
    [([], False, 0), (["mod: boom"], False, 1), ([], True, 1)],
)
def test_smoke_check(
    tmp_path: Path, failures: list[str], missing_from_stage: bool, code: int
) -> None:
    stage, scripts = tmp_path / "stage", tmp_path / "scripts"
    _package(
        stage,
        "entrypoints",
        dispatch=f"def check_imports():\n    return {failures!r}\n",
    )
    scripts.mkdir()
    _package(scripts if missing_from_stage else stage, "smokepkg_only")
    result = _smoke(stage, scripts, "smokepkg_only")
    assert result.returncode == code, result.stderr


def test_smoke_check_supplies_unset_config_variables(tmp_path: Path) -> None:
    config = tmp_path / "config"
    config.mkdir()
    (config / "server.toml").write_text('token = "${ENV:SMOKE_TOKEN}"\n')
    stage, scripts = tmp_path / "stage", tmp_path / "scripts"
    scripts.mkdir()
    check = (
        "import os\n\ndef check_imports():\n"
        "    return [] if os.environ.get('SMOKE_TOKEN') else ['no token']\n"
    )
    _package(stage, "entrypoints", dispatch=check)
    result = _smoke(stage, scripts, config=config)
    assert result.returncode == 0, result.stderr
