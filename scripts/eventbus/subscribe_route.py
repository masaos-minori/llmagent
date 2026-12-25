#!/usr/bin/env python3
"""scripts/eventbus/subscribe_route.py — Subscribe endpoint handler."""

import asyncio
import logging
import sqlite3
import time
from collections.abc import AsyncGenerator
from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse
from shared.json_utils import dumps as json_dumps

from eventbus import delivery_repo
from eventbus.auth import (
    Principal,
    Role,
    effective_topics,
    require_consumer_identity,
    require_role,
    resolve_principal,
)
from eventbus.broker import (
    ConsumerAlreadyConnectedError,
    EventBroker,
    SubscriberLimitReachedError,
    _Subscriber,
)
from eventbus.config import EventBusConfig
from eventbus.retention import get_earliest_available_seq
from eventbus.route_helpers import (
    ERR_CONSUMER_ALREADY_CONNECTED,
    EventBusDrainingError,
    _row_to_dict,
    get_broker,
    get_db,
    run_with_db_lock,
)

logger = logging.getLogger(__name__)

# Seconds between the idle-timeout and heartbeat checks of an SSE stream. The idle
# timeout can only fire on one of these checks, so it bounds how soon a quiet
# stream closes; tests shorten it.
SSE_POLL_INTERVAL_SEC = 1.0

router = APIRouter()


async def resolve_subscribe_identity(
    request: Request,
    consumer_id: str = Query(default=""),
    topic: list[str] = Query(default=[]),
    principal: Principal = Depends(resolve_principal),
) -> Principal:
    """Resolve the caller and enforce its `consumer_id` and topic grants for `/subscribe`."""
    # require_consumer_identity enforces the (consumer_id, topic) grants of the
    # caller; passing the real consumer_id and topic (rather than empty
    # defaults) is what makes those grants take effect. principal is resolved
    # here (not left as an unresolved Depends marker) so the direct call below
    # does not raise.
    return await require_consumer_identity(
        request, consumer_id=consumer_id, topics=topic, principal=principal
    )


def _parse_last_event_id(request: Request) -> int | None:
    """Read the Last-Event-ID header as additional resume-position input."""
    last_event_id_str = request.headers.get("last-event-id", "")
    if not last_event_id_str:
        return None
    try:
        value = int(last_event_id_str, 10)
    except ValueError:
        value = -1
    if value < 0:
        logger.warning("Invalid Last-Event-ID header: %r", last_event_id_str)
        return None
    return value


async def _reject_stale_last_event_id(
    db: sqlite3.Connection, last_event_id: int
) -> None:
    """Raise 412 when the client claims a seq the store has never issued."""

    def _get_issued_seq() -> int:
        """Return the highest seq ever issued; purged Events still count.

        `events.seq` is AUTOINCREMENT, so SQLite keeps it in `sqlite_sequence`.
        The row is absent until the first publish.
        """
        row = db.execute(
            "SELECT seq FROM sqlite_sequence WHERE name = 'events'"
        ).fetchone()
        return int(row[0]) if row else 0

    issued_seq = await run_with_db_lock(_get_issued_seq)
    if last_event_id > issued_seq:
        raise HTTPException(
            status_code=412,
            detail=f"Last-Event-ID ({last_event_id}) exceeds the highest issued seq ({issued_seq})",
        )


async def _resolve_after_seq(
    db: sqlite3.Connection,
    consumer_id: str,
    since_seq: int,
    last_event_id: int | None,
) -> tuple[int, int]:
    """Return the exclusive replay lower bound and the replay floor.

    Precedence: since_seq > resume position > Last-Event-ID. Replay delivers events
    with seq greater than the bound. The resume position is the first seq to
    deliver (the lowest unacked seq at or below the stored offset, else stored
    offset + 1), so it is converted to the exclusive bound by subtracting one;
    this keeps an unacked event from being skipped on reconnect after
    out-of-order ACKs.
    """

    def _read_start_inputs() -> tuple[int, int]:
        """Read the resume position (0 when not applicable) and the replay floor."""
        resume = 0
        if consumer_id and since_seq == 0:
            resume = delivery_repo.get_resume_position(db, consumer_id)
        return resume, get_earliest_available_seq(db)

    resume_position, floor = await run_with_db_lock(_read_start_inputs)

    after_seq = since_seq
    if resume_position > 0:
        after_seq = resume_position - 1
    elif after_seq == 0 and last_event_id is not None:
        # Fallback to Last-Event-ID only if both since_seq and consumer
        # offset are unavailable; Last-Event-ID L resumes with event L + 1.
        # A resume position of 1 also yields after_seq 0 and must not fall back.
        after_seq = last_event_id
    return after_seq, floor


