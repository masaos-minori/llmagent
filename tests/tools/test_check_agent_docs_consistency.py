"""tests/tools/test_check_agent_docs_consistency.py

Unit tests for the agent-domain generic checks — synthetic doc content and
synthetic source snippets, not references to real doc/source files.

Corrected 2026-09-03: these functions originally lived in the standalone
tools/check_agent_docs_consistency.py, since consolidated into
tools/_docs_consistency_lib.py (shared across all domains via
tools/check_docs_consistency.py --domain agent|mcp|rag|deployment|overview —
see that module's own docstring). This file's import was never updated after
that consolidation, so every test here failed to collect (ModuleNotFoundError)
until this fix — the assertions themselves needed no change, since the
consolidated functions kept the same names and signatures.
"""

from __future__ import annotations

from pathlib import Path

from tools._docs_consistency_lib import (
    check_broken_internal_links,
    check_command_drift,
    check_function_references,
    check_removed_file_references,
)
from tools._docs_markdown import DocFile, discover_md_files

# ── Fixtures ──────────────────────────────────────────────────────────────────


def _mk_file(rel: str, lines: list[str]) -> DocFile:
    return DocFile(path=Path(f"/fake/{rel}"), rel_path=rel, lines=lines)


# ── check_broken_internal_links ──────────────────────────────────────────────


class TestCheckBrokenInternalLinks:
    def test_link_to_existing_file_no_issue(self, tmp_path: Path) -> None:
        (tmp_path / "05_agent_01_a.md").write_text("target")
        doc = _mk_file("05_agent_00_b.md", ["see [a](05_agent_01_a.md)"])
        issues = check_broken_internal_links(tmp_path, [doc])
        assert issues == []

    def test_link_to_missing_file_is_error(self, tmp_path: Path) -> None:
        doc = _mk_file("05_agent_00_b.md", ["see [a](05_agent_99_missing.md)"])
        issues = check_broken_internal_links(tmp_path, [doc])
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert "05_agent_99_missing.md" in issues[0].message

    def test_external_link_skipped(self, tmp_path: Path) -> None:
        doc = _mk_file("05_agent_00_b.md", ["see [x](https://example.com/x.md)"])
        issues = check_broken_internal_links(tmp_path, [doc])
        assert issues == []

    def test_same_page_anchor_without_heading_is_warning(self, tmp_path: Path) -> None:
        doc = _mk_file("05_agent_00_b.md", ["see [x](#section)"])
        issues = check_broken_internal_links(tmp_path, [doc])
        assert len(issues) == 1
        assert issues[0].severity == "WARNING"
        assert "#section" in issues[0].message

    def test_same_page_anchor_with_heading_no_issue(self, tmp_path: Path) -> None:
        doc = _mk_file("05_agent_00_b.md", ["## Section", "see [x](#section)"])
        issues = check_broken_internal_links(tmp_path, [doc])
        assert issues == []

    def test_link_with_anchor_to_existing_heading_no_issue(
        self, tmp_path: Path
    ) -> None:
        (tmp_path / "05_agent_01_a.md").write_text("# Title\n\n## Some Heading\n")
        doc = _mk_file("05_agent_00_b.md", ["see [a](05_agent_01_a.md#some-heading)"])
        issues = check_broken_internal_links(tmp_path, [doc])
        assert issues == []

    def test_link_with_stale_anchor_is_warning(self, tmp_path: Path) -> None:
        (tmp_path / "05_agent_01_a.md").write_text("target")
        doc = _mk_file("05_agent_00_b.md", ["see [a](05_agent_01_a.md#some-heading)"])
        issues = check_broken_internal_links(tmp_path, [doc])
        assert len(issues) == 1
        assert issues[0].severity == "WARNING"
        assert "#some-heading" in issues[0].message
        assert "05_agent_01_a.md" in issues[0].message

    def test_duplicate_headings_resolve_with_numeric_suffix(
        self, tmp_path: Path
    ) -> None:
        (tmp_path / "05_agent_01_a.md").write_text("## Setup\n\n## Setup\n")
        doc = _mk_file(
            "05_agent_00_b.md",
            [
                "[a](05_agent_01_a.md#setup)",
                "[b](05_agent_01_a.md#setup-1)",
                "[c](05_agent_01_a.md#setup-2)",
            ],
        )
        issues = check_broken_internal_links(tmp_path, [doc])
        assert [i.line_no for i in issues] == [3]
        assert "#setup-2" in issues[0].message

    def test_heading_inside_fenced_code_is_not_an_anchor(self, tmp_path: Path) -> None:
        (tmp_path / "05_agent_01_a.md").write_text("```\n## Hidden\n```\n")
        doc = _mk_file("05_agent_00_b.md", ["see [a](05_agent_01_a.md#hidden)"])
        issues = check_broken_internal_links(tmp_path, [doc])
        assert len(issues) == 1
        assert issues[0].severity == "WARNING"

    def test_missing_file_with_anchor_is_still_one_error(self, tmp_path: Path) -> None:
        doc = _mk_file("05_agent_00_b.md", ["see [a](05_agent_99_missing.md#x)"])
        issues = check_broken_internal_links(tmp_path, [doc])
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"

    def test_link_to_file_in_subdirectory_no_issue(self, tmp_path: Path) -> None:
        """docsreorg02 REQ-002: the 'existing files' universe is built via a
        recursive glob, so a bare-filename link still resolves once the
        target file lives in a different `docs/` subfolder than the
        referencing doc."""
        (tmp_path / "22_mcp" / "04_mcp_01_a.md").parent.mkdir(parents=True)
        (tmp_path / "22_mcp" / "04_mcp_01_a.md").write_text("target")
        doc = _mk_file("23_agent/05_agent_00_b.md", ["see [a](04_mcp_01_a.md)"])
        issues = check_broken_internal_links(tmp_path, [doc])
        assert issues == []


