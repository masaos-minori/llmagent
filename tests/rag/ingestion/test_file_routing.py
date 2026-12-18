"""tests/rag/ingestion/test_file_routing.py

Pins for rag.ingestion.file_routing (Plan ragrem010, REQ-006): the .error.json
sidecar carries the canonical envelope keys sourced from the pipeline_utils
constants, and the payload-derived keys follow the documented presence rules.
Plan ingestrev009 adds the route-level sidecar observability: a failed sidecar
write is reported in the routing result and the journal without stopping the
move, and a successful write leaves the field unset.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import orjson
import pytest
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

        router.route([], [(path, "validation_failed")])

        sidecar = tmp_path / "failed" / f"{path.stem}.error.json"
        payload = orjson.loads(sidecar.read_bytes())
        assert payload["artifact_type"] == ARTIFACT_TYPE_CHUNK
        assert payload["failure_reason"] == "validation_failed"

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

        results = router.route([], [(path, "validation_failed")])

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

        results = router.route([], [(path, "validation_failed")])

        assert results[0].status is RoutingStatus.MOVED
        assert results[0].sidecar_error is None
        journal = [
            orjson.loads(line)
            for line in (tmp_path / "journal.jsonl").read_bytes().splitlines()
        ]
        assert "sidecar_error" not in journal[-1]
