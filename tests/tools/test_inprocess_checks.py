"""tests/tools/test_inprocess_checks.py
Tests for tools/_inprocess_checks.py: the in-process checkers return what the subprocess would
(exit code, stdout, stderr), and another tool or another root runs as a subprocess.
"""

from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

from tools import _inprocess_checks as ic

PROCEDURE_OK = """# Procedure
## Traceability
- **Source plan**: plans/x.md
"""


def _fake_module(monkeypatch: pytest.MonkeyPatch, main: object) -> None:
    module = types.ModuleType("tools.fake_checker")
    setattr(module, "main", main)
    monkeypatch.setitem(sys.modules, "tools.fake_checker", module)
    monkeypatch.setitem(ic._IN_PROCESS, "fake.py", "tools.fake_checker")


@pytest.mark.repo_scan
def test_a_passing_document_and_a_missing_procedure_exit_like_the_subprocess() -> None:
    """A document that passes the structure check and a document that does not exist must give the
    same result in process as in a subprocess.

    The document is read from `plans/`, including the archived `plans/done/` layout, because the
    in-process path resolves the argument against the repository root; a temporary fixture outside
    the repository cannot be classified and would only compare two error paths.
    """
    root = ic.REPO_ROOT
    doc = next((root / "plans").rglob("*.md"), None)
    if doc is None:
        pytest.skip("no plan document in plans/ to check against the template")
    for tool, args in (
        ("check_workitem_structure.py", ("--file", doc.relative_to(root).as_posix())),
        ("detect_stale_references.py", ("implementations/no_such.md",)),
    ):
        assert ic.run_checker(root, tool, *args) == ic._subprocess(
            root, tool, args, root
        )


def test_in_process_and_subprocess_agree_on_a_stale_and_a_missing_file() -> None:
    root = ic.REPO_ROOT
    for args in (("no/such/procedure.md",), ("--help",)):
        in_process = ic.run_checker(root, "detect_stale_references.py", *args)
        assert in_process == ic._subprocess(
            root, "detect_stale_references.py", args, root
        )


def test_an_argparse_exit_gives_its_code_and_message() -> None:
    code, out, err = ic.run_checker(
        ic.REPO_ROOT, "check_workitem_structure.py", "--no-such-option"
    )
    assert code == 2 and out == "" and "--no-such-option" in err


def test_a_returned_value_or_none_is_the_exit_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fake_module(monkeypatch, lambda argv: 3)
    assert ic.run_checker(ic.REPO_ROOT, "fake.py")[0] == 3
    _fake_module(monkeypatch, lambda argv: None)
    assert ic.run_checker(ic.REPO_ROOT, "fake.py")[0] == 0


def test_system_exit_with_a_message_prints_it_and_exits_1(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def main(argv: list[str]) -> int:
        raise SystemExit("bad input")

    _fake_module(monkeypatch, main)
    assert ic.run_checker(ic.REPO_ROOT, "fake.py") == (1, "", "bad input\n")


def test_an_uncaught_exception_prints_a_traceback_and_exits_1(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def main(argv: list[str]) -> int:
        raise RuntimeError("boom")

    _fake_module(monkeypatch, main)
    code, _out, err = ic.run_checker(ic.REPO_ROOT, "fake.py")
    assert code == 1 and "RuntimeError: boom" in err


def test_the_checker_sees_cwd_and_the_directory_is_restored(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen: list[Path] = []

    def main(argv: list[str]) -> int:
        seen.append(Path.cwd())
        return 0

    before = Path.cwd()
    _fake_module(monkeypatch, main)
    ic.run_checker(ic.REPO_ROOT, "fake.py", cwd=tmp_path)
    assert seen == [tmp_path.resolve()] and Path.cwd() == before


def test_another_root_runs_that_trees_own_checker_as_a_subprocess(
    tmp_path: Path,
) -> None:
    tools = tmp_path / "tools"
    tools.mkdir()
    (tools / "check_workitem_structure.py").write_text(
        "import sys\nprint('own copy', sys.argv[1:])\nsys.exit(7)\n", encoding="utf-8"
    )
    code, out, _err = ic.run_checker(
        tmp_path, "check_workitem_structure.py", "--file", "x.md"
    )
    assert code == 7 and "own copy ['--file', 'x.md']" in out
