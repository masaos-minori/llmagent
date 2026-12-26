"""tests/rag/ingestion/test_ingestion_summary.py

Run-summary, exit-code, and routing-journal tests (REQ-001, REQ-002, REQ-003, REQ-005; AC-1, AC-2, AC-3).

Drives the real RagIngester and FileRouter in tmp_path with in-memory SQLite and mocked httpx:
move failure, rejected-group counting, the three verification states, exit-code derivation,
retry idempotency, and the destination-conflict rule.

Fixture conventions follow the neighbouring ingestion tests
(`tests/rag/ingestion/test_ingester.py:16-33`); the helpers are read from that module.
"""

from __future__ import annotations

import dataclasses
import logging
import sqlite3
from contextlib import ExitStack
from pathlib import Path
from typing import Any, cast
from unittest.mock import MagicMock, patch

import orjson
import pytest
import rag.ingestion.ingester as ingester_module
from db.models import RagConsistencyReport
from rag.ingestion.document_manager import DocumentStore
from rag.ingestion.file_routing import FileRouter, RoutingStatus
from rag.ingestion.ingester import RAG_STORE_KEY, RagIngester, VerificationState
from rag.ingestion.ingester import main as ingester_main
from rag.ingestion.transaction_commit import CommitResult
from shared.capacity_metrics import CapacityLevel, RevalidationTracker

from tests.rag.ingestion.test_ingester import (
    _DEFAULT_CHUNK,
    _fake_embed_resp,
    _make_db,
    _make_ingester,
    _write_chunk,
)

_JOURNAL_KEYS = (
    "run_id",
    "timestamp",
    "source",
    "destination",
    "status",
    "failure_reason",
    "detail",
)


def _clean_report() -> RagConsistencyReport:
    """A report with every `_CHECKS` rule clean, so the verification state is verified."""
    return RagConsistencyReport(
        chunks=0,
        fts=0,
        vec=0,
        orphan_vec_count=0,
        fts_gap=0,
        fts_orphan_count=0,
        read_smoke_test_ok=True,
    )


def _journal_lines(journal_path: Path) -> list[dict[str, object]]:
    """Read the append-only journal as one dict per line."""
    return [
        orjson.loads(line) for line in journal_path.read_bytes().splitlines() if line
    ]


def _main_exit_code(summary: object) -> int:
    """Run `main()` against a stand-in ingester that returns `summary`, without a subprocess.

    The stand-in isolates the startup capacity construction the same way it already
    isolates config and paths: the config load and the one startup sample are pinned, so
    the exit code comes from the summary alone (REQ-009 added that construction to `main()`).
    """
    fake = MagicMock()
    fake.ingest_all.return_value = summary
    with (
        patch("rag.ingestion.ingester.RagIngester", return_value=fake),
        patch("rag.ingestion.ingester.ConfigLoader", return_value=MagicMock()),
        patch(
            "rag.ingestion.ingester._capacity_tracker",
            return_value=RevalidationTracker(),
        ),
        patch("sys.argv", ["ingester.py"]),
    ):
        return ingester_main()


def _run(
    ingester: RagIngester,
    fake_db: object,
    report: RagConsistencyReport | None,
    *,
    move: object | None = None,
    commit: object | None = None,
    capacity: RevalidationTracker | None = None,
) -> Any:
    """One ingest_all run with the embedding call, the DB, and the verification result pinned.

    `move` and `commit` are injected only when given, so an unaffected run keeps the real mechanism.
    """
    with ExitStack() as stack:
        stack.enter_context(
            patch.object(ingester._client, "post", return_value=_fake_embed_resp())
        )
        stack.enter_context(
            patch("rag.ingestion.ingester.SQLiteHelper", return_value=fake_db)
        )
        stack.enter_context(
            patch(
                "rag.ingestion.document_manager.DocumentManager.check_consistency",
                return_value=report,
            )
        )
        if move is not None:
            stack.enter_context(patch("shutil.move", side_effect=move))
        if commit is not None:
            stack.enter_context(
                patch(
                    "rag.ingestion.transaction_commit.TransactionManager.commit",
                    side_effect=commit,
                )
            )
        return ingester.ingest_all(force=False, capacity=capacity)


# ── AC-3: move failure, journal entry, conflict rule, retry idempotency ──────


