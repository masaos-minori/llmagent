"""tests/test_mdq_audit.py

Regression tests for mdq_server.py's structured audit-detail block. Verifies
that audit `detail`/`error_type` fields are sourced from the metadata each
`MdqService` method now returns (search_docs, index_paths, refresh_index,
grep_docs) rather than inferred by parsing the tool's formatted output text. The
capacity level is supplied by this file's own seam fixture rather than read from the
process-global sampler, so no test here classifies a host measurement (REQ-002); the
added pin states that explicitly (REQ-004).
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import os
import shutil
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from tempfile import mkstemp
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
import mcp_servers.mdq.mdq_server as mdq_server_module
import pytest
from mcp_servers import dispatch
from mcp_servers.audit import hash_query_value, path_identifier
from mcp_servers.mdq.indexer import index_paths
from mcp_servers.mdq.mdq_models import IndexPathsRequest
from mcp_servers.mdq.mdq_service import MdqService
from shared.capacity_metrics import CapacityLevel, RevalidationTracker

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS
from tests.mcp_servers.mdq._startup import make_startup

# The host condition the pin supplies: free disk below the critical gate
# `config/mdq_mcp_server.toml:37` declares (5000 MB), the severity that produced the
# reported refusal. Only the pin's patched `disk_usage` returns it, so no assertion in
# this file depends on the host filesystem.
_CRITICAL_HOST_FREE_MB = 4_000
_BYTES_PER_MB = 1024 * 1024


class _SeamSampler:
    """The capacity input this file's tests read, with no measurement (REQ-002).

    `refresh()` performs no measurement, so a handler call cannot record a level from a host
    reading inside the freshness window (`scripts/mcp_servers/mdq/mdq_capacity.py:80-81`).
    `tracker` is this test's own tracker, pinned `ok` for store `mdq` through `record()`, which
    records the supplied level directly on a fresh tracker
    (`scripts/shared/capacity_metrics.py:237`). Built per test, never reused.
    """

    def __init__(self) -> None:
        self._tracker = RevalidationTracker()
        # Store key `mdq` (`scripts/mcp_servers/mdq/mdq_capacity.py:34`).
        self._tracker.record("mdq", CapacityLevel.OK, True)

    @property
    def tracker(self) -> RevalidationTracker:
        return self._tracker

    def refresh(self) -> None:
        """No measurement: the level stays the one this test supplied."""


@pytest.fixture(autouse=True)
def capacity_seam() -> Iterator[None]:
    """Replace the process-global sampler for the duration of each test (REQ-002).

    The guarded write handlers read only `refresh()` and `tracker`
    (`scripts/mcp_servers/mdq/mdq_server.py:290`, `:302`), so the stand-in is the whole seam. The
    module attribute is restored after the test, so no capacity state crosses tests inside a worker.
    """
    with patch.object(mdq_server_module, "_capacity", _SeamSampler()):
        yield


def _critical_host_free_disk() -> SimpleNamespace:
    """The patched `shutil.disk_usage` reading a host below the critical gate would report."""
    return SimpleNamespace(
        total=0,
        free=_CRITICAL_HOST_FREE_MB * _BYTES_PER_MB,
        used=0,
    )


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    server key as its `service` (Plan row 24, REQ-001). The retired logger capture is the
    recorded event list, so an assertion reads the contract event through the fixture.
    """
    fixture = build_audit_fixture(service="mdq")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


# ── fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture
def service(tmp_path: Path) -> MdqService:
    """MdqService with a temp DB path and tmp_path in allowed_dirs."""
    fd, db = mkstemp(suffix=".db", dir=str(tmp_path))
    try:
        svc = MdqService(make_startup(db))
        svc._allowed_dirs = [str(tmp_path)]
        return svc
    finally:
        os.close(fd)


@pytest.fixture
def md_file(tmp_path: Path) -> Path:
    """A temporary Markdown file with a real heading/section."""
    f = tmp_path / "test.md"
    f.write_text("# Title\n\nContent here.", encoding="utf-8")
    return f


@pytest.fixture
def client() -> httpx.Client:
    """A sync TestClient-equivalent over the mdq FastAPI app."""
    from fastapi.testclient import TestClient

    return TestClient(mdq_server_module.app, headers=MCP_TEST_AUTH_HEADERS)


# ── search_docs ───────────────────────────────────────────────────────────────


