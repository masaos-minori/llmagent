"""tests/tools/test_check_docs_consistency_checks.py

Tests for `check_tool_name_drift()` name-prefix handling,
`check_config_key_presence()` handling of keys that `DbConfig` defaults, the
eventbus/shared/db domain registration of `main()`, and the removed-document-name
rule of `check_removed_file_references`: which doc basenames it reports and which
mentions the same-sentence historical-record exemption covers.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools.check_docs_consistency as cdc
from tools._docs_consistency_lib import (
    Issue,
    check_broken_internal_links,
    check_removed_file_references,
    is_historical_line,
)
from tools._docs_markdown import DocFile
from tools.check_docs_consistency import (
    check_config_key_presence,
    check_tool_name_drift,
)


def _mk_file(lines: list[str]) -> DocFile:
    return DocFile(path=Path("/fake/doc.md"), rel_path="doc.md", lines=lines)


def _repo_with_tool(tmp_path: Path, tool_name: str) -> Path:
    server = tmp_path / "scripts" / "mcp_servers" / "demo"
    server.mkdir(parents=True)
    (server / "svc.py").write_text(f'TOOL_LIST = [{{"name": "{tool_name}"}}]\n')
    return tmp_path


def test_tool_name_prefix_is_not_reported(tmp_path: Path) -> None:
    repo = _repo_with_tool(tmp_path, "demo_do_thing")
    doc = _mk_file(["**Tools:** All prefixed with `demo_`: `demo_do_thing`"])
    assert check_tool_name_drift(tmp_path, [doc], repo) == []


def test_unknown_tool_name_is_still_reported(tmp_path: Path) -> None:
    repo = _repo_with_tool(tmp_path, "demo_do_thing")
    doc = _mk_file(["**Tools:** `demo_missing_tool`"])
    issues = check_tool_name_drift(tmp_path, [doc], repo)
    assert len(issues) == 1
    assert "demo_missing_tool" in issues[0].message


@pytest.fixture()
def _repo_with_db_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "scripts" / "db").mkdir(parents=True)
    (tmp_path / "scripts" / "db" / "config.py").write_text(
        "class DbConfig:\n"
        "    rag_db_path: str\n"
        '    workflow_db_path: str = "/opt/llm/db/workflow.sqlite"\n'
    )
    toml = tmp_path / "agent.toml"
    toml.write_text('rag_db_path = "/opt/llm/db/rag.sqlite"\n')
    monkeypatch.setattr(cdc, "_AGENT_TOML", toml)
    return tmp_path


def test_defaulted_db_path_key_is_not_reported(_repo_with_db_config: Path) -> None:
    doc = _mk_file(["| `workflow.sqlite` | `workflow_db_path` |"])
    assert (
        check_config_key_presence(_repo_with_db_config, [doc], _repo_with_db_config)
        == []
    )


def test_configured_db_path_key_is_not_reported(_repo_with_db_config: Path) -> None:
    doc = _mk_file(["| `rag.sqlite` | `rag_db_path` |"])
    assert (
        check_config_key_presence(_repo_with_db_config, [doc], _repo_with_db_config)
        == []
    )


def test_undefaulted_unset_db_path_key_is_reported(_repo_with_db_config: Path) -> None:
    doc = _mk_file(["| `session.sqlite` | `session_db_path` |"])
    issues = check_config_key_presence(
        _repo_with_db_config, [doc], _repo_with_db_config
    )
    assert len(issues) == 1
    assert "session_db_path" in issues[0].message


def _command_repo(tmp_path: Path, commands: list[str]) -> Path:
    cmd_dir = tmp_path / "scripts" / "agent" / "commands"
    cmd_dir.mkdir(parents=True)
    body = "".join(f'    CommandDef(name="{c}", prefix=False),\n' for c in commands)
    (cmd_dir / "command_defs_list.py").write_text(
        f"_COMMANDS = [\n{body}]\n"
        'REPL_RESERVED_COMMAND_HELP = {"/exit": "Exit the REPL"}\n'
    )
    return tmp_path


def test_reserved_names_are_read_from_the_owner_source(tmp_path: Path) -> None:
    repo = _command_repo(tmp_path, ["/help"])
    assert cdc.extract_reserved_command_names(repo) == frozenset({"/exit"})

    src = repo / "scripts" / "agent" / "commands" / "command_defs_list.py"
    src.write_text(
        "REPL_RESERVED_COMMAND_HELP: dict[str, str] = {\n"
        '    "/exit": "Exit the REPL",\n'
        '    "/quit": "Leave",\n'
        "}\n"
    )
    assert cdc.extract_reserved_command_names(repo) == frozenset({"/exit", "/quit"})


def test_reserved_names_are_empty_without_the_owner_source(tmp_path: Path) -> None:
    assert cdc.extract_reserved_command_names(tmp_path) == frozenset()


@pytest.mark.repo_scan
def test_the_extractor_agrees_with_the_real_owner() -> None:
    import sys

    from tools._docs_consistency_lib import extract_reserved_command_names

    repo_root = Path(__file__).resolve().parents[2]
    scripts = str(repo_root / "scripts")
    sys.path.insert(0, scripts)
    try:
        from agent.commands.command_defs_list import REPL_RESERVED_COMMANDS
    finally:
        sys.path.remove(scripts)

    assert extract_reserved_command_names(repo_root) == REPL_RESERVED_COMMANDS


def _write_agent_docs(docs: Path, index_cmds: list[str], chapter_text: str) -> None:
    agent = docs / "23_agent"
    agent.mkdir(parents=True)
    rows = "".join(f"| `{c}` | purpose |\n" for c in index_cmds)
    (agent / "agent_07_03_registry.md").write_text(
        f"| Command | Purpose |\n|---|---|\n{rows}"
    )
    (agent / "agent_07_07_chapter.md").write_text(chapter_text)


def test_command_coverage_clean(tmp_path: Path) -> None:
    repo = _command_repo(tmp_path, ["/help", "/debug"])
    _write_agent_docs(
        tmp_path / "docs", ["/help", "/debug", "/exit"], "`/help` `/debug`\n"
    )
    assert cdc.check_command_coverage(tmp_path / "docs", repo) == []


def test_command_coverage_reports_missing_index_and_chapter(tmp_path: Path) -> None:
    repo = _command_repo(tmp_path, ["/help", "/debug"])
    _write_agent_docs(tmp_path / "docs", ["/help"], "`/help`\n")
    messages = [i.message for i in cdc.check_command_coverage(tmp_path / "docs", repo)]
    assert any("'/debug'" in m and "Built-in Command Index" in m for m in messages)
    assert any("'/debug'" in m and "per-command chapter" in m for m in messages)
    assert not any("'/help'" in m for m in messages)


def test_command_coverage_reports_unregistered_index_row(tmp_path: Path) -> None:
    repo = _command_repo(tmp_path, ["/help"])
    _write_agent_docs(tmp_path / "docs", ["/help", "/skill"], "`/help`\n")
    issues = cdc.check_command_coverage(tmp_path / "docs", repo)
    assert [i.severity for i in issues] == ["ERROR"]
    assert "'/skill'" in issues[0].message


def test_command_coverage_does_not_match_a_longer_command_name(tmp_path: Path) -> None:
    repo = _command_repo(tmp_path, ["/mem"])
    _write_agent_docs(tmp_path / "docs", ["/mem"], "`/memory`\n")
    messages = [i.message for i in cdc.check_command_coverage(tmp_path / "docs", repo)]
    assert any("per-command chapter" in m for m in messages)


_NEW_DOMAINS = [
    ("eventbus", "24_eventbus"),
    ("shared", "40_shared"),
    ("db", "41_db"),
]


def _docs_tree(tmp_path: Path, subfolder: str, lines: list[str]) -> Path:
    folder = tmp_path / "docs" / subfolder
    folder.mkdir(parents=True)
    (folder / "doc.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return tmp_path / "docs"


@pytest.mark.parametrize(("domain", "subfolder"), _NEW_DOMAINS)
def test_new_domain_valid_reference_is_clean(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], domain: str, subfolder: str
) -> None:
    docs = _docs_tree(tmp_path, subfolder, ["See `scripts/eventbus/db_conn.py`."])
    assert cdc.main(["--domain", domain, "--docs-dir", str(docs)]) == 0
    assert "No issues found." in capsys.readouterr().out


@pytest.mark.parametrize(("domain", "subfolder"), _NEW_DOMAINS)
def test_new_domain_stale_reference_is_a_warning(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], domain: str, subfolder: str
) -> None:
    docs = _docs_tree(
        tmp_path, subfolder, ["See `scripts/eventbus/no_such_module.py`."]
    )
    assert cdc.main(["--domain", domain, "--docs-dir", str(docs)]) == 0
    out = capsys.readouterr().out
    assert "[WARNING]" in out
    assert "scripts/eventbus/no_such_module.py" in out


def test_domain_tables_have_identical_keys_and_existing_folders() -> None:
    keys = set(cdc.DOMAIN_PREFIXES)
    assert keys == set(cdc.DOMAIN_SUBFOLDERS) == set(cdc.DOMAIN_GENERIC_CHECKS)
    for _domain, subfolder in _NEW_DOMAINS:
        assert (cdc.REPO_ROOT / "docs" / subfolder).is_dir()


# ---------------------------------------------------------------------------
# removed-document-name rule: which doc basenames the rule reports, and which
# mentions the same-sentence historical-record exemption covers.
# ---------------------------------------------------------------------------

# The live lines that name a retired Memory identifier as historical record. The
# rule's marker set must keep exempting them; reporting them would fail the
# repository scan that documents are held to.
_PROTECTED_DOCS_LINES: list[tuple[str, int]] = [
    # Line numbers track the live documents; removing the AGENT-001 entry (overview002)
    # shifted every line after it up by 20, so the recorded line moved from 171 to 151.
    # Adding the AGENT-014 entry (ADR-021) moved it back to 171.
    # Removing the MCP-003 and MCP-004 entries moved it up to 131.
    ("docs/00_governance/governance_03_issue-and-uncertainty-management.md", 131),
    ("docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md", 64),
    ("docs/23_agent/agent_08_03_configuration-tools-memory.md", 71),
    ("docs/23_agent/agent_11_02_memory-gate-data-model-search.md", 53),
]


def _removed_name_issues(
    tmp_path: Path,
    lines: list[str],
    *,
    existing_names: list[str] | None = None,
    extra_pages: dict[str, list[str]] | None = None,
) -> list[Issue]:
    """Write a docs tree, run the removed-name rule over it, return the issues.

    `lines` is the page the rule reads and reports against; `existing_names` adds
    basenames that exist on disk, and `extra_pages` adds pages the rule also reads.
    """
    docs_dir = _docs_tree(tmp_path, "23_agent", lines)
    folder = docs_dir / "23_agent"
    files = [_mk_file(lines)]
    for name in existing_names or []:
        (folder / name).write_text(f"# {name}\n", encoding="utf-8")
    for name, extra_lines in (extra_pages or {}).items():
        (folder / name).write_text("\n".join(extra_lines) + "\n", encoding="utf-8")
        files.append(_mk_file(extra_lines))
    return check_removed_file_references(docs_dir, files)


def test_area_prefixed_removed_basename_is_reported(tmp_path: Path) -> None:
    issues = _removed_name_issues(
        tmp_path, ["See `agent_11_99_gone.md` for the earlier split."]
    )
    assert [issue.severity for issue in issues] == ["ERROR"]
    assert "agent_11_99_gone.md" in issues[0].message


def test_two_digit_removed_basename_is_still_reported(tmp_path: Path) -> None:
    issues = _removed_name_issues(tmp_path, ["See `05_gone.md` for the earlier split."])
    assert [issue.severity for issue in issues] == ["ERROR"]
    assert "05_gone.md" in issues[0].message


def test_existing_basename_mention_is_not_reported(tmp_path: Path) -> None:
    name = "agent_11_02_memory-gate-data-model-search.md"
    issues = _removed_name_issues(
        tmp_path, [f"See `{name}` for the gate."], existing_names=[name]
    )
    assert issues == []


def test_same_sentence_historical_marker_is_exempt(tmp_path: Path) -> None:
    issues = _removed_name_issues(
        tmp_path, ["`agent_11_99_gone.md` is historical record of the retired page."]
    )
    assert issues == []


def test_incidental_marker_in_another_sentence_is_reported(tmp_path: Path) -> None:
    issues = _removed_name_issues(
        tmp_path, ["Use `agent_11_99_gone.md`. The issue is resolved."]
    )
    assert [issue.line_no for issue in issues] == [1]
    assert issues[0].severity == "ERROR"


def test_retired_is_a_marker_and_resolved_is_not(tmp_path: Path) -> None:
    issues = _removed_name_issues(
        tmp_path,
        ["`agent_11_97_stale.md` is resolved in the ledger."],
        extra_pages={"retired_page.md": ["`agent_11_98_retired.md` is retired."]},
    )
    assert len(issues) == 1
    assert "agent_11_97_stale.md" in issues[0].message


def test_two_names_on_one_line_are_judged_separately(tmp_path: Path) -> None:
    issues = _removed_name_issues(
        tmp_path,
        ["`agent_11_99_gone.md` is historical record; use `agent_11_98_stale.md`."],
    )
    assert len(issues) == 1
    messages = " ".join(issue.message for issue in issues)
    assert "agent_11_98_stale.md" in messages
    assert "agent_11_99_gone.md" not in messages


def test_root_level_markdown_name_is_not_reported(tmp_path: Path) -> None:
    issues = _removed_name_issues(tmp_path, ["Follow `routing.md` for the task map."])
    assert issues == []


def test_work_item_filename_is_not_reported(tmp_path: Path) -> None:
    issues = _removed_name_issues(
        tmp_path, ["See `20261210-085517_memc006_plan-name.md` for the plan."]
    )
    assert issues == []


@pytest.mark.repo_scan
def test_protected_docs_lines_stay_exempt() -> None:
    for rel_path, line_no in _PROTECTED_DOCS_LINES:
        lines = (cdc.REPO_ROOT / rel_path).read_text(encoding="utf-8").splitlines()
        assert is_historical_line(lines[line_no - 1]), f"{rel_path}:{line_no}"


def test_agent_domain_reports_a_removed_doc_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = ["See `agent_11_99_gone.md` for the earlier split."]
    docs_dir = _docs_tree(tmp_path, "23_agent", lines)
    assert cdc.main(["--domain", "agent", "--docs-dir", str(docs_dir)]) == 1
    out = capsys.readouterr().out
    assert "[ERROR]" in out
    assert "reference to removed/nonexistent doc file `agent_11_99_gone.md`" in out


# ---------------------------------------------------------------------------
# adrval001 internal-link rule: path-bearing links resolve against the linking
# document and a basename collision is reported (AC-3). The fixtures stay red
# until the row-05 resolution and collision scan land (release unit link-gaps).
# ---------------------------------------------------------------------------


def _docs_fixture(
    tmp_path: Path, tree: dict[str, list[str]]
) -> tuple[Path, list[DocFile]]:
    """Write a nested docs tree under tmp_path and discover it the way the
    checkers read the corpus (`discover_md_files`, repo-relative `rel_path`)."""
    from tools._docs_markdown import discover_md_files

    docs_dir = tmp_path / "docs"
    for rel_path, lines in tree.items():
        target = docs_dir / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return docs_dir, discover_md_files(docs_dir)


def _link_issues(
    tmp_path: Path, tree: dict[str, list[str]], linking: str
) -> list[Issue]:
    docs_dir, files = _docs_fixture(tmp_path, tree)
    linking_doc = next(doc for doc in files if doc.rel_path == linking)
    return check_broken_internal_links(docs_dir, [linking_doc])


class TestInternalLinkResolutionAc3:
    def test_valid_nested_links_are_clean_ac3(self, tmp_path: Path) -> None:
        issues = _link_issues(
            tmp_path,
            {
                "a/b.md": ["see [c](c.md)", "see [e](../d/e.md)"],
                "a/c.md": ["target"],
                "d/e.md": ["target"],
            },
            "a/b.md",
        )
        assert issues == []

    def test_broken_nested_link_reported_ac3(self, tmp_path: Path) -> None:
        issues = _link_issues(
            tmp_path,
            {"a/b.md": ["see [gone](sub/gone.md)"]},
            "a/b.md",
        )
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "a/b.md"
        assert issues[0].line_no == 1
        assert "a/sub/gone.md" in issues[0].message

    def test_broken_parent_link_reported_ac3(self, tmp_path: Path) -> None:
        issues = _link_issues(
            tmp_path,
            {"a/b.md": ["see [gone](../d/gone.md)"]},
            "a/b.md",
        )
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "a/b.md"
        assert "d/gone.md" in issues[0].message

    def test_missing_anchor_on_nested_link_reported_ac3(self, tmp_path: Path) -> None:
        issues = _link_issues(
            tmp_path,
            {
                "a/b.md": ["see [e](../d/e.md#nothere)"],
                "d/e.md": ["## Present Section"],
            },
            "a/b.md",
        )
        assert len(issues) == 1
        assert issues[0].severity == "WARNING"
        assert issues[0].file == "a/b.md"
        assert "#nothere" in issues[0].message
        assert "d/e.md" in issues[0].message

    def test_broken_nested_link_with_anchor_reported_ac3(self, tmp_path: Path) -> None:
        issues = _link_issues(
            tmp_path,
            {"a/b.md": ["see [e](../d/gone.md#nothere)"]},
            "a/b.md",
        )
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "a/b.md"
        assert "d/gone.md" in issues[0].message


class TestBasenameCollisionAc3:
    def test_basename_collision_reported_once_ac3(self, tmp_path: Path) -> None:
        docs_dir, files = _docs_fixture(
            tmp_path,
            {"x/collision.md": ["first"], "y/collision.md": ["second"]},
        )
        issues = check_broken_internal_links(docs_dir, files)
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "x/collision.md"
        assert issues[0].line_no == 1
        assert "x/collision.md" in issues[0].message
        assert "y/collision.md" in issues[0].message

    def test_unique_basenames_are_not_collisions_ac3(self, tmp_path: Path) -> None:
        docs_dir, files = _docs_fixture(
            tmp_path, {"x/keep_01_a.md": ["first"], "y/keep_02_b.md": ["second"]}
        )
        assert check_broken_internal_links(docs_dir, files) == []


def test_main_fails_when_the_domain_folder_is_empty(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = tmp_path / "docs"
    (docs / "01_overview").mkdir(parents=True)
    assert cdc.main(["--domain", "overview", "--docs-dir", str(docs)]) == 1
    assert "docs/01_overview/" in capsys.readouterr().err


def test_main_fails_when_the_domain_folder_is_missing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    assert cdc.main(["--domain", "overview", "--docs-dir", str(docs)]) == 1
    assert "docs/01_overview/" in capsys.readouterr().err


def test_main_passes_when_the_domain_folder_has_a_document(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = _docs_tree(tmp_path, "01_overview", ["See `scripts/eventbus/db_conn.py`."])
    assert cdc.main(["--domain", "overview", "--docs-dir", str(docs)]) == 0
    assert "No issues found." in capsys.readouterr().out
