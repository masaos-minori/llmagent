#!/usr/bin/env python3
"""scripts/mcp_servers/file/delete_models.py

Config loading and Pydantic request/response models for file-delete-mcp.

Dependency direction: mcp_servers.file.delete_models → mcp_servers.request_contract
"""

from __future__ import annotations

import dataclasses
import logging
import pathlib
from typing import Any, Literal, Self

from pydantic import BaseModel, Field, model_validator
from shared.config_loader import ConfigLoader
from shared.config_utils import get_str, get_typed
from shared.write_outcome import WriteOutcome

from mcp_servers.request_contract import StrictRequestModel

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Typed config object
# ──────────────────────────────────────────────────────────────────────────────


FILE_DELETE_OWN_CONFIG_FILE = "file_delete_mcp_server.toml"


@dataclasses.dataclass(frozen=True)
class FileDeleteConfig:
    """Typed configuration for the File Delete MCP server."""

    allowed_dirs: list[str] = dataclasses.field(default_factory=list)

    auth_token: str = ""

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> FileDeleteConfig:
        """Construct from a raw config dict (e.g. loaded from TOML)."""
        return cls(
            allowed_dirs=list(get_typed(d, "allowed_dirs", list, "a list", default=[])),
            auth_token=get_str(d, "auth_token"),
        )

    @classmethod
    def load(cls) -> FileDeleteConfig:
        """Load from file_delete_mcp_server.toml; raises on failure (fail-fast)."""
        return cls.from_dict(ConfigLoader().load(FILE_DELETE_OWN_CONFIG_FILE))


# ──────────────────────────────────────────────────────────────────────────────
# Shared mixins
# ──────────────────────────────────────────────────────────────────────────────


class PathMixin(BaseModel):
    """Mixin providing shared path field with unified description."""

    path: str = Field(description="Absolute path of the target to delete")

    @model_validator(mode="after")
    def validate_path(self) -> Self:
        if not self.path:
            raise ValueError("path must not be empty")
        if not pathlib.Path(self.path).is_absolute():
            raise ValueError(f"path must be an absolute path, got: {self.path}")
        return self


# ──────────────────────────────────────────────────────────────────────────────
# Pydantic schema definitions
# ──────────────────────────────────────────────────────────────────────────────


class DeleteFileRequest(PathMixin, StrictRequestModel):
    """Request model for deleting a single file."""

    dry_run: bool = Field(
        default=False,
        description="When true, return file info without deleting",
    )


class DeleteFileResponse(BaseModel):
    """Response indicating whether a file was deleted."""

    path: str
    deleted: bool
    file_info: str = ""
    write_outcome: WriteOutcome | Literal[""] = Field(
        default="",
        description=(
            "Write outcome from the closed vocabulary in "
            "scripts/shared/write_outcome.py ('' when no outcome was classified)"
        ),
    )


class DeleteDirectoryRequest(PathMixin, StrictRequestModel):
    """Request model for deleting a directory."""

    # recursive=True: remove contents recursively
    # False (default): only empty directories can be deleted
    recursive: bool = Field(
        default=False,
        description="When true, delete contents recursively",
    )
    dry_run: bool = Field(
        default=False,
        description="When true, return directory info without deleting",
    )


class DeleteDirectoryResponse(BaseModel):
    """Response indicating whether a directory was deleted."""

    path: str
    deleted: bool
    dir_info: str = ""
    write_outcome: WriteOutcome | Literal[""] = Field(
        default="",
        description=(
            "Write outcome from the closed vocabulary in "
            "scripts/shared/write_outcome.py ('' when no outcome was classified)"
        ),
    )
