#!/usr/bin/env python3
"""scripts/eventbus/admin_route.py — Admin endpoints: topics-authorization and consumer decommission."""

import dataclasses
import json
import logging
import time
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse

from eventbus.audit import log_authorization_change, log_privileged_action
from eventbus.auth import (
    AuthzGeneration,
    Principal,
    Role,
    SharedConsumerTokenError,
    _build_principal_map,
    current_generation,
    publish_generation_if_current,
    require_role,
)
from eventbus.config import EventBusConfig, authorization_baseline_hash
from eventbus.json_utils import now_iso
from eventbus.route_helpers import get_db, run_with_db_lock

logger = logging.getLogger(__name__)

router = APIRouter()


def _validate_consumer_authorization(value: object) -> dict[str, list[str]]:
    """Validate a `consumer_authorization` value per EventBusConfig's own rules
    (`scripts/eventbus/config.py::EventBusConfig.__post_init__()`): string
    keys, list values of strings.
    """
    if not isinstance(value, dict):
        raise HTTPException(
            status_code=422, detail="consumer_authorization must be an object"
        )
    for consumer_id, topics in value.items():
        if not isinstance(consumer_id, str):
            raise HTTPException(
                status_code=422,
                detail=f"consumer_authorization key must be string, got {type(consumer_id).__name__}",
            )
        if not isinstance(topics, list):
            raise HTTPException(
                status_code=422,
                detail=f"consumer_authorization value must be list, got {type(topics).__name__}",
            )
        for topic in topics:
            if not isinstance(topic, str):
                raise HTTPException(
                    status_code=422,
                    detail=f"consumer_authorization topic must be string, got {type(topic).__name__}",
                )
    return value


def _validate_ttl_seconds(value: object, max_ttl_seconds: int) -> int | float | None:
    """Validate the optional `ttl_seconds` value against the config TTL bound.

    Returns the value unchanged, or `None` when absent. Rejects non-numeric
    values (including `bool`) before the range check.
    """
    if value is None:
        return None
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise HTTPException(
            status_code=422,
            detail=f"ttl_seconds must be a number, got {type(value).__name__}",
        )
    if not 0 < value <= max_ttl_seconds:
        raise HTTPException(
            status_code=422,
            detail=(
                f"ttl_seconds must satisfy 0 < ttl_seconds <= "
                f"authz_max_ttl_seconds ({max_ttl_seconds}), "
                f"got {value}"
            ),
        )
    return value


def _changed_count[T](old: dict[str, T], new: dict[str, T]) -> int:
    """Count mapping entries whose values differ plus added/removed keys."""
    return sum(1 for k in set(old) | set(new) if old.get(k) != new.get(k))


def _authorization_pairs(cfg: EventBusConfig) -> set[tuple[str, str]]:
    """Return the set of (consumer_id, topic) pairs a config grants."""
    pairs: set[tuple[str, str]] = set()
    for consumer_id, consumer_topics in (cfg.consumer_authorization or {}).items():
        pairs.update((consumer_id, topic) for topic in consumer_topics)
    return pairs


def _parse_authorization_update(
    body: dict[str, Any],
) -> tuple[dict[str, list[str]], int]:
    """Return the new authorization map and expected generation, or raise 422."""
    # Reject empty/no-op bodies — no keys means nothing to do
    if not body:
        raise HTTPException(
            status_code=422,
            detail="request body must contain consumer_authorization (expected_generation is mandatory)",
        )

    # consumer_authorization is mandatory: a body carrying only generation or
    # TTL metadata is rejected rather than treated as a 200 no-op
    if "consumer_authorization" not in body:
        raise HTTPException(
            status_code=422, detail="consumer_authorization is required"
        )
    new_consumer_authorization = _validate_consumer_authorization(
        body["consumer_authorization"]
    )

    # expected_generation is mandatory and must be a plain integer
    expected_generation = body.get("expected_generation")
    if expected_generation is None:
        raise HTTPException(status_code=422, detail="expected_generation is required")
    if not isinstance(expected_generation, int) or isinstance(
        expected_generation, bool
    ):
        raise HTTPException(
            status_code=422,
            detail=f"expected_generation must be int, got {type(expected_generation).__name__}",
        )
    return new_consumer_authorization, expected_generation


def _generation_conflict(expected: int, current: int | None) -> JSONResponse:
    """Build the 409 reply for a stale or lost authorization generation."""
    return JSONResponse(
        status_code=409,
        content={
            "error": "generation_conflict",
            "expected_generation": expected,
            "current_generation": current,
        },
    )