# ── check_removed_file_references ────────────────────────────────────────────


class TestCheckRemovedFileReferences:
    def test_reference_to_missing_file_is_error(self, tmp_path: Path) -> None:
        doc = _mk_file("05_agent_00_b.md", ["see `05_agent_99_missing.md`"])
        issues = check_removed_file_references(tmp_path, [doc])
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"

    def test_reference_to_existing_file_no_issue(self, tmp_path: Path) -> None:
        (tmp_path / "05_agent_01_a.md").write_text("target")
        doc = _mk_file("05_agent_00_b.md", ["see `05_agent_01_a.md`"])
        issues = check_removed_file_references(tmp_path, [doc])
        assert issues == []

    def test_historical_marker_line_skipped(self, tmp_path: Path) -> None:
        doc = _mk_file(
            "05_agent_00_b.md",
            ["削除済みの`05_agent_99_missing.md`は統合された"],
        )
        issues = check_removed_file_references(tmp_path, [doc])
        assert issues == []

    def test_reference_to_file_in_subdirectory_no_issue(self, tmp_path: Path) -> None:
        """docsreorg02 REQ-002: same cross-subdirectory guarantee as
        check_broken_internal_links, for the bare-filename-mention check."""
        (tmp_path / "22_mcp" / "04_mcp_01_a.md").parent.mkdir(parents=True)
        (tmp_path / "22_mcp" / "04_mcp_01_a.md").write_text("target")
        doc = _mk_file("23_agent/05_agent_00_b.md", ["see `04_mcp_01_a.md`"])
        issues = check_removed_file_references(tmp_path, [doc])
        assert issues == []


# ── discover_md_files ─────────────────────────────────────────────────────────


class TestDiscoverMdFilesRecursive:
    def test_finds_prefix_matching_file_in_subdirectory(self, tmp_path: Path) -> None:
        """docsreorg02 REQ-001: discover_md_files finds a prefix-matching
        file regardless of which docs/ subfolder it lives in, since the
        physical folder reorganization moves files without renaming them."""
        (tmp_path / "23_agent" / "05_agent_00_b.md").parent.mkdir(parents=True)
        (tmp_path / "23_agent" / "05_agent_00_b.md").write_text("content")
        files = discover_md_files(tmp_path, prefix="05_agent_")
        assert [f.rel_path for f in files] == ["23_agent/05_agent_00_b.md"]

    def test_non_matching_prefix_in_subdirectory_not_found(
        self, tmp_path: Path
    ) -> None:
        (tmp_path / "22_mcp" / "04_mcp_01_a.md").parent.mkdir(parents=True)
        (tmp_path / "22_mcp" / "04_mcp_01_a.md").write_text("content")
        files = discover_md_files(tmp_path, prefix="05_agent_")
        assert files == []


# ── check_command_drift ───────────────────────────────────────────────────────