class TestRoutingJournal:
    """One RoutingResult and one journal line per move attempt."""

    def test_move_failure_marks_pending_and_writes_journal(
        self, tmp_path: Path
    ) -> None:
        """An OSError from shutil.move records db_committed_routing_pending plus one journal line."""
        chunk_dir = tmp_path / "chunk"
        path = _write_chunk(chunk_dir, "c.json")
        router = FileRouter(tmp_path / "registered", chunk_dir)

        with patch("shutil.move", side_effect=OSError("no space left on device")):
            results = router.route([path], [])

        assert len(results) == 1
        result = results[0]
        assert result.status is RoutingStatus.DB_COMMITTED_ROUTING_PENDING
        assert result.source == path
        assert result.destination == tmp_path / "registered" / path.name
        assert result.failure_reason == "storage_failed"
        assert "no space left on device" in cast("str", result.detail)

        lines = _journal_lines(tmp_path / "journal.jsonl")
        assert len(lines) == 1
        entry = lines[0]
        assert all(key in entry for key in _JOURNAL_KEYS)
        # run_id is process id plus run start time: asserted as present, not as a fixed value.
        assert entry["run_id"]
        assert entry["source"] == str(path)
        assert entry["destination"] == str(result.destination)
        assert entry["status"] == str(RoutingStatus.DB_COMMITTED_ROUTING_PENDING)
        assert entry["failure_reason"] == "storage_failed"
        assert "no space left on device" in cast("str", entry["detail"])

    def test_destination_conflict_keeps_existing_name(self, tmp_path: Path) -> None:
        """An existing destination is kept; the attempt is recorded as skipped_conflict."""
        chunk_dir = tmp_path / "chunk"
        path = _write_chunk(chunk_dir, "c.json")
        registered = tmp_path / "registered"
        registered.mkdir(parents=True, exist_ok=True)
        existing = registered / path.name
        existing.write_bytes(b"first run")
        router = FileRouter(registered, chunk_dir)

        results = router.route([path], [])

        assert len(results) == 1
        assert results[0].status is RoutingStatus.SKIPPED_CONFLICT
        assert existing.read_bytes() == b"first run"
        assert path.exists()

        lines = _journal_lines(tmp_path / "journal.jsonl")
        assert len(lines) == 1
        assert lines[0]["status"] == str(RoutingStatus.SKIPPED_CONFLICT)

    def test_retry_of_journalled_move_is_idempotent(self, tmp_path: Path) -> None:
        """A move already recorded as moved is not re-attempted and no DB row is re-inserted."""
        conn, fake_db = _make_db()
        chunk_dir = tmp_path / "chunk"
        # A freshness pair the second run sees as unchanged, so the group is skipped, not replaced.
        spec = dataclasses.replace(_DEFAULT_CHUNK, etag="etag-1", last_modified="lm-1")
        path = _write_chunk(chunk_dir, "c.json", spec)
        ingester = _make_ingester(tmp_path)

        moves: list[tuple[str, str]] = []

        def _record_move(src: str, dst: str) -> None:
            moves.append((src, dst))

        # The move is recorded but not performed, so the retried run sees the same file.
        summary = _run(ingester, fake_db, _clean_report(), move=_record_move)

        assert summary.chunks_succeeded == 1
        assert len(moves) == 1
        assert conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 1

        # A retried attempt reports the already-recorded file with the existing `moved` status
        # (owner decision, see row 2) and appends no new journal line.
        router = FileRouter(tmp_path / "registered", chunk_dir)
        retried = router.route([path], [])
        assert retried[0].status is RoutingStatus.MOVED
        assert len(_journal_lines(tmp_path / "journal.jsonl")) == 1

        # The second run skips the group because the document is unchanged: no row is inserted.
        second = _run(ingester, fake_db, _clean_report(), move=_record_move)
        assert second.chunks_skipped == 1
        assert conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 1
        assert len(_journal_lines(tmp_path / "journal.jsonl")) == 1

    def test_journal_entry_records_the_sidecar_failure_reason(
        self, tmp_path: Path
    ) -> None:
        """The journal line for a failed file carries the same failure reason as its sidecar."""
        chunk_dir = tmp_path / "chunk"
        path = _write_chunk(chunk_dir, "c.json")
        router = FileRouter(tmp_path / "registered", chunk_dir)

        results = router.route([], [(path, "validation_failed", None)])

        assert len(results) == 1
        assert results[0].failure_reason == "validation_failed"
        lines = _journal_lines(tmp_path / "journal.jsonl")
        assert len(lines) == 1
        assert lines[0]["failure_reason"] == "validation_failed"
        sidecar = tmp_path / "failed" / "c.error.json"
        assert (
            orjson.loads(sidecar.read_bytes())["failure_reason"] == "validation_failed"
        )


