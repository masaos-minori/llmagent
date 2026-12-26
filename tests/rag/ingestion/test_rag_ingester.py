from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from unittest.mock import MagicMock, patch

import orjson
import pytest
from db.helper import SQLiteHelper
from rag.enums import IngestionFailureReason
from rag.ingestion import ingester as ingester_module
from rag.ingestion import pipeline_utils
from rag.ingestion.chunk_grouping import ChunkGeneration
from rag.ingestion.document_manager import DocumentManager, DocumentStore
from rag.ingestion.embedding import ChunkFactory
from rag.ingestion.ingester import (
    IngestionRunSummary,
    IngestUrlResult,
    RagIngester,
    VerificationState,
)
from rag.ingestion.transaction_commit import CommitResult, TransactionManager
from rag.models_data import PreparedChunk
from shared.capacity_metrics import CapacityLevel, RevalidationTracker

# ── Constants & Helpers ───────────────────────────────────────────────────────

_DIM = 384
_FAKE_EMBEDDING = [0.1] * _DIM


def _make_chunk_json(
    url: str = "http://example.com/page",
    title: str = "Test Page",
    lang: str = "en",
    content: str = "Hello world",
    chunking_strategy: str = "heading",
    normalized_content: str | None = None,
    chunk_index: int = 0,
    etag: str | None = None,
    last_modified: str | None = None,
    fetched_at: str = "2024-01-01T00:00:00Z",
    chunk_type: str = "text",
    source_file: str = "",
) -> dict:
    """Build a chunk JSON dict matching what ChunkSplitter produces."""
    return {
        "schema_version": "1",
        "artifact_type": "chunk",
        "created_by": "chunk_splitter",
        "generation_id": "0123456789abcdef",
        "url": url,
        "title": title,
        "lang": lang,
        "content": content,
        "chunking_strategy": chunking_strategy,
        "normalized_content": normalized_content,
        "chunk_index": chunk_index,
        "etag": etag,
        "last_modified": last_modified,
        "fetched_at": fetched_at,
        "chunk_type": chunk_type,
        "source_file": source_file,
        "code_blocks": [],
    }


def _make_ingester(
    tmp_path: Path, embed_url: str = "http://127.0.0.1:9999/embedding"
) -> RagIngester:
    """Create a RagIngester with temp directories and mocked config."""
    chunk_dir = tmp_path / "chunk"
    chunk_dir.mkdir(exist_ok=True)
    registered_dir = tmp_path / "registered"
    registered_dir.mkdir(exist_ok=True)
    cfg = {
        "rag_src_dir": str(tmp_path),
        "embed_url": embed_url,
        "embed_retry": 1,
        "embed_workers": 2,
    }
    return RagIngester(config=cfg)


def _group_key(url: str, fetched_at: str = "2024-01-01T00:00:00Z") -> ChunkGeneration:
    """Build a ChunkGroupingStrategy group key for tests that call _process_url_groups."""
    return ChunkGeneration(
        url=url,
        title="Test Page",
        lang="en",
        fetched_at=fetched_at,
        etag=None,
        last_modified=None,
        source_file="page.json",
        chunking_strategy="heading",
        generation_id="0123456789abcdef",
    )


class _ListHandler(logging.Handler):
    """Capture LogRecords on a logger that propagates=False, without caplog."""

    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


# ── Fixtures ───────────────────────────────────────────────────────────────────


@pytest.fixture
def mock_db():
    """Mock SQLiteHelper for atomicity tests."""
    db = MagicMock(spec=SQLiteHelper)
    cm = MagicMock()
    cm.__enter__.return_value = None
    cm.__exit__.return_value = False
    db.begin_immediate.return_value = cm

    db.execute.called_after_begin_immediate = False

    def side_effect(*args, **kwargs):
        if cm.__enter__.called:
            db.execute.called_after_begin_immediate = True
        return MagicMock()

    db.execute.side_effect = side_effect
    # TransactionManager.commit resolves freshness via ETagManager.fetchall on the
    # replace branch; no stored row means the incoming payload values are used.
    db.fetchall.return_value = []
    yield db


