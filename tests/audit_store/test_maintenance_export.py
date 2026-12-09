"""
tests/audit_store/test_maintenance_export.py
Unit tests for audit_store/maintenance_export.py (implementation procedure 12).

Covers: the closed format set, the root and file modes, the CSV formula escaping rule with the
pinned marker, the export-root refusal for a name outside the root, the three output shapes
with `details_json` included, the file name as the run id the Writer assigns, and the audited
record appended after the file is written (REQ-004, REQ-008; AC-4, AC-6).

The module hands the event to the caller's append callable, as `retention.py` does, so the
recorder here stores what it receives and whether the file already existed at the time of the
call. Rows are written through the runtime append path; the export runs on the granted
maintenance connection.
"""

from __future__ import annotations

import hashlib
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from audit_store import maintenance_export as mod
from audit_store import maintenance_protocol as protocol
from audit_store import maintenance_query as query_mod
from audit_store import store as store_mod
from audit_store.events import AuditEvent
from audit_store.maintenance_store import MaintenanceStore
from audit_store.writer_config import WriterConfig
from shared.json_utils import dumps

DB = "audit.sqlite"
NOW = time.time()
PLACEHOLDER_HASH = "0" * 64
RUN_ID = "00000000-0000-0000-0000-000000000001"
EMITTED: list[AuditEvent] = []
FILE_AT_APPEND: list[bool] = []

Granted = tuple[store_mod.AuditStore, MaintenanceStore, Path]


@pytest.fixture(autouse=True)
def clear_emitted() -> None:
    """Reset the recorded events and the append-time observations between tests."""
    EMITTED.clear()
    FILE_AT_APPEND.clear()


def _recorder(root: Path) -> Callable[[AuditEvent], str]:
    """Stand in for the runtime append path and observe the filesystem at call time."""

    def record(event: AuditEvent) -> str:
        EMITTED.append(event)
        FILE_AT_APPEND.append(
            any(file.name.startswith(RUN_ID) for file in root.iterdir())
        )
        return PLACEHOLDER_HASH

    return record


def _config(export_root: str) -> WriterConfig:
    """The default configuration with the export root replaced by the test directory."""
    defaults = WriterConfig()
    values = {
        field_name: getattr(defaults, field_name) for field_name in defaults.__dict__
    }
    values["export_dir"] = export_root
    return WriterConfig(**values)


def _request(**arguments: str) -> protocol.MaintenanceRequest:
    """One parsed maintenance request for the export kind."""
    return protocol.parse_maintenance_request(
        {"kind": protocol.KIND_EXPORT, "arguments": dict(arguments)}
    )


def _event(event_seq: int, *, details: dict[str, str]) -> AuditEvent:
    """A stored row with a formula-leading identification value for the escaping case."""
    return AuditEvent(
        event_id=f"{event_seq:08d}",
        event_type="maintenance_op",
        occurred_at=NOW,
        service="agent",
        stream_id="=EVIL",
        event_seq=event_seq,
        source="test",
        actor_type="service",
        actor_id_hash=PLACEHOLDER_HASH,
        outcome="ok",
        details_json=details,
    )


@pytest.fixture
def granted(tmp_path: Path) -> Iterator[Granted]:
    """The runtime store, the granted maintenance connection, and the export root."""
    path = str(tmp_path / DB)
    runtime = store_mod.AuditStore(path)
    maintenance = MaintenanceStore(path)
    root = tmp_path / "exports"
    try:
        yield runtime, maintenance, root
    finally:
        maintenance.close()
        runtime.close()


def _run(
    granted: Granted, fmt: str, recorder: Callable[[AuditEvent], str] | None = None
) -> mod.ExportResult:
    """One export run with the default bounded period and the run id the caller assigns."""
    runtime, maintenance, root = granted
    runtime.append(_event(1, details={"op": "query", "path_hash": PLACEHOLDER_HASH}))
    return mod.run_export(
        maintenance.connection,
        append=recorder or _recorder(root),
        config=_config(str(root)),
        request=_request(format=fmt, period_start=str(NOW - 3600), period_end=str(NOW)),
        run_id=RUN_ID,
    )