class TestCheckCommandDrift:
    def test_registered_command_no_issue(self, tmp_path: Path) -> None:
        repo_root = tmp_path
        (repo_root / "scripts" / "agent" / "commands").mkdir(parents=True)
        (
            repo_root / "scripts" / "agent" / "commands" / "command_defs_list.py"
        ).write_text('CommandDef("/help", False, False, "_cmd_help", "help")')
        doc = _mk_file("05_agent_00_b.md", ["run /help to see commands"])
        issues = check_command_drift(tmp_path, [doc], repo_root)
        assert issues == []

    def test_unregistered_command_is_warning(self, tmp_path: Path) -> None:
        repo_root = tmp_path
        (repo_root / "scripts" / "agent" / "commands").mkdir(parents=True)
        (
            repo_root / "scripts" / "agent" / "commands" / "command_defs_list.py"
        ).write_text('CommandDef("/help", False, False, "_cmd_help", "help")')
        doc = _mk_file("05_agent_00_b.md", ["run /db rag stats"])
        issues = check_command_drift(tmp_path, [doc], repo_root)
        assert len(issues) == 1
        assert issues[0].severity == "WARNING"
        assert "/db" in issues[0].message

    def test_log_path_with_command_like_name_is_not_a_reference(
        self, tmp_path: Path
    ) -> None:
        repo_root = tmp_path
        (repo_root / "scripts" / "agent" / "commands").mkdir(parents=True)
        (
            repo_root / "scripts" / "agent" / "commands" / "command_defs_list.py"
        ).write_text('CommandDef("/help", False, False, "_cmd_help", "help")')
        doc = _mk_file("05_agent_00_b.md", ["Logs: `<log_dir>/mdq-mcp.log`"])
        issues = check_command_drift(tmp_path, [doc], repo_root)
        assert issues == []

    def test_historical_marker_line_skipped(self, tmp_path: Path) -> None:
        repo_root = tmp_path
        (repo_root / "scripts" / "agent" / "commands").mkdir(parents=True)
        (
            repo_root / "scripts" / "agent" / "commands" / "command_defs_list.py"
        ).write_text('CommandDef("/help", False, False, "_cmd_help", "help")')
        doc = _mk_file("05_agent_00_b.md", ["/db removed entirely"])
        issues = check_command_drift(tmp_path, [doc], repo_root)
        assert issues == []

    def test_missing_source_file_returns_no_issues(self, tmp_path: Path) -> None:
        doc = _mk_file("05_agent_00_b.md", ["run /db rag stats"])
        issues = check_command_drift(tmp_path, [doc], tmp_path)
        assert issues == []

    def test_keyword_form_command_def_is_registered(self, tmp_path: Path) -> None:
        """`CommandDef(name="/x", ...)` (keyword form) must count as registered."""
        repo_root = tmp_path
        (repo_root / "scripts" / "agent" / "commands").mkdir(parents=True)
        (
            repo_root / "scripts" / "agent" / "commands" / "command_defs_list.py"
        ).write_text('CommandDef(\n    name="/session",\n    prefix=True,\n)')
        doc = _mk_file("05_agent_00_b.md", ["run /session rag-consistency"])
        assert check_command_drift(tmp_path, [doc], repo_root) == []


# ── check_function_references ────────────────────────────────────────────────


class TestCheckFunctionReferences:
    def _repo(self, tmp_path: Path, source: str) -> Path:
        (tmp_path / "scripts").mkdir()
        (tmp_path / "scripts" / "mod.py").write_text(source)
        return tmp_path

    def test_defined_function_no_issue(self, tmp_path: Path) -> None:
        repo = self._repo(tmp_path, "def do_thing():\n    pass\n")
        doc = _mk_file("a.md", ["see `do_thing()`"])
        assert check_function_references(tmp_path, [doc], repo) == []

    def test_undefined_function_is_warning(self, tmp_path: Path) -> None:
        repo = self._repo(tmp_path, "def do_thing():\n    pass\n")
        doc = _mk_file("a.md", ["see `ghost_func()`"])
        issues = check_function_references(tmp_path, [doc], repo)
        assert len(issues) == 1
        assert "ghost_func" in issues[0].message

    def test_class_instantiation_is_accepted(self, tmp_path: Path) -> None:
        repo = self._repo(tmp_path, "class HealthRegistry:\n    pass\n")
        doc = _mk_file("a.md", ["created via `HealthRegistry()`"])
        assert check_function_references(tmp_path, [doc], repo) == []

    def test_deprecated_and_negated_mentions_are_skipped(self, tmp_path: Path) -> None:
        repo = self._repo(tmp_path, "def do_thing():\n    pass\n")
        doc = _mk_file(
            "a.md",
            [
                "the engine `old_engine()` has been deprecated",
                "No separate `other_engine()` method exists",
            ],
        )
        assert check_function_references(tmp_path, [doc], repo) == []

    def test_known_external_callable_is_accepted(self, tmp_path: Path) -> None:
        repo = self._repo(tmp_path, "def do_thing():\n    pass\n")
        doc = _mk_file(
            "a.md",
            [
                "awaits `gather()` and `aclose()`",
                "runs `asyncio.to_thread()`",
                "copies via `shutil.copy2()`",
                "checks with `isinstance()`",
            ],
        )
        assert check_function_references(tmp_path, [doc], repo) == []