@pytest.fixture
def mock_http_client():
    """Mock HTTP client for embedding service."""
    client = MagicMock()
    client.post.return_value.json.return_value = {"embedding": [0.1] * 768}
    yield client


@pytest.fixture
def mock_doc_mgr(mock_db):
    """Mock DocumentManager."""
    mgr = MagicMock(spec=DocumentManager)
    mgr.handle_existing_document.return_value = (None, False, False, False)
    yield mgr


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestRagIngester:
    @pytest.mark.parametrize(
        "urls",
        [
            (["http://a.com", "http://b.com"]),
            (["http://c.com"]),
        ],
    )
    def test_ingest_url_group_success(
        self, tmp_path, urls, mock_db, mock_http_client, mock_doc_mgr
    ):
        ingester = _make_ingester(tmp_path)
        ingester._client = mock_http_client
        ingester.doc_mgr = mock_doc_mgr
        ingester.db = mock_db

        mock_doc_mgr.handle_existing_document.return_value = (1, False, False, False)
        doc_store = DocumentStore(mock_db, mock_doc_mgr)

        chunk_path = tmp_path / "chunk" / "test.json"
        chunk_path.write_bytes(orjson.dumps(_make_chunk_json()))

        with patch.object(
            ChunkFactory,
            "prepare",
            return_value=(
                [PreparedChunk(1, 0, "c", None, b"", "t", "s")],
                [chunk_path],
                [],
                0,
            ),
        ) as mock_prep:
            with patch.object(
                TransactionManager, "commit", return_value=CommitResult(1, False)
            ) as mock_commit:
                result = ingester.ingest_url_group(
                    mock_doc_mgr, mock_db, doc_store, urls[0], [chunk_path], force=False
                )

                assert isinstance(result, IngestUrlResult)
                assert result.n_success == 1
                assert mock_prep.called
                assert mock_commit.called

    def test_force_reinsert(self, tmp_path, mock_db, mock_doc_mgr):
        ingester = _make_ingester(tmp_path)
        ingester.doc_mgr = mock_doc_mgr
        ingester.db = mock_db

        # Scenario: document exists and should be replaced
        mock_doc_mgr.handle_existing_document.return_value = (1, False, True, False)
        doc_store = DocumentStore(mock_db, mock_doc_mgr)

        chunk_path = tmp_path / "chunk" / "test.json"
        chunk_path.write_bytes(orjson.dumps(_make_chunk_json()))

        with patch.object(
            ChunkFactory,
            "prepare",
            return_value=(
                [PreparedChunk(1, 0, "c", None, b"", "t", "s")],
                [chunk_path],
                [],
                0,
            ),
        ) as mock_prep:
            with patch.object(
                TransactionManager, "commit", return_value=CommitResult(1, False)
            ) as mock_commit:
                result = ingester.ingest_url_group(
                    mock_doc_mgr,
                    mock_db,
                    doc_store,
                    "http://a.com",
                    [chunk_path],
                    force=True,
                )
                assert result.n_success == 1
                assert mock_prep.called
                assert mock_commit.called

    def test_out_of_domain_chunk_type_quarantined_with_sidecar(
        self, tmp_path, mock_db, mock_http_client, mock_doc_mgr
    ) -> None:
        """seq-2 + seq-7: out-of-domain chunk_type is rejected at read time, routed to failed/ with a generic sidecar."""
        ingester = _make_ingester(tmp_path)
        setattr(ingester, "doc_mgr", mock_doc_mgr)
        setattr(ingester, "db", mock_db)
        ingester._client = mock_http_client

        bad_path = tmp_path / "chunk" / "bad.json"
        bad_path.write_bytes(orjson.dumps(_make_chunk_json(chunk_type="chunk")))

        with (
            patch("rag.ingestion.ingester.SQLiteHelper", return_value=mock_db),
            patch.object(DocumentManager, "check_consistency", return_value=None),
            patch.object(TransactionManager, "commit") as mock_commit,
        ):
            ingester.ingest_all(force=False)

        assert not bad_path.exists()
        failed_dir = tmp_path / "failed"
        assert (failed_dir / "bad.json").exists()
        sidecar = failed_dir / "bad.error.json"
        assert sidecar.exists()
        assert orjson.loads(sidecar.read_bytes())["failure_reason"] == "parse_failed"
        # rejected before grouping/commit: no chunks row can be written for the URL
        mock_commit.assert_not_called()


