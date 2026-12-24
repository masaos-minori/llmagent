#!/usr/bin/env python3
"""scripts/mcp_servers/file/common.py

Shared security helpers for file-read-mcp, file-write-mcp, and file-delete-mcp — all functions
raise domain exceptions on policy violations.

validate_file_security_base() is the startup-time entry point: it reports the allowed-directory
rules the three file servers share as Security Posture checks, so each file server validates its
own configuration before HTTP bind instead of being audited by the Agent.
"""

from __future__ import annotations

import os
import stat as _stat
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

from audit_store.client import AuditUnavailableError
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from shared.security.posture_contract import SecurityPosture
from shared.security.result_dto import (
    REASON_ALLOWED_DIR_INVALID,
    REASON_ALLOWLIST_EMPTY,
    REASON_NOT_APPLICABLE,
    REASON_OK,
    SecurityCheckResult,
    SecurityCheckStatus,
)

from mcp_servers.audit import AuditEmission, count_and_report, path_identifier
from mcp_servers.dispatch import audit_client
from mcp_servers.execution_context import ExecutionContext
from mcp_servers.health_response import dedup_health_details, make_health_response


class FileAuthorizationError(RuntimeError):
    """Raised when a path/permission policy check fails (HTTP 403)."""


class FileValidationError(ValueError):
    """Raised on invalid input (HTTP 400/422)."""


# (session_id, request_id, idempotency_key) of the call being dispatched.
_CALL_IDENTITY: ContextVar[tuple[str, str, str]] = ContextVar(
    "file_call_identity", default=("", "", "")
)


@contextmanager
def bind_call_identity(context: ExecutionContext | None) -> Iterator[None]:
    """Bind the call identity for the service-layer audit records of one dispatch.

    `asyncio.to_thread()` copies the context, so the handler thread reads the same
    values. A programmatic call without a context binds empty identifiers.
    """
    identity = (
        (context.session_id, context.request_id, context.idempotency_key)
        if context is not None
        else ("", "", "")
    )
    token = _CALL_IDENTITY.set(identity)
    try:
        yield
    finally:
        _CALL_IDENTITY.reset(token)


def call_identity() -> tuple[str, str, str]:
    """Return the bound (session_id, request_id, idempotency_key)."""
    return _CALL_IDENTITY.get()


def resolve_safe(raw_path: str, allowed_dirs: list[Path]) -> Path:
    """Resolve symlinks; verify path is under one of allowed_dirs. Raises 403/400."""
    try:
        resolved = Path(raw_path).resolve()
    except OSError as e:
        raise FileValidationError("Invalid path") from e
    for allowed in allowed_dirs:
        try:
            resolved.relative_to(allowed.resolve())
            return resolved
        except ValueError:
            continue
    raise FileAuthorizationError(
        "Access denied: path is outside allowed directories",
    )


def require_file(target: Path, raw_path: str) -> None:
    """Raise 404/400 if target does not exist or is not a file."""
    if not target.exists():
        raise FileNotFoundError(f"File does not exist: {raw_path}")
    if not target.is_file():
        raise FileValidationError(f"Not a file: {raw_path}")


def require_dir(target: Path, raw_path: str) -> None:
    """Raise 404/400 if target does not exist or is not a directory."""
    if not target.exists():
        raise FileNotFoundError(f"Path does not exist: {raw_path}")
    if not target.is_dir():
        raise FileValidationError(f"Not a directory: {raw_path}")


class FileSecurityMixin:
    """Mixin providing path validation methods for file service classes.

    Subclasses must define `self._allowed_dirs: list[Path]`.
    """

    _allowed_dirs: list[Path]

    def _resolve_safe(self, raw_path: str) -> Path:
        """Resolve and validate path against allowed_dirs."""
        resolved: Path = resolve_safe(raw_path, self._allowed_dirs)
        return resolved

    def _require_file(self, target: Path, raw_path: str) -> None:
        """Validate that target is an existing file; raises FileValidationError otherwise."""
        require_file(target, raw_path)

    def _require_dir(self, target: Path, raw_path: str) -> None:
        """Validate that target is an existing directory; raises FileValidationError otherwise."""
        require_dir(target, raw_path)


def check_size_limit(target: Path, max_bytes: int) -> int:
    """Return file size; raise 413 if it exceeds max_bytes."""
    try:
        size = target.stat().st_size
    except OSError as e:
        raise FileValidationError(str(e)) from e
    if size > max_bytes:
        raise FileValidationError(
            f"File size exceeds the limit ({max_bytes} bytes): {size} bytes",
        )
    return size


def format_permissions(mode: int) -> str:
    """Return a 9-char rwx string from a stat mode int."""
    return _stat.filemode(mode)[1:]


def availability_flags(allowed_dirs: list[str]) -> tuple[bool, str]:
    """Return (enabled, disabled_reason) for a file-{read,write,delete} server."""
    if allowed_dirs:
        return True, ""
    return False, "allowed_dirs is empty"


def requested_target(args: Mapping[str, object], keys: Sequence[str]) -> str:
    """The caller's requested path: the first non-empty string among `keys`, else `""`.

    A value that is not a string is not a target, so a non-string `path` yields `""` instead of a
    `TypeError`; a path still enters a record only through `path_identifier()`.

    The order of `keys` is the order the caller's request is read in, so the write server names
    `path`, `source`, `destination` and the delete server names `path` only.
    """
    for key in keys:
        value = args.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def call_tool_details(target: str, roots: Sequence[str]) -> dict[str, str]:
    """The `details_json` payload every file-server call_tool record carries.

    `requested_target` is the caller's requested path as the contract carries it, and it is read
    for an empty target too, so the details block stays complete when no path was supplied.
    """
    return {
        "pre_condition": "",
        "post_condition": "",
        "requested_target": path_identifier(target, roots),
    }


