"""
tests/audit_store/test_maintenance_protocol.py
Unit tests for audit_store/maintenance_protocol.py (implementation procedure 7).

Covers: each maintenance kind parses with its typed arguments, an unknown kind, an
unknown argument, a mistyped argument, a missing required argument, the hold scope
grammar, and a reply carrying counts and findings, including the hold and release count
fields (REQ-002, REQ-008; AC-2).
"""

from __future__ import annotations

import pytest
from audit_store import ipc_protocol
from audit_store import maintenance_protocol as mod


def _payload(kind: str, **arguments: object) -> dict[str, object]:
    """One decoded request payload."""
    return {"kind": kind, "arguments": dict(arguments)}


class TestKinds:
    def test_kind_set_is_the_four_maintenance_commands(self) -> None:
        assert mod.MAINTENANCE_KINDS == {
            mod.KIND_PURGE,
            mod.KIND_VERIFY,
            mod.KIND_HOLD,
            mod.KIND_RELEASE,
        }

    def test_runtime_request_set_is_unchanged_by_the_maintenance_kinds(self) -> None:
        # The runtime set is append-only by construction (REQ-002); the maintenance
        # vocabulary must not enter it.
        assert ipc_protocol.REQUEST_KINDS == {"hello", "append", "status"}
        assert not set(mod.MAINTENANCE_KINDS) & set(ipc_protocol.REQUEST_KINDS)

    def test_kinds_with_no_required_argument_accept_an_empty_request(self) -> None:
        # `hold` and `release` require their own argument, so only these two parse empty.
        for kind in (mod.KIND_PURGE, mod.KIND_VERIFY):
            request = mod.parse_maintenance_request({"kind": kind})
            assert request.kind == kind
            assert request.stream_id == ""
            assert request.hold_id == ""
            assert request.scope == ""

    def test_purge_parses_its_stream_argument(self) -> None:
        request = mod.parse_maintenance_request(
            _payload(mod.KIND_PURGE, stream_id="s1")
        )
        assert request == mod.MaintenanceRequest(kind=mod.KIND_PURGE, stream_id="s1")

    def test_verify_takes_only_the_optional_stream(self) -> None:
        request = mod.parse_maintenance_request(
            _payload(mod.KIND_VERIFY, stream_id="s1")
        )
        assert request == mod.MaintenanceRequest(kind=mod.KIND_VERIFY, stream_id="s1")

    def test_hold_requires_its_scope(self) -> None:
        request = mod.parse_maintenance_request(
            _payload(mod.KIND_HOLD, hold_id="h1", scope="stream:s1")
        )
        assert request == mod.MaintenanceRequest(
            kind=mod.KIND_HOLD, hold_id="h1", scope="stream:s1"
        )

    def test_release_requires_its_hold(self) -> None:
        request = mod.parse_maintenance_request(
            _payload(mod.KIND_RELEASE, hold_id="h1")
        )
        assert request == mod.MaintenanceRequest(kind=mod.KIND_RELEASE, hold_id="h1")


