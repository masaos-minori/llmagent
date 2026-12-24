#!/usr/bin/env python3
"""scripts/eventbus/ack_route.py — Ack/Nack endpoint handlers."""

import contextlib
import logging
import sqlite3
from typing import Any, NoReturn

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from prometheus_client import Counter

from eventbus.auth import (
    Principal,
    Role,
    authorize_consumer_access,
    require_role,
)
from eventbus.config import EventBusConfig
from eventbus.delivery_repo import nack_event as _nack_event
from eventbus.event_repo import get_event_topic
from eventbus.json_utils import now_iso
from eventbus.route_helpers import (
    ERR_EVENT_ALREADY_ACKED,
    ERR_EVENT_ID_REQUIRED,
    ERR_EVENT_IN_DLQ,
    ERR_EVENT_NOT_FOUND,
    get_config,
    get_db,
    run_with_db_lock,
)

logger = logging.getLogger(__name__)

_ack_counter = Counter("eventbus_ack_total", "Number of newly acknowledged events")
_nack_counter = Counter("eventbus_nack_total", "Number of accepted NACKs")

router = APIRouter()


async def authorize_event_pair(
    request: Request,
    db: sqlite3.Connection,
    principal: Principal | None,
    event_id: str,
    consumer_id: str,
) -> None:
    """Authorize the (consumer_id, event topic) pair before any delivery write.

    A missing event is authorized on consumer_id alone so an ungranted consumer
    never reaches the write path; the caller's not-found handling then applies.
    """
    if principal is None:
        raise HTTPException(status_code=403, detail="Forbidden: principal required")
    topic = await run_with_db_lock(lambda: get_event_topic(db, event_id))
    authorize_consumer_access(
        request, principal, consumer_id, [] if topic is None else [topic]
    )


async def _do_ack(
    db: sqlite3.Connection,
    cfg: EventBusConfig,
    event_id: str,
    consumer_id: str,  # Required — no default
    *,
    request: Request,
    _principal: Principal | None = None,  # injected by the route dependency
) -> dict[str, Any]:
    """Common ack logic backing the registered POST /events/{event_id}/ack route."""
    if not event_id:
        raise HTTPException(status_code=400, detail=ERR_EVENT_ID_REQUIRED)

    # consumer_id is mandatory for consumer ACK
    if not consumer_id:
        raise HTTPException(
            status_code=400, detail="consumer_id is required for consumer ACK"
        )

    await authorize_event_pair(request, db, _principal, event_id, consumer_id)

    def _ack_and_offset() -> tuple[bool, bool, int | None]:
        """Acknowledge an event atomically (delivery + offset in one transaction).

        ack_event_for_consumer() requires a non-empty consumer_id (it tracks
        a per-consumer offset). The consumer-less ack_event() path has been
        removed — all consumer-scoped operations must be attributable.
        """
        from eventbus.delivery_repo import ack_event_for_consumer  # noqa: PLC0415

        now = now_iso()
        found, newly_acked, seq = ack_event_for_consumer(db, event_id, consumer_id, now)
        return (found, newly_acked, seq)

    found, newly_acked, seq = await run_with_db_lock(_ack_and_offset)
    # Check found first: ack_event_for_consumer()'s INSERT OR IGNORE into
    # consumer_delivery has no FK enforcement against events, so
    # newly_acked can be True even for a nonexistent event_id (found=False,
    # seq=None in that case) — found is the authoritative existence check.
    if not found:
        raise HTTPException(status_code=404, detail=ERR_EVENT_NOT_FOUND)
    resp: dict[str, Any] = {"event_id": event_id, "acked": True}
    if newly_acked:
        _ack_counter.inc()
        logger.info("event acked event_id=%s", event_id)
        resp["seq"] = seq
        return resp
    # Not newly acked: either the event is already in the DLQ (the repository
    # writes nothing for it) or this consumer already acked it. dlq_at is read
    # here, as on the NACK path, rather than inferred from the returned seq.
    row = None
    with contextlib.suppress(sqlite3.Error, TypeError):
        row = await run_with_db_lock(
            lambda: db.execute(
                "SELECT seq, dlq_at FROM events WHERE event_id = ?", (event_id,)
            ).fetchone()
        )
    if row is not None and row["dlq_at"] is not None:
        raise HTTPException(status_code=409, detail=ERR_EVENT_IN_DLQ)
    # Already-acked: still include seq for idempotent consumers that expect it
    if row is not None:
        resp["seq"] = int(row["seq"])
    logger.debug("event already acked event_id=%s", event_id)
    resp["already_acked"] = True
    return resp


