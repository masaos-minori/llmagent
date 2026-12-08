#!/usr/bin/env python3
"""scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py — bounded readiness probes

Probes for the dependencies rag-pipeline-mcp's /health needs: the embedding service
(embed_url), the LLM service (llm_url, only when a stage that uses it is enabled), the RAG
database (readable, required tables present) and the sqlite-vec extension (actually loaded).
Every result is a fixed state string; no path, host or token is ever returned or logged.

Held in its own module rather than in rag_pipeline_server.py so the HTTP transport, the timeout
budget, and the short-TTL cache are testable without the FastAPI application, and so the server
module stays under the module-size gate.

Dependency direction: rag_pipeline_server -> rag_pipeline_health_probe
"""

from __future__ import annotations

import asyncio
import re
import sqlite3
import time
from typing import Any, Final

import httpx
from db.schema_sql import build_rag_schema_sql
from db.store_protocols import get_embedding_dims

PROBE_TIMEOUT_SECONDS: Final[float] = 2.0
CACHE_TTL_SECONDS: Final[float] = 5.0

STATE_REACHABLE: Final[str] = "reachable"
STATE_UNREACHABLE: Final[str] = "unreachable"
STATE_OK: Final[str] = "ok"
STATE_UNREADABLE: Final[str] = "unreadable"
STATE_MISSING_TABLE: Final[str] = "missing_table"
STATE_LOAD_FAILED: Final[str] = "load_failed"

_CREATE_TABLE_RE = re.compile(
    r"CREATE\s+(?:VIRTUAL\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)", re.IGNORECASE
)

# Tables the RAG search path needs, taken from the canonical DDL rather than a second list.
REQUIRED_RAG_TABLES: Final[tuple[str, ...]] = tuple(
    _CREATE_TABLE_RE.findall(build_rag_schema_sql(get_embedding_dims()))
)

# Keyed by the embed base URL; value is (state, monotonic time the state was recorded).
_CACHE: dict[str, tuple[str, float]] = {}


def reset_cache() -> None:
    """Drop every cached probe result."""
    _CACHE.clear()


def _health_url(base: str) -> str:
    return f"{base}/health"


async def _get(caller: Any, url: str, timeout: float) -> int:
    # A stub or hung transport may ignore the timeout argument, so the budget is
    # enforced here as well and not left to the HTTP client alone.
    if caller is not None:
        resp = await asyncio.wait_for(caller.get(url, timeout=timeout), timeout)
        return int(resp.status_code)
    async with httpx.AsyncClient() as client:
        resp = await asyncio.wait_for(client.get(url, timeout=timeout), timeout)
        return int(resp.status_code)


async def _run_probe(base: str, caller: Any, timeout: float) -> str:
    try:
        status = await _get(caller, _health_url(base), timeout)
    except (httpx.HTTPError, OSError, TimeoutError):
        return STATE_UNREACHABLE
    return STATE_REACHABLE if status == httpx.codes.OK else STATE_UNREACHABLE


async def probe_embed_reachable(
    embed_url: str,
    *,
    caller: Any = None,
    timeout: float = PROBE_TIMEOUT_SECONDS,
) -> str:
    """Return "reachable" when GET <embed_url>/health answers 200, else "unreachable".

    A transport error, a timeout, or a non-200 answer all resolve to "unreachable"; the
    function never raises for them. A result younger than CACHE_TTL_SECONDS is returned
    without issuing a request. caller is an object with an async get(url, timeout=...).
    """
    base = embed_url.rstrip("/")
    now = time.monotonic()
    cached = _CACHE.get(base)
    if cached is not None and now - cached[1] < CACHE_TTL_SECONDS:
        return cached[0]
    state = await _run_probe(base, caller, timeout)
    _CACHE[base] = (state, now)
    return state


def _probe_rag_db_sync(db_path: str, sqlite_vec_so: str) -> str:
    """Open the RAG database read-only, load the extension and check the tables.

    A plain read-only connection is used instead of `SQLiteHelper` so that nothing logs
    the database or extension path (the helper logs the extension path on a load failure).
    """
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    except (sqlite3.Error, OSError, ValueError):
        return STATE_UNREADABLE
    try:
        try:
            conn.enable_load_extension(True)
            conn.load_extension(sqlite_vec_so)
            conn.enable_load_extension(False)
        except (sqlite3.Error, OSError, AttributeError):
            return STATE_LOAD_FAILED
        try:
            present = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
        except sqlite3.Error:
            return STATE_UNREADABLE
    finally:
        conn.close()
    if any(name not in present for name in REQUIRED_RAG_TABLES):
        return STATE_MISSING_TABLE
    return STATE_OK


async def probe_rag_db(
    db_path: str,
    sqlite_vec_so: str,
    *,
    timeout: float = PROBE_TIMEOUT_SECONDS,
) -> str:
    """Return a state for the RAG database and the sqlite-vec extension.

    One of `ok`, `unreadable`, `missing_table` or `load_failed`; the function never
    raises, and a probe that exceeds `timeout` resolves to `unreadable`. The result
    carries no path.
    """
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_probe_rag_db_sync, db_path, sqlite_vec_so), timeout
        )
    except TimeoutError:
        return STATE_UNREADABLE


async def probe_llm_reachable(
    llm_url: str,
    *,
    caller: Any = None,
    timeout: float = PROBE_TIMEOUT_SECONDS,
) -> str:
    """Return "reachable" when GET <llm_url>/health answers 200, else "unreachable".

    Same contract, bound and short-TTL cache as `probe_embed_reachable`.
    """
    return await probe_embed_reachable(llm_url, caller=caller, timeout=timeout)
