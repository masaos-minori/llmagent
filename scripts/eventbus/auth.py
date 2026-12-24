"""scripts/eventbus/auth.py"""

from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass, field
from enum import StrEnum

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.middleware.base import BaseHTTPMiddleware

from eventbus.audit import (
    AUTHENTICATION_FAILED,
    AUTHORIZATION_FAILED,
    CONSUMER_IDENTITY_REJECTED,
    TOPIC_AUTHORIZATION_REJECTED,
    log_auth_failure,
)
from eventbus.config import EventBusConfig, authorization_baseline_hash

logger = logging.getLogger(__name__)

HTTPBearerDep = HTTPBearer(auto_error=False)


class Role(StrEnum):
    """Roles a bearer token can grant: publisher, consumer, operator, monitoring, admin."""

    PUBLISHER = "publisher"
    CONSUMER = "consumer"
    OPERATOR = "operator"
    MONITORING = "monitoring"
    ADMIN = "admin"


@dataclass(frozen=True)
class Principal:
    """Authenticated identity carrying roles, consumer grants, and token fingerprint."""

    roles: frozenset[Role]
    # Explicit (consumer_id, topic) pairs; an empty set is deny-all
    consumer_grants: frozenset[tuple[str, str]]
    token_fingerprint: str  # non-secret identifier for audit logging

    def topics_for(self, consumer_id: str) -> frozenset[str]:
        """Return the topics granted to one consumer_id."""
        return frozenset(t for c, t in self.consumer_grants if c == consumer_id)

    def is_granted(self, consumer_id: str, topic: str) -> bool:
        """Return True when the (consumer_id, topic) pair is granted."""
        return (consumer_id, topic) in self.consumer_grants


@dataclass(frozen=True)
class AuthzGeneration:
    """Immutable authorization generation snapshot.

    One generation is in force at a time. Every effective authorization update
    publishes a new generation with generation+1; a failed rebuild publishes
    nothing and the previous generation stays in force.
    """

    generation: int
    config: EventBusConfig
    # Keyed by raw token, so it never appears in a repr
    principals: dict[str, Principal] = field(repr=False)
    # Unix epoch when this generation became effective
    effective_at: float
    # authorization_baseline_hash of the config this generation carries
    baseline_hash: str
    # (consumer_id, topic, expires_at_epoch) TTL grants; empty for the baseline
    expiries: frozenset[tuple[str, str, float]] = frozenset()


# The one AuthzGeneration in force; None until the lifespan publishes the baseline.
_CURRENT_GENERATION: AuthzGeneration | None = None

# Roles held by the shared auth_token and the admin_token. Never includes CONSUMER.
_CONTROL_PLANE_ROLES: frozenset[Role] = frozenset(
    {Role.OPERATOR, Role.MONITORING, Role.ADMIN}
)

# Per-role token config field -> the single Role it grants
_PER_ROLE_TOKEN_FIELDS: tuple[tuple[str, Role], ...] = (
    ("publisher_token", Role.PUBLISHER),
    ("consumer_token", Role.CONSUMER),
    ("operator_token", Role.OPERATOR),
    ("monitoring_token", Role.MONITORING),
)


def _derive_token_fingerprint(token: str) -> str:
    """Derive a non-secret fingerprint from a raw token value.

    Uses SHA-256 hash prefix to avoid exposing raw token values in logs.
    """
    return hashlib.sha256(token.encode()).hexdigest()[:16]


class SharedConsumerTokenError(ValueError):
    """The shared consumer_token cannot be bound to one of several consumers."""


def _reject_duplicate_tokens(config: EventBusConfig) -> None:
    """Raise when two distinct token fields share a non-empty value.

    Runs before the principal map is built. Names the colliding fields only; never
    interpolates or logs the values.
    """
    seen: dict[str, list[str]] = {}
    for name in (
        "auth_token",
        "publisher_token",
        "consumer_token",
        "operator_token",
        "monitoring_token",
        "admin_token",
    ):
        value = getattr(config, name)
        if value:
            seen.setdefault(value, []).append(name)
    for consumer_id, token in config.consumer_tokens.items():
        seen.setdefault(token, []).append(f"consumer_tokens.{consumer_id}")
    for fields in seen.values():
        if len(fields) > 1:
            raise ValueError(
                "eventbus config duplicate token: "
                f"{', '.join(sorted(fields))} share a non-empty value. "
                "Each token field must hold a distinct value."
            )