# ── AC-1: rejected-group counting ─────────────────────────────────────────────


class TestRejectedGroupCounting:
    """A group rejected during grouping keeps its original cause, one entry per file."""

    def test_rejected_group_counted_with_original_cause(self, tmp_path: Path) -> None:
        conn, fake_db = _make_db()
        chunk_dir = tmp_path / "chunk"
        bad = _write_chunk(
            chunk_dir,
            "bad-0.json",
            dataclasses.replace(_DEFAULT_CHUNK, url="not-a-url"),
        )
        ingester = _make_ingester(tmp_path)

        summary = _run(ingester, fake_db, _clean_report())

        assert len(summary.rejected_files) == 1
        assert summary.rejected_files[0].file == str(bad)
        assert summary.rejected_files[0].reason == "validation_failed"
        assert summary.exit_code() == 1

    def test_rolled_back_chunks_counter(self, tmp_path: Path) -> None:
        """A commit that raises IntegrityError counts the group's prepared chunks as rolled back."""
        conn, fake_db = _make_db()
        chunk_dir = tmp_path / "chunk"
        _write_chunk(chunk_dir, "c0.json")
        _write_chunk(
            chunk_dir,
            "c1.json",
            dataclasses.replace(_DEFAULT_CHUNK, chunk_index=1),
        )
        ingester = _make_ingester(tmp_path)

        summary = _run(
            ingester,
            fake_db,
            _clean_report(),
            commit=sqlite3.IntegrityError("UNIQUE constraint failed"),
        )

        assert summary.chunks_rolled_back == 2
        assert summary.groups_failed == 1
        assert conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 0
        assert summary.exit_code() == 1


# ── AC-2: verification states and the exit code ───────────────────────────────


class TestExitCode:
    """0 only when every group succeeded, verification is verified, and no move failed."""

    @pytest.mark.parametrize(
        ("report", "expected_state", "expected_exit"),
        [
            pytest.param(
                _clean_report(),
                VerificationState.VERIFIED,
                0,
                id="verified clean report exits 0",
            ),
            pytest.param(
                None,
                VerificationState.UNAVAILABLE,
                1,
                id="unavailable check exits 1",
            ),
            pytest.param(
                dataclasses.replace(_clean_report(), fts_gap=1),
                VerificationState.INCONSISTENT,
                1,
                id="findings-based inconsistency exits 1",
            ),
        ],
    )
    def test_verification_states_map_to_exit_codes(
        self,
        tmp_path: Path,
        report: RagConsistencyReport | None,
        expected_state: VerificationState,
        expected_exit: int,
    ) -> None:
        conn, fake_db = _make_db()
        chunk_dir = tmp_path / "chunk"
        _write_chunk(chunk_dir, "c.json")
        ingester = _make_ingester(tmp_path)

        summary = _run(ingester, fake_db, report)

        assert summary.verification_state is expected_state
        assert summary.exit_code() == expected_exit
        assert _main_exit_code(summary) == expected_exit

    def test_exit_code_from_full_success(self, tmp_path: Path) -> None:
        """Every group succeeded, verification verified, no move failed -> main() returns 0."""
        conn, fake_db = _make_db()
        chunk_dir = tmp_path / "chunk"
        _write_chunk(chunk_dir, "c.json")
        ingester = _make_ingester(tmp_path)

        summary = _run(ingester, fake_db, _clean_report())

        assert summary.groups_failed == 0
        assert not summary.rejected_files
        assert summary.routing_failures == 0
        assert summary.verification_state is VerificationState.VERIFIED
        assert _main_exit_code(summary) == 0

    def test_exit_code_for_recorded_failure(self, tmp_path: Path) -> None:
        """Any recorded failure exits 1: a move failure is enough on its own."""
        conn, fake_db = _make_db()
        chunk_dir = tmp_path / "chunk"
        _write_chunk(chunk_dir, "c.json")
        ingester = _make_ingester(tmp_path)

        summary = _run(
            ingester,
            fake_db,
            _clean_report(),
            move=OSError("no space left on device"),
        )

        assert summary.routing_failures == 1
        assert summary.exit_code() == 1
        assert _main_exit_code(summary) == 1

    @pytest.mark.parametrize(
        "case",
        [
            pytest.param("empty chunk dir", id="empty chunk dir"),
            pytest.param("capacity refusal", id="capacity refusal"),
        ],
    )
    def test_exit_code_for_nothing_run(self, tmp_path: Path, case: str) -> None:
        """A nothing-run performs no verification, so its state is unavailable and main() exits 1."""
        ingester = _make_ingester(tmp_path)
        capacity: RevalidationTracker | None = None
        if case == "capacity refusal":
            capacity = RevalidationTracker()
            capacity.record(RAG_STORE_KEY, CapacityLevel.CRITICAL, integrity_ok=True)
            # Files are present; the run is still refused, so nothing is processed.
            _write_chunk(tmp_path / "chunk", "c.json")

        summary = ingester.ingest_all(force=False, capacity=capacity)

        assert summary.groups_processed == 0
        assert summary.verification_state is VerificationState.UNAVAILABLE
        assert summary.exit_code() == 1
        assert _main_exit_code(summary) == 1


