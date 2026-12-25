#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/db_grep.py

Grep operations for MdqService.

Dependency direction: db_grep → models, parser
Import from here:  from mcp_servers.mdq.db_grep import find_grep_match, grep_docs

Reported line semantics: `line_number` is the source-file line where the match starts.
The stored content drops fence blocks and leading blank lines, so the source file is
parsed again and the chunk's section located by heading and content; no line map is
persisted. When the file cannot be read or the section's text has changed, the line is
the estimate `start_line + k`, with k the line index in the heading plus stored content.
Regex semantics are stated, not changed: `re.compile` is called with no flags, so `.`
does not cross lines, `^` and `$` anchor only at the ends of the chunk text, and every
match is reported at the line where it starts.

Time bound: `grep_docs_bounded()` matches in a forked worker process that is killed at the
deadline, because CPython `re` holds the GIL and cannot be interrupted. Fork rather than a
new interpreter keeps the `re` semantics and works in the compiled binary. The worker uses
no database connection and writes no log.
"""

from __future__ import annotations

import asyncio
import multiprocessing
import re
import signal
import sqlite3
import weakref
from collections.abc import Callable
from multiprocessing.connection import Connection
from pathlib import Path
from typing import cast

from shared.tool_transport_invoker import DEFAULT_PER_SERVER_CONCURRENCY

from mcp_servers.mdq.mdq_models import (
    GrepDocMatch,
    MdqConsistencyError,
    MdqServiceError,
    ParsedSection,
)
from mcp_servers.mdq.mdq_models_audit import GrepDocsMetadata
from mcp_servers.mdq.parser import parse_sections

LineLocator = Callable[[sqlite3.Row], list[int] | None]

# How long past the deadline an orphaned worker may live before `SIGALRM` ends it. It only
# matters when the server process dies before it can kill the worker.
_ORPHAN_GRACE_SEC = 5

# One gate per running loop, because `asyncio.Semaphore` binds to the loop it runs on.
_GREP_GATES: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Semaphore] = (
    weakref.WeakKeyDictionary()
)


def _source_line_locator(max_file_bytes: int | None) -> LineLocator:
    """Return a lookup of a row's source line numbers, parsing each file once.

    The caller has already authorized every `source_path` it passes. The result is the
    section's heading line followed by the line of each stored content line, or None.
    """
    parsed: dict[str, list[ParsedSection]] = {}

    def sections_of(source_path: str) -> list[ParsedSection]:
        if source_path not in parsed:
            parsed[source_path] = []
            path = Path(source_path)
            try:
                if max_file_bytes is None or path.stat().st_size <= max_file_bytes:
                    text = path.read_text(encoding="utf-8")
                    parsed[source_path] = parse_sections(text)[0]
            except OSError, UnicodeDecodeError:
                pass  # the estimate is reported instead
        return parsed[source_path]

    def locate(row: sqlite3.Row) -> list[int] | None:
        candidates = [
            section
            for section in sections_of(row["source_path"])
            if section["heading"] == row["heading"]
            and section["heading_path"] == row["heading_path"]
            # A stored chunk may be a truncated prefix of its section.
            and section["content"].startswith(row["content"])
        ]
        if not candidates:
            return None
        nearest = min(
            candidates, key=lambda s: abs(s["start_line"] - row["start_line"])
        )
        return [nearest["start_line"], *nearest["content_line_numbers"]]

    return locate


def find_grep_match(
    row: sqlite3.Row,
    compiled: re.Pattern[str],
    max_chars: int,
    ctx_before: int,
    ctx_after: int,
    locate: LineLocator | None = None,
) -> list[GrepDocMatch]:
    """Produce every pattern hit in one chunk row, with context and reported line.

    A chunk contributes all of its hits (REQ-006); the collector's cap is applied on
    the collected list. `locate` supplies the source line numbers (see the module
    docstring); a match on the synthetic heading line reports the heading line.
    `max_chars` bounds the context-inclusive text
    — the match text plus the returned context lines, counted as their joined length —
    so context is what shrinks when the limit is tight: the match text is exact within
    `max_chars` itself, and each returned line is a whole line, taken nearest the match
    first and alternating sides. An empty context request returns empty lists.
    """
    full_text = f"{row['heading']}\n{row['content']}"
    lines = full_text.split("\n")
    matches: list[GrepDocMatch] = []
    numbers: list[int] | None = None
    for re_match in compiled.finditer(full_text):
        if locate is not None and numbers is None:
            numbers = locate(row) or []
        match_start = re_match.start()
        match_line = 0
        line_offset = 0
        for i, line in enumerate(lines):
            if line_offset + len(line) >= match_start:
                match_line = i
                break
            line_offset += len(line) + 1

        match_text = re_match.group()[:max_chars]
        # Lines are whole or absent, nearest the match first, alternating sides, until
        # the match text plus the returned lines reach `max_chars` joined (REQ-006).
        budget = max_chars - len(match_text)
        before_pool = lines[max(0, match_line - ctx_before) : match_line][::-1]
        after_pool = lines[match_line + 1 : min(len(lines), match_line + 1 + ctx_after)]
        context_before: list[str] = []
        context_after: list[str] = []
        while before_pool or after_pool:
            added = False
            if before_pool and budget >= len(before_pool[0]) + 1:
                budget -= len(before_pool[0]) + 1
                context_before.append(before_pool.pop(0))
                added = True
            if after_pool and budget >= len(after_pool[0]) + 1:
                budget -= len(after_pool[0]) + 1
                context_after.append(after_pool.pop(0))
                added = True
            if not added:
                break
        context_before.reverse()

        matches.append(
            GrepDocMatch(
                chunk_id=row["chunk_id"],
                source_path=row["source_path"],
                heading_path=row["heading_path"],
                match_text=match_text,
                line_number=numbers[match_line]
                if numbers and match_line < len(numbers)
                else row["start_line"] + match_line,
                context_before_lines=context_before,
                context_after_lines=context_after,
            )
        )
    return matches


def _build_path_where_clause(req_paths: list[str]) -> tuple[str, list]:
    """Build the optional `WHERE source_path IN (...)` clause and its bound params."""
    where_clauses = []
    params: list = []

    if req_paths:
        placeholders = ",".join("?" for _ in req_paths)
        where_clauses.append(f"source_path IN ({placeholders})")
        params.extend(req_paths)

    where_clause = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    return where_clause, params


def _fetch_chunk_rows(
    conn: sqlite3.Connection, where_clause: str, params: list
) -> list[sqlite3.Row]:
    """Fetch chunk rows eligible for grep matching, filtered by `where_clause`."""
    return conn.execute(
        f"SELECT chunk_id, source_path, heading_path, heading,"
        f" content, start_line FROM chunks {where_clause}",  # nosec B608 — WHERE clause built from fixed column names; values bound via params
        params,
    ).fetchall()


def _collect_grep_matches(
    rows: list[sqlite3.Row],
    compiled: re.Pattern[str],
    max_chars: int,
    ctx_before: int,
    ctx_after: int,
    max_matches: int,
    locate: LineLocator,
) -> tuple[list[GrepDocMatch], bool]:
    """Scan `rows` for matches, stopping once `max_matches` is reached.

    A row can yield several matches, so the cap is applied to the collected list, not
    per row (REQ-006).
    """
    matches: list[GrepDocMatch] = []
    for row in rows:
        matches.extend(
            find_grep_match(row, compiled, max_chars, ctx_before, ctx_after, locate)
        )
        if len(matches) >= max_matches:
            matches = matches[:max_matches]
            break

    truncated = len(matches) >= max_matches
    return matches, truncated


def _format_grep_matches(
    matches: list[GrepDocMatch], truncated: bool, max_matches: int
) -> str:
    """Render collected matches into the tool's visible text output."""
    parts = []
    for m in matches:
        parts.append(f"File: {m.source_path}")
        parts.append(f"Chunk: {m.chunk_id}")
        if m.heading_path:
            parts.append(f"Heading: {m.heading_path}")
        parts.append(f"Line: {m.line_number}")
        parts.extend(f"  {line}" for line in m.context_before_lines)
        parts.append(f"Match: {m.match_text}")
        parts.extend(f"  {line}" for line in m.context_after_lines)
        parts.append("---")

    result = "\n".join(parts)
    if truncated:
        result += (
            f"\n\n[Truncated — cap of {max_matches} matches reached. "
            f"Use a more specific pattern or path filter to narrow results.]"
        )
    return result