class TestAtomicity:
    def test_forced_reingest_with_embedding_failure(
        self, tmp_path, mock_db, mock_http_client, mock_doc_mgr
    ):
        """Verify previous document preserved when re-ingestion fails during preparation."""
        # Setup: existing document exists
        mock_doc_mgr.handle_existing_document.return_value = (123, False, False, False)

        ingester = _make_ingester(tmp_path)
        ingester._client = mock_http_client
        ingester._embedding_service._client = mock_http_client
        ingester.doc_mgr = mock_doc_mgr
        ingester.db = mock_db
        doc_store = DocumentStore(mock_db, mock_doc_mgr)

        # Setup: valid chunk file so it doesn't exit early
        chunk_path = tmp_path / "chunk" / "valid.json"
        chunk_path.write_bytes(orjson.dumps(_make_chunk_json()))

        # Setup: embedding failure using a caught exception type
        from unittest.mock import MagicMock

        import httpx

        mock_http_client.post.side_effect = httpx.RequestError(
            "Embedding failed", request=MagicMock()
        )

        result = ingester.ingest_url_group(
            mock_doc_mgr,
            mock_db,
            doc_store,
            "http://example.com",
            [chunk_path],
            force=True,
        )

        # Verify: n_success is 0 because it failed during preparation
        assert result.n_success == 0
        # Verify: rollback happened — no transaction started yet since prep failed
        assert not mock_db.begin_immediate.called

    def test_database_failure_during_replacement(
        self, tmp_path, mock_db, mock_http_client, mock_doc_mgr
    ):
        """Verify rollback when database operation fails during commit."""
        # Setup: existing document exists
        mock_doc_mgr.handle_existing_document.return_value = (123, False, True, False)

        ingester = _make_ingester(tmp_path)
        ingester.doc_mgr = mock_doc_mgr
        ingester.db = mock_db
        ingester._client = mock_http_client
        doc_store = DocumentStore(mock_db, mock_doc_mgr)

        # Setup: all chunks prepare successfully
        chunk_path = tmp_path / "chunk" / "valid.json"
        chunk_path.write_bytes(orjson.dumps(_make_chunk_json()))

        prepared_chunks = [PreparedChunk(123, 0, "c", None, b"", "t", "s")]

        with patch.object(
            ChunkFactory,
            "prepare",
            return_value=(prepared_chunks, [chunk_path], [], 0),
        ):
            with patch.object(
                TransactionManager,
                "_insert_chunks_batch",
                side_effect=sqlite3.DatabaseError("Database error"),
            ):
                with pytest.raises(sqlite3.DatabaseError, match="Database error"):
                    ingester.ingest_url_group(
                        mock_doc_mgr,
                        mock_db,
                        doc_store,
                        "http://example.com",
                        [chunk_path],
                        force=True,
                    )

                assert mock_db.begin_immediate.called

    def test_partial_preparation_failure(
        self, tmp_path, mock_db, mock_http_client, mock_doc_mgr
    ):
        """Verify no DB modification when any chunk fails during preparation."""
        # Setup: no existing document
        mock_doc_mgr.handle_existing_document.return_value = (None, False, False, False)

        ingester = _make_ingester(tmp_path)
        ingester.doc_mgr = mock_doc_mgr
        ingester.db = mock_db
        ingester._client = mock_http_client
        doc_store = DocumentStore(mock_db, mock_doc_mgr)

        # Setup: two chunk files, only one prepares successfully
        chunk_path1 = tmp_path / "chunk" / "valid1.json"
        chunk_path1.write_bytes(orjson.dumps(_make_chunk_json()))
        chunk_path2 = tmp_path / "chunk" / "valid2.json"
        chunk_path2.write_bytes(orjson.dumps(_make_chunk_json()))
        chunk_files = [chunk_path1, chunk_path2]

        # Setup: first chunk prepares, second fails
        prepared_chunks = [PreparedChunk(1, 0, "c", None, b"", "t", "s")]
        failed_paths = [(chunk_path2, "embedding_failed")]

        with patch.object(
            ChunkFactory,
            "prepare",
            return_value=(prepared_chunks, [chunk_path1], failed_paths, 1),
        ):
            result = ingester.ingest_url_group(
                mock_doc_mgr,
                mock_db,
                doc_store,
                "http://example.com",
                chunk_files,
                force=False,
            )

            # Verify: n_success is 0 because we didn't reach commit if we treat partial failures as group failure
            assert result.n_success == 0
            assert not mock_db.begin_immediate.called

    def test_successful_replacement(
        self, tmp_path, mock_db, mock_http_client, mock_doc_mgr
    ):
        """Verify all chunks committed atomically on success."""
        # Setup: existing document exists
        mock_doc_mgr.handle_existing_document.return_value = (123, False, True, False)

        ingester = _make_ingester(tmp_path)
        ingester.doc_mgr = mock_doc_mgr
        ingester.db = mock_db
        ingester._client = mock_http_client
        doc_store = DocumentStore(mock_db, mock_doc_mgr)

        # Setup: all chunks succeed
        chunk_path = tmp_path / "chunk" / "valid.json"
        chunk_path.write_bytes(orjson.dumps(_make_chunk_json()))
        prepared_chunks = [PreparedChunk(123, 0, "c", None, b"", "t", "s")]

        with patch.object(
            ChunkFactory,
            "prepare",
            return_value=(prepared_chunks, [chunk_path], [], 0),
        ):
            with patch.object(TransactionManager, "_insert_chunks_batch") as mock_batch:
                result = ingester.ingest_url_group(
                    mock_doc_mgr,
                    mock_db,
                    doc_store,
                    "http://example.com",
                    [chunk_path],
                    force=True,
                )
                assert result.n_success == 1
                assert mock_db.begin_immediate.called
                assert mock_batch.called


