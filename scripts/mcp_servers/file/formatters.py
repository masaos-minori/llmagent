#!/usr/bin/env python3
"""scripts/mcp_servers/file/formatters.py — Output formatters for file-mcp operations.

Dependency direction: mcp_servers.file.formatters → mcp_servers.file.write_models, mcp_servers.file.delete_models
Import from here:  from mcp_servers.file.formatters import WriteFileFormatter, DeleteFileFormatter
"""

from __future__ import annotations

from typing import Literal

from shared.write_outcome import APPLIED_AUDIT_FAILED, WriteOutcome

from mcp_servers.file.delete_models import (
    DeleteDirectoryResponse,
    DeleteFileResponse,
)
from mcp_servers.file.write_models import (
    CreateDirectoryResponse,
    EditFileResponse,
    MoveFileResponse,
    WriteFileResponse,
)


def _audit_warning(write_outcome: WriteOutcome | Literal[""]) -> str:
    """The no-auto-retry warning the structured outcome decides.

    Shared rule for both formatter classes in this module: `write_outcome` drives the branch and a display
    field never does. A classified failure must not read as a plain success.
    """
    if write_outcome == APPLIED_AUDIT_FAILED:
        return f" ({APPLIED_AUDIT_FAILED}: audit record not written; do not retry)"
    return ""


class WriteFileFormatter:
    """Format WriteFileService results as plain text for the LLM."""

    @staticmethod
    def format_write_result(result: WriteFileResponse) -> str:
        """Format write_file result with optional dry-run diff."""
        if result.applied:
            return (
                f"Written: {result.path} ({result.size} bytes)"
                f"{_audit_warning(result.write_outcome)}"
            )
        if result.diff:
            return f"Dry-run: {result.path} ({result.size} bytes)\n{result.diff}"
        return f"Dry-run: {result.path} ({result.size} bytes) [new file]"

    @staticmethod
    def format_edit_result(result: EditFileResponse) -> str:
        """Format edit_file result with optional dry-run diff."""
        if not result.diff:
            return f"No changes.{_audit_warning(result.write_outcome)}"
        if result.applied:
            return f"Edited\n{result.diff}{_audit_warning(result.write_outcome)}"
        return f"Diff only (dry_run)\n{result.diff}"

    @staticmethod
    def format_directory_result(result: CreateDirectoryResponse) -> str:
        """Format create_directory result with existence status."""
        if result.dry_run_info:
            return f"Dry-run: {result.path} [{result.dry_run_info}]"
        status = "created" if result.created else "already exists"
        return (
            f"Directory {status}: {result.path}{_audit_warning(result.write_outcome)}"
        )

    @staticmethod
    def format_move_result(result: MoveFileResponse) -> str:
        """Format move_file result with source and destination paths."""
        if result.dry_run_info:
            return f"Dry-run: {result.source} → {result.destination} [{result.dry_run_info}]"
        return (
            f"Moved: {result.source} → {result.destination}"
            f"{_audit_warning(result.write_outcome)}"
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
        return f"Deleted: {result.path}{_audit_warning(result.write_outcome)}"

    @staticmethod
    def format_directory_result(result: DeleteDirectoryResponse) -> str:
        """Return a human-readable string describing the directory deletion outcome.

        Same rule as `format_file_result`: the structured field drives the warning.
        """
        if not result.deleted:
            return f"Dry-run: {result.path} ({result.dir_info})"
        return f"Directory deleted: {result.path}{_audit_warning(result.write_outcome)}"