def _authorized_pairs(
    consumer_authorization: dict[str, list[str]] | None,
) -> set[tuple[str, str]]:
    """Expand the authorization mapping into (consumer_id, topic) pairs.

    An empty mapping yields an empty set (deny-all), distinct from a missing key,
    which the caller refuses when a consumer credential is configured.
    """
    pairs: set[tuple[str, str]] = set()
    for consumer_id, consumer_topics in (consumer_authorization or {}).items():
        pairs.update((consumer_id, topic) for topic in consumer_topics)
    return pairs


def _build_principal_map(config: EventBusConfig) -> dict[str, Principal]:
    """Build the token-to-Principal map from config without publishing it.

    Builds the entire map into a fresh local dict. If building raises (e.g.
    consumer_token without consumer_authorization, or a duplicate token), nothing
    has been published and the previous generation stays in force.

    Replaces the old _TOKEN_CONSUMER_MAP / _TOKEN_TOPIC_MAP / _TOKEN_ROLE_MAP
    design with a single Principal-based lookup table.
    """

    _reject_duplicate_tokens(config)

    # Build the new map into a fresh local dict — do NOT touch the published generation yet.
    new_map: dict[str, Principal] = {}

    # The shared auth_token and admin_token are control-plane credentials: they hold
    # only the Operator, Monitoring, and Admin roles. They never hold the Consumer
    # role (ADR-013 INV-02/INV-07), so no superuser bypasses consumer identity or
    # topic authorization, and they carry no Publisher role either.
    if config.auth_token:
        new_map[config.auth_token] = Principal(
            roles=_CONTROL_PLANE_ROLES,
            consumer_grants=frozenset(),
            token_fingerprint=_derive_token_fingerprint(config.auth_token),
        )

    # consumer_authorization is expanded into explicit (consumer_id, topic)
    # pairs. A consumer_tokens credential gets only its own consumer's pairs.
    # The shared consumer_token cannot name a consumer, so it is allowed only
    # while the mapping holds at most one (ADR-013 INV-02).
    consumer_authorization = config.consumer_authorization

    consumer_token = config.consumer_token
    if (consumer_token or config.consumer_tokens) and consumer_authorization is None:
        raise ValueError(
            "consumer_token or consumer_tokens is configured but "
            "consumer_authorization is missing. "
            "Add consumer_authorization to config/eventbus.toml before starting."
        )
    if consumer_token and len(consumer_authorization or {}) > 1:
        raise SharedConsumerTokenError(
            "consumer_token is shared but consumer_authorization names more than "
            "one consumer_id. Configure one credential per consumer_id in "
            "consumer_tokens."
        )

    pairs = _authorized_pairs(consumer_authorization)
    consumer_grants = frozenset(pairs)

    # Each per-role token grants only its own role. Grants are attached only to a
    # principal holding the CONSUMER role; any other principal is bound to nothing.
    for name, role in _PER_ROLE_TOKEN_FIELDS:
        token = getattr(config, name)
        if not token:
            continue
        new_map[token] = Principal(
            roles=frozenset({role}),
            consumer_grants=consumer_grants if role == Role.CONSUMER else frozenset(),
            token_fingerprint=_derive_token_fingerprint(token),
        )

    for consumer_id, token in config.consumer_tokens.items():
        new_map[token] = Principal(
            roles=frozenset({Role.CONSUMER}),
            consumer_grants=frozenset(p for p in pairs if p[0] == consumer_id),
            token_fingerprint=_derive_token_fingerprint(token),
        )

    # admin_token holds the same control-plane roles as auth_token and no Consumer role.
    admin_token = config.admin_token
    if admin_token:
        new_map[admin_token] = Principal(
            roles=_CONTROL_PLANE_ROLES,
            consumer_grants=frozenset(),
            token_fingerprint=_derive_token_fingerprint(admin_token),
        )

    return new_map