class TestBatchContinuation:
    def test_sqlite_error_first_group_continues(self, tmp_path, mock_db, mock_doc_mgr):
        """A sqlite3 error in the first URL group must not abort the batch (AC-2, REQ-002)."""
        ingester = _make_ingester(tmp_path)
        doc_store = DocumentStore(mock_db, mock_doc_mgr)

        # First group raises sqlite3.OperationalError; later groups succeed.
        state = {"calls": 0}

        def fake_ingest_url_group(
            doc_mgr, db, doc_store, url, chunk_files, force, capacity=None
        ):
            state["calls"] += 1
            if state["calls"] == 1:
                raise sqlite3.OperationalError("database is locked")
            return IngestUrlResult(url=url, n_success=1, n_failed=0, skipped=False)

        # Instance attribute shadows the class method; _process_url_groups calls
        # self.ingest_url_group(...) unbound, so no implicit self is passed.
        ingester.ingest_url_group = fake_ingest_url_group

        url_groups = {
            _group_key("http://a.com"): [],
            _group_key("http://b.com"): [],
        }

        captured = _ListHandler()
        ingester_module.logger.addHandler(captured)
        try:
            results = ingester._process_url_groups(
                mock_doc_mgr, mock_db, doc_store, url_groups, force=False
            )
        finally:
            ingester_module.logger.removeHandler(captured)

        assert len(results) == 2
        assert results[0].url == "http://a.com"
        assert results[0].failure_reason == IngestionFailureReason.UNEXPECTED_FAILURE
        assert results[0].n_success == 0
        assert results[1].url == "http://b.com"
        assert results[1].n_success == 1

        error_records = [r for r in captured.records if r.levelno == logging.ERROR]
        assert error_records
        assert error_records[0].exc_info


