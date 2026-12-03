#!/usr/bin/env python3
"""scripts/mcp_servers/file/delete_formatter.py

Output formatters for file-delete-mcp operations.

Dependency direction: mcp_servers.file.delete_formatter → mcp_servers.file.delete_models
Import from here:  from mcp_servers.file.delete_formatter import DeleteFileFormatter
"""

from __future__ import annotations

from shared.write_outcome import APPLIED_AUDIT_FAILED

from mcp_servers.file.delete_models import (
    DeleteDirectoryResponse,
    DeleteFileResponse,
)


class DeleteFileFormatter:
    """Format DeleteFileService results as plain text for the LLM."""

    @staticmethod
    def format_file_result(result: DeleteFileResponse) -> str:
        """Return a human-readable string describing the file deletion outcome.

        The structured `write_outcome` decides the warning branch; the display
        field is never read for control flow.
        """
        if not result.deleted:
            return f"Dry-run: {result.path} ({result.file_info})"
        if result.write_outcome == APPLIED_AUDIT_FAILED:
            return (
                f"Deleted: {result.path} "
                f"({APPLIED_AUDIT_FAILED}: audit record not written; do not retry)"
            )
        return f"Deleted: {result.path}"

    @staticmethod
    def format_directory_result(result: DeleteDirectoryResponse) -> str:
        """Return a human-readable string describing the directory deletion outcome.

        Same rule as `format_file_result`: the structured field drives the warning.
        """
        if not result.deleted:
            return f"Dry-run: {result.path} ({result.dir_info})"
        if result.write_outcome == APPLIED_AUDIT_FAILED:
            return (
                f"Directory deleted: {result.path} "
                f"({APPLIED_AUDIT_FAILED}: audit record not written; do not retry)"
            )
        return f"Directory deleted: {result.path}"
