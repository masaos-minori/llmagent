"""tests/mcp_servers/file/test_audit_warning_single_source.py

Contract test for mcp_servers.file.formatters — makes the module's `_audit_warning`
helper the observable composition point of the no-auto-retry audit warning in both
the write and the delete formatter families: patching the helper must change every
family's failure rendering, and the non-failure outcome must render no warning.
"""

from __future__ import annotations

import mcp_servers.file.formatters as formatters
import pytest
from mcp_servers.file.delete_models import DeleteDirectoryResponse, DeleteFileResponse
from mcp_servers.file.formatters import DeleteFileFormatter, WriteFileFormatter
from mcp_servers.file.write_models import (
    CreateDirectoryResponse,
    EditFileResponse,
    MoveFileResponse,
    WriteFileResponse,
)
from shared.write_outcome import APPLIED_AUDIT_FAILED

SENTINEL = " SENTINEL"


class TestAuditWarningSingleSource:
    """A re-inlined warning literal in either family would bypass the patched helper."""

    def test_helper_is_the_only_composition_point(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            formatters,
            "_audit_warning",
            lambda write_outcome: (
                SENTINEL if write_outcome == APPLIED_AUDIT_FAILED else ""
            ),
        )

        delete_file = DeleteFileResponse(
            path="/tmp/a.txt", deleted=True, write_outcome=APPLIED_AUDIT_FAILED
        )
        delete_directory = DeleteDirectoryResponse(
            path="/tmp/dir", deleted=True, write_outcome=APPLIED_AUDIT_FAILED
        )
        write_file = WriteFileResponse(
            path="/tmp/a.txt", size=5, applied=True, write_outcome=APPLIED_AUDIT_FAILED
        )
        edit_file = EditFileResponse(
            path="/tmp/a.txt",
            diff="--- a\n+++ b\n",
            applied=True,
            write_outcome=APPLIED_AUDIT_FAILED,
        )
        create_directory = CreateDirectoryResponse(
            path="/tmp/dir", created=True, write_outcome=APPLIED_AUDIT_FAILED
        )
        move_file = MoveFileResponse(
            source="/tmp/a.txt",
            destination="/tmp/b.txt",
            write_outcome=APPLIED_AUDIT_FAILED,
        )

        assert DeleteFileFormatter.format_file_result(delete_file).endswith(SENTINEL)
        assert DeleteFileFormatter.format_directory_result(delete_directory).endswith(
            SENTINEL
        )
        assert WriteFileFormatter.format_write_result(write_file).endswith(SENTINEL)
        assert WriteFileFormatter.format_edit_result(edit_file).endswith(SENTINEL)
        assert WriteFileFormatter.format_directory_result(create_directory).endswith(
            SENTINEL
        )
        assert WriteFileFormatter.format_move_result(move_file).endswith(SENTINEL)

        plain_delete = DeleteFileResponse(path="/tmp/a.txt", deleted=True)
        plain_write = WriteFileResponse(path="/tmp/a.txt", size=5, applied=True)
        assert not DeleteFileFormatter.format_file_result(plain_delete).endswith(
            SENTINEL
        )
        assert not WriteFileFormatter.format_write_result(plain_write).endswith(
            SENTINEL
        )