class _ListHandler(logging.Handler):
    """Capture LogRecords on the ingester logger, which has propagate=False."""

    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


class TestStaleSkipCounters:
    """REQ-003/AC-3: stale skips are distinguished from already-registered skips in the summary."""

    def test_already_registered_skip_keeps_stale_counters_zero(
        self, tmp_path: Path
    ) -> None:
        """AC-3: an already-registered skip (verdict False) leaves every stale counter at 0."""
        _conn, fake_db = _make_db()
        _write_chunk(tmp_path / "chunk", "c.json")
        ingester = _make_ingester(tmp_path)

        with patch.object(
            DocumentStore,
            "decide_existing_document",
            return_value=(None, True, False, False),
        ):
            summary = _run(ingester, fake_db, _clean_report())

        assert summary.chunks_skipped == 1
        assert summary.chunks_skipped_stale_prechecked == 0
        assert summary.chunks_skipped_stale_embedded == 0
        assert summary.chunks_embed_discarded == 0

    def test_precheck_skip_pays_no_embedding_and_lands_registered(
        self, tmp_path: Path
    ) -> None:
        """AC-1/AC-3: a stale pre-check skip embeds nothing, routes the group to registered/, and counts as prechecked."""
        _conn, fake_db = _make_db()
        path = _write_chunk(tmp_path / "chunk", "c.json")
        ingester = _make_ingester(tmp_path)

        with ExitStack() as stack:
            stack.enter_context(
                patch.object(
                    DocumentStore,
                    "decide_existing_document",
                    return_value=(1, False, True, True),
                )
            )
            stack.enter_context(
                patch("rag.ingestion.ingester.SQLiteHelper", return_value=fake_db)
            )
            stack.enter_context(
                patch(
                    "rag.ingestion.document_manager.DocumentManager.check_consistency",
                    return_value=_clean_report(),
                )
            )
            post = stack.enter_context(patch.object(ingester._client, "post"))
            summary = ingester.ingest_all(force=False)

        assert post.call_count == 0  # the pre-check fires before ChunkFactory.prepare
        assert summary.chunks_skipped == 1
        assert summary.chunks_skipped_stale_prechecked == 1
        assert summary.chunks_skipped_stale_embedded == 0
        assert summary.chunks_embed_discarded == 0
        assert (tmp_path / "registered" / path.name).exists()

    def test_race_window_abort_reports_counts_in_log_and_summary(
        self, tmp_path: Path
    ) -> None:
        """REQ-003/AC-3: the aborted_stale path reports its counts through the result log line and the embedded stale counters."""
        _conn, fake_db = _make_db()
        _write_chunk(tmp_path / "chunk", "c.json")
        ingester = _make_ingester(tmp_path)
        handler = _ListHandler()
        ingester_module.logger.addHandler(handler)

        try:
            with patch.object(
                DocumentStore,
                "decide_existing_document",
                return_value=(1, False, True, False),
            ):
                summary = _run(
                    ingester,
                    fake_db,
                    _clean_report(),
                    commit=[CommitResult(doc_id=1, aborted_stale=True)],
                )
        finally:
            ingester_module.logger.removeHandler(handler)

        assert summary.chunks_skipped == 1
        assert summary.chunks_skipped_stale_prechecked == 0
        assert summary.chunks_skipped_stale_embedded == 1
        assert summary.chunks_embed_discarded == 1

        # The group's counts reach the standard result log line ("inserted 0/1 chunks ...").
        assert any(
            record.getMessage().startswith("inserted 0/") for record in handler.records
        )
        # The ingester warning carries the embedded-discard count as a structured extra.
        discarded = [
            record
            for record in handler.records
            if getattr(record, "embedded_discarded", None) == 1
        ]
        assert discarded
