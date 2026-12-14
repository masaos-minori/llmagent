"""tests/tools/test_check_compat_shims.py
Tests for tools/check_compat_shims.py.
"""

from __future__ import annotations

import ast
import re
import re._parser as sre_parse
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tools._compat_leftover_phrases import (
    _MCP_HEALTH_REEXPORT_NAMES,
    GUARDED_DATACLASS_DEFAULTS,
    GUARDED_DEFAULTED_PARAMS,
    LEFTOVER_PHRASES,
    check_attempts_ddl_nullability,
    check_dataclass_field_defaults,
    check_historical_doc_phrases,
    check_optional_guarded_params,
)
from tools._compat_pattern_prefilter import (
    AST_RULE_ANCHORS,
    derive_anchors,
    live_patterns,
    needs_ast_parse,
)
from tools.check_compat_shims import (
    _COMPAT_ANCHORS,
    _COMPAT_RE,
    _HISTORICAL_CONTEXT_MARKERS,
    ADR_PROHIBITED_PATTERNS,
    COMPAT_PATTERNS,
    ROOT_DIR,
    check_adr_prohibited_patterns,
    check_all,
    check_compat_patterns,
    check_doc_symbols,
    check_file_for_issues,
    check_gateless_discovery_construction,
    check_mcp_health_reexport_import,
    check_removed_name_reintroduction,
    load_exceptions,
    main,
    validate_exceptions,
)


class TestRootDirResolution:
    """ROOT_DIR must resolve to the actual repository root.

    Regression test for a bug where an extra `.parent` made ROOT_DIR resolve
    one directory too high, causing main()'s default scan to silently see
    zero files (dirs_to_scan entries all failed their exists() guard).
    """

    def test_root_dir_resolves_to_repository_root(self) -> None:
        assert (ROOT_DIR / "scripts").exists()
        assert (ROOT_DIR / "docs").exists()
        assert (ROOT_DIR / "tests").exists()
        assert (ROOT_DIR / "tools").exists()


class TestPatternDetection:
    """Each new pattern is detected in synthetic input."""

    @pytest.mark.parametrize(
        "phrase",
        [
            "re-export stub",
            "compatibility shim",
            "existing imports continue to work",
            "backward-compatible",
            "_cast_enums",
        ],
    )
    def test_new_pattern_detected_in_synthetic_string(
        self, phrase: str, tmp_path: Path
    ) -> None:
        synthetic = tmp_path / "synthetic_test.py"
        synthetic.write_text(f"# {phrase}\n")
        content = synthetic.read_text()
        matched = any(re.search(pat, content) for pat in COMPAT_PATTERNS.values())
        assert matched, f"Pattern for '{phrase}' was not detected"

    @pytest.mark.parametrize(
        ("text", "should_match"),
        [
            ("run /mdq status", True),
            ("`/mdq`", True),
            ("/opt/llm/db/mdq.sqlite", False),
            ("mdq.sqlite", False),
            ("Logs: <log_dir>/mdq-mcp.log", False),
            ("scripts/mcp_servers/mdq/server.py", False),
        ],
    )
    def test_mdq_command_pattern_matches_command_form_only(
        self, text: str, should_match: bool
    ) -> None:
        pattern = COMPAT_PATTERNS["/mdq command"]
        assert bool(re.search(pattern, text)) is should_match

    @pytest.mark.parametrize(
        ("text", "should_match"),
        [
            ("from agent.workflow.approval_ops import x", True),
            ("request_approval(db, task_id)", True),
            ("await self._gate_approval(task)", True),
            ("raise WorkflowPendingApprovalError(a, b)", True),
            ("ctx.workflow.approval_pending = True", True),
            ("ctx.turn.pending_approval_id", True),
            ("ctx.turn.pending_approval_task_id", True),
            ("run /approve to continue", True),
            ("use `/reject`", True),
            ("event approval_requested", True),
            ("ApprovalDecisionType.APPROVED", False),
            ("audit_approval(ctx, tool, risk, args, decision)", False),
            ("log_approval_decision(ctx, outcome)", False),
            ("require_approval_for = []", False),
            ("a workflow definition with require_approval is rejected", False),
            ("CREATE TABLE IF NOT EXISTS approvals", False),
            ("status = 'pending_approval'", False),
            ("run_approval_gate(ctx)", False),
            ("/approve-docs/index.md", False),
        ],
    )
    def test_approval_gate_patterns_match_removed_names_only(
        self, text: str, should_match: bool
    ) -> None:
        matched = any(
            re.search(pattern, text)
            for key, pattern in COMPAT_PATTERNS.items()
            if "post-execution approval stage removed" in key
            or key in ("/approve command", "/reject command")
        )
        assert matched is should_match

    def test_clean_file_has_no_matches(self, tmp_path: Path) -> None:
        clean = tmp_path / "clean.py"
        clean.write_text("# This file has no compat patterns\n")
        issues = check_compat_patterns(clean.read_text(), clean, set())
        assert issues == []

    def test_allowlisted_file_skipped(self, tmp_path: Path) -> None:
        dirty = tmp_path / "allowlisted.py"
        dirty.write_text("# re-export stub for compatibility\n")
        issues = check_compat_patterns(dirty.read_text(), dirty, {dirty})
        assert issues == []

    @pytest.mark.parametrize(
        ("line", "pattern_name"),
        [
            (
                "Backward-compatible alias for _notify_threshold_breach.",
                "backward-compatible keyword",
            ),
            (
                "backward-compatible alias",
                "backward-compatible keyword",
            ),
            (
                "BACKWARD-COMPATIBLE",
                "backward-compatible keyword",
            ),
            (
                "Re-export stub for models.",
                "re-export stub phrase",
            ),
            (
                "RE-EXPORT STUB",
                "re-export stub phrase",
            ),
            (
                "Backward Compatibility Layer",
                "backward compatibility layer",
            ),
            (
                "Workflow MODE=disabled",
                "Workflow mode=disabled log",
            ),
        ],
    )
    def test_case_variant_forms_flagged(self, line: str, pattern_name: str) -> None:
        content = line + "\n"
        issues = check_compat_patterns(content, Path("scripts/sample.py"), set())
        assert len(issues) == 1
        assert pattern_name in issues[0]

    @pytest.mark.parametrize(
        "line",
        [
            "_MCP_TOOLS = []",
            'hasattr(m, "_MCP_TOOLS")',
            'assert not hasattr(mod, "_MCP_TOOLS")',
            '"_mcp_tools"',
        ],
    )
    def test_mcp_tools_token_form_flagged(self, line: str) -> None:
        content = line + "\n"
        issues = check_compat_patterns(content, Path("scripts/sample.py"), set())
        assert len(issues) == 1
        assert "_MCP_TOOLS" in issues[0]

    @pytest.mark.parametrize(
        "line",
        [
            "async def _cmd_mcp_tools(self) -> None:",
            "await self._cmd_mcp_tools()",
            '"_cmd_mcp_tools",',
            "See also tests/test_mcp_tools_validation.py (requirement 14) for a broader-server,",
            "def test_empty_mcp_tools_attribute_missing_returns_empty_list(self) -> None:",
        ],
    )
    def test_mcp_tools_identifier_substrings_not_flagged(self, line: str) -> None:
        content = line + "\n"
        issues = check_compat_patterns(content, Path("scripts/sample.py"), set())
        assert issues == []

    def test_compat_pattern_inventory_pinned(self) -> None:
        assert len(COMPAT_PATTERNS) == 84
        assert COMPAT_PATTERNS["_MCP_TOOLS"] == r"\b_MCP_TOOLS\b"


class TestAdrProhibitedPatterns:
    """The ADR-scoped check (REQ-002) fires on a seeded pattern and is
    silent otherwise; distinct from COMPAT_PATTERNS's own detection."""

    def test_seeded_pattern_detected_in_synthetic_code(self, tmp_path: Path) -> None:
        dirty = tmp_path / "synthetic.py"
        dirty.write_text("if disable_workflow:\n    pass\n")
        issues = check_adr_prohibited_patterns(dirty.read_text(), dirty, set())
        assert len(issues) == 1
        assert "ADR-001" in issues[0]

    def test_clean_file_has_no_adr_pattern_matches(self, tmp_path: Path) -> None:
        clean = tmp_path / "clean.py"
        clean.write_text("if some_other_flag:\n    pass\n")
        issues = check_adr_prohibited_patterns(clean.read_text(), clean, set())
        assert issues == []

    def test_allowlisted_file_skipped(self, tmp_path: Path) -> None:
        dirty = tmp_path / "allowlisted.py"
        dirty.write_text("if disable_workflow:\n    pass\n")
        issues = check_adr_prohibited_patterns(dirty.read_text(), dirty, {dirty})
        assert issues == []

    def test_adr001_prose_in_docs_is_not_matched(self, tmp_path: Path) -> None:
        """The Japanese ADR-001 prohibition prose must not self-trigger this
        identifier-shaped check."""
        doc = tmp_path / "adr_prose.md"
        doc.write_text(
            "Workflow無効化モードを設けない。Workflowを迂回する直接実行経路を設けない。\n"
        )
        issues = check_adr_prohibited_patterns(doc.read_text(), doc, set())
        assert issues == []

    def test_every_pattern_maps_to_a_real_adr_id(self) -> None:
        for name, (adr_id, pattern) in ADR_PROHIBITED_PATTERNS.items():
            assert re.match(r"^ADR-\d{3}$", adr_id), (
                f"'{name}' maps to malformed ADR id {adr_id!r}"
            )


