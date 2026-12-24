#!/usr/bin/env python3
"""scripts/eventbus/replay_route.py — Replay endpoint handler."""

import logging
import sqlite3
from collections.abc import AsyncGenerator
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse

from eventbus.audit import log_privileged_action
from eventbus.auth import Principal, Role, require_role
from eventbus.event_repo import fetch_events_since
from eventbus.json_utils import dumps as json_dumps
from eventbus.retention import get_earliest_available_seq
from eventbus.route_helpers import _row_to_dict, get_db, run_with_db_lock

logger = logging.getLogger(__name__)

router = APIRouter()


def _count_events_since(conn: sqlite3.Connection, since_seq: int) -> int:
    """Return the total count of events with seq > since_seq."""
    row = conn.execute(
        "SELECT COUNT(*) FROM events WHERE seq > ?", (since_seq,)
    ).fetchone()
    return int(row[0]) if row else 0


@router.get("/replay")
async def replay(
    request: Request,
    principal: Principal = Depends(require_role(Role.OPERATOR)),
    since_seq: int = Query(default=0, ge=0),
    fmt: Literal["sse", "json"] = Query(default="sse", alias="format"),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    """Replay events from a given sequence number via SSE or JSON response."""
    db = get_db(request)

    # Emit privileged-action audit record
    log_privileged_action(
        consumer_id="",
        request_id=request.state.request_id,
        route="/replay",
        target=f"seq:{since_seq}",
        detail="",
        actor=principal.token_fingerprint,
    )

    def _fetch_and_count(since_seq: int, limit: int, offset: int):
        """Fetch events and count total under one lock acquisition.

        The replay floor is read in the same lock acquisition: when the request
        is below it, no fetch or count runs (INV-20). The floor is persisted
        state; the request path never recomputes eligibility.
        """
        floor = get_earliest_available_seq(db)
        if since_seq < floor:
            return floor, None, None
        rows: list = fetch_events_since(db, since_seq, limit=limit, offset=offset)
        total = _count_events_since(db, since_seq)
        return floor, rows, total

    floor, rows, total = await run_with_db_lock(
        lambda: _fetch_and_count(since_seq, limit, offset)
    )

    if rows is None:
        # INV-20 (ADR-006): a replay position below the retention floor is
        # expired. Explicit 410, never a silent clamp up to the floor.
        return JSONResponse(
            status_code=410,
            content={
                "error": "replay_position_expired",
                "requested_seq": since_seq,
                "earliest_available_seq": floor,
            },
        )

    if fmt == "json":
        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "items": [_row_to_dict(r) for r in rows],
        }

    async def _sse_gen() -> AsyncGenerator[str]:
        """Generate SSE stream events from fetched rows."""
        for row in rows:
            seq = row[0]
            data = json_dumps(_row_to_dict(row))
            yield f"id:{seq}\ndata:{data}\n\n"

    return StreamingResponse(_sse_gen(), media_type="text/event-stream")
