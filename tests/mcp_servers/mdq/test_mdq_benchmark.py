#!/usr/bin/env python3
"""tests/mcp_servers/mdq/test_mdq_benchmark.py

Measurement harness for `REQ-002` (`AC-2`): prints p50, p95, and p99 for search, grep,
index, refresh, and rebuild at the fixed levels of the three chosen dimensions, together with
the database size observed after each build. It asserts nothing: the thresholds are an owner
decision (plan UNK-02), so the module records observations and stays `characterization` until
the thresholds are agreed.

Run it outside xdist, where the plugin measures:

    uv run pytest tests/mcp_servers/mdq/test_mdq_benchmark.py -m benchmark -p no:randomly

Under `-n logical` the plugin disables itself and each call runs once, so every row reports
"not measured" and the module stays green; a passing test's captured output is not surfaced per
worker, so CI shows no report at all (plan UNK-07).
"""

from __future__ import annotations

import asyncio
import os
import statistics
from collections.abc import Callable, Coroutine
from pathlib import Path
from tempfile import mkstemp
from typing import Any

import pytest
from mcp_servers.mdq.mdq_models import (
    GrepDocsRequest,
    IndexPathsRequest,
    RefreshIndexRequest,
    SearchDocsRequest,
)
from mcp_servers.mdq.mdq_service import MdqService

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = [pytest.mark.characterization, pytest.mark.benchmark]

# The dimensions `AC-2` names. Database size is not a level here: it is the file size of the temp
# database after each build, reported with each row. One dimension is varied across its levels
# while the other two stay at the base level, so a row names one dimension rather than a
# combination of three.
BASE_CHUNK_COUNT = 50
BASE_CHUNK_LENGTH = 1000
BASE_CONCURRENCY = 1
CHUNK_COUNT_LEVELS = (5, 50, 200)
CHUNK_LENGTH_LEVELS = (200, 1000, 4000)
CONCURRENCY_LEVELS = (1, 8, 32)

# The token every chunk carries, so a read measurement reports a matched corpus rather than an
# empty result set.
TOKEN = "benchmarktoken"

LEVELS = (
    *(("chunk_count", level) for level in CHUNK_COUNT_LEVELS),
    *(("chunk_length", level) for level in CHUNK_LENGTH_LEVELS),
    *(("concurrency", level) for level in CONCURRENCY_LEVELS),
)
LEVEL_IDS = [f"{dimension}-{level}" for dimension, level in LEVELS]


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


def _settings(dimension: str, level: int) -> tuple[int, int, int]:
    """The (chunk count, chunk length, concurrency) a row measures."""
    count, length, concurrency = BASE_CHUNK_COUNT, BASE_CHUNK_LENGTH, BASE_CONCURRENCY
    if dimension == "chunk_count":
        count = level
    elif dimension == "chunk_length":
        length = level
    else:
        concurrency = level
    return count, length, concurrency


