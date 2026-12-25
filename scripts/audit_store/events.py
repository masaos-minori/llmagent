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
never a subset. ``error_code`` values are read from the shared vocabulary
(``scripts/shared/error_codes.py``), so the closed set is stated once. ``error_code``
is ``""`` when no failure occurred.
"""

from __future__ import annotations

import hashlib
import re
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import get_args

import orjson
from shared.error_codes import ERROR_CODES as SHARED_ERROR_CODES
from shared.json_utils import dumps as _json_dumps
from shared.write_outcome import WriteOutcome

# Live values enumerated from scripts/ emitters on 2026-12-03 plus contract values.
EVENT_TYPES: frozenset[str] = frozenset(
    {
        "auth_failure",
        "corrupt_record",
        "maintenance_op",
        "memory_op",
        "mcp_tool_exec",
        "privileged_action",
        "retention_purged",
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

# An intent record names an operation before it runs: one of these event types with this
# outcome. The Writer refuses it at a critical store, retention keeps it until its completion,
# and the MCP reconciler reads it.
INTENT_EVENT_TYPES: frozenset[str] = frozenset({"tool_exec", "mcp_tool_exec"})
INTENT_OUTCOME = "allowed"

_MAINTENANCE_SOURCE = "maintenance"

# write_outcome is carried as the opaque closed enum from scripts/shared/write_outcome.py;
# the spelling decision stays there. "" means the event is not a write event.
WRITE_OUTCOME_VALUES: frozenset[str] = frozenset(get_args(WriteOutcome))

# Derived reference: the closed code vocabulary is stated in scripts/shared/error_codes.py,
# the lowest layer this module is allowed to read, so no code is restated here
# (plan shellmcp002 row 35; asserted by tests/shared/test_error_codes.py).
ERROR_CODES: frozenset[str] = SHARED_ERROR_CODES

MAX_EVENT_BYTES = 8192

# Per-event_type details_json key allow-list: live key=value pairs enumerated from
# the emitters on 2026-12-03 plus the contract's own preview fields (REQ-009:
# original length, content hash, truncation flag).
# Owner decision of 2026-12-04 (auditsql003 session, recorded for the governance doc):
# the non-contract record fields are carried as string values under the allow-listed
# keys below; path-like or URL-like values enter as sha256 hex, and `decision`/`is_error`
# additionally map to `outcome` where their values fit the closed vocabulary.
_PREVIEW_KEYS = frozenset(
    {"args_preview_length", "args_preview_hash", "args_preview_truncated"}
)
DETAILS_ALLOW_LIST: dict[str, frozenset[str]] = {
    "auth_failure": _PREVIEW_KEYS,
    "corrupt_record": _PREVIEW_KEYS | {"message_id"},
    # `maintenance_op` is not part of the 2026-12-03 enumeration: its keys are the contract
    # values of one maintenance run (Plan 20261208-065410_auditops003, REQ-008), describing
    # one query, export or backup run rather than the store's state, plus one link key that
    # carries the original `operation_id` of a resolved operation (Plan
    # 20261212-180559_audout003, REQ-001).
    "maintenance_op": _PREVIEW_KEYS
    | {"op", "rows_returned", "format", "path_hash", "backup_id", "truncated"}
    | {"resolved_operation"},
    "memory_op": _PREVIEW_KEYS
    | {"action", "memory_id", "dry_run", "count", "ok", "job_id"},
    "mcp_tool_exec": _PREVIEW_KEYS
    | {
        "duration_ms",
        "result_count",
        "latency_ms",
        "query_len",
        "host",
        # The optional condition and target fields of the retired `AuditRecord` stay as
        # string values here (Plan rows 22, 34); a path-like value enters as sha256 hex.
        "pre_condition",
        "post_condition",
        "requested_target",
        "canonical_target",
        # Owner decision of 2026-12-05: the live key=value pairs the MCP entry files emit are
        # registered here instead of being mapped onto the keys above, so a detail key stays
        # comparable across servers and no test assertion target is weakened. These are the
        # keys the ten entry files emit at the call boundary (Plan rows 26-39).
        "error_kind",
        "max_results",
        "shown_count",
        "truncated",
        "match_count",
        "paths_count",
        "root_identity",
        "indexed_count",
        "skipped_count",
        "failed_count",
        "deleted_count",
        # Owner decision of 2026-12-05 (confirmed in this batch): the key=value pairs the four
        # dedicated JSON-Lines writers emitted are registered here as the inventory outcome
        # (Plan rows 31, 33, 36, 38), so switching those writers to a client append does not
        # weaken a test assertion target. `op` is `tool_name`, `call` is `operation_id`,
        # `path` is `target_id`, and before/after are the condition keys above; `elapsed` is the
        # shell writer's own duration key rather than `duration_ms`.
        "phase",
        "approved",
        "cmd",
        "argv",
        "cwd",
        "uid",
        "exit",
        "elapsed",
        "user",
        # The `commit` identifier the github writer carries for a write operation; the repo,
        # branch, and path identifiers are contract `target_id` components instead.
        "commit",
        # Plan 20261211-080921_gitreview003, REQ-004: the recorded step of the bounded
        # termination sequence, carried as a string value at the git call boundary.
        "termination_result",
    },
    "privileged_action": _PREVIEW_KEYS | {"generation"},
    # `retention_purged` is not part of the 2026-12-03 enumeration: its keys are the
    # contract values of the retention work (Plan 20261207-112218_auditops001, REQ-006),
    # describing one batch of one run rather than the store's state.
    "retention_purged": _PREVIEW_KEYS
    | {"run_id", "stream_id", "rows_deleted", "rows_blocked", "batches_run"},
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
    "tool_approval": _PREVIEW_KEYS
    | {
        "operation_type",
        "resource_scope",
        "risk",
        "decision",
        "preview_source",
        "fallback_reason",
    },
    "tool_exec": _PREVIEW_KEYS
    | {
        "operation_type",
        "resource_scope",
        "dedup_state",
        "execution_snapshot_json",
        "artifact_uri",
    },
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


def maintenance_event(details: dict[str, str]) -> AuditEvent:
    """The `maintenance_op` record of one completed maintenance run."""
    return AuditEvent(
        event_id=str(uuid.uuid4()),
        event_type="maintenance_op",
        occurred_at=time.time(),
        source=_MAINTENANCE_SOURCE,
        outcome="ok",
        details_json=details,
    )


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


def carry_value(value: object) -> str:
    """Normalize a non-contract record value for `details_json` (owner decision of 2026-12-04).

    String values that match the path or URL pattern are carried as sha256 hex, so the
    REQ-009 reject below can never fire on an emitter-supplied value; every other value
    is carried as its string form.
    """
    text = str(value)
    if _ABSOLUTE_PATH_PATTERN.search(text) or _URL_PATTERN.search(text):
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
    return text


def detail_value(value: object) -> str:
    """One `details_json` value as a string, from the single value-normalization authority.

    `details_json` is `dict[str, str]`, so a structured value is carried as canonical JSON and
    an absent value as the empty string; a boolean keeps the JSON-literal spelling. Path-like or
    URL-like content enters as sha256 hex through `carry_value()`, so the REQ-009 reject cannot
    fire on an emitter-supplied value. Every emitter uses this function rather than its own copy.
    """
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return carry_value(value)
    return carry_value(_json_dumps(value))