def build_and_publish_generation(config: EventBusConfig) -> None:
    """Build the principals map and publish it as a new AuthzGeneration.

    Builds the whole map and the baseline hash first, then publishes one
    immutable generation through publish_generation(), so concurrent readers
    never observe an empty map window and a build error leaves the previous
    generation in force. The first call at startup publishes the baseline
    generation (generation 0); every later effective call publishes
    generation+1.
    """
    new_map = _build_principal_map(config)
    previous = _CURRENT_GENERATION
    generation = 0 if previous is None else previous.generation + 1
    publish_generation(
        AuthzGeneration(
            generation=generation,
            config=config,
            principals=new_map,
            effective_at=time.time(),
            baseline_hash=authorization_baseline_hash(config),
        )
    )


def publish_generation(new_generation: AuthzGeneration) -> None:
    """Atomically publish a fully built AuthzGeneration.

    Called after the new generation is completely built. A single module-level
    assignment under the GIL ensures concurrent readers never observe an empty
    map window.
    """
    global _CURRENT_GENERATION
    _CURRENT_GENERATION = new_generation


def publish_generation_if_current(
    expected: AuthzGeneration | None, new_generation: AuthzGeneration
) -> bool:
    """Publish `new_generation` only while `expected` is still the generation in force.

    Compares `_CURRENT_GENERATION is expected` by identity, not by generation
    number: a caller that built its update from a generation another writer
    already replaced loses the race and publishes nothing. The compare and the
    assignment contain no `await`, so no other coroutine can run between them
    and the function is atomic on the event loop. It is process-local (ADR-013
    Decision Detail 16): it guards this process's module global only.

    Returns `True` when the new generation was published, `False` when it was
    not. `expected` is `None` only before the baseline is published, and is
    treated like any other value: the publish succeeds only when the module
    global is also `None`.
    """
    global _CURRENT_GENERATION
    if _CURRENT_GENERATION is not expected:
        return False
    _CURRENT_GENERATION = new_generation
    return True


def current_generation() -> AuthzGeneration | None:
    """Return the AuthzGeneration in force, or None before the baseline publishes."""
    return _CURRENT_GENERATION


async def resolve_principal(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(HTTPBearerDep),
) -> Principal:
    """Resolve a bearer token to a Principal, or raise 401."""
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Missing Authorization header",
            headers={"WWW-Authenticate": 'Bearer realm="eventbus"'},
        )

    token = credentials.credentials

    generation = current_generation()
    principals = generation.principals if generation is not None else {}

    if token not in principals:
        logger.warning("Authentication failed: invalid Bearer token")
        log_auth_failure(
            consumer_id="",
            request_id=request.state.request_id,
            route=request.url.path,
            target="token",
            error_type=AUTHENTICATION_FAILED,
            detail="",
        )
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing Bearer token",
            headers={"WWW-Authenticate": 'Bearer realm="eventbus"'},
        )

    principal = principals[token]
    token_fp = _derive_token_fingerprint(token)

    return Principal(
        roles=principal.roles,
        consumer_grants=principal.consumer_grants,
        token_fingerprint=token_fp,
    )


def require_role(role: Role):
    """FastAPI dependency factory: verify caller's principal has the required role."""

    async def _check_role(
        request: Request,
        principal: Principal = Depends(resolve_principal),
    ) -> Principal:
        if role not in principal.roles:
            logger.warning(
                "Authorization failed: requires %s, caller has %s",
                role,
                principal.roles,
            )
            log_auth_failure(
                consumer_id="",
                request_id=request.state.request_id,
                route=request.url.path,
                target=role.value,
                error_type=AUTHORIZATION_FAILED,
                detail="",
            )
            raise HTTPException(
                status_code=403, detail=f"Forbidden: requires {role} role"
            )
        return principal

    return _check_role


