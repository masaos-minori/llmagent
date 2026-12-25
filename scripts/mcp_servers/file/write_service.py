#!/usr/bin/env python3
"""scripts/mcp_servers/file/write_service.py

WriteFileService business logic and lazy singleton proxy for file-write-mcp.

Dependency direction: file_write_mcp_models → file_write_mcp_service → file_write_mcp_server
"""

from __future__ import annotations

import asyncio
import contextlib
import difflib
import logging
import os
import secrets
import shutil
from collections.abc import Awaitable, Callable
from pathlib import Path

from audit_store.client import AuditUnavailableError
from shared.write_outcome import APPLIED_AUDIT_FAILED, WriteOutcome

from mcp_servers.audit import (
    append_event,
    build_event,
    count_and_report,
    path_identifier,
)
from mcp_servers.dispatch import HandlerResult, audit_client
from mcp_servers.file.common import (
    FileAuthorizationError,
    FileSecurityMixin,
    FileValidationError,
    call_identity,
)
from mcp_servers.file.formatters import WriteFileFormatter
from mcp_servers.file.write_models import (
    CreateDirectoryRequest,
    CreateDirectoryResponse,
    EditFileRequest,
    EditFileResponse,
    EditOperation,
    FileWriteConfig,
    MoveFileRequest,
    MoveFileResponse,
    WriteFileRequest,
    WriteFileResponse,
)
from mcp_servers.models import ToolArgs

# Standard library logger; log path is owned by mcp/file/write_server.py
logger = logging.getLogger(__name__)


