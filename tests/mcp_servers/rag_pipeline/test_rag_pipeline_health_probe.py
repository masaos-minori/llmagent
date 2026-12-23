"""tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py

Bounded readiness probes of rag-pipeline-mcp: the embedding and LLM endpoints, the RAG
database (readable, required tables) and the sqlite-vec extension load. Every result is a
fixed state string that carries no path or host.
"""

from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path
from typing import Any

import httpx
import pytest
from db.schema_sql import build_rag_schema_sql
from mcp_servers.rag_pipeline import rag_pipeline_health_probe as probe
from shared.vector_validation import get_embedding_dims

_VEC_SO = "/opt/llm/sqlite-vec/vec0.so"
_NEEDS_VEC = pytest.mark.skipif(
    not Path(_VEC_SO).exists(), reason="sqlite-vec extension is not installed"
)


class _Caller:
    def __init__(self, status: int = 200, error: Exception | None = None) -> None:
        self.status = status
        self.error = error
        self.calls: list[str] = []

    async def get(self, url: str, timeout: float) -> Any:
        self.calls.append(url)
        if self.error is not None:
            raise self.error
        return httpx.Response(self.status)


class _Hanging:
    async def get(self, url: str, timeout: float) -> Any:
        await asyncio.sleep(30)


@pytest.fixture(autouse=True)
def _clean_cache() -> None:
    probe.reset_cache()


class TestEndpointProbes:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "fn", [probe.probe_embed_reachable, probe.probe_llm_reachable]
    )
    async def test_reachable_unreachable_and_bound(self, fn: Any) -> None:
        assert await fn("http://h.invalid:1", caller=_Caller(200)) == "reachable"
        probe.reset_cache()
        assert await fn("http://h.invalid:1", caller=_Caller(503)) == "unreachable"
        probe.reset_cache()
        assert (
            await fn(
                "http://h.invalid:1", caller=_Caller(error=httpx.ConnectError("x"))
            )
            == "unreachable"
        )
        probe.reset_cache()
        assert (
            await fn("http://h.invalid:1", caller=_Hanging(), timeout=0.05)
            == "unreachable"
        )

    @pytest.mark.asyncio
    async def test_a_fresh_result_is_cached(self) -> None:
        caller = _Caller(200)
        await probe.probe_llm_reachable("http://h.invalid:1", caller=caller)
        await probe.probe_llm_reachable("http://h.invalid:1", caller=caller)
        assert len(caller.calls) == 1


def _make_db(path: Path, ddl: str) -> None:
    conn = sqlite3.connect(path)
    conn.executescript(ddl)
    conn.commit()
    conn.close()


class TestRagDbProbe:
    def test_required_tables_come_from_the_canonical_ddl(self) -> None:
        assert {"documents", "chunks", "chunks_fts", "chunks_vec"} <= set(
            probe.REQUIRED_RAG_TABLES
        )

    @pytest.mark.asyncio
    async def test_unreadable_path(self, tmp_path: Path) -> None:
        state = await probe.probe_rag_db(str(tmp_path / "absent.sqlite"), _VEC_SO)
        assert state in {probe.STATE_UNREADABLE, probe.STATE_LOAD_FAILED}

    @pytest.mark.asyncio
    async def test_extension_that_cannot_load(self, tmp_path: Path) -> None:
        db = tmp_path / "rag.sqlite"
        _make_db(db, "CREATE TABLE documents (doc_id INTEGER);")
        state = await probe.probe_rag_db(str(db), "/nonexistent/vec0.so")
        assert state == probe.STATE_LOAD_FAILED

    @_NEEDS_VEC
    @pytest.mark.asyncio
    async def test_complete_database_is_ok(self, tmp_path: Path) -> None:
        db = tmp_path / "rag.sqlite"
        conn = sqlite3.connect(db)
        conn.enable_load_extension(True)
        conn.load_extension(_VEC_SO)
        conn.executescript(build_rag_schema_sql(get_embedding_dims()))
        conn.commit()
        conn.close()
        assert await probe.probe_rag_db(str(db), _VEC_SO) == probe.STATE_OK

    @_NEEDS_VEC
    @pytest.mark.asyncio
    async def test_missing_table_is_reported(self, tmp_path: Path) -> None:
        db = tmp_path / "rag.sqlite"
        _make_db(db, "CREATE TABLE documents (doc_id INTEGER);")
        assert await probe.probe_rag_db(str(db), _VEC_SO) == probe.STATE_MISSING_TABLE

    @pytest.mark.asyncio
    async def test_results_carry_no_path(self, tmp_path: Path) -> None:
        db = tmp_path / "secret-dir" / "rag.sqlite"
        for state in (
            await probe.probe_rag_db(str(db), "/secret/ext/vec0.so"),
            await probe.probe_rag_db(
                str(tmp_path / "x.sqlite"), "/secret/ext/vec0.so", timeout=0.0001
            ),
        ):
            assert "secret" not in state
            assert state in {
                probe.STATE_OK,
                probe.STATE_UNREADABLE,
                probe.STATE_MISSING_TABLE,
                probe.STATE_LOAD_FAILED,
            }

    def test_ddl_builder_is_the_source_of_the_table_set(self) -> None:
        ddl = build_rag_schema_sql(get_embedding_dims())
        for name in probe.REQUIRED_RAG_TABLES:
            assert name in ddl
