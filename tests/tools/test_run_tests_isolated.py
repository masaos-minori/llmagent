"""tests/tools/test_run_tests_isolated.py
Tests for tools/run_tests_isolated.py (Plan 20261212-211633, REQ-001..REQ-007).

Covers the Plan's validation groups over fixed sample data with an injected fake
runner (no real namespace, no mount, no network): the capability probe, the
already-isolated path when `/opt/llm` is absent, the root constant against the roots
parsed from `tests/conftest.py`, the mount guard outside a namespace, the recorded
pytest argv for the documented local selection plus `-p no:randomly`, delegation to
`tools/compare_test_baseline.py`, the fixed artifact note, and the 0/1/2 exit codes;
plus one `integration` test that runs the tool for real on one small module and skips
when the capability or `/opt/llm` is unavailable on the host.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

import tools.run_tests_isolated as rti

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CONFTEST = REPO_ROOT / "tests" / "conftest.py"
SMALL_MODULE = "tests/audit_store/test_maintenance_cli.py"
FALLBACK = "_forbid_production_paths"
MARKER = rti.MARKER_EXPRESSION
PERMISSION_TESTS = (
    "tests/shared/test_config_loader.py::TestCustomExceptionTypes"
    "::test_unreadable_file_raises_config_read_error",
    "tests/shared/test_execution_snapshot.py::TestMissingDeployedRev"
    "::test_build_succeeds_with_unknown_identity[unreadable]",
)


def _kind(argv: list[str]) -> str:
    """Which phase one recorded argv belongs to."""
    if argv[0] == rti.UNSHARE:
        return "probe" if "true" in argv else "reexec"
    if argv[0] == rti.MOUNT:
        return "mount"
    if any(rti.COMPARE_TOOL.name in part for part in argv):
        return "compare"
    if "pytest" in argv:
        return "pytest"
    return "other"


class FakeRunner:
    """Stand-in for the tool's only process-spawn point; records every argv and env."""

    def __init__(
        self,
        results: dict[str, int] | None = None,
        outputs: dict[str, str] | None = None,
    ) -> None:
        self.results = results or {}
        self.outputs = outputs or {}
        self.calls: list[tuple[str, list[str], dict[str, str]]] = []

    def __call__(
        self, argv: list[str], env: dict[str, str]
    ) -> subprocess.CompletedProcess[str]:
        kind = _kind(argv)
        self.calls.append((kind, argv, env))
        if kind == "pytest":
            # A real run writes the JUnit XML the comparison consumes; the stand-in
            # creates it so the delegated comparison receives an input.
            path = Path(argv[argv.index("--junitxml") + 1])
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("<testsuites/>\n", encoding="utf-8")
        return subprocess.CompletedProcess(
            args=argv,
            returncode=self.results.get(kind, 0),
            stdout=self.outputs.get(kind, ""),
            stderr="",
        )

    def calls_of(self, kind: str) -> list[tuple[str, list[str], dict[str, str]]]:
        return [call for call in self.calls if call[0] == kind]

    def argv_of(self, kind: str) -> list[str]:
        calls = self.calls_of(kind)
        assert calls, f"no recorded {kind} call"
        return calls[0][1]


def _parsed_conftest_roots() -> list[str]:
    """The root names inside the writable-state alternatives of the conftest regex."""
    match = re.search(
        r'_WRITABLE_STATE_RE = re\.compile\(\s*\n\s*r"/opt/llm/\(([^)]+)\)',
        CONFTEST.read_text(encoding="utf-8"),
    )
    assert match is not None, "the conftest lost its writable-state regex"
    return match.group(1).split("|")


def _isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    """Point the tool's production root and uid map at stand-ins under tmp_path."""
    root = tmp_path / "opt-llm"
    root.mkdir()
    for name in rti.WRITABLE_STATE_ROOTS:
        (root / name).mkdir()
    monkeypatch.setattr(rti, "PRODUCTION_ROOT", root)
    uid_map = tmp_path / "uid_map"
    uid_map.write_text("         0       1000          1\n", encoding="utf-8")
    monkeypatch.setattr(rti, "UID_MAP_PATH", uid_map)
    return root, uid_map


class TestRootsConstant:
    def test_roots_match_the_conftest_roots(self) -> None:
        """AC-1: the tool's root list equals the roots parsed from the conftest regex."""
        assert list(rti.WRITABLE_STATE_ROOTS) == _parsed_conftest_roots()

    def test_roots_exclude_read_only_resources(self) -> None:
        """AC-1: read-only resources such as bin, venv, and sqlite-vec are not roots."""
        for name in ("bin", "venv", "sqlite-vec"):
            assert name not in rti.WRITABLE_STATE_ROOTS