class TestGroupProcessingOrder:
    """REQ-004: same-URL groups are processed oldest-generation-first."""

    def test_same_url_groups_ordered_by_fetched_at(
        self, tmp_path, mock_db, mock_doc_mgr
    ):
        """Two generations of one URL are visited oldest-first regardless of dict order."""
        ingester = _make_ingester(tmp_path)
        doc_store = DocumentStore(mock_db, mock_doc_mgr)

        visited: list[str] = []

        def fake_ingest_url_group(
            doc_mgr, db, doc_store, url, chunk_files, force, capacity=None
        ):
            visited.append(url)
            return IngestUrlResult(url=url, n_success=1, n_failed=0, skipped=False)

        ingester.ingest_url_group = fake_ingest_url_group

        url_groups = {
            _group_key("http://a.com", fetched_at="2025-06-01T00:00:00Z"): [],
            _group_key("http://b.com"): [],
            _group_key("http://a.com", fetched_at="2024-01-01T00:00:00Z"): [],
        }

        ingester._process_url_groups(
            mock_doc_mgr, mock_db, doc_store, url_groups, force=False
        )

        assert visited == ["http://a.com", "http://a.com", "http://b.com"]


def test_sqlite_error_hierarchy_boundary():
    """Guard the error-hierarchy claim inside the widened except tuple (Plan Tests)."""
    assert issubclass(sqlite3.OperationalError, sqlite3.Error)
    assert not issubclass(sqlite3.Error, (OSError, RuntimeError, ValueError))


