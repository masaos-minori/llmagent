#!/usr/bin/env python3
"""scripts/mcp_servers/file/write_models.py

Config loading and Pydantic request/response models for file-write-mcp.

Dependency direction: mcp_servers.file.write_models → mcp_servers.request_contract
"""

from __future__ import annotations

import dataclasses
import logging
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator
from shared.config_loader import ConfigLoader
from shared.config_utils import get_str, get_typed
from shared.write_outcome import WriteOutcome

from mcp_servers.request_contract import StrictRequestModel

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Typed config object
# ──────────────────────────────────────────────────────────────────────────────


FILE_WRITE_OWN_CONFIG_FILE = "file_write_mcp_server.toml"


@dataclasses.dataclass
class FileWriteConfig:
    """Typed configuration for the File Write MCP server."""

    max_write_bytes: int = 1048576
    allowed_dirs: list[str] = dataclasses.field(default_factory=list)

    auth_token: str = ""

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> FileWriteConfig:
        """Construct from a raw config dict (e.g. loaded from TOML)."""
        return cls(
            max_write_bytes=get_typed(
                d, "max_write_bytes", int, "an integer", default=1048576
            ),
            allowed_dirs=list(get_typed(d, "allowed_dirs", list, "a list", default=[])),
            auth_token=get_str(d, "auth_token"),
        )

    @classmethod
    def load(cls) -> FileWriteConfig:
        """Load from file_write_mcp_server.toml; raises on failure (fail-fast)."""
        return cls.from_dict(ConfigLoader().load(FILE_WRITE_OWN_CONFIG_FILE))


# ──────────────────────────────────────────────────────────────────────────────
# Pydantic schema definitions (write/create/move operations)
# ──────────────────────────────────────────────────────────────────────────────


class WriteFileRequest(StrictRequestModel):
    """Request model for writing or overwriting a file."""

    path: str = Field(..., description="Absolute path of the file to write")
    content: str = Field(..., description="Content to write (UTF-8 text)")
    dry_run: bool = Field(
        default=False,
        description="When true, return diff without writing",
    )


class WriteFileResponse(BaseModel):
    """Response indicating whether a file was written."""

    path: str
    size: int
    applied: bool = True
    diff: str = ""
    write_outcome: WriteOutcome | Literal[""] = Field(
        default="",
        description=(
            "Write outcome from the closed vocabulary in "
            "scripts/shared/write_outcome.py ('' when no outcome was classified)"
        ),
    )


class EditOperation(StrictRequestModel):
    """A single string replacement operation."""

    old_text: str = Field(..., description="String to replace (exact match)")
    new_text: str = Field(..., description="Replacement string")

    @model_validator(mode="after")
    def _check_old_text_not_empty(self) -> EditOperation:
        """Reject an empty search string: an empty match is not a replacement."""
        if not self.old_text:
            raise ValueError("old_text must not be empty")
        return self


class EditFileRequest(StrictRequestModel):
    """Request model for editing a file via string replacements."""

    path: str = Field(..., description="Absolute path of the file to edit")
    edits: list[EditOperation] = Field(
        ...,
        description="List of replacement operations applied in order",
    )
    dry_run: bool = Field(
        default=False,
        description="When true, return only the diff without writing",
    )

    @model_validator(mode="after")
    def _check_edits_not_empty(self) -> EditFileRequest:
        """Reject an empty edit list: there is nothing to apply."""
        if not self.edits:
            raise ValueError("edits must not be empty")
        return self


class EditFileResponse(BaseModel):
    """Response containing the diff and result of an edit operation."""

    path: str
    diff: str  # diff text in unified diff format
    applied: bool  # true if the change was actually written to disk
    write_outcome: WriteOutcome | Literal[""] = Field(
        default="",
        description=(
            "Write outcome from the closed vocabulary in "
            "scripts/shared/write_outcome.py ('' when no outcome was classified)"
        ),
    )


class CreateDirectoryRequest(StrictRequestModel):
    """Request model for creating a directory."""

    path: str = Field(
        ...,
        description="Absolute path of the directory to create (parent directories are created automatically)",
    )
    dry_run: bool = Field(
        default=False,
        description="When true, return directory info without creating",
    )


class CreateDirectoryResponse(BaseModel):
    """Response indicating whether a directory was created."""

    path: str
    created: bool  # true if newly created, false if it already existed
    dry_run_info: str = ""
    write_outcome: WriteOutcome | Literal[""] = Field(
        default="",
        description=(
            "Write outcome from the closed vocabulary in "
            "scripts/shared/write_outcome.py ('' when no outcome was classified)"
        ),
    )


class MoveFileRequest(StrictRequestModel):
    """Request model for moving or renaming a file."""

    source: str = Field(..., description="Absolute path of the source")
    destination: str = Field(..., description="Absolute path of the destination")
    dry_run: bool = Field(
        default=False,
        description="When true, return feasibility info without moving",
    )


class MoveFileResponse(BaseModel):
    """Response indicating the result of a move/rename operation."""

    source: str
    destination: str
    dry_run_info: str = ""
    write_outcome: WriteOutcome | Literal[""] = Field(
        default="",
        description=(
            "Write outcome from the closed vocabulary in "
            "scripts/shared/write_outcome.py ('' when no outcome was classified)"
        ),
    )