class TestPermissions:
    def test_the_root_is_created_owner_only(self, granted: Granted) -> None:
        _, _, root = granted
        _run(granted, "json")
        assert root.is_dir()
        assert root.stat().st_mode & 0o777 == mod.DIRECTORY_MODE == 0o700

    def test_the_file_is_created_with_the_file_mode(self, granted: Granted) -> None:
        result = _run(granted, "jsonl")
        assert Path(result.path).stat().st_mode & 0o777 == mod.FILE_MODE == 0o600

    def test_the_modes_are_the_pinned_values(self) -> None:
        assert mod.DIRECTORY_MODE == 0o700
        assert mod.FILE_MODE == 0o600


class TestFormats:
    def test_the_formats_are_the_closed_set(self) -> None:
        assert mod.EXPORT_FORMATS == {"json", "jsonl", "csv"}

    def test_the_export_projection_is_the_reply_fields_plus_details_json(self) -> None:
        # The export carries what the query reply excludes (owner decision of 2026-12-08).
        assert mod.EXPORT_FIELDS == (*query_mod.ROW_FIELDS, "details_json")
        assert set(mod.EXPORT_FIELDS) == set(protocol.QUERY_ROW_FIELDS) | {
            "details_json"
        }

    @pytest.mark.parametrize("fmt", sorted(mod.EXPORT_FORMATS))
    def test_each_format_writes_the_stored_values_as_they_are(
        self, granted: Granted, fmt: str
    ) -> None:
        result = _run(granted, fmt)
        text = Path(result.path).read_text(encoding="utf-8")
        assert len(result.rows) == 1
        assert set(result.rows[0]) == set(mod.EXPORT_FIELDS)
        assert result.rows[0]["stream_id"] == "=EVIL"
        assert PLACEHOLDER_HASH in text
        # No absolute path can appear in the output: the stored values are already hashed.
        assert str(result.path) not in text

    def test_json_writes_one_document_of_row_objects(self, granted: Granted) -> None:
        result = _run(granted, "json")
        text = Path(result.path).read_text(encoding="utf-8")
        assert text == dumps(result.rows)
        assert "\n" not in text

    def test_jsonl_writes_one_object_per_line(self, granted: Granted) -> None:
        result = _run(granted, "jsonl")
        lines = Path(result.path).read_text(encoding="utf-8").splitlines()
        assert len(lines) == 1
        assert lines[0] == dumps(result.rows[0])

    def test_csv_writes_a_header_row_of_the_same_fields(self, granted: Granted) -> None:
        result = _run(granted, "csv")
        lines = Path(result.path).read_text(encoding="utf-8").splitlines()
        assert lines[0] == ",".join(mod.EXPORT_FIELDS)
        assert len(lines) == 2


class TestEscaping:
    @pytest.mark.parametrize(
        "prefix",
        sorted(mod.FORMULA_LEADING_CHARS),
        ids=sorted(mod.FORMULA_LEADING_CHARS),
    )
    def test_a_formula_leading_cell_gets_the_marker(self, prefix: str) -> None:
        cell = f"{prefix}SUM(1,2)"
        assert mod.escape_csv_cell(cell) == mod.ESCAPE_MARKER + cell

    def test_the_marker_is_a_single_leading_apostrophe(self) -> None:
        assert mod.ESCAPE_MARKER == "'"

    def test_a_formula_character_that_is_not_leading_is_not_escaped(self) -> None:
        assert mod.escape_csv_cell("SUM(=1,2)") == "SUM(=1,2)"

    def test_the_rule_is_applied_to_every_written_cell(self, granted: Granted) -> None:
        result = _run(granted, "csv")
        row = Path(result.path).read_text(encoding="utf-8").splitlines()[1]
        assert f"{mod.ESCAPE_MARKER}=EVIL" in row