class TestDirectoryPositionalArgument:
    """A directory passed as a positional file argument must be expanded into its
    contained files (mirroring the no-args scan), not crash with IsADirectoryError.
    """

    def test_directory_with_violation_is_expanded_and_flagged(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        (tmp_path / "dirty.py").write_text("# re-export stub for compatibility\n")
        (tmp_path / "clean.py").write_text("# nothing to see here\n")
        monkeypatch.setattr(sys, "argv", ["check_compat_shims", str(tmp_path)])

        exit_code = main()

        assert exit_code == 1
        assert "dirty.py" in capsys.readouterr().err

    def test_directory_with_no_violations_returns_clean_without_crashing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        (tmp_path / "clean.py").write_text("# nothing to see here\n")
        monkeypatch.setattr(sys, "argv", ["check_compat_shims", str(tmp_path)])

        exit_code = main()

        assert exit_code == 0

    def test_relative_directory_argument_does_not_crash(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Regression test: expanded glob results must be resolved to absolute
        paths, or filepath.relative_to(ROOT_DIR) raises ValueError for any
        relative directory argument that yields a match or allowlist check."""
        (tmp_path / "clean.py").write_text("# nothing to see here\n")
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(sys, "argv", ["check_compat_shims", "."])

        exit_code = main()

        assert exit_code == 0


def _check(content: str) -> list[str]:
    return check_compat_patterns(content, Path("scripts/test.py"), set())


class TestWorkflowEnforcementPatterns:
    """Each workflow enforcement pattern is detected in synthetic input."""

    def test_detects_workflow_mode_field_reference(self) -> None:
        assert any(
            "workflow_mode field reference" in i
            for i in _check("workflow_mode: str = 'auto'")
        )

    def test_detects_allow_startup_fallback(self) -> None:
        assert any(
            "allow_startup_fallback" in i
            for i in _check("if self.allow_startup_fallback():")
        )

    def test_detects_is_workflow_enabled(self) -> None:
        assert any(
            "is_workflow_enabled" in i
            for i in _check("if not policy.is_workflow_enabled():")
        )

    def test_detects_requires_startup_definition(self) -> None:
        assert any(
            "requires_startup_definition" in i
            for i in _check("policy.requires_startup_definition()")
        )

    def test_detects_allow_turn_fallback(self) -> None:
        assert any(
            "allow_turn_fallback" in i
            for i in _check("if policy.allow_turn_fallback():")
        )

    def test_detects_workflow_mode_disabled_string(self) -> None:
        assert any(
            "workflow_mode=disabled" in i for i in _check('workflow_mode="disabled"')
        )

    def test_detects_workflow_mode_auto_string(self) -> None:
        assert any("workflow_mode=auto" in i for i in _check('workflow_mode="auto"'))

    def test_detects_workflow_mode_disabled_log(self) -> None:
        assert any(
            "Workflow mode=disabled" in i
            for i in _check('logger.info("Workflow mode=disabled")')
        )

    def test_detects_direct_llm_path_phrase(self) -> None:
        assert any("direct LLM path" in i for i in _check("# direct LLM path fallback"))

    def test_detects_direct_execution_fallback_phrase(self) -> None:
        assert any(
            "direct-execution fallback" in i
            for i in _check("# direct-execution fallback")
        )

    def test_detects_workflow_execution_policy_import(self) -> None:
        assert any(
            "WorkflowExecutionPolicy import" in i
            for i in _check(
                "from agent.workflow_execution_policy import WorkflowExecutionPolicy"
            )
        )

    def test_detects_workflow_execution_policy_module_import(self) -> None:
        assert any(
            "workflow_execution_policy module import" in i
            for i in _check("import workflow_execution_policy")
        )

    def test_allowlisted_file_not_flagged(self) -> None:
        issues = check_compat_patterns(
            "workflow_mode: str = 'auto'",
            Path("scripts/test.py"),
            {Path("scripts/test.py")},
        )
        assert issues == []

    def test_unrelated_mode_assignment_not_flagged(self) -> None:
        issues = _check('display_mode = "compact"')
        assert not any("workflow_mode field reference" in i for i in issues)


class TestRemovedNameReintroduction:
    """check_removed_name_reintroduction() — compatterms REQ-003's
    simple-absence case: `_update_null_fill` and the ToolRouteResolver+
    server_configs co-occurrence, both scoped to docs/*.md only, both
    exempted inside historical/resolved context."""

    def test_update_null_fill_flagged_outside_historical_context(
        self, tmp_path: Path
    ) -> None:
        doc = tmp_path / "example.md"
        doc.write_text("`_update_null_fill()` is the current fallback path.\n")
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert len(issues) == 1
        assert "_update_null_fill" in issues[0]

    def test_update_null_fill_exempted_in_historical_context(
        self, tmp_path: Path
    ) -> None:
        doc = tmp_path / "example.md"
        doc.write_text(
            "**Status**: removed\n\n"
            "This entry records that `_update_null_fill()` was removed.\n"
        )
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert issues == []

    def test_non_markdown_file_is_not_checked(self, tmp_path: Path) -> None:
        py_file = tmp_path / "example.py"
        py_file.write_text("# _update_null_fill() is current\n")
        issues = check_removed_name_reintroduction(py_file.read_text(), py_file)
        assert issues == []

    def test_tool_route_resolver_server_configs_flagged_same_section(
        self, tmp_path: Path
    ) -> None:
        doc = tmp_path / "example.md"
        doc.write_text(
            "## ToolRouteResolver\n\n"
            "- **Configuration:** accepts `server_configs` for backward "
            "compatibility.\n"
        )
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert len(issues) == 1
        assert "ToolRouteResolver+server_configs" in issues[0]

    def test_tool_route_resolver_server_configs_exempted_in_historical_section(
        self, tmp_path: Path
    ) -> None:
        doc = tmp_path / "example.md"
        doc.write_text(
            "## ToolRouteResolver (removed)\n\n"
            "- **Removed:** previously accepted `server_configs`.\n"
        )
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert issues == []

    @pytest.mark.parametrize(
        "denial",
        [
            "## ToolRouteResolver\n\n"
            "- **Config:** no `server_configs` parameter is accepted.\n",
            "## ToolRouteResolver\n\n"
            "- **Config:** No `server_configs` parameter exists.\n",
            "## ToolRouteResolver\n\n"
            "- **Config:** `server_configs` does not exist as a "
            "constructor argument.\n",
        ],
    )
    def test_tool_route_resolver_server_configs_negation_not_flagged(
        self, denial: str, tmp_path: Path
    ) -> None:
        """A `server_configs` mention that denies the stale resolver argument
        (any casing, any of the observed phrasings) documents the absence and
        must not be flagged, even though ToolRouteResolver and server_configs
        co-occur in the same section."""
        doc = tmp_path / "example.md"
        doc.write_text(denial)
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert issues == []

    def test_server_configs_alone_without_class_name_not_flagged(
        self, tmp_path: Path
    ) -> None:
        """server_configs unrelated to ToolRouteResolver (e.g. ToolExecutor's
        own, still-current field) must not be flagged."""
        doc = tmp_path / "example.md"
        doc.write_text(
            "## ToolExecutor\n\n"
            "- **Configuration:** `server_configs` is the active MCP "
            "execution configuration.\n"
        )
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert issues == []


class TestRemovedCommandNamePatterns:
    """GV-017: the four removed slash-command names are reintroduced-as-current
    only when they appear in slash-command form; ordinary words and
    historical-context mentions are exempt."""

    @pytest.mark.parametrize(
        ("name", "usage"),
        [
            ("/diff", "Run /diff to see what changed this session."),
            ("/system", "Type /system coding to switch presets."),
            ("/audit", "Use /audit tail to browse recent events."),
            ("/workflow", "Invoke /workflow to run the pipeline."),
        ],
    )
    def test_removed_command_names_flagged_as_current(
        self, name: str, usage: str, tmp_path: Path
    ) -> None:
        doc = tmp_path / "example.md"
        doc.write_text(f"{usage}\n")
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert any(name in issue for issue in issues), (
            f"Expected {name!r} to be flagged as a current-spec reintroduction"
        )

    @pytest.mark.parametrize("word", ["diff", "system", "audit", "workflow"])
    def test_bare_words_not_flagged(self, word: str, tmp_path: Path) -> None:
        """Ordinary prose uses of the removed names must not false-positive."""
        doc = tmp_path / "example.md"
        doc.write_text(
            f"This section discusses the {word} tool and its {word} behavior.\n"
        )
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert issues == []

    def test_removed_names_exempted_in_historical_context(self, tmp_path: Path) -> None:
        doc = tmp_path / "example.md"
        doc.write_text(
            "**Status**: removed\n\n"
            "Previously you could run /diff, /system, /audit, and /workflow.\n"
        )
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert issues == []

    @pytest.mark.parametrize(
        ("text", "should_match"),
        [
            # Slash-command form — a genuine reintroduction, must be flagged.
            ("Run /diff to see what changed this session.", True),
            ("Use `/audit` tail to browse recent events.", True),
            # Path/filename/identifier substrings — the GV-017 false positives
            # that the tightened matcher must reject.
            ("`scripts/mcp_servers/audit.py` exports AuditRecord.", False),
            ("`scripts/eventbus/audit.py` writes the audit log.", False),
            ("tail -f <log_dir>/audit.log | jq .", False),
            ("`dict/system.dic` is the external Sudachi dictionary.", False),
            ("Routing/audit/Config gates unauthorized access.", False),
            ("`agent/workflow/workflow_engine.py` manages stages.", False),
            ("`tests/agent/workflow/test_workflow_loader.py` rejects it.", False),
        ],
    )
    def test_removed_slash_command_matches_command_form_only(
        self, text: str, should_match: bool, tmp_path: Path
    ) -> None:
        """GV-017: the removed slash-command names match only in command form;
        path separators, filenames, and identifier substrings must not."""
        doc = tmp_path / "example.md"
        doc.write_text(f"{text}\n")
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert (len(issues) > 0) == should_match


class TestLeftoverPhrases:
    """REQ-003 / REQ-002 positive, negative, scope, and two-line coverage for the
    eleven path-scoped leftover phrases in
    tools/_compat_leftover_phrases.LEFTOVER_PHRASES. Fixture phrases are built by
    concatenating two halves at runtime so no full leftover phrase appears as a
    single literal in this scanned test file (REQ-003 keeps
    compat_exceptions.toml unchanged)."""

    # name -- (first half, second half): the halves concatenate to a string that
    # matches the pattern. Split mid-phrase so neither half is itself a leftover
    # phrase literal.
    _LEFTOVER_EXAMPLE_HALVES: dict[str, tuple[str, str]] = {
        "Extracted from": ("Extracted from the retired", " loader."),
        "Refactored:": ("Refactored: now delegates", " to the new module."),
        "Precedent:": ("Precedent: an earlier", " version did this."),
        "signature stability": (
            "We preserve signature",
            " stability across releases.",
        ),
        "re-exported for": ("re-exported for older", " callers."),
        "predates": ("This predates the", " migration."),
        "user-approved": ("user-approved", " fallback"),
        "pre-migration gate|database": ("pre-migration", " gate check"),
        "additive (wire) field": ("additive wire", " field"),
        "bypass(es) build_db_config": ("bypasses build_db_config", " here"),
        "mirror... exactly": ("mirror the contract", " exactly"),
    }

    def _write_in_scope(self, tmp_path: Path, name: str) -> Path:
        first, second = self._LEFTOVER_EXAMPLE_HALVES[name]
        example = first + second
        prefix = LEFTOVER_PHRASES[name][1][0]  # first path prefix, e.g. "scripts/"
        scope_dir = tmp_path / prefix.strip("/")
        scope_dir.mkdir(parents=True, exist_ok=True)
        doc = scope_dir / "note.md"
        doc.write_text(example + "\n")
        return doc

    @pytest.mark.parametrize("name", sorted(LEFTOVER_PHRASES))
    def test_leftover_phrase_flagged_in_scope(self, tmp_path: Path, name: str) -> None:
        """AC-1: every leftover phrase is flagged when written inside its scope."""
        doc = self._write_in_scope(tmp_path, name)
        issues = check_all(doc.read_text(), doc, allowlist=set())
        assert any(name in issue for issue in issues), (name, issues)

    def test_leftover_phrase_main_exits_nonzero(self, tmp_path: Path) -> None:
        """AC-1: main() exits 1 on such a file (end-to-end via subprocess)."""
        tools_dir = tmp_path / "tools"
        tools_dir.mkdir()
        shutil.copy(
            ROOT_DIR / "tools" / "check_compat_shims.py",
            tools_dir / "check_compat_shims.py",
        )
        shutil.copy(
            ROOT_DIR / "tools" / "_compat_leftover_phrases.py",
            tools_dir / "_compat_leftover_phrases.py",
        )
        shutil.copy(
            ROOT_DIR / "tools" / "_compat_pattern_prefilter.py",
            tools_dir / "_compat_pattern_prefilter.py",
        )
        doc = self._write_in_scope(tmp_path, "Extracted from")
        result = subprocess.run(
            [sys.executable, str(tools_dir / "check_compat_shims.py"), str(doc)],
            cwd=tmp_path,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 1

    def test_two_line_mirror_split_flagged(self, tmp_path: Path) -> None:
        """AC-2: `mirror... exactly` split across adjacent lines is flagged."""
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        doc = scripts_dir / "note.md"
        doc.write_text("We mirror\nthe interface exactly\n")
        issues = check_all(doc.read_text(), doc, allowlist=set())
        assert any("mirror... exactly" in issue for issue in issues)

    def test_bare_bypass_outside_rag_scope_not_flagged(self, tmp_path: Path) -> None:
        """`bypass build_db_config` is scoped to scripts/rag/; under scripts/ only
        (not rag/) it is outside its prefix and must not be flagged."""
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        doc = scripts_dir / "note.md"
        doc.write_text("This bypasses build_db_config during setup.\n")
        assert check_all(doc.read_text(), doc, allowlist=set()) == []

    def test_replaces_oldest_turns_not_flagged(self, tmp_path: Path) -> None:
        """Prose that is not one of the eleven phrases produces no issue."""
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        doc = scripts_dir / "note.md"
        doc.write_text("replaces the oldest turns in the queue.\n")
        assert check_all(doc.read_text(), doc, allowlist=set()) == []

    def test_unrelated_additive_prose_not_flagged(self, tmp_path: Path) -> None:
        """`additive` without the `field` tail (out of scope for its pattern) is
        not flagged."""
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        doc = scripts_dir / "note.md"
        doc.write_text("The additive process improved throughput.\n")
        assert check_all(doc.read_text(), doc, allowlist=set()) == []

    def test_in_scope_phrase_outside_prefix_not_flagged(self, tmp_path: Path) -> None:
        """`Extracted from` is scoped to scripts/; the same phrase under docs/ is
        outside its prefix and must not be flagged."""
        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        doc = docs_dir / "note.md"
        doc.write_text("Extracted from the retired loader.\n")
        assert check_all(doc.read_text(), doc, allowlist=set()) == []

    def test_historical_marker_set_is_minimal(self) -> None:
        """AC-4: the reduced historical-context marker set is exactly
        {legacy, removed}."""
        assert _HISTORICAL_CONTEXT_MARKERS == frozenset({"legacy", "removed"})


class TestCheckAllRemovedNamesGating:
    """check_all()'s `include_removed_names` defaults to False so the
    existing .pre-commit-config.yaml wiring (a bare invocation with no
    flags) is unaffected by this new, currently-non-compliant check."""

    def test_default_does_not_include_removed_names_check(self, tmp_path: Path) -> None:
        doc = tmp_path / "example.md"
        doc.write_text("`_update_null_fill()` is the current fallback path.\n")
        issues = check_all(doc.read_text(), doc, allowlist=set())
        assert issues == []

    def test_opt_in_includes_removed_names_check(self, tmp_path: Path) -> None:
        doc = tmp_path / "example.md"
        doc.write_text("`_update_null_fill()` is the current fallback path.\n")
        issues = check_all(
            doc.read_text(), doc, allowlist=set(), include_removed_names=True
        )
        assert len(issues) == 1


class TestManifestValidation:
    """validate_exceptions() enforces the manifest schema (REQ-002): required
    fields, a known category, a parseable non-past expires date, and unique ids.
    Each defect prints to stderr and raises SystemExit(1) naming the id."""

    def _entry(self, **overrides: str) -> str:
        fields = {
            "id": "test-id",
            "path": "tests/agent/test_x.py",
            "reason": "because",
            "owner": "Repository owner",
            "expires": "2027-01-01",
            "removal_condition": "when done",
            "category": "fixture",
        }
        fields.update(overrides)
        body = "[[compatibility_exceptions]]\n"
        for key, value in fields.items():
            body += f'{key} = "{value}"\n'
        return body

    def _write(self, tmp_path: Path, body: str) -> Path:
        path = tmp_path / "compat_exceptions.toml"
        path.write_text(body)
        return path

    def test_valid_manifest_passes(self, tmp_path: Path) -> None:
        path = self._write(tmp_path, self._entry())
        entries, _, _ = load_exceptions(path)
        validate_exceptions(entries)  # must not raise

    def test_missing_field_fails_naming_id(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        path = self._write(
            tmp_path,
            self._entry(reason=""),  # drop reason via empty string
        )
        # _entry builds `reason = ""`; load then validate.
        entries, _, _ = load_exceptions(path)
        with pytest.raises(SystemExit) as exc:
            validate_exceptions(entries)
        assert exc.value.code == 1
        err = capsys.readouterr().err
        assert "test-id" in err
        assert "reason" in err

    def test_unknown_category_fails_naming_id(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        path = self._write(tmp_path, self._entry(category="bogus"))
        entries, _, _ = load_exceptions(path)
        with pytest.raises(SystemExit) as exc:
            validate_exceptions(entries)
        assert exc.value.code == 1
        err = capsys.readouterr().err
        assert "test-id" in err
        assert "bogus" in err

    def test_unparseable_date_fails_naming_id(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        path = self._write(tmp_path, self._entry(expires="not-a-date"))
        entries, _, _ = load_exceptions(path)
        with pytest.raises(SystemExit) as exc:
            validate_exceptions(entries)
        assert exc.value.code == 1
        err = capsys.readouterr().err
        assert "test-id" in err

    def test_expired_date_fails_naming_id(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        path = self._write(tmp_path, self._entry(expires="2000-01-01"))
        entries, _, _ = load_exceptions(path)
        with pytest.raises(SystemExit) as exc:
            validate_exceptions(entries)
        assert exc.value.code == 1
        err = capsys.readouterr().err
        assert "test-id" in err

    def test_duplicate_id_fails_naming_id(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        body = self._entry(id="dup") + "\n" + self._entry(id="dup")
        path = self._write(tmp_path, body)
        entries, _, _ = load_exceptions(path)
        with pytest.raises(SystemExit) as exc:
            validate_exceptions(entries)
        assert exc.value.code == 1
        err = capsys.readouterr().err
        assert "dup" in err


class TestManifestParity:
    """Final no-compatibility manifest (plan 20261107-064415 REQ-003): exactly 18
    `fixture` entries plus the checker's own path, exempted via the dedicated
    [checker_self_reference] table rather than an exception entry. Production-
    category doc paths (the 3 former migration entries and the former
    compatibility entry) are absent from the allowlist."""

    def test_entry_count_and_categories(self) -> None:
        entries, _, _ = load_exceptions(ROOT_DIR / "tools" / "compat_exceptions.toml")
        assert len(entries) == 18
        assert all(e["category"] == "fixture" for e in entries)

    def test_loaded_paths_match_needed_paths(self) -> None:
        _, allowlist, _ = load_exceptions(ROOT_DIR / "tools" / "compat_exceptions.toml")
        expected = {
            ROOT_DIR / "scripts/shared/tool_registry.py",
            ROOT_DIR / "tests/agent/commands/test_cmd_registry_note_removal.py",
            ROOT_DIR / "tests/agent/commands/test_removed_commands.py",
            ROOT_DIR / "tests/agent/services/test_mcp_tool_discovery.py",
            ROOT_DIR / "tests/agent/services/test_mcp_tool_discovery_posture_gate.py",
            ROOT_DIR / "tests/agent/shared/test_startup_validation_pipeline.py",
            ROOT_DIR / "tests/agent/test_rag_get_cfg.py",
            ROOT_DIR / "tests/agent/test_startup_mcp_starter.py",
            ROOT_DIR / "tests/conftest.py",
            ROOT_DIR / "tests/db/test_create_schema.py",
            ROOT_DIR / "tests/deploy/test_init_db_schema_gate.py",
            ROOT_DIR / "tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py",
            ROOT_DIR
            / "tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py",
            ROOT_DIR / "tests/mcp_servers/test_mcp_tool_schema_exports.py",
            ROOT_DIR / "tests/shared/test_tool_registry.py",
            ROOT_DIR / "tests/shared/test_tool_registry_counts.py",
            ROOT_DIR / "tests/shared/test_tool_registry_reset_protection.py",
            ROOT_DIR / "tests/tools/test_check_compat_shims.py",
            ROOT_DIR / "tools/check_compat_shims.py",
        }
        assert allowlist == expected
        assert len(expected) == 19  # 18 fixture entries + checker self-reference
        assert all(p.exists() for p in allowlist)

    def test_production_category_paths_absent(self) -> None:
        _, allowlist, _ = load_exceptions(ROOT_DIR / "tools" / "compat_exceptions.toml")
        for stale in (
            ROOT_DIR / "docs/22_mcp/mcp_00_document-guide.md",
            ROOT_DIR / "docs/22_mcp/mcp_07_tool_schema_export_policy.md",
            ROOT_DIR
            / "docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md",
        ):
            assert stale not in allowlist


class TestProductionCategoryZero:
    """REQ-003 / AC-001 (plan 20261107-064415): production-category manifest
    entries are rejected. `migration`, `compatibility`, and `fallback` are known
    categories but forbidden; only `fixture` passes. The subprocess tests copy
    the checker under a temporary repo root so its __file__-based ROOT_DIR
    resolves to the tmp manifest."""

    def _manifest(self, tmp_path: Path, category: str) -> Path:
        tools_dir = tmp_path / "tools"
        tools_dir.mkdir(exist_ok=True)
        path = tools_dir / "compat_exceptions.toml"
        path.write_text(
            "[[compatibility_exceptions]]\n"
            'id = "bad-entry"\n'
            'path = "docs/x.md"\n'
            'reason = "stale tolerance"\n'
            'owner = "Repository owner"\n'
            'expires = "2027-01-01"\n'
            'removal_condition = "when done"\n'
            f'category = "{category}"\n'
        )
        return path

    @pytest.mark.parametrize(
        "category", ["migration", "compatibility", "fallback", "production"]
    )
    def test_non_fixture_category_rejected_naming_id(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], category: str
    ) -> None:
        entries, _, _ = load_exceptions(self._manifest(tmp_path, category))
        with pytest.raises(SystemExit) as exc:
            validate_exceptions(entries)
        assert exc.value.code == 1
        err = capsys.readouterr().err
        assert "bad-entry" in err

    def test_fixture_category_passes(self, tmp_path: Path) -> None:
        entries, _, _ = load_exceptions(self._manifest(tmp_path, "fixture"))
        validate_exceptions(entries)  # must not raise

    def test_subprocess_main_blocks_production_manifest(self, tmp_path: Path) -> None:
        self._manifest(tmp_path, "migration")
        checker = tmp_path / "tools" / "check_compat_shims.py"
        shutil.copy(ROOT_DIR / "tools" / "check_compat_shims.py", checker)
        # The checker imports the leftover-phrase and prefilter helpers at module
        # load, so the copied tools/ dir must carry both (plan 20261112-122408;
        # the prefilter is the import added by plan 20261213-162301).
        shutil.copy(
            ROOT_DIR / "tools" / "_compat_leftover_phrases.py",
            tmp_path / "tools" / "_compat_leftover_phrases.py",
        )
        shutil.copy(
            ROOT_DIR / "tools" / "_compat_pattern_prefilter.py",
            tmp_path / "tools" / "_compat_pattern_prefilter.py",
        )
        docs_dir = tmp_path / "docs"
        docs_dir.mkdir(exist_ok=True)
        (docs_dir / "x.md").write_text("nothing here\n")
        result = subprocess.run(
            [sys.executable, str(checker), "--check-removed-names"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 1
        assert "bad-entry" in result.stderr

    # Scans the whole repository in a subprocess; iteration runs deselect it.
    @pytest.mark.repo_scan
    def test_real_repo_manifest_passes(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT_DIR / "tools" / "check_compat_shims.py"),
                "--check-removed-names",
                "--check-doc-symbols",
            ],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr


class TestDocClaimPatterns:
    """REQ-002 self-tests: the five migration-claim phrases are flagged in
    present-tense docs prose and exempted by the 10-line historical-context
    window. The sentences are synthetic — the live corpus is already
    historical-context-exempt, so quoting live text here would assert the
    opposite of the intended behavior."""

    @pytest.mark.parametrize(
        "sentence",
        [
            "Operators apply migrations during every deploy.",
            "The workflow database uses a forward-only migration on startup.",
            "The migration ledger tracks the applied versions.",
            "The schema migrates forward when the service opens it.",
            "The verified-backup gate admits the file before changes.",
        ],
    )
    def test_claim_phrase_flagged(self, tmp_path: Path, sentence: str) -> None:
        doc = tmp_path / "example.md"
        doc.write_text(sentence + "\n")
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert len(issues) == 1

    @pytest.mark.parametrize(
        "marker",
        ["legacy", "removed"],
    )
    def test_claim_phrase_exempted_with_marker_above(
        self, tmp_path: Path, marker: str
    ) -> None:
        doc = tmp_path / "example.md"
        doc.write_text(
            f"**Status**: {marker}\n\n"
            "The migration ledger tracks the applied versions.\n"
        )
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert issues == []

    def test_claim_phrase_exempted_marker_same_line(self, tmp_path: Path) -> None:
        doc = tmp_path / "example.md"
        doc.write_text("removed: the migration ledger tracks versions\n")
        issues = check_removed_name_reintroduction(doc.read_text(), doc)
        assert issues == []


class TestCheckerSelfReference:
    """The checker source stays exempt through the dedicated
    [checker_self_reference] table (not an exception entry), and doc paths
    formerly covered by the deleted `check-compat-shims-source` entry are no
    longer exempt."""

    def test_checker_source_exempted_via_table(self) -> None:
        entries, allowlist, _ = load_exceptions(
            ROOT_DIR / "tools" / "compat_exceptions.toml"
        )
        assert ROOT_DIR / "tools" / "check_compat_shims.py" in allowlist
        assert all(e["category"] == "fixture" for e in entries)

    def test_dirty_doc_not_exempt(self, tmp_path: Path) -> None:
        _, allowlist, _ = load_exceptions(ROOT_DIR / "tools" / "compat_exceptions.toml")
        doc = tmp_path / "some_doc.md"
        doc.write_text(
            "This module keeps a backward compatibility layer for old clients.\n"
        )
        issues = check_all(doc.read_text(), doc, allowlist, include_removed_names=True)
        assert any("backward compatibility layer" in issue for issue in issues)


class TestDocSymbolExitCode:
    """--check-doc-symbols findings are blocking: each one fails the run."""

    def _run(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        findings: list[SimpleNamespace],
    ) -> int:
        (tmp_path / "clean.py").write_text("# nothing to see here\n")
        monkeypatch.setattr(
            "tools.check_compat_shims.check_doc_symbols", lambda *_a, **_k: findings
        )
        monkeypatch.setattr(
            sys,
            "argv",
            ["check_compat_shims", "--check-doc-symbols", str(tmp_path)],
        )
        return main()

    def test_finding_fails_the_run(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        finding = SimpleNamespace(file="docs/x.md", line_no=3, message="stale `f()`")
        assert self._run(tmp_path, monkeypatch, [finding]) == 1

    def test_no_finding_passes(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        assert self._run(tmp_path, monkeypatch, []) == 0


class TestDocSymbolStage:
    """check_doc_symbols() drops names defined under tools/
    and manifest allowances, reports genuine stale references, and skips
    historical-context lines. The live corpus is clean once allowances apply.

    NOTE: check_function_references() bails out when repo_root has no scripts/
    directory (extract_defined_function_names() returns an empty index), so every
    temp-repo test below creates an empty scripts/ first.
    """

    def _docs_dir(self, tmp_path: Path) -> Path:
        docs = tmp_path / "docs"
        docs.mkdir()
        return docs

    def _ensure_repo(self, tmp_path: Path) -> None:
        (tmp_path / "scripts").mkdir(exist_ok=True)

    def test_live_manifest_is_clean(self) -> None:
        _, _, allowances = load_exceptions(
            ROOT_DIR / "tools" / "compat_exceptions.toml"
        )
        assert check_doc_symbols(ROOT_DIR, ROOT_DIR / "docs", allowances) == []

    def test_stale_reference_reported(self, tmp_path: Path) -> None:
        self._ensure_repo(tmp_path)
        docs = self._docs_dir(tmp_path)
        (docs / "example.md").write_text("Call `nonexistent_symbol()` to proceed.\n")
        issues = check_doc_symbols(tmp_path, docs, frozenset())
        assert len(issues) == 1
        assert "nonexistent_symbol" in issues[0].message

    def test_scripts_defined_function_not_reported(self, tmp_path: Path) -> None:
        self._ensure_repo(tmp_path)
        docs = self._docs_dir(tmp_path)
        (docs / "example.md").write_text("Call `existing_script_func()`.\n")
        scripts = tmp_path / "scripts"
        (scripts / "mod.py").write_text("def existing_script_func():\n    pass\n")
        assert check_doc_symbols(tmp_path, docs, frozenset()) == []

    def test_historical_context_line_not_reported(self, tmp_path: Path) -> None:
        self._ensure_repo(tmp_path)
        docs = self._docs_dir(tmp_path)
        (docs / "example.md").write_text(
            "**Status**: resolved\n\n`old_func()` was removed.\n"
        )
        assert check_doc_symbols(tmp_path, docs, frozenset()) == []

    def test_allowance_not_reported(self, tmp_path: Path) -> None:
        self._ensure_repo(tmp_path)
        docs = self._docs_dir(tmp_path)
        (docs / "example.md").write_text("Call `allowed_name()`.\n")
        assert check_doc_symbols(tmp_path, docs, frozenset({"allowed_name"})) == []

    def test_tools_defined_function_not_reported(self, tmp_path: Path) -> None:
        self._ensure_repo(tmp_path)
        docs = self._docs_dir(tmp_path)
        (docs / "example.md").write_text("Call `tool_local_func()`.\n")
        tools_dir = tmp_path / "tools"
        tools_dir.mkdir()
        (tools_dir / "helper.py").write_text("def tool_local_func():\n    pass\n")
        assert check_doc_symbols(tmp_path, docs, frozenset()) == []


class TestMcpHealthReexportImport:
    """AST rule: shared.mcp_config must not be a source of Health names."""

    def test_multiline_reexport_import_is_flagged(self) -> None:
        content = (
            "from shared.mcp_config import (\n"
            "    McpServerConfig,\n"
            "    McpServerHealthRegistry,\n"
            "    McpServerHealthState,\n"
            ")\n"
        )
        issues = check_mcp_health_reexport_import(content, Path("scripts/test.py"))
        assert len(issues) == 2
        assert "shared.mcp_config" in issues[0] and ":1:" in issues[0]

    def test_canonical_import_is_clean(self) -> None:
        content = "from shared.mcp_health import McpServerHealthState\n"
        assert check_mcp_health_reexport_import(content, Path("scripts/test.py")) == []

    def test_other_mcp_config_names_are_clean(self) -> None:
        content = "from shared.mcp_config import McpServerConfig, TransportType\n"
        assert check_mcp_health_reexport_import(content, Path("scripts/test.py")) == []

    def test_non_python_file_is_skipped(self) -> None:
        content = "from shared.mcp_config import McpServerHealthState\n"
        assert check_mcp_health_reexport_import(content, Path("docs/test.md")) == []


class TestGatelessDiscoveryConstruction:
    """AST rule: McpToolDiscoveryService requires the posture_gates argument."""

    def test_gateless_construction_is_flagged(self) -> None:
        content = "svc = McpToolDiscoveryService(ctx)\n"
        issues = check_gateless_discovery_construction(content, Path("scripts/test.py"))
        assert len(issues) == 1
        assert "posture_gates" in issues[0] and ":1:" in issues[0]

    def test_keyword_gates_construction_is_clean(self) -> None:
        content = "svc = McpToolDiscoveryService(ctx, posture_gates=gates)\n"
        assert (
            check_gateless_discovery_construction(content, Path("scripts/test.py"))
            == []
        )

    def test_positional_gates_construction_is_clean(self) -> None:
        content = "svc = McpToolDiscoveryService(ctx, gates)\n"
        assert (
            check_gateless_discovery_construction(content, Path("scripts/test.py"))
            == []
        )

    def test_multiline_gateless_construction_is_flagged(self) -> None:
        content = "svc = McpToolDiscoveryService(\n    ctx,\n)\n"
        issues = check_gateless_discovery_construction(content, Path("tests/test.py"))
        assert len(issues) == 1


class TestNewAstRulesWiring:
    def test_check_all_runs_both_new_rules_by_default(self) -> None:
        content = (
            "from shared.mcp_config import McpServerHealthState\n"
            "svc = McpToolDiscoveryService(ctx)\n"
        )
        issues = check_all(content, Path("scripts/test.py"), allowlist=set())
        assert any("removed shared.mcp_config re-export path" in i for i in issues)
        assert any("without posture_gates" in i for i in issues)

    def test_allowlisted_negative_test_file_is_exempt(self) -> None:
        content = "with pytest.raises(TypeError):\n    McpToolDiscoveryService(ctx)\n"
        path = Path("tests/agent/services/test_mcp_tool_discovery_posture_gate.py")
        assert check_all(content, path, allowlist={path}) == []


class TestContractDataclassDefaults:
    """REQ-001 (compat004): a reintroduced default on a guarded dataclass field fails."""

    def _issues(self, source: str) -> list[str]:
        return check_dataclass_field_defaults(source, Path("scripts/test.py"))

    def test_retry_on_default_fails(self) -> None:
        source = "class RetryPolicy:\n    retry_on: list = []\n"
        assert any("RetryPolicy.retry_on" in i for i in self._issues(source))

    def test_stages_default_factory_fails(self) -> None:
        source = (
            "from dataclasses import dataclass, field\n"
            "class WorkflowDef:\n    stages: list = field(default_factory=list)\n"
        )
        assert any("WorkflowDef.stages" in i for i in self._issues(source))

    def test_retry_policy_default_fails(self) -> None:
        source = (
            "class WorkflowDef:\n    retry_policy: dict = field(default_factory=dict)\n"
        )
        assert any("WorkflowDef.retry_policy" in i for i in self._issues(source))

    def test_field_kwarg_default_fails(self) -> None:
        source = "class RetryPolicy:\n    retry_on: list = field(default=())\n"
        assert any("RetryPolicy.retry_on" in i for i in self._issues(source))

    def test_default_free_contract_passes(self) -> None:
        source = (
            "class RetryPolicy:\n    retry_on: list\n"
            "class WorkflowDef:\n    stages: list\n    retry_policy: dict\n"
        )
        assert self._issues(source) == []

    def test_live_models_source_has_no_findings(self) -> None:
        """Negative case against the real strict contract (read, not written)."""
        models = ROOT_DIR / "scripts" / "agent" / "workflow" / "models.py"
        assert (
            check_dataclass_field_defaults(models.read_text(encoding="utf-8"), models)
            == []
        )


class TestContractLeaseParam:
    """REQ-002 (compat004): begin_stage_if_new must keep lease_duration_sec required."""

    def _issues(self, source: str) -> list[str]:
        return check_optional_guarded_params(source, Path("scripts/test.py"))

    def test_defaulted_lease_param_fails(self) -> None:
        source = "def begin_stage_if_new(task_id, lease_duration_sec: int = 30): ...\n"
        assert any("lease_duration_sec" in i for i in self._issues(source))

    def test_optional_annotation_lease_param_fails(self) -> None:
        source = "def begin_stage_if_new(task_id, lease_duration_sec: int | None = None): ...\n"
        assert any("lease_duration_sec" in i for i in self._issues(source))

    def test_kwonly_defaulted_lease_param_fails(self) -> None:
        source = "def begin_stage_if_new(task_id, *, lease_duration_sec=30): ...\n"
        assert any("lease_duration_sec" in i for i in self._issues(source))

    def test_required_lease_param_passes(self) -> None:
        source = "def begin_stage_if_new(task_id, lease_duration_sec: int): ...\n"
        assert self._issues(source) == []


class TestContractAttemptsDdl:
    """REQ-003 (compat004): the canonical attempts DDL must stay NOT NULL."""

    def _issues(self, source: str) -> list[str]:
        return check_attempts_ddl_nullability(source, Path("scripts/test.py"))

    def test_nullable_owner_id_column_fails(self) -> None:
        source = (
            "CREATE TABLE IF NOT EXISTS attempts (\n"
            "    attempt_id TEXT PRIMARY KEY,\n"
            "    owner_id TEXT,\n"
            "    lease_expires_at TEXT NOT NULL\n"
            ");\n"
        )
        assert any("attempts.owner_id" in i for i in self._issues(source))

    def test_nullable_lease_expires_at_column_fails(self) -> None:
        source = (
            "CREATE TABLE IF NOT EXISTS attempts (\n"
            "    attempt_id TEXT PRIMARY KEY,\n"
            "    owner_id TEXT NOT NULL,\n"
            "    lease_expires_at TEXT\n"
            ");\n"
        )
        assert any("attempts.lease_expires_at" in i for i in self._issues(source))

    def test_not_null_columns_pass(self) -> None:
        source = (
            "CREATE TABLE IF NOT EXISTS attempts (\n"
            "    attempt_id TEXT PRIMARY KEY,\n"
            "    owner_id TEXT NOT NULL CHECK (length(owner_id) > 0),\n"
            "    lease_expires_at TEXT NOT NULL\n"
            ");\n"
        )
        assert self._issues(source) == []

    def test_other_tables_not_scanned(self) -> None:
        source = "CREATE TABLE other_table (\n    owner_id TEXT,\n    lease_expires_at TEXT\n);\n"
        assert self._issues(source) == []


class TestContractHistoricalDocPhrase:
    """REQ-004 (compat004): current-tense age-threshold wording fails unless
    marked removed/historical/withdrawn within the lookback window."""

    _PHRASE = (
        "legacy age threshold"  # split-built below keeps no full literal in source
    )

    def _doc(self, tmp_path: Path, text: str) -> Path:
        docs = tmp_path / "docs"
        docs.mkdir(parents=True, exist_ok=True)
        doc = docs / "x.md"
        doc.write_text(text, encoding="utf-8")
        return doc

    def test_current_tense_age_threshold_fails(self, tmp_path: Path) -> None:
        phrase = "legacy age" + " threshold"
        doc = self._doc(tmp_path, f"# Ops\nThe {phrase} applies to old rows.\n")
        issues = check_historical_doc_phrases(doc.read_text(encoding="utf-8"), doc)
        assert any(self._PHRASE in i for i in issues)

    @pytest.mark.parametrize("marker", ["removed", "historical", "withdrawn"])
    def test_marker_on_the_line_allowed(self, tmp_path: Path, marker: str) -> None:
        phrase = "legacy age" + " threshold"
        doc = self._doc(tmp_path, f"The {phrase} claim is marked {marker}.\n")
        assert check_historical_doc_phrases(doc.read_text(encoding="utf-8"), doc) == []

    @pytest.mark.parametrize("marker", ["removed", "historical", "withdrawn"])
    def test_marker_in_preceding_line_allowed(
        self, tmp_path: Path, marker: str
    ) -> None:
        phrase = "legacy age" + " threshold"
        doc = self._doc(
            tmp_path, f"This section is {marker}.\nmore lines\nThe {phrase}.\n"
        )
        assert check_historical_doc_phrases(doc.read_text(encoding="utf-8"), doc) == []

    def test_age_threshold_outside_docs_scope_passes(self, tmp_path: Path) -> None:
        phrase = "legacy age" + " threshold"
        scripts = tmp_path / "scripts"
        scripts.mkdir(parents=True, exist_ok=True)
        src = scripts / "x.md"
        src.write_text(f"mention of {phrase} outside docs/\n", encoding="utf-8")
        assert check_historical_doc_phrases(src.read_text(encoding="utf-8"), src) == []


class TestRemovedStoreImportsStillFlagged:
    """REQ-005 (compat004): the db.store / eventbus.db prohibitions are unchanged."""

    def test_db_store_import_still_flagged(self) -> None:
        content = "from db.store import Store\n"
        issues = check_all(content, Path("scripts/test.py"), allowlist=set())
        assert any("from db.store import" in i for i in issues)

    def test_eventbus_db_import_still_flagged(self) -> None:
        content = "from eventbus.db import Bus\nimport eventbus.db\n"
        issues = check_all(content, Path("scripts/test.py"), allowlist=set())
        assert any("from eventbus.db import" in i for i in issues)
        assert any("import eventbus.db" in i for i in issues)


class TestContractGuardsWiring:
    """Procedure 02 wiring: check_all runs every contract guard always-on, with no
    flag and an explicitly empty allowlist (an accidental widening would fail)."""

    def test_check_all_flags_reintroduced_dataclass_default(self) -> None:
        content = "class RetryPolicy:\n    retry_on: list = []\n"
        issues = check_all(content, Path("scripts/test.py"), allowlist=set())
        assert any("reintroduced default on RetryPolicy.retry_on" in i for i in issues)

    def test_check_all_flags_defaulted_lease_param(self) -> None:
        content = "def begin_stage_if_new(task_id, lease_duration_sec: int = 30): ...\n"
        issues = check_all(content, Path("scripts/test.py"), allowlist=set())
        assert any("lease_duration_sec" in i for i in issues)

    def test_check_all_flags_nullable_attempts_column(self) -> None:
        content = (
            "CREATE TABLE IF NOT EXISTS attempts (\n"
            "    attempt_id TEXT PRIMARY KEY,\n"
            "    owner_id TEXT\n"
            ");\n"
        )
        issues = check_all(content, Path("scripts/test.py"), allowlist=set())
        assert any("nullable attempts.owner_id column" in i for i in issues)

    def test_check_all_flags_current_tense_age_threshold_doc(
        self, tmp_path: Path
    ) -> None:
        phrase = "legacy age" + " threshold"
        docs = tmp_path / "docs"
        docs.mkdir(parents=True, exist_ok=True)
        doc = docs / "x.md"
        doc.write_text(f"The {phrase} applies.\n", encoding="utf-8")
        issues = check_all(doc.read_text(encoding="utf-8"), doc, allowlist=set())
        assert any(phrase in i for i in issues)


# One string per character class the pattern does not fix, so a sample built from the
# parse is a match for the pattern. A required quantified or grouped item contributes its
# content once; an optional one contributes nothing; an alternation contributes its first
# branch. Building positives from the tables at test time keeps coverage from shrinking
# when a pattern is added later. The keys are the parser's category codes, not their names.
_CATEGORY_SAMPLE: dict[int, str] = {
    getattr(sre_parse, name): ch
    for name, ch in {
        "CATEGORY_DIGIT": "1",
        "CATEGORY_SPACE": " ",
        "CATEGORY_WORD": "a",
        "CATEGORY_NOT_DIGIT": "x",
        "CATEGORY_NOT_SPACE": "x",
        "CATEGORY_NOT_WORD": " ",
        "CATEGORY_NONE": "x",
    }.items()
    if hasattr(sre_parse, name)
}


def _sample_items(items: Sequence[tuple[Any, Any]], pick: int = 0) -> str:
    parts: list[str] = []
    for op, arg in items:
        name = op.name
        if name == "LITERAL":
            parts.append(chr(arg))
        elif name == "RANGE":
            parts.append(chr(arg[0]))
        elif name == "IN":
            first_op, first_arg = arg[0]
            if first_op.name == "LITERAL":
                parts.append(chr(first_arg))
            else:
                parts.append(_CATEGORY_SAMPLE.get(first_arg, "x"))
        elif name == "BRANCH":
            parts.append("".join(_sample_items(arg[1][pick], pick)))
        elif name == "ANY":
            parts.append("x")
        elif name in ("MAX_REPEAT", "MIN_REPEAT"):
            parts.append("".join(_sample_items(arg[2])) * max(arg[0], 1))
        elif name in ("SUBPATTERN", "MATCH"):
            parts.append("".join(_sample_items(arg[-1])))
    return "".join(parts)


def _pattern_positive(pattern: str, pick: int = 0) -> str:
    """A string that matches `pattern`, built from the parse prefilter uses."""
    return "".join(_sample_items(sre_parse.parse(pattern), pick))


def _top_branch_count(pattern: str) -> int:
    """How many alternative matches the pattern's top-level alternation offers, 1 if none."""
    for op, arg in sre_parse.parse(pattern):
        if op.name == "BRANCH":
            return len(arg[1])
    return 1


def _literal_chars(pattern: str) -> set[str]:
    """Every character the pattern fixes, read from its parse (nested groups included)."""
    chars: set[str] = set()

    def walk(items: Sequence[tuple[Any, Any]]) -> None:
        for op, arg in items:
            name = op.name
            if name == "LITERAL":
                chars.add(chr(arg).lower())
            elif name == "RANGE":
                chars.update(chr(c).lower() for c in range(arg[0], arg[1] + 1))
            elif name == "IN":
                for sub_op, sub_arg in arg:
                    if sub_op.name == "LITERAL":
                        chars.add(chr(sub_arg).lower())
                    elif sub_op.name == "RANGE":
                        chars.update(
                            chr(c).lower() for c in range(sub_arg[0], sub_arg[1] + 1)
                        )
            elif name == "BRANCH":
                for branch in arg[1]:
                    walk(branch)
            elif name in ("MAX_REPEAT", "MIN_REPEAT", "SUBPATTERN", "MATCH"):
                walk(arg[-1])

    walk(sre_parse.parse(pattern))
    return chars


class TestCompatPrefilterEquivalence:
    """REQ-001: the prefiltered pattern loop must report what the unfiltered loop reports.

    The live corpus reports 0 findings, so an equivalence claim is only meaningful over
    planted text. Positives are generated from COMPAT_PATTERNS at test time, so a pattern
    added later is covered without editing this class; no unfiltered production path is
    shipped, the reference below lives only in this test module.
    """

    def _reference_issues(self, content: str, filepath: Path) -> list[str]:
        """The unfiltered loop, mirroring the production per-line shape (strip, 1-based)."""
        issues: list[str] = []
        for i, line in enumerate(content.split("\n"), 1):
            stripped = line.strip()
            for pattern_name, regex in _COMPAT_RE:
                if regex.search(stripped):
                    issues.append(
                        f"{filepath}:{i}: backward compatibility leftover "
                        f"— '{pattern_name}': {stripped}"
                    )
        return issues

    def _positives(self) -> dict[str, str]:
        """One planted positive per compat pattern category, verified to match itself."""
        positives: dict[str, str] = {}
        for name, pattern in sorted(COMPAT_PATTERNS.items()):
            positive = _pattern_positive(pattern).strip()
            assert positive, (name, pattern)
            assert re.search(pattern, positive, re.IGNORECASE), (name, positive)
            positives[name] = positive
        return positives

    def test_prefilter_reports_identical_ordered_findings_on_mixed_corpus(
        self, tmp_path: Path
    ) -> None:
        """A mixed file is where a narrowed loop could hide a finding: both loops must
        return the same strings in the same order."""
        positives = self._positives()
        content = "\n".join(positives.values()) + "\n"
        path = tmp_path / "mixed.py"
        issues = check_compat_patterns(content, path, allowlist=set())
        assert issues == self._reference_issues(content, path)
        assert len(issues) >= len(positives)

    def test_prefilter_reports_identical_ordered_findings_per_planted_positive(
        self, tmp_path: Path
    ) -> None:
        """Per pattern the narrowed loop must still report the same findings, and it must
        actually narrow: a single-pattern file skips patterns whose anchors are absent."""
        narrowed_files = 0
        for name, positive in self._positives().items():
            content = positive + "\n"
            path = tmp_path / "single.py"
            issues = check_compat_patterns(content, path, allowlist=set())
            assert issues == self._reference_issues(content, path), (name, issues)
            assert any(name in issue for issue in issues), (name, issues)
            if len(live_patterns(_COMPAT_RE, _COMPAT_ANCHORS, content.lower())) < len(
                _COMPAT_RE
            ):
                narrowed_files += 1
        assert narrowed_files > 0, "the prefilter never narrowed the pattern loop"

    def test_prefilter_never_skips_a_pattern_without_an_anchor(self) -> None:
        """No usable literal must mean never skipped, the only permitted failure mode."""
        no_literal = r"\w+\s+\w+"
        anchors = derive_anchors({"no-derivable-literal": no_literal})
        assert anchors["no-derivable-literal"] == ()
        compiled = [("no-derivable-literal", re.compile(no_literal, re.IGNORECASE))]
        live = live_patterns(compiled, anchors, "content with no fixed literal at all")
        assert [name for name, _ in live] == ["no-derivable-literal"]

    def test_prefilter_never_skips_an_alternation_with_an_anchor_free_branch(
        self,
    ) -> None:
        """A branch that yields no anchor makes the whole alternation unanchorable."""
        pattern = r"fixedliteral|\w+"
        anchors = derive_anchors({"anchor-free-branch": pattern})
        assert anchors["anchor-free-branch"] == ()
        compiled = [("anchor-free-branch", re.compile(pattern, re.IGNORECASE))]
        live = live_patterns(compiled, anchors, "a match for the anchor-free branch")
        assert [name for name, _ in live] == ["anchor-free-branch"]

    def test_prefilter_anchor_is_contained_in_every_match(self) -> None:
        """Soundness: every match satisfies at least one anchor group. One planted positive
        per top-level branch, so each group is checked against a match that can satisfy it."""
        anchors = derive_anchors(COMPAT_PATTERNS)
        for name, pattern in sorted(COMPAT_PATTERNS.items()):
            for pick in range(_top_branch_count(pattern)):
                positive = _pattern_positive(pattern, pick).strip()
                match = re.search(pattern, positive, re.IGNORECASE)
                assert match is not None, (name, positive)
                groups = anchors[name]
                if not groups:
                    continue
                satisfied = [
                    group
                    for group in groups
                    if all(literal in match.group(0).lower() for literal in group)
                ]
                assert satisfied, (name, positive, match.group(0), groups)

    def test_prefilter_anchor_comes_only_from_literal_chars(self) -> None:
        """Conservatism: an accepted anchor is built only from characters the pattern fixes."""
        for name, pattern in COMPAT_PATTERNS.items():
            fixed = _literal_chars(pattern)
            for group in derive_anchors(COMPAT_PATTERNS)[name]:
                for literal in group:
                    assert literal == literal.lower(), (name, literal)
                    assert set(literal) <= fixed, (name, literal, sorted(fixed))

    def test_prefilter_accepts_only_the_literal_shapes_it_can_prove(self) -> None:
        """A class with one alternative fixes a character, so it joins the run; a required
        quantifier over literals is an anchor on its own; a class with alternatives never is,
        and the literals after it stay required."""
        anchors = derive_anchors(
            {
                "single-class": r"[a]b",
                "required-quantifier": r"a+b",
                "multi-class": r"[ab]c",
            }
        )
        assert anchors["single-class"] == (("ab",),)
        assert anchors["required-quantifier"] == (("a", "b"),)
        assert anchors["multi-class"] == (("c",),)


class TestAstParseGuard:
    """REQ-002: needs_ast_parse may skip a parse only for content no AST rule can react to."""

    def _paths(self, name: str) -> Path:
        return Path(f"scripts/{name}.py")

    def test_ast_guard_anchor_set_covers_every_ast_rule_name(self) -> None:
        """A future AST rule added without its literal would silently lose findings, so the
        anchor set must cover every name the parse-gated rules react to. The attempts DDL
        guard is regex-based and never depends on the parse, so its table name is not here."""
        names = (
            set(GUARDED_DATACLASS_DEFAULTS)
            | set(GUARDED_DEFAULTED_PARAMS)
            | set(_MCP_HEALTH_REEXPORT_NAMES)
            | {"McpToolDiscoveryService"}
        )
        missing = {name for name in names if name.lower() not in AST_RULE_ANCHORS}
        assert missing == set()

    def test_ast_guard_reports_mcp_health_reexport_positive(self) -> None:
        content = (
            "from shared.mcp_config import (\n"
            "    McpServerConfig,\n"
            "    McpServerHealthRegistry,\n"
            ")\n"
        )
        assert needs_ast_parse(content)
        issues = check_mcp_health_reexport_import(content, self._paths("health"))
        assert len(issues) == 1

    def test_ast_guard_reports_gateless_discovery_positive(self) -> None:
        content = "svc = McpToolDiscoveryService(ctx)\n"
        assert needs_ast_parse(content)
        issues = check_gateless_discovery_construction(content, self._paths("gate"))
        assert len(issues) == 1

    def test_ast_guard_reports_dataclass_default_positive(self) -> None:
        content = "class WorkflowDef:\n    stages: list = field(default_factory=list)\n"
        assert needs_ast_parse(content)
        issues = check_dataclass_field_defaults(content, self._paths("defaults"))
        assert len(issues) == 1

    def test_ast_guard_reports_defaulted_lease_param_positive(self) -> None:
        content = "def begin_stage_if_new(task_id, lease_duration_sec: int = 30): ...\n"
        assert needs_ast_parse(content)
        issues = check_optional_guarded_params(content, self._paths("lease"))
        assert len(issues) == 1

    def test_ast_guard_reports_nullable_attempts_column_positive(self) -> None:
        """The attempts guard reacts to text, not to a parse, so its name is not in the
        anchor set; its planted positive must still report."""
        content = "CREATE TABLE IF NOT EXISTS attempts (\n    owner_id TEXT\n);\n"
        issues = check_attempts_ddl_nullability(content, self._paths("ddl"))
        assert len(issues) == 1

    def test_ast_guard_skips_a_parseable_file_with_none_of_the_anchor_names(
        self,
    ) -> None:
        """A file no rule can react to is skipped rather than parsed, and must report nothing."""
        content = "def helper(value: int) -> int:\n    return value * 2\n"
        assert ast.parse(content) is not None
        assert not needs_ast_parse(content)
        path = self._paths("plain")
        for stage in (
            check_mcp_health_reexport_import,
            check_gateless_discovery_construction,
            check_dataclass_field_defaults,
            check_optional_guarded_params,
        ):
            assert stage(content, path) == []


class TestJobsParity:
    """REQ-003 / AC-7: --jobs changes how the scan runs, not what it reports."""

    def _run(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(ROOT_DIR / "tools" / "check_compat_shims.py"), *args],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
        )

    def _planted_corpus(self, tmp_path: Path) -> tuple[list[Path], list[str]]:
        """Three planted files with findings, in the sorted order main() processes them."""
        picked: list[Path] = []
        expected: list[str] = []
        for name in sorted(COMPAT_PATTERNS)[:3]:
            positive = _pattern_positive(COMPAT_PATTERNS[name]).strip()
            path = tmp_path / f"{name.replace('/', '_')}.py"
            path.write_text(positive + "\n", encoding="utf-8")
            picked.append(path)
            expected.append(
                f"{path}:1: backward compatibility leftover — '{name}': {positive}"
            )
        return sorted(picked), expected

    def test_jobs_one_and_two_agree_on_planted_findings(self, tmp_path: Path) -> None:
        files, expected = self._planted_corpus(tmp_path)
        assert expected
        in_process = self._run([str(tmp_path), "--jobs", "1"])
        pooled = self._run([str(tmp_path), "--jobs", "2"])
        assert in_process.returncode == 1 and pooled.returncode == 1
        assert in_process.stderr == pooled.stderr
        for issue in expected:
            assert issue in pooled.stderr
        headers = [
            line[4:-4] for line in pooled.stderr.splitlines() if line.startswith("--- ")
        ]
        assert headers == [str(path) for path in files], "findings lost file order"
        assert f"{len(expected)} issue(s) found" in pooled.stderr

    @pytest.mark.repo_scan
    def test_jobs_one_and_two_agree_on_live_corpus(self) -> None:
        """The live corpus reports 0 findings, so parity here is the exit code and output."""
        in_process = self._run(["--jobs", "1"])
        pooled = self._run(["--jobs", "2"])
        assert in_process.returncode == 0 and pooled.returncode == 0
        assert in_process.stderr == pooled.stderr

    def test_worker_reports_nothing_for_a_missing_file(self, tmp_path: Path) -> None:
        """The worker is the picklable Path -> findings shape run_files maps over, and a
        file that is gone before a worker reaches it reports nothing rather than raising."""
        assert check_file_for_issues(tmp_path / "gone.py") == []

    def test_worker_failure_exits_one_and_prints_the_failure_end_to_end(
        self, tmp_path: Path
    ) -> None:
        """An undecodable byte makes the worker raise; a crash must not look like a pass."""
        (tmp_path / "broken.py").write_bytes(
            b"# re-export stub for compatibility \xff\n"
        )
        for jobs in ("1", "2"):
            result = self._run([str(tmp_path), "--jobs", jobs])
            assert result.returncode == 1, (jobs, result.stderr)
            assert "checker failure:" in result.stderr, (jobs, result.stderr)

    def test_worker_failure_exits_one_and_prints_the_failure_in_process(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Same claim through main() in this process, so the in-process arm is exercised."""
        (tmp_path / "broken.py").write_bytes(
            b"# re-export stub for compatibility \xff\n"
        )
        monkeypatch.setattr(
            sys, "argv", ["check_compat_shims", str(tmp_path), "--jobs", "1"]
        )
        assert main() == 1
        assert "checker failure:" in capsys.readouterr().err
