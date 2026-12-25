"""scripts/audit_store/maintenance_protocol.py — Maintenance request vocabulary of the Audit Writer.

The maintenance socket accepts eight kinds only: `purge`, `verify`, `hold`, `release`,
`query`, `export`, `backup` and `resolve` (REQ-001). The runtime request set in
`scripts/audit_store/ipc_protocol.py` stays the
three-kind set pinned by its test, so the two vocabularies cannot serve each other's
kinds: the append path stays append-only by construction, and this module is the
vocabulary of the maintenance path.

Every argument is a named typed field, so no argument value can be read as SQL and no
parser is needed. The retention window and the batch size are configuration values read
by the caller, not request fields, so a request cannot widen a purge past the configured
bound. Reply codes come from the closed set in `scripts/audit_store/ipc_protocol.py`.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from typing import Any

from audit_store.ipc_protocol import ProtocolError, ok_reply

__all__ = [
    "FINDING_FIELDS",
    "KIND_BACKUP",
    "KIND_EXPORT",
    "KIND_HOLD",
    "KIND_PURGE",
    "KIND_QUERY",
    "KIND_RELEASE",
    "KIND_RESOLVE",
    "KIND_VERIFY",
    "MAINTENANCE_ARGS",
    "MAINTENANCE_KINDS",
    "MaintenanceRequest",
    "ProtocolError",
    "QUERY_ROW_FIELDS",
    "REPLY_FIELDS",
    "SCOPE_ALL",
    "SCOPE_STREAM_PREFIX",
    "maintenance_reply",
    "parse_maintenance_request",
]

KIND_PURGE = "purge"
KIND_VERIFY = "verify"
KIND_HOLD = "hold"
KIND_RELEASE = "release"
KIND_QUERY = "query"
KIND_EXPORT = "export"
KIND_BACKUP = "backup"
KIND_RESOLVE = "resolve"
MAINTENANCE_KINDS = frozenset(
    {
        KIND_PURGE,
        KIND_VERIFY,
        KIND_HOLD,
        KIND_RELEASE,
        KIND_QUERY,
        KIND_EXPORT,
        KIND_BACKUP,
        KIND_RESOLVE,
    }
)

# Hold scope grammar (the Plan's assumption, pinned by the companion test): the whole
# store, or one stream named as `stream:<stream_id>`.
SCOPE_ALL = "all"
SCOPE_STREAM_PREFIX = "stream:"

# Allowed argument names per kind. `verify` takes the optional stream; `hold` needs its
# scope and `release` needs the hold it lifts. The read and copy kinds need their period;
# `backup` takes no argument, its generation identifier is the job id the Writer assigns;
# `resolve` needs the `operation_id` of the operation it links to (REQ-002).
MAINTENANCE_ARGS: dict[str, frozenset[str]] = {
    KIND_PURGE: frozenset({"stream_id"}),
    KIND_VERIFY: frozenset({"stream_id"}),
    KIND_HOLD: frozenset({"stream_id", "hold_id", "scope"}),
    KIND_RELEASE: frozenset({"hold_id"}),
    KIND_QUERY: frozenset(
        {"period_start", "period_end", "filter_column", "filter_value", "limit"}
    ),
    KIND_EXPORT: frozenset(
        {
            "period_start",
            "period_end",
            "filter_column",
            "filter_value",
            "limit",
            "format",
        }
    ),
    KIND_BACKUP: frozenset(),
    KIND_RESOLVE: frozenset({"operation_id"}),
}

_REQUIRED_ARGS: dict[str, frozenset[str]] = {
    KIND_PURGE: frozenset(),
    KIND_VERIFY: frozenset(),
    KIND_HOLD: frozenset({"scope"}),
    KIND_RELEASE: frozenset({"hold_id"}),
    KIND_QUERY: frozenset({"period_start", "period_end"}),
    KIND_EXPORT: frozenset({"period_start", "period_end"}),
    KIND_BACKUP: frozenset(),
    KIND_RESOLVE: frozenset({"operation_id"}),
}

# Reply fields: counts and findings, the shape the operator commands and the tests read.
# `created` and `released` are the hold write results (owner decision of 2026-12-07) and
# `resolved` is the resolution count (REQ-002): the purge and verify kinds use the other
# fields, so every reply is still a count or findings.
# `rows`, `manifest` and `truncated` are the read and copy results (REQ-003): `rows` is a
# list of query row payloads, `manifest` the backup manifest object, `truncated` a bool.
REPLY_FIELDS = frozenset(
    {
        "deleted",
        "blocked",
        "batches",
        "findings",
        "created",
        "released",
        "resolved",
        "rows",
        "manifest",
        "truncated",
    }
)
FINDING_FIELDS = frozenset({"stream_id", "event_seq", "reason"})

# Query row payload: the identification fields, plus `outcome` and `write_outcome` as the
# evidence fields the Writer outage rule reads. `details_json` and the hash-chain fields
# stay excluded. Filter columns such as `tool_name`, `error_code` and `target_id` may sit
# outside this set, so a query can filter on them without returning them.
QUERY_ROW_FIELDS = frozenset(
    {
        "event_id",
        "schema_version",
        "event_type",
        "occurred_at",
        "recorded_at",
        "service",
        "stream_id",
        "event_seq",
        "source",
        "actor_type",
        "actor_id_hash",
        "session_id",
        "turn_id",
        "workflow_id",
        "task_id",
        "operation_id",
        "request_id",
        "outcome",
        "write_outcome",
    }
)


class PartialEffectError(RuntimeError):
    """A maintenance job failed after it may have changed state.

    The Writer answers it `append_unknown` instead of `store_refused`, so an operator is
    not told that a command with a committed or published effect was refused.
    """


@dataclasses.dataclass(frozen=True)
class MaintenanceRequest:
    """One parsed maintenance request: its kind and its typed arguments."""

    kind: str
    stream_id: str = ""
    hold_id: str = ""
    scope: str = ""
    arguments: dict[str, str] = dataclasses.field(default_factory=dict)


def parse_maintenance_request(payload: dict[str, Any]) -> MaintenanceRequest:
    """Read one decoded payload into its kind and typed arguments (REQ-008).

    Raises `ProtocolError` for an unknown kind, an argument outside the allowed names, a
    missing required argument, an argument that is not a non-empty string, or a scope
    outside the accepted grammar.
    """
    kind = payload.get("kind")
    if not isinstance(kind, str) or kind not in MAINTENANCE_KINDS:
        raise ProtocolError(f"kind outside the maintenance vocabulary: {kind!r}")
    arguments = payload.get("arguments", {})
    if not isinstance(arguments, dict):
        raise ProtocolError("arguments is not an object")
    allowed = MAINTENANCE_ARGS[kind]
    unknown = sorted(set(arguments) - allowed)
    if unknown:
        raise ProtocolError(f"argument outside the allowed names for {kind}: {unknown}")
    missing = sorted(_REQUIRED_ARGS[kind] - set(arguments))
    if missing:
        raise ProtocolError(f"missing required argument for {kind}: {missing}")
    typed: dict[str, str] = {}
    for name, value in arguments.items():
        if not isinstance(value, str) or not value:
            raise ProtocolError(f"argument {name!r} must be a non-empty string")
        typed[name] = value
    scope = typed.get("scope", "")
    if scope:
        if scope != SCOPE_ALL and not (
            scope.startswith(SCOPE_STREAM_PREFIX)
            and len(scope) > len(SCOPE_STREAM_PREFIX)
        ):
            raise ProtocolError(f"scope outside the accepted grammar: {scope!r}")
        typed["scope"] = scope
    return MaintenanceRequest(
        kind=kind,
        stream_id=typed.get("stream_id", ""),
        hold_id=typed.get("hold_id", ""),
        scope=scope,
        arguments=typed,
    )


def _check_objects(
    name: str, value: object, item_error: str, label: str, allowed: frozenset[str]
) -> None:
    """Refuse anything but a list of objects holding only the allowed fields."""
    if not isinstance(value, list):
        raise ProtocolError(f"{name} must be a list")
    for item in value:
        if not isinstance(item, dict):
            raise ProtocolError(item_error)
        unknown = sorted(set(item) - allowed)
        if unknown:
            raise ProtocolError(f"{label} field outside the contract: {unknown}")


def _check_findings(name: str, value: object) -> None:
    _check_objects(
        name, value, "a finding must be an object", "finding", FINDING_FIELDS
    )


def _check_rows(name: str, value: object) -> None:
    _check_objects(
        name, value, "a query row must be an object", "query row", QUERY_ROW_FIELDS
    )


def _check_manifest(name: str, value: object) -> None:
    if not isinstance(value, dict):
        raise ProtocolError(f"{name} must be an object")


def _check_truncated(name: str, value: object) -> None:
    if not isinstance(value, bool):
        raise ProtocolError(f"{name} must be a bool")


def _check_count(name: str, value: object) -> None:
    # bool is an int subclass, and True is not a count
    if isinstance(value, bool) or not isinstance(value, int):
        raise ProtocolError(f"reply field {name!r} must be a count")


_REPLY_VALIDATORS: dict[str, Callable[[str, object], None]] = {
    "findings": _check_findings,
    "rows": _check_rows,
    "manifest": _check_manifest,
    "truncated": _check_truncated,
}


def maintenance_reply(kind: str, **fields: object) -> dict[str, Any]:
    """Build the ok reply for one maintenance kind with the result fields.

    Counts are ints and `findings` is a list of objects carrying the finding fields; the
    read and copy kinds add `rows` (objects inside `QUERY_ROW_FIELDS`), `manifest` (an
    object) and `truncated` (a bool); the error path uses `ipc_protocol.error_reply` with
    the closed reply-code set.
    """
    if kind not in MAINTENANCE_KINDS:
        raise ProtocolError(f"kind outside the maintenance vocabulary: {kind!r}")
    for name, value in fields.items():
        if name not in REPLY_FIELDS:
            raise ProtocolError(f"reply field outside the contract: {name!r}")
        _REPLY_VALIDATORS.get(name, _check_count)(name, value)
    return ok_reply(kind=kind, **fields)