def _build_grep_metadata(
    compiled: re.Pattern[str],
    req_paths: list[str],
    match_count: int,
    truncated: bool,
) -> GrepDocsMetadata:
    """Build the structured audit metadata accompanying a grep result."""
    return GrepDocsMetadata(
        pattern_preview=compiled.pattern[:80],
        path_filter_count=len(req_paths),
        match_count=match_count,
        truncated=truncated,
        grep_enabled=True,
    )


def grep_docs(
    conn: sqlite3.Connection,
    compiled: re.Pattern[str],
    req_paths: list[str],
    max_matches: int,
    max_chars: int,
    ctx_before: int,
    ctx_after: int,
    max_file_bytes: int | None = None,
) -> tuple[str, GrepDocsMetadata]:
    """Execute a grep search across chunks of the authorized `req_paths`, unbounded."""
    rows = fetch_grep_rows(conn, req_paths)
    return _grep_rows(
        rows,
        compiled,
        req_paths,
        max_matches,
        max_chars,
        ctx_before,
        ctx_after,
        max_file_bytes,
    )


def fetch_grep_rows(
    conn: sqlite3.Connection, req_paths: list[str]
) -> list[sqlite3.Row]:
    """Read the chunk rows of the authorized `req_paths`."""
    where_clause, params = _build_path_where_clause(req_paths)
    return _fetch_chunk_rows(conn, where_clause, params)