def _next_generation(
    current_gen: AuthzGeneration,
    new_config: EventBusConfig,
    ttl_seconds: int | float | None,
) -> AuthzGeneration:
    """Build the generation that follows `current_gen`, without publishing it."""
    try:
        new_principals = _build_principal_map(new_config)
    except SharedConsumerTokenError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    effective_at = time.time()
    new_pairs = _authorization_pairs(new_config)
    # Expiry entries for pairs this update newly grants get effective_at + ttl;
    # pairs carried over keep their previous expiry entries.
    expiries: set[tuple[str, str, float]] = {
        entry for entry in current_gen.expiries if (entry[0], entry[1]) in new_pairs
    }
    if ttl_seconds is not None:
        previous_pairs = _authorization_pairs(current_gen.config)
        expiries.update(
            (consumer_id, topic, effective_at + ttl_seconds)
            for consumer_id, topic in new_pairs - previous_pairs
        )
    return AuthzGeneration(
        generation=current_gen.generation + 1,
        config=new_config,
        principals=new_principals,
        effective_at=effective_at,
        baseline_hash=authorization_baseline_hash(new_config),
        expiries=frozenset(expiries),
    )


@router.post("/admin/topics/authorization", response_model=None)
async def update_topics_authorization(
    request: Request,
    principal: Principal = Depends(require_role(Role.ADMIN)),
) -> dict[str, Any] | JSONResponse:
    """Update `consumer_authorization` at runtime and publish it as a new AuthzGeneration.

    Validates the request body fully before mutating any state. The generation
    in force is the only authority for the authorization map: the update is
    built from `current_generation().config` and published through
    `publish_generation_if_current`, so a writer that loses a race with a newer
    generation publishes nothing, emits no audit record, and `app.state.config`
    is never replaced by this route.
    `consumer_authorization` is mandatory: a body carrying only
    `expected_generation` (optionally `ttl_seconds`) is rejected with 422, not
    treated as a 200 no-op. `ttl_seconds` is validated BEFORE the mandatory
    `expected_generation` is compared against the generation in force, so an
    invalid TTL is a 422 even when the generation is stale; a stale value with
    a valid TTL is rejected with 409 even for a would-be no-op.

    Returns ``{"status": "ok", "persistent": false, "changed": <bool>,
    "previous_generation", "new_generation", "changed_count", "effective_at",
    "baseline_hash"}``; a stale `expected_generation` or a lost publish race
    returns a 409 JSONResponse ``{"error": "generation_conflict",
    "expected_generation": n, "current_generation": m}``. Always runtime-only
    (no file write).
    """
    body: dict[str, Any] = await request.json()
    new_consumer_authorization, expected_generation = _parse_authorization_update(body)

    current_gen = current_generation()
    if current_gen is None:
        raise HTTPException(
            status_code=503, detail="no authorization generation is published yet"
        )

    # TTL validation runs before the generation comparison is acted on
    # (ADR-013 Decision Detail 13): an invalid ttl_seconds is a 422 even when
    # expected_generation is stale.
    ttl_seconds = _validate_ttl_seconds(
        body.get("ttl_seconds"), current_gen.config.authz_max_ttl_seconds
    )

    if expected_generation != current_gen.generation:
        return _generation_conflict(expected_generation, current_gen.generation)

    # The generation in force is the only authority for the authorization map:
    # the read, the build, and the publish all concern this one snapshot.
    config = current_gen.config
    replacements: dict[str, Any] = {
        "consumer_authorization": new_consumer_authorization
    }

    # Determine if the update is a no-op by comparing against current config
    changed = False
    counts: dict[str, int] = {}
    current = config.consumer_authorization or {}
    if new_consumer_authorization != current:
        changed = True
        counts["consumer_authorization"] = _changed_count(
            current, new_consumer_authorization
        )

    if not changed:
        logger.info("admin: topics authorization no-op; nothing published")
        return {
            "status": "ok",
            "persistent": False,
            "changed": False,
            "previous_generation": current_gen.generation,
            "new_generation": current_gen.generation,
            "changed_count": 0,
            "effective_at": current_gen.effective_at,
            "baseline_hash": current_gen.baseline_hash,
        }

    # EventBusConfig is a frozen dataclass — build a replacement instance
    # rather than mutating the existing one. Build the replacement principal
    # map and generation snapshot from it before publishing anything, so a
    # failed build leaves the previous config and principal generation fully
    # active.
    new_config = dataclasses.replace(config, **replacements)
    new_gen = _next_generation(current_gen, new_config, ttl_seconds)
    if not publish_generation_if_current(current_gen, new_gen):
        # Another writer published while this request built its generation, so
        # this one loses the race: no publish, no audit record.
        competitor = current_generation()
        logger.info("admin: topics authorization publish lost a generation race")
        return _generation_conflict(
            expected_generation,
            competitor.generation if competitor is not None else None,
        )
    new_generation_number = new_gen.generation
    baseline_hash = new_gen.baseline_hash

    logger.info("admin: topics authorization updated")

    # Emit authorization-change audit record for effective changes
    detail_parts = [f"{name}:{count}" for name, count in counts.items()]
    detail_parts.append("persistent:false")
    log_authorization_change(
        consumer_id="admin",
        request_id=request.state.request_id,
        route="/admin/topics/authorization",
        target="topics_authorization",
        detail=";".join(detail_parts),
        actor=principal.token_fingerprint,
        previous_generation=current_gen.generation,
        new_generation=new_generation_number,
    )

    return {
        "status": "ok",
        "persistent": False,
        "changed": True,
        "previous_generation": current_gen.generation,
        "new_generation": new_generation_number,
        "changed_count": sum(counts.values()),
        "effective_at": new_gen.effective_at,
        "baseline_hash": baseline_hash,
    }