class TestProbeAndFallback:
    def test_probe_failure_exits_2_and_names_the_fallback(self, capsys) -> None:
        """AC-3: an unavailable namespace exits 2 and names the open-guard fallback."""
        runner = FakeRunner({"probe": 1})
        assert rti.main(["--junitxml", "/tmp/opencode/x.xml"], runner=runner) == 2
        captured = capsys.readouterr()
        assert FALLBACK in captured.out + captured.err
        assert runner.calls_of("pytest") == []

    def test_probe_success_reexecs_inside_the_namespace(self, capsys) -> None:
        """REQ-002: a successful probe re-executes the tool inside the namespace."""
        runner = FakeRunner(outputs={"reexec": "child report\n"})
        assert rti.main(["--junitxml", "/tmp/opencode/x.xml"], runner=runner) == 0
        argv = runner.argv_of("reexec")
        assert argv[:2] == [rti.UNSHARE, "-rm"]
        assert "--" in argv
        assert "--inside-namespace" in argv[argv.index("--") :]
        # The parent echoes the child's report, so the tool is usable from a shell.
        assert "child report" in capsys.readouterr().out


class TestAlreadyIsolatedPath:
    def test_absent_production_root_runs_without_mounts(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
    ) -> None:
        """AC-3: an absent /opt/llm is reported as already isolated and runs no mount."""
        monkeypatch.setattr(rti, "PRODUCTION_ROOT", tmp_path / "opt-llm")
        runner = FakeRunner()
        assert (
            rti.main(
                ["--junitxml", str(tmp_path / "j.xml"), "--inside-namespace"],
                runner=runner,
            )
            == 0
        )
        assert runner.calls_of("mount") == []
        assert "already isolated" in capsys.readouterr().out
        assert runner.calls_of("pytest")