def _grep_rows(
    rows: list[sqlite3.Row],
    compiled: re.Pattern[str],
    req_paths: list[str],
    max_matches: int,
    max_chars: int,
    ctx_before: int,
    ctx_after: int,
    max_file_bytes: int | None,
) -> tuple[str, GrepDocsMetadata]:
    """Match the fetched rows and render the result."""
    matches, truncated = _collect_grep_matches(
        rows,
        compiled,
        max_chars,
        ctx_before,
        ctx_after,
        max_matches,
        _source_line_locator(max_file_bytes),
    )

    if not matches:
        return "No matches found.", _build_grep_metadata(
            compiled, req_paths, match_count=0, truncated=False
        )

    result = _format_grep_matches(matches, truncated, max_matches)
    return result, _build_grep_metadata(
        compiled, req_paths, match_count=len(matches), truncated=truncated
    )


def _grep_worker(
    send: Connection,
    alarm_sec: int,
    work: Callable[[], tuple[str, GrepDocsMetadata]],
) -> None:
    """Run `work` in the forked process and send its result, or its failure type."""
    # The server's signal handlers and wakeup descriptor are inherited: restore the defaults.
    signal.set_wakeup_fd(-1)
    for signum in (signal.SIGALRM, signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, signal.SIG_DFL)
    signal.alarm(alarm_sec)
    try:
        send.send((True, work()))
    except Exception as exc:  # noqa: BLE001 — reported to the parent, which raises
        send.send((False, type(exc).__name__))


async def _run_in_worker(
    work: Callable[[], tuple[str, GrepDocsMetadata]], timeout_sec: int
) -> tuple[str, GrepDocsMetadata]:
    """Run `work` in a forked process and kill it when `timeout_sec` passes."""
    context = multiprocessing.get_context("fork")
    receive, send = context.Pipe(duplex=False)
    worker = context.Process(
        target=_grep_worker,
        args=(send, timeout_sec + _ORPHAN_GRACE_SEC, work),
        daemon=True,
    )
    try:
        worker.start()
        send.close()
        if not await asyncio.to_thread(receive.poll, timeout_sec):
            raise MdqConsistencyError(
                f"grep_docs timed out after {timeout_sec}s"
            ) from TimeoutError()
        try:
            ok, value = await asyncio.to_thread(receive.recv)
        except EOFError as exc:
            raise MdqServiceError("grep_docs worker ended without a result") from exc
    finally:
        if worker.pid is not None:
            worker.kill()
            worker.join()
        send.close()
        receive.close()
    if not ok:
        raise MdqServiceError(f"grep_docs failed: {value}")
    return cast("tuple[str, GrepDocsMetadata]", value)


async def grep_docs_bounded(
    rows: list[sqlite3.Row],
    compiled: re.Pattern[str],
    req_paths: list[str],
    max_matches: int,
    max_chars: int,
    ctx_before: int,
    ctx_after: int,
    *,
    max_file_bytes: int | None,
    timeout_sec: int,
) -> tuple[str, GrepDocsMetadata]:
    """Grep fetched rows within `timeout_sec`, without blocking the event loop."""
    loop = asyncio.get_running_loop()
    gate = _GREP_GATES.get(loop)
    if gate is None:
        gate = asyncio.Semaphore(DEFAULT_PER_SERVER_CONCURRENCY)
        _GREP_GATES[loop] = gate
    async with gate:
        return await _run_in_worker(
            lambda: _grep_rows(
                rows,
                compiled,
                req_paths,
                max_matches,
                max_chars,
                ctx_before,
                ctx_after,
                max_file_bytes,
            ),
            timeout_sec,
        )
