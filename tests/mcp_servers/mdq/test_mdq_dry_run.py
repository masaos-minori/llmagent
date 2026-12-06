#!/usr/bin/env python3
"""tests/mcp_servers/mdq/test_mdq_dry_run.py

The mdq dry-run contract (REQ-004, REQ-005, REQ-007): a decision-only call reports what it
would do without writing anything, still enforces authorization, and reports counts equal to the
counters the executed run reports for the same unchanged input (AC-2, AC-3).

The no-op group compares recorded state read through a separate connection before and after the
preview, rather than patching the writer away: patching would pass even if the preview path
reached a writer. Parity is asserted only with the filesystem and the recorded state unchanged
between the preview and the execution, per the plan's risk mitigation.
"""

from __future__ import annotations

import asyncio
import sqlite3
import time
import uuid
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import mcp_servers.dispatch as dispatch_mod
import pytest
from fastapi.testclient import TestClient
from mcp_servers.mdq import index_decision, mdq_server
from mcp_servers.mdq.mdq_models import (
    IndexPathsRequest,
    MdqAuthorizationError,
    RefreshIndexRequest,
)
from mcp_servers.mdq.mdq_service import MdqService
from shared.mcp_dedup import DedupStore, DedupStoreConfig

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS
from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.contract


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    server key as its `service` (Plan row 24, REQ-001). A side-effecting preview call is not
    refused at the boundary while the fixture is bound.
    """
    fixture = build_audit_fixture(service="mdq")
    previous = dispatch_mod.audit_client()
    dispatch_mod.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch_mod.configure_audit_client(previous)


@pytest.fixture()
def service(tmp_path: Path) -> MdqService:
    """MdqService over a scratch database under tmp_path, never against /opt/llm/."""
    svc = MdqService(make_startup(str(tmp_path / "mdq.sqlite")))
    svc._allowed_dirs = [str(tmp_path)]
    return svc


@pytest.fixture()
def md_file(tmp_path: Path) -> Path:
    f = tmp_path / "test.md"
    f.write_text("# Hello\n\nWorld")
    return f


def _read_state(service: MdqService) -> dict[str, str]:
    """index_state read through a separate connection, so the test does not depend on the
    service's own transaction."""
    conn = sqlite3.connect(service.db_path)
    try:
        return {
            str(row[0]): str(row[1])
            for row in conn.execute("SELECT key, value FROM index_state")
        }
    finally:
        conn.close()


def _read_documents(service: MdqService) -> list[str]:
    """document rows read through a separate connection, in a stable order."""
    conn = sqlite3.connect(service.db_path)
    try:
        return [
            str(row[0])
            for row in conn.execute(
                "SELECT source_path FROM documents ORDER BY source_path"
            )
        ]
    finally:
        conn.close()


def _planned_counts(record: Mapping[str, Any]) -> dict[str, Any]:
    """The counters a preview call reports, asserted to be the planned shape.

    The service returns either metadata shape, so the shape assertion is what makes a failure
    name a preview count rather than an executed count.
    """
    assert "planned_path_count" in record
    return dict(record)


def _executed_counts(record: Mapping[str, Any]) -> dict[str, Any]:
    """The counters an executed run reported, read through the same keys as the planned ones.

    Only the file-level keys are shared by both executed shapes, so the assertion is on one of
    them; the path-count comparison is made in the case whose shape carries it.
    """
    assert "discovered_file_count" in record
    return dict(record)


