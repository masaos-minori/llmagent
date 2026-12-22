"""tests/rag/ingestion/test_file_routing.py

Pins for rag.ingestion.file_routing (Plan ragrem010, REQ-006): the .error.json
sidecar carries the canonical envelope keys sourced from the pipeline_utils
constants, and the payload-derived keys follow the documented presence rules.
Plan ingestrev009 adds the route-level sidecar observability: a failed sidecar
write is reported in the routing result and the journal without stopping the
move, and a successful write leaves the field unset.
Plan ingestrev010 adds the per-run journal read cache: one journal read per
run with appended entries honored, begin_run forcing a re-read, one damage
WARNING per load, and a failed append not marking the source as moved.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import orjson
import pytest
import rag.ingestion.file_routing as file_routing_module
from rag.ingestion.file_routing import FileRouter, RoutingStatus
from rag.ingestion.pipeline_utils import (
    ARTIFACT_TYPE_CHUNK,
    ENVELOPE_SCHEMA_VERSION,
)

_CHUNK_PAYLOAD: dict[str, Any] = {
    "schema_version": "1",
    "artifact_type": "chunk",
    "created_by": "chunk_splitter",
    "generation_id": "0123456789abcdef",
    "url": "https://example.com/page",
    "content": "chunked text",
    "title": "Chunk Title",
    "lang": "en",
    "code_blocks": [],
    "etag": "xyz789",
    "last_modified": "2024-01-01T00:00:00Z",
    "normalized_content": "normalized text",
    "chunk_index": 0,
    "source_file": "",
    "chunk_type": "text",
    "chunking_strategy": "text",
    "fetched_at": "2024-01-01T00:00:00Z",
}


def _write_chunk_payload(tmp_path: Path, **overrides: Any) -> Path:
    """Write a chunk payload into the chunk dir and return its path."""
    data = dict(_CHUNK_PAYLOAD)
    data.update(overrides)
    chunk_dir = tmp_path / "chunk"
    chunk_dir.mkdir(parents=True, exist_ok=True)
    path = chunk_dir / "doc-0123456789abcdef-0000.json"
    path.write_bytes(orjson.dumps(data))
    return path


class TestBuildErrorMetadata:
    def _metadata(self, tmp_path: Path, **overrides: Any) -> dict:
        router = FileRouter(tmp_path / "registered", tmp_path / "chunk")
        path = _write_chunk_payload(tmp_path, **overrides)
        return router.build_error_metadata(path, "parse_failed")

    def test_parsed_branch_carries_the_canonical_envelope(self, tmp_path: Path) -> None:
        metadata = self._metadata(tmp_path)
        assert metadata["schema_version"] == ENVELOPE_SCHEMA_VERSION
        assert metadata["artifact_type"] == ARTIFACT_TYPE_CHUNK
        assert metadata["created_by"] == "rag_ingester"
        assert metadata["failure_reason"] == "parse_failed"
        assert metadata["url"] == _CHUNK_PAYLOAD["url"]

    def test_chunk_index_is_an_int(self, tmp_path: Path) -> None:
        metadata = self._metadata(tmp_path)
        index = metadata["chunk_index"]
        assert isinstance(index, int)
        assert not isinstance(index, bool)

    def test_optional_keys_absent_when_empty(self, tmp_path: Path) -> None:
        metadata = self._metadata(tmp_path, source_file="")
        assert "source_file" not in metadata

    def test_unreadable_payload_branch_keys(self, tmp_path: Path) -> None:
        metadata = self._metadata(tmp_path, chunk_type="bogus")
        assert set(metadata) == {
            "schema_version",
            "artifact_type",
            "created_by",
            "failure_reason",
            "detail",
            "timestamp",
            "error",
        }
        assert metadata["schema_version"] == ENVELOPE_SCHEMA_VERSION
        assert metadata["artifact_type"] == ARTIFACT_TYPE_CHUNK

    def test_unreadable_payload_branch_has_no_payload_keys(
        self, tmp_path: Path
    ) -> None:
        metadata = self._metadata(tmp_path, chunk_type="bogus")
        for key in ("url", "chunk_index", "source_file"):
            assert key not in metadata


class TestRouteSidecar:
    def test_sidecar_written_next_to_failed_file(self, tmp_path: Path) -> None:
        router = FileRouter(tmp_path / "registered", tmp_path / "chunk")
        path = _write_chunk_payload(tmp_path, chunk_type="bogus")

        router.route([], [(path, "validation_failed", None)])

        sidecar = tmp_path / "failed" / f"{path.stem}.error.json"
        payload = orjson.loads(sidecar.read_bytes())
        assert payload["artifact_type"] == ARTIFACT_TYPE_CHUNK
        assert payload["failure_reason"] == "validation_failed"

    def test_failed_entry_detail_lands_in_the_sidecar(self, tmp_path: Path) -> None:
        """AC-2: the exception text carried by a failed entry lands in the sidecar's detail value."""
        router = FileRouter(tmp_path / "registered", tmp_path / "chunk")
        path = _write_chunk_payload(tmp_path, chunk_type="bogus")

        router.route([], [(path, "embedding_failed", "connect timeout")])

        sidecar = tmp_path / "failed" / f"{path.stem}.error.json"
        payload = orjson.loads(sidecar.read_bytes())
        assert payload["detail"] == "connect timeout"

    def test_sidecar_write_failure_is_reported_and_file_still_moves(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        router = FileRouter(tmp_path / "registered", tmp_path / "chunk")
        path = _write_chunk_payload(tmp_path, chunk_type="bogus")

        real_write_bytes = Path.write_bytes

        def failing_sidecar_write(self: Path, data: bytes) -> int:
            if self.name.endswith(".error.json"):
                raise OSError("disk full")
            return real_write_bytes(self, data)

        monkeypatch.setattr(Path, "write_bytes", failing_sidecar_write)

        results = router.route([], [(path, "validation_failed", None)])

        assert results[0].status is RoutingStatus.MOVED
        assert results[0].sidecar_error
        assert (tmp_path / "failed" / path.name).exists()
        assert not (tmp_path / "failed" / f"{path.stem}.error.json").exists()
        journal = [
            orjson.loads(line)
            for line in (tmp_path / "journal.jsonl").read_bytes().splitlines()
        ]
        assert journal[-1]["sidecar_error"]

    def test_sidecar_success_leaves_error_field_unset(self, tmp_path: Path) -> None:
        router = FileRouter(tmp_path / "registered", tmp_path / "chunk")
        path = _write_chunk_payload(tmp_path, chunk_type="bogus")

        results = router.route([], [(path, "validation_failed", None)])

        assert results[0].status is RoutingStatus.MOVED
        assert results[0].sidecar_error is None
        journal = [
            orjson.loads(line)
            for line in (tmp_path / "journal.jsonl").read_bytes().splitlines()
        ]
        assert "sidecar_error" not in journal[-1]


class _ListHandler(logging.Handler):
    """Capture LogRecords on a logger that propagates=False, without caplog."""

    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


class TestJournalReadCache:
    def _count_journal_reads(self, monkeypatch: pytest.MonkeyPatch) -> list[str]:
        """Count reads of the journal file only, through a Path.read_bytes wrapper."""
        reads: list[str] = []
        real_read_bytes = Path.read_bytes

        def counting_read_bytes(self: Path) -> bytes:
            if self.name == "journal.jsonl":
                reads.append(str(self))
            return real_read_bytes(self)

        monkeypatch.setattr(Path, "read_bytes", counting_read_bytes)
        return reads

    def _capture_warnings(self) -> _ListHandler:
        """Attach a capturing handler to the file_routing module logger."""
        handler = _ListHandler()
        file_routing_module.logger.addHandler(handler)
        return handler

    def test_journal_is_read_once_per_run_and_appended_entry_is_honored(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        reads = self._count_journal_reads(monkeypatch)
        router = FileRouter(tmp_path / "registered", tmp_path / "chunk")
        path = _write_chunk_payload(tmp_path)

        first = router.route([path], [])
        read_count = len(reads)
        second = router.route([path], [])
        read_count_after_second = len(reads)

        assert first[0].status is RoutingStatus.MOVED
        assert second[0].status is RoutingStatus.MOVED
        # REQ-005: one journal read for the whole run, both calls included.
        assert read_count == 1
        assert read_count_after_second == 1
        assert (tmp_path / "registered" / path.name).exists()
        # The skip honored the appended entry: no second journal line was written.
        journal_lines = (tmp_path / "journal.jsonl").read_bytes().splitlines()
        assert len(journal_lines) == 1

    def test_begin_run_rereads_an_edited_journal(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        reads = self._count_journal_reads(monkeypatch)
        router = FileRouter(tmp_path / "registered", tmp_path / "chunk")
        path = _write_chunk_payload(tmp_path)
        chunk_dir = tmp_path / "chunk"
        other = chunk_dir / "doc-fedcba9876543210-0000.json"
        other.write_bytes(orjson.dumps(_CHUNK_PAYLOAD))

        first = router.route([path], [])
        assert first[0].status is RoutingStatus.MOVED
        # An operator edits the journal between runs: another moved source.
        journal_path = tmp_path / "journal.jsonl"
        with journal_path.open("ab") as handle:
            handle.write(
                orjson.dumps({"source": str(other), "status": "moved"}) + b"\n"
            )

        router.begin_run()
        second = router.route([other], [])
        read_count_after_reset = len(reads)

        assert second[0].status is RoutingStatus.MOVED
        assert other.exists()  # honored as already moved: not re-attempted
        assert not (tmp_path / "registered" / other.name).exists()
        assert read_count_after_reset == 2  # the edited file was read again

    def test_damaged_journal_line_warns_once_and_routing_continues(
        self, tmp_path: Path
    ) -> None:
        router = FileRouter(tmp_path / "registered", tmp_path / "chunk")
        path = _write_chunk_payload(tmp_path)
        journal_path = tmp_path / "journal.jsonl"
        journal_path.write_bytes(
            b'{"run_id": "r1", "sour\n'
            b'{"truncated\n'
            + orjson.dumps({"source": str(path), "status": "moved"})
            + b"\n"
        )

        handler = self._capture_warnings()
        try:
            results = router.route([path], [])
        finally:
            file_routing_module.logger.removeHandler(handler)

        assert results[0].status is RoutingStatus.MOVED
        assert path.exists()  # honored as already moved: not re-attempted
        warnings = [r.getMessage() for r in handler.records if r.levelname == "WARNING"]
        # REQ-003: exactly one WARNING for the load, naming the path and the count.
        assert len(warnings) == 1
        assert "journal.jsonl" in warnings[0]
        assert "2" in warnings[0]

    def test_failed_journal_append_does_not_mark_the_source_moved(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        router = FileRouter(tmp_path / "registered", tmp_path / "chunk")
        path = _write_chunk_payload(tmp_path)

        real_open = Path.open

        def failing_open(self: Path, *args: Any, **kwargs: Any) -> Any:
            if self.name == "journal.jsonl":
                raise OSError("disk full")
            return real_open(self, *args, **kwargs)

        monkeypatch.setattr(Path, "open", failing_open)
        handler = self._capture_warnings()
        try:
            first = router.route([path], [])
            second = router.route([path], [])
        finally:
            file_routing_module.logger.removeHandler(handler)

        assert first[0].status is RoutingStatus.MOVED  # the move itself succeeded
        assert (tmp_path / "registered" / path.name).exists()
        assert not (tmp_path / "journal.jsonl").exists()  # nothing was recorded
        warnings = [r.getMessage() for r in handler.records if r.levelname == "WARNING"]
        assert any("Failed to append routing journal entry" in w for w in warnings)
        # REQ-005: the unrecorded source must not be skipped on the next call.
        assert second[0].status is RoutingStatus.SKIPPED_CONFLICT