def emit_file_audit_event(
    *,
    roots: Sequence[str],
    session_id: str,
    request_id: str,
    action: str,
    target: str,
    outcome: str,
    error_code: str = "",
    idempotency_key: str = "",
    details: Mapping[str, object] | None = None,
    emission: AuditEmission | None = None,
) -> None:
    """Append one file-server record, through the caller's guard when one is given (REQ-004).

    Without `emission` the call has no guard of its own, so the client this process bound with its
    server key is read here and one guard is built for the call. A refused append is reported
    through the shared best-effort counter rather than hidden, because a swallowed failure is a
    missing record (INV-04).

    `server_key` is not a record field: it is the `service` value the client stamps. The optional
    condition and target fields are `details_json` entries and the path identity is `target_id`.
    """
    if emission is None:
        emission = AuditEmission(
            audit_client(),
            session_id=session_id,
            request_id=request_id,
            action=action,
            target_type="file",
            idempotency_key=idempotency_key,
        )
    try:
        emission.emit(
            target=path_identifier(target, roots) if target else "",
            outcome=outcome,
            error_code=error_code,
            details=details,
        )
    except AuditUnavailableError as exc:
        # Reported rather than hidden: the record is missing, and the count says so.
        count_and_report(str(exc), action)


def _check(
    check_id: str,
    status: SecurityCheckStatus,
    reason_code: str,
    message: str,
) -> SecurityCheckResult:
    """One posture check result carrying the shared default versions."""
    return SecurityCheckResult(
        check_id=check_id,
        status=status,
        reason_code=reason_code,
        message=message,
    )


def validate_file_security_base(
    allowed_dirs: Sequence[str],
) -> list[SecurityCheckResult]:
    """The allowed-directories checks every file server shares, in the fixed order.

    Startup-time view of the same facts availability_flags() and _build_health_deps() report at
    request time: an empty allowlist means the server is disabled, and a configured entry that is
    not a directory means the server cannot operate on it. It never raises for a policy violation,
    and the two check ids are always present, with not_applicable used instead of omitting a check.

    Existence is tested on the configured string with Path.is_dir(); symlink resolution stays a
    request-time concern already handled by resolve_safe(). An empty entry counts as invalid
    because it resolves to the current working directory, which is not a configured boundary.

    Messages report counts and state only: allowed directory paths are sensitive paths.
    """
    if allowed_dirs:
        configured_check = _check(
            "server.allowed_dirs_configured",
            SecurityCheckStatus.OK,
            REASON_OK,
            "configured allowed_dirs is non-empty",
        )
    else:
        configured_check = _check(
            "server.allowed_dirs_configured",
            SecurityCheckStatus.FAILED,
            REASON_ALLOWLIST_EMPTY,
            "allowed_dirs is empty so the server is disabled",
        )

    invalid = [entry for entry in allowed_dirs if not entry or not Path(entry).is_dir()]
    if not allowed_dirs:
        exist_check = _check(
            "server.allowed_dirs_exist",
            SecurityCheckStatus.NOT_APPLICABLE,
            REASON_NOT_APPLICABLE,
            "no allowed_dirs entry is configured to check",
        )
    elif invalid:
        exist_check = _check(
            "server.allowed_dirs_exist",
            SecurityCheckStatus.FAILED,
            REASON_ALLOWED_DIR_INVALID,
            f"{len(invalid)} of {len(allowed_dirs)} allowed_dirs entries are not directories",
        )
    else:
        exist_check = _check(
            "server.allowed_dirs_exist",
            SecurityCheckStatus.OK,
            REASON_OK,
            "every allowed_dirs entry is an existing directory",
        )

    return [configured_check, exist_check]


def _build_health_deps(allowed_dirs: list[str]) -> dict[str, str]:
    """Build health check dependency status dict.

    Checks that the server's own configured allowed_dirs exist, since those
    are the only directories the server can actually operate on.
    Returns an empty dict when all dependencies are healthy,
    or a dict with error messages for failed checks.
    """
    deps: dict[str, str] = {}
    for raw_dir in allowed_dirs:
        try:
            if not _stat.S_ISDIR(os.stat(raw_dir).st_mode):
                deps["filesystem"] = f"{raw_dir} is not a directory"
                break
        except OSError as e:
            deps["filesystem"] = f"check failed: {e}"
            break
    return deps


# ── Common exception handlers and health endpoint ─────────────────────────────


def _make_error_handler(status_code: int):
    async def handler(_req: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=status_code)

    return handler


_on_auth_error = _make_error_handler(403)
_on_not_found = _make_error_handler(404)
_on_validation_error = _make_error_handler(422)


def setup_exception_handlers(app: FastAPI) -> None:
    """Register the file domain's 403/404/422 exception handlers on the FastAPI app."""
    app.add_exception_handler(FileAuthorizationError, _on_auth_error)
    app.add_exception_handler(FileNotFoundError, _on_not_found)
    app.add_exception_handler(FileValidationError, _on_validation_error)


async def _health(
    allowed_dirs: list[str],
    posture: SecurityPosture | None = None,
) -> JSONResponse:
    """Build and return a health check response, publishing this server's posture when given.

    deps stays the availability view and details is not folded with posture data. details carries the
    read-only dedup metrics block under the single "dedup" key only when this server's dedup store
    is open (REQ-004); without a store the helper returns nothing and details stays as it is today.
    ready is derived by make_health_response() so the three file servers cannot each
    invent their own rule. The posture parameter is optional so a file server that has not been
    wired yet keeps publishing today's payload unchanged.
    """
    deps = _build_health_deps(allowed_dirs)
    details: dict[str, object] = {}
    details.update(dedup_health_details())
    return make_health_response(deps, details, security=posture)
