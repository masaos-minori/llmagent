"""tests/mcp_servers/file/test_delete_formatter.py

Characterization tests for mcp_servers.file.delete_formatter — locks the exact
plain-text output strings returned to the LLM for file_delete/directory_delete
MCP tool results.
"""

from __future__ import annotations

from mcp_servers.file.delete_formatter import DeleteFileFormatter
from mcp_servers.file.delete_models import (
    DeleteDirectoryResponse,
    DeleteFileResponse,
)
from shared.write_outcome import APPLIED_AUDIT_FAILED


class TestFormatFileResult:
    def test_deleted_true_returns_deleted_message(self):
        result = DeleteFileResponse(path="/tmp/a.txt", deleted=True)

        formatted = DeleteFileFormatter.format_file_result(result)

        assert formatted == "Deleted: /tmp/a.txt"

    def test_deleted_false_returns_dry_run_message_with_file_info(self):
        result = DeleteFileResponse(
            path="/tmp/a.txt", deleted=False, file_info="size=5 mode=0o644"
        )

        formatted = DeleteFileFormatter.format_file_result(result)

        assert formatted == "Dry-run: /tmp/a.txt (size=5 mode=0o644)"

    def test_deleted_false_with_empty_file_info(self):
        result = DeleteFileResponse(path="/tmp/a.txt", deleted=False, file_info="")

        formatted = DeleteFileFormatter.format_file_result(result)

        assert formatted == "Dry-run: /tmp/a.txt ()"

    def test_deleted_true_ignores_file_info(self):
        # file_info is irrelevant once deleted=True; the message must not include it.
        result = DeleteFileResponse(
            path="/tmp/a.txt", deleted=True, file_info="size=5 mode=0o644"
        )

        formatted = DeleteFileFormatter.format_file_result(result)

        assert formatted == "Deleted: /tmp/a.txt"
        assert "size=5" not in formatted


class TestFormatDirectoryResult:
    def test_deleted_true_returns_directory_deleted_message(self):
        result = DeleteDirectoryResponse(path="/tmp/dir", deleted=True)

        formatted = DeleteFileFormatter.format_directory_result(result)

        assert formatted == "Directory deleted: /tmp/dir"

    def test_deleted_false_returns_dry_run_message_with_dir_info(self):
        result = DeleteDirectoryResponse(
            path="/tmp/dir", deleted=False, dir_info="files=3 dirs=1"
        )

        formatted = DeleteFileFormatter.format_directory_result(result)

        assert formatted == "Dry-run: /tmp/dir (files=3 dirs=1)"

    def test_deleted_false_with_empty_dir_info(self):
        result = DeleteDirectoryResponse(path="/tmp/dir", deleted=False, dir_info="")

        formatted = DeleteFileFormatter.format_directory_result(result)

        assert formatted == "Dry-run: /tmp/dir ()"

    def test_deleted_true_ignores_dir_info(self):
        # dir_info is irrelevant once deleted=True; the message must not include it.
        result = DeleteDirectoryResponse(
            path="/tmp/dir", deleted=True, dir_info="files=3 dirs=1"
        )

        formatted = DeleteFileFormatter.format_directory_result(result)

        assert formatted == "Directory deleted: /tmp/dir"
        assert "files=3" not in formatted


class TestAuditFailureWarningFromStructuredField:
    """filemcp003 REQ-005: the warning is derived from `write_outcome`, not from
    display text. A response that carries the display spelling but no classified
    outcome must still render as a plain success."""

    def test_file_warning_from_structured_outcome(self):
        result = DeleteFileResponse(
            path="/tmp/a.txt", deleted=True, write_outcome=APPLIED_AUDIT_FAILED
        )

        formatted = DeleteFileFormatter.format_file_result(result)

        assert formatted == (
            "Deleted: /tmp/a.txt "
            "(applied_audit_failed: audit record not written; do not retry)"
        )

    def test_directory_warning_from_structured_outcome(self):
        result = DeleteDirectoryResponse(
            path="/tmp/dir", deleted=True, write_outcome=APPLIED_AUDIT_FAILED
        )

        formatted = DeleteFileFormatter.format_directory_result(result)

        assert formatted == (
            "Directory deleted: /tmp/dir "
            "(applied_audit_failed: audit record not written; do not retry)"
        )

    def test_display_text_alone_does_not_trigger_the_warning(self):
        result = DeleteFileResponse(
            path="/tmp/a.txt", deleted=True, file_info=APPLIED_AUDIT_FAILED
        )

        assert DeleteFileFormatter.format_file_result(result) == "Deleted: /tmp/a.txt"

    def test_display_text_alone_does_not_trigger_the_directory_warning(self):
        result = DeleteDirectoryResponse(
            path="/tmp/dir", deleted=True, dir_info=APPLIED_AUDIT_FAILED
        )

        assert DeleteFileFormatter.format_directory_result(result) == (
            "Directory deleted: /tmp/dir"
        )
