"""scripts/mcp_servers/audit.py — The MCP-side audit boundary: a consumer of the client.

All ten MCP servers reach the audit record through this module. It defines no record shape
and no vocabulary of its own: a consumer supplies the event-specific fields of the contract
shape from `audit_store.events` (REQ-001, REQ-005, REQ-006) and appends through the client
(REQ-001). The client is passed in, so the identity fields are the connection's, stamped at
append, never re-derived here (REQ-009, INV-03).

Field mapping (the retired local `AuditRecord` shape, per the normalization table in
`docs/41_db/db_10_audit_store.md`):

- `event` -> `event_type` (`mcp_tool_exec`), `ts` -> `occurred_at`, `tool` -> `tool_name`
- `error_type` -> `error_code`, read from the shared registry, never a local set
- `server_key` has no contract field: it is the `service` value the client stamps, so the
  client is built per process with the server key
- `detail` key=value pairs become `details_json` entries under the allow-listed keys; the
  optional condition and target fields stay as string values
- `target` -> `target_id`; `target_type` is the kind of object the operation acts on

Redaction stays intact through the migration: `hash_query_value` for query-like values and
`redact_url` for URLs. A details value that is path-like or URL-like enters as sha256 hex, so
the contract's REQ-009 reject cannot fire on a consumer-supplied value.

Failure behavior (REQ-002, AC-2, INV-04): a refused append is the typed
`AuditUnavailableError` and is never swallowed here. The exactly-once guard still reports a
second emission as a warning, because a second record is a shape decision, not a failure.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import threading
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from audit_store.client import AuditUnavailableError
from audit_store.events import AuditEvent, detail_value

if TYPE_CHECKING:
    from audit_store.client import AuditClient

logger = logging.getLogger(__name__)

_audit_failure_count = 0
_audit_failure_count_lock = threading.Lock()


def audit_failure_count() -> int:
    """Number of counted audit failures on the MCP best-effort path."""
    return _audit_failure_count


def count_and_report(reason: str, tool: str) -> None:
    """Count a best-effort failure and report it, so a skip is never read as success (option C).

    Only the approved exception reaches here: an audit-required call is refused at the call
    boundary before the handler runs, so a handler that emits from `finally` reports the refusal
    without raising over an in-flight exception. One report line per failure; the line names the
    tool only, never argument values.
    """
    global _audit_failure_count
    with _audit_failure_count_lock:
        _audit_failure_count += 1
    logger.warning("audit failure counted: %s (tool=%s)", reason, tool)


# URL path redaction: at most this many segments are kept; a segment is kept only
# when it is short, plain, and not token-shaped, and every other segment is "*".
_MAX_PATH_SEGMENTS = 8
_PLAIN_SEGMENT_RE = re.compile(r"^[A-Za-z0-9._~-]{1,24}$")
_HEX_TOKEN_RE = re.compile(r"^[0-9a-fA-F]{16,}$")
_ALNUM_TOKEN_RE = re.compile(r"^(?=.*\d)[A-Za-z0-9]{16,}$")
INVALID_URL = "invalid-url"


def hash_query_value(value: str) -> str:
    """Return a short stable hash of a query-like value for audit correlation.

    The value is trimmed and lowercased first, so the same query hashes equally
    whatever its casing or surrounding whitespace. The output is the first 16 hex
    characters of its SHA-256 and does not contain the value.
    """
    return hashlib.sha256(value.strip().lower().encode()).hexdigest()[:16]


def _redact_segment(segment: str) -> str:
    """Keep a short plain path segment and replace anything else with `*`."""
    if (
        _PLAIN_SEGMENT_RE.match(segment)
        and not _HEX_TOKEN_RE.match(segment)
        and not _ALNUM_TOKEN_RE.match(segment)
    ):
        return segment
    return "*"


def redact_url(url: str) -> str:
    """Return `scheme://host` plus a redacted path, or `invalid-url`.

    The port, user information, query, and fragment are dropped. At most eight path
    segments are kept (a longer path ends in `...`), and a segment is kept only when
    it is short, made of plain characters, and not token-shaped; every other segment
    becomes `*`. A URL without a scheme or host is returned as `invalid-url`.
    """
    try:
        parts = urlsplit(url)
        host = parts.hostname
    except ValueError:
        return INVALID_URL
    if not parts.scheme or not host:
        return INVALID_URL
    shown_host = f"[{host}]" if ":" in host else host
    segments = [s for s in parts.path.split("/") if s]
    kept = [_redact_segment(s) for s in segments[:_MAX_PATH_SEGMENTS]]
    if len(segments) > _MAX_PATH_SEGMENTS:
        kept.append("...")
    path = "".join(f"/{s}" for s in kept)
    return f"{parts.scheme}://{shown_host}{path}"


def path_identifier(path: str, roots: Sequence[str]) -> str:
    """Return a root-relative identifier for a path inside an authorized root, else a hash.

    `roots` are the currently authorized roots supplied by the caller, so the helper reads
    no configuration and stays policy-only. The path and each root are normalized
    textually — no filesystem access — so a path that reaches an authorized root only
    through a symlink falls back to the hash branch instead of exposing a path.

    Inside a root the result is the path relative to that root; otherwise it is the same
    16 hexadecimal characters `hash_query_value()` produces, so persisted values stay
    comparable across servers without exposing an absolute path.
    """
    normalized = _normalize_path(path)
    for root in roots:
        normalized_root = _normalize_path(root)
        if normalized == normalized_root:
            return "."
        if normalized_root and normalized.startswith(normalized_root + "/"):
            return normalized.removeprefix(normalized_root + "/")
    return hash_query_value(normalized)


def _normalize_path(value: str) -> str:
    """Normalize a path textually: expand `~`, collapse `.` and `..`, drop the trailing separator."""
    normalized = os.path.normpath(os.path.expanduser(value))
    return normalized.rstrip("/") or "/"


def idempotency_key_hash(key: str) -> str:
    """The logical-call key as the contract carries it: sha256 hex, never the raw key (REQ-003)."""
    return hashlib.sha256(key.encode("utf-8")).hexdigest() if key else ""


def append_event(client: AuditClient | None, event: AuditEvent) -> str:
    """Append one event through the client; an unbound client is the unavailable state.

    The writers that append outside the per-call guard use this, so the None case is decided in
    one place: it is the typed refusal, not a skip (REQ-002, INV-04).
    """
    if client is None:
        raise AuditUnavailableError("no audit client is bound to the boundary")
    return client.append(event)


def build_event(
    *,
    session_id: str,
    request_id: str,
    event_type: str = "mcp_tool_exec",
    tool_name: str = "",
    target_type: str = "",
    target_id: str = "",
    outcome: str = "",
    write_outcome: str = "",
    error_code: str = "",
    source: str = "mcp_server",
    idempotency_key: str = "",
    operation_id: str = "",
    details: Mapping[str, object] | None = None,
) -> AuditEvent:
    """Build the contract event from the fields this consumer owns; the client stamps identity.

    `details` is the allow-listed `details_json` payload: the key=value pairs the retired
    `detail` string carried, plus the optional condition and target fields. Each value enters
    as a string through the contract's own normalization. The three request values the boundary
    reads (Plan row 24) are contract fields, and the key enters hashed.

    `operation_id` is the contract field that groups one operation's intent and completion
    records (Plan row 31), so the four dedicated writers pass the bound call identity here
    instead of carrying it as a `detail` pair.

    `outcome` is the closed outcome vocabulary; a write outcome is not an outcome, so the
    classified write outcome goes to the contract's `write_outcome` field instead of `outcome`
    (Plan rows 36, 38 and the `scripts/shared/write_outcome.py` vocabulary).
    """
    return AuditEvent(
        event_id=str(uuid.uuid4()),
        event_type=event_type,
        occurred_at=time.time(),
        source=source,
        session_id=session_id,
        request_id=request_id,
        operation_id=operation_id,
        idempotency_key_hash=idempotency_key_hash(idempotency_key),
        tool_name=tool_name,
        target_type=target_type,
        target_id=target_id,
        outcome=outcome,
        write_outcome=write_outcome,
        error_code=error_code,
        details_json={
            key: detail_value(value) for key, value in (details or {}).items()
        },
    )


class AuditEmission:
    """Per-call guard that lets one authenticated call append exactly one event.

    Create one at the start of a handler with the client the process is bound to, and emit
    from its single `finally` block. `emit()` appends the first time and returns True; a
    later call appends nothing, logs a warning, and returns False, so the guard can never
    write a second record for the same call.

    A refused append is the typed `AuditUnavailableError`, raised here and reported by the
    caller: this module does not swallow it, because a swallowed failure is a missing record
    (REQ-002, AC-2, INV-04). A handler that emits from `finally` must report the refusal
    without raising over an in-flight exception.
    """

    def __init__(
        self,
        client: AuditClient | None,
        *,
        session_id: str,
        request_id: str,
        action: str,
        target_type: str = "",
        idempotency_key: str = "",
    ) -> None:
        """Bind the guard to the client and to the call identity the request carries.

        `session_id`, `request_id`, and `idempotency_key` are the three request values the
        boundary reads; they are contract fields, not caller identity, and the key enters the
        record hashed (Plan row 24, INV-03).

        `client` is the client the process is bound to, which can be None for a process with no
        declared server key; the absence is the unavailable state, not a way to skip the audit
        requirement, so `emit()` on a guard built with None raises the typed refusal.
        """
        self._client = client
        self._session_id = session_id
        self._request_id = request_id
        self._action = action
        self._target_type = target_type
        self._idempotency_key = idempotency_key
        self._emitted = False

    @property
    def emitted(self) -> bool:
        """Whether this call's record has been appended."""
        return self._emitted

    def emit(
        self,
        *,
        target: str,
        outcome: str,
        write_outcome: str = "",
        error_code: str = "",
        details: Mapping[str, object] | None = None,
    ) -> bool:
        """Append the event once; return whether this call appended it.

        Raises `AuditUnavailableError` when the Writer cannot be reached, and `ValueError`
        for a value outside the contract vocabularies, allow-list, or size limit (AC-7).
        """
        if self._emitted:
            logger.warning(
                "second audit emission ignored: tool=%s request_id=%s",
                self._action,
                self._request_id,
            )
            return False
        if self._client is None:
            raise AuditUnavailableError(
                f"no audit client is bound to the boundary for tool {self._action!r}"
            )
        self._emitted = True
        self._client.append(
            build_event(
                session_id=self._session_id,
                request_id=self._request_id,
                tool_name=self._action,
                target_type=self._target_type,
                target_id=target,
                outcome=outcome,
                write_outcome=write_outcome,
                error_code=error_code,
                idempotency_key=self._idempotency_key,
                details=details,
            )
        )
        return True


