"""tests/tools/test_docs_content_policy_helpers.py
Companion for tools/_docs_content_policy_helpers.py (toolcov002 REQ-002;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

The two guard-comment predicates are pinned directly: the recognized open/close
spellings, the accepted leading whitespace, and the rejected near-misses.
"""

from __future__ import annotations

import pytest

import tools._docs_content_policy_helpers as helper

pytestmark = pytest.mark.contract


class TestIsGuardStart:
    def test_bare_guard_comment_opens_a_block(self) -> None:
        assert helper._is_guard_start("<!-- AUTO-GENERATED -->") is True

    def test_generated_guard_comment_with_labels_opens_a_block(self) -> None:
        line = (
            "<!-- AUTO-GENERATED: generate_reference_table.py port-tool-reference -->"
        )
        assert helper._is_guard_start(line) is True

    def test_leading_whitespace_is_accepted(self) -> None:
        assert helper._is_guard_start("  <!-- AUTO-GENERATED -->") is True

    def test_measured_prefix_semantics_accept_any_AUTO_GENERATED_prefix(self) -> None:
        # Measured behavior: recognition is `startswith("<!-- AUTO-GENERATED")`,
        # so a longer token after the prefix is accepted too.
        assert helper._is_guard_start("<!-- AUTO-GENERATEDX -->") is True

    def test_near_misses_do_not_open_a_block(self) -> None:
        assert helper._is_guard_start("<!-- AUTO GENERATED -->") is False
        assert helper._is_guard_start("text <!-- AUTO-GENERATED -->") is False
        assert helper._is_guard_start("") is False


class TestIsGuardEnd:
    def test_end_comment_closes_a_block(self) -> None:
        assert helper._is_guard_end("<!-- END AUTO-GENERATED -->") is True

    def test_leading_whitespace_is_accepted(self) -> None:
        assert helper._is_guard_end("   <!-- END AUTO-GENERATED: x -->") is True

    def test_open_spelling_is_not_a_close(self) -> None:
        assert helper._is_guard_end("<!-- AUTO-GENERATED -->") is False
        assert helper._is_guard_end("<!-- END-AUTO-GENERATED -->") is False