class TestMountGuard:
    def test_mount_refused_when_uid_map_maps_more_than_uid0(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
    ) -> None:
        """AC-2: the inside phase refuses to mount unless only uid 0 is mapped."""
        root, uid_map = _isolated_env(tmp_path, monkeypatch)
        uid_map.write_text("         0          0 4294967295\n", encoding="utf-8")
        assert (
            rti.main(
                ["--junitxml", str(tmp_path / "j.xml"), "--inside-namespace"],
                runner=FakeRunner(),
            )
            == 2
        )
        captured = capsys.readouterr()
        assert "uid 0" in captured.out + captured.err
        assert root.is_dir()
        assert list(root.iterdir()), "the stand-in production root must not be masked"

    def test_mounts_one_tmpfs_per_constant_root(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """AC-1, AC-2: one mount per constant root, under the tool's stand-in root."""
        root, _ = _isolated_env(tmp_path, monkeypatch)
        runner = FakeRunner()
        assert (
            rti.main(
                ["--junitxml", str(tmp_path / "j.xml"), "--inside-namespace"],
                runner=runner,
            )
            == 0
        )
        mounts = runner.calls_of("mount")
        assert len(mounts) == len(rti.WRITABLE_STATE_ROOTS)
        for _, argv, _ in mounts:
            assert argv[:3] == [rti.MOUNT, "-t", "tmpfs"]
            target = Path(argv[4])
            assert target.parent == root
            assert target.name in rti.WRITABLE_STATE_ROOTS

    def test_absent_root_is_skipped_not_created(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The tool must not create a root under the real production root."""
        root, _ = _isolated_env(tmp_path, monkeypatch)
        (root / "memory").rmdir()
        runner = FakeRunner()
        assert (
            rti.main(
                ["--junitxml", str(tmp_path / "j.xml"), "--inside-namespace"],
                runner=runner,
            )
            == 0
        )
        assert not (root / "memory").exists()
        assert len(runner.calls_of("mount")) == len(rti.WRITABLE_STATE_ROOTS) - 1

    def test_root_outside_the_constant_list_is_refused(self, tmp_path: Path) -> None:
        """AC-2, AC-5: a root outside the constant list is a usage error, exit 2."""
        _isolated_env(tmp_path, pytest.MonkeyPatch())
        runner = FakeRunner()
        assert (
            rti.main(
                ["--junitxml", str(tmp_path / "j.xml"), "--roots", "sqlite-vec"],
                runner=runner,
            )
            == 2
        )
        assert runner.calls_of("mount") == []


class TestRecordedArgv:
    def test_pytest_argv_carries_the_documented_selection(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """AC-4: the recorded argv is the documented local selection plus no random order."""
        _isolated_env(tmp_path, pytest.MonkeyPatch())
        junit = tmp_path / "j.xml"
        runner = FakeRunner()
        assert (
            rti.main(["--junitxml", str(junit), "--inside-namespace"], runner=runner)
            == 0
        )
        argv = runner.argv_of("pytest")
        for marker in ("-n", "logical", "--cov=scripts", "--cov-report="):
            assert marker in argv
        for pair in (("-p", "no:randomly"), ("-m", MARKER)):
            assert list(pair) in [argv[i : i + 2] for i in range(len(argv) - 1)]
        selection = [part for part in argv if "integration" in part]
        assert selection == [MARKER]
        for name in (
            "not integration",
            "not production_paths_allowed",
            "not repo_scan",
            "not benchmark",
        ):
            assert name in selection[0]
        assert argv[argv.index("--junitxml") + 1] == str(junit)

    def test_isolated_run_env_var_is_set_for_the_child(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-006: the child sees the flag, and conftest does not treat it as an isolation var."""
        _isolated_env(tmp_path, pytest.MonkeyPatch())
        runner = FakeRunner()
        rti.main(
            ["--junitxml", str(tmp_path / "j.xml"), "--inside-namespace"], runner=runner
        )
        env = runner.calls_of("pytest")[0][2]
        assert env[rti.ISOLATED_RUN_ENV] == "1"
        from tests import conftest

        assert rti.ISOLATED_RUN_ENV not in conftest._ISOLATION_ENV_VARS

    def test_default_junitxml_is_under_tmp_opencode(self) -> None:
        """AC-4: the default JUnit XML path is under /tmp/opencode/."""
        assert str(rti.DEFAULT_JUNITXML).startswith("/tmp/opencode/")
        assert rti.DEFAULT_JUNITXML.suffix == ".xml"


class TestDelegationAndReport:
    def test_comparison_is_delegated_not_reimplemented(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
    ) -> None:
        """AC-4: the tool invokes the baseline comparison and echoes its report."""
        _isolated_env(tmp_path, pytest.MonkeyPatch())
        junit = tmp_path / "j.xml"
        report = "new failures:\n  tests/shared/test_config_loader.py::x\n"
        runner = FakeRunner({"compare": 1}, {"compare": report})
        assert (
            rti.main(["--junitxml", str(junit), "--inside-namespace"], runner=runner)
            == 1
        )
        argv = runner.argv_of("compare")
        assert str(rti.COMPARE_TOOL) in argv
        assert str(junit) in argv
        assert str(rti.BASELINE) in argv
        assert report in capsys.readouterr().out
        source = Path(rti.__file__).read_text(encoding="utf-8")
        assert "\\t" not in source, "the tool must not parse the baseline itself"

    def test_fixed_artifact_note_names_the_permission_class(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
    ) -> None:
        """AC-5, UNK-02: the report prints the fixed permission-denial artifact note."""
        _isolated_env(tmp_path, pytest.MonkeyPatch())
        runner = FakeRunner()
        assert (
            rti.main(
                ["--junitxml", str(tmp_path / "j.xml"), "--inside-namespace"],
                runner=runner,
            )
            == 0
        )
        out = capsys.readouterr().out
        assert "permission-denial" in out.lower()
        for test_id in PERMISSION_TESTS:
            assert test_id in out


class TestExitMapping:
    def test_no_findings_exits_0(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """AC-5: a clean run with no findings exits 0."""
        _isolated_env(tmp_path, pytest.MonkeyPatch())
        assert (
            rti.main(
                ["--junitxml", str(tmp_path / "j.xml"), "--inside-namespace"],
                runner=FakeRunner(),
            )
            == 0
        )

    def test_findings_exit_1(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """AC-5: new findings from the comparison decide exit 1."""
        _isolated_env(tmp_path, pytest.MonkeyPatch())
        assert (
            rti.main(
                [
                    "--junitxml",
                    str(tmp_path / "j.xml"),
                    "--inside-namespace",
                    "--baseline",
                    str(tmp_path / "baseline.txt"),
                ],
                runner=FakeRunner({"compare": 1}),
            )
            == 1
        )

    def test_unexpected_pytest_exit_code_is_2(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """AC-5: a pytest exit code outside 0/1 is an environment error, exit 2."""
        _isolated_env(tmp_path, pytest.MonkeyPatch())
        assert (
            rti.main(
                ["--junitxml", str(tmp_path / "j.xml"), "--inside-namespace"],
                runner=FakeRunner({"pytest": 4}),
            )
            == 2
        )

    def test_usage_error_exit_2(self, tmp_path: Path) -> None:
        """AC-5: an unusable argument exits 2 without running pytest."""
        runner = FakeRunner()
        assert rti.main(["--roots", "nope"], runner=runner) == 2
        assert runner.calls_of("pytest") == []


@pytest.mark.integration
def test_real_run_on_one_small_module(tmp_path: Path) -> None:
    """AC-7: the tool runs for real on one small module and skips without the capability."""
    probe = subprocess.run([rti.UNSHARE, "-rm", "true"], check=False)
    if probe.returncode != 0 or not Path("/opt/llm").exists():
        pytest.skip("unshare -rm unavailable or /opt/llm absent on this host")
    junit = tmp_path / "j.xml"
    isolated = rti.main(["--junitxml", str(junit), "--tests", SMALL_MODULE])
    normal = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "no:randomly",
            SMALL_MODULE,
            "--junitxml",
            str(tmp_path / "normal.xml"),
        ],
        check=False,
        cwd=REPO_ROOT,
    )
    assert isolated == 0
    assert normal.returncode == 0
    assert junit.is_file()
