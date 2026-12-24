#!/usr/bin/env python3
"""scripts/eventbus/publish_route.py — Publish endpoint handler."""

import logging
from typing import Any

import jsonschema
from fastapi import APIRouter, Depends, HTTPException, Request
from prometheus_client import Counter

from eventbus.auth import Principal, Role, require_role
from eventbus.event_repo import insert_event
from eventbus.json_utils import dumps as json_dumps
from eventbus.route_helpers import (
    ERR_EVENT_CONFLICT,
    get_broker,
    get_db,
    run_with_db_lock,
)

logger = logging.getLogger(__name__)

_broker_notify_failure_counter = Counter(
    "eventbus_broker_notify_failure_total",
    "Number of broker notification failures after successful database commit",
)

_publish_counter = Counter(
    "eventbus_publish_total",
    "Number of events newly stored by publish",
)

# Validates the envelope's date-time format fields (published_at). Registration of
# the date-time checker requires rfc3339-validator, declared in pyproject.toml.
_FORMAT_CHECKER = jsonschema.FormatChecker()

router = APIRouter()


@router.post("/publish")
async def publish(
    request: Request,
    _principal: Principal = Depends(require_role(Role.PUBLISHER)),
) -> dict[str, Any]:
    """Publish an event after validating its envelope against the configured schema."""
    body: dict[str, Any] = await request.json()
    try:
        jsonschema.validate(
            body, request.app.state.envelope_schema, format_checker=_FORMAT_CHECKER
        )
    except jsonschema.ValidationError as e:
        raise HTTPException(status_code=422, detail=e.message) from e

    event_id: str = body["event_id"]
    topic: str = body["topic"]
    payload_str: str = json_dumps(body["payload"])
    producer: str = body["producer"]
    published_at: str = body["published_at"]

    db = get_db(request)
    broker = get_broker(request)

    def _insert() -> tuple[int | None, bool, str]:
        """Insert the event into the database under the DB lock."""
        insert_result: tuple[int | None, bool, str] = insert_event(
            db,
            event_id,
            topic,
            payload_str,
            producer,
            published_at,
        )
        return insert_result

    seq, inserted, status = await run_with_db_lock(_insert)

    # Handle conflict
    if status == "conflict":
        raise HTTPException(status_code=409, detail=ERR_EVENT_CONFLICT)

    if inserted:
        _publish_counter.inc()
        event_dict = {
            "seq": seq,
            "event_id": event_id,
            "topic": topic,
            "payload": body["payload"],
            "producer": producer,
            "published_at": published_at,
        }
        try:
            n = broker.publish(event_dict)
            logger.debug("publish notify broker delivered=%d seq=%d", n, seq)
        except Exception:
            _broker_notify_failure_counter.inc()
            logger.exception("publish broker notify error seq=%d", seq)

    logger.info("publish event_id=%s topic=%s seq=%d", event_id, topic, seq)
    return {"event_id": event_id, "seq": seq}