class WriteFileService(FileSecurityMixin):
    """Encapsulates write/create/move filesystem operations with security boundaries."""

    def __init__(
        self,
        allowed_dirs: list[Path],
        max_write_bytes: int,
    ) -> None:
        """Initialize with allowed directories and the maximum write byte limit."""
        self._allowed_dirs = allowed_dirs
        self._max_write_bytes = max_write_bytes

    # ── Static helpers ──

    @staticmethod
    def _apply_text_edits(content: str, edits: list[EditOperation]) -> str:
        """Apply each edit in order. Raises FileValidationError if old_text not found."""
        modified = content
        for i, op in enumerate(edits, start=1):
            if op.old_text not in modified:
                raise FileValidationError(
                    (f"Edit {i}: replacement target not found: {op.old_text[:80]!r}"),
                )
            modified = modified.replace(op.old_text, op.new_text, 1)
        return modified

    @staticmethod
    def _generate_diff(
        target: Path,
        original: str,
        modified: str,
    ) -> str:
        """Generate a unified diff between original and modified content."""
        if original == modified:
            return ""
        diff_lines = difflib.unified_diff(
            original.splitlines(keepends=True),
            modified.splitlines(keepends=True),
            fromfile=f"a/{target.name}",
            tofile=f"b/{target.name}",
        )
        return "".join(diff_lines)

    @staticmethod
    def _cleanup_tmp(tmp: Path) -> None:
        """Remove tmp file if it exists."""
        with contextlib.suppress(OSError):
            tmp.unlink(missing_ok=True)

    @staticmethod
    def _write_if_changed(
        target: Path,
        original: str,
        modified: str,
        dry_run: bool,
    ) -> tuple[str, bool]:
        """Generate a unified diff and write the file if changed and not a dry run.

        Returns (diff_text, applied).
        """
        diff = WriteFileService._generate_diff(target, original, modified)
        applied = False
        if not dry_run and modified != original:
            WriteFileService._atomic_write(target, modified)
            applied = True
        return diff, applied

    # ── Audit log ──

    def _target_identity(self, target: Path | str) -> str:
        """The target as the contract carries `target_id`: a root-relative identity, not a path.

        A `details_json` value must not carry an absolute path (REQ-009), so every path-shaped
        value this writer emits goes through `path_identifier()`.
        """
        return path_identifier(str(target), [str(d) for d in self._allowed_dirs])

    def _fs_state(self, target: Path) -> str:
        """Return a lightweight identifier for a target: its identity plus existence+size.

        Never raises: returns 'path=<identity>,absent' on any stat failure so audit logging
        stays non-fatal even when the target cannot be stat-ed.
        """
        identity = self._target_identity(target)
        try:
            st = target.stat()
        except OSError:
            return f"path={identity},absent"
        return f"path={identity},exists,size={st.st_size}"

    def _write_audit_log(
        self,
        op: str,
        before_state: str,
        after_state: str,
        target: str = "",
    ) -> WriteOutcome | None:
        """Append one record through the client (Plan row 36, REQ-001).

        The key=value pairs this writer used to write as text are the contract fields and the
        allow-listed `details_json` keys: `op` is `tool_name`, the resolved path is `target_id` as a
        root-relative identifier, `before`/`after` are the condition fields, and `user` stays the
        approval-correlation key. The record is the post-write (completion) record, so `outcome` is
        `ok`.

        Returns None when the record was appended and `applied_audit_failed` when the append was
        refused. A refused append is the typed client failure state, reported through the shared
        best-effort counter and never propagated: an audit failure must not turn an applied write
        into a retryable failure (REQ-005). Returning the no-auto-retry outcome is what keeps the
        missing record from being read as success, and the post-condition check order is unchanged.
        The caller carries the returned outcome on the response DTO's `write_outcome` field, so the
        caller sees `applied_audit_failed` rather than a plain success (UNK-02, owner decision of
        2026-12-05). There is no second destination (INV-06).
        """
        session_id, request_id, idempotency_key = call_identity()
        event = build_event(
            session_id=session_id,
            request_id=request_id,
            operation_id=idempotency_key,
            idempotency_key=idempotency_key,
            tool_name=op,
            target_type="file",
            target_id=self._target_identity(target) if target else "",
            outcome="ok",
            details={
                "phase": "completion",
                "pre_condition": before_state,
                "post_condition": after_state,
                "user": "llm-agent",
            },
        )
        try:
            append_event(audit_client(), event)
        except AuditUnavailableError as exc:
            count_and_report(str(exc), op)
            return APPLIED_AUDIT_FAILED
        return None

    # ── Business operation methods ──

    def write_file(self, req: WriteFileRequest) -> WriteFileResponse:
        """Create or overwrite a file; parent directories created automatically."""
        target = self._resolve_safe(req.path)
        raw_bytes = req.content.encode("utf-8")
        size = len(raw_bytes)
        if size > self._max_write_bytes:
            raise FileValidationError(
                f"content exceeds {self._max_write_bytes} bytes write limit"
            )
        if req.dry_run:
            return self._write_file_dry_run(target, req.content, size)
        before_state = self._fs_state(target)
        self._atomic_write(target, req.content)
        self._verify_written_size(target, size)
        after_state = self._fs_state(target)
        outcome = self._write_audit_log(
            "write_file", before_state, after_state, str(target)
        )
        return WriteFileResponse(
            path=str(target),
            size=size,
            applied=True,
            diff="",
            write_outcome=outcome if outcome is not None else "",
        )

    @staticmethod
    def _atomic_write(target: Path, content: str) -> int:
        """Write content to target atomically via a tmp file + os.replace.

        Returns the final file size. Raises FileAuthorizationError on permission
        error, FileValidationError on other OS errors. Cleans up the tmp file on
        failure either way.

        The tmp file has a random name and is created exclusively, so a symlink or
        file planted in the directory is never written through. Mode 0o666 lets the
        kernel apply the umask, as a plain file creation does.
        """
        tmp = target.parent / f".tmp_{secrets.token_hex(16)}"
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(content)
            tmp.replace(str(target))
        except PermissionError as e:
            WriteFileService._cleanup_tmp(tmp)
            raise FileAuthorizationError(str(e)) from e
        except OSError as e:
            WriteFileService._cleanup_tmp(tmp)
            logger.error("write_file: OS error writing '%s': %s", target, e)
            raise FileValidationError(str(e)) from e
        except BaseException:
            WriteFileService._cleanup_tmp(tmp)
            raise

        return target.stat().st_size

    @staticmethod
    def _verify_written_size(target: Path, expected_bytes: int) -> None:
        """Raise FileValidationError if the written file is missing or the wrong size."""
        try:
            actual = target.stat().st_size
        except FileNotFoundError as e:
            raise FileValidationError(
                f"post-write verification failed: {target} does not exist",
            ) from e
        if actual != expected_bytes:
            raise FileValidationError(
                f"post-write verification failed: expected {expected_bytes} bytes, "
                f"got {actual}",
            )

    @staticmethod
    def _verify_moved(src: Path, dest: Path) -> None:
        """Raise FileValidationError if the move did not produce the expected state."""
        if not dest.exists():
            raise FileValidationError(
                f"post-move verification failed: {dest} does not exist",
            )
        if src.exists():
            raise FileValidationError(
                f"post-move verification failed: {src} still exists",
            )

    def _write_file_dry_run(
        self,
        target: Path,
        content: str,
        size: int,
    ) -> WriteFileResponse:
        """Return a diff against existing file content without writing."""
        diff = ""
        if target.exists():
            try:
                original = target.read_text(encoding="utf-8")
                diff, _ = WriteFileService._write_if_changed(
                    target,
                    original,
                    content,
                    True,
                )
            except UnicodeDecodeError as exc:
                raise FileValidationError(
                    "Existing file cannot be decoded as UTF-8"
                ) from exc
            except PermissionError as e:
                raise FileAuthorizationError(str(e)) from e
        return WriteFileResponse(
            path=str(target),
            size=size,
            applied=False,
            diff=diff,
        )

    def edit_file(self, req: EditFileRequest) -> EditFileResponse:
        """Apply string replacements to a file; dry_run returns only the diff."""
        target = self._resolve_safe(req.path)
        self._require_file(target, req.path)
        before_state = self._fs_state(target)
        try:
            original = target.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise FileValidationError(
                "File cannot be decoded as UTF-8",
            ) from exc
        except PermissionError as e:
            raise FileAuthorizationError(str(e)) from e
        modified = WriteFileService._apply_text_edits(original, req.edits)
        modified_bytes = len(modified.encode("utf-8"))
        if modified_bytes > self._max_write_bytes:
            raise FileValidationError(
                f"content exceeds {self._max_write_bytes} bytes write limit"
            )
        diff, applied = WriteFileService._write_if_changed(
            target,
            original,
            modified,
            req.dry_run,
        )
        if applied:
            self._verify_written_size(target, modified_bytes)
            after_state = self._fs_state(target)
            outcome = self._write_audit_log(
                "edit_file", before_state, after_state, str(target)
            )
            return EditFileResponse(
                path=str(target),
                diff=diff,
                applied=True,
                write_outcome=outcome if outcome is not None else "",
            )
        return EditFileResponse(path=str(target), diff=diff, applied=applied)

    def create_directory(self, req: CreateDirectoryRequest) -> CreateDirectoryResponse:
        """Create a directory; returns as-is if the directory already exists."""
        target = self._resolve_safe(req.path)

        if req.dry_run:
            status = "exists" if target.exists() else "would create"
            return CreateDirectoryResponse(
                path=str(target), created=False, dry_run_info=status
            )

        # Capture existence before mkdir to determine the 'created' flag
        already_exists = target.exists()
        before_state = self._fs_state(target)
        try:
            target.mkdir(parents=True, exist_ok=True)
        except PermissionError as e:
            raise FileAuthorizationError(str(e)) from e
        except OSError as e:
            logger.error("create_directory: OS error creating '%s': %s", target, e)
            raise FileValidationError(str(e)) from e

        created = not already_exists
        if created:
            after_state = self._fs_state(target)
            outcome = self._write_audit_log(
                "create_directory", before_state, after_state, str(target)
            )
            return CreateDirectoryResponse(
                path=str(target),
                created=True,
                write_outcome=outcome if outcome is not None else "",
            )
        return CreateDirectoryResponse(path=str(target), created=created)

    def move_file(self, req: MoveFileRequest) -> MoveFileResponse:
        """Move or rename a file or directory.

        Destination parent directory is created automatically if missing.
        """
        src = self._resolve_safe(req.source)
        dest = self._resolve_safe(req.destination)

        if req.dry_run:
            src_status = "exists" if src.exists() else "not found"
            dest_status = "exists (conflict)" if dest.exists() else "free"
            info = f"source={src_status}, dest={dest_status}"
            return MoveFileResponse(
                source=str(src),
                destination=str(dest),
                dry_run_info=info,
            )

        # Guard: source must exist before attempting the move
        if not src.exists():
            raise FileNotFoundError(
                f"Source does not exist: {req.source}",
            )

        before_state = self._fs_state(src)
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dest))
        except PermissionError as e:
            raise FileAuthorizationError(str(e)) from e
        except OSError as e:
            logger.error("move_file: OS error moving '%s' to '%s': %s", src, dest, e)
            raise FileValidationError(str(e)) from e

        self._verify_moved(src, dest)

        after_state = self._fs_state(dest)
        outcome = self._write_audit_log(
            "move_file", before_state, after_state, str(dest)
        )
        return MoveFileResponse(
            source=str(src),
            destination=str(dest),
            dry_run_info="",
            write_outcome=outcome if outcome is not None else "",
        )

    # ── Dispatch handlers: format service results as plain text for the LLM ──

    async def fmt_write_file(self, args: ToolArgs) -> HandlerResult:
        """Format write_file result as text plus the write outcome.

        The pair is the handler return contract the dispatcher normalizes; no
        classified outcome means the empty member.
        """
        result = await asyncio.to_thread(
            lambda: self.write_file(
                WriteFileRequest(
                    path=args["path"],
                    content=args["content"],
                    dry_run=args.get("dry_run", False),
                )
            ),
        )
        formatted: str = WriteFileFormatter.format_write_result(result)
        return formatted, result.write_outcome

    async def fmt_edit_file(self, args: ToolArgs) -> HandlerResult:
        """Format edit_file result as text plus the write outcome."""
        result = await asyncio.to_thread(
            lambda: self.edit_file(
                EditFileRequest(
                    path=args["path"],
                    edits=args["edits"],
                    dry_run=args.get("dry_run", False),
                )
            ),
        )
        formatted: str = WriteFileFormatter.format_edit_result(result)
        return formatted, result.write_outcome

    async def fmt_create_directory(self, args: ToolArgs) -> HandlerResult:
        """Format create_directory result as text plus the write outcome."""
        result = await asyncio.to_thread(
            lambda: self.create_directory(
                CreateDirectoryRequest(
                    path=args["path"],
                    dry_run=args.get("dry_run", False),
                )
            ),
        )
        formatted: str = WriteFileFormatter.format_directory_result(result)
        return formatted, result.write_outcome

    async def fmt_move_file(self, args: ToolArgs) -> HandlerResult:
        """Format move_file result as text plus the write outcome."""
        result = await asyncio.to_thread(
            lambda: self.move_file(
                MoveFileRequest(
                    source=args["source"],
                    destination=args["destination"],
                    dry_run=args.get("dry_run", False),
                )
            ),
        )
        formatted: str = WriteFileFormatter.format_move_result(result)
        return formatted, result.write_outcome

    def get_dispatch_table(
        self,
    ) -> dict[str, Callable[[ToolArgs], Awaitable[HandlerResult]]]:
        """Build and return the MCP tool dispatch table keyed by tool name."""
        return {
            "write_file": self.fmt_write_file,
            "edit_file": self.fmt_edit_file,
            "create_directory": self.fmt_create_directory,
            "move_file": self.fmt_move_file,
        }


def build_service(cfg: FileWriteConfig) -> WriteFileService:
    """Construct a WriteFileService from a typed config object."""
    allowed_dirs = [Path(d) for d in cfg.allowed_dirs]
    if not allowed_dirs:
        logger.warning("ALLOWED_DIRS is empty — all paths will be rejected")
    return WriteFileService(
        allowed_dirs=allowed_dirs,
        max_write_bytes=cfg.max_write_bytes,
    )
