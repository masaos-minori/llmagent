"""scripts/audit_store/events.py — Canonical audit event contract: frozen DTO, closed vocabularies, validation.

Single authority for the audit event shape (REQ-001 single-meaning fields, REQ-002
closed vocabularies, REQ-003 normalized names, REQ-009 size and allow-list limits).
No consumer decides the record shape locally.

Normalization map (see the table in docs/41_db/db_10_audit_store.md; emitters
migrate in plan 003, no legacy shape survives here):

- ``event`` -> ``event_type``
- ``ts`` -> ``occurred_at`` (UTC epoch seconds)
- ``error_type`` -> ``error_code``
- ``mcp_request_id`` -> ``request_id``
- ``task_linkage`` -> ``task_id``; ``turn_id`` stays the turn identifier
  (``task_id`` currently holds a turn ID in ``scripts/agent/audit_event_emitter.py``)
- ``build_write_audit_fields`` keys are absorbed into the contract fields

The values of ``event_type``, ``outcome``, and ``error_code`` are the frozen union
of the live values enumerated from the emitters and the contract's own values,
never a subset. ``error_code`` is ``""`` when no failure occurred.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import get_args

import orjson
from shared.write_outcome import WriteOutcome

# Live values enumerated from scripts/ emitters on 2026-12-03 plus contract values.
EVENT_TYPES: frozenset[str] = frozenset(
    {
        "auth_failure",
        "corrupt_record",
        "memory_op",
        "mcp_tool_exec",
        "privileged_action",
        "round_exec",
        "stage_completed",
        "tool_approval",
        "tool_exec",
        "turn_end",
        "turn_start",
        "workflow_start",
    }
)

# Live values from scripts/mcp_servers/audit.py and scripts/eventbus/audit.py.
OUTCOMES: frozenset[str] = frozenset({"ok", "error", "rejected", "allowed"})

# write_outcome is carried as the opaque closed enum from scripts/shared/write_outcome.py;
# the spelling decision stays there. "" means the event is not a write event.
WRITE_OUTCOME_VALUES: frozenset[str] = frozenset(get_args(WriteOutcome))

# Frozen union of the live error codes enumerated from scripts/ emitters on
# 2026-12-03 (tool_audit, eventbus, dispatch, dedup_gate, shared transport,
# mdq_error_codes.py, web_search, cicd) plus the contract's own values.
# The web_search http_<category> family is fixed to its documented categories.
ERROR_CODES: frozenset[str] = frozenset(
    {
        "authorization_error",
        "conflict",
        "consistency_error",
        "database_unavailable",
        "dedup_in_progress",
        "dedup_store_error",
        "dedup_unreplayable",
        "denied",
        "dispatch_error",
        "fetch_error",
        "http_client_error",
        "http_other",
        "http_rate_limited",
        "http_redirect",
        "http_server_error",
        "idempotency_key_required",
        "idempotency_key_reused",
        "invalid_tool_name",
        "network_error",
        "not_found",
        "parse_error",
        "provider_error",
        "rate_limit",
        "routing",
        "tool",
        "tool_disabled",
        "transport",
        "unexpected_error",
        "unknown_tool",
        "unsupported_content",
        "upstream_error",
        "validation_error",
    }
)

MAX_EVENT_BYTES = 8192

# Per-event_type details_json key allow-list: live key=value pairs enumerated from
# the emitters on 2026-12-03 plus the contract's own preview fields (REQ-009:
# original length, content hash, truncation flag).
_PREVIEW_KEYS = frozenset(
    {"args_preview_length", "args_preview_hash", "args_preview_truncated"}
)
DETAILS_ALLOW_LIST: dict[str, frozenset[str]] = {
    "auth_failure": _PREVIEW_KEYS,
    "corrupt_record": _PREVIEW_KEYS | {"message_id"},
    "memory_op": _PREVIEW_KEYS
    | {"action", "memory_id", "dry_run", "count", "ok", "job_id"},
    "mcp_tool_exec": _PREVIEW_KEYS
    | {"duration_ms", "result_count", "latency_ms", "query_len", "host"},
    "privileged_action": _PREVIEW_KEYS,
    "round_exec": _PREVIEW_KEYS
    | {
        "round_id",
        "tool_count",
        "mode",
        "has_side_effect",
        "trigger_tool",
        "elapsed_ms",
        "affected_tools",
        "serial_reason",
        "estimated_parallel_ms",
        "scheduling_mode",
    },
    "stage_completed": _PREVIEW_KEYS | {"stage_id", "elapsed_ms"},
    "tool_approval": _PREVIEW_KEYS,
    "tool_exec": _PREVIEW_KEYS,
    "turn_end": _PREVIEW_KEYS
    | {
        "elapsed_ms",
        "input_tokens",
        "output_tokens",
        "parse_error_count",
        "heartbeat_timeout_count",
        "reconnect_count",
        "partial_completion",
        "had_partial_text",
        "was_compensated",
        "error_kind",
    },
    "turn_start": _PREVIEW_KEYS | {"worker_id"},
    "workflow_start": _PREVIEW_KEYS | {"workflow_version"},
}

# Defense in depth (REQ-009): no absolute paths or URLs may enter the event.
# Compensates for the secrets-masker gap recorded in the Plan (UNK-03).
_ABSOLUTE_PATH_PATTERN = re.compile(r"^/")
_URL_PATTERN = re.compile(r"^[a-z][a-z0-9+.-]*://")


@dataclass(frozen=True)
class AuditEvent:
    """Frozen canonical audit event: the 27 contract fields in the issue's order."""

    event_id: str = ""
    schema_version: int = 1
    event_type: str = ""
    occurred_at: float = 0.0  # UTC epoch seconds (renamed from ts)
    recorded_at: float = 0.0  # stamped by the store at append time
    service: str = ""
    service_instance_id: str = ""
    stream_id: str = ""
    event_seq: int = 0  # allocated by the store in the append transaction
    source: str = ""
    actor_type: str = ""
    actor_id_hash: str = ""  # carried hashed, never raw
    session_id: str = ""
    turn_id: str = ""
    workflow_id: str = ""
    task_id: str = ""  # the workflow task, not the turn ID (task_linkage rename)
    operation_id: str = ""
    request_id: str = ""  # renamed from mcp_request_id
    idempotency_key_hash: str = ""  # carried hashed, never raw
    args_hash: str = ""
    tool_name: str = ""
    target_type: str = ""
    target_id: str = ""
    outcome: str = ""
    write_outcome: str = ""  # one of WRITE_OUTCOME_VALUES, or "" for non-write events
    error_code: str = ""  # one of ERROR_CODES, or "" when no failure occurred
    details_json: dict[str, str] = field(default_factory=dict)
    previous_hash: str = ""
    record_hash: str = ""  # computed by the store (procedure 5), not here


