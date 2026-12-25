#!/usr/bin/env python3
"""grep_docs matching is bounded in time and runs off the event loop.

Source: issues/done/20261226-010724_mdqgrep001_bound-grep-docs-regex.md (REQ-001, REQ-002).
"""

from __future__ import annotations

import asyncio
import multiprocessing
import re
import time
from pathlib import Path

import pytest
from mcp_servers.mdq.db_grep import grep_docs
from mcp_servers.mdq.mdq_error_codes import TIMEOUT, code_for_exception
from mcp_servers.mdq.mdq_models import (
    GrepDocsRequest,
    IndexPathsRequest,
    MdqConsistencyError,
)
from mcp_servers.mdq.mdq_service import MdqService

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.contract

# Catastrophic backtracking: several seconds for this length, far beyond the 1 s bound.
BACKTRACKING_PATTERN = "(a+)+$"
BACKTRACKING_LINE = "a" * 26 + "!"


@pytest.fixture
def service(tmp_path: Path) -> MdqService:
    svc = MdqService(make_startup(str(tmp_path / "mdq.sqlite")))
    svc._allowed_dirs = [str(tmp_path)]
    svc.search_timeout_sec = 1
    return svc


async def _index(service: MdqService, tmp_path: Path, content: str) -> str:
    path = tmp_path / "doc.md"
    path.write_text(f"# Title\n\n{content}\n", encoding="utf-8")
    await service.index_paths(IndexPathsRequest(paths=[str(path)]))
    return str(path.resolve())


class TestGrepBound:
    async def test_backtracking_pattern_returns_the_timeout_code(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        await _index(service, tmp_path, BACKTRACKING_LINE)
        started = time.monotonic()

        with pytest.raises(MdqConsistencyError) as excinfo:
            await service.grep_docs(GrepDocsRequest(pattern=BACKTRACKING_PATTERN))

        assert code_for_exception(excinfo.value) == TIMEOUT
        assert time.monotonic() - started < 5
        assert multiprocessing.active_children() == []

    async def test_event_loop_runs_during_the_match(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        await _index(service, tmp_path, BACKTRACKING_LINE)
        ticks = 0

        async def tick() -> None:
            nonlocal ticks
            while True:
                await asyncio.sleep(0.02)
                ticks += 1

        ticker = asyncio.create_task(tick())
        try:
            with pytest.raises(MdqConsistencyError):
                await service.grep_docs(GrepDocsRequest(pattern=BACKTRACKING_PATTERN))
        finally:
            ticker.cancel()

        assert ticks >= 10

    async def test_result_matches_the_in_process_matcher(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        indexed = await _index(service, tmp_path, "before\nneedle one\nneedle two")
        conn = service._get_db_connection()
        try:
            expected = grep_docs(
                conn,
                re.compile("needle"),
                [indexed],
                service.max_grep_matches,
                service.max_chars_per_match,
                service.context_before,
                service.context_after,
                max_file_bytes=service.max_file_bytes,
            )
        finally:
            conn.close()

        actual_text, actual_metadata = await service.grep_docs(
            GrepDocsRequest(pattern="needle")
        )

        assert actual_text == expected[0]
        assert actual_metadata["match_count"] == expected[1]["match_count"] == 2
