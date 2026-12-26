"""tests/tools/test_module_set.py — the module set handled by manage_binaries --modules.

REQ-001 (freshness), REQ-002 (switch), REQ-003 (rollback), REQ-004 (record).
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from tools import _module_set, manage_binaries

PACKAGES = ("alpha", "beta")
SUFFIX = ".cpython-314-x86_64-linux-gnu.so"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
        check=True,
        capture_output=True,
    )


class World:
    """A repository with two packages, a staged set, and an install root."""

    def __init__(self, base: Path) -> None:
        self.repo, self.stage, self.root = base / "repo", base / "stage", base / "root"
        for name in PACKAGES:
            self.write(f"scripts/{name}/__init__.py", "")
        self.write("uv.lock", "lock\n")
        _git(self.repo, "init", "-q")
        self.commit()
        self.stage.mkdir()
        self.build("v1")

    def write(self, path: str, text: str) -> None:
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def commit(self) -> None:
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-q", "-m", "c")

    def build(self, version: str, names: tuple[str, ...] = PACKAGES) -> None:
        artifacts = [(f"{n}{SUFFIX}", n) for n in names]
        artifacts.append(("llmagent-stub", "launcher_stub"))
        for filename, module in artifacts:
            path = self.stage / filename
            path.write_bytes(b"\x7fELF" + f"{module} {version}".encode())
            path.chmod(0o755)
            manage_binaries.write_info(path, module, self.repo)
        (self.stage / "alpha").mkdir(exist_ok=True)
        (self.stage / "alpha" / "schema.sql").write_text(version)

    def run(self, command: str, *extra: str) -> int:
        stage = ["--stage-dir", str(self.stage)] if command == "swap" else []
        return manage_binaries.main(
            [command, "--modules", "--root", str(self.root), "--repo", str(self.repo)]
            + stage
            + list(extra)
        )

    def check_staged(self, *extra: str) -> int:
        return manage_binaries.main(
            [
                "check",
                "--modules",
                "--stage-dir",
                str(self.stage),
                "--repo",
                str(self.repo),
            ]
            + list(extra)
        )

    def staged_results(self) -> dict[str, tuple[str, str]]:
        rev = manage_binaries._resolve_rev("auto", self.repo)
        return _module_set.check_staged(self.stage, rev, self.repo)

    def current(self) -> Path:
        return (self.root / "modules" / "current").resolve()

    def sets(self) -> list[str]:
        modules = self.root / "modules"
        return sorted(
            p.name
            for p in modules.iterdir()
            if not p.is_symlink() and not p.name.startswith(".")
        )

    def onefile(self, *names: str) -> None:
        (self.root / "bin").mkdir(parents=True)
        for name in names:
            (self.root / "bin" / name).write_bytes(b"\x7fELFonefile " + name.encode())
            (self.root / "bin" / name).chmod(0o755)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def _snapshot(directory: Path) -> dict[str, bytes]:
    return {
        str(p.relative_to(directory)): p.read_bytes()
        for p in directory.rglob("*")
        if p.is_file()
    }


def test_swap_installs_the_set_and_links_every_program(world: World) -> None:
    assert world.run("swap") == 0
    current = world.current()
    assert (current / "alpha" / "schema.sql").read_text() == "v1"
    for name in _module_set.PROGRAM_NAMES:
        assert os.path.samefile(world.root / "bin" / name, current / "llmagent-stub")
    assert world.run("check", "--strict") == 0
    assert world.run("swap") == 0
    assert world.sets() == [current.name]


def test_only_the_changed_package_is_stale(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    assert world.run("swap") == 0
    world.write("scripts/beta/new.py", "X = 1\n")
    world.commit()
    capsys.readouterr()
    assert world.run("check", "--list-stale") == 0
    assert capsys.readouterr().out.strip() == "beta"
    assert world.run("check") == 0
    assert world.run("check", "--strict") == 1


@pytest.mark.parametrize("damage", ["missing", "changed", "name"])
def test_check_fails_on_a_damaged_install(world: World, damage: str) -> None:
    assert world.run("swap") == 0
    if damage == "missing":
        (world.current() / f"alpha{SUFFIX}").unlink()
    elif damage == "changed":
        (world.current() / f"alpha{SUFFIX}").write_bytes(b"\x7fELFother")
    else:
        (world.root / "bin" / "agent").unlink()
    assert world.run("check") == 1


def test_an_incomplete_stage_changes_nothing(world: World) -> None:
    assert world.run("swap") == 0
    before = world.current()
    world.build("v2")
    (world.stage / f"beta{SUFFIX}").unlink()
    assert world.run("swap") == 1
    assert world.current() == before
    assert world.sets() == [before.name]


def test_previous_set_stays_byte_identical_and_older_sets_go(world: World) -> None:
    assert world.run("swap") == 0
    first = world.current()
    files = _snapshot(first)
    world.build("v2")
    assert world.run("swap") == 0
    second = world.current()
    assert _snapshot(first) == files
    assert os.path.samefile(world.root / "bin" / "agent", second / "llmagent-stub")
    world.build("v3")
    assert world.run("swap") == 0
    assert world.sets() == sorted([second.name, world.current().name])


def test_rollback_restores_the_previous_set(world: World) -> None:
    assert world.run("swap") == 0
    first = world.current()
    world.build("v2")
    assert world.run("swap") == 0
    assert world.run("rollback") == 0
    assert world.current() == first
    assert os.path.samefile(world.root / "bin" / "agent", first / "llmagent-stub")


def test_rollback_of_the_first_swap_restores_the_onefile_files(world: World) -> None:
    world.onefile("agent", "mcp_git")
    assert world.run("swap") == 0
    assert (world.root / "bin.onefile" / "agent").is_file()
    assert world.run("rollback") == 0
    assert (world.root / "bin" / "agent").read_bytes().endswith(b"onefile agent")
    assert not (world.root / "bin" / "llmctl").exists()
    assert not (world.root / "modules" / "current").is_symlink()
    assert world.run("rollback") == 1
    assert world.run("swap") == 0
    assert (world.root / "bin.onefile" / "agent").read_bytes().endswith(b"agent")


@pytest.mark.parametrize("swaps", [0, 1])
def test_a_failed_link_restores_the_state(
    world: World, monkeypatch: pytest.MonkeyPatch, swaps: int
) -> None:
    world.onefile("agent")
    if swaps:
        assert world.run("swap") == 0
        world.build("v2")
    before = _snapshot(world.root / "bin")
    target = world.root / "modules" / "current"
    was = target.resolve()
    real_link, calls = os.link, []

    def failing_link(source: Path, destination: Path) -> None:
        calls.append(destination)
        if len(calls) == 3:
            raise OSError("boom")
        real_link(source, destination)

    monkeypatch.setattr(_module_set.os, "link", failing_link)
    assert world.run("swap") == 1
    assert target.resolve() == was
    assert _snapshot(world.root / "bin") == before


def test_revision_records_the_module_set(world: World) -> None:
    assert world.run("swap") == 0
    args = ["record-revision", "--root", str(world.root), "--repo", str(world.repo)]
    assert manage_binaries.main(args) == 0
    data = json.loads((world.root / "DEPLOYED_REV").read_text())
    assert data["module_set"]["id"] == world.current().name
    assert set(data["module_set"]["source_commits"]) == {*PACKAGES, "launcher_stub"}
    assert data["binaries"] == {}


def test_missing_options_are_usage_errors(tmp_path: Path) -> None:
    assert manage_binaries.main(["rollback", "--modules"]) == 2
    assert manage_binaries.main(["rollback"]) == 2


class Killed(BaseException):
    """Stands for a killed process: no handler of the tool catches it."""


def _kill_at(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    def die(*_args: object) -> None:
        raise Killed

    monkeypatch.setattr(_module_set, name, die)


def test_a_leftover_temporary_link_is_not_written_into(world: World) -> None:
    world.onefile("agent")
    assert world.run("swap") == 0
    stub = world.current() / "llmagent-stub"
    content = stub.read_bytes()
    os.link(stub, world.root / "bin" / "agent.new")
    assert world.run("rollback") == 0
    assert stub.read_bytes() == content


def test_an_interrupted_switch_keeps_the_replaced_set(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert world.run("swap") == 0
    first = world.current()
    world.build("v2")
    with monkeypatch.context() as patch:
        _kill_at(patch, "_link_names")
        with pytest.raises(Killed):
            world.run("swap")
    assert world.run("swap") == 0
    assert (world.root / "modules" / "previous").resolve() == first
    assert world.run("check") == 0


def test_an_interrupted_rollback_to_the_saved_files_runs_again(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.onefile("agent")
    assert world.run("swap") == 0
    with monkeypatch.context() as patch:
        _kill_at(patch, "_replace_files")
        with pytest.raises(Killed):
            world.run("rollback")
    assert world.run("rollback") == 0
    assert (world.root / "bin" / "agent").read_bytes().endswith(b"onefile agent")


@pytest.mark.parametrize("damage", ["writable", "symlink", "data"])
def test_check_reports_an_untrusted_install(world: World, damage: str) -> None:
    assert world.run("swap") == 0
    if damage == "writable":
        (world.root / "bin").chmod(0o777)
    elif damage == "symlink":
        (world.root / "bin" / "agent").unlink()
        (world.root / "bin" / "agent").symlink_to("../modules/current/llmagent-stub")
    else:
        (world.current() / "alpha" / "schema.sql").write_text("changed")
    assert world.run("check") == 1


def test_an_identical_rebuild_refreshes_the_build_info(world: World) -> None:
    assert world.run("swap") == 0
    world.write("uv.lock", "other\n")
    world.commit()
    assert world.run("check", "--strict") == 1
    world.build("v1")
    assert world.run("swap") == 0
    assert world.run("check", "--strict") == 0


def test_a_reused_set_is_verified_first(world: World) -> None:
    assert world.run("swap") == 0
    first = world.current()
    world.build("v2")
    assert world.run("swap") == 0
    second = world.current()
    (first / "alpha" / "schema.sql").write_text("changed")
    world.build("v1")
    assert world.run("swap") == 1
    assert world.current() == second


def test_files_placed_over_a_module_set_are_not_lost(world: World) -> None:
    world.onefile("agent")
    assert world.run("swap") == 0
    (world.root / "bin" / "agent").unlink()
    newer = world.root / "bin" / "agent"
    newer.write_bytes(b"\x7fELFnewer")
    newer.chmod(0o755)
    assert world.run("swap") == 1
    assert newer.read_bytes() == b"\x7fELFnewer"
    stage = world.stage.parent / "onefile"
    stage.mkdir()
    (stage / "agent").write_bytes(b"\x7fELFother")
    (stage / "agent").chmod(0o755)
    args = ["swap", "--stage-dir", str(stage), "--bin-dir", str(world.root / "bin")]
    assert manage_binaries.main(args) == 1


def test_a_damaged_saved_file_is_not_restored(world: World) -> None:
    world.onefile("agent")
    assert world.run("swap") == 0
    (world.root / "bin.onefile" / "agent").write_bytes(b"")
    assert world.run("rollback") == 1
    assert world.current().is_dir()


def test_a_stage_without_a_package_data_file_is_refused(world: World) -> None:
    world.write("scripts/alpha/schema.sql", "x")
    world.commit()
    (world.stage / "alpha" / "schema.sql").unlink()
    assert world.run("swap") == 1


def test_a_matching_stage_passes_the_staged_check(world: World) -> None:
    results = world.staged_results()
    assert set(results) == {*PACKAGES, "llmagent-stub"}
    assert all(status == "ok" for status, _ in results.values())
    assert world.check_staged("--strict") == 0


def test_the_staged_check_marks_a_changed_package_stale(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    world.write("scripts/beta/new.py", "X = 1\n")
    world.commit()
    status, detail = world.staged_results()["beta"]
    assert status == "stale" and "scripts/beta/" in detail
    capsys.readouterr()
    assert world.check_staged("--strict") == 1
    assert "beta: stale" in capsys.readouterr().out
    assert world.check_staged() == 0  # stale only warns without --strict


def test_the_staged_check_marks_a_dirty_build_stale(world: World) -> None:
    world.write("scripts/alpha/__init__.py", "# dirty\n")  # uncommitted at build time
    world.build("v2")
    assert world.staged_results()["alpha"] == (
        "stale",
        "built from a dirty working tree",
    )


@pytest.mark.parametrize(
    ("damage", "name", "status", "detail"),
    [
        ("missing", "beta", "invalid", "expected one file, found 0"),
        (
            "changed",
            "alpha",
            "mismatch",
            "checksum differs from the recorded build info",
        ),
        ("stub", "llmagent-stub", "invalid", "not executable"),
    ],
)
def test_the_staged_check_fails_on_a_damaged_stage(
    world: World, damage: str, name: str, status: str, detail: str
) -> None:
    if damage == "missing":
        (world.stage / f"beta{SUFFIX}").unlink()
    elif damage == "changed":
        (world.stage / f"alpha{SUFFIX}").write_bytes(b"\x7fELFother")
    else:
        (world.stage / "llmagent-stub").chmod(0o644)
    assert world.staged_results()[name] == (status, detail)
    assert world.check_staged() == 1  # integrity failures fail even without --strict


def test_the_staged_check_reports_missing_package_data(world: World) -> None:
    world.write("scripts/alpha/schema.sql", "x")
    world.commit()
    (world.stage / "alpha" / "schema.sql").unlink()
    problems = {k: v for k, v in world.staged_results().items() if "schema.sql" in k}
    assert problems
    assert all(status == "invalid" for status, _ in problems.values())
    assert world.check_staged() == 1


def test_the_staged_check_lists_rebuildable_members(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    world.write("scripts/beta/new.py", "X = 1\n")
    world.commit()
    capsys.readouterr()
    assert world.check_staged("--list-stale") == 0
    assert capsys.readouterr().out.strip() == "beta"


def test_module_check_needs_exactly_one_of_root_and_stage_dir(world: World) -> None:
    base = ["check", "--modules", "--repo", str(world.repo)]
    assert manage_binaries.main(base) == 2
    both = base + ["--root", str(world.root), "--stage-dir", str(world.stage)]
    assert manage_binaries.main(both) == 2