@dataclass
class _Cursor:
    """Highest seq emitted by replay.

    The live phase discards anything at or below it, and each replay batch
    continues after it.
    """

    last_replayed: int


def _read_replay_batch(
    db: sqlite3.Connection, topics: list[str], after_seq: int, batch_size: int
) -> list[sqlite3.Row]:
    """Read the next replay batch, optionally narrowed to `topics`."""
    if topics:
        placeholders = ",".join("?" for _ in topics)
        return db.execute(
            f"SELECT seq, event_id, topic, payload, producer, published_at"  # nosec B608 — column names are literals, placeholders and bounds are parameterized
            f" FROM events WHERE seq > ? AND topic IN ({placeholders}) ORDER BY seq LIMIT ?",
            (after_seq, *topics, batch_size),
        ).fetchall()
    return db.execute(
        "SELECT seq, event_id, topic, payload, producer, published_at"
        " FROM events WHERE seq > ?"
        " ORDER BY seq LIMIT ?",
        (after_seq, batch_size),
    ).fetchall()


async def _replay_events(
    db: sqlite3.Connection, topics: list[str], cursor: _Cursor, batch_size: int
) -> AsyncGenerator[str]:
    """Replay from SQLite in bounded batches, releasing the lock between batches."""
    while True:
        rows = await run_with_db_lock(
            lambda: _read_replay_batch(db, topics, cursor.last_replayed, batch_size)
        )
        for row in rows:
            data = json_dumps(_row_to_dict(row))
            # Emit id: field alongside data: field
            yield f"id:{row['seq']}\ndata:{data}\n\n"
            cursor.last_replayed = row["seq"]
        # If we got a full batch, more data may exist
        if not rows or len(rows) != batch_size:
            return


async def _live_events(
    request: Request,
    sub: _Subscriber,
    cfg: EventBusConfig,
    consumer_id: str,
    cursor: _Cursor,
) -> AsyncGenerator[str]:
    """Stream events from the broker queue with heartbeats and an idle timeout."""
    # Step 3: live delivery from broker queue. sub.disconnect only
    # fires on broker-detected queue overflow — it is not set by an
    # ASGI-level client disconnect, so poll request.is_disconnected()
    # on a timeout to avoid leaking this generator (and its
    # subscriber registration) forever when a client goes away
    # without ever overflowing its queue.
    # Heartbeat tracking for idle connection keepalive
    last_heartbeat_time = time.time()
    heartbeat_interval = cfg.sse_heartbeat_interval

    # Timeout-based disconnect detection as fallback
    # when is_disconnected() doesn't fire under certain transports
    # (e.g., TestClient). Track last event arrival time and break
    # if no events arrive within the configured idle timeout window.
    idle_timeout = cfg.sse_idle_timeout
    last_event_time = time.time()

    while True:
        get_task = asyncio.ensure_future(sub.queue.get())
        disc_task = asyncio.ensure_future(sub.disconnect.wait())
        try:
            done, _ = await asyncio.wait(
                {get_task, disc_task},
                timeout=SSE_POLL_INTERVAL_SEC,
                return_when=asyncio.FIRST_COMPLETED,
            )
        finally:
            # Also runs when the stream itself is cancelled mid-wait.
            get_task.cancel()
            disc_task.cancel()
        if disc_task in done:
            break
        if not done:
            if await request.is_disconnected():
                break
            # Evaluate heartbeat deadline in timeout branch
            now = time.time()
            elapsed_since_heartbeat = now - last_heartbeat_time
            elapsed_since_event = now - last_event_time

            # Emit heartbeat if deadline reached (independent of event arrival)
            if elapsed_since_heartbeat >= heartbeat_interval:
                yield ": heartbeat\n\n"
                last_heartbeat_time = now

            # Only events count as activity: a heartbeat does not extend the idle timeout
            if elapsed_since_event > idle_timeout:
                logger.info(
                    "subscribe idle timeout exceeded consumer=%s timeout=%.1f",
                    consumer_id,
                    idle_timeout,
                )
                break
            continue
        event = get_task.result()
        if event is None:
            break
        if event["seq"] <= cursor.last_replayed:
            continue  # duplicate from replay; discard
        data = json_dumps(event)
        # Emit id: field alongside data: field
        yield f"id:{event['seq']}\ndata:{data}\n\n"
        # Update last event time after successful delivery
        last_event_time = time.time()
        # Periodic heartbeat during active delivery
        now = time.time()
        if now - last_heartbeat_time >= heartbeat_interval:
            yield ": heartbeat\n\n"
            last_heartbeat_time = now


