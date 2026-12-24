"""
tests/audit_store/test_maintenance_protocol.py
Unit tests for audit_store/maintenance_protocol.py (implementation procedure 7).

Covers: each maintenance kind parses with its typed arguments, an unknown kind, an
unknown argument, a mistyped argument, a missing required argument, the hold scope
grammar, and a reply carrying counts, findings, rows and a manifest, including the hold
and release count fields, the resolve kind and its reply count field, and the largest reply
against the configured maintenance frame limit (REQ-001, REQ-002, REQ-003, REQ-008;
AC-2, AC-3, AC-4).
"""

from __future__ import annotations

import pytest
from audit_store import ipc_protocol
from audit_store import maintenance_protocol as mod


def _payload(kind: str, **arguments: object) -> dict[str, object]:
    """One decoded request payload."""
    return {"kind": kind, "arguments": dict(arguments)}


class TestKinds:
    def test_kind_set_is_the_eight_maintenance_commands(self) -> None:
        assert mod.MAINTENANCE_KINDS == {
            mod.KIND_PURGE,
            mod.KIND_VERIFY,
            mod.KIND_HOLD,
            mod.KIND_RELEASE,
            mod.KIND_QUERY,
            mod.KIND_EXPORT,
            mod.KIND_BACKUP,
            mod.KIND_RESOLVE,
        }

    def test_runtime_request_set_is_unchanged_by_the_maintenance_kinds(self) -> None:
        # The runtime set is append-only by construction (REQ-002); the maintenance
        # vocabulary must not enter it.
        assert ipc_protocol.REQUEST_KINDS == {"hello", "append", "status"}
        assert not set(mod.MAINTENANCE_KINDS) & set(ipc_protocol.REQUEST_KINDS)

    def test_kinds_with_no_required_argument_accept_an_empty_request(self) -> None:
        # `hold` and `release` require their own argument and the read and copy kinds
        # require their period, so only `purge`, `verify` and `backup` parse empty.
        for kind in (mod.KIND_PURGE, mod.KIND_VERIFY, mod.KIND_BACKUP):
            request = mod.parse_maintenance_request({"kind": kind})
            assert request.kind == kind
            assert request.stream_id == ""
            assert request.hold_id == ""
            assert request.scope == ""
            assert request.arguments == {}

    def test_purge_parses_its_stream_argument(self) -> None:
        request = mod.parse_maintenance_request(
            _payload(mod.KIND_PURGE, stream_id="s1")
        )
        assert request == mod.MaintenanceRequest(
            kind=mod.KIND_PURGE, stream_id="s1", arguments={"stream_id": "s1"}
        )

    def test_verify_takes_only_the_optional_stream(self) -> None:
        request = mod.parse_maintenance_request(
            _payload(mod.KIND_VERIFY, stream_id="s1")
        )
        assert request == mod.MaintenanceRequest(
            kind=mod.KIND_VERIFY, stream_id="s1", arguments={"stream_id": "s1"}
        )

    def test_hold_requires_its_scope(self) -> None:
        request = mod.parse_maintenance_request(
            _payload(mod.KIND_HOLD, hold_id="h1", scope="stream:s1")
        )
        assert request == mod.MaintenanceRequest(
            kind=mod.KIND_HOLD,
            hold_id="h1",
            scope="stream:s1",
            arguments={"hold_id": "h1", "scope": "stream:s1"},
        )

    def test_release_requires_its_hold(self) -> None:
        request = mod.parse_maintenance_request(
            _payload(mod.KIND_RELEASE, hold_id="h1")
        )
        assert request == mod.MaintenanceRequest(
            kind=mod.KIND_RELEASE,
            hold_id="h1",
            arguments={"hold_id": "h1"},
        )

    def test_query_carries_its_period_as_named_arguments(self) -> None:
        # REQ-001: the read kinds keep every argument a named typed field, so the period is
        # readable without parsing a value.
        request = mod.parse_maintenance_request(
            _payload(mod.KIND_QUERY, period_start="1", period_end="2", limit="1000")
        )
        assert request.kind == mod.KIND_QUERY
        assert request.arguments == {
            "period_start": "1",
            "period_end": "2",
            "limit": "1000",
        }

    def test_export_adds_format_and_filter_arguments_to_the_period(self) -> None:
        request = mod.parse_maintenance_request(
            _payload(
                mod.KIND_EXPORT,
                period_start="1",
                period_end="2",
                filter_column="outcome",
                filter_value="ok",
                format="csv",
            )
        )
        assert request.arguments == {
            "period_start": "1",
            "period_end": "2",
            "filter_column": "outcome",
            "filter_value": "ok",
            "format": "csv",
        }

    def test_backup_takes_no_argument(self) -> None:
        # The generation identifier is the job id the Writer assigns, not a request field.
        assert mod.MAINTENANCE_ARGS[mod.KIND_BACKUP] == frozenset()
        request = mod.parse_maintenance_request({"kind": mod.KIND_BACKUP})
        assert request.arguments == {}

    def test_resolve_names_only_the_operation_identifier(self) -> None:
        # REQ-002: `operation_id` is the only argument `resolve` accepts.
        assert mod.MAINTENANCE_ARGS[mod.KIND_RESOLVE] == frozenset({"operation_id"})
        request = mod.parse_maintenance_request(
            _payload(mod.KIND_RESOLVE, operation_id="op-1")
        )
        assert request.arguments == {"operation_id": "op-1"}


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

    def test_a_read_or_copy_kind_without_its_period_is_refused(self) -> None:
        # AC-3: the mandatory period is checkable at the protocol boundary (REQ-002).
        for kind in (mod.KIND_QUERY, mod.KIND_EXPORT):
            with pytest.raises(mod.ProtocolError, match="missing required argument"):
                mod.parse_maintenance_request(_payload(kind, period_start="1"))
            with pytest.raises(mod.ProtocolError, match="missing required argument"):
                mod.parse_maintenance_request(_payload(kind))

    def test_backup_refuses_an_argument(self) -> None:
        with pytest.raises(mod.ProtocolError, match="allowed names"):
            mod.parse_maintenance_request(_payload(mod.KIND_BACKUP, stream_id="s1"))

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

    def test_query_refuses_format_which_only_export_accepts(self) -> None:
        with pytest.raises(mod.ProtocolError, match="allowed names"):
            mod.parse_maintenance_request(
                _payload(mod.KIND_QUERY, period_start="1", period_end="2", format="csv")
            )

    def test_no_argument_can_carry_a_statement(self) -> None:
        # AC-8: the vocabulary has no field whose value reads as SQL text. Every accepted
        # name is a typed identifier, not a statement, table or column expression.
        typed_names = {
            "stream_id",
            "hold_id",
            "scope",
            "period_start",
            "period_end",
            "filter_column",
            "filter_value",
            "limit",
            "format",
            "operation_id",
        }
        for kind, names in mod.MAINTENANCE_ARGS.items():
            assert all(name in typed_names for name in names), (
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
            "resolved",
            "rows",
            "manifest",
            "truncated",
        }
        assert mod.FINDING_FIELDS == {"stream_id", "event_seq", "reason"}
        # The reply shape is the identification fields plus the two outcome fields the Writer
        # outage rule reads, with `details_json` and the hash-chain fields excluded.
        assert mod.QUERY_ROW_FIELDS == {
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
        assert len(mod.QUERY_ROW_FIELDS) == 19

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

    def test_query_reply_carries_rows_and_truncation(self) -> None:
        # REQ-003: `rows` is a list of objects inside the projection, `truncated` a bool.
        row = {
            name: (1 if name in ("schema_version", "event_seq") else "x")
            for name in mod.QUERY_ROW_FIELDS
        }
        reply = mod.maintenance_reply(mod.KIND_QUERY, rows=[row], truncated=True)
        assert reply == {"ok": True, "kind": "query", "rows": [row], "truncated": True}

    def test_backup_reply_carries_the_manifest_object(self) -> None:
        reply = mod.maintenance_reply(
            mod.KIND_BACKUP, manifest={"backup_id": "job-1", "rows": 12}
        )
        assert reply == {
            "ok": True,
            "kind": "backup",
            "manifest": {"backup_id": "job-1", "rows": 12},
        }

    def test_query_row_field_outside_the_projection_is_refused(self) -> None:
        with pytest.raises(mod.ProtocolError, match="query row field outside"):
            mod.maintenance_reply(
                mod.KIND_QUERY,
                rows=[{"event_id": "e1", "details_json": "{}"}],
                truncated=False,
            )

    def test_rows_must_be_a_list_of_objects(self) -> None:
        with pytest.raises(mod.ProtocolError, match="rows must be a list"):
            mod.maintenance_reply(
                mod.KIND_QUERY, rows={"event_id": "e1"}, truncated=False
            )
        with pytest.raises(mod.ProtocolError, match="a query row must be an object"):
            mod.maintenance_reply(mod.KIND_QUERY, rows=["e1"], truncated=False)

    def test_manifest_and_truncated_refuse_the_wrong_shape(self) -> None:
        with pytest.raises(mod.ProtocolError, match="manifest must be an object"):
            mod.maintenance_reply(mod.KIND_BACKUP, manifest=["job-1"])
        with pytest.raises(mod.ProtocolError, match="truncated must be a bool"):
            mod.maintenance_reply(mod.KIND_QUERY, rows=[], truncated=1)

    def test_largest_reply_fits_the_amended_maintenance_frame_limit(self) -> None:
        """AC-4: the full-cap reply (1000 rows, 19 fields) encodes inside 1048576 B.

        Measured 2026-12-13 at the realistic maximum row shape: 713 B per row, so the
        1000-row reply is 714,056 B, which is inside the amended maintenance frame limit
        (owner decision of 2026-12-08) and outside the value the Plan first recorded
        (524288 B). The two outcome fields add 63 B per row over the 17-field shape. The
        runtime limit stays 16384 B.
        """
        row = {
            "event_id": "0198f3a6-0000-7000-8000-000000000000",
            "schema_version": 1,
            "event_type": "mcp_tool_exec",
            "occurred_at": 1765200000.0,
            "recorded_at": 1765200001.5,
            "service": "mcp_server",
            "stream_id": "stream-0001",
            "event_seq": 123456,
            "source": "agent",
            "actor_type": "user",
            "actor_id_hash": "a" * 64,
            "session_id": "0198f3a6-0000-7000-8000-000000000000",
            "turn_id": "0198f3a6-0000-7000-8000-000000000000",
            "workflow_id": "0198f3a6-0000-7000-8000-000000000000",
            "task_id": "0198f3a6-0000-7000-8000-000000000000",
            "operation_id": "0198f3a6-0000-7000-8000-000000000000",
            "request_id": "0198f3a6-0000-7000-8000-000000000000",
            "outcome": "rejected",
            "write_outcome": "termination_unconfirmed",
        }
        reply = mod.maintenance_reply(mod.KIND_QUERY, rows=[row] * 1000, truncated=True)
        frame = ipc_protocol.encode_frame(reply, max_bytes=1048576)
        assert len(frame) == 714056
        # The limit the Plan first recorded cannot carry this reply.
        with pytest.raises(ipc_protocol.FrameTooLargeError):
            ipc_protocol.encode_frame(reply, max_bytes=524288)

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


def test_a_bool_is_not_a_count() -> None:
    with pytest.raises(ipc_protocol.ProtocolError, match="must be a count"):
        mod.maintenance_reply(mod.KIND_HOLD, created=True)
