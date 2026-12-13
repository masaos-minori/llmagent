"""scripts/audit_store/client.py — Consumer-facing audit client: the only append path.

One entry point per process (REQ-001): the client is the only place that knows the store,
the contract shape, the vocabularies, and the unavailable state. A consumer builds no
record and chooses no failure behavior; it passes the contract event and calls `append`.

`append` is the only write path. Failure behavior is a caller-visible state, not a log
line: when the Writer cannot be reached the audit-required operation is refused with the
typed `AuditUnavailableError` before the operation runs, never silently dropped
(REQ-002, ADR-018 Decision 7, INV-04).

Caller identity is read from the Writer side, never taken from the caller: identity comes
from kernel-supplied socket peer credentials checked against the configured allow-list at
the Writer, and a caller-supplied identity is not trusted (ADR-018 Decision 5, INV-03,
REQ-009). The client passes identity once, at the connection, and exposes it read-only.

The identity fields of the contract (`service`, `service_instance_id`, `stream_id`,
`actor_type`, `actor_id_hash`) are the connection's, not the consumer's: the client stamps
them at append from the values given at construction, so a consumer supplies only the
event-specific fields (owner decision of 2026-12-04, AC-9). `stream_id` is filled as the
`service_instance_id`, which is the working assumption recorded in
`docs/41_db/db_10_audit_store.md` while NC-005 stays open. `actor_type` is `service` for a
client-attached process, and `actor_id_hash` is the hash of the peer identity the Writer
obtained, never a value the caller declared.

The shape, the vocabularies, and the size limit are read from `audit_store.events`
(Plan `auditsql002`); the client adds no shape of its own and writes no file. The
Writer is reached through the `AuditWriter` seam, the no-SQL API boundary that ADR-018
records as the enforced boundary: only `append`, the availability state, and the peer
identity cross it.
"""

from __future__ import annotations

import hashlib
from dataclasses import replace
from typing import Protocol

from audit_store.events import AuditEvent, validate_event


class AuditUnavailableError(RuntimeError):
    """Audit append refused because the Writer cannot be reached (AC-2, INV-04)."""


class AuditAppendUnknownError(AuditUnavailableError):
    """The append was sent and the outcome is unknown, so the record may already
    exist (REQ-004, AC-5). A handler that catches the parent still catches this."""


class UnauthenticatedCallerError(RuntimeError):
    """Caller identity refused: only kernel-supplied peer credentials are trusted (INV-03)."""


class UnavailableWriter:
    """The explicit unavailable Writer state, for a process whose Writer cannot be reached.

    A consumer that appends through the client attached to this Writer is refused with
    `AuditUnavailableError`, so the unavailable state is never read as success (INV-04).
    The processes bind the socket-backed Writer instead; this state remains for tests
    and for a process that is built without one.
    """

    def append(self, event: AuditEvent) -> str:
        """Refuse the append: no Writer can be reached."""
        raise AuditUnavailableError("audit Writer is unavailable")

    def is_available(self) -> bool:
        """Always unavailable."""
        return False

    def capacity_state(self) -> str | None:
        """No state is reported by a Writer that cannot be reached."""
        return None

    def accepts_new_operations(self) -> bool:
        """False: an unreachable Writer is never read as accepting new work (REQ-004)."""
        return False

    def caller_identity(self) -> str:
        """No peer credentials exist for an unreachable Writer."""
        return ""


ACTOR_TYPE = "service"  # the kind of actor a client-attached process is attributed to


class AuditWriter(Protocol):
    """The no-SQL boundary the client is allowed to use: append, availability, state, identity.

    Five reads: append, availability, the capacity state, the decision that follows from it,
    and the peer identity the Writer derived.
    """

    def append(self, event: AuditEvent) -> str:
        """Append one validated event and return its record hash."""
        ...

    def is_available(self) -> bool:
        """Whether the Writer can be reached for an append."""
        ...

    def capacity_state(self) -> str | None:
        """The capacity state the Writer reported, or None when it reported none."""
        ...

    def accepts_new_operations(self) -> bool:
        """Whether a new operation may start; a completion record is appended regardless."""
        ...

    def caller_identity(self) -> str:
        """The peer identity the Writer obtained from kernel socket credentials."""
        ...


class AuditClient:
    """Consumer-facing audit client; `append` is the only write path (AC-1).

    The client builds no event shape; it takes the contract event the consumer supplies,
    stamps the identity fields of the connection onto it, validates, and appends.
    """

    def __init__(
        self,
        writer: AuditWriter,
        *,
        service: str = "",
        service_instance_id: str = "",
    ) -> None:
        """Bind the client to one Writer connection and the process it represents."""
        self._writer = writer
        self._service = service
        self._instance_id = service_instance_id

    @property
    def caller_identity(self) -> str:
        """Caller identity as the Writer supplied it; never a value the caller declared."""
        identity = self._writer.caller_identity()
        if not identity:
            raise UnauthenticatedCallerError(
                "caller identity is not available from the connection"
            )
        return identity

    def is_available(self) -> bool:
        """Whether the connection can append, read from the seam (REQ-002, REQ-010).

        The consumer-facing availability read: the call boundary (Plan row 23) and the
        health body (Plan row 25) report the state without reaching the Writer seam, so the
        state is exposed here rather than through a public writer attribute.
        """
        return self._writer.is_available()

    def capacity_state(self) -> str | None:
        """The capacity state of the connection, read from the seam (REQ-004).

        The health body (Plan row 25) reports this value as it is, so the client decides
        nothing about thresholds or state names.
        """
        return self._writer.capacity_state()

    def accepts_new_operations(self) -> bool:
        """Whether a new side-effecting operation may start, read from the seam (REQ-004).

        The call boundary (Plan row 23) gates on this decision, so the client delegates it
        rather than re-deciding it here.
        """
        return self._writer.accepts_new_operations()

    def append(self, event: AuditEvent) -> str:
        """Append one contract event through the Writer and return its record hash.

        Raises `AuditUnavailableError` when the Writer cannot be reached, before the
        audit-required operation runs, and `ValueError` for a value outside the contract
        vocabularies, allow-list, or size limit (AC-7). A critical capacity state is not a
        refusal here: the refusal rule lives at the call boundary, so the completion record
        of an operation that already ran is still written (REQ-004).
        """
        if not self._writer.is_available():
            raise AuditUnavailableError("audit Writer is unavailable")
        identity = self.caller_identity
        stamped = replace(
            event,
            service=self._service,
            service_instance_id=self._instance_id,
            stream_id=self._instance_id,
            actor_type=ACTOR_TYPE,
            actor_id_hash=hashlib.sha256(identity.encode("utf-8")).hexdigest(),
        )
        validate_event(stamped)
        return self._writer.append(stamped)

    def flush(self) -> None:
        """Complete the connection explicitly or refuse it (REQ-012, AC-12).

        The client keeps no buffer of its own: the Writer commits inside the append
        transaction, so a flush is the assertion that the connection is still usable at
        the moment the process closes. An unavailable connection is refused with the typed
        state, never logged and continued past, so process end cannot report success over
        a missing record.
        """
        if not self._writer.is_available():
            raise AuditUnavailableError("audit Writer is unavailable")
