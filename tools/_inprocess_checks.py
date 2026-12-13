"""tools/_inprocess_checks.py - Run a checker tool in this process, with a subprocess fallback.

The per-procedure tools (`finalize_procedures.py`,
`mark_procedure_new_symbols.py`, `generate_repeated_procedures.py`) used to start a new
interpreter for each check of each procedure, which is most of their time. `run_checker` runs
the checker's own `main(argv)` here instead and returns what the subprocess would have:
(exit code, stdout, stderr). The checkers are unchanged, so their rules, printed lines, and exit
codes are the same.

- Only `detect_stale_references.py`, `check_workitem_structure.py`, and
  `check_procedure_line_citations.py` of this repository run in process, and only when
  `root` is this repository; any other tool or root runs as a subprocess (a tree with its own
  copies of the tools must run those copies).
- The working directory is `cwd` (default `root`) while the checker runs, so a relative path
  argument means the same as it did for the subprocess started there.
- `sys.argv` is the script path and `args` meanwhile, so an argparse usage line names the tool.
- `SystemExit` (argparse, `sys.exit`) gives its exit code; an uncaught exception prints its
  traceback to the captured stderr and gives exit code 1, as an interpreter would.

Dependency direction: imports nothing from the other tools at import time.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import subprocess  # nosec B404 — fixed argv, no shell, standard input closed
import sys
import traceback
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
_IN_PROCESS = {
    "detect_stale_references.py": "tools.detect_stale_references",
    "check_workitem_structure.py": "tools.check_workitem_structure",
    "check_procedure_line_citations.py": "tools.check_procedure_line_citations",
}


def run_checker(
    root: Path, tool: str, *args: str, cwd: Path | None = None
) -> tuple[int, str, str]:
    """Run `tools/{tool}` with `args`; return (exit code, stdout, stderr).

    The checker is the one under `root`, run from `cwd` (default `root`).
    """
    module = _IN_PROCESS.get(tool)
    if module is None or root.resolve() != REPO_ROOT:
        return _subprocess(root, tool, args, cwd or root)
    out, err = io.StringIO(), io.StringIO()
    code = 0
    saved_argv = sys.argv
    sys.argv = [str(root / "tools" / tool), *args]
    with (
        contextlib.chdir(cwd or root),
        contextlib.redirect_stdout(out),
        contextlib.redirect_stderr(err),
    ):
        try:
            result = importlib.import_module(module).main(list(args))
            code = result if isinstance(result, int) else 0
        except SystemExit as exc:
            code = _exit_code(exc.code, err)
        except Exception:  # noqa: BLE001 — a checker crash is reported like an interpreter would
            traceback.print_exc()
            code = 1
        finally:
            sys.argv = saved_argv
    return code, out.getvalue(), err.getvalue()


def _exit_code(code: object, err: io.StringIO) -> int:
    if code is None:
        return 0
    if isinstance(code, int):
        return code
    err.write(f"{code}\n")
    return 1


def _subprocess(
    root: Path, tool: str, args: tuple[str, ...], cwd: Path
) -> tuple[int, str, str]:
    completed = subprocess.run(  # nosec B603 — fixed argv, no shell
        [sys.executable, str(root / "tools" / tool), *args],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        check=False,
        cwd=cwd,
    )
    return completed.returncode, completed.stdout, completed.stderr
