"""run_tests_at_ref.py — Run named test node IDs in a temporary worktree created from a ref.

Ad hoc baseline check: the tree is `git worktree add --detach` from the ref alone (no working-tree
state), the repository venv is linked with a symlink instead of recreated, pytest runs with
`-p no:randomly` for comparable output, and the created worktree is always removed. Printing
pytest's raw exit code makes a failure observed at a ref a property of that commit.

Exit codes: 0 pass, 1 pytest reported failures, 2 usage or environment error (unresolvable ref,
missing venv, unusable scratch directory, or any pytest exit code other than 0/1). Standard
library only.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess  # nosec B404 — the linked venv's pytest is a trusted local CLI, argv is fixed
import sys
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._tool_common import EXIT_ERROR, EXIT_FINDINGS, EXIT_OK, REPO_ROOT, run_git

# (argv, cwd) -> exit code; replaced by tests with a fake runner (no real subprocess).
Runner = Callable[[list[str], Path], int]


def resolve_ref(ref: str) -> str | None:
    """Resolve a ref to a commit SHA, or None when it does not exist."""
    result = run_git("rev-parse", "--verify", ref, cwd=REPO_ROOT)
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def build_pytest_argv(
    python: Path,
    node_ids: Sequence[str],
    junitxml: Path | None = None,
) -> list[str]:
    """Fixed argv of the in-worktree run: the linked interpreter, pytest, no random order."""
    argv = [str(python), "-m", "pytest", "-p", "no:randomly", *node_ids]
    if junitxml is not None:
        argv += ["--junitxml", str(junitxml)]
    return argv


def venv_python_path(worktree: Path) -> Path:
    """Interpreter path under the venv link created in the worktree."""
    return worktree / ".venv" / "bin" / "python"


def _subprocess_runner(argv: list[str], cwd: Path) -> int:
    return subprocess.run(argv, cwd=cwd, check=False).returncode  # nosec B603 — fixed argv, no shell


runner: Runner = _subprocess_runner


def _scratch_root(worktree_dir: Path | None) -> Path | None:
    """The tool-owned directory that becomes the worktree, or None when unusable.

    Default: a fresh mkdtemp directory (git accepts an existing empty directory).
    `--worktree-dir`: a path outside the repository that does not exist or is empty, which the
    tool is told to own and remove; a path inside `REPO_ROOT` or holding content is refused so
    `worktree remove --force` can only ever touch a directory the tool was given or created.
    """
    if worktree_dir is None:
        return Path(tempfile.mkdtemp(prefix="run-tests-at-ref-"))
    if worktree_dir == REPO_ROOT or REPO_ROOT in worktree_dir.parents:
        print(
            f"--worktree-dir must be outside the repository: {worktree_dir}",
            file=sys.stderr,
        )
        return None
    if worktree_dir.exists() and not worktree_dir.is_dir():
        print(f"--worktree-dir must be a directory: {worktree_dir}", file=sys.stderr)
        return None
    if worktree_dir.exists() and any(worktree_dir.iterdir()):
        print(
            f"--worktree-dir must be absent or empty: {worktree_dir}", file=sys.stderr
        )
        return None
    try:
        worktree_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"--worktree-dir unusable: {worktree_dir} ({exc})", file=sys.stderr)
        return None
    return worktree_dir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0] if __doc__ else None
    )
    parser.add_argument("ref", help="ref the temporary worktree is created from")
    parser.add_argument(
        "node_ids", nargs="+", help="test node IDs to run in the worktree"
    )
    parser.add_argument(
        "--venv",
        type=Path,
        default=REPO_ROOT / ".venv",
        help="venv to link (default the repository .venv)",
    )
    parser.add_argument(
        "--worktree-dir",
        type=Path,
        default=None,
        help="scratch directory outside the repository (default a fresh temporary directory)",
    )
    parser.add_argument(
        "--junitxml",
        type=Path,
        default=None,
        help="JUnit XML the pytest run writes (default: no XML file)",
    )
    args = parser.parse_args(argv)

    if not args.venv.is_dir():
        print(f"venv not found: {args.venv}", file=sys.stderr)
        return EXIT_ERROR
    resolved = resolve_ref(args.ref)
    if resolved is None:
        print(f"ref does not resolve to a commit: {args.ref}", file=sys.stderr)
        return EXIT_ERROR
    root = _scratch_root(args.worktree_dir)
    if root is None:
        return EXIT_ERROR

    try:
        add = run_git("worktree", "add", "--detach", str(root), resolved, cwd=REPO_ROOT)
        if add.returncode != 0:
            print(f"git worktree add failed: {add.stderr.strip()}", file=sys.stderr)
            return EXIT_ERROR
        (root / ".venv").symlink_to(args.venv.resolve())
        code = runner(
            build_pytest_argv(venv_python_path(root), args.node_ids, args.junitxml),
            root,
        )
        print(f"pytest exit code: {code}")
        if code == 0:
            return EXIT_OK
        if code == 1:
            return EXIT_FINDINGS
        return EXIT_ERROR
    finally:
        # Cleanup on every path. --force is safe here: the path is the directory the tool
        # created or was told to own. Left-behind pytest caches make a plain remove exit 128.
        remove = run_git("worktree", "remove", "--force", str(root), cwd=REPO_ROOT)
        if remove.returncode != 0:
            run_git("worktree", "prune", cwd=REPO_ROOT)
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
