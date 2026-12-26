"""tests/tools/test_detect_stale_references.py

Unit tests for tools/detect_stale_references.py:
StaleResult dataclass and detection functions.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.detect_stale_references import (
    _SCOPED_PATH_RE,
    StaleResult,
    _check_before_blocks,
    _check_import_refs,
    _check_line_refs,
    _check_symbol_refs,
    _citation_bounds,
    _find_scoped_path,
    _load_scoped_source,
    _parse_companions,
    main,
)

# ── StaleResult factory methods ──────────────────────────────────────────────


class TestStaleResultFactoryMethods:
    def test_clean_result_is_not_stale(self) -> None:
        result = StaleResult.clean()
        assert result.is_stale is False

    def test_stale_result_is_stale(self) -> None:
        result = StaleResult.stale(target_file="foo/bar.py")
        assert result.is_stale is True
        assert result.target_file == "foo/bar.py"

    def test_empty_result_is_not_stale(self) -> None:
        result = StaleResult.empty()
        assert result.is_stale is False

    def test_with_mismatch_sets_stale_and_records_mismatch(self) -> None:
        result = StaleResult.with_mismatch(
            "symbol_missing", "Symbol 'x' not found in source"
        )
        assert result.is_stale is True
        assert len(result.mismatches) == 1
        assert result.mismatches[0]["type"] == "symbol_missing"

    def test_with_mismatches_sets_stale_and_records_all_mismatches(self) -> None:
        mismatches = [("a", "detail-a"), ("b", "detail-b")]
        result = StaleResult.with_mismatches(mismatches)
        assert result.is_stale is True
        assert len(result.mismatches) == 2

    def test_target_file_preserved_through_factory(self) -> None:
        target = "scripts/agent/orchestrator.py"
        result = StaleResult.stale(target_file=target)
        assert result.target_file == target


# ── StaleResult instance methods ─────────────────────────────────────────────


class TestStaleResultInstanceMethods:
    def test_add_mismatch_marks_stale(self) -> None:
        result = StaleResult.clean()
        result.add_mismatch("symbol_missing", "Symbol 'x' not found")
        assert result.is_stale is True
        assert len(result.mismatches) == 1

    def test_merge_combines_results(self) -> None:
        r1 = StaleResult.with_mismatch("a", "detail-a")
        r2 = StaleResult.with_mismatch("b", "detail-b")
        r1.merge(r2)
        assert r1.is_stale is True
        assert len(r1.mismatches) == 2

    def test_merge_preserves_target_file_from_other(self) -> None:
        r1 = StaleResult.clean()
        r2 = StaleResult.stale(target_file="foo/bar.py")
        r1.merge(r2)
        assert r1.target_file == "foo/bar.py"

    def test_to_dict_serializes_correctly(self) -> None:
        result = StaleResult.with_mismatch("symbol_missing", "Symbol 'x' not found")
        d = result.to_dict()
        assert d["is_stale"] is True
        assert d["mismatches"][0]["type"] == "symbol_missing"

    def test_from_dict_deserializes_correctly(self) -> None:
        d = {
            "is_stale": True,
            "target_file": "foo/bar.py",
            "mismatches": [{"type": "a", "detail": "d"}],
        }
        result = StaleResult.from_dict(d)
        assert result.is_stale is True
        assert result.target_file == "foo/bar.py"
        assert len(result.mismatches) == 1

    def test_summary_non_stale(self) -> None:
        result = StaleResult.clean()
        assert "not stale" in result.summary

    def test_summary_stale_shows_mismatches(self) -> None:
        result = StaleResult.with_mismatches([("a", "detail-a"), ("b", "detail-b")])
        assert "2 mismatch" in result.summary
        assert "detail-a" in result.summary
        assert "detail-b" in result.summary

    def test_abort_execution_false_when_clean(self) -> None:
        result = StaleResult.clean()
        assert result.abort_execution is False

    def test_abort_execution_true_when_stale(self) -> None:
        result = StaleResult.stale()
        assert result.abort_execution is True


# ── from_procedure — file-not-found case ─────────────────────────────────────


class TestFromProcedureFileNotFound:
    def test_nonexistent_file_returns_stale(self) -> None:
        result = StaleResult.from_procedure("/nonexistent/path/file.md")
        assert result.is_stale is True
        assert any(m["type"] == "file_not_found" for m in result.mismatches)


# ── _check_line_refs ─────────────────────────────────────────────────────────


class TestCheckLineRefs:
    def test_valid_line_number_passes(self) -> None:
        result = StaleResult.clean()
        proc_text = "See Line 10"
        source_lines = [""] * 20
        _check_line_refs(
            result, proc_text, source_lines, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_out_of_bounds_line_returns_stale(self) -> None:
        result = StaleResult.clean()
        proc_text = "See Line 9999"
        source_lines = [""] * 100
        _check_line_refs(
            result, proc_text, source_lines, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is True
        assert any(m["type"] == "line_out_of_bounds" for m in result.mismatches)

    def test_line_range_exceeds_source_returns_stale(self) -> None:
        result = StaleResult.clean()
        proc_text = "See Lines 10-20"
        source_lines = [""] * 15
        _check_line_refs(
            result, proc_text, source_lines, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is True


# ── _check_symbol_refs ───────────────────────────────────────────────────────


class TestCheckSymbolRefs:
    def test_existing_symbol_passes(self) -> None:
        result = StaleResult.clean()
        proc_text = "Use `LLMTurnRunner` here"
        source_content = "from agent.llm_turn_runner import LLMTurnRunner"
        _check_symbol_refs(
            result, proc_text, source_content, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_missing_symbol_returns_stale(self, tmp_path: Path) -> None:
        result = StaleResult.clean()
        proc_text = "Use `_missing_symbol` here"
        source_content = "# no such symbol exists"
        _check_symbol_refs(
            result, proc_text, source_content, tmp_path, "dummy_target.py", {}
        )
        assert result.is_stale is True
        assert any(m["type"] == "symbol_missing" for m in result.mismatches)

    def test_http_urls_filtered_out(self) -> None:
        result = StaleResult.clean()
        proc_text = "See `http://example.com`"
        source_content = ""
        _check_symbol_refs(
            result, proc_text, source_content, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_paths_filtered_out(self) -> None:
        result = StaleResult.clean()
        proc_text = "See `/some/path`"
        source_content = ""
        _check_symbol_refs(
            result, proc_text, source_content, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    @pytest.mark.parametrize(
        "proc_text",
        [
            "Add `brand_new_helper` (new) here",
            "Add `brand_new_helper`(new) here",
        ],
        ids=["one-space", "no-space"],
    )
    def test_new_marked_symbol_is_exempt(self, tmp_path: Path, proc_text: str) -> None:
        """A name the procedure creates is declared with (new) and is not looked up."""
        result = StaleResult.clean()
        _check_symbol_refs(result, proc_text, "# nothing", tmp_path, "target.py", {})
        assert result.is_stale is False

    def test_new_marker_applies_only_to_its_own_token(self, tmp_path: Path) -> None:
        result = StaleResult.clean()
        proc_text = "Add `new_one_helper` (new) and then `old_gone_helper` now"
        _check_symbol_refs(result, proc_text, "# nothing", tmp_path, "target.py", {})
        missing = [m for m in result.mismatches if m["type"] == "symbol_missing"]
        assert len(missing) == 1
        assert "old_gone_helper" in missing[0]["detail"]


# ── _check_import_refs ───────────────────────────────────────────────────────


class TestCheckImportRefs:
    def test_existing_import_passes(self) -> None:
        result = StaleResult.clean()
        proc_text = "from agent.llm_turn_runner import LLMTurnRunner"
        source_content = "from agent.llm_turn_runner import LLMTurnRunner"
        _check_import_refs(result, proc_text, source_content)
        assert result.is_stale is False

    def test_missing_import_returns_stale(self) -> None:
        result = StaleResult.clean()
        proc_text = "from agent.tool_loop_guard import ToolLoopGuard"
        source_content = "# no import here"
        _check_import_refs(result, proc_text, source_content)
        assert result.is_stale is True
        assert any(m["type"] == "import_missing" for m in result.mismatches)

    def test_prose_sentence_before_heading_is_not_an_import_reference(self) -> None:
        """A sentence that merely mentions an import is not a citation, even when a
        heading follows it (the old pattern ended its match at the next heading)."""
        result = StaleResult.clean()
        proc_text = (
            "- Keep `from __future__ import annotations` style and type hints; "
            "no new CLI option.\n\n## Compatibility considerations\n"
        )
        _check_import_refs(result, proc_text, "# source")
        assert result.is_stale is False

    @pytest.mark.parametrize(
        "proc_text",
        [
            "- from agent.gone import Missing\n\n## Next\n",
            "- `from agent.gone import Missing`\n\n## Next\n",
        ],
        ids=["bulleted", "backtick-wrapped"],
    )
    def test_line_leading_import_before_heading_is_still_checked(
        self, proc_text: str
    ) -> None:
        result = StaleResult.clean()
        _check_import_refs(result, proc_text, "# no import here")
        assert any(m["type"] == "import_missing" for m in result.mismatches)

    def test_backtick_wrapped_existing_import_is_not_reported(self) -> None:
        result = StaleResult.clean()
        proc_text = "- `from agent.llm_turn_runner import LLMTurnRunner`\n\n## Next\n"
        source_content = "from agent.llm_turn_runner import LLMTurnRunner"
        _check_import_refs(result, proc_text, source_content)
        assert result.is_stale is False

    def test_line_leading_import_followed_by_text_stays_unreported(self) -> None:
        """Pins the unchanged coverage: widening it would abort procedures that add
        imports (Plan UNK-02), so an accidental widening must fail this test."""
        result = StaleResult.clean()
        proc_text = "from agent.gone import Missing\nthen more text\n"
        _check_import_refs(result, proc_text, "# no import here")
        assert result.is_stale is False

    def test_mid_sentence_import_phrase_is_not_checked(self) -> None:
        result = StaleResult.clean()
        proc_text = "Replace from agent.gone import Missing with something\n\n## Next\n"
        _check_import_refs(result, proc_text, "# no import here")
        assert result.is_stale is False

    def test_new_marked_import_is_exempt(self) -> None:
        proc_text = "- `from agent.fresh import Created` (new)\n\n## Next\n"
        marked = StaleResult.clean()
        _check_import_refs(marked, proc_text, "# no import here")
        assert marked.is_stale is False

        unmarked = StaleResult.clean()
        _check_import_refs(
            unmarked,
            "- `from agent.fresh import Created`\n\n## Next\n",
            "# no import here",
        )
        assert any(m["type"] == "import_missing" for m in unmarked.mismatches)


# ── _check_before_blocks ─────────────────────────────────────────────────────


class TestCheckBeforeBlocks:
    def test_existing_before_block_passes(self) -> None:
        result = StaleResult.clean()
        proc_text = "# Before:\n    x = 1\n# After:"
        source_content = "    x = 1"
        _check_before_blocks(result, proc_text, source_content)
        assert result.is_stale is False

    def test_missing_before_block_returns_stale(self) -> None:
        result = StaleResult.clean()
        proc_text = "# Before:\n    y = 2\n# After:"
        source_content = "# no matching content"
        _check_before_blocks(result, proc_text, source_content)
        assert result.is_stale is True
        assert any(m["type"] == "before_block_missing" for m in result.mismatches)


class TestCheckSymbolRefsAllowlistAndScoping:
    def test_allowlisted_tool_vocabulary_term_not_flagged(self) -> None:
        result = StaleResult.clean()
        proc_text = "Use `Edit`, `mypy`, and front-matter key `related` here"
        source_content = "# unrelated source"
        _check_symbol_refs(
            result, proc_text, source_content, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_symbol_from_reference_file_not_flagged_when_absent_from_target(
        self,
    ) -> None:
        result = StaleResult.clean()
        proc_text = "`scripts/agent/llm_turn_runner.py` defines `LLMTurnRunner` here."
        source_content = "# target file does not define this class"
        _check_symbol_refs(
            result, proc_text, source_content, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False


class TestCheckSymbolRefsMinimumShapeHeuristic:
    """Tests for REQ-001 through REQ-004: single common words should not be flagged."""

    def test_single_letter_word_not_flagged(self) -> None:
        """Single common words like 'y', 'a', 'i' should not be flagged."""
        result = StaleResult.clean()
        proc_text = "Use `y` coordinate here"
        source_content = "# no such symbol exists"
        _check_symbol_refs(
            result, proc_text, source_content, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_common_english_word_not_flagged(self) -> None:
        """Common English words like 'the', 'and', 'for' should not be flagged."""
        result = StaleResult.clean()
        proc_text = "Use `the` variable name here"
        source_content = "# no such symbol exists"
        _check_symbol_refs(
            result, proc_text, source_content, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_workflow_status_value_not_flagged(self) -> None:
        """Workflow status values like 'Pending', 'Blocked', 'Completed' should not be flagged."""
        result = StaleResult.clean()
        proc_text = "Status is `Completed` now"
        source_content = "# no such symbol exists"
        _check_symbol_refs(
            result, proc_text, source_content, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_front_matter_key_not_flagged(self) -> None:
        """Front-matter keys like 'title', 'area' should not be flagged."""
        result = StaleResult.clean()
        proc_text = "Set `title` and `area` fields"
        source_content = "# no such symbol exists"
        _check_symbol_refs(
            result, proc_text, source_content, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_cli_tool_name_not_flagged(self) -> None:
        """CLI tool names like 'ruff', 'pytest', 'bandit' should not be flagged."""
        result = StaleResult.clean()
        proc_text = "Run `ruff check` and `pytest` here"
        source_content = "# no such symbol exists"
        _check_symbol_refs(
            result, proc_text, source_content, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_snake_case_symbol_is_flagged_if_missing(self, tmp_path: Path) -> None:
        """snake_case symbols with underscores should still be checked."""
        result = StaleResult.clean()
        proc_text = "Use `_missing_field` here"
        source_content = "# no such symbol exists"
        _check_symbol_refs(
            result, proc_text, source_content, tmp_path, "dummy_target.py", {}
        )
        assert result.is_stale is True
        assert any(m["type"] == "symbol_missing" for m in result.mismatches)

    def test_camelcase_symbol_is_flagged_if_missing(self, tmp_path: Path) -> None:
        """CamelCase symbols should still be checked."""
        result = StaleResult.clean()
        proc_text = "Use `MissingClass` here"
        source_content = "# no such symbol exists"
        _check_symbol_refs(
            result, proc_text, source_content, tmp_path, "dummy_target.py", {}
        )
        assert result.is_stale is True
        assert any(m["type"] == "symbol_missing" for m in result.mismatches)

    def test_prefixed_symbol_is_flagged_if_missing(self, tmp_path: Path) -> None:
        """_-prefixed symbols should still be checked."""
        result = StaleResult.clean()
        proc_text = "Use `_private_var` here"
        source_content = "# no such symbol exists"
        _check_symbol_refs(
            result, proc_text, source_content, tmp_path, "dummy_target.py", {}
        )
        assert result.is_stale is True
        assert any(m["type"] == "symbol_missing" for m in result.mismatches)

    def test_existing_snake_case_symbol_passes(self) -> None:
        """Existing snake_case symbols should pass validation."""
        result = StaleResult.clean()
        proc_text = "Use `existing_field` here"
        source_content = "existing_field = 1"
        _check_symbol_refs(
            result, proc_text, source_content, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_existing_camelcase_symbol_passes(self) -> None:
        """Existing CamelCase symbols should pass validation."""
        result = StaleResult.clean()
        proc_text = "Use `ExistingClass` here"
        source_content = "class ExistingClass:"
        _check_symbol_refs(
            result, proc_text, source_content, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False


class TestCheckLineRefsScoping:
    def test_line_citation_for_reference_file_not_flagged_against_target_length(
        self,
    ) -> None:
        result = StaleResult.clean()
        proc_text = (
            "See `scripts/agent/llm_turn_runner.py` (lines 149-163) for details."
        )
        source_lines = [""] * 10
        _check_line_refs(
            result, proc_text, source_lines, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_line_citation_for_target_file_still_flagged_out_of_bounds(self) -> None:
        result = StaleResult.clean()
        proc_text = (
            "See `scripts/agent/does_not_exist.py` in passing.\n\nSee Line 9999 here."
        )
        source_lines = [""] * 100
        _check_line_refs(
            result, proc_text, source_lines, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is True
        assert any(m["type"] == "line_out_of_bounds" for m in result.mismatches)


class TestCheckLineRefsFallbackHandling:
    """Tests for REQ-005: scoped file load failure should not produce false positives."""

    def test_scoped_file_load_failure_skips_citation(self, monkeypatch):
        """When scoped file can't be loaded, skip citation instead of flagging."""
        result = StaleResult.clean()
        proc_text = "See `scripts/agent/missing_file.py` (lines 149-163) for details."
        source_lines = [""] * 10
        # Mock _find_scoped_path to return a path, but _load_scoped_source returns None
        monkeypatch.setattr(
            "tools.detect_stale_references._find_scoped_path",
            lambda *args: "scripts/agent/missing_file.py",
        )
        monkeypatch.setattr(
            "tools.detect_stale_references._load_scoped_source",
            lambda *args: None,
        )
        _check_line_refs(
            result, proc_text, source_lines, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_scoped_file_load_success_validates_against_scoped_file(self, monkeypatch):
        """When scoped file loads successfully, validate against it."""
        result = StaleResult.clean()
        proc_text = "See `scripts/agent/exists_file.py` (lines 149-163) for details."
        source_lines = [""] * 10
        scoped_lines = [""] * 200  # 200 lines, so 149-163 is valid
        # Mock _find_scoped_path to return a path, and _load_scoped_source returns content
        monkeypatch.setattr(
            "tools.detect_stale_references._find_scoped_path",
            lambda *args: "scripts/agent/exists_file.py",
        )
        monkeypatch.setattr(
            "tools.detect_stale_references._load_scoped_source",
            lambda *args: "\n".join(scoped_lines),
        )
        _check_line_refs(
            result, proc_text, source_lines, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is False

    def test_scoped_file_load_success_invalid_range_flagged(self, monkeypatch):
        """When scoped file loads but range exceeds its length, flag as out-of-bounds."""
        result = StaleResult.clean()
        proc_text = "See `scripts/agent/small_file.py` (lines 149-163) for details."
        source_lines = [""] * 10
        scoped_lines = [""] * 50  # Only 50 lines, so 149-163 is invalid
        # Mock _find_scoped_path to return a path, and _load_scoped_source returns content
        monkeypatch.setattr(
            "tools.detect_stale_references._find_scoped_path",
            lambda *args: "scripts/agent/small_file.py",
        )
        monkeypatch.setattr(
            "tools.detect_stale_references._load_scoped_source",
            lambda *args: "\n".join(scoped_lines),
        )
        _check_line_refs(
            result, proc_text, source_lines, Path("."), "dummy_target.py", {}
        )
        assert result.is_stale is True
        assert any(m["type"] == "line_out_of_bounds" for m in result.mismatches)


# ── _citation_bounds ─────────────────────────────────────────────────────────


class TestCitationBounds:
    def test_bounds_stop_at_blank_line(self) -> None:
        text = "intro\n\nfirst `a.py` paragraph.\n\nsecond `b.py` paragraph."
        pos = text.index("second")
        start, end = _citation_bounds(text, pos)
        assert "a.py" not in text[start:end]
        assert "b.py" in text[start:end]

    def test_bounds_stop_at_numbered_list_item_boundary(self) -> None:
        text = (
            "### Procedure\n\n"
            "1. See `scripts/agent/foo.py` for context.\n"
            "2. Use `Symbol` here (confirmed via `bar.py::Symbol()`)."
        )
        pos = text.index("Symbol` here")
        start, end = _citation_bounds(text, pos)
        assert "foo.py" not in text[start:end]
        assert "bar.py" in text[start:end]

    def test_bounds_stop_at_bulleted_list_item_boundary(self) -> None:
        text = "- `scripts/agent/foo.py` note.\n- Use `Symbol` (see `bar.py`)."
        pos = text.index("Symbol` (see")
        start, end = _citation_bounds(text, pos)
        assert "foo.py" not in text[start:end]
        assert "bar.py" in text[start:end]


# ── _find_scoped_path ────────────────────────────────────────────────────────


class TestFindScopedPathForwardFallback:
    def test_prefers_preceding_path_over_following(self) -> None:
        text = (
            "`scripts/agent/before.py` and `Symbol` and later `scripts/agent/after.py`"
        )
        pos = text.index("`Symbol`") + 1
        assert _find_scoped_path(text, pos, "dummy_target.py") == (
            "scripts/agent/before.py"
        )

    def test_falls_back_to_following_path_when_none_precedes(self) -> None:
        text = (
            "`scripts/rag/`'s `RagPipeline` (confirmed via "
            "`rag_pipeline_service.py::RagPipelineMCPService.start()`'s import)."
        )
        pos = text.index("`RagPipeline`") + 1
        assert (
            _find_scoped_path(text, pos, "dummy_target.py") == "rag_pipeline_service.py"
        )

    def test_does_not_cross_list_item_boundary_into_following_item(self) -> None:
        """A citation in one Procedure step must not pick up a scoping path
        that only appears in the next step (regression: this previously made
        a target-file line citation in step 1 resolve against a file only
        named in step 2, producing a false `line_out_of_bounds`)."""
        text = (
            "### Procedure\n\n"
            "1. Re-confirm the wording at line 469-473 before editing.\n"
            "2. Replace it, referencing `rag_pipeline_service.py::Method()`.\n"
        )
        pos = text.index("469-473")
        assert _find_scoped_path(text, pos, "dummy_target.py") is None


# ── _load_scoped_source ──────────────────────────────────────────────────────


class TestLoadScopedSourceBasenameFallback:
    def test_direct_path_still_resolves(self, tmp_path: Path) -> None:
        (tmp_path / "sub").mkdir()
        target = tmp_path / "sub" / "file.py"
        target.write_text("content")
        assert _load_scoped_source(tmp_path, "sub/file.py", {}) == "content"

    def test_resolves_bare_filename_to_unique_match(self, tmp_path: Path) -> None:
        nested = tmp_path / "scripts" / "mcp_servers" / "rag_pipeline"
        nested.mkdir(parents=True)
        (nested / "rag_pipeline_service.py").write_text("class RagPipeline: ...")
        content = _load_scoped_source(tmp_path, "rag_pipeline_service.py", {})
        assert content == "class RagPipeline: ..."

    def test_ambiguous_basename_returns_none(self, tmp_path: Path) -> None:
        (tmp_path / "a").mkdir()
        (tmp_path / "b").mkdir()
        (tmp_path / "a" / "dup.py").write_text("one")
        (tmp_path / "b" / "dup.py").write_text("two")
        assert _load_scoped_source(tmp_path, "dup.py", {}) is None

    def test_noise_directory_matches_excluded(self, tmp_path: Path) -> None:
        real = tmp_path / "scripts"
        real.mkdir()
        (real / "thing.py").write_text("real")
        noise = tmp_path / ".venv" / "lib" / "site-packages"
        noise.mkdir(parents=True)
        (noise / "thing.py").write_text("vendored")
        assert _load_scoped_source(tmp_path, "thing.py", {}) == "real"

    def test_mutants_tree_copy_is_not_resolved(self, tmp_path: Path) -> None:
        # A stale copy that exists only under the gitignored mutation-testing tree
        # must give the same result as a fresh checkout without that tree.
        stale = tmp_path / "mutants" / "x"
        stale.mkdir(parents=True)
        (stale / "ghost.py").write_text("one\ntwo\n")
        assert _load_scoped_source(tmp_path, "ghost.py", {}) is None

    def test_real_file_resolves_when_a_mutants_copy_exists(
        self, tmp_path: Path
    ) -> None:
        real = tmp_path / "scripts"
        real.mkdir()
        (real / "thing.py").write_text("real")
        copy = tmp_path / "mutants" / "scripts"
        copy.mkdir(parents=True)
        (copy / "thing.py").write_text("stale")
        assert _load_scoped_source(tmp_path, "thing.py", {}) == "real"

    def test_missing_file_returns_none_and_caches(self, tmp_path: Path) -> None:
        cache: dict[str, str | None] = {}
        assert _load_scoped_source(tmp_path, "nonexistent.py", cache) is None
        assert cache["nonexistent.py"] is None


# ── Integration: method-suffixed scoped citation resolves end-to-end ────────


class TestScopedCitationWithMethodSuffix:
    def test_symbol_defined_only_in_bare_named_scoped_file_is_not_flagged(
        self, tmp_path: Path
    ) -> None:
        nested = tmp_path / "scripts" / "mcp_servers" / "rag_pipeline"
        nested.mkdir(parents=True)
        (nested / "rag_pipeline_service.py").write_text(
            "from rag.pipeline import RagPipeline\n"
        )
        result = StaleResult.clean()
        proc_text = (
            "`scripts/rag/`'s `RagPipeline` (confirmed via "
            "`rag_pipeline_service.py::RagPipelineMCPService.start()`'s import)."
        )
        source_content = "# governance doc text, no RagPipeline mention here"
        _check_symbol_refs(
            result, proc_text, source_content, tmp_path, "dummy_target.md", {}
        )
        assert result.is_stale is False


class TestCheckSymbolRefsRepoWideFallback:
    """Regression coverage for the narrow false-positive guard: an unscoped
    symbol that lives in a different file than the target must not be flagged,
    while a symbol genuinely absent everywhere is still flagged. Each case runs
    against an isolated ``tmp_path`` so the repo-wide search cannot see the rest
    of the repository."""

    def test_unscoped_symbol_present_elsewhere_not_flagged(
        self, tmp_path: Path
    ) -> None:
        other = tmp_path / "scripts" / "other_module.py"
        other.parent.mkdir(parents=True)
        other.write_text("UNIQUE_MARKER_SYMBOL = 1\n")
        result = StaleResult.clean()
        proc_text = "See `UNIQUE_MARKER_SYMBOL` semantics."
        _check_symbol_refs(
            result, proc_text, "# target has no marker", tmp_path, "target.py", {}
        )
        assert result.is_stale is False

    def test_unscoped_symbol_absent_everywhere_flagged(self, tmp_path: Path) -> None:
        (tmp_path / "scripts").mkdir(parents=True)
        ((tmp_path / "scripts") / "a.py").write_text("x = 1\n")
        result = StaleResult.clean()
        proc_text = "See `TOTALLY_ABSENT_ZEBRA_SYMBOL`."
        _check_symbol_refs(
            result, proc_text, "# nothing here", tmp_path, "target.py", {}
        )
        assert result.is_stale is True
        assert any(m["type"] == "symbol_missing" for m in result.mismatches)

    def test_scoped_symbol_present_elsewhere_not_flagged(self, tmp_path: Path) -> None:
        # Even when a citation is scoped to a file, a symbol that exists
        # elsewhere in the repo is not flagged (Option A: repo-wide existence,
        # not location-specific). This is the accepted trade-off — a symbol
        # that moved files is not treated as stale.
        (tmp_path / "scripts").mkdir(parents=True)
        scoped = tmp_path / "scripts" / "scoped_file.py"
        scoped.write_text("# old home\n")
        moved = tmp_path / "scripts" / "moved_file.py"
        moved.write_text("MOVED_SCOPED_SYMBOL = 1\n")
        result = StaleResult.clean()
        proc_text = "`scripts/scoped_file.py` defines `MOVED_SCOPED_SYMBOL`."
        _check_symbol_refs(
            result, proc_text, "# target has no symbol", tmp_path, "target.py", {}
        )
        assert result.is_stale is False

    def test_presence_search_skips_noise_directories(self, tmp_path: Path) -> None:
        # A symbol present only inside a noise directory (e.g. a vendored venv
        # copy) must not count as "present somewhere".
        (tmp_path / "scripts").mkdir(parents=True)
        ((tmp_path / "scripts") / "a.py").write_text("x = 1\n")
        noise = tmp_path / ".venv" / "site-packages"
        noise.mkdir(parents=True)
        (noise / "vendored.py").write_text("NOISE_ONLY_SYMBOL = 1\n")
        result = StaleResult.clean()
        proc_text = "See `NOISE_ONLY_SYMBOL`."
        _check_symbol_refs(result, proc_text, "# nothing", tmp_path, "target.py", {})
        assert result.is_stale is True
        assert any(m["type"] == "symbol_missing" for m in result.mismatches)

    def test_presence_search_skips_mutants_tree(self, tmp_path: Path) -> None:
        # A symbol present only in the gitignored mutation-testing copy must not
        # count as "present somewhere".
        (tmp_path / "scripts").mkdir(parents=True)
        ((tmp_path / "scripts") / "a.py").write_text("x = 1\n")
        copy = tmp_path / "mutants" / "scripts"
        copy.mkdir(parents=True)
        (copy / "copy.py").write_text("MUTANTS_ONLY_SYMBOL = 1\n")
        result = StaleResult.clean()
        proc_text = "See `MUTANTS_ONLY_SYMBOL`."
        _check_symbol_refs(result, proc_text, "# nothing", tmp_path, "target.py", {})
        assert result.is_stale is True
        assert any(m["type"] == "symbol_missing" for m in result.mismatches)


# ── from_procedure: false-positive classes seen in practice ──────────────────


class TestFromProcedureFalsePositives:
    """End-to-end checks on the text that produced false positives in practice."""

    @staticmethod
    def _write_case(tmp_path: Path, body: str) -> Path:
        source = tmp_path / "tools" / "target_mod.py"
        source.parent.mkdir(parents=True)
        source.write_text("def existing_function():\n    return 1\n", encoding="utf-8")
        proc = tmp_path / "procedure.md"
        proc.write_text(
            "## Implementation\n### Target file\n`tools/target_mod.py`\n\n" + body,
            encoding="utf-8",
        )
        return proc

    def test_prose_sentence_is_not_reported(self, tmp_path: Path) -> None:
        proc = self._write_case(
            tmp_path,
            "### Details\n"
            "- Keep `from __future__ import annotations` style and type hints; "
            "no new CLI option.\n\n## Compatibility considerations\n- none\n",
        )
        result = StaleResult.from_procedure(proc, source_dir=tmp_path)
        assert result.is_stale is False

    NEW_NAMES = (
        "test_marker_with_reason_suppresses_the_finding",
        "test_marker_without_reason_does_not_suppress",
        "test_marker_on_a_different_line_does_not_suppress",
    )

    def test_new_test_names_with_marker_are_not_reported(self, tmp_path: Path) -> None:
        listed = ", ".join(f"`{n}` (new)" for n in self.NEW_NAMES)
        proc = self._write_case(tmp_path, f"### Procedure\n1. Add {listed}.\n")
        result = StaleResult.from_procedure(proc, source_dir=tmp_path)
        assert result.is_stale is False

    def test_new_test_names_without_marker_are_still_reported(
        self, tmp_path: Path
    ) -> None:
        listed = ", ".join(f"`{n}`" for n in self.NEW_NAMES)
        proc = self._write_case(tmp_path, f"### Procedure\n1. Add {listed}.\n")
        result = StaleResult.from_procedure(proc, source_dir=tmp_path)
        missing = [m for m in result.mismatches if m["type"] == "symbol_missing"]
        assert len(missing) == 3


class TestFromProcedureDeclaredNewTarget:
    """A target path followed by (new) is declared as created by the procedure."""

    NEW_TARGET = "tools/brand_new_mod.py"
    EXISTING_TARGET = "tools/existing_mod.py"

    @staticmethod
    def _write_case(tmp_path: Path, target_line: str, body: str = "") -> Path:
        existing = tmp_path / "tools" / "existing_mod.py"
        existing.parent.mkdir(parents=True)
        existing.write_text(
            "def existing_function():\n    return 1\n", encoding="utf-8"
        )
        proc = tmp_path / "procedure.md"
        proc.write_text(
            f"## Implementation\n### Target file\n{target_line}\n\n{body}",
            encoding="utf-8",
        )
        return proc

    @staticmethod
    def _types(result: StaleResult) -> list[str]:
        return [m["type"] for m in result.mismatches]

    def test_declared_new_target_in_existing_directory_is_clean(
        self, tmp_path: Path
    ) -> None:
        proc = self._write_case(
            tmp_path, f"`{self.NEW_TARGET}` (new)", "### Procedure\n1. Create it.\n"
        )
        result = StaleResult.from_procedure(proc, source_dir=tmp_path)
        assert result.is_stale is False

    def test_unmarked_absent_target_is_still_source_missing(
        self, tmp_path: Path
    ) -> None:
        proc = self._write_case(
            tmp_path, f"`{self.NEW_TARGET}`", "### Procedure\n1. Create it.\n"
        )
        result = StaleResult.from_procedure(proc, source_dir=tmp_path)
        assert self._types(result) == ["source_missing"]

    def test_declared_new_target_with_missing_directory_is_reported(
        self, tmp_path: Path
    ) -> None:
        proc = self._write_case(tmp_path, "`no_such_dir/brand_new_mod.py` (new)")
        result = StaleResult.from_procedure(proc, source_dir=tmp_path)
        assert self._types(result) == ["new_target_dir_missing"]

    def test_declared_new_target_that_already_exists_is_reported(
        self, tmp_path: Path
    ) -> None:
        proc = self._write_case(tmp_path, f"`{self.EXISTING_TARGET}` (new)")
        result = StaleResult.from_procedure(proc, source_dir=tmp_path)
        assert self._types(result) == ["new_target_exists"]

    def test_declared_new_target_checks_symbols(self, tmp_path: Path) -> None:
        proc = self._write_case(
            tmp_path,
            f"`{self.NEW_TARGET}` (new)",
            "### Procedure\n"
            "- Reuse `existing_function` from the other module.\n"
            "- Call `never_defined_anywhere`.\n"
            "- Add `created_by_this_procedure` (new).\n",
        )
        result = StaleResult.from_procedure(proc, source_dir=tmp_path)
        assert self._types(result) == ["symbol_missing"]
        assert "never_defined_anywhere" in result.mismatches[0]["detail"]

    def test_declared_new_target_reports_before_block(self, tmp_path: Path) -> None:
        proc = self._write_case(
            tmp_path,
            f"`{self.NEW_TARGET}` (new)",
            "### Procedure\n# Before:\n    old_line = 1\n# After:\n    new_line = 2\n",
        )
        result = StaleResult.from_procedure(proc, source_dir=tmp_path)
        assert "before_block_missing" in self._types(result)

    def test_declared_new_target_skips_unscoped_line_citations(
        self, tmp_path: Path
    ) -> None:
        proc = self._write_case(
            tmp_path,
            f"`{self.NEW_TARGET}` (new)",
            "### Procedure\n- Mirror line 40 of the old layout.\n",
        )
        result = StaleResult.from_procedure(proc, source_dir=tmp_path)
        assert result.is_stale is False

    def test_declared_new_target_still_checks_scoped_line_citations(
        self, tmp_path: Path
    ) -> None:
        in_range = self._write_case(
            tmp_path,
            f"`{self.NEW_TARGET}` (new)",
            f"### Procedure\n- See line 2 of `{self.EXISTING_TARGET}`.\n",
        )
        assert (
            StaleResult.from_procedure(in_range, source_dir=tmp_path).is_stale is False
        )
        in_range.write_text(
            in_range.read_text(encoding="utf-8").replace("line 2", "line 50"),
            encoding="utf-8",
        )
        result = StaleResult.from_procedure(in_range, source_dir=tmp_path)
        assert self._types(result) == ["line_out_of_bounds"]
        assert self.EXISTING_TARGET in result.mismatches[0]["detail"]

    def test_marker_is_not_part_of_the_reported_target_path(
        self, tmp_path: Path
    ) -> None:
        proc = self._write_case(tmp_path, f"`{self.NEW_TARGET}` (new)")
        result = StaleResult.from_procedure(proc, source_dir=tmp_path)
        assert result.target_file == self.NEW_TARGET


class TestPlanCreatedDirectory:
    """A missing directory passes only for a path the source Plan creates."""

    PLAN_NAME = "20261102-000000_demo_plan.md"

    @staticmethod
    def _types(result: StaleResult) -> list[str]:
        return [m["type"] for m in result.mismatches]

    def _case(
        self,
        root: Path,
        target: str,
        rows: tuple[tuple[str, str], ...],
        *,
        plan_dir: str = "plans",
        source_plan: str | None = f"plans/{PLAN_NAME}",
        companion: str | None = None,
    ) -> StaleResult:
        table = "".join(f"| `{path}` | {change} |\n" for path, change in rows)
        plan = root / plan_dir / self.PLAN_NAME
        plan.parent.mkdir(parents=True, exist_ok=True)
        plan.write_text(
            "## Implementation Target Files\n"
            "| File Path | Change Responsibility |\n|---|---|\n" + table,
            encoding="utf-8",
        )
        text = f"## Implementation\n### Target file\n`{target}` (new)\n"
        if companion is not None:
            text += f"\n### Companion test files\n- `{companion}` (new)\n"
        if source_plan is not None:
            text += f"\n## Traceability\n- **Source plan**: {source_plan}\n"
        proc = root / "procedure.md"
        proc.write_text(text, encoding="utf-8")
        return StaleResult.from_procedure(proc, source_dir=root)

    @pytest.mark.parametrize("plan_dir", ["plans", "plans/done"])
    def test_create_row_accepts_a_missing_directory(
        self, tmp_path: Path, plan_dir: str
    ) -> None:
        result = self._case(
            tmp_path,
            "pkg/new_mod.py",
            (("pkg/new_mod.py", "Create the module."),),
            plan_dir=plan_dir,
        )
        assert self._types(result) == []

    def test_create_row_accepts_nested_missing_directories(
        self, tmp_path: Path
    ) -> None:
        result = self._case(
            tmp_path, "a/b/new_mod.py", (("a/b/new_mod.py", "Create the module."),)
        )
        assert self._types(result) == []

    def test_create_row_accepts_a_companion_in_a_missing_directory(
        self, tmp_path: Path
    ) -> None:
        result = self._case(
            tmp_path,
            "scripts/pkg/__init__.py",
            (
                ("scripts/pkg/__init__.py", "Create the package."),
                ("tests/pkg/test_new.py", "Create the tests."),
            ),
            companion="tests/pkg/test_new.py",
        )
        assert self._types(result) == []

    def test_companion_without_a_create_row_is_still_reported(
        self, tmp_path: Path
    ) -> None:
        result = self._case(
            tmp_path,
            "pkg/new_mod.py",
            (("pkg/new_mod.py", "Create the module."),),
            companion="tests/pkg/test_new.py",
        )
        assert self._types(result) == ["new_target_dir_missing"]

    @pytest.mark.parametrize(
        ("rows", "source_plan"),
        [
            ((("pkg/new_mod.py", "Create it."),), None),
            ((("pkg/new_mod.py", "Create it."),), "plans/absent_plan.md"),
            ((("pkg/other.py", "Create it."),), f"plans/{PLAN_NAME}"),
            ((("pkg/new_mod.py", "Modify the module."),), f"plans/{PLAN_NAME}"),
        ],
        ids=["no-source-plan", "plan-not-found", "path-not-in-plan", "modify-row"],
    )
    def test_missing_directory_is_reported_without_a_create_row(
        self,
        tmp_path: Path,
        rows: tuple[tuple[str, str], ...],
        source_plan: str | None,
    ) -> None:
        result = self._case(tmp_path, "pkg/new_mod.py", rows, source_plan=source_plan)
        assert self._types(result) == ["new_target_dir_missing"]

    def test_existing_file_is_reported_even_with_a_create_row(
        self, tmp_path: Path
    ) -> None:
        (tmp_path / "pkg").mkdir()
        (tmp_path / "pkg" / "new_mod.py").write_text("", encoding="utf-8")
        result = self._case(
            tmp_path, "pkg/new_mod.py", (("pkg/new_mod.py", "Create the module."),)
        )
        assert self._types(result) == ["new_target_exists"]


class TestSymbolCheckNonPythonNames:
    """Names that cannot appear in a .py file are not reported as missing symbols;
    stale Python names still are. Each case uses an isolated temporary tree."""

    @staticmethod
    def _write(root: Path, rel: str, text: str) -> None:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    @staticmethod
    def _reported(root: Path, proc_text: str) -> list[str]:
        result = StaleResult.clean()
        _check_symbol_refs(result, proc_text, "", root, "target.py", {})
        return [
            m["detail"].split("'")[1]
            for m in result.mismatches
            if m["type"] == "symbol_missing"
        ]

    @pytest.mark.parametrize(
        "name",
        ["LookupError", "DeprecationWarning", "__slots__", "__init_subclass__"],
    )
    def test_builtin_and_dunder_names_are_not_reported(
        self, tmp_path: Path, name: str
    ) -> None:
        assert self._reported(tmp_path, f"Raise `{name}` here.") == []

    @pytest.mark.parametrize("code", ["RUF100", "F841", "I001"])
    def test_rule_codes_are_not_reported(self, tmp_path: Path, code: str) -> None:
        assert self._reported(tmp_path, f"Silence `{code}` on that line.") == []

    @pytest.mark.parametrize("number", ["_01", "_10"])
    def test_sibling_numbers_are_not_reported(
        self, tmp_path: Path, number: str
    ) -> None:
        assert self._reported(tmp_path, f"See procedure `{number}` first.") == []

    def test_chapter_id_that_prefixes_a_docs_file_is_not_reported(
        self, tmp_path: Path
    ) -> None:
        self._write(tmp_path, "docs/23_agent/agent_04_01_state-model.md", "x\n")
        assert self._reported(tmp_path, "Described in `agent_04`.") == []

    def test_unmatched_chapter_id_is_reported(self, tmp_path: Path) -> None:
        self._write(tmp_path, "docs/23_agent/agent_04_01_state-model.md", "x\n")
        assert self._reported(tmp_path, "Described in `agent_90`.") == ["agent_90"]

    def test_chapter_id_without_separator_is_reported(self, tmp_path: Path) -> None:
        self._write(tmp_path, "docs/23_agent/agent_040_x.md", "x\n")
        assert self._reported(tmp_path, "Described in `agent_04`.") == ["agent_04"]

    def test_configuration_keys_are_not_reported(self, tmp_path: Path) -> None:
        self._write(
            tmp_path,
            "config/app.toml",
            "# healthcheck_mode was removed\n"
            "concurrency_enabled_flag = 1\n"
            "[mcp_servers.alpha_server]\n",
        )
        self._write(tmp_path, "pyproject.toml", 'asyncio_mode = "auto"\n')
        self._write(tmp_path, "deploy/init.sh", 'MISSING_TABLES=""\n')
        self._write(
            tmp_path,
            "schemas/notes.sql",
            "CREATE TABLE IF NOT EXISTS session_notes (\n",
        )
        self._write(tmp_path, "schemas/s.json", '{"event_name": {"type": "string"}}\n')
        proc = (
            "Keys: `concurrency_enabled_flag`, `alpha_server`, `asyncio_mode`, "
            "`MISSING_TABLES`, `session_notes`, `event_name`."
        )
        assert self._reported(tmp_path, proc) == []

    def test_comment_only_configuration_mention_is_reported(
        self, tmp_path: Path
    ) -> None:
        self._write(tmp_path, "config/app.toml", "# healthcheck_mode was removed\n")
        assert self._reported(tmp_path, "Set `healthcheck_mode`.") == [
            "healthcheck_mode"
        ]

    def test_name_absent_from_configuration_is_reported(self, tmp_path: Path) -> None:
        self._write(tmp_path, "config/app.toml", "other_setting = 1\n")
        assert self._reported(tmp_path, "Set `missing_setting_name`.") == [
            "missing_setting_name"
        ]

    def test_stale_python_names_are_still_reported(self, tmp_path: Path) -> None:
        self._write(tmp_path, "config/app.toml", "other_setting = 1\n")
        proc = "Call `removed_helper_function`, `RemovedClassName`, `_removed_private`."
        assert self._reported(tmp_path, proc) == [
            "removed_helper_function",
            "RemovedClassName",
            "_removed_private",
        ]

    def test_end_to_end_reports_only_the_stale_name(self, tmp_path: Path) -> None:
        self._write(
            tmp_path, "tools/target_mod.py", "def existing_function():\n    pass\n"
        )
        self._write(tmp_path, "docs/23_agent/agent_04_01_state-model.md", "x\n")
        proc = tmp_path / "procedure.md"
        proc.write_text(
            "## Implementation\n### Target file\n`tools/target_mod.py`\n\n"
            "### Procedure\n"
            "- Catch `LookupError`, silence `RUF100`, follow `_01`, read `agent_04`.\n"
            "- Call `removed_helper_function`.\n",
            encoding="utf-8",
        )
        result = StaleResult.from_procedure(proc, source_dir=tmp_path)
        assert [m["type"] for m in result.mismatches] == ["symbol_missing"]
        assert "removed_helper_function" in result.mismatches[0]["detail"]


# ── Sibling resolution ───────────────────────────────────────────────────────

PLAN_LINE = "plans/20261102-000000_demo_plan.md"


def _write_procedure(
    root: Path,
    name: str,
    body: str,
    source_plan: str | None = PLAN_LINE,
    *,
    done: bool = False,
) -> Path:
    """Write a minimal procedure under implementations/ (or implementations/done/)."""
    target = root / "tools" / "target_mod.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_text("def existing_function():\n    return 1\n", encoding="utf-8")
    directory = root / "implementations" / ("done" if done else "")
    directory.mkdir(parents=True, exist_ok=True)
    traceability = (
        f"\n## Traceability\n- **Source plan**: {source_plan}\n"
        if source_plan is not None
        else ""
    )
    path = directory / name
    path.write_text(
        f"## Implementation\n### Target file\n`tools/target_mod.py`\n\n{body}\n"
        f"{traceability}",
        encoding="utf-8",
    )
    return path


FIRST = "20261102-000000_01_a.md"
SECOND = "20261102-000000_02_b.md"
THIRD = "20261102-000000_03_c.md"


class TestSiblingResolution:
    def test_name_declared_by_earlier_sibling_is_resolved(self, tmp_path: Path) -> None:
        _write_procedure(tmp_path, FIRST, "1. Add `NewHelperClass` (new).")
        proc = _write_procedure(tmp_path, SECOND, "1. Call `NewHelperClass`.")
        result = StaleResult.from_procedure(proc, tmp_path)
        assert result.is_stale is False
        assert result.mismatches == []
        assert result.resolved == [{"name": "NewHelperClass", "document": FIRST}]
        assert (
            f"resolved from sibling: NewHelperClass declared (new) in {FIRST}"
            in result.summary
        )
        assert "Sibling resolution: order rule = earlier" in result.summary

    def test_resolved_line_does_not_use_the_missing_phrase(
        self, tmp_path: Path
    ) -> None:
        _write_procedure(tmp_path, FIRST, "1. Add `NewHelperClass` (new).")
        proc = _write_procedure(tmp_path, SECOND, "1. Call `NewHelperClass`.")
        assert (
            "not found in source"
            not in StaleResult.from_procedure(proc, tmp_path).summary
        )

    def test_name_declared_nowhere_stays_stale(self, tmp_path: Path) -> None:
        _write_procedure(tmp_path, FIRST, "1. Add `NewHelperClass` (new).")
        proc = _write_procedure(
            tmp_path, SECOND, "1. Call `NewHelperClass` and `GhostHelperClass`."
        )
        result = StaleResult.from_procedure(proc, tmp_path)
        assert result.is_stale is True
        assert [m["detail"] for m in result.mismatches] == [
            "Symbol 'GhostHelperClass' not found in source"
        ]
        assert [r["name"] for r in result.resolved] == ["NewHelperClass"]

    def test_archived_sibling_counts(self, tmp_path: Path) -> None:
        _write_procedure(tmp_path, FIRST, "1. Add `NewHelperClass` (new).", done=True)
        proc = _write_procedure(tmp_path, SECOND, "1. Call `NewHelperClass`.")
        assert StaleResult.from_procedure(proc, tmp_path).is_stale is False

    def test_import_declared_by_earlier_sibling_is_resolved(
        self, tmp_path: Path
    ) -> None:
        _write_procedure(
            tmp_path, FIRST, "1. Add:\n`from pkg.mod import NewHelperClass` (new)"
        )
        proc = _write_procedure(
            tmp_path, SECOND, "1. Use:\n`from pkg.mod import NewHelperClass`"
        )
        result = StaleResult.from_procedure(proc, tmp_path)
        assert result.is_stale is False
        assert result.resolved == [
            {"name": "from pkg.mod import NewHelperClass", "document": FIRST}
        ]

    def test_plans_and_plans_done_paths_match_by_basename(self, tmp_path: Path) -> None:
        _write_procedure(
            tmp_path,
            FIRST,
            "1. Add `NewHelperClass` (new).",
            source_plan="plans/done/20261102-000000_demo_plan.md",
        )
        proc = _write_procedure(tmp_path, SECOND, "1. Call `NewHelperClass`.")
        assert StaleResult.from_procedure(proc, tmp_path).is_stale is False

    def test_sibling_of_another_plan_does_not_declare(self, tmp_path: Path) -> None:
        _write_procedure(
            tmp_path,
            FIRST,
            "1. Add `NewHelperClass` (new).",
            source_plan="plans/20261102-000000_other_plan.md",
        )
        proc = _write_procedure(tmp_path, SECOND, "1. Call `NewHelperClass`.")
        assert StaleResult.from_procedure(proc, tmp_path).is_stale is True


class TestSiblingOrderRule:
    def _later_only(self, tmp_path: Path) -> Path:
        proc = _write_procedure(tmp_path, FIRST, "1. Call `LaterHelperClass`.")
        _write_procedure(tmp_path, SECOND, "1. Add `LaterHelperClass` (new).")
        return proc

    def test_later_sibling_stays_stale_with_reason(self, tmp_path: Path) -> None:
        proc = self._later_only(tmp_path)
        result = StaleResult.from_procedure(proc, tmp_path)
        assert result.is_stale is True
        detail = result.mismatches[0]["detail"]
        assert detail.startswith("Symbol 'LaterHelperClass' not found in source")
        assert SECOND in detail
        assert "order rule: earlier" in detail
        assert result.resolved == []

    def test_any_mode_resolves_later_sibling(self, tmp_path: Path) -> None:
        proc = self._later_only(tmp_path)
        result = StaleResult.from_procedure(proc, tmp_path, sibling_mode="any")
        assert result.is_stale is False
        assert result.resolved == [{"name": "LaterHelperClass", "document": SECOND}]
        assert "Sibling resolution: order rule = any" in result.summary

    def test_off_mode_reports_name_and_prints_no_sibling_lines(
        self, tmp_path: Path
    ) -> None:
        _write_procedure(tmp_path, FIRST, "1. Add `NewHelperClass` (new).")
        proc = _write_procedure(tmp_path, SECOND, "1. Call `NewHelperClass`.")
        result = StaleResult.from_procedure(proc, tmp_path, sibling_mode="off")
        assert result.is_stale is True
        assert "Sibling resolution" not in result.summary
        assert "resolved from sibling" not in result.summary

    def test_declaration_cycle_resolves_only_for_later_document(
        self, tmp_path: Path
    ) -> None:
        first = _write_procedure(
            tmp_path,
            FIRST,
            "1. Add `FirstHelperClass` (new). Call `SecondHelperClass`.",
        )
        second = _write_procedure(
            tmp_path,
            SECOND,
            "1. Add `SecondHelperClass` (new). Call `FirstHelperClass`.",
        )
        assert StaleResult.from_procedure(second, tmp_path).is_stale is False
        assert StaleResult.from_procedure(first, tmp_path).is_stale is True
        assert (
            StaleResult.from_procedure(first, tmp_path, sibling_mode="any").is_stale
            is False
        )


class TestSiblingEdgeCases:
    def test_without_source_plan_output_equals_disabled_run(
        self, tmp_path: Path
    ) -> None:
        _write_procedure(tmp_path, FIRST, "1. Add `NewHelperClass` (new).")
        proc = _write_procedure(
            tmp_path, SECOND, "1. Call `NewHelperClass`.", source_plan=None
        )
        default = StaleResult.from_procedure(proc, tmp_path)
        off = StaleResult.from_procedure(proc, tmp_path, sibling_mode="off")
        assert default.summary == off.summary
        assert default.is_stale is True

    def test_na_source_plan_has_no_siblings(self, tmp_path: Path) -> None:
        _write_procedure(tmp_path, FIRST, "1. Add `NewHelperClass` (new).")
        proc = _write_procedure(
            tmp_path,
            SECOND,
            "1. Call `NewHelperClass`.",
            source_plan="N/A: not applicable",
        )
        result = StaleResult.from_procedure(proc, tmp_path)
        assert result.is_stale is True
        assert "Sibling resolution" not in result.summary

    def test_no_siblings_keeps_mismatch(self, tmp_path: Path) -> None:
        proc = _write_procedure(tmp_path, SECOND, "1. Call `GhostHelperClass`.")
        result = StaleResult.from_procedure(proc, tmp_path)
        assert result.is_stale is True
        assert result.resolved == []
        assert result.mismatches[0]["detail"] == (
            "Symbol 'GhostHelperClass' not found in source"
        )

    def test_unreadable_sibling_warns_and_stays_clean(self, tmp_path: Path) -> None:
        _write_procedure(tmp_path, FIRST, "1. Add `NewHelperClass` (new).")
        bad = tmp_path / "implementations" / "20261102-000000_00_bad.md"
        bad.write_bytes(b"\xff\xfe\x00 not utf-8 \xc3\x28")
        proc = _write_procedure(tmp_path, SECOND, "1. Call `NewHelperClass`.")
        result = StaleResult.from_procedure(proc, tmp_path)
        assert result.is_stale is False
        assert any("20261102-000000_00_bad.md" in w for w in result.warnings)
        assert "warning: sibling 20261102-000000_00_bad.md skipped" in result.summary

    def test_document_is_not_its_own_sibling(self, tmp_path: Path) -> None:
        proc = _write_procedure(
            tmp_path, SECOND, "1. Add `SelfHelperClass` (new). Call `GhostHelperClass`."
        )
        result = StaleResult.from_procedure(proc, tmp_path, sibling_mode="any")
        assert result.resolved == []
        assert result.is_stale is True

    def test_new_fields_default_and_merge(self) -> None:
        result = StaleResult.clean()
        assert result.resolved == []
        assert result.warnings == []
        other = StaleResult.clean()
        other.resolved.append({"name": "Name", "document": "doc.md"})
        other.warnings.append("note")
        result.merge(other)
        assert result.resolved == [{"name": "Name", "document": "doc.md"}]
        assert result.warnings == ["note"]
        assert StaleResult.from_dict({"is_stale": False}).resolved == []


class TestSiblingCli:
    def _case(self, tmp_path: Path) -> Path:
        _write_procedure(tmp_path, FIRST, "1. Add `LaterHelperClass` (new).")
        return _write_procedure(
            tmp_path, SECOND, "1. Call `LaterHelperClass`."
        ).relative_to(tmp_path)

    def test_default_resolves_earlier_sibling(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        proc = self._case(tmp_path)
        code = main([str(tmp_path / proc), "--source-dir", str(tmp_path)])
        out = capsys.readouterr().out
        assert code == 0
        assert "order rule = earlier" in out
        assert "resolved from sibling: LaterHelperClass" in out

    def test_no_siblings_flag_exits_one(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        proc = self._case(tmp_path)
        code = main(
            [str(tmp_path / proc), "--source-dir", str(tmp_path), "--no-siblings"]
        )
        out = capsys.readouterr().out
        assert code == 1
        assert "Sibling resolution" not in out

    def test_sibling_order_any_flag_resolves_later_sibling(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _write_procedure(tmp_path, FIRST, "1. Call `LaterHelperClass`.")
        _write_procedure(tmp_path, SECOND, "1. Add `LaterHelperClass` (new).")
        proc = tmp_path / "implementations" / FIRST
        base = [str(proc), "--source-dir", str(tmp_path)]
        assert main(base) == 1
        capsys.readouterr()
        code = main([*base, "--sibling-order", "any"])
        out = capsys.readouterr().out
        assert code == 0
        assert "order rule = any" in out


# ── Companion test files ─────────────────────────────────────────────────────


def _companion_procedure(
    tmp_path: Path,
    companions_block: str,
    body: str = "",
    target: str = "`scripts/mod.py`",
) -> Path:
    """Write a source tree and a procedure with a `### Companion test files`
    section: target `scripts/mod.py` (3 lines), existing companion
    `tests/test_mod.py` (4 lines), and an existing `tests/` directory.
    """
    (tmp_path / "scripts").mkdir(exist_ok=True)
    (tmp_path / "tests").mkdir(exist_ok=True)
    (tmp_path / "scripts" / "mod.py").write_text(
        "def target_function():\n    return 1\n", encoding="utf-8"
    )
    (tmp_path / "tests" / "test_mod.py").write_text(
        "def test_one():\n    assert True\n\n", encoding="utf-8"
    )
    proc = tmp_path / "procedure.md"
    proc.write_text(
        f"## Implementation\n### Target file\n{target}\n\n### Details\n{body}\n"
        f"### Companion test files\n{companions_block}\n## Next\n",
        encoding="utf-8",
    )
    return proc


def _companion_entry(
    path: str, *, new: bool = False, procedure: str = "add tests"
) -> str:
    marker = " (new)" if new else ""
    return f"- `{path}`{marker}\n  - Procedure: {procedure}\n  - Validation: run them\n"


class TestCompanionStaleDetection:
    @staticmethod
    def _types(result: StaleResult) -> list[str]:
        return [m["type"] for m in result.mismatches]

    def test_parse_companions_splits_section_and_blocks(self) -> None:
        text = (
            "### Target file\n`a.py`\n\n"
            "### Companion test files\n"
            + _companion_entry("tests/test_a.py", new=True)
            + _companion_entry("tests/test_b.py")
            + "\n## Next\nafter\n"
        )

        primary, companions = _parse_companions(text)

        assert "Companion" not in primary
        assert primary.endswith("## Next\nafter\n")
        assert [(path, new) for path, new, _ in companions] == [
            ("tests/test_a.py", True),
            ("tests/test_b.py", False),
        ]
        assert "test_b.py" not in companions[0][2]

    def test_existing_companion_is_clean(self, tmp_path: Path) -> None:
        proc = _companion_procedure(tmp_path, _companion_entry("tests/test_mod.py"))

        result = StaleResult.from_procedure(proc, source_dir=tmp_path)

        assert result.is_stale is False
        assert result.target_file == "scripts/mod.py"

    def test_new_companion_in_existing_directory_is_clean(self, tmp_path: Path) -> None:
        proc = _companion_procedure(
            tmp_path, _companion_entry("tests/test_new.py", new=True)
        )

        assert StaleResult.from_procedure(proc, source_dir=tmp_path).is_stale is False

    def test_new_companion_that_exists_reports_new_target_exists(
        self, tmp_path: Path
    ) -> None:
        proc = _companion_procedure(
            tmp_path, _companion_entry("tests/test_mod.py", new=True)
        )

        result = StaleResult.from_procedure(proc, source_dir=tmp_path)

        assert self._types(result) == ["new_target_exists"]
        assert result.mismatches[0]["detail"].endswith("(companion tests/test_mod.py)")

    def test_new_companion_in_missing_directory_reports_dir_missing(
        self, tmp_path: Path
    ) -> None:
        proc = _companion_procedure(
            tmp_path, _companion_entry("no_such_dir/test_new.py", new=True)
        )

        result = StaleResult.from_procedure(proc, source_dir=tmp_path)

        assert self._types(result) == ["new_target_dir_missing"]

    def test_absent_existing_companion_reports_source_missing(
        self, tmp_path: Path
    ) -> None:
        proc = _companion_procedure(tmp_path, _companion_entry("tests/test_gone.py"))

        result = StaleResult.from_procedure(proc, source_dir=tmp_path)

        assert self._types(result) == ["source_missing"]
        assert (
            "tests/test_gone.py (companion tests/test_gone.py)"
            in (result.mismatches[0]["detail"])
        )

    def test_line_citation_in_bounds_of_companion_passes(self, tmp_path: Path) -> None:
        # The companion has 4 lines (the target has 3): line 4 exists only in it.
        proc = _companion_procedure(
            tmp_path, _companion_entry("tests/test_mod.py", procedure="edit line 4")
        )

        assert StaleResult.from_procedure(proc, source_dir=tmp_path).is_stale is False

    def test_line_citation_out_of_bounds_of_companion_is_reported(
        self, tmp_path: Path
    ) -> None:
        proc = _companion_procedure(
            tmp_path, _companion_entry("tests/test_mod.py", procedure="edit line 50")
        )

        result = StaleResult.from_procedure(proc, source_dir=tmp_path)

        assert self._types(result) == ["line_out_of_bounds"]
        assert "(companion tests/test_mod.py)" in result.mismatches[0]["detail"]

    def test_companion_line_citation_is_not_checked_against_target(
        self, tmp_path: Path
    ) -> None:
        # Line 4 is past the 3-line target but inside the companion: if the
        # companion block were checked against the target this would fail.
        proc = _companion_procedure(
            tmp_path, _companion_entry("tests/test_mod.py", procedure="see line 4")
        )

        result = StaleResult.from_procedure(proc, source_dir=tmp_path)

        assert "line_out_of_bounds" not in self._types(result)

    def test_unscoped_line_citation_of_new_companion_is_skipped(
        self, tmp_path: Path
    ) -> None:
        proc = _companion_procedure(
            tmp_path,
            _companion_entry("tests/test_new.py", new=True, procedure="see line 99"),
        )

        assert StaleResult.from_procedure(proc, source_dir=tmp_path).is_stale is False

    def test_missing_symbol_under_companion_keeps_phrase_and_gets_suffix(
        self, tmp_path: Path
    ) -> None:
        proc = _companion_procedure(
            tmp_path,
            _companion_entry("tests/test_mod.py", procedure="call `ghost_symbol_xyz`"),
        )

        result = StaleResult.from_procedure(proc, source_dir=tmp_path)

        assert self._types(result) == ["symbol_missing"]
        detail = result.mismatches[0]["detail"]
        assert detail.startswith("Symbol 'ghost_symbol_xyz' not found in source")
        assert detail.endswith("(companion tests/test_mod.py)")

    def test_companion_text_is_not_checked_against_the_target(
        self, tmp_path: Path
    ) -> None:
        # `test_one` exists in the companion, not the target or anywhere else
        # unscoped; a companion block checked against the target would still
        # pass repo-wide, so use a Before: block that only the companion holds.
        proc = _companion_procedure(
            tmp_path,
            _companion_entry(
                "tests/test_mod.py",
                procedure="replace\n    # Before:\n    def test_one():\n    # After:",
            ),
        )

        assert StaleResult.from_procedure(proc, source_dir=tmp_path).is_stale is False

    def test_primary_checks_ignore_the_companion_section(self, tmp_path: Path) -> None:
        # `target_function` lives in the target; a stale name in the body is
        # still reported once, against the target, without a companion suffix.
        proc = _companion_procedure(
            tmp_path,
            _companion_entry("tests/test_mod.py"),
            body="Uses `missing_target_helper`.\n",
        )

        result = StaleResult.from_procedure(proc, source_dir=tmp_path)

        assert self._types(result) == ["symbol_missing"]
        assert "companion" not in result.mismatches[0]["detail"]


class TestNoCompanionRegression:
    def test_document_without_companion_section_is_unchanged(self) -> None:
        text = "### Target file\n`a.py`\n\n### Details\nline 3\n"

        assert _parse_companions(text) == (text, [])

    def test_clean_document_summary_is_unchanged(self, tmp_path: Path) -> None:
        (tmp_path / "scripts").mkdir()
        (tmp_path / "scripts" / "mod.py").write_text(
            "def target_function():\n    return 1\n", encoding="utf-8"
        )
        proc = tmp_path / "procedure.md"
        proc.write_text(
            "### Target file\n`scripts/mod.py`\n\nEdit `target_function` at line 1.\n",
            encoding="utf-8",
        )

        result = StaleResult.from_procedure(proc, source_dir=tmp_path)

        assert result.summary == (
            "Procedure is not stale — all referenced constructs found."
        )
        assert result.target_file == "scripts/mod.py"
        assert result.mismatches == []

    def test_stale_document_mismatches_are_unchanged(self, tmp_path: Path) -> None:
        (tmp_path / "scripts").mkdir()
        (tmp_path / "scripts" / "mod.py").write_text(
            "def target_function():\n    return 1\n", encoding="utf-8"
        )
        proc = tmp_path / "procedure.md"
        proc.write_text(
            "### Target file\n`scripts/mod.py`\n\nEdit `gone_function` at line 40.\n",
            encoding="utf-8",
        )

        result = StaleResult.from_procedure(proc, source_dir=tmp_path)

        assert result.mismatches == [
            {
                "type": "line_out_of_bounds",
                "detail": "Line 40 exceeds source file length (3)",
            },
            {
                "type": "symbol_missing",
                "detail": "Symbol 'gone_function' not found in source",
            },
        ]


# ── fix hints in the summary of a stale result ───────────────────────────────

_ALL_KINDS = (
    "file_not_found",
    "source_missing",
    "new_target_dir_missing",
    "new_target_exists",
    "line_out_of_bounds",
    "symbol_missing",
    "import_missing",
    "before_block_missing",
)

_SOURCE_HINT = (
    "  hint (source_missing): if this document creates the file, write (new) right "
    "after its path in ### Target file (after a companion's path for a companion), "
    "otherwise correct the path."
)
_DIR_HINT = (
    "  hint (new_target_dir_missing): (new) needs an existing directory or a Create "
    "row for this exact path in the source Plan; otherwise create the directory "
    "first or correct the path."
)
_SYMBOL_HINT = (
    "  hint (symbol_missing): mark a name this document creates with "
    "`uv run python tools/mark_procedure_new_symbols.py mark <document> "
    "--symbols <names>`; write a name that only another Plan's procedure creates, "
    "or a placeholder, in plain words without backticks."
)
_IMPORT_HINT = (
    "  hint (import_missing): write (new) after an import statement this document "
    "creates, and do not write a placeholder as a statement that starts a line "
    "(the marker tool does not mark imports)."
)


class TestFixHints:
    def test_every_kind_gets_one_hint_line_of_its_kind(self) -> None:
        for kind in _ALL_KINDS:
            summary = StaleResult.with_mismatches([(kind, "detail")]).summary
            hints = [x for x in summary.splitlines() if x.startswith("  hint (")]
            assert len(hints) == 1, kind
            assert hints[0].startswith(f"  hint ({kind}): "), kind
            assert not hints[0].startswith("  - ")
            assert "not found in source" not in hints[0]

    def test_missing_directory_hint_names_the_plan_exception(self) -> None:
        result = StaleResult.with_mismatches([("new_target_dir_missing", "gone")])
        assert _DIR_HINT in result.summary.splitlines()

    def test_hints_follow_the_mismatch_lines_in_first_seen_order(self) -> None:
        result = StaleResult.with_mismatches(
            [
                ("symbol_missing", "Symbol 'a' not found in source"),
                ("import_missing", "gone"),
                ("symbol_missing", "Symbol 'b' not found in source"),
            ]
        )
        lines = result.summary.splitlines()
        assert [x for x in lines if x.startswith("  hint (")] == [
            _SYMBOL_HINT,
            _IMPORT_HINT,
        ]
        assert lines.index(_SYMBOL_HINT) > max(
            i for i, x in enumerate(lines) if x.startswith("  - ")
        )

    def test_three_missing_symbols_print_one_symbol_hint(self, tmp_path: Path) -> None:
        (tmp_path / "scripts").mkdir()
        (tmp_path / "scripts" / "mod.py").write_text("x = 1\n", encoding="utf-8")
        proc = tmp_path / "procedure.md"
        proc.write_text(
            "### Target file\n`scripts/mod.py`\n\n"
            "Use `gone_one`, `gone_two`, and `gone_three`.\n",
            encoding="utf-8",
        )
        summary = StaleResult.from_procedure(proc, source_dir=tmp_path).summary
        assert summary.count("symbol_missing: Symbol") == 3
        assert summary.splitlines().count(_SYMBOL_HINT) == 1

    def test_missing_target_file_prints_the_source_hint(self, tmp_path: Path) -> None:
        proc = tmp_path / "procedure.md"
        proc.write_text("### Target file\n`scripts/absent.py`\n", encoding="utf-8")
        summary = StaleResult.from_procedure(proc, source_dir=tmp_path).summary
        assert summary.splitlines()[-1] == _SOURCE_HINT

    def test_missing_import_prints_the_import_hint(self) -> None:
        result = StaleResult.clean()
        _check_import_refs(result, "from agent.gone import Missing", "# no import")
        assert result.summary.splitlines()[-1] == _IMPORT_HINT

    def test_clean_result_prints_no_hint(self) -> None:
        assert "hint (" not in StaleResult.clean().summary

    def test_a_kind_outside_the_table_prints_no_hint(self) -> None:
        summary = StaleResult.with_mismatches([("future_kind", "detail")]).summary
        assert "hint (" not in summary

    def test_records_do_not_carry_the_hint(self) -> None:
        result = StaleResult.with_mismatches([("symbol_missing", "detail")])
        assert result.mismatches == [{"type": "symbol_missing", "detail": "detail"}]
        assert "hint" not in str(result.to_dict())


# ── single-line spans and unusable names (stalebt001) ────────────────────────


class TestSingleLineSpansAndNameGuards:
    """Pins for the cross-line capture fix and the over-long / unusable name guards."""

    @staticmethod
    def _run_main(tmp_path: Path, body: str) -> int:
        proc = tmp_path / "procedure.md"
        proc.write_text(body, encoding="utf-8")
        return int(main([str(proc), "--source-dir", str(tmp_path), "--no-siblings"]))

    @staticmethod
    def _findings(out: str) -> list[str]:
        return [ln for ln in out.splitlines() if ln.startswith("  - source_missing:")]

    def test_cross_line_pairing_is_not_captured(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The Issue's misfire shape (slash after a closing backtick, opening backtick
        on a later line) yields no target and exit 0 (AC-001)."""
        (tmp_path / "tools").mkdir()
        (tmp_path / "tools" / "target_mod.py").write_text(
            "def existing_function():\n    return 1\n", encoding="utf-8"
        )
        code = self._run_main(
            tmp_path,
            "## Implementation\n### Target file\n- `tools/target_mod.py`\n\n"
            "### Procedure\n- Mark `[warn`/ text) hold. Keep the\n"
            "- `tools/target_mod.py` stable.\n",
        )
        assert code == 0
        assert self._findings(capsys.readouterr().out) == []

    def test_overlong_name_reports_shortened_finding(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A 300-byte final component reports one shortened source_missing (AC-002)."""
        long_name = "ab" * 150
        code = self._run_main(
            tmp_path,
            f"## Implementation\n### Procedure\n- See `/{long_name}` for details.\n",
        )
        out = capsys.readouterr().out
        findings = self._findings(out)
        assert code == 1
        assert len(findings) == 1
        assert "too long to exist" in findings[0]
        assert f"{long_name[:40]}..." in findings[0]

    def test_scoped_path_suffix_cannot_cross_a_line(self) -> None:
        """`_SCOPED_PATH_RE` rejects a section suffix that crosses a line break and
        still matches the single-line shape (REQ-001, REQ-003)."""
        cross = "`rag_pipeline_service.py::RagPipelineMCPService.start(\n    ctx)`"
        assert _SCOPED_PATH_RE.search(cross) is None
        single = "`rag_pipeline_service.py::RagPipelineMCPService.start(ctx)`"
        match = _SCOPED_PATH_RE.search(single)
        assert match is not None
        assert match.group(1) == "rag_pipeline_service.py"

    def test_genuine_missing_single_line_path_still_reports(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A real single-line absolute citation keeps its finding and exit 1 (AC-003)."""
        code = self._run_main(
            tmp_path,
            "## Implementation\n### Procedure\n- See `/tools/gone.py` for details.\n",
        )
        findings = self._findings(capsys.readouterr().out)
        assert code == 1
        assert len(findings) == 1
        assert "does not exist: /tools/gone.py" in findings[0]

    def test_unusable_names_load_as_not_found(self, tmp_path: Path) -> None:
        """NUL bytes and absolute-style garbage return None, never an exception."""
        assert _load_scoped_source(tmp_path, "bad\x00name.py", {}) is None
        assert _load_scoped_source(tmp_path, "/" + "x" * 300 + ".py", {}) is None
