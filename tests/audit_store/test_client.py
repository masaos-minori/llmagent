"""
tests/audit_store/test_client.py
Red line for the audit client (implementation procedure 3), asserted through the shared
fixture of Plan row 1 (`tests/conftest.py::audit_client_fixture`).

Covers: one append path; the typed unavailable state raised before the audit-required
operation runs; caller identity taken from the writer side and never from the caller
(ADR-018 Decision 5, INV-03); the contract shape passed through with no local shape;
the identity fields stamped from the connection (owner decision of 2026-12-04, AC-9);
the shutdown flush completed or refused (REQ-012, AC-12); the two capacity reads passed
through from the seam, with `append` still allowed at critical (REQ-004, AC-4); no file
write (AC-1, AC-2, AC-9).
The assertion fails before the client module exists.
"""

from __future__ import annotations

import builtins
import hashlib
import inspect

import pytest
from audit_store import client as mod
from audit_store.events import AuditEvent
from shared.capacity_metrics import CapacityLevel


def _event() -> AuditEvent:
    """Build a minimal valid event with the contract shape.

    The identity fields are left empty: they are the connection's, stamped by the client
    (owner decision of 2026-12-04), so a consumer supplies only event-specific fields.
    """
    return AuditEvent(
        event_id="0198f3a6-0000-7000-8000-000000000001",
        event_type="turn_start",
        outcome="ok",
    )


class _UnreachableWriter:
    """A Writer that cannot be reached: every append is refused."""

    def append(self, event: AuditEvent) -> str:
        raise mod.AuditUnavailableError("audit Writer is unavailable")

    def is_available(self) -> bool:
        return False

    def capacity_state(self) -> str | None:
        return None

    def accepts_new_operations(self) -> bool:
        return False

    def caller_identity(self) -> str:
        return ""


class TestUnavailableState:
    def test_append_failure_raises_the_typed_unavailable_state_before_the_operation_runs(
        self, audit_client_fixture
    ) -> None:
        """A failed audit-required append is refused with the typed state, never dropped (AC-2)."""
        fixture = audit_client_fixture()
        fixture.writer.set_unavailable()
        with pytest.raises(mod.AuditUnavailableError):
            fixture.client.append(_event())
        # The operation was refused before it ran: nothing reached the writer.
        assert fixture.events == []

    def test_the_availability_state_is_read_through_the_client(
        self, audit_client_fixture
    ) -> None:
        """Rows 23 and 25 report availability from the client, never from the seam itself."""
        fixture = audit_client_fixture()
        assert fixture.client.is_available() is True

        fixture.writer.set_unavailable()
        assert fixture.client.is_available() is False

    def test_the_capacity_reads_are_passed_through_from_the_seam(
        self, audit_client_fixture
    ) -> None:
        """The client delegates both reads and decides nothing about thresholds (REQ-004)."""
        fixture = audit_client_fixture()
        assert fixture.client.capacity_state() is None
        assert fixture.client.accepts_new_operations() is True

        fixture.writer.set_capacity_state(CapacityLevel.OK)
        assert fixture.client.capacity_state() == CapacityLevel.OK
        assert fixture.client.accepts_new_operations() is True

        fixture.writer.set_capacity_state(CapacityLevel.WARNING)
        assert fixture.client.capacity_state() == CapacityLevel.WARNING
        assert fixture.client.accepts_new_operations() is True

        fixture.writer.set_capacity_state(CapacityLevel.CRITICAL)
        assert fixture.client.capacity_state() == CapacityLevel.CRITICAL
        assert fixture.client.accepts_new_operations() is False

    def test_append_still_runs_at_a_critical_state(self, audit_client_fixture) -> None:
        """AC-4: the refusal rule is at the call boundary, so a completion record is written."""
        fixture = audit_client_fixture()
        fixture.writer.set_capacity_state(CapacityLevel.CRITICAL)
        fixture.client.append(_event())
        assert len(fixture.events) == 1


