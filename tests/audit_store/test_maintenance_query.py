"""
tests/audit_store/test_maintenance_query.py
Unit tests for audit_store/maintenance_query.py (implementation procedure 10).

Covers: the projection field set and the statement's literal column list, a filter column
outside the whitelist, injected column or statement text, the mandatory period and its bound,
the row cap and the truncation report, one `maintenance_op` record per completed run, and the
largest reply against the configured maintenance frame limit (REQ-002, REQ-003, REQ-008;
AC-3, AC-4, AC-6).

The module hands the event to the caller's append callable, as `retention.py` does, so the
callable here records what it receives instead of inserting a row. Rows are written through
the runtime append path; the query runs on the granted maintenance connection.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from audit_store import ipc_protocol
from audit_store import maintenance_protocol as protocol
from audit_store import maintenance_query as mod
from audit_store import store as store_mod
from audit_store.events import AuditEvent
from audit_store.maintenance_store import MaintenanceStore
from audit_store.writer_config import WriterConfig

DB = "audit.sqlite"
NOW = time.time()
PLACEHOLDER_HASH = "0" * 64
EMITTED: list[AuditEvent] = []


@pytest.fixture(autouse=True)
def clear_emitted() -> None:
    """Reset the recorded events between tests so each run reports only its own record."""
    EMITTED.clear()


def _record(event: AuditEvent) -> str:
    """Stand in for the runtime append path: record the event, return its hash."""
    EMITTED.append(event)
    return PLACEHOLDER_HASH


def _config(**overrides: object) -> WriterConfig:
    """The default configuration with the given fields replaced."""
    defaults = WriterConfig()
    values: dict[str, Any] = {
        field_name: getattr(defaults, field_name) for field_name in defaults.__dict__
    }
    values.update(overrides)
    return WriterConfig(**values)


def _request(**arguments: str) -> protocol.MaintenanceRequest:
    """One parsed maintenance request for the query kind."""
    return protocol.parse_maintenance_request(
        {"kind": protocol.KIND_QUERY, "arguments": dict(arguments)}
    )


def _event(
    event_seq: int,
    *,
    occurred_at: float,
    stream_id: str = "s1",
    outcome: str = "ok",
    write_outcome: str = "",
    idempotency_key_hash: str = "",
) -> AuditEvent:
    """A stored row with the widest realistic identification-field shapes."""
    identifier = "0198f3a6-0000-7000-8000-000000000000"
    return AuditEvent(
        event_id=f"{event_seq:08d}",
        event_type="mcp_tool_exec",
        occurred_at=occurred_at,
        service="mcp_server",
        stream_id=stream_id,
        event_seq=event_seq,
        source="agent",
        actor_type="user",
        actor_id_hash="a" * 64,
        session_id=identifier,
        turn_id=identifier,
        workflow_id=identifier,
        task_id=identifier,
        operation_id=identifier,
        request_id=identifier,
        idempotency_key_hash=idempotency_key_hash,
        outcome=outcome,
        write_outcome=write_outcome,
    )


@pytest.fixture
def granted(tmp_path: Path) -> Iterator[tuple[store_mod.AuditStore, MaintenanceStore]]:
    """The runtime store for writing rows and the granted maintenance connection for reading."""
    path = str(tmp_path / DB)
    runtime = store_mod.AuditStore(path)
    maintenance = MaintenanceStore(path)
    try:
        yield runtime, maintenance
    finally:
        maintenance.close()
        runtime.close()


class TestProjection:
    def test_projection_names_are_the_reply_contract_fields(self) -> None:
        # The statement's projection and the reply shape cannot drift apart.
        assert set(mod.ROW_FIELDS) == protocol.QUERY_ROW_FIELDS
        assert len(mod.ROW_FIELDS) == 19
        assert "details_json" not in mod.ROW_FIELDS
        assert "previous_hash" not in mod.ROW_FIELDS
        assert "record_hash" not in mod.ROW_FIELDS

    def test_statement_projection_is_the_literal_projection_order(self) -> None:
        statement = mod.build_statement("outcome")
        columns = statement.split(" FROM ")[0].removeprefix("SELECT ")
        assert columns == ", ".join(mod.ROW_FIELDS)
        assert "FROM audit_events" in statement
        # Only the audit table is a query target.
        assert "audit_retention_anchors" not in statement
        assert "audit_legal_holds" not in statement
        # A caller cannot name a column to read: the projection list is built in the module.
        export_projection = mod.ROW_FIELDS + ("details_json",)
        statement_for_export = mod.build_statement("outcome", export_projection)
        assert statement_for_export.count("details_json") == 1
        # The row limit is a bound parameter, so the statement structure is the same for
        # every run.
        assert "{projection}" in mod._SELECT_ROW
        assert "{column}" in mod._SELECT_WITH_FILTER
        assert mod._SELECT_WITH_FILTER.endswith("AND {column} = ? LIMIT ?")
        assert mod._SELECT_WITHOUT_FILTER.endswith("LIMIT ?")
        assert "1000" not in statement

    def test_filter_columns_are_the_closed_whitelist(self) -> None:
        assert mod.FILTER_COLUMNS == {
            "event_type",
            "service",
            "stream_id",
            "session_id",
            "turn_id",
            "workflow_id",
            "task_id",
            "operation_id",
            "request_id",
            "tool_name",
            "outcome",
            "error_code",
            "actor_id_hash",
            "target_id",
            "idempotency_key_hash",
        }


class TestRefusals:
    def test_filter_column_outside_the_whitelist_is_refused(self) -> None:
        with pytest.raises(mod.QueryError, match="outside the whitelist"):
            mod.build_statement("event_type; DROP TABLE audit_events")

    def test_refusal_happens_before_any_statement_is_built(self) -> None:
        # The refusal is the module's typed error and its text carries no statement text:
        # it names the offending argument, never the template it would have built.
        with pytest.raises(mod.QueryError) as info:
            mod.build_statement("audit_events")
        message = str(info.value)
        assert "audit_events" in message
        for keyword in ("SELECT", "FROM", "WHERE", "LIMIT"):
            assert keyword not in message

    def test_injected_text_as_a_filter_value_stays_a_bound_parameter(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        runtime, maintenance = granted
        runtime.append(_event(1, occurred_at=NOW))
        request = _request(
            period_start=str(NOW - 3600),
            period_end=str(NOW),
            filter_column="outcome",
            filter_value="ok' OR '1'='1",
        )
        result = mod.run_query(
            maintenance.connection, append=_record, config=_config(), request=request
        )
        # A value is never read as SQL: the equality finds nothing, and the table is intact.
        assert result.rows == []
        assert (
            maintenance.connection.execute(
                "SELECT COUNT(*) FROM audit_events"
            ).fetchone()[0]
            == 1
        )

    def test_missing_period_is_refused_by_the_module_and_by_the_protocol(self) -> None:
        # `parse_maintenance_request()` already refuses a missing required argument for the
        # query kind, so the module guard is defense in depth: nothing is read and no record
        # is appended either way.
        with pytest.raises(mod.QueryError, match="missing period argument"):
            mod.resolve_period({}, _config())
        with pytest.raises(protocol.ProtocolError, match="missing required argument"):
            protocol.parse_maintenance_request(
                {"kind": protocol.KIND_QUERY, "arguments": {"period_end": str(NOW)}}
            )

    def test_reversed_period_is_refused(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        # The refusal happens before the connection is touched.
        _, maintenance = granted
        request = _request(period_start=str(NOW), period_end=str(NOW - 3600))
        with pytest.raises(mod.QueryError, match="period is reversed"):
            mod.run_query(
                maintenance.connection,
                append=_record,
                config=_config(),
                request=request,
            )

    def test_period_beyond_the_configured_bound_is_refused(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        _, maintenance = granted
        config = _config(query_max_period_days=90)
        request = _request(
            period_start=str(NOW - 91 * mod.SECONDS_PER_DAY), period_end=str(NOW)
        )
        with pytest.raises(mod.QueryError, match="exceeds the configured bound"):
            mod.run_query(
                maintenance.connection, append=_record, config=config, request=request
            )

    def test_non_numeric_period_is_refused(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        _, maintenance = granted
        request = _request(period_start="now", period_end=str(NOW))
        with pytest.raises(mod.QueryError, match="not a number"):
            mod.run_query(
                maintenance.connection,
                append=_record,
                config=_config(),
                request=request,
            )

    def test_limit_above_the_configured_cap_is_refused(self) -> None:
        with pytest.raises(mod.QueryError, match="exceeds the configured cap"):
            mod.resolve_row_cap({"limit": "1001"}, _config())

    def test_filter_column_without_its_value_is_refused(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        _, maintenance = granted
        request = _request(
            period_start=str(NOW - 3600),
            period_end=str(NOW),
            filter_column="outcome",
        )
        with pytest.raises(mod.QueryError, match="needs its value"):
            mod.run_query(
                maintenance.connection,
                append=_record,
                config=_config(),
                request=request,
            )

    def test_no_record_is_appended_for_a_refused_run(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        _, maintenance = granted
        request = _request(period_start=str(NOW), period_end=str(NOW - 3600))
        with pytest.raises(mod.QueryError):
            mod.run_query(
                maintenance.connection,
                append=_record,
                config=_config(),
                request=request,
            )
        assert EMITTED == []


class TestRun:
    def test_a_run_projects_the_confirmed_fields_and_keeps_value_types(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        runtime, maintenance = granted
        runtime.append(_event(1, occurred_at=NOW))
        request = _request(period_start=str(NOW - 3600), period_end=str(NOW))
        result = mod.run_query(
            maintenance.connection, append=_record, config=_config(), request=request
        )
        assert len(result.rows) == 1
        row = result.rows[0]
        assert set(row) == protocol.QUERY_ROW_FIELDS
        assert row["event_seq"] == 1
        assert row["schema_version"] == 1
        # The two outcome fields are reply fields now, not filter columns only: they are
        # the evidence the Writer outage rule reads.
        assert row["outcome"] == "ok"
        assert row["write_outcome"] == ""
        assert result.truncated is False
        event = EMITTED[0]
        assert event.event_type == "maintenance_op"
        assert event.details_json == {
            "op": "query",
            "rows_returned": "1",
            "truncated": "false",
            "path_hash": "",
        }

    def test_filter_on_the_call_key_hash_returns_the_rows_for_one_call(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        runtime, maintenance = granted
        runtime.append(_event(1, occurred_at=NOW, idempotency_key_hash="b" * 64))
        runtime.append(_event(2, occurred_at=NOW, idempotency_key_hash="c" * 64))
        request = _request(
            period_start=str(NOW - 3600),
            period_end=str(NOW),
            filter_column="idempotency_key_hash",
            filter_value="b" * 64,
        )
        result = mod.run_query(
            maintenance.connection, append=_record, config=_config(), request=request
        )
        # One logical call: only the row whose hash was asked for comes back, and the hash
        # itself is not a reply field.
        assert len(result.rows) == 1
        assert result.rows[0]["event_seq"] == 1
        assert "idempotency_key_hash" not in result.rows[0]
        # The value is bound, never read as statement text.
        statement = mod.build_statement("idempotency_key_hash")
        assert statement.endswith("AND idempotency_key_hash = ? LIMIT ?")
        assert "b" * 64 not in statement

    def test_a_run_that_reaches_the_cap_reports_truncation(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        runtime, maintenance = granted
        for seq in range(1, 6):
            runtime.append(_event(seq, occurred_at=NOW))
        result = mod.run_query(
            maintenance.connection,
            append=_record,
            config=_config(query_row_cap=5),
            request=_request(period_start=str(NOW - 3600), period_end=str(NOW)),
        )
        assert len(result.rows) == 5
        assert result.truncated is True

    def test_the_boundary_period_of_the_configured_bound_is_accepted(self) -> None:
        config = _config(query_max_period_days=90)
        period = mod.resolve_period(
            {
                "period_start": str(NOW - 90 * mod.SECONDS_PER_DAY),
                "period_end": str(NOW),
            },
            config,
        )
        assert period[1] - period[0] == 90 * mod.SECONDS_PER_DAY

    def test_a_requested_limit_below_the_cap_is_used(self) -> None:
        assert mod.resolve_row_cap({"limit": "10"}, _config()) == 10
        assert mod.resolve_row_cap({}, _config()) == _config().query_row_cap

    def test_the_largest_reply_fits_the_configured_frame_limit(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        """AC-4: the full-cap run is the largest reply the maintenance frame can carry."""
        runtime, maintenance = granted
        for seq in range(1, mod.resolve_row_cap({}, _config()) + 1):
            runtime.append(_event(seq, occurred_at=NOW))
        request = _request(period_start=str(NOW - 3600), period_end=str(NOW))
        result = mod.run_query(
            maintenance.connection, append=_record, config=_config(), request=request
        )
        assert len(result.rows) == 1000 and result.truncated is True
        reply = protocol.maintenance_reply(
            protocol.KIND_QUERY, rows=result.rows, truncated=result.truncated
        )
        frame = ipc_protocol.encode_frame(
            reply, max_bytes=_config().maintenance_frame_bytes
        )
        assert len(frame) <= _config().maintenance_frame_bytes
        # The reply cannot carry `details_json`, so it is smaller than the event shape.
        assert all("details_json" not in row for row in result.rows)
