#!/usr/bin/env python3
"""scripts/mcp_servers/file/delete_service.py

DeleteFileService business logic, audit log, and lazy singleton proxy for file-delete-mcp — every
path policy violation raises a domain exception.

validate_file_delete_security() is the startup-time entry point: it reports this server's own
configuration as a Security Posture, so file-delete-mcp validates itself before HTTP bind instead
of being audited by the Agent.

Dependency direction: file_delete_mcp_models → file_delete_mcp_service → file_delete_mcp_server
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import stat as stat_module
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from pathlib import Path

from audit_store.client import AuditUnavailableError
from shared.security.result_dto import (
    REASON_CONFIG_INVALID,
    REASON_NOT_APPLICABLE,
    REASON_OK,
    SecurityCheckResult,
    SecurityCheckStatus,
)
from shared.write_outcome import APPLIED_AUDIT_FAILED

from mcp_servers.audit import (
    append_event,
    build_event,
    count_and_report,
    path_identifier,
)
from mcp_servers.dispatch import (
    HandlerResult,
    audit_client,
)
from mcp_servers.file.common import (
    FileAuthorizationError,
    FileSecurityMixin,
    FileValidationError,
    call_identity,
    validate_file_security_base,
)
from mcp_servers.file.delete_models import (
    DeleteDirectoryRequest,
    DeleteDirectoryResponse,
    DeleteFileRequest,
    DeleteFileResponse,
    FileDeleteConfig,
)
from mcp_servers.file.formatters import DeleteFileFormatter
from mcp_servers.models import ToolArgs

# Standard library logger; log path is owned by file_delete_mcp_server.py
logger = logging.getLogger(__name__)

# Upper bound on files scanned during delete_directory dry_run to avoid hanging
_DRY_RUN_MAX_FILES = 1000


class DeleteFileService(FileSecurityMixin):
    """Encapsulates delete filesystem operations with security boundaries and audit logging."""

    def __init__(
        self,
        allowed_dirs: list[Path],
    ) -> None:
        """Initialize the delete file service with the allowed directories."""
        self._allowed_dirs = allowed_dirs

    # ── Audit log ──

    @staticmethod
    def _fs_state(target: Path) -> str:
        """Return a lightweight existence+size identifier for a target.

        Never raises: returns 'absent' on any stat failure so audit logging stays
        non-fatal even when the target cannot be stat-ed.
        """
        try:
            st = target.stat()
        except OSError:
            return "absent"
        return f"exists,size={st.st_size}"

    def _write_audit_log(
        self,
        op: str,
        path: str,
        before_state: str | None = None,
        after_state: str | None = None,
        fail_closed: bool = False,
        phase: str = "completion",
    ) -> bool:
        """Append one record through the client (Plan row 38, REQ-001).

        The key=value pairs this writer used to write as text are the contract fields and the
        allow-listed `details_json` keys: `op` is `tool_name`, the target path is `target_id` as a
        root-relative identifier, `before`/`after` are the condition fields, and `user` and `phase`
        stay `details_json` keys.

        `outcome` is `allowed` for the intent record, the state the operation was approved into,
        and `ok` for the completion record (owner decision of 2026-12-05).

        Returns True when the record was appended, False when the append was refused. A refused
        append is the typed client failure state and is never read as success: the caller keeps the
        `applied_audit_failed` outcome. An intent-phase refusal raises FileAuthorizationError before
        the destructive call runs, because a destructive operation must not run with no record of the
        intent (REQ-005, INV-04); a completion-phase refusal is reported through the shared counter,
        because the delete already landed. There is no second destination (INV-06).
        """
        session_id, request_id, idempotency_key = call_identity()
        event = build_event(
            session_id=session_id,
            request_id=request_id,
            operation_id=idempotency_key,
            idempotency_key=idempotency_key,
            tool_name=op,
            target_type="file",
            target_id=path_identifier(path, [str(d) for d in self._allowed_dirs]),
            outcome="allowed" if phase == "intent" else "ok",
            details={
                "phase": phase,
                "user": "llm-agent",
                "pre_condition": before_state,
                "post_condition": after_state,
            },
        )
        try:
            append_event(audit_client(), event)
        except AuditUnavailableError as exc:
            if fail_closed:
                raise FileAuthorizationError(
                    f"Intent audit could not be written, delete refused: {exc}"
                ) from exc
            count_and_report(str(exc), op)
            return False
        return True

    # ── Business operation methods ──

    def _stat_info_for_dry_run(self, target: Path) -> str:
        """Return a human-readable size/mode/mtime string, or a "stat error: ..." string."""
        try:
            st = target.stat()
            mode = oct(stat_module.S_IMODE(st.st_mode))
            mtime = datetime.fromtimestamp(st.st_mtime, tz=UTC).isoformat()
            return f"size={st.st_size}, mode={mode}, mtime={mtime}"
        except OSError as e:
            return f"stat error: {e}"

    def delete_file(self, req: DeleteFileRequest) -> DeleteFileResponse:
        """Delete the specified file and record the operation in the audit log.

        The allowed-root guard runs before the dry-run branch so dry-run and real
        deletion share one validation path (REQ-004). The intent audit is written
        before the destructive call and fails closed (REQ-005); the completion audit
        stays after it and reports `applied_audit_failed` when it cannot be written.
        """
        target = self._resolve_safe(req.path)
        self._require_file(target, req.path)
        self._check_not_deleting_allowed_root(target)
        if req.dry_run:
            return DeleteFileResponse(
                path=str(target),
                deleted=False,
                file_info=self._stat_info_for_dry_run(target),
            )
        before_state = self._fs_state(target)
        # Intent audit before the destructive call: fail closed (REQ-005)
        self._write_audit_log(
            "delete_file", str(target), before_state, fail_closed=True, phase="intent"
        )
        try:
            target.unlink()
        except PermissionError as e:
            raise FileAuthorizationError(str(e)) from e
        except OSError as e:
            logger.error("delete_file: OS error deleting '%s': %s", target, e)
            raise FileValidationError(str(e)) from e

        self._verify_deleted(target)

        if not self._write_audit_log(
            "delete_file", str(target), before_state, "absent"
        ):
            return DeleteFileResponse(
                path=str(target),
                deleted=True,
                file_info=APPLIED_AUDIT_FAILED,
                write_outcome=APPLIED_AUDIT_FAILED,
            )
        return DeleteFileResponse(path=str(target), deleted=True, file_info="")

    def _scan_directory_for_dry_run(self, target: Path) -> tuple[int, int, bool]:
        """Walk target and return (file_count, total_size_bytes, truncated).

        Stops counting after _DRY_RUN_MAX_FILES files to avoid blocking on huge trees.
        OSError on individual files are skipped; OSError on the walk itself propagates.
        """
        file_count = 0
        total_size = 0
        for dirpath, _, filenames in os.walk(str(target)):
            for fname in filenames:
                if file_count >= _DRY_RUN_MAX_FILES:
                    return file_count, total_size, True
                try:
                    fpath = Path(dirpath) / fname
                    total_size += fpath.stat().st_size
                    file_count += 1
                except OSError:
                    continue
        return file_count, total_size, False

    def _dry_run_directory_response(self, target: Path) -> DeleteDirectoryResponse:
        """Build the dry-run response describing directory contents, without deleting."""
        try:
            file_count, total_size, truncated = self._scan_directory_for_dry_run(
                target,
            )
        except OSError as e:
            return DeleteDirectoryResponse(
                path=str(target),
                deleted=False,
                dir_info=f"scan error: {e}",
            )
        count_str = f"{file_count}+" if truncated else str(file_count)
        return DeleteDirectoryResponse(
            path=str(target),
            deleted=False,
            dir_info=f"{count_str} files, {total_size} bytes",
        )

    @staticmethod
    def _verify_deleted(target: Path) -> None:
        """Raise FileValidationError if the target still exists after deletion."""
        if target.exists():
            raise FileValidationError(
                f"post-delete verification failed: {target} still exists",
            )

    def _check_not_deleting_allowed_root(self, target: Path) -> None:
        """Raise FileAuthorizationError if target is itself one of the allowed root dirs."""
        for allowed in self._allowed_dirs:
            if target == allowed.resolve():
                raise FileAuthorizationError(
                    f"Deleting an allowed root directory is not permitted: {target}",
                )

    def delete_directory(self, req: DeleteDirectoryRequest) -> DeleteDirectoryResponse:
        """Delete a directory and record the operation in the audit log.

        Raises if not empty when recursive=False. The allowed-root guard runs before
        the dry-run branch so dry-run and real deletion share one validation path
        (REQ-004); the intent audit precedes the destructive call and fails closed
        (REQ-005).
        """
        target = self._resolve_safe(req.path)
        self._require_dir(target, req.path)

        # Allowed-root protection applies to every delete_directory call, including
        # the dry-run branch and the non-recursive (rmdir) path.
        self._check_not_deleting_allowed_root(target)

        if req.dry_run:
            return self._dry_run_directory_response(target)

        before_state = self._fs_state(target)
        # Intent audit before the destructive call: fail closed (REQ-005)
        self._write_audit_log(
            "delete_directory",
            str(target),
            before_state,
            fail_closed=True,
            phase="intent",
        )
        try:
            if req.recursive:
                shutil.rmtree(str(target))
            else:
                # Raises OSError (errno 39 ENOTEMPTY) if the directory is not empty
                target.rmdir()
        except PermissionError as e:
            # PermissionError is a subclass of OSError, so catch it first
            raise FileAuthorizationError(str(e)) from e
        except OSError as e:
            raise FileValidationError(str(e)) from e

        self._verify_deleted(target)

        if not self._write_audit_log(
            "delete_directory", str(target), before_state, "absent"
        ):
            return DeleteDirectoryResponse(
                path=str(target),
                deleted=True,
                dir_info=APPLIED_AUDIT_FAILED,
                write_outcome=APPLIED_AUDIT_FAILED,
            )
        return DeleteDirectoryResponse(path=str(target), deleted=True, dir_info="")

    # ── Dispatch handlers: format service results as plain text for the LLM ──

    async def fmt_delete_file(self, args: ToolArgs) -> HandlerResult:
        """Delete a single file and format the result as text plus the write outcome.

        The pair is the handler return contract the dispatcher normalizes; no
        classified outcome means the empty member.
        """
        result = await asyncio.to_thread(
            lambda: self.delete_file(
                DeleteFileRequest(
                    path=args["path"],
                    dry_run=args.get("dry_run", False),
                )
            ),
        )
        formatted: str = DeleteFileFormatter.format_file_result(result)
        return formatted, result.write_outcome

    async def fmt_delete_directory(self, args: ToolArgs) -> HandlerResult:
        """Delete a directory recursively and format the result as text plus outcome."""
        result = await asyncio.to_thread(
            lambda: self.delete_directory(
                DeleteDirectoryRequest(
                    path=args["path"],
                    recursive=args.get("recursive", False),
                    dry_run=args.get("dry_run", False),
                )
            ),
        )
        formatted: str = DeleteFileFormatter.format_directory_result(result)
        return formatted, result.write_outcome

    def get_dispatch_table(
        self,
    ) -> dict[str, Callable[[ToolArgs], Awaitable[HandlerResult]]]:
        """Build and return the MCP tool dispatch table keyed by tool name."""
        return {
            "delete_file": self.fmt_delete_file,
            "delete_directory": self.fmt_delete_directory,
        }


def build_service(cfg: FileDeleteConfig) -> DeleteFileService:
    """Construct a DeleteFileService from a typed config object."""
    allowed_dirs = [Path(d) for d in cfg.allowed_dirs]
    if not allowed_dirs:
        logger.warning("ALLOWED_DIRS is empty — all paths will be rejected")
    return DeleteFileService(
        allowed_dirs=allowed_dirs,
    )


def validate_file_delete_security(cfg: FileDeleteConfig) -> list[SecurityCheckResult]:
    """File-delete's own configuration checks, in the order the posture contract expects.

    The allowed-directories part is delegated to validate_file_security_base() so one definition of
    those rules serves all three file servers. The function never raises for a policy violation and
    performs no filesystem mutation.

    Messages report counts and setting names only: allowed directory paths are sensitive values.
    """
    checks = validate_file_security_base(cfg.allowed_dirs)

    roots = [
        entry
        for entry in cfg.allowed_dirs
        if entry and Path(entry).resolve() == Path("/")
    ]
    if not cfg.allowed_dirs:
        root_status = SecurityCheckStatus.NOT_APPLICABLE
        root_reason = REASON_NOT_APPLICABLE
        root_message = "no allowed_dirs entry is configured to allow a delete"
    elif roots:
        root_status = SecurityCheckStatus.FAILED
        root_reason = REASON_CONFIG_INVALID
        root_message = (
            f"allowed_dirs contains the filesystem root in {len(roots)} of "
            f"{len(cfg.allowed_dirs)} entries"
        )
    else:
        root_status = SecurityCheckStatus.OK
        root_reason = REASON_OK
        root_message = "no allowed_dirs entry resolves to the filesystem root"
    checks.append(
        SecurityCheckResult(
            check_id="server.allowed_root_protected",
            status=root_status,
            reason_code=root_reason,
            message=root_message,
        )
    )

    return checks