class TestCapacityAdmissionAtTheRagWritePath:
    """REQ-005, AC-4: the RAG write entry points refuse at critical; reads stay available."""

    def _critical(self) -> RevalidationTracker:
        tracker = RevalidationTracker()
        tracker.record(
            ingester_module.RAG_STORE_KEY, CapacityLevel.CRITICAL, integrity_ok=True
        )
        return tracker

    def _prepare_and_commit(self, chunk_path: Path):
        """Patch the two collaborators a successful group needs, as the other cases here do."""
        return (
            patch.object(
                ChunkFactory,
                "prepare",
                return_value=(
                    [PreparedChunk(1, 0, "c", None, b"", "t", "s")],
                    [chunk_path],
                    [],
                    0,
                ),
            ),
            patch.object(
                TransactionManager, "commit", return_value=CommitResult(1, False)
            ),
        )

    def test_url_group_write_is_refused_at_critical(
        self, tmp_path, mock_db, mock_doc_mgr
    ) -> None:
        """The refusal is the per-URL failure result this entry point already returns."""
        ingester = _make_ingester(tmp_path)
        doc_store = DocumentStore(mock_db, mock_doc_mgr)
        chunk_path = tmp_path / "chunk" / "test.json"
        chunk_path.write_bytes(orjson.dumps(_make_chunk_json()))

        prepare_patch, commit_patch = self._prepare_and_commit(chunk_path)
        with prepare_patch as mock_prepare, commit_patch as mock_commit:
            result = ingester.ingest_url_group(
                mock_doc_mgr,
                mock_db,
                doc_store,
                "http://a.com",
                [chunk_path],
                force=False,
                capacity=self._critical(),
            )

        assert result.n_success == 0
        assert result.n_failed == 1
        assert result.failure_reason == IngestionFailureReason.STORAGE_FAILED
        # No statement runs, so the URL cannot be counted as ingested. The group is not routed
        # either, so it can be ingested after revalidation.
        mock_prepare.assert_not_called()
        mock_commit.assert_not_called()
        assert chunk_path.exists()
        assert not list((tmp_path / "registered").iterdir())

    def test_whole_batch_is_refused_before_any_connection(self, tmp_path) -> None:
        """`ingest_all` reports the refusal as the outcome it already has for a run that did nothing."""
        ingester = _make_ingester(tmp_path)
        chunk_path = tmp_path / "chunk" / "test.json"
        chunk_path.write_bytes(orjson.dumps(_make_chunk_json()))
        captured = _ListHandler()
        ingester_module.logger.addHandler(captured)
        try:
            with patch.object(ingester_module, "SQLiteHelper") as mock_helper:
                report = ingester.ingest_all(force=True, capacity=self._critical())
        finally:
            ingester_module.logger.removeHandler(captured)

        # Step 3a finding: the refusal returns the run summary for a run that did nothing.
        assert isinstance(report, IngestionRunSummary)
        assert report.groups_processed == 0
        assert report.routing_failures == 0
        assert report.verification_state is VerificationState.UNAVAILABLE
        # The write-mode connection is never opened, so no statement can run.
        assert not mock_helper.called
        assert any("critical" in record.getMessage() for record in captured.records)
        # force=True is the re-insert path this entry point provides: the refusal runs before any
        # delete, so the artifacts stay for a later run.
        assert chunk_path.exists()

    def test_a_warning_level_does_not_refuse_the_write(
        self, tmp_path, mock_db, mock_doc_mgr
    ) -> None:
        tracker = RevalidationTracker()
        tracker.record(
            ingester_module.RAG_STORE_KEY, CapacityLevel.WARNING, integrity_ok=True
        )
        ingester = _make_ingester(tmp_path)
        doc_store = DocumentStore(mock_db, mock_doc_mgr)
        chunk_path = tmp_path / "chunk" / "test.json"
        chunk_path.write_bytes(orjson.dumps(_make_chunk_json()))

        prepare_patch, commit_patch = self._prepare_and_commit(chunk_path)
        with prepare_patch as mock_prepare, commit_patch as mock_commit:
            result = ingester.ingest_url_group(
                mock_doc_mgr,
                mock_db,
                doc_store,
                "http://a.com",
                [chunk_path],
                force=False,
                capacity=tracker,
            )

        assert result.n_success == 1
        assert mock_prepare.called
        assert mock_commit.called

    def test_no_tracker_refuses_nothing(self, tmp_path, mock_db, mock_doc_mgr) -> None:
        """A process that does not pass the tracker keeps the previous behavior."""
        ingester = _make_ingester(tmp_path)
        doc_store = DocumentStore(mock_db, mock_doc_mgr)
        chunk_path = tmp_path / "chunk" / "test.json"
        chunk_path.write_bytes(orjson.dumps(_make_chunk_json()))

        _prepare_patch, commit_patch = self._prepare_and_commit(chunk_path)
        with _prepare_patch, commit_patch as mock_commit:
            result = ingester.ingest_url_group(
                mock_doc_mgr,
                mock_db,
                doc_store,
                "http://a.com",
                [chunk_path],
                force=False,
            )

        assert result.n_success == 1
        assert mock_commit.called

    def test_a_read_is_not_refused_at_critical(self, tmp_path) -> None:
        """AC-4: the guard is reached only from the two write entry points, so a read still runs."""
        _make_ingester(tmp_path)  # builds the chunk/ directory the read path uses
        chunk_path = tmp_path / "chunk" / "test.json"
        chunk_path.write_bytes(orjson.dumps(_make_chunk_json()))
        # The tracker reports critical, but the read path takes no tracker at all, so a read
        # cannot be refused: the guard is reached only from the two write entry points.
        document = pipeline_utils.read_chunk_json(chunk_path)
        assert document.url == "http://example.com/page"