class TestRefusals:
    def test_a_name_outside_the_root_is_refused(self, granted: Granted) -> None:
        _, _, root = granted
        with pytest.raises(mod.ExportError, match="outside the configured root"):
            mod.resolve_export_path(str(root), "../escape", "json")

    def test_an_empty_run_id_cannot_name_a_file(self, granted: Granted) -> None:
        _, _, root = granted
        with pytest.raises(mod.ExportError, match="cannot name a file"):
            mod.resolve_export_path(str(root), "", "json")

    def test_a_format_outside_the_closed_set_is_refused_before_a_file_is_created(
        self, granted: Granted
    ) -> None:
        _, maintenance, root = granted
        request = _request(
            format="xlsx", period_start=str(NOW - 3600), period_end=str(NOW)
        )
        with pytest.raises(mod.ExportError, match="outside the closed set"):
            mod.run_export(
                maintenance.connection,
                append=_recorder(root),
                config=_config(str(root)),
                request=request,
                run_id=RUN_ID,
            )
        assert not root.exists()
        assert EMITTED == []

    def test_a_refused_run_writes_no_file_and_appends_no_record(
        self, granted: Granted
    ) -> None:
        _, maintenance, root = granted
        request = _request(
            format="json", period_start=str(NOW), period_end=str(NOW - 3600)
        )
        with pytest.raises(query_mod.QueryError):
            mod.run_export(
                maintenance.connection,
                append=_recorder(root),
                config=_config(str(root)),
                request=request,
                run_id=RUN_ID,
            )
        assert not root.exists()
        assert EMITTED == []


class TestRecord:
    def test_the_record_names_the_written_file_as_a_hash(
        self, granted: Granted
    ) -> None:
        result = _run(granted, "json")
        event = EMITTED[0]
        assert event.event_type == "maintenance_op"
        assert event.details_json == {
            "op": "export",
            "format": "json",
            "rows_returned": "1",
            "truncated": "false",
            "path_hash": hashlib.sha256(result.path.encode("utf-8")).hexdigest(),
            "backup_id": RUN_ID,
        }

    def test_the_reply_manifest_is_the_record_it_appends(
        self, granted: Granted
    ) -> None:
        # The reply shape for export is the manifest object, not `rows`: `rows` in the reply
        # contract is limited to the query projection, which excludes `details_json`
        # (owner decision of 2026-12-08). The same dict is the record's `details_json`.
        result = _run(granted, "json")
        assert result.manifest == EMITTED[0].details_json
        assert result.manifest["backup_id"] == RUN_ID
        assert (
            result.manifest["path_hash"]
            == hashlib.sha256(result.path.encode("utf-8")).hexdigest()
        )

    def test_the_record_is_appended_after_the_file_is_written(
        self, granted: Granted
    ) -> None:
        _, _, root = granted
        result = _run(granted, "csv")
        # The recorder observed the file already present when the record was appended.
        assert FILE_AT_APPEND == [True]
        assert root.is_dir()
        assert Path(result.path).is_file()

    def test_the_file_name_is_the_run_id_the_writer_assigns(
        self, granted: Granted
    ) -> None:
        result = _run(granted, "jsonl")
        assert result.run_id == RUN_ID
        assert Path(result.path).name == f"{RUN_ID}.jsonl"

    def test_the_run_id_cannot_move_the_write_outside_the_root(
        self, granted: Granted
    ) -> None:
        # The caller assigns the id, so a run id carrying a traversal segment is refused.
        _, maintenance, root = granted
        runtime = granted[0]
        runtime.append(_event(1, details={"op": "query"}))
        with pytest.raises(mod.ExportError, match="outside the configured root"):
            mod.run_export(
                maintenance.connection,
                append=_recorder(root),
                config=_config(str(root)),
                request=_request(
                    format="json", period_start=str(NOW - 3600), period_end=str(NOW)
                ),
                run_id="../escape",
            )
        assert not root.exists()
        assert EMITTED == []