class TestOneAppendPath:
    def test_append_is_the_only_write_path(self, audit_client_fixture) -> None:
        """The client exposes no second write path (AC-1); `flush` is the shutdown assertion, not a write path (REQ-012), and the state reads are reads, not write paths (REQ-002, REQ-004, REQ-010)."""
        fixture = audit_client_fixture()
        public_calls = sorted(
            name
            for name, value in inspect.getmembers(fixture.client, callable)
            if not name.startswith("_")
        )
        # Row 13 added the two capacity reads, so the write path is still `append` alone and
        # the rest of the public surface is state reads.
        assert public_calls == [
            "accepts_new_operations",
            "append",
            "capacity_state",
            "flush",
            "is_available",
        ]

    def test_the_writer_seam_exposes_no_query_or_mutation_beyond_append(
        self, audit_client_fixture
    ) -> None:
        """The enforced boundary is the no-SQL API, so the seam carries only append (AC-1)."""
        fixture = audit_client_fixture()
        for name in (
            "execute",
            "executemany",
            "sql",
            "query",
            "delete",
            "update",
            "commit",
        ):
            assert not hasattr(fixture.writer, name)


class TestCallerIdentity:
    def test_identity_comes_from_the_writer_and_not_from_the_caller(
        self, audit_client_fixture
    ) -> None:
        """ADR-018 Decision 5 and INV-03: a caller-supplied identity is never trusted (AC-9)."""
        fixture = audit_client_fixture()
        params = inspect.signature(fixture.client.append).parameters
        for name in ("caller", "source", "actor"):
            assert name not in params
        assert fixture.client.caller_identity == fixture.writer.caller_identity()

    def test_identity_is_bound_to_the_connection_not_to_a_declaration(
        self, audit_client_fixture
    ) -> None:
        """The identity the client reports follows the peer the writer reached, not a claim."""
        fixture = audit_client_fixture()
        fixture.writer.set_caller_identity("allow-listed-caller-b")
        assert fixture.client.caller_identity == "allow-listed-caller-b"


class TestNoLocalShape:
    def test_the_consumer_fields_pass_through_unchanged(
        self, audit_client_fixture
    ) -> None:
        """The client builds no record shape; the consumer's fields reach the Writer as they are (AC-1)."""
        fixture = audit_client_fixture()
        event = _event()
        fixture.client.append(event)
        stored = fixture.events[0]
        consumer_fields = {
            name: getattr(event, name)
            for name in ("event_id", "event_type", "outcome", "details_json")
        }
        assert {
            name: getattr(stored, name) for name in consumer_fields
        } == consumer_fields
        assert stored is not event

    def test_the_identity_fields_come_from_the_connection(
        self, audit_client_fixture
    ) -> None:
        """AC-9: the identity fields are the connection's, stamped by the client (owner decision of 2026-12-04)."""
        fixture = audit_client_fixture()
        fixture.client.append(_event())
        stored = fixture.events[0]
        assert stored.service == "agent"
        assert stored.service_instance_id == "instance-a"
        assert stored.stream_id == "instance-a"  # the working assumption, NC-005 open
        assert stored.actor_type == mod.ACTOR_TYPE
        assert (
            stored.actor_id_hash == hashlib.sha256(b"allow-listed-caller").hexdigest()
        )

    def test_an_unreachable_writer_refuses_the_append(
        self, audit_client_fixture
    ) -> None:
        """An unreachable Writer is a refusal, never success (INV-04)."""
        client = mod.AuditClient(_UnreachableWriter(), service="agent")
        with pytest.raises(mod.AuditUnavailableError):
            client.append(_event())
        with pytest.raises(mod.UnauthenticatedCallerError):
            _ = client.caller_identity


class TestShutdownFlush:
    def test_flush_completes_while_the_connection_is_usable(
        self, audit_client_fixture
    ) -> None:
        """A usable connection completes the flush at process end (AC-12)."""
        fixture = audit_client_fixture()
        fixture.client.flush()

    def test_flush_refuses_an_unavailable_connection(
        self, audit_client_fixture
    ) -> None:
        """Process end reports a refusal, never success over a missing record (REQ-012)."""
        fixture = audit_client_fixture()
        fixture.writer.set_unavailable()
        with pytest.raises(mod.AuditUnavailableError):
            fixture.client.flush()


class TestNoFileWrite:
    def test_append_writes_no_file(
        self, audit_client_fixture, monkeypatch, tmp_path
    ) -> None:
        """The client is not an ordinary logger and writes no file (AC-1)."""

        def forbidden_open(*args: object, **kwargs: object) -> None:
            raise AssertionError("the client must not write a file")

        monkeypatch.setattr(builtins, "open", forbidden_open)
        fixture = audit_client_fixture()
        fixture.client.append(_event())
        assert list(tmp_path.iterdir()) == []