async def _sse_gen(
    request: Request,
    db: sqlite3.Connection,
    broker: EventBroker,
    sub: _Subscriber,
    topics: list[str],
    consumer_id: str,
    after_seq: int,
) -> AsyncGenerator[str]:
    """Generate Server-Sent Events by replaying from SQLite and streaming live broker events."""
    cursor = _Cursor(after_seq)
    try:
        cfg = request.app.state.config
        assert cfg is not None
        async for chunk in _replay_events(db, topics, cursor, cfg.replay_batch_size):
            yield chunk
        async for chunk in _live_events(request, sub, cfg, consumer_id, cursor):
            yield chunk
    except EventBusDrainingError:
        # The status line is already sent, so the stream just ends and the
        # consumer resumes from its offset after the restart.
        logger.info(
            "subscribe ended by drain consumer=%s seq=%d",
            consumer_id,
            cursor.last_replayed,
        )
    except asyncio.CancelledError:
        logger.info(
            "subscribe disconnected consumer=%s seq=%d",
            consumer_id,
            cursor.last_replayed,
        )
    finally:
        broker.unsubscribe(sub)


@router.get("/subscribe")
async def subscribe(
    request: Request,
    topic: list[str] = Query(default=[]),
    since_seq: int = Query(default=0, ge=0),
    consumer_id: str = Query(default=""),
    _principal: Principal = Depends(require_role(Role.CONSUMER)),
    _identity: Principal = Depends(resolve_subscribe_identity),
) -> Any:
    """Subscribe to events via SSE with optional topic filtering and offset recovery."""

    cfg = request.app.state.config
    assert cfg is not None
    broker = get_broker(request)
    db = get_db(request)

    # The app.py dependency has already run authorize_consumer_access for the
    # requested topics; a principal with grants must still name its consumer_id.
    if _principal and _principal.consumer_grants and not consumer_id:
        raise HTTPException(status_code=400, detail="Missing consumer_id")

    # An omitted topic list narrows to the consumer's granted topics instead of
    # meaning "all topics"; the narrowed list drives both replay and live delivery.
    if _principal is not None:
        topic = effective_topics(_principal, consumer_id, topic)
        if not topic:
            raise HTTPException(status_code=403, detail="Forbidden: no topics granted")

    last_event_id = _parse_last_event_id(request)
    # Stale reconnect rejection
    if last_event_id is not None:
        await _reject_stale_last_event_id(db, last_event_id)

    after_seq, floor = await _resolve_after_seq(
        db, consumer_id, since_seq, last_event_id
    )

    # Replay-floor gate (ADR-006 INV-20): the resolved start position — the
    # first Event this subscription would deliver — must not sit below the
    # persisted floor, whichever of the three paths resolved it. The floor is read
    # under the same DB lock as the resume position, and the check runs before
    # broker.subscribe, so a rejected resume leaves consumer_offsets unchanged. A position at or above the floor behaves as before; a position
    # above the highest issued seq keeps the 412 semantics (checked earlier).
    start_position = after_seq + 1
    if start_position < floor:
        return JSONResponse(
            status_code=410,
            content={
                "error": "replay_position_expired",
                "requested_seq": start_position,
                "earliest_available_seq": floor,
            },
        )

    try:
        sub = broker.subscribe(list(topic), consumer_id=consumer_id)
    except ConsumerAlreadyConnectedError as exc:
        raise HTTPException(
            status_code=409, detail=ERR_CONSUMER_ALREADY_CONNECTED
        ) from exc
    except SubscriberLimitReachedError as exc:
        raise HTTPException(status_code=503, detail="subscriber limit reached") from exc

    return StreamingResponse(
        _sse_gen(request, db, broker, sub, topic, consumer_id, after_seq),
        media_type="text/event-stream",
    )