class TestRefusals:
    def test_unknown_kind_is_refused(self) -> None:
        with pytest.raises(mod.ProtocolError, match="maintenance vocabulary"):
            mod.parse_maintenance_request(_payload("append"))

    def test_kind_that_is_not_a_string_is_refused(self) -> None:
        with pytest.raises(mod.ProtocolError, match="maintenance vocabulary"):
            mod.parse_maintenance_request({"kind": 1})

    def test_unknown_argument_name_is_refused(self) -> None:
        with pytest.raises(mod.ProtocolError, match="allowed names"):
            mod.parse_maintenance_request(_payload(mod.KIND_PURGE, statement="DELETE"))

    def test_argument_allowed_for_another_kind_is_refused(self) -> None:
        with pytest.raises(mod.ProtocolError, match="allowed names"):
            mod.parse_maintenance_request(_payload(mod.KIND_VERIFY, hold_id="h1"))

    def test_missing_required_argument_is_refused(self) -> None:
        with pytest.raises(mod.ProtocolError, match="missing required argument"):
            mod.parse_maintenance_request(_payload(mod.KIND_HOLD, hold_id="h1"))
        with pytest.raises(mod.ProtocolError, match="missing required argument"):
            mod.parse_maintenance_request(_payload(mod.KIND_RELEASE))

    def test_mistyped_argument_is_refused(self) -> None:
        with pytest.raises(mod.ProtocolError, match="non-empty string"):
            mod.parse_maintenance_request(_payload(mod.KIND_PURGE, stream_id=42))
        with pytest.raises(mod.ProtocolError, match="non-empty string"):
            mod.parse_maintenance_request(_payload(mod.KIND_RELEASE, hold_id=""))

    def test_arguments_must_be_an_object(self) -> None:
        with pytest.raises(mod.ProtocolError, match="arguments is not an object"):
            mod.parse_maintenance_request({"kind": mod.KIND_PURGE, "arguments": ["s1"]})

    def test_scope_grammar_accepts_all_and_one_stream(self) -> None:
        assert (
            mod.parse_maintenance_request(_payload(mod.KIND_HOLD, scope="all")).scope
            == "all"
        )
        request = mod.parse_maintenance_request(
            _payload(mod.KIND_HOLD, scope="stream:s1")
        )
        assert request.scope == "stream:s1"

    def test_scope_outside_the_grammar_is_refused(self) -> None:
        for scope in ("stream:", "stream", "all:s1", "STREAM:s1"):
            with pytest.raises(mod.ProtocolError, match="scope outside"):
                mod.parse_maintenance_request(_payload(mod.KIND_HOLD, scope=scope))

    def test_no_argument_can_carry_a_statement(self) -> None:
        # AC-8: the vocabulary has no field whose value reads as SQL text.
        for kind, names in mod.MAINTENANCE_ARGS.items():
            assert all(name in ("stream_id", "hold_id", "scope") for name in names), (
                f"{kind} accepts an argument that is not a typed identifier"
            )


class TestReplies:
    def test_reply_carries_counts_and_findings(self) -> None:
        reply = mod.maintenance_reply(
            mod.KIND_PURGE,
            deleted=4,
            blocked=1,
            batches=2,
            findings=[{"stream_id": "s1", "event_seq": 9, "reason": "sequence_gap"}],
        )
        assert reply == {
            "ok": True,
            "kind": "purge",
            "deleted": 4,
            "blocked": 1,
            "batches": 2,
            "findings": [{"stream_id": "s1", "event_seq": 9, "reason": "sequence_gap"}],
        }

    def test_reply_fields_are_the_contract_fields(self) -> None:
        assert mod.REPLY_FIELDS == {
            "deleted",
            "blocked",
            "batches",
            "findings",
            "created",
            "released",
        }
        assert mod.FINDING_FIELDS == {"stream_id", "event_seq", "reason"}

    def test_hold_and_release_replies_use_their_count_fields(self) -> None:
        # `created` and `released` are the write results of the two hold kinds.
        assert mod.maintenance_reply(mod.KIND_HOLD, created=1) == {
            "ok": True,
            "kind": "hold",
            "created": 1,
        }
        assert mod.maintenance_reply(mod.KIND_RELEASE, released=0) == {
            "ok": True,
            "kind": "release",
            "released": 0,
        }

    def test_reply_refuses_a_field_outside_the_contract(self) -> None:
        with pytest.raises(mod.ProtocolError, match="reply field outside"):
            mod.maintenance_reply(mod.KIND_VERIFY, deleted=1, rows_seen=3)

    def test_reply_refuses_a_non_count(self) -> None:
        with pytest.raises(mod.ProtocolError, match="must be a count"):
            mod.maintenance_reply(mod.KIND_PURGE, deleted="4")

    def test_reply_refuses_a_finding_field_outside_the_contract(self) -> None:
        with pytest.raises(mod.ProtocolError, match="finding field outside"):
            mod.maintenance_reply(
                mod.KIND_VERIFY, findings=[{"stream_id": "s1", "detail": "extra"}]
            )

    def test_error_path_uses_the_closed_reply_codes(self) -> None:
        # The reply-code set is the runtime protocol's; this module adds no code of its own.
        assert ipc_protocol.error_reply("bad_request") == {
            "ok": False,
            "error": "bad_request",
        }
        with pytest.raises(mod.ProtocolError, match="unknown reply code"):
            ipc_protocol.error_reply("purge_failed")

    def test_reply_refuses_a_kind_outside_the_vocabulary(self) -> None:
        with pytest.raises(mod.ProtocolError, match="maintenance vocabulary"):
            mod.maintenance_reply("append", deleted=1)