def emit_audit_record(
    client: AuditClient | None,
    *,
    session_id: str,
    request_id: str,
    action: str,
    target: str,
    outcome: str,
    write_outcome: str = "",
    error_code: str = "",
    details: Mapping[str, object] | None = None,
    target_type: str = "",
    idempotency_key: str = "",
    emission: AuditEmission | None = None,
) -> bool:
    """Append one record through the guard and report whether this call appended it.

    This is the module-level single-emission path shared by the `call_tool` handlers and the
    wrapper delegates: build-or-take the guard, emit once, and report a refused append through
    the best-effort counter, never raising over an in-flight exception (REQ-001, REQ-002,
    INV-04). `emission` is the guard the call built at entry; when it is None the guard is built
    from the supplied identifiers, so every emission still goes through the guard's one-append
    rule.
    """
    guard = emission or AuditEmission(
        client,
        session_id=session_id,
        request_id=request_id,
        action=action,
        target_type=target_type,
        idempotency_key=idempotency_key,
    )
    try:
        return guard.emit(
            target=target,
            outcome=outcome,
            write_outcome=write_outcome,
            error_code=error_code,
            details=details,
        )
    except AuditUnavailableError as exc:
        # Reported rather than hidden: the record is missing, and the count says so.
        count_and_report(str(exc), action)
        return False