@router.post("/events/{event_id}/ack")
async def ack_event(
    request: Request,
    event_id: str,
    consumer_id: str = Query(...),  # Required — no default
    _principal: Principal = Depends(require_role(Role.CONSUMER)),
) -> dict[str, Any]:
    """Acknowledge an event as successfully processed by a consumer."""
    db = get_db(request)
    cfg = get_config(request)
    return await _do_ack(
        db, cfg, event_id, consumer_id, request=request, _principal=_principal
    )


def _reject_invalid_nack(
    db: sqlite3.Connection, event_id: str, consumer_id: str
) -> NoReturn:
    """Raise the 409 that explains why the NACK transition is invalid.

    Reads in the same transaction as the refused NACK, per-consumer ACK first.
    """
    consumer_row = db.execute(
        "SELECT acked FROM consumer_delivery WHERE consumer_id = ? AND event_id = ?",
        (consumer_id, event_id),
    ).fetchone()
    if consumer_row and consumer_row["acked"] == 1:
        raise HTTPException(status_code=409, detail=ERR_EVENT_ALREADY_ACKED)
    # Then check events-level DLQ state only (dlq_at is the authoritative DLQ indicator)
    row = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?", (event_id,)
    ).fetchone()
    if row and row["dlq_at"] is not None:
        raise HTTPException(status_code=409, detail=ERR_EVENT_IN_DLQ)
    raise HTTPException(status_code=409, detail="invalid NACK transition")


def _nack_and_promote(
    db: sqlite3.Connection,
    event_id: str,
    consumer_id: str,
    idempotency_key: str,
    max_retry: int,
) -> tuple[str, int | None, bool]:
    """Nack an event and promote to DLQ if max retries exceeded.

    DLQ promotion is gated on consumer_failure_count (the per-consumer
    failure counter), not the shared per-event counter.
    """
    # use the caller-supplied idempotency key, not a per-request UUID
    nack_result = _nack_event(
        db, event_id, consumer_id, last_nack_attempt=idempotency_key
    )
    status = nack_result.status
    if status == "not_found":
        return ("not_found", None, False)
    if status == "invalid_state":
        _reject_invalid_nack(db, event_id, consumer_id)
    promoted = False
    # Use per-consumer failure count for DLQ promotion. ADR-006 INV-13:
    # promote only when every attempting consumer has exhausted its retries and
    # none has ACKed, so one consumer's NACKs never promote a shared event.
    consumer_failure_count = nack_result.consumer_failure_count
    if consumer_failure_count is not None and consumer_failure_count >= max_retry:
        from eventbus.dlq import is_promotable, promote_single  # noqa: PLC0415

        promoted = is_promotable(db, event_id, max_retry) and promote_single(
            db, event_id, consumer_failure_count
        )
    return ("ok", consumer_failure_count, promoted)


@router.post("/nack")
async def nack(
    request: Request,
    event_id: str = Query(default=""),
    consumer_id: str = Query(...),  # Required — no default
    idempotency_key: str = Query(
        default=""
    ),  # (new) caller-supplied NACK idempotency key
    _principal: Principal = Depends(require_role(Role.CONSUMER)),
) -> dict[str, Any]:
    """Negatively acknowledge an event, triggering retry logic."""
    if not event_id:
        raise HTTPException(status_code=400, detail=ERR_EVENT_ID_REQUIRED)

    # consumer_id is mandatory for NACK
    if not consumer_id:
        raise HTTPException(status_code=400, detail="consumer_id is required for NACK")

    # Reject a NACK without an idempotency key
    if not idempotency_key:
        raise HTTPException(
            status_code=400, detail="idempotency_key is required for NACK"
        )

    db = get_db(request)
    cfg = get_config(request)

    await authorize_event_pair(request, db, _principal, event_id, consumer_id)

    # Extract idempotency_key value outside the closure to avoid capturing the Query object
    _idempotency_key = idempotency_key

    status, consumer_failure_count, promoted = await run_with_db_lock(
        lambda: _nack_and_promote(
            db, event_id, consumer_id, _idempotency_key, cfg.max_retry
        )
    )
    if status == "not_found":
        raise HTTPException(status_code=404, detail=ERR_EVENT_NOT_FOUND)
    _nack_counter.inc()
    logger.info(
        "event nacked event_id=%s consumer_delivery_failure_count=%d",
        event_id,
        consumer_failure_count,
    )
    result: dict[str, Any] = {
        "event_id": event_id,
        "consumer_delivery_failure_count": consumer_failure_count,
    }
    if promoted:
        result["dlq_promoted"] = True
    return result
