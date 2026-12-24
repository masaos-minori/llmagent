"""tests/tools/test_check_evidence_freshness.py

Tests for tools/check_evidence_freshness.py on temporary git repositories: unchanged,
committed, staged, unstaged, untracked, deleted, and created-after files, `--also`
(unrecorded) paths, the derived cited-path set, a procedure resolved through its
`Source plan`, the input errors (exit 2), `record`, and `record --write`.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tools import check_evidence_freshness as cef

_ID = [
    "-c",
    "user.name=t",
    "-c",
    "user.email=t@example.com",
    "-c",
    "commit.gpgsign=false",
]


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *_ID, *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def _commit(root: Path, message: str = "c") -> str:
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", message)
    return _git(root, "rev-parse", "HEAD")


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> tuple[Path, str]:
    _git(tmp_path, "init", "-q")
    _write(tmp_path, "tools/a.py", "a = 1\n")
    _write(tmp_path, "docs/b.md", "# b\n")
    _write(tmp_path, "tests/test_a.py", "def test_a(): ...\n")
    return tmp_path, _commit(tmp_path)


def _plan(
    root: Path,
    sha: str | None,
    cited: str = "`tools/a.py`, `docs/b.md:12`, `tests/test_a.py`",
) -> Path:
    revision = f"- **Evidence revision**: {sha}\n" if sha else ""
    _write(
        root,
        "plans/p.md",
        f"## Evidence\n{cited}\n\n## Traceability\n- **Generated at**: 1\n{revision}",
    )
    return root / "plans" / "p.md"


def _check(root: Path, plan: Path, *extra: str) -> int:
    return cef.main(["check", str(plan), "--root", str(root), *extra])


def test_unchanged_files_exit_zero_and_are_counted(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = repo

    assert _check(root, _plan(root, sha)) == 0

    assert (
        "unchanged: 3; changed: 0; uncommitted: 0; unrecorded: 0"
        in capsys.readouterr().out
    )


def test_a_later_commit_is_reported_as_changed(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = repo
    plan = _plan(root, sha)
    _write(root, "tools/a.py", "a = 2\n")
    _commit(root)

    assert _check(root, plan) == 1

    out = capsys.readouterr().out
    assert "changed: tools/a.py" in out
    assert "unchanged: 2; changed: 1" in out


def test_unstaged_and_staged_changes_are_reported_as_uncommitted(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = repo
    plan = _plan(root, sha)
    _write(root, "tools/a.py", "a = 3\n")
    _write(root, "docs/b.md", "# changed\n")
    _git(root, "add", "docs/b.md")

    assert _check(root, plan) == 1

    out = capsys.readouterr().out
    assert "uncommitted: tools/a.py" in out
    assert "uncommitted: docs/b.md" in out


def test_a_deleted_file_is_reported_committed_or_not(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = repo
    plan = _plan(root, sha)
    (root / "tools" / "a.py").unlink()
    assert _check(root, plan) == 1
    assert "uncommitted: tools/a.py" in capsys.readouterr().out

    _commit(root)

    assert _check(root, plan) == 1
    assert "changed: tools/a.py" in capsys.readouterr().out


def test_a_file_created_after_the_revision_is_reported(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = repo
    plan = _plan(root, sha, "`tools/new.py`")
    _write(root, "tools/new.py", "x = 1\n")
    assert _check(root, plan) == 1
    assert "uncommitted: tools/new.py" in capsys.readouterr().out

    _commit(root)

    assert _check(root, plan) == 1
    assert "changed: tools/new.py" in capsys.readouterr().out


def test_a_file_absent_at_the_revision_and_still_absent_is_unchanged(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = repo

    assert _check(root, _plan(root, sha, "`tools/will_be_created.py`")) == 0

    assert "unchanged: 1" in capsys.readouterr().out


def test_an_also_path_the_plan_does_not_cite_is_unrecorded(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = repo
    plan = _plan(root, sha)

    assert _check(root, plan, "--also", "scripts/other.py") == 1

    out = capsys.readouterr().out
    assert "unrecorded: scripts/other.py" in out
    assert "unrecorded: 1" in out


def test_an_also_path_the_plan_cites_is_classified_normally(
    repo: tuple[Path, str],
) -> None:
    root, sha = repo

    assert _check(root, _plan(root, sha), "--also", "tools/a.py") == 0


def test_only_repository_paths_are_cited() -> None:
    text = (
        "`tools/a.py:12` `tools/a.py:3-9` `tools/a.py` `tests/x.py::test_y` `plans/{filename}.md` "
        "`tools/*.py` `uv run pytest tests/x.py` `word` `a/b` `-x/y`"
    )

    assert cef.cited_paths(text) == ["tools/a.py", "a/b"]


def test_a_token_naming_a_root_file_is_cited() -> None:
    text = "`pyproject.toml:3` `.importlinter` `word` `shared.mcp_config`"
    roots = frozenset({"pyproject.toml", ".importlinter"})

    assert cef.cited_paths(text, None, roots) == ["pyproject.toml", ".importlinter"]
    assert cef.cited_ranges(text, None, roots) == {
        "pyproject.toml": [(3, 3)],
        ".importlinter": None,
    }


@pytest.mark.parametrize("name", ["pyproject.toml", ".importlinter"])
def test_a_changed_or_deleted_root_file_is_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    _git(tmp_path, "init", "-q")
    _write(tmp_path, name, "a\n")
    sha = _commit(tmp_path)
    plan = _plan(tmp_path, sha, f"`{name}`")

    _write(tmp_path, name, "b\n")
    _git(tmp_path, "add", name)
    _git(tmp_path, "commit", "-q", "-m", "change")
    assert _check(tmp_path, plan) == 1
    assert f"changed: {name}" in capsys.readouterr().out

    _git(tmp_path, "rm", "-q", name)
    _git(tmp_path, "commit", "-q", "-m", "delete")
    assert _check(tmp_path, plan) == 1
    assert f"changed: {name}" in capsys.readouterr().out


def test_record_refuses_an_uncommitted_root_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _git(tmp_path, "init", "-q")
    _write(tmp_path, "pyproject.toml", "a\n")
    plan = _plan(tmp_path, _commit(tmp_path), "`pyproject.toml`")
    _git(tmp_path, "rm", "-q", "pyproject.toml")

    assert cef.main(["record", str(plan), "--root", str(tmp_path)]) == 1
    assert "uncommitted: pyproject.toml" in capsys.readouterr().out


def test_an_ignored_root_file_is_not_cited(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _git(tmp_path, "init", "-q")
    _write(tmp_path, ".gitignore", "coverage.xml\n")
    plan = _plan(tmp_path, _commit(tmp_path), "`coverage.xml`")
    _write(tmp_path, "coverage.xml", "x\n")

    assert _check(tmp_path, plan) == 0
    assert "unchanged: 0;" in capsys.readouterr().out


def test_the_document_itself_is_never_cited(repo: tuple[Path, str]) -> None:
    root, sha = repo
    plan = _plan(root, sha, "`plans/p.md`, `tools/a.py`")

    assert _check(root, plan) == 0


def test_a_procedure_resolves_the_revision_through_its_source_plan(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = repo
    _plan(root, sha)
    _commit(root)
    _write(
        root,
        "implementations/i.md",
        "## Traceability\n- **Source plan**: plans/p.md\n\n`tools/a.py`\n",
    )
    assert _check(root, root / "implementations" / "i.md") == 0

    (root / "plans").rename(root / "plans_old")
    (root / "plans" / "done").mkdir(parents=True)
    (root / "plans_old" / "p.md").rename(root / "plans" / "done" / "p.md")
    capsys.readouterr()

    assert _check(root, root / "implementations" / "i.md") == 0
    assert "revision" in capsys.readouterr().out


def test_missing_revision_unknown_sha_and_unreadable_document_exit_two(
    repo: tuple[Path, str],
) -> None:
    root, sha = repo

    assert _check(root, _plan(root, None)) == 2
    assert _check(root, _plan(root, "0" * 40)) == 2
    assert _check(root, root / "plans" / "absent.md") == 2


def test_record_prints_the_head_line_when_the_cited_files_are_clean(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = repo
    plan = _plan(root, None)

    assert cef.main(["record", str(plan), "--root", str(root)]) == 0

    assert capsys.readouterr().out.strip() == f"- **Evidence revision**: {sha}"


def test_record_refuses_while_a_cited_file_is_uncommitted(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = repo
    plan = _plan(root, None)
    _write(root, "tools/a.py", "a = 9\n")

    assert cef.main(["record", str(plan), "--root", str(root)]) == 1

    out = capsys.readouterr().out
    assert "uncommitted: tools/a.py" in out
    assert "Evidence revision" not in out


def test_the_tool_writes_nothing(repo: tuple[Path, str]) -> None:
    root, sha = repo
    plan = _plan(root, sha)
    before = _git(root, "status", "--porcelain")
    text = plan.read_text(encoding="utf-8")

    _check(root, plan)
    cef.main(["record", str(plan), "--root", str(root)])

    assert plan.read_text(encoding="utf-8") == text
    assert _git(root, "status", "--porcelain") == before


def test_record_write_replaces_only_the_revision_value(
    repo: tuple[Path, str],
) -> None:
    root, first = repo
    plan = _plan(root, first)
    _write(root, "tools/a.py", "a = 2\n")
    second = _commit(root)
    text = plan.read_text(encoding="utf-8")

    assert cef.main(["record", str(plan), "--root", str(root), "--write"]) == 0

    after = plan.read_text(encoding="utf-8")
    assert f"- **Evidence revision**: {second}\n" in after
    assert after == text.replace(first, second)


def test_record_write_refuses_without_the_revision_line(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = repo
    plan = _plan(root, None)
    text = plan.read_text(encoding="utf-8")

    assert cef.main(["record", str(plan), "--root", str(root), "--write"]) == 1

    assert "refused: no Evidence revision line" in capsys.readouterr().err
    assert plan.read_text(encoding="utf-8") == text


def test_record_write_refuses_uncommitted_cited_files(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = repo
    plan = _plan(root, sha)
    text = plan.read_text(encoding="utf-8")
    _write(root, "tools/a.py", "a = 4\n")

    assert cef.main(["record", str(plan), "--root", str(root), "--write"]) == 1

    out = capsys.readouterr().out
    assert "uncommitted: tools/a.py" in out
    assert plan.read_text(encoding="utf-8") == text


def test_record_without_write_does_not_touch_the_file(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = repo
    plan = _plan(root, sha)
    text = plan.read_text(encoding="utf-8")

    assert cef.main(["record", str(plan), "--root", str(root)]) == 0

    assert capsys.readouterr().out.strip() == f"- **Evidence revision**: {sha}"
    assert plan.read_text(encoding="utf-8") == text


def _ranged_repo(repo: tuple[Path, str]) -> tuple[Path, str]:
    root, _ = repo
    _write(root, "tools/m.py", "".join(f"line {n}\n" for n in range(1, 21)))
    return root, _commit(root, "add m")


def _edit_line(root: Path, number: int, text: str = "edited") -> None:
    lines = (root / "tools/m.py").read_text(encoding="utf-8").splitlines(keepends=True)
    lines[number - 1] = f"{text}\n"
    _write(root, "tools/m.py", "".join(lines))
    _commit(root, "edit")


def test_a_change_outside_the_cited_lines_is_marked_untouched(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = _ranged_repo(repo)
    plan = _plan(root, sha, "`tools/m.py:5-8`")
    _edit_line(root, 15)

    assert _check(root, plan) == 1

    assert "changed: tools/m.py [cited lines untouched]" in capsys.readouterr().out


def test_a_change_inside_a_cited_range_is_marked_touched(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = _ranged_repo(repo)
    plan = _plan(root, sha, "`tools/m.py:5-8`, `tools/m.py:19`")
    _edit_line(root, 7)

    assert _check(root, plan) == 1

    assert "changed: tools/m.py [cited lines touched]" in capsys.readouterr().out


def test_an_insertion_inside_a_range_is_touched_and_before_it_is_not(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = _ranged_repo(repo)
    plan = _plan(root, sha, "`tools/m.py:5-8`")
    lines = (root / "tools/m.py").read_text(encoding="utf-8").splitlines(keepends=True)
    _write(root, "tools/m.py", "".join([*lines[:4], "new\n", *lines[4:]]))
    _commit(root, "insert before the range")

    _check(root, plan)
    before = capsys.readouterr().out
    lines = (root / "tools/m.py").read_text(encoding="utf-8").splitlines(keepends=True)
    _write(root, "tools/m.py", "".join([*lines[:7], "new\n", *lines[7:]]))
    _commit(root, "insert inside the range")
    _check(root, plan)
    inside = capsys.readouterr().out

    assert "[cited lines untouched]" in before
    assert "[cited lines touched]" in inside


def test_a_path_cited_without_a_line_gets_no_qualifier(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = _ranged_repo(repo)
    plan = _plan(root, sha, "`tools/m.py:5-8`, `tools/m.py`")
    _edit_line(root, 15)

    assert _check(root, plan) == 1

    out = capsys.readouterr().out
    assert "changed: tools/m.py\n" in out
    assert "[cited lines" not in out


def test_a_file_created_after_the_revision_is_touched(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    root, sha = repo
    plan = _plan(root, sha, "`tools/new.py:1`")
    _write(root, "tools/new.py", "x = 1\n")
    _commit(root, "create")

    assert _check(root, plan) == 1

    assert "changed: tools/new.py [cited lines touched]" in capsys.readouterr().out


def test_cited_ranges_collects_lines_and_marks_whole_file_claims() -> None:
    text = "`a/b.py:3`, `a/b.py:7-9`, `c/d.py:2`, `c/d.py`, `e/f.py`"

    assert cef.cited_ranges(text) == {
        "a/b.py": [(3, 3), (7, 9)],
        "c/d.py": None,
        "e/f.py": None,
    }