class AuditSpan:
    """Context-manager span that owns one call's audit emission.

    Build one at the start of a handler with the client the process is bound to: the guard is
    constructed at entry, the outcome/error_code/write_outcome/target/details are recorded as the
    call progresses, and the single emission happens at exit through `emit_audit_record`. The span
    measures latency once, at exit, and hands it to `details_builder` when the record needs it
    (REQ-001).

    `__exit__` never suppresses an exception and never lets `AuditUnavailableError` escape: the
    refusal is reported inside `emit_audit_record`. A `ValueError` from the contract vocabulary
    still propagates, exactly as a `finally` emission does today.
    """

    def __init__(
        self,
        client: AuditClient | None,
        *,
        session_id: str,
        request_id: str,
        action: str,
        target_type: str = "",
        idempotency_key: str = "",
        default_outcome: str = "",
        default_error_code: str = "",
        details_builder: Callable[[float], tuple[str, Mapping[str, object]]]
        | None = None,
    ) -> None:
        """Bind the guard at entry and seed the outcome/error_code entry state."""
        self._client = client
        self._session_id = session_id
        self._request_id = request_id
        self._action = action
        self._target_type = target_type
        self._idempotency_key = idempotency_key
        self._details_builder = details_builder
        self._emission = AuditEmission(
            client,
            session_id=session_id,
            request_id=request_id,
            action=action,
            target_type=target_type,
            idempotency_key=idempotency_key,
        )
        self._t0 = time.perf_counter()
        self.outcome = default_outcome
        self.error_code = default_error_code
        self.write_outcome = ""
        self.target = ""
        self.details: dict[str, object] = {}
        self.landed = False

    def reject(self, error_code: str) -> None:
        """Record the rejected pair; the only AC-1-safe rejection path."""
        self.outcome = "rejected"
        self.error_code = error_code

    def set_outcome(
        self, outcome: str, error_code: str = "", *, write_outcome: str = ""
    ) -> None:
        """Assign a non-literal outcome/error_code/write_outcome pair."""
        self.outcome = outcome
        self.error_code = error_code
        self.write_outcome = write_outcome

    def __enter__(self) -> AuditSpan:
        return self

    def __exit__(self, *args: object) -> None:
        latency_ms = (time.perf_counter() - self._t0) * 1000
        if self._details_builder is not None:
            target, details = self._details_builder(latency_ms)
            self.target = target
            self.details = dict(details)
        self.landed = emit_audit_record(
            self._client,
            session_id=self._session_id,
            request_id=self._request_id,
            action=self._action,
            target=self.target,
            outcome=self.outcome,
            write_outcome=self.write_outcome,
            error_code=self.error_code,
            details=self.details,
            target_type=self._target_type,
            idempotency_key=self._idempotency_key,
            emission=self._emission,
        )
