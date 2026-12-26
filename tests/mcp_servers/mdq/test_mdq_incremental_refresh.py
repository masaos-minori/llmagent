#!/usr/bin/env python3
"""Tests for MDQ incremental refresh_index behavior."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import sqlite3
import time
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any, cast

import mcp_servers.mdq.index_write as index_write
import mcp_servers.mdq.indexer as indexer
import mcp_servers.mdq.mdq_service as mdq_service
import pytest
from mcp_servers.mdq.indexer import RefreshSummary, index_paths
from mcp_servers.mdq.indexer import refresh_paths as _refresh_paths
from mcp_servers.mdq.mdq_error_codes import code_for_exception
from mcp_servers.mdq.mdq_models import (
    PARTIAL_SUCCESS_TEXT,
    FileOutcome,
    IndexPathsRequest,
    MdqAuthorizationError,
    MdqServiceError,
    MdqValidationError,
    RefreshIndexRequest,
    SearchDocsRequest,
)
from mcp_servers.mdq.mdq_models_audit import IndexPathsMetadata
from mcp_servers.mdq.mdq_service import MdqService
from shared.capacity_metrics import CapacityLevel, RevalidationTracker

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.characterization


@pytest.fixture()
def md_file(tmp_path: Path) -> Path:
    f = tmp_path / "test.md"
    f.write_text("# Hello\n\nWorld")
    return f


class TestIncrementalRefresh:
    """Test incremental refresh skips unchanged files."""

    @pytest.fixture()
    def service(self, tmp_path: Path) -> MdqService:
        db = tmp_path / "mdq.sqlite"
        svc = MdqService(make_startup(str(db)))
        svc._allowed_dirs = [str(tmp_path)]
        return svc

    async def _index_and_wait(self, service: MdqService, path: Path) -> None:
        """Index a file and wait for mtime to change."""
        await _refresh_paths(service, RefreshIndexRequest(paths=[str(path)]))
        # Wait for filesystem mtime granularity
        time.sleep(0.05)

    def test_skips_unchanged_file(self, service: MdqService, md_file: Path) -> None:
        """First refresh indexes the file; second refresh skips it."""
        asyncio.run(self._index_and_wait(service, md_file))
        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(md_file)]))
        )
        assert result["indexed_count"] == 0
        assert result["skipped_count"] == 1
        assert result["deleted_count"] == 0

    def test_reindexes_changed_file(self, service: MdqService, md_file: Path) -> None:
        """Changed file is re-indexed."""
        asyncio.run(self._index_and_wait(service, md_file))
        # Wait for mtime to change
        time.sleep(0.05)
        md_file.write_text("# Hello\n\nWorld Changed")
        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(md_file)]))
        )
        assert result["indexed_count"] == 1
        assert result["skipped_count"] == 0

    def test_force_bypasses_skip(self, service: MdqService, md_file: Path) -> None:
        """Force=True re-indexes unchanged files."""
        asyncio.run(self._index_and_wait(service, md_file))
        result = asyncio.run(
            _refresh_paths(
                service, RefreshIndexRequest(paths=[str(md_file)], force=True)
            )
        )
        assert result["indexed_count"] == 1
        assert result["skipped_count"] == 0

    def test_deleted_file_removed(self, service: MdqService, tmp_path: Path) -> None:
        """Deleted file is removed from index."""
        sub = tmp_path / "sub"
        sub.mkdir()
        md_file = sub / "deleted.md"
        md_file.write_text("# Deleted\n\nThis will be deleted")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(sub)])))

        # Delete the file
        md_file.unlink()

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(sub)]))
        )
        assert result["deleted_count"] == 1

    def test_force_deletes_removed_files(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """Force=True also removes deleted files."""
        sub = tmp_path / "sub"
        sub.mkdir()
        md_file = sub / "deleted2.md"
        md_file.write_text("# Deleted\n\nThis will be deleted")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(sub)])))

        # Delete the file
        md_file.unlink()

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(sub)], force=True))
        )
        assert result["deleted_count"] == 1
        assert result["indexed_count"] == 0  # No new files to index

    def test_directory_refresh_skips_unchanged(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """Directory refresh skips unchanged files."""
        f1 = tmp_path / "a.md"
        f2 = tmp_path / "b.md"
        f1.write_text("# A\n\nContent")
        f2.write_text("# B\n\nContent")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)])))
        time.sleep(0.05)

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)]))
        )
        assert result["indexed_count"] == 0
        assert result["skipped_count"] == 2

    def test_directory_refresh_reindexes_changed(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """Directory refresh re-indexes changed files only."""
        f1 = tmp_path / "a.md"
        f2 = tmp_path / "b.md"
        f1.write_text("# A\n\nContent")
        f2.write_text("# B\n\nContent")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)])))
        time.sleep(0.05)

        # Change only f1
        f1.write_text("# A\n\nChanged Content")
        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)]))
        )
        assert result["indexed_count"] == 1
        assert result["skipped_count"] == 1

    def test_elapsed_seconds_included(self, service: MdqService, md_file: Path) -> None:
        """Elapsed seconds is included in the summary."""
        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(md_file)]))
        )
        assert "elapsed_seconds" in result
        assert result["elapsed_seconds"] >= 0

    def test_skips_nonexistent_path(
        self, service: MdqService, caplog: pytest.LogCaptureFixture, tmp_path: Path
    ) -> None:
        """A non-existent path is counted in skipped_count, as index_paths() counts it."""
        result = asyncio.run(
            _refresh_paths(
                service, RefreshIndexRequest(paths=[str(tmp_path / "missing.md")])
            )
        )
        assert result["indexed_count"] == 0
        assert result["skipped_count"] == 1
        assert result["deleted_count"] == 0
        assert result["failed_count"] == 0
        assert "Path does not exist" in caplog.text

    def test_chunk_id_stable_after_refresh(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """Force-index, record IDs, force-index again (unchanged); IDs are identical."""
        import sqlite3

        f = tmp_path / "stable.md"
        f.write_text("# Stable\n\nContent.")

        asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(f)], force=True))
        )
        conn = sqlite3.connect(service.db_path)
        conn.row_factory = sqlite3.Row
        ids_before = {
            r["chunk_id"] for r in conn.execute("SELECT chunk_id FROM chunks")
        }
        conn.close()

        asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(f)], force=True))
        )
        conn = sqlite3.connect(service.db_path)
        conn.row_factory = sqlite3.Row
        ids_after = {r["chunk_id"] for r in conn.execute("SELECT chunk_id FROM chunks")}
        conn.close()

        assert ids_before == ids_after


# ── Characterization tests for the refresh_paths() and index_paths() branches ───
#
# Two counter levels are reported, and each names one unit: the original counters keep the
# meaning the audit surface already depends on (a directory is one entry for index_paths(),
# one entry per file for both refresh modes), and the file-level counters count discovered,
# committed, skipped, and failed files in every mode. A run whose every file failed reports
# the tool error instead of a summary or a text the caller would read as completed.


def _fresh_service(tmp_path: Path) -> MdqService:
    """An MdqService with a private database, jailed to tmp_path."""
    service = MdqService(make_startup(str(tmp_path / "mdq.sqlite")))
    service._allowed_dirs = [str(tmp_path)]
    return service


def _counters(result: RefreshSummary) -> tuple[int, int, int]:
    """(indexed, skipped, failed) path-level counters from a RefreshSummary."""
    return (
        int(result["indexed_count"]),
        int(result["skipped_count"]),
        int(result["failed_count"]),
    )


def _file_counters(result: RefreshSummary) -> tuple[int, int, int, int]:
    """(discovered, committed, skipped, failed) file counters from a RefreshSummary."""
    return (
        int(result["discovered_file_count"]),
        int(result["committed_file_count"]),
        int(result["skipped_file_count"]),
        int(result["failed_file_count"]),
    )


def _unchanged_count(result: RefreshSummary) -> int:
    """The unchanged sub-count of skipped_file_count in a RefreshSummary."""
    return int(result["unchanged_file_count"])


def _meta_counts(meta: IndexPathsMetadata) -> tuple[int, int, int]:
    """(indexed, skipped, failed) from an IndexPathsMetadata record."""
    return (meta["indexed_count"], meta["skipped_count"], meta["failed_count"])


def _meta_file_counts(meta: IndexPathsMetadata) -> tuple[int, int, int, int]:
    """(discovered, committed, skipped, failed) file counters from an IndexPathsMetadata."""
    return (
        int(meta["discovered_file_count"]),
        int(meta["committed_file_count"]),
        int(meta["skipped_file_count"]),
        int(meta["failed_file_count"]),
    )


def _index_state_keys(service: MdqService) -> set[str]:
    """Every index_state key in the service database."""
    conn = sqlite3.connect(service.db_path)
    try:
        return {row[0] for row in conn.execute("SELECT key FROM index_state")}
    finally:
        conn.close()


def _index_state_value(service: MdqService, key: str) -> str | None:
    """The index_state value recorded for one key, or None when absent."""
    conn = sqlite3.connect(service.db_path)
    try:
        row = conn.execute(
            "SELECT value FROM index_state WHERE key = ?", (key,)
        ).fetchone()
        return None if row is None else str(row[0])
    finally:
        conn.close()


def _fail_on_nth(n: int) -> Callable[..., Awaitable[FileOutcome]]:
    """A stand-in for _index_single_file that fails on its nth call and succeeds before it.

    The succeeding calls delegate to the real handler, so a file that succeeded still
    records its state through the transaction owner, which is where the state write lives
    under the caller-owned transaction (REQ-002).
    """
    calls = 0
    real = indexer._index_single_file

    async def _fail(service: MdqService, path: Path, **state: Any) -> FileOutcome:
        nonlocal calls
        calls += 1
        if calls == n:
            raise RuntimeError(f"indexing failed on call {calls}")
        return await real(service, path, **state)

    return _fail


async def _always_fail(service: MdqService, path: Path, **_state: object) -> None:
    """A stand-in for _index_single_file that always fails."""
    raise RuntimeError("indexing failed")


class TestRefreshForceModeBranches:
    """Force mode re-indexes unconditionally and counts a directory per indexable file."""

    @pytest.fixture()
    def service(self, tmp_path: Path) -> MdqService:
        return _fresh_service(tmp_path)

    def test_directory_counts_one_indexed_path_per_file(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        (tmp_path / "a.md").write_text("# A\n\nOne")
        (tmp_path / "b.md").write_text("# B\n\nTwo")

        result = asyncio.run(
            _refresh_paths(
                service, RefreshIndexRequest(paths=[str(tmp_path)], force=True)
            )
        )

        assert _counters(result) == (2, 0, 0)

    def test_directory_without_indexable_files_counts_nothing(
        self, service: MdqService, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        caplog.set_level(logging.INFO, logger="mcp_servers.mdq.indexer")
        empty = tmp_path / "empty"
        empty.mkdir()

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(empty)], force=True))
        )

        assert _counters(result) == (0, 0, 0)
        assert "No indexable files found in directory" in caplog.text

    def test_force_mode_non_markdown_file_is_skipped(
        self, service: MdqService, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        target = tmp_path / "notes.txt"
        target.write_text("plain text")

        result = asyncio.run(
            _refresh_paths(
                service, RefreshIndexRequest(paths=[str(target)], force=True)
            )
        )

        assert _counters(result) == (0, 1, 0)
        assert "Skipping non-Markdown path" in caplog.text

    def test_path_outside_allowed_directories_raises(self, service: MdqService) -> None:
        with pytest.raises(MdqAuthorizationError, match="outside allowed directories"):
            asyncio.run(
                _refresh_paths(service, RefreshIndexRequest(paths=["/etc/passwd"]))
            )


class TestRefreshIncrementalBranches:
    """Incremental mode counts per changed file and counts an unusable path as skipped."""

    @pytest.fixture()
    def service(self, tmp_path: Path) -> MdqService:
        return _fresh_service(tmp_path)

    def test_incremental_non_markdown_file_is_skipped(
        self, service: MdqService, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """refresh_paths() reports a .txt path the same way index_paths() does."""
        target = tmp_path / "notes.txt"
        target.write_text("plain text")

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(target)]))
        )

        assert _counters(result) == (0, 1, 0)
        assert "Skipping non-Markdown path" in caplog.text

    def test_same_path_listed_twice_is_indexed_once(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """_refresh_changed_file() updates current_state, so the second listing is a skip."""
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")

        result = asyncio.run(
            _refresh_paths(
                service, RefreshIndexRequest(paths=[str(target), str(target)])
            )
        )

        assert _counters(result) == (1, 1, 0)

    def test_failed_reindex_does_not_record_the_new_mtime(
        self, service: MdqService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """index_state is written only after a successful re-index.

        The failing re-index is the run's only file, so the run reports the all-failed
        tool error; index_state stays where the earlier successful run left it.
        """
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(target)])))
        state_key = f"mtime:{str(target)}"
        recorded_before = _index_state_keys(service)
        assert state_key in recorded_before

        first_mtime_ns = target.stat().st_mtime_ns
        target.write_text("# A\n\nTwo")
        # Coarse filesystem timestamps can tie with the first write, so force a strictly
        # newer one. The three-factor decision reaches the failing re-index through the
        # changed content as well (REQ-003).
        later_ns = first_mtime_ns + 1_000_000_000
        os.utime(target, ns=(later_ns, later_ns))
        monkeypatch.setattr(indexer, "_index_single_file", _always_fail)
        with pytest.raises(MdqServiceError, match="discovered files failed"):
            asyncio.run(
                _refresh_paths(service, RefreshIndexRequest(paths=[str(target)]))
            )

        assert _index_state_keys(service) == recorded_before

    def test_same_mtime_content_change_is_reindexed(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """The stored mtime matches, so a skip needs the size and source hash to match too.

        The content and the stored hash differ, so the file is read again even though the
        mtime on disk is put back to the recorded value (REQ-003, AC-1).
        """
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(target)])))
        recorded_ns = target.stat().st_mtime_ns

        target.write_text("# A\n\nDifferent content that changes the source hash")
        os.utime(target, ns=(recorded_ns, recorded_ns))

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(target)]))
        )

        assert _counters(result) == (1, 0, 0)
        conn = sqlite3.connect(service.db_path)
        try:
            row = conn.execute(
                "SELECT source_content_hash FROM documents WHERE source_path = ?",
                (str(target),),
            ).fetchone()
        finally:
            conn.close()
        assert row is not None
        assert row[0] == hashlib.sha256(target.read_bytes()).hexdigest()

    def test_timestamp_rollback_is_reindexed(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """A timestamp moved backwards is not the recorded mtime, so the file is read again."""
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(target)])))
        recorded_ns = target.stat().st_mtime_ns
        earlier_ns = recorded_ns - 1_000_000_000
        os.utime(target, ns=(earlier_ns, earlier_ns))

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(target)]))
        )

        assert _counters(result) == (1, 0, 0)
        assert _index_state_value(service, f"mtime:{target}") == str(earlier_ns)

    def test_missing_documents_row_is_reindexed_when_the_state_matches(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """Without the stored row the three factors cannot be compared, so the file is read again."""
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(target)])))

        conn = sqlite3.connect(service.db_path)
        try:
            conn.execute("DELETE FROM documents")
            conn.commit()
        finally:
            conn.close()

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(target)]))
        )

        assert _counters(result) == (1, 0, 0)

    def test_unchanged_file_still_skips_under_the_three_factors(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """The three-factor decision keeps the mtime-only skip for a file nothing changed."""
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(target)])))

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(target)]))
        )

        assert _counters(result) == (0, 1, 0)
        assert _file_counters(result) == (1, 0, 1, 0)


class TestRefreshUnchangedCounter:
    """unchanged_file_count separates a completed refresh from a file that was not usable."""

    @pytest.fixture()
    def service(self, tmp_path: Path) -> MdqService:
        return _fresh_service(tmp_path)

    def test_unchanged_file_is_counted_as_unchanged(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(target)])))

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(target)]))
        )

        assert _file_counters(result) == (1, 0, 1, 0)
        assert _unchanged_count(result) == 1

    def test_size_skipped_file_is_not_counted_as_unchanged(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        service.max_file_bytes = 10
        target = tmp_path / "big.md"
        target.write_text("# B\n\n" + "x" * 100)

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(target)]))
        )

        assert _file_counters(result) == (1, 0, 1, 0)
        assert _unchanged_count(result) == 0

    def test_committed_and_unchanged_files_are_counted_separately(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        changed = tmp_path / "a.md"
        same = tmp_path / "b.md"
        for f in (changed, same):
            f.write_text(f"# {f.name}\n\nBody")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)])))

        first_mtime_ns = changed.stat().st_mtime_ns
        changed.write_text("# a.md\n\nChanged")
        later_ns = first_mtime_ns + 1_000_000_000
        os.utime(changed, ns=(later_ns, later_ns))

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)]))
        )

        assert _file_counters(result) == (2, 1, 1, 0)
        assert _unchanged_count(result) == 1


class TestRefreshFailureCounters:
    """One failure records one failed_count and keeps the progress already made."""

    @pytest.fixture()
    def service(self, tmp_path: Path) -> MdqService:
        return _fresh_service(tmp_path)

    def test_single_file_failure(
        self,
        service: MdqService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")
        monkeypatch.setattr(indexer, "_index_single_file", _always_fail)

        with pytest.raises(MdqServiceError, match="discovered files failed"):
            asyncio.run(
                _refresh_paths(service, RefreshIndexRequest(paths=[str(target)]))
            )
        assert "Failed to refresh" in caplog.text

    def test_directory_failure_keeps_the_counts_already_recorded(
        self, service: MdqService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The try/except wraps the whole file loop, so files after the failure are never visited."""
        for name in ("a.md", "b.md", "c.md"):
            (tmp_path / name).write_text(f"# {name}\n\nBody")
        monkeypatch.setattr(indexer, "_index_single_file", _fail_on_nth(2))

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)]))
        )

        assert _counters(result) == (1, 0, 1)
        assert _file_counters(result) == (2, 1, 0, 1)
        assert _index_state_keys(service) == {f"mtime:{tmp_path / 'a.md'}"}

    def test_failed_file_is_reread_on_the_next_refresh(
        self, service: MdqService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A file whose refresh failed keeps its recorded mtime, so the next run re-indexes it."""
        (tmp_path / "a.md").write_text("# A\n\nOne")
        target = tmp_path / "b.md"
        target.write_text("# B\n\nTwo")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)])))
        state_key = f"mtime:{target}"
        recorded = _index_state_value(service, state_key)
        assert recorded is not None

        for name in ("a.md", "b.md"):
            path = tmp_path / name
            ns = path.stat().st_mtime_ns + 1_000_000_000
            os.utime(path, ns=(ns, ns))

        real = indexer._index_single_file

        async def _fail_b(service: MdqService, path: Path, **state: Any) -> FileOutcome:
            if path.name == "b.md":
                raise RuntimeError("transient indexing failure")
            # The successful file still records its state through the transaction owner,
            # so the third run sees the mtime this run advanced (REQ-002).
            return await real(service, path, **state)

        monkeypatch.setattr(indexer, "_index_single_file", _fail_b)
        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)]))
        )

        assert _counters(result) == (1, 0, 1)
        assert _file_counters(result) == (2, 1, 0, 1)
        assert _index_state_value(service, state_key) == recorded

        monkeypatch.undo()
        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)]))
        )

        assert _counters(result) == (1, 1, 0)
        assert _file_counters(result) == (2, 1, 1, 0)
        assert _index_state_value(service, state_key) != recorded

    def test_force_mode_failure(
        self,
        service: MdqService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")
        monkeypatch.setattr(indexer, "_index_single_file", _always_fail)

        with pytest.raises(MdqServiceError, match="discovered files failed"):
            asyncio.run(
                _refresh_paths(
                    service, RefreshIndexRequest(paths=[str(target)], force=True)
                )
            )
        assert "Failed to index" in caplog.text

    def test_deletion_scan_failure_records_a_failed_count(
        self,
        service: MdqService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """A directory whose scan fails records one failed_count, not a silent zero."""
        sub = tmp_path / "sub"
        sub.mkdir()
        for name in ("a.md", "b.md"):
            (sub / name).write_text(f"# {name}\n\nBody")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(sub)])))
        (sub / "a.md").unlink()

        def _scan_fails(service: MdqService, directory: Path) -> list[Path]:
            raise RuntimeError("scan failed")

        monkeypatch.setattr(indexer, "iter_indexable_files", _scan_fails)
        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(sub / "b.md")]))
        )

        assert result["deleted_count"] == 0
        assert _counters(result) == (0, 1, 1)
        assert "Failed to scan for deleted files" in caplog.text

    def test_index_state_keys_that_are_not_mtime_records_are_ignored(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """A six-character prefix makes the key look like a deleted file once sliced."""
        sub = tmp_path / "sub"
        sub.mkdir()
        target = sub / "a.md"
        target.write_text("# A\n\nOne")
        asyncio.run(_refresh_paths(service, RefreshIndexRequest(paths=[str(sub)])))

        conn = sqlite3.connect(service.db_path)
        conn.execute("DELETE FROM index_state")
        conn.execute(
            "INSERT OR REPLACE INTO index_state (key, value) VALUES (?, ?)",
            (f"prefix{target}", "1"),
        )
        conn.commit()
        conn.close()
        target.unlink()

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(sub)]))
        )

        assert result["deleted_count"] == 0


class TestIndexPathsCounters:
    """index_paths() counts one entry per requested path, including skipped ones."""

    @pytest.fixture()
    def service(self, tmp_path: Path) -> MdqService:
        return _fresh_service(tmp_path)

    def test_directory_counts_one_indexed_path(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        (tmp_path / "a.md").write_text("# A\n\nOne")
        (tmp_path / "b.md").write_text("# B\n\nTwo")

        message, meta = asyncio.run(
            index_paths(service, IndexPathsRequest(paths=[str(tmp_path)]))
        )

        assert message == "Indexing complete"
        assert meta["input_path_count"] == 1
        assert _meta_counts(meta) == (1, 0, 0)
        assert meta["duration_ms"] >= 0

    def test_nonexistent_path_is_skipped(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        req = IndexPathsRequest(paths=[str(tmp_path / "missing.md")])
        message, meta = asyncio.run(index_paths(service, req))

        assert message == PARTIAL_SUCCESS_TEXT
        assert _meta_counts(meta) == (0, 1, 0)

    def test_non_markdown_file_is_skipped_with_a_warning(
        self, service: MdqService, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        target = tmp_path / "notes.txt"
        target.write_text("plain text")

        message, meta = asyncio.run(
            index_paths(service, IndexPathsRequest(paths=[str(target)]))
        )

        assert message == PARTIAL_SUCCESS_TEXT
        assert _meta_counts(meta) == (0, 1, 0)
        assert "Skipping non-Markdown path" in caplog.text

    def test_single_file_failure(
        self,
        service: MdqService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")
        monkeypatch.setattr(indexer, "_index_single_file", _always_fail)

        with pytest.raises(MdqServiceError, match="discovered files failed"):
            asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(target)])))
        assert "Failed to index" in caplog.text

    def test_directory_failure(
        self, service: MdqService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        (tmp_path / "a.md").write_text("# A\n\nOne")
        monkeypatch.setattr(indexer, "_index_single_file", _always_fail)

        with pytest.raises(MdqServiceError, match="discovered files failed"):
            asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(tmp_path)])))

    def test_mixed_directory_reports_partial_success(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """A committed file and a no-content file: the text is not a success."""
        (tmp_path / "a.md").write_text("# A\n\nOne")
        (tmp_path / "b.md").write_text("")

        message, meta = asyncio.run(
            index_paths(service, IndexPathsRequest(paths=[str(tmp_path)]))
        )

        assert message == PARTIAL_SUCCESS_TEXT
        assert _meta_counts(meta) == (1, 0, 0)
        assert _meta_file_counts(meta) == (2, 1, 1, 0)

    def test_path_outside_allowed_directories_raises(self, service: MdqService) -> None:
        with pytest.raises(MdqAuthorizationError, match="outside allowed directories"):
            asyncio.run(index_paths(service, IndexPathsRequest(paths=["/etc/passwd"])))


def _documents_row_count(service: MdqService, path: Path) -> int:
    """Rows in documents for the doc_id the indexer derives from path."""
    doc_id = hashlib.sha256(str(path).encode()).hexdigest()
    conn = sqlite3.connect(service.db_path)
    try:
        return int(
            conn.execute(
                "SELECT COUNT(*) FROM documents WHERE doc_id = ?", (doc_id,)
            ).fetchone()[0]
        )
    finally:
        conn.close()


class _RecordingConnection:
    """Wraps a real connection and records every statement it is asked to execute.

    `commit` is recorded as well, so a test can tell a statement executor from the module
    that owns the transaction (REQ-001).
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self.statements: list[str] = []

    def execute(self, sql: str, params: tuple[object, ...] = ()) -> sqlite3.Cursor:
        self.statements.append(sql)
        return self._conn.execute(sql, params)

    def commit(self) -> None:
        self.statements.append("COMMIT")
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()


class TestIndexSingleFileWriteFailure:
    """Characterization: a sqlite3.Error mid-transaction rolls back the whole write."""

    @pytest.fixture()
    def service(self, tmp_path: Path) -> MdqService:
        return _fresh_service(tmp_path)

    def test_chunk_write_failure_rolls_back_the_document_upsert(
        self,
        service: MdqService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """The document upsert is rolled back when a chunk write fails."""
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")

        def _fail_on_chunk(content: str) -> int:
            raise sqlite3.OperationalError("simulated chunk write failure")

        # The chunk loop runs in index_write, so the name it looks up lives there.
        monkeypatch.setattr(index_write, "_estimate_token_count", _fail_on_chunk)

        recorded = _RecordingConnection(service._get_db_connection())
        monkeypatch.setattr(service, "_get_db_connection", lambda: recorded)

        caplog.set_level(logging.ERROR, logger="mcp_servers.mdq.indexer")
        asyncio.run(indexer._index_single_file(service, target))

        assert "Failed to write chunks for" in caplog.text
        assert "BEGIN IMMEDIATE" in recorded.statements
        assert "ROLLBACK" in recorded.statements
        assert "COMMIT" not in recorded.statements
        assert _documents_row_count(service, target) == 0

    def test_rollback_quietly_discards_the_open_transaction(self) -> None:
        conn = sqlite3.connect(":memory:")
        try:
            conn.execute("CREATE TABLE t (v INTEGER)")
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("INSERT INTO t VALUES (1)")

            indexer._rollback_quietly(conn)

            assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 0
        finally:
            conn.close()

    def test_rollback_quietly_ignores_a_connection_that_cannot_rollback(self) -> None:
        """A second sqlite3.Error during ROLLBACK is swallowed, not reported."""
        conn = sqlite3.connect(":memory:")
        conn.close()

        indexer._rollback_quietly(conn)


class TestCallerOwnsTheTransactionShape:
    """REQ-001: index_write executes statements only; the per-file caller in the indexer
    brackets them and commits after the postcondition check (REQ-006)."""

    @pytest.fixture()
    def service(self, tmp_path: Path) -> MdqService:
        return _fresh_service(tmp_path)

    def test_successful_write_brackets_its_row_statements(
        self,
        service: MdqService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The document and chunk statements run inside one transaction the caller commits."""
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")

        recorded = _RecordingConnection(service._get_db_connection())
        monkeypatch.setattr(service, "_get_db_connection", lambda: recorded)

        asyncio.run(indexer._index_single_file(service, target))

        assert recorded.statements[0] == "BEGIN IMMEDIATE"
        assert recorded.statements[-1] == "COMMIT"
        assert "ROLLBACK" not in recorded.statements
        postcondition_reads = [
            s for s in recorded.statements if s.startswith("SELECT COUNT(*)")
        ]
        # The postcondition check runs inside the transaction, before the commit (REQ-006).
        assert postcondition_reads
        assert recorded.statements.index("COMMIT") > max(
            recorded.statements.index(s) for s in postcondition_reads
        )
        assert _documents_row_count(service, target) == 1


class TestForcedRefreshRecordsState:
    """REQ-004: forced refresh records index_state for each file it indexes, so the next
    incremental run reports no change. The filename-key identity side of this boundary is
    asserted in `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py` (row 10)."""

    @pytest.fixture()
    def service(self, tmp_path: Path) -> MdqService:
        return _fresh_service(tmp_path)

    def test_forced_then_incremental_reports_no_change(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        target = tmp_path / "a.md"
        target.write_text("# A\n\nOne")

        result = asyncio.run(
            _refresh_paths(
                service, RefreshIndexRequest(paths=[str(target)], force=True)
            )
        )
        assert _counters(result) == (1, 0, 0)
        assert _index_state_value(service, f"mtime:{target}") == str(
            target.stat().st_mtime_ns
        )

        result = asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(target)]))
        )
        assert _counters(result) == (0, 1, 0)
        assert _unchanged_count(result) == 1


class TestDeletedFileDetectionFailureIsolation:
    """Characterization: a directory's failure stops that directory only."""

    @pytest.fixture()
    def service(self, tmp_path: Path) -> MdqService:
        return _fresh_service(tmp_path)

    def _index(self, service: MdqService, directory: Path) -> None:
        asyncio.run(
            _refresh_paths(service, RefreshIndexRequest(paths=[str(directory)]))
        )

    def test_scan_failure_in_one_directory_does_not_stop_another(
        self,
        service: MdqService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        first = tmp_path / "first"
        second = tmp_path / "second"
        for directory in (first, second):
            directory.mkdir()
            for name in ("a.md", "b.md"):
                (directory / name).write_text(f"# {name}\n\nBody")
        self._index(service, first)
        self._index(service, second)
        (first / "a.md").unlink()
        (second / "a.md").unlink()

        original_scan = indexer.iter_indexable_files

        def _scan(service: MdqService, directory: Path) -> list[Path]:
            if directory == first:
                raise RuntimeError("scan failed")
            return original_scan(service, directory)

        monkeypatch.setattr(indexer, "iter_indexable_files", _scan)
        caplog.set_level(logging.ERROR, logger="mcp_servers.mdq.indexer")

        result = asyncio.run(
            _refresh_paths(
                service,
                RefreshIndexRequest(paths=[str(first / "b.md"), str(second / "b.md")]),
            )
        )

        assert result["deleted_count"] == 1
        assert "Failed to scan for deleted files in" in caplog.text

    def test_mid_directory_failure_keeps_the_deletions_already_made(
        self,
        service: MdqService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """deleted_count keeps what the directory removed before it failed."""
        directory = tmp_path / "docs"
        directory.mkdir()
        for name in ("a.md", "b.md", "c.md"):
            (directory / name).write_text(f"# {name}\n\nBody")
        self._index(service, directory)
        (directory / "a.md").unlink()
        (directory / "b.md").unlink()

        original_delete = indexer.delete_file_from_index
        calls = 0

        def _delete(service: MdqService, conn: sqlite3.Connection, path: Path) -> None:
            nonlocal calls
            calls += 1
            if calls == 2:
                raise RuntimeError("delete failed")
            original_delete(service, conn, path)

        monkeypatch.setattr(indexer, "delete_file_from_index", _delete)
        caplog.set_level(logging.ERROR, logger="mcp_servers.mdq.indexer")

        result = asyncio.run(
            _refresh_paths(
                service, RefreshIndexRequest(paths=[str(directory / "c.md")])
            )
        )

        assert result["deleted_count"] == 1
        assert "Failed to scan for deleted files in" in caplog.text


class TestCapacityAdmissionAtTheMdqWritePath:
    """REQ-005, AC-4: the mdq write entries refuse at critical; reads and a preview stay available."""

    def _critical(self) -> RevalidationTracker:
        tracker = RevalidationTracker()
        tracker.record(
            mdq_service.MDQ_STORE_KEY, CapacityLevel.CRITICAL, integrity_ok=True
        )
        return tracker

    def test_refresh_index_is_refused_at_critical(self, tmp_path: Path) -> None:
        """The refusal is this service's existing configuration-refusal shape."""
        service = _fresh_service(tmp_path)
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n\nWorld")

        with pytest.raises(MdqValidationError) as excinfo:
            asyncio.run(
                service.refresh_index(
                    RefreshIndexRequest(paths=[str(md_file)]), capacity=self._critical()
                )
            )

        assert "critical" in str(excinfo.value)
        assert code_for_exception(excinfo.value) == "validation_error"
        # The refusal happens before the lock and before `_is_indexing` is set, so the health body
        # cannot report a refresh that was not performed.
        assert service._is_indexing is False
        assert service._read_consistency()["refresh_in_progress"] is False
        # Nothing was written, so the path can be refreshed after revalidation.
        assert _index_state_keys(service) == set()

    def test_index_paths_is_refused_at_critical(self, tmp_path: Path) -> None:
        service = _fresh_service(tmp_path)
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n\nWorld")

        with pytest.raises(MdqValidationError):
            asyncio.run(
                service.index_paths(
                    IndexPathsRequest(paths=[str(md_file)]), capacity=self._critical()
                )
            )

        assert service._is_indexing is False
        assert _index_state_keys(service) == set()

    def test_a_dry_run_request_stays_available_at_critical(
        self, tmp_path: Path
    ) -> None:
        """A decision-only request is not a write, so the preview path still runs (AC-4)."""
        service = _fresh_service(tmp_path)
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n\nWorld")

        _text, summary = cast(
            "tuple[str, dict[str, Any]]",
            asyncio.run(
                service.refresh_index(
                    RefreshIndexRequest(paths=[str(md_file)], dry_run=True),
                    capacity=self._critical(),
                )
            ),
        )
        # The preview counters name the planned decisions, not the executed ones: the decision-only
        # path ran, and nothing was written.
        assert summary["planned_add_count"] == 1
        assert service._is_indexing is False
        assert _index_state_keys(service) == set()

    def test_a_read_stays_available_at_critical(self, tmp_path: Path) -> None:
        """The read paths take no tracker, so a consistent index is still searchable."""
        service = _fresh_service(tmp_path)
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n\nWorld")
        asyncio.run(service.index_paths(IndexPathsRequest(paths=[str(md_file)])))

        text, _metadata = asyncio.run(
            service.search_docs(SearchDocsRequest(query="Hello"))
        )
        assert text
        assert service._is_indexing is False

    def test_a_warning_level_does_not_refuse_the_write(self, tmp_path: Path) -> None:
        tracker = RevalidationTracker()
        tracker.record(
            mdq_service.MDQ_STORE_KEY, CapacityLevel.WARNING, integrity_ok=True
        )
        service = _fresh_service(tmp_path)
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n\nWorld")

        _text, summary = cast(
            "tuple[str, dict[str, Any]]",
            asyncio.run(
                service.refresh_index(
                    RefreshIndexRequest(paths=[str(md_file)]), capacity=tracker
                )
            ),
        )
        assert summary["indexed_count"] == 1
        # State is recorded under the `mtime:<path>` key, so the write ran through the writer.
        assert any(str(md_file) in key for key in _index_state_keys(service))

    def test_no_tracker_refuses_nothing(self, tmp_path: Path) -> None:
        """A process that does not pass the tracker keeps the previous behavior."""
        service = _fresh_service(tmp_path)
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n\nWorld")

        _text, summary = cast(
            "tuple[str, dict[str, Any]]",
            asyncio.run(
                service.refresh_index(RefreshIndexRequest(paths=[str(md_file)]))
            ),
        )
        assert summary["indexed_count"] == 1