def authorize_consumer_access(
    request: Request,
    principal: Principal,
    consumer_id: str,
    topics: list[str],
) -> None:
    """Raise HTTP 403 unless every (consumer_id, topic) pair is granted.

    The single authorization decision shared by subscribe, ACK and NACK. No
    principal bypasses it (ADR-013 INV-02, INV-07): a principal must hold the
    CONSUMER role and explicit grants; an empty grant set is deny-all. An empty
    consumer_id is left to the route's own 400, but its topics must still be
    granted to some consumer of the principal.
    """
    if Role.CONSUMER not in principal.roles or not principal.consumer_grants:
        logger.warning("Authorization failed: Consumer-scoped credential required")
        log_auth_failure(
            consumer_id=consumer_id,
            request_id=request.state.request_id,
            route=request.url.path,
            target=consumer_id,
            error_type=CONSUMER_IDENTITY_REJECTED,
            detail="",
        )
        raise HTTPException(
            status_code=403,
            detail="Forbidden: a Consumer-scoped credential is required",
        )

    if consumer_id and not principal.topics_for(consumer_id):
        logger.warning(
            "Authorization failed: consumer_id=%s not allowed for this caller",
            consumer_id,
        )
        log_auth_failure(
            consumer_id=consumer_id,
            request_id=request.state.request_id,
            route=request.url.path,
            target=consumer_id,
            error_type=CONSUMER_IDENTITY_REJECTED,
            detail="",
        )
        raise HTTPException(
            status_code=403,
            detail=f"Forbidden: consumer_id '{consumer_id}' not allowed",
        )

    for topic in topics:
        if consumer_id:
            granted = principal.is_granted(consumer_id, topic)
        else:
            granted = any(t == topic for _, t in principal.consumer_grants)
        if not granted:
            logger.warning(
                "Authorization failed: topic=%s not allowed for this caller", topic
            )
            log_auth_failure(
                consumer_id=consumer_id,
                request_id=request.state.request_id,
                route=request.url.path,
                target=topic,
                error_type=TOPIC_AUTHORIZATION_REJECTED,
                detail="",
            )
            raise HTTPException(
                status_code=403,
                detail=f"Forbidden: topic '{topic}' not allowed",
            )


def effective_topics(
    principal: Principal, consumer_id: str, requested: list[str]
) -> list[str]:
    """Return the requested topics, or the consumer's granted topics when none.

    The caller has already passed authorize_consumer_access, so an omitted topic
    list narrows to the grants instead of meaning "all topics".
    """
    if requested:
        return list(requested)
    return sorted(principal.topics_for(consumer_id))


async def require_consumer_identity(
    request: Request,
    consumer_id: str = "",
    topics: list[str] | None = None,
    principal: Principal = Depends(resolve_principal),
) -> Principal:
    """FastAPI dependency: verify caller is authorized for consumer_id and topics."""
    authorize_consumer_access(request, principal, consumer_id, topics or [])
    return principal


def attach_request_id_middleware(app: FastAPI) -> None:
    """Register X-Request-Id middleware on a FastAPI app.

    Authentication is delegated to endpoint dependencies via resolve_principal().
    This middleware only injects X-Request-Id into responses.
    Unlike mcp_servers.server.attach_auth_middleware, which authenticates a Bearer
    token, this function performs no authentication.
    """

    from fastapi import (
        Request,  # noqa: F401 — used only as a type annotation on the nested middleware function's parameter below
    )

    async def _request_id_middleware(request: Request, call_next):  # noqa: ANN001,ANN202 — call_next's type is internal to Starlette and not worth importing solely for this annotation
        """Inject X-Request-Id into response headers."""
        req_id = str(__import__("uuid").uuid4())
        request.state.request_id = req_id
        response = await call_next(request)
        response.headers["X-Request-Id"] = req_id
        return response

    app.add_middleware(BaseHTTPMiddleware, dispatch=_request_id_middleware)