class TestPreviewWritesNothing:
    """A decision-only run counts what it would do and mutates nothing (REQ-004, AC-2)."""

    def test_preview_index_writes_no_document_or_state_row(
        self, service: MdqService, md_file: Path
    ) -> None:
        before_state = _read_state(service)
        before_documents = _read_documents(service)

        text, record = asyncio.run(
            service.index_paths(IndexPathsRequest(paths=[str(md_file)], dry_run=True))
        )
        planned = _planned_counts(record)

        assert planned["planned_add_count"] == 1
        assert "Planned counts, not executed" in text
        assert _read_state(service) == before_state
        assert _read_documents(service) == before_documents

    def test_preview_refresh_deletes_no_recorded_row(
        self, service: MdqService, md_file: Path
    ) -> None:
        asyncio.run(service.refresh_index(RefreshIndexRequest(paths=[str(md_file)])))
        before_state = _read_state(service)
        before_documents = _read_documents(service)
        md_file.unlink()

        # The directory is what the scan reads, so the recorded entry for the gone file is
        # the planned deletion.
        _, record = asyncio.run(
            service.refresh_index(
                RefreshIndexRequest(paths=[str(md_file.parent)], dry_run=True)
            )
        )
        planned = _planned_counts(record)

        assert planned["planned_delete_count"] == 1
        assert _read_state(service) == before_state
        assert _read_documents(service) == before_documents

    def test_preview_update_does_not_advance_the_recorded_state(
        self, service: MdqService, md_file: Path
    ) -> None:
        asyncio.run(service.refresh_index(RefreshIndexRequest(paths=[str(md_file)])))
        before_state = _read_state(service)
        time.sleep(0.05)
        md_file.write_text("# Hello\n\nWorld changed")

        _, record = asyncio.run(
            service.refresh_index(
                RefreshIndexRequest(paths=[str(md_file.parent)], dry_run=True)
            )
        )
        planned = _planned_counts(record)

        assert planned["planned_update_count"] == 1
        assert planned["planned_skip_count"] == 0
        assert _read_state(service) == before_state
        assert _read_documents(service) == [str(md_file)]

    def test_skip_label_counts_a_file_the_decision_would_not_write(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        empty = tmp_path / "empty.md"
        empty.write_text("")

        _, record = asyncio.run(
            service.index_paths(IndexPathsRequest(paths=[str(tmp_path)], dry_run=True))
        )
        planned = _planned_counts(record)

        assert planned["planned_discovered_count"] == 1
        assert planned["planned_skip_count"] == 1
        assert planned["planned_add_count"] == 0
        assert _read_state(service) == {}
        assert _read_documents(service) == []

    def test_warning_count_is_an_overlay_on_the_label_count(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        warned = tmp_path / "warn.md"
        warned.write_text("---\ntitle: [unclosed\n---\n\n# Heading\n\nbody\n")

        _, record = asyncio.run(
            service.index_paths(IndexPathsRequest(paths=[str(tmp_path)], dry_run=True))
        )
        planned = _planned_counts(record)

        # The closed status vocabulary counts this file as the write its status names, so the
        # warning is counted in addition to the label, not instead of it.
        assert planned["planned_add_count"] == 1
        assert planned["planned_warning_count"] == 1
        assert _read_state(service) == {}
        assert _read_documents(service) == []

    def test_path_skipped_before_a_file_is_read(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        missing = tmp_path / "missing.md"

        _, record = asyncio.run(
            service.index_paths(IndexPathsRequest(paths=[str(missing)], dry_run=True))
        )
        planned = _planned_counts(record)

        # A path skipped before any file was read has no file for a file-level counter to name,
        # so the planned record reports nothing for it.
        assert planned["planned_discovered_count"] == 0
        assert planned["planned_add_count"] == 0
        assert _read_state(service) == {}
        assert _read_documents(service) == []

    def test_one_directory_scan_failure_does_not_abort_the_preview(
        self, service: MdqService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        failing = tmp_path / "failing"
        working = tmp_path / "working"
        failing.mkdir()
        working.mkdir()
        (working / "a.md").write_text("# a\n\nbody")
        original = index_decision.iter_indexable_files

        def scan(svc: MdqService, directory: Path) -> list[Path]:
            if directory == failing:
                raise OSError("scan failed")
            return original(svc, directory)

        monkeypatch.setattr(index_decision, "iter_indexable_files", scan)

        _, record = asyncio.run(
            service.index_paths(
                IndexPathsRequest(paths=[str(failing), str(working)], dry_run=True)
            )
        )
        planned = _planned_counts(record)

        # The path that failed is not reported as a planned file, but the other path still plans.
        assert planned["planned_discovered_count"] == 1
        assert planned["planned_add_count"] == 1
        assert _read_state(service) == {}
        assert _read_documents(service) == []

    def test_refresh_deletion_scan_failure_does_not_abort_the_preview(
        self, service: MdqService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        failing = tmp_path / "failing"
        failing.mkdir()

        def scan(svc: MdqService, directory: Path) -> list[Path]:
            raise OSError("scan failed")

        monkeypatch.setattr(index_decision, "iter_indexable_files", scan)

        _, record = asyncio.run(
            service.refresh_index(
                RefreshIndexRequest(paths=[str(failing)], dry_run=True)
            )
        )
        planned = _planned_counts(record)

        assert planned["planned_delete_count"] == 0
        assert _read_state(service) == {}
        assert _read_documents(service) == []

    def test_one_decision_failure_does_not_abort_the_preview(
        self, service: MdqService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        failing = tmp_path / "failing.md"
        working = tmp_path / "working.md"
        failing.write_text("# failing\n\nbody")
        working.write_text("# working\n\nbody")
        original = index_decision.decide_file

        async def decide(
            svc: MdqService, conn: sqlite3.Connection, path: Path, **kwargs: Any
        ) -> index_decision.FileDecision:
            if path == failing:
                raise OSError("decision failed")
            return await original(svc, conn, path, **kwargs)

        monkeypatch.setattr(index_decision, "decide_file", decide)

        _, record = asyncio.run(
            service.index_paths(
                IndexPathsRequest(paths=[str(failing), str(working)], dry_run=True)
            )
        )
        planned = _planned_counts(record)

        # The failed decision is counted at the path level, which the record has no field for:
        # the file that raised produced no decision, so it is not a discovered file either,
        # and the record reports only the file that planned.
        assert planned["planned_path_count"] == 2
        assert planned["planned_discovered_count"] == 1
        assert planned["planned_add_count"] == 1
        assert planned["planned_failed_count"] == 0
        assert _read_state(service) == {}
        assert _read_documents(service) == []

    def test_decision_denial_aborts_the_preview_instead_of_counting_a_path(
        self, service: MdqService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        denied = tmp_path / "denied.md"
        denied.write_text("# denied\n\nbody")

        def decide(*args: Any, **kwargs: Any) -> index_decision.FileDecision:
            raise MdqAuthorizationError("denied during the decision")

        monkeypatch.setattr(index_decision, "decide_file", decide)

        with pytest.raises(MdqAuthorizationError):
            asyncio.run(
                service.index_paths(
                    IndexPathsRequest(paths=[str(denied)], dry_run=True)
                )
            )

        # No planned record is produced for an aborted run, as in execution.
        assert _read_state(service) == {}
        assert _read_documents(service) == []

    def test_failure_label_writes_nothing(
        self, service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        async def fail_parse(*args: Any, **kwargs: Any) -> Any:
            raise FileNotFoundError(f"No such file or directory: {md_file}")

        monkeypatch.setattr(index_decision, "parse_markdown", fail_parse)

        _, record = asyncio.run(
            service.index_paths(IndexPathsRequest(paths=[str(md_file)], dry_run=True))
        )
        planned = _planned_counts(record)

        assert planned["planned_failed_count"] == 1
        assert planned["planned_add_count"] == 0
        assert _read_state(service) == {}
        assert _read_documents(service) == []


class TestPreviewAuthorization:
    """A preview reports no decision for a path the caller cannot access (the security guard)."""

    def test_index_preview_denies_a_path_outside_allowed_dirs(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        outside = tmp_path.parent / "outside.md"
        outside.write_text("# Outside\n\nbody")

        with pytest.raises(MdqAuthorizationError):
            asyncio.run(
                service.index_paths(
                    IndexPathsRequest(paths=[str(outside)], dry_run=True)
                )
            )

        # The refusal is the output: no decision record is produced for a denied path.
        assert _read_state(service) == {}
        assert _read_documents(service) == []

    def test_refresh_preview_denies_a_path_outside_allowed_dirs(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        outside = tmp_path.parent / "outside.md"
        outside.write_text("# Outside\n\nbody")

        with pytest.raises(MdqAuthorizationError):
            asyncio.run(
                service.refresh_index(
                    RefreshIndexRequest(paths=[str(outside)], dry_run=True)
                )
            )

        assert _read_state(service) == {}
        assert _read_documents(service) == []


class TestPreviewAtTheDispatchBoundary:
    """A declared dry_run call resolves as preview and writes no ledger row (REQ-005)."""

    @pytest.fixture()
    def store(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> Iterator[DedupStore]:
        """Durable store over a per-test database, closed in teardown."""
        db_path = str(tmp_path / "mcp_dedup.sqlite")
        opened = DedupStore(db_path)
        monkeypatch.setattr(dispatch_mod, "_dedup_store", opened)
        monkeypatch.setattr(
            dispatch_mod, "_dedup_config", DedupStoreConfig(db_path=db_path)
        )
        monkeypatch.setattr(dispatch_mod, "_dedup_disabled", False)
        yield opened
        opened.close()

    @pytest.fixture()
    def client(
        self, monkeypatch: pytest.MonkeyPatch, service: MdqService
    ) -> Iterator[tuple[TestClient, MdqService]]:
        """The MDQ app with the service singleton replaced by the scratch service."""
        monkeypatch.setattr(mdq_server, "_service", service)
        with TestClient(mdq_server.app, headers=MCP_TEST_AUTH_HEADERS) as client:
            yield client, service

    def test_preview_call_reports_preview_and_writes_no_ledger_row(
        self,
        client: tuple[TestClient, MdqService],
        store: DedupStore,
        md_file: Path,
    ) -> None:
        http_client, service = client
        key = str(uuid.uuid4())
        response = http_client.post(
            "/v1/call_tool",
            json={
                "name": "index_paths",
                "args": {"paths": [str(md_file)], "dry_run": True},
            },
            headers={"x-idempotency-key": key},
        )
        response.raise_for_status()
        body = response.json()

        assert body["execution_mode"] == "preview"
        assert body["side_effect_applied"] is False
        assert body["dedup_state"] == ""
        assert "Planned counts, not executed" in body["result"]
        assert store.get_execution(key) is None
        assert _read_state(service) == {}
        assert _read_documents(service) == []


class TestPreviewExecutionParity:
    """The planned counts equal the executed counters for the same unchanged input (AC-3)."""

    def _parity(self, planned: Mapping[str, Any], executed: Mapping[str, Any]) -> None:
        """Compare one planned record with the counters the executed run reported.

        These are the counters both executed shapes carry; the requested-path count is compared
        in the case whose shape reports it.
        """
        assert planned["planned_discovered_count"] == executed["discovered_file_count"]
        assert (
            planned["planned_add_count"] + planned["planned_update_count"]
            == executed["committed_file_count"]
        )
        assert planned["planned_skip_count"] == executed["skipped_file_count"]
        assert planned["planned_failed_count"] == executed["failed_file_count"]

    def test_single_file_counts_match_after_execution(
        self, service: MdqService, md_file: Path
    ) -> None:
        _, record = asyncio.run(
            service.index_paths(IndexPathsRequest(paths=[str(md_file)], dry_run=True))
        )
        planned = _planned_counts(record)
        _, record = asyncio.run(
            service.index_paths(IndexPathsRequest(paths=[str(md_file)]))
        )
        executed = _executed_counts(record)

        assert planned["planned_path_count"] == executed["input_path_count"] == 1
        self._parity(planned, executed)

    def test_directory_counts_name_files_not_paths(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        for name in ("a.md", "b.md", "c.md"):
            (tmp_path / name).write_text(f"# {name}\n\nbody")

        _, record = asyncio.run(
            service.index_paths(IndexPathsRequest(paths=[str(tmp_path)], dry_run=True))
        )
        planned = _planned_counts(record)
        _, record = asyncio.run(
            service.index_paths(IndexPathsRequest(paths=[str(tmp_path)]))
        )
        executed = _executed_counts(record)

        # One requested path, three discovered files: the counts describe files.
        assert planned["planned_path_count"] == 1
        assert planned["planned_discovered_count"] == 3
        assert planned["planned_add_count"] == 3
        self._parity(planned, executed)

    def test_large_path_list_counts_and_sample_match(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        paths = []
        for i in range(30):
            f = tmp_path / f"{i}.md"
            f.write_text(f"# {i}\n\nbody")
            paths.append(str(f))

        _, record = asyncio.run(
            service.index_paths(IndexPathsRequest(paths=paths, dry_run=True))
        )
        planned = _planned_counts(record)
        _, record = asyncio.run(service.index_paths(IndexPathsRequest(paths=paths)))
        executed = _executed_counts(record)

        assert planned["planned_path_count"] == 30
        assert planned["planned_discovered_count"] == 30
        # The representative sample is bounded, so the display layer can show it.
        assert len(planned["representative_paths"]) == 10
        self._parity(planned, executed)

    def test_refresh_parity_after_a_change_and_a_deletion(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        kept = tmp_path / "kept.md"
        changed = tmp_path / "changed.md"
        gone = tmp_path / "gone.md"
        for f in (kept, changed, gone):
            f.write_text(f"# {f.stem}\n\nbody")

        asyncio.run(service.refresh_index(RefreshIndexRequest(paths=[str(tmp_path)])))
        time.sleep(0.05)
        changed.write_text("# changed\n\nbody changed")
        gone.unlink()

        _, record = asyncio.run(
            service.refresh_index(
                RefreshIndexRequest(paths=[str(tmp_path)], dry_run=True)
            )
        )
        planned = _planned_counts(record)
        _, record = asyncio.run(
            service.refresh_index(RefreshIndexRequest(paths=[str(tmp_path)]))
        )
        executed = _executed_counts(record)

        self._parity(planned, executed)

        # A refresh reports the gone file under its own delete counter, so the delete comparison
        # is separate from the parity helper.
        assert planned["planned_delete_count"] == executed["deleted_count"] == 1
        assert (
            planned["planned_discovered_count"]
            == executed["discovered_file_count"]
            == 2
        )