def _corpus(root: Path, chunk_count: int, chunk_length: int) -> list[str]:
    """Write `chunk_count` single-section markdown files whose chunks are about `chunk_length` characters.

    One heading per file means one chunk per file, so the chunk count is the file count, and no
    chunk reaches `max_chunk_chars` (10000), so nothing is split.
    """
    corpus = root / "corpus"
    corpus.mkdir()
    filler = "filler " * max(1, (chunk_length - len(TOKEN) - 1) // 6)
    paths: list[str] = []
    for index in range(chunk_count):
        file = corpus / f"doc-{index:03d}.md"
        file.write_text(
            f"# Section {index:03d}\n\n{TOKEN} {filler}\n", encoding="utf-8"
        )
        paths.append(str(file))
    return paths


def _calls(
    service: MdqService, paths: list[str]
) -> dict[str, Callable[[], Coroutine[Any, Any, object]]]:
    """The measured call for each operation, as awaitable factories.

    `rebuild` has no entry: `MdqService` has no rebuild call, so the rebuild row measures the FTS
    rebuild statement, which is the only rebuild mechanism the codebase has.
    """
    return {
        "search": lambda: service.search_docs(SearchDocsRequest(query=TOKEN, limit=10)),
        "grep": lambda: service.grep_docs(GrepDocsRequest(pattern=TOKEN)),
        "index": lambda: service.index_paths(IndexPathsRequest(paths=paths)),
        "refresh": lambda: service.refresh_index(RefreshIndexRequest(paths=paths)),
    }


def _rebuild(service: MdqService) -> None:
    """Run the FTS rebuild statement on the service's own connection conditions.

    The statement is the FTS5 special-command form, `INSERT INTO <table>(<table>) VALUES(...)`, as
    `scripts/agent/services/rag_maintenance_service.py:71` writes it; the form without `VALUES` is
    "incomplete input" to the SQLite driver.
    """
    conn = service._get_db_connection()
    try:
        conn.execute("INSERT INTO chunks_fts(chunks_fts) VALUES('rebuild')")
        conn.commit()
    finally:
        conn.close()


def _round_callable(
    service: MdqService, paths: list[str], operation: str, concurrency: int
) -> Callable[[], object]:
    """One measured round as a zero-argument callable.

    The benchmark fixture requires a synchronous callable, so the async service call is wrapped
    here rather than making the test async. A concurrency level is one round that runs
    `concurrency` tasks in a single `asyncio.gather` batch; the write operations serialize on the
    service's index lock, so a write level measures the batch as a caller sees it. `rebuild` has no
    awaitable call, so its level is `concurrency` statements run in sequence in one round, which is
    what a batch of writers does against one SQLite connection.
    """
    if operation == "rebuild":

        def rebuild_batch() -> None:
            for _ in range(concurrency):
                _rebuild(service)

        return rebuild_batch
    calls = _calls(service, paths)

    async def batch() -> object:
        return await asyncio.gather(*(calls[operation]() for _ in range(concurrency)))

    return lambda: asyncio.run(batch())


def _report(
    benchmark, operation: str, dimension: str, level: int, db_bytes: int
) -> None:
    """Print one row of the report.

    `benchmark.stats` is the plugin's `Metadata` only when the plugin measured: under xdist it is
    `None`, because the fixture ran the callable once without recording any round. The round data
    is the `Stats` on `Metadata.stats`; `sorted_data` is a property there, not a method, and `Stats`
    has no percentile, so p95 and p99 are computed from the raw round data.
    """
    metadata = benchmark.stats
    if metadata is None:
        print(
            f"{operation} | {dimension} | {level} | not measured | db={db_bytes} bytes"
        )
        return
    stats = metadata.stats
    data = list(stats.sorted_data)
    if len(data) < 2:
        print(
            f"{operation} | {dimension} | {level} | rounds={stats.rounds} | "
            f"not measured | db={db_bytes} bytes"
        )
        return
    quantiles = statistics.quantiles(data, n=100, method="inclusive")
    print(
        f"{operation} | {dimension} | {level} | rounds={stats.rounds} | "
        f"p50={quantiles[49] * 1000:.3f}ms p95={quantiles[94] * 1000:.3f}ms "
        f"p99={quantiles[98] * 1000:.3f}ms | db={db_bytes} bytes"
    )


def _measure(
    benchmark,
    service: MdqService,
    tmp_path: Path,
    operation: str,
    dimension: str,
    level: int,
) -> None:
    """Measure one operation at one level and print its row.

    The corpus build is not measured. For every operation except `index` the corpus is indexed
    once before the measurement, so a read row measures the read against an already-indexed
    corpus rather than the build; `refresh` is measured with `force=False` over that unchanged
    corpus, which is the incremental decision path with nothing pending.
    """
    count, length, concurrency = _settings(dimension, level)
    paths = _corpus(tmp_path, count, length)
    if operation != "index":
        asyncio.run(_calls(service, paths)["index"]())
    benchmark(_round_callable(service, paths, operation, concurrency))
    _report(
        benchmark, operation, dimension, level, Path(service.db_path).stat().st_size
    )


@pytest.mark.parametrize("dimension,level", LEVELS, ids=LEVEL_IDS)
def test_search(
    benchmark, service: MdqService, tmp_path: Path, dimension: str, level: int
) -> None:
    _measure(benchmark, service, tmp_path, "search", dimension, level)


@pytest.mark.parametrize("dimension,level", LEVELS, ids=LEVEL_IDS)
def test_grep(
    benchmark, service: MdqService, tmp_path: Path, dimension: str, level: int
) -> None:
    _measure(benchmark, service, tmp_path, "grep", dimension, level)


@pytest.mark.parametrize("dimension,level", LEVELS, ids=LEVEL_IDS)
def test_index(
    benchmark, service: MdqService, tmp_path: Path, dimension: str, level: int
) -> None:
    _measure(benchmark, service, tmp_path, "index", dimension, level)


@pytest.mark.parametrize("dimension,level", LEVELS, ids=LEVEL_IDS)
def test_refresh(
    benchmark, service: MdqService, tmp_path: Path, dimension: str, level: int
) -> None:
    _measure(benchmark, service, tmp_path, "refresh", dimension, level)


@pytest.mark.parametrize("dimension,level", LEVELS, ids=LEVEL_IDS)
def test_rebuild(
    benchmark, service: MdqService, tmp_path: Path, dimension: str, level: int
) -> None:
    _measure(benchmark, service, tmp_path, "rebuild", dimension, level)
