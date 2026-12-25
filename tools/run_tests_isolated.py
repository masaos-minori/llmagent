"""run_tests_isolated.py — Run the documented local test selection with private state roots.

Ad hoc: the tool creates a user plus mount namespace with `unshare -rm`, mounts a tmpfs over each
writable-state root under `/opt/llm`, and runs the selection documented in `rules/toolchain.md`
section 7 with `-p no:randomly`, so a red run on a host that writes production state cannot be mistaken for a
baseline difference. The JUnit XML of the run is compared with the known-failure baseline by
`tools/compare_test_baseline.py`, which is delegated to rather than reimplemented, and the tool
returns that comparison's exit code. Standard library only.

The tool reports host capability, it does not emulate it. It refuses to mount unless
`/proc/self/uid_map` maps only uid 0, so the mount step never runs outside its own namespace.

Exit codes:
    0 - the comparison reported no findings
    1 - the comparison reported findings
    2 - usage or environment error: unavailable namespace capability, mount refused outside a
        namespace, a root outside the constant list, or a pytest exit code other than 0/1

Usage:
    python tools/run_tests_isolated.py
    python tools/run_tests_isolated.py --roots db logs --junitxml /tmp/opencode/run.xml
    python tools/run_tests_isolated.py --tests tests/audit_store/test_maintenance_cli.py

The fixed artifact note lists the permission-denial tests that cannot pass inside the namespace on
an unprivileged host: only uid 0 is mapped, so a mode-`000` file is readable there, and the uid
cannot be dropped to an unmapped id.
"""

from __future__ import annotations

import argparse
import os
import subprocess  # nosec B404 — trusted local CLIs with fixed argv, no shell
import sys
from collections.abc import Callable
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._tool_common import EXIT_ERROR, EXIT_FINDINGS, EXIT_OK, REPO_ROOT

UNSHARE = "/usr/bin/unshare"
MOUNT = "/usr/bin/mount"
UID_MAP_PATH = Path("/proc/self/uid_map")
PRODUCTION_ROOT = Path("/opt/llm")

# The writable-state roots of tests/conftest.py:49-51. Read-only resources (bin, sqlite-vec, docs,
# venv) are not roots because tests load the real extension and validate them.
WRITABLE_STATE_ROOTS = (
    "db",
    "storage",
    "offsets",
    "deadletter",
    "rag-src",
    "logs",
    "memory",
)

SCRATCH_DIR = Path("/tmp/opencode")  # nosec B108 — approved pre-created scratch directory
DEFAULT_JUNITXML = SCRATCH_DIR / "run_tests_isolated.xml"
BASELINE = REPO_ROOT / "tools" / "known_test_failures_baseline.txt"
COMPARE_TOOL = REPO_ROOT / "tools" / "compare_test_baseline.py"

ISOLATED_RUN_ENV = "LLMAGENT_ISOLATED_RUN"
MARKER_EXPRESSION = "not integration and not production_paths_allowed and not repo_scan and not benchmark"
FALLBACK_GUARD = "tests/conftest.py:508 (_forbid_production_paths)"

# Fixed note, recorded at the plan's evidence revision; the tool does not classify this class per
# run, because on an unprivileged host a mode-000 file is readable as uid 0 inside the namespace.
PERMISSION_ARTIFACT_TESTS = (
    "tests/shared/test_config_loader.py::TestCustomExceptionTypes"
    "::test_unreadable_file_raises_config_read_error",
    "tests/shared/test_execution_snapshot.py::TestMissingDeployedRev"
    "::test_build_succeeds_with_unknown_identity[unreadable]",
)

Runner = Callable[[list[str], dict[str, str]], subprocess.CompletedProcess[str]]