def validate_event(event: AuditEvent) -> None:
    """Reject values outside the closed sets, allow-list, or size limit (AC-7).

    Raises ValueError naming the field and the offending value.
    """
    if event.event_type not in EVENT_TYPES:
        raise ValueError(f"event_type outside closed vocabulary: {event.event_type!r}")
    if event.outcome not in OUTCOMES:
        raise ValueError(f"outcome outside closed vocabulary: {event.outcome!r}")
    if event.error_code and event.error_code not in ERROR_CODES:
        raise ValueError(f"error_code outside closed vocabulary: {event.error_code!r}")
    if event.write_outcome and event.write_outcome not in WRITE_OUTCOME_VALUES:
        raise ValueError(
            f"write_outcome outside closed vocabulary: {event.write_outcome!r}"
        )
    allowed = DETAILS_ALLOW_LIST[event.event_type]
    for key, value in event.details_json.items():
        if key not in allowed:
            raise ValueError(f"details_json key outside allow-list: {key!r}")
        _reject_path_or_url(f"details_json[{key!r}]", value)
    for name, value in asdict(event).items():
        if isinstance(value, str) and name != "details_json":
            _reject_path_or_url(name, value)
    size = len(orjson.dumps(asdict(event), option=orjson.OPT_SORT_KEYS))
    if size > MAX_EVENT_BYTES:
        raise ValueError(f"event exceeds size limit: {size} > {MAX_EVENT_BYTES} bytes")


def _reject_path_or_url(field_name: str, value: str) -> None:
    """Refuse an absolute path or URL pattern in any string value."""
    if _ABSOLUTE_PATH_PATTERN.search(value) or _URL_PATTERN.search(value):
        raise ValueError(f"{field_name} carries a path or URL: {value!r}")
