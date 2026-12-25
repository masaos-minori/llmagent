"""tests/tools/test_validation_gate_ids.py
Companion for tools/_validation_gate_ids.py (toolcov002 REQ-003;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

Pins the two changed-file argv tokens, `expand_each_file`, and the
`_checker_id_from_command` derivation per command shape: tool basename, positional
subcommand, value-flag disambiguation, sentinel exclusion, bare flags, and the
no-tool fallback.
"""

from __future__ import annotations

import pytest

import tools._validation_gate_ids as helper

pytestmark = pytest.mark.contract


class TestSentinels:
    def test_changed_file_tokens(self) -> None:
        assert helper.CHANGED_FILES_SENTINEL == "__CHANGED_FILES__"
        assert helper.EACH_CHANGED_FILE_SENTINEL == "__EACH_CHANGED_FILE__"

    def test_regexes(self) -> None:
        found = helper._TOOL_PY_RE.search("/abs/tools/foo.py")
        assert found is not None and found.group(1) == "foo"
        assert helper._TOOL_PY_RE.match("foo.py") is None
        assert helper._VALUE_FLAG_RE.match("--type") is not None
        assert helper._VALUE_FLAG_RE.match("--kind") is not None
        assert helper._VALUE_FLAG_RE.match("--verbose") is None


class TestExpandEachFile:
    def test_command_without_the_token_runs_once(self) -> None:
        command = ("uv", "run", "python", "tools/check_foo.py")
        assert helper.expand_each_file(command, ["a.py", "b.py"]) == [command]

    def test_command_with_the_token_runs_once_per_file(self) -> None:
        command = (
            "uv",
            "run",
            "python",
            "tools/check_foo.py",
            helper.EACH_CHANGED_FILE_SENTINEL,
        )
        got = helper.expand_each_file(command, ["a.py", "b.py"])
        assert got == [command[:4] + ("a.py",), command[:4] + ("b.py",)]

    def test_no_matched_files_expands_to_nothing(self) -> None:
        command = ("tools/check_foo.py", helper.EACH_CHANGED_FILE_SENTINEL)
        assert helper.expand_each_file(command, []) == []


class TestCheckerIdFromCommand:
    def test_empty_argv_is_empty_id(self) -> None:
        assert helper._checker_id_from_command(()) == ""

    def test_no_tool_token_falls_back_to_the_first_token(self) -> None:
        assert helper._checker_id_from_command(("bandit", "-r", "scripts")) == "bandit"

    def test_plain_tool_command_is_its_basename(self) -> None:
        argv = ("uv", "run", "python", "tools/check_foo.py")
        assert helper._checker_id_from_command(argv) == "check_foo"

    def test_absolute_tool_path_still_names_the_basename(self) -> None:
        argv = ("python", "/repo/tools/check_foo.py")
        assert helper._checker_id_from_command(argv) == "check_foo"

    def test_positional_subcommand_qualifies_the_id(self) -> None:
        argv = ("uv", "run", "python", "tools/check_docs_consistency.py", "agent")
        assert helper._checker_id_from_command(argv) == "check_docs_consistency:agent"

    def test_value_flag_value_is_not_read_as_the_positional(self) -> None:
        argv = ("tools/check_docs_consistency.py", "--type", "mcp")
        assert (
            helper._checker_id_from_command(argv) == "check_docs_consistency:--type:mcp"
        )

    def test_bare_flag_qualifies_the_id(self) -> None:
        argv = ("tools/check_skill_size.py", "--headroom")
        assert helper._checker_id_from_command(argv) == "check_skill_size:--headroom"

    def test_changed_file_sentinels_are_not_part_of_the_id(self) -> None:
        argv = (
            "tools/check_foo.py",
            helper.CHANGED_FILES_SENTINEL,
            helper.EACH_CHANGED_FILE_SENTINEL,
        )
        assert helper._checker_id_from_command(argv) == "check_foo"

    def test_backslashes_are_stripped_from_qualifiers(self) -> None:
        argv = ("tools/check_foo.py", "sub\\dir")
        assert helper._checker_id_from_command(argv) == "check_foo:subdir"