def default_runner(
    argv: list[str], env: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # nosec B603 — fixed argv, no shell, output captured
        argv,
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def maps_only_uid0(path: Path) -> bool:
    """True when the uid map has exactly one line mapping only uid 0, the `unshare -r` path."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        print(f"error: cannot read {path} ({exc})", file=sys.stderr)
        return False
    rows = [line.split() for line in lines if line.strip()]
    return (
        len(rows) == 1 and len(rows[0]) == 3 and rows[0][0] == "0" and rows[0][2] == "1"
    )


def build_pytest_argv(args: argparse.Namespace, python: str) -> list[str]:
    """The documented local selection of rules/toolchain.md section 7, with the fixed random order."""
    return [
        python,
        "-m",
        "pytest",
        args.tests,
        "-n",
        "logical",
        "--cov=scripts",
        "--cov-report=",
        "-m",
        MARKER_EXPRESSION,
        "-p",
        "no:randomly",
        "--junitxml",
        str(args.junitxml),
    ]


def build_compare_argv(args: argparse.Namespace, python: str) -> list[str]:
    """Delegation to the baseline comparison tool, which owns the baseline format."""
    return [
        python,
        str(COMPARE_TOOL),
        str(args.junitxml),
        "--baseline",
        str(args.baseline),
    ]


def _print_report(completed: subprocess.CompletedProcess[str]) -> None:
    if completed.stdout:
        print(completed.stdout, end="")
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr)


def _print_artifact_note() -> None:
    print()
    print("Fixed artifact note:")
    print(
        "Permission-denial tests cannot pass inside the namespace on an unprivileged host: only "
        "uid 0 is mapped, so a mode-000 file is readable as uid 0, and the uid cannot be dropped "
        "to an unmapped id. These tests are reported as artifacts, not as findings:"
    )
    for test_id in PERMISSION_ARTIFACT_TESTS:
        print(f"  {test_id}")


def _mount_roots(args: argparse.Namespace, env: dict[str, str], runner: Runner) -> int:
    if not PRODUCTION_ROOT.exists():
        print(f"{PRODUCTION_ROOT} is absent: already isolated, running without mounts.")
        return EXIT_OK
    if not maps_only_uid0(UID_MAP_PATH):
        print(
            f"error: refusing to mount because {UID_MAP_PATH} does not map only uid 0; "
            f"run inside the namespace this tool creates, or rely on the open-guard fallback "
            f"{FALLBACK_GUARD}.",
            file=sys.stderr,
        )
        return EXIT_ERROR
    for name in args.roots:
        target = PRODUCTION_ROOT / name
        if not target.is_dir():
            # A skipped root is already empty, so the isolation effect is the same; creating it
            # under the real production root would be a write to it.
            print(f"skipped {name}: absent under {PRODUCTION_ROOT}")
            continue
        completed = runner([MOUNT, "-t", "tmpfs", "tmpfs", str(target)], env)
        if completed.returncode != 0:
            print(
                f"error: mount failed for {name} (exit {completed.returncode})",
                file=sys.stderr,
            )
            return EXIT_ERROR
    return EXIT_OK


def _run_inside(args: argparse.Namespace, env: dict[str, str], runner: Runner) -> int:
    code = _mount_roots(args, env, runner)
    if code != EXIT_OK:
        return code
    args.junitxml.parent.mkdir(parents=True, exist_ok=True)
    python = args.python
    completed = runner(build_pytest_argv(args, python), env)
    _print_report(completed)
    if completed.returncode not in (0, 1):
        print(
            f"error: pytest exited {completed.returncode}, outside the 0/1 mapping",
            file=sys.stderr,
        )
        return EXIT_ERROR
    comparison = runner(build_compare_argv(args, python), env)
    _print_report(comparison)
    _print_artifact_note()
    # The comparison result decides 0 against 1; the tool does not reinterpret it.
    return EXIT_FINDINGS if comparison.returncode else EXIT_OK


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the documented local test selection with private writable state roots.",
    )
    parser.add_argument(
        "--roots",
        nargs="+",
        choices=list(WRITABLE_STATE_ROOTS),
        default=list(WRITABLE_STATE_ROOTS),
        help="writable-state roots to mount, default all of them",
    )
    parser.add_argument(
        "--tests", default="tests/", help="pytest target, default tests/"
    )
    parser.add_argument(
        "--junitxml",
        type=Path,
        default=DEFAULT_JUNITXML,
        help=f"JUnit XML output path, default {DEFAULT_JUNITXML}",
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        default=BASELINE,
        help=f"known-failure baseline, default {BASELINE}",
    )
    parser.add_argument(
        "--python", default=sys.executable, help="python to run pytest with"
    )
    parser.add_argument(
        "--inside-namespace",
        action="store_true",
        help="internal flag set by the re-executed child; the parent re-executes instead",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None, runner: Runner | None = None) -> int:
    try:
        args = parse_args(argv)
    except SystemExit as exc:
        # The CLI convention maps an argparse usage error to exit 2.
        code = exc.code
        return code if isinstance(code, int) else EXIT_ERROR
    run = runner or default_runner
    env = os.environ.copy()
    env[ISOLATED_RUN_ENV] = "1"

    if not args.inside_namespace:
        probe = run([UNSHARE, "-rm", "true"], env)
        if probe.returncode != 0:
            print(
                f"error: unshare -rm is unavailable on this host (exit {probe.returncode}); "
                f"the open-guard fallback {FALLBACK_GUARD} is the only isolation available.",
                file=sys.stderr,
            )
            return EXIT_ERROR
        child = run(build_child_argv(args), env)
        # The child's report is echoed by the parent, so the tool is usable from a shell.
        _print_report(child)
        return child.returncode

    return _run_inside(args, env, run)


def build_child_argv(args: argparse.Namespace) -> list[str]:
    """Re-execution of the same tool inside the namespace it creates."""
    return [
        UNSHARE,
        "-rm",
        "--",
        args.python,
        str(Path(__file__).resolve()),
        "--inside-namespace",
        "--tests",
        args.tests,
        "--junitxml",
        str(args.junitxml),
        "--baseline",
        str(args.baseline),
        "--roots",
        *args.roots,
    ]


if __name__ == "__main__":
    raise SystemExit(main())
