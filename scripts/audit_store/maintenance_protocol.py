"""scripts/audit_store/maintenance_protocol.py — Maintenance request vocabulary of the Audit Writer.

The maintenance socket accepts four kinds only: `purge`, `verify`, `hold` and `release`
(REQ-008). The runtime request set in `scripts/audit_store/ipc_protocol.py` stays the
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
from typing import Any

from audit_store.ipc_protocol import ProtocolError, ok_reply

KIND_PURGE = "purge"
KIND_VERIFY = "verify"
KIND_HOLD = "hold"
KIND_RELEASE = "release"
MAINTENANCE_KINDS = frozenset({KIND_PURGE, KIND_VERIFY, KIND_HOLD, KIND_RELEASE})

# Hold scope grammar (the Plan's assumption, pinned by the companion test): the whole
# store, or one stream named as `stream:<stream_id>`.
SCOPE_ALL = "all"
SCOPE_STREAM_PREFIX = "stream:"

# Allowed argument names per kind. `verify` takes the optional stream; `hold` needs its
# scope and `release` needs the hold it lifts.
MAINTENANCE_ARGS: dict[str, frozenset[str]] = {
    KIND_PURGE: frozenset({"stream_id"}),
    KIND_VERIFY: frozenset({"stream_id"}),
    KIND_HOLD: frozenset({"stream_id", "hold_id", "scope"}),
    KIND_RELEASE: frozenset({"hold_id"}),
}

_REQUIRED_ARGS: dict[str, frozenset[str]] = {
    KIND_PURGE: frozenset(),
    KIND_VERIFY: frozenset(),
    KIND_HOLD: frozenset({"scope"}),
    KIND_RELEASE: frozenset({"hold_id"}),
}

# Reply fields: counts and findings, the shape the operator commands and the tests read.
# `created` and `released` are the hold write results (owner decision of 2026-12-07): the
# purge and verify kinds use the other fields, so every reply is still a count or findings.
REPLY_FIELDS = frozenset(
    {"deleted", "blocked", "batches", "findings", "created", "released"}
)
FINDING_FIELDS = frozenset({"stream_id", "event_seq", "reason"})


@dataclasses.dataclass(frozen=True)
class MaintenanceRequest:
    """One parsed maintenance request: its kind and its typed arguments."""

    kind: str
    stream_id: str = ""
    hold_id: str = ""
    scope: str = ""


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
    )


def maintenance_reply(kind: str, **fields: Any) -> dict[str, Any]:
    """Build the ok reply for one maintenance kind with the result fields.

    Counts are ints and `findings` is a list of objects carrying the finding fields; the
    error path uses `ipc_protocol.error_reply` with the closed reply-code set.
    """
    if kind not in MAINTENANCE_KINDS:
        raise ProtocolError(f"kind outside the maintenance vocabulary: {kind!r}")
    for name, value in fields.items():
        if name not in REPLY_FIELDS:
            raise ProtocolError(f"reply field outside the contract: {name!r}")
        if name == "findings":
            if not isinstance(value, list):
                raise ProtocolError("findings must be a list")
            for finding in value:
                if not isinstance(finding, dict):
                    raise ProtocolError("a finding must be an object")
                unknown = sorted(set(finding) - FINDING_FIELDS)
                if unknown:
                    raise ProtocolError(
                        f"finding field outside the contract: {unknown}"
                    )
        elif not isinstance(value, int):
            raise ProtocolError(f"reply field {name!r} must be a count")
    return ok_reply(kind=kind, **fields)
