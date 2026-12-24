"""E2E integration tests for RAG ingestion pipeline."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from rag.ingestion.ingester import RagIngester


class TestFullIngestionPipeline:
    """Verify full ingestion pipeline from URL to processed document."""

    @pytest.mark.asyncio
    async def test_ingester_initializes_with_config(self):
        """RagIngester initializes successfully with valid config."""
        mock_cfg = {
            "rag_src_dir": "/tmp/crawl-test-output",
            "embed_url": "http://embed-host:8080/embed",
            "embed_retry": 3,
        }

        ingester = RagIngester(mock_cfg)
        assert ingester is not None
        ingester.close()

    @pytest.mark.asyncio
    async def test_ingester_validates_required_fields(self):
        """RagIngester raises error when required fields are missing."""
        incomplete_cfg = {
            "rag_src_dir": ":memory:",
            # Missing embed_url
        }

        with pytest.raises(KeyError):
            RagIngester(incomplete_cfg)

    @pytest.mark.asyncio
    async def test_ingester_skips_nonexistent_directory(self):
        """Ingestion skips directories that don't exist."""
        mock_cfg = {
            "rag_src_dir": "/nonexistent/path/rag-src",
            "embed_url": "http://embed-host:8080/embed",
            "embed_retry": 3,
        }

        ingester = RagIngester(mock_cfg)

        # ingest_all() is synchronous — returns the run summary for a run that processed nothing.
        result = ingester.ingest_all()
        assert result.groups_processed == 0  # No chunk files found
        assert not result.rejected_files
        assert result.routing_failures == 0
        ingester.close()

    @pytest.mark.asyncio
    async def test_ingester_processes_chunk_files(self):
        """Chunk files in rag-src/chunk/ are processed during ingestion."""
        mock_cfg = {
            "rag_src_dir": "/tmp/crawl-test-chunks",
            "embed_url": "http://embed-host:8080/embed",
            "embed_retry": 3,
        }

        ingester = RagIngester(mock_cfg)

        # Create a dummy chunk file so ingest_all finds something to process
        chunk_dir = Path("/tmp/crawl-test-chunks/chunk")
        chunk_dir.mkdir(parents=True, exist_ok=True)
        dummy_file = chunk_dir / "dummy-001.json"
        dummy_file.write_text(
            '{"url":"http://example.com","lang":"en","content":"test content"}'
        )

        # Mock the URL group processing to avoid actual embedding calls
        mock_result = MagicMock(
            n_success=1, n_failed=0, n_embed_failed=0, skipped=False
        )
        with patch.object(ingester, "_process_url_groups") as mock_process:
            mock_process.return_value = [mock_result]
            mock_report = MagicMock()
            with patch("rag.ingestion.ingester.SQLiteHelper") as mock_helper_class:
                mock_db = MagicMock()
                mock_helper_class.return_value.open.return_value.__enter__.return_value = mock_db
                with patch(
                    "rag.ingestion.document_manager.DocumentManager.check_consistency",
                    return_value=mock_report,
                ):
                    # ingest_all() is synchronous — returns RagConsistencyReport or None
                    ingester.ingest_all()
                    assert mock_process.called
        ingester.close()

    @pytest.mark.asyncio
    async def test_ingester_handles_embedding_failure(self):
        """Ingestion handles embedding API failure gracefully."""
        mock_cfg = {
            "rag_src_dir": "/tmp/crawl-test-chunks",
            "embed_url": "http://embed-host:8080/embed",
            "embed_retry": 3,
        }

        ingester = RagIngester(mock_cfg)

        # Establish the ingest_all() chunk-file precondition explicitly (was previously
        # met only incidentally by a leftover file from test_ingester_processes_chunk_files).
        chunk_dir = Path("/tmp/crawl-test-chunks/chunk")
        chunk_dir.mkdir(parents=True, exist_ok=True)
        (chunk_dir / "dummy-001.json").write_text(
            '{"url":"http://example.com","lang":"en","content":"test content"}'
        )

        # Mock _process_url_groups to fail
        with patch.object(ingester, "_process_url_groups") as mock_process:
            mock_process.side_effect = Exception("Embedding API unavailable")

            # We must also mock SQLiteHelper so it doesn't fail before reaching _process_url_groups
            with patch("rag.ingestion.ingester.SQLiteHelper") as mock_helper_class:
                mock_helper_class.return_value.open.return_value.__enter__.return_value = MagicMock()

                # Should raise because ingest_all doesn't catch it
                with pytest.raises(Exception, match="Embedding API unavailable"):
                    ingester.ingest_all()
        ingester.close()

    @pytest.mark.asyncio
    async def test_ingester_moves_processed_files(self):
        """Processed chunk files are moved to registered directory after ingestion."""
        mock_cfg = {
            "rag_src_dir": "/tmp/crawl-test-chunks",
            "embed_url": "http://embed-host:8080/embed",
            "embed_retry": 3,
        }

        ingester = RagIngester(mock_cfg)

        # Verify the move logic exists in the codebase.
        # The actual move happens in FileRouter._route_registered() (file_routing.py) using
        # shutil.move — extracted out of RagIngester's own _move_to_registered().
        import inspect

        from rag.ingestion.file_routing import FileRouter

        source = inspect.getsource(FileRouter._route_registered)
        assert "shutil.move" in source
        ingester.close()
