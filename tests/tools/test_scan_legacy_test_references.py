"""tests/tools/test_scan_legacy_test_references.py
Tests for tools/scan_legacy_test_references.py: `main(argv)`, the prose versus
executable classification, the NOT-A-FILE line, and the summary line
(toolcov001 REQ-005; issues/20261225-072351_toolcov001_four-untested-tools-lack.md).

Every scan names explicit `tmp_path` files, never the default whole-`tests/` walk.
The tool matches a fixed module prefix; the fixtures assemble it from parts so this
file is not itself a reference the legacy-surface fence would count.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools.scan_legacy_test_references as tool

_PREFIX = "agent" + ".memory"
_NAME = "widget_probe"


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


class TestClassify:
    def test_import_and_patch_hits_are_counted_apart_from_name_hits(
        self, tmp_path: Path
    ) -> None:
        path = _write(
            tmp_path,
            "t.py",
            f'from {_PREFIX} import x\npatch("{_PREFIX}.y")\nvalue = {_NAME}()\n',
        )
        assert tool.classify(path, (_NAME,)) == (2, 1, 0)

    def test_comment_and_docstring_lines_are_prose_not_executable(
        self, tmp_path: Path
    ) -> None:
        path = _write(
            tmp_path,
            "t.py",
            f'"""\n{_NAME} is described here.\n{_NAME} again.\n"""\n'
            f"# {_NAME} in a comment\n"
            f"call({_NAME})\n",
        )
        imports, executable, prose = tool.classify(path, (_NAME,))
        assert (imports, executable) == (0, 1)
        assert prose == 3  # two docstring body lines and one comment

    def test_docstring_text_on_the_opening_quote_line_is_prose(
        self, tmp_path: Path
    ) -> None:
        path = _write(
            tmp_path, "t.py", f'"""Module about {_NAME}.\nmore\n"""\ncall({_NAME})\n'
        )
        assert tool.classify(path, (_NAME,)) == (0, 1, 1)

    def test_one_line_docstring_is_prose(self, tmp_path: Path) -> None:
        path = _write(tmp_path, "t.py", f'"""{_NAME} only."""\ncall({_NAME})\n')
        assert tool.classify(path, (_NAME,)) == (0, 1, 1)

    def test_docstring_closing_quote_line_is_prose(self, tmp_path: Path) -> None:
        path = _write(tmp_path, "t.py", f'"""\nabout\n{_NAME} end."""\ncall({_NAME})\n')
        assert tool.classify(path, (_NAME,)) == (0, 1, 1)

    def test_executable_line_equal_to_a_docstring_line_is_executable(
        self, tmp_path: Path
    ) -> None:
        path = _write(tmp_path, "t.py", f'"""\ncall({_NAME})\n"""\ncall({_NAME})\n')
        assert tool.classify(path, (_NAME,)) == (0, 1, 1)

    def test_unparseable_file_still_counts_name_hits(self, tmp_path: Path) -> None:
        path = _write(tmp_path, "t.py", f"def (:\n# {_NAME}\ncall({_NAME})\n")
        assert tool.classify(path, (_NAME,)) == (0, 1, 1)


class TestMain:
    def test_no_names_prints_usage_and_exits_one(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert tool.main([str(_write(tmp_path, "t.py", "x\n"))]) == 1
        assert "usage: scan_legacy_test_references.py" in capsys.readouterr().err

    def test_dangling_names_flag_is_a_usage_error(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert tool.main(["--names"]) == 1
        assert "usage:" in capsys.readouterr().err

    def test_missing_argument_prints_not_a_file(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        missing = tmp_path / "absent.py"
        assert tool.main(["--names", _NAME, str(missing)]) == 0
        out = capsys.readouterr().out
        assert f"NOT-A-FILE {missing}" in out
        assert "files_with_executable_reference=0" in out

    def test_counts_line_and_total_for_a_file_with_a_reference(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        hit = _write(tmp_path, "hit.py", f"call({_NAME})\n")
        miss = _write(tmp_path, "miss.py", "call(other)\n")
        assert tool.main(["--names", _NAME, str(hit), str(miss)]) == 0
        out = capsys.readouterr().out
        assert f"{hit} import_or_patch=0 executable=1 prose=0" in out
        assert "miss.py" not in out
        assert "files_with_executable_reference=1" in out

    def test_prose_only_file_is_not_counted(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        prose = _write(tmp_path, "prose.py", f"# {_NAME} only in a comment\n")
        assert tool.main(["--names", _NAME, str(prose)]) == 0
        assert "files_with_executable_reference=0" in capsys.readouterr().out