def _validate_decommission_body(body: object) -> None:
    """Validate the decommission request body: a JSON object with no keys.

    The route takes no body data — the path names the consumer and the
    timestamp is EventBus-generated — so a missing, non-object, or key-carrying
    body is a 422 rather than an ignored payload.
    """
    if not isinstance(body, dict):
        raise HTTPException(
            status_code=422, detail="request body must be a JSON object"
        )
    if body:
        unexpected = ", ".join(sorted(str(key) for key in body))
        raise HTTPException(
            status_code=422, detail=f"unexpected request body keys: {unexpected}"
        )


@router.post("/admin/consumers/{consumer_id}/decommission", response_model=None)
async def decommission_consumer(
    request: Request,
    consumer_id: str,
    principal: Principal = Depends(require_role(Role.ADMIN)),
) -> dict[str, Any]:
    """Decommission a retention participant (ADR-006 Decision Detail 18).

    Updates the existing `retention_participants` row to `decommissioned` and
    never inserts, so an unknown `consumer_id` is a 404 rather than a
    side effect. A decommissioned participant no longer blocks purge; the
    retention purge then removes the Event-scoped `consumer_delivery` and
    `dlq_outbox` rows it was holding, while its per-consumer `consumer_offsets`
    row stays in place. `updated_at` is EventBus-generated; a second call
    reports `changed: false` with HTTP 200. The effective change is audited
    through `log_privileged_action`.
    """
    raw = await request.body()
    if not raw:
        _validate_decommission_body(None)
    try:
        body: Any = json.loads(raw)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=422, detail="request body must be a JSON object"
        ) from None
    _validate_decommission_body(body)

    db = get_db(request)
    updated_at = now_iso()

    def _decommission() -> str | None:
        """Read the prior status and apply the update in one lock acquisition.

        Returns the prior status, or None when the consumer is unknown.
        """
        row = db.execute(
            "SELECT status FROM retention_participants WHERE consumer_id = ?",
            (consumer_id,),
        ).fetchone()
        if row is None:
            return None
        previous = str(row["status"])
        if previous != "decommissioned":
            db.execute(
                "UPDATE retention_participants SET status = 'decommissioned', updated_at = ? "
                "WHERE consumer_id = ?",
                (updated_at, consumer_id),
            )
            db.commit()
        return previous

    previous_status = await run_with_db_lock(_decommission)
    if previous_status is None:
        raise HTTPException(
            status_code=404, detail=f"consumer not found: {consumer_id}"
        )

    changed = previous_status != "decommissioned"
    if changed:
        log_privileged_action(
            consumer_id=consumer_id,
            request_id=request.state.request_id,
            route="/admin/consumers/{consumer_id}/decommission",
            target=consumer_id,
            detail="status:decommissioned",
            actor=principal.token_fingerprint,
        )
        logger.info("admin: consumer decommissioned: consumer_id=%s", consumer_id)

    return {
        "consumer_id": consumer_id,
        "status": "decommissioned",
        "changed": changed,
    }