class TestSearchDocsAudit:
    def test_result_count_matches_indexed_content(
        self,
        service: MdqService,
        md_file: Path,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(md_file)])))
        response = client.post(
            "/v1/call_tool", json={"name": "search_docs", "args": {"query": "Content"}}
        )
        assert response.status_code == 200
        detail = _only_record(persisted_records)["details_json"]
        assert detail["result_count"] == "1"
        assert detail["shown_count"] == "1"

    def test_truncated_flag_present_when_results_truncated(
        self,
        service: MdqService,
        tmp_path: Path,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        for i in range(5):
            f = tmp_path / f"doc{i}.md"
            f.write_text(f"# Section {i}\n\nKeyword content here.", encoding="utf-8")
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(tmp_path)])))
        service.max_results_limit = 2
        response = client.post(
            "/v1/call_tool", json={"name": "search_docs", "args": {"query": "Keyword"}}
        )
        assert response.status_code == 200
        detail = _only_record(persisted_records)["details_json"]
        assert detail["truncated"] == "true"


# ── index_paths ───────────────────────────────────────────────────────────────


class TestIndexPathsAudit:
    def test_mixed_scenario_counts(
        self,
        service: MdqService,
        tmp_path: Path,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        valid_md = tmp_path / "valid.md"
        valid_md.write_text("# Title\n\nBody.", encoding="utf-8")
        nonexistent = tmp_path / "ghost.md"
        non_md = tmp_path / "notes.txt"
        non_md.write_text("plain text", encoding="utf-8")

        response = client.post(
            "/v1/call_tool",
            json={
                "name": "index_paths",
                "args": {"paths": [str(valid_md), str(nonexistent), str(non_md)]},
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert response.status_code == 200
        detail = _only_record(persisted_records)["details_json"]
        assert detail["indexed_count"] == "1"
        assert detail["skipped_count"] == "2"
        assert detail["failed_count"] == "0"

    def test_host_disk_condition_does_not_change_the_write_counts(
        self,
        service: MdqService,
        tmp_path: Path,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        """REQ-004: the asserted counts are the shape the pinned level allows, not a host reading.

        The supplied reading would classify `critical` through the real sampler and refuse the write
        before the audit detail is built (`scripts/mcp_servers/mdq/mdq_service.py:158-176`), so this
        test is red when the seam is absent; with the seam the write completes and the persisted
        detail carries the counts as `test_mixed_scenario_counts` reads them.
        """
        valid_md = tmp_path / "valid.md"
        valid_md.write_text("# Title\n\nBody.", encoding="utf-8")

        with patch.object(
            shutil, "disk_usage", return_value=_critical_host_free_disk()
        ):
            response = client.post(
                "/v1/call_tool",
                json={"name": "index_paths", "args": {"paths": [str(valid_md)]}},
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
        assert response.status_code == 200
        detail = _only_record(persisted_records)["details_json"]
        assert detail["indexed_count"] == "1"
        assert detail["skipped_count"] == "0"
        assert detail["failed_count"] == "0"


# ── refresh_index ─────────────────────────────────────────────────────────────


class TestRefreshIndexAudit:
    def test_detail_reports_refresh_summary_counts(
        self,
        service: MdqService,
        md_file: Path,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        response = client.post(
            "/v1/call_tool",
            json={"name": "refresh_index", "args": {"paths": [str(md_file)]}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert response.status_code == 200
        detail = _only_record(persisted_records)["details_json"]
        assert detail["indexed_count"] == "1"
        assert detail["skipped_count"] == "0"
        assert detail["deleted_count"] == "0"
        assert detail["failed_count"] == "0"


# ── grep_docs ─────────────────────────────────────────────────────────────────


class TestGrepDocsAudit:
    def test_match_count_matches_real_matches(
        self,
        service: MdqService,
        tmp_path: Path,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        f = tmp_path / "grep_target.md"
        f.write_text("# Title\n\nfind_me_pattern content.", encoding="utf-8")
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(f)])))

        response = client.post(
            "/v1/call_tool",
            json={"name": "grep_docs", "args": {"pattern": "find_me_pattern"}},
        )
        assert response.status_code == 200
        detail = _only_record(persisted_records)["details_json"]
        assert detail["match_count"] == "1"

    def test_truncated_flag_present_when_matches_capped(
        self,
        service: MdqService,
        tmp_path: Path,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        for i in range(5):
            f = tmp_path / f"g{i}.md"
            f.write_text(f"# G{i}\n\nfind_me content.", encoding="utf-8")
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(tmp_path)])))
        service.max_grep_matches = 2

        response = client.post(
            "/v1/call_tool",
            json={"name": "grep_docs", "args": {"pattern": "find_me"}},
        )
        assert response.status_code == 200
        detail = _only_record(persisted_records)["details_json"]
        assert detail["truncated"] == "true"


# ── error paths ───────────────────────────────────────────────────────────────


class TestAuthorizationErrorAudit:
    def test_error_type_used_not_embedded_in_detail(
        self,
        service: MdqService,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        response = client.post(
            "/v1/call_tool",
            json={"name": "outline", "args": {"path": "/etc/passwd"}},
        )
        assert response.status_code == 200
        record = _only_record(persisted_records)
        assert record["error_code"] == "authorization_error"
        assert "error_kind" not in record["details_json"]


class TestValidationErrorAudit:
    def test_error_type_used_not_embedded_in_detail(
        self,
        service: MdqService,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        service.enable_grep = False
        response = client.post(
            "/v1/call_tool",
            json={"name": "grep_docs", "args": {"pattern": "test"}},
        )
        assert response.status_code == 200
        record = _only_record(persisted_records)
        # Step 3b correction (20261128): the availability gate refuses `grep_docs` before the
        # service runs, so the record names the refusal by code rather than the exception class
        # or the class-derived name.
        assert record["error_code"] == "tool_disabled"
        assert record["outcome"] == "rejected"
        assert "error_kind" not in record["details_json"]


# ── core regression: audit detail independent of output text wording ─────────


class TestAuditDetailIndependentOfOutputText:
    def test_result_count_sourced_from_metadata_not_text(
        self,
        service: MdqService,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Rephrasing search_docs()'s output text must not change the audit
        detail's result_count — it must come from the returned metadata, not
        from parsing the (deliberately numberless) text."""
        rephrased_text = "completely rephrased wording with no numbers"
        metadata = {
            "query_preview": "Content",
            "result_count": 1,
            "shown_count": 1,
            "truncated": False,
            "total_count": 1,
            "duration_ms": 5.0,
        }
        monkeypatch.setattr(
            service,
            "search_docs",
            AsyncMock(return_value=(rephrased_text, metadata)),
        )

        response = client.post(
            "/v1/call_tool", json={"name": "search_docs", "args": {"query": "Content"}}
        )
        assert response.status_code == 200
        assert response.json()["result"] == rephrased_text
        detail = _only_record(persisted_records)["details_json"]
        assert detail["result_count"] == "1"
        assert detail["shown_count"] == "1"


# ── concurrency isolation ─────────────────────────────────────────────────────


class TestConcurrentAuditIsolation:
    def test_concurrent_requests_do_not_leak_metadata(
        self,
        service: MdqService,
        tmp_path: Path,
        persisted_records: Callable[[], list[dict[str, object]]],
    ) -> None:
        """Two concurrent search_docs calls with different queries and
        different expected result counts must each produce an audit record
        matching their own request, not the other's — regression guard
        against the mdq-local ContextVar metadata side-channel leaking
        across requests."""
        alpha_dir = tmp_path / "alpha"
        alpha_dir.mkdir()
        for i in range(2):
            (alpha_dir / f"a{i}.md").write_text(
                f"# Alpha {i}\n\nAlphaKeyword content.", encoding="utf-8"
            )
        beta_dir = tmp_path / "beta"
        beta_dir.mkdir()
        for i in range(4):
            (beta_dir / f"b{i}.md").write_text(
                f"# Beta {i}\n\nBetaKeyword content.", encoding="utf-8"
            )
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(tmp_path)])))

        async def _run_both() -> tuple[httpx.Response, httpx.Response]:
            transport = httpx.ASGITransport(app=mdq_server_module.app)
            async with httpx.AsyncClient(
                transport=transport,
                base_url="http://test",
                headers=MCP_TEST_AUTH_HEADERS,
            ) as ac:
                return await asyncio.gather(
                    ac.post(
                        "/v1/call_tool",
                        json={
                            "name": "search_docs",
                            "args": {"query": "AlphaKeyword"},
                        },
                    ),
                    ac.post(
                        "/v1/call_tool",
                        json={"name": "search_docs", "args": {"query": "BetaKeyword"}},
                    ),
                )

        responses = asyncio.run(_run_both())
        assert all(r.status_code == 200 for r in responses)

        # Step 3b correction (20261128): the target is hashed by seq 03, so the calls are
        # selected by the hashed form of each query. Selecting by the raw query would fail
        # for the reason this file guards against, not for the reason this test checks.
        alpha_calls = [
            c
            for c in persisted_records()
            if hash_query_value("AlphaKeyword") in c["target_id"]
        ]
        beta_calls = [
            c
            for c in persisted_records()
            if hash_query_value("BetaKeyword") in c["target_id"]
        ]
        assert len(alpha_calls) == 1
        assert len(beta_calls) == 1
        assert alpha_calls[0]["details_json"]["result_count"] == "2"
        assert beta_calls[0]["details_json"]["result_count"] == "4"


# ── MdqMCPServer.dispatch() ────────────────────────────────────────────────────


class TestMdqMCPServerDispatch:
    def test_dispatch_returns_plain_dispatch_result(
        self, service: MdqService, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """MdqMCPServer.dispatch() must keep the MCPServer base class contract
        (a plain DispatchResult), never leaking the mdq-local
        MdqDispatchResult/metadata wrapper through the base-class interface."""
        from mcp_servers.dispatch import DispatchResult
        from mcp_servers.mdq.mdq_server import MdqMCPServer

        monkeypatch.setattr(mdq_server_module, "_service", service)
        server = MdqMCPServer()
        result = asyncio.run(server.dispatch("stats", {}))
        assert type(result) is DispatchResult
        assert result.is_error is False
        assert "Documents:" in result.output


# ── redaction (AC-4): no raw value reaches a persisted record ───────────────────

CUSTOMER_NAME = "Acme-Corp"
SECRET_VALUE = "sk-live-9f2c1a7b4d8e"
OUTSIDE_ROOT = "/etc/passwd"


@pytest.fixture
def persisted_records(
    monkeypatch: pytest.MonkeyPatch, service: MdqService
) -> Callable[[], list[dict[str, str]]]:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    server key as its `service` (Plan row 24, REQ-001). The retired logger capture is the
    recorded event list, so an assertion reads the contract event through the fixture.
    """
    fixture = build_audit_fixture(service="mdq")
    monkeypatch.setattr(dispatch, "_audit_client", fixture.client)
    monkeypatch.setattr(mdq_server_module, "_service", service)

    def records() -> list[dict[str, str]]:
        return [dataclasses.asdict(event) for event in fixture.events]

    return records


def _only_record(
    records: Callable[[], list[dict[str, object]]],
) -> dict[str, object]:
    """AC-3: one authenticated call writes exactly one record."""
    emitted = records()
    assert len(emitted) == 1, "one authenticated call must write exactly one record"
    return emitted[0]


class TestRedactedTargets:
    """AC-4: the persisted record holds a hashed or root-relative value, never the raw one."""

    def test_query_value_is_persisted_as_a_hash(
        self,
        service: MdqService,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        query = f"{CUSTOMER_NAME} {SECRET_VALUE}"
        client.post(
            "/v1/call_tool", json={"name": "search_docs", "args": {"query": query}}
        )

        record = _only_record(persisted_records)
        assert record["target_id"] == hash_query_value(query)
        persisted = json.dumps(record)
        assert CUSTOMER_NAME not in persisted
        assert SECRET_VALUE not in persisted

    def test_regex_pattern_is_persisted_as_a_hash(
        self,
        service: MdqService,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        pattern = f"{SECRET_VALUE}.*{CUSTOMER_NAME}"
        client.post(
            "/v1/call_tool", json={"name": "grep_docs", "args": {"pattern": pattern}}
        )

        record = _only_record(persisted_records)
        assert record["target_id"] == hash_query_value(pattern)
        persisted = json.dumps(record)
        assert SECRET_VALUE not in persisted
        assert CUSTOMER_NAME not in persisted

    def test_path_inside_an_authorized_root_is_a_root_relative_identifier(
        self,
        service: MdqService,
        md_file: Path,
        tmp_path: Path,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        client.post(
            "/v1/call_tool",
            json={"name": "index_paths", "args": {"paths": [str(md_file)]}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )

        record = _only_record(persisted_records)
        assert record["target_id"] == path_identifier(str(md_file), [str(tmp_path)])
        assert str(tmp_path) not in json.dumps(record), (
            "the absolute root is persisted, so the record still exposes an absolute path"
        )

    def test_path_outside_an_authorized_root_is_hashed(
        self,
        service: MdqService,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        client.post(
            "/v1/call_tool", json={"name": "outline", "args": {"path": OUTSIDE_ROOT}}
        )

        record = _only_record(persisted_records)
        assert record["target_id"] == path_identifier(
            OUTSIDE_ROOT, [str(service.allowed_dirs[0])]
        )
        assert OUTSIDE_ROOT not in json.dumps(record)

    def test_chunk_id_is_persisted_as_a_hash(
        self,
        service: MdqService,
        persisted_records: Callable[[], list[dict[str, object]]],
        client: httpx.Client,
    ) -> None:
        chunk_id = SECRET_VALUE + "-chunk"
        client.post(
            "/v1/call_tool", json={"name": "get_chunk", "args": {"chunk_id": chunk_id}}
        )

        record = _only_record(persisted_records)
        assert record["target_id"] == hash_query_value(chunk_id)
        assert chunk_id not in json.dumps(record)
