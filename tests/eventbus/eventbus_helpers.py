"""Shared helpers for Event Bus tests."""

from __future__ import annotations

from collections.abc import Generator, Iterable
from pathlib import Path
from typing import TYPE_CHECKING, Any

import httpx
import pytest
from fastapi.testclient import TestClient

if TYPE_CHECKING:
    from eventbus.auth import AuthzGeneration, Principal

# ids and topics used by the Event Bus tests; Consumer routes admit only principals
# with explicit authorizations (ADR-013 INV-02), so these are granted explicitly.
TEST_CONSUMER_IDS = (
    "consumer-A",
    "consumer-B",
    "consumer-a",
    "consumer-b",
    "consumer_a",
    "consumer_b",
    "consumer_c",
    "c1",
    "test-consumer",
    "dup-health",
    "resume-consumer",
    "reconnect-test",
    "overflow-test",
    "duplicate",
    "default-consumer",
    "svc-A",
    "shared-consumer",
    "ordered-consumer",
    "oof-route-consumer",
    "consumer-mono",
    "consumer1",
    "consumer2",
    "test-precedence",
    "probe-consumer",
    "svc-A",
    "svc-B",
    "svc-C",
    "svc-new",
    "svc-old",
    "svc-reuse",
    "svc-gap",
    "A",
    "B",
)
TEST_TOPICS = (
    "t",
    "t1",
    "t2",
    "a",
    "test",
    "test.topic",
    "target",
    "other",
    "empty",
    "precedence",
    "resume",
    "orders",
    "users",
    "boundary",
    "overlap",
    "resume2",
    "ack",
    "ack_test",
    "crash",
    "dlq",
    "dlq_edge",
    "dlq_multi",
    "dlq_promo",
)


def consumer_credentials(
    consumer_ids: Iterable[str], token: str = "test-token"
) -> dict[str, str]:
    """Give each consumer_id its own distinct test credential."""
    return {c: f"{token}-consumer-{c}" for c in consumer_ids}


def eventbus_test_tokens(token: str = "test-token") -> dict[str, Any]:
    """Config kwargs giving each role its own distinct test token.

    Every non-empty token field holds a distinct value and grants exactly its
    own role (ADR-013 INV-02 and INV-07). The shared
    ``auth_token`` holds only control-plane roles; the per-role tokens grant
    PUBLISHER, CONSUMER, OPERATOR, and MONITORING respectively. The consumer
    role has one credential per consumer_id, each bound to its topics.
    """
    return {
        "auth_token": f"{token}-control",
        "publisher_token": f"{token}-pub",
        # "c1" holds a credential with no baseline grant; admin updates grant it
        "consumer_tokens": consumer_credentials((*TEST_CONSUMER_IDS, "c1"), token),
        "operator_token": f"{token}-operator",
        "monitoring_token": f"{token}-monitor",
        "consumer_authorization": {c: list(TEST_TOPICS) for c in TEST_CONSUMER_IDS},
    }


def eventbus_auth_headers(
    role: str, consumer_id: str = "test-consumer"
) -> dict[str, str]:
    """Return an Authorization header dict presenting the token for ``role``.

    ``role`` is the role name (e.g. ``"publisher"``, ``"consumer"``,
    ``"operator"``, ``"monitoring"``); the matching ``<role>_token`` from
    :func:`eventbus_test_tokens` is presented as the bearer credential; the
    consumer role presents the credential of ``consumer_id``. Use this
    so each request carries the token for exactly the role the endpoint requires
    instead of one global token that would grant every role.
    """
    tokens = eventbus_test_tokens()
    if role == "consumer":
        return {"Authorization": f"Bearer {tokens['consumer_tokens'][consumer_id]}"}
    return {"Authorization": f"Bearer {tokens[f'{role}_token']}"}


class ConsumerCredentialAuth(httpx.Auth):
    """Present the credential of the request's own ``consumer_id``.

    For clients that act for several consumers in one test. Only a test Consumer
    credential is replaced, so a request carrying another role's token, or naming
    a consumer with no credential, is sent unchanged and is still refused.
    """

    def __init__(self, consumer_ids: Iterable[str] = TEST_CONSUMER_IDS) -> None:
        self._tokens = consumer_credentials(consumer_ids)

    def auth_flow(
        self, request: httpx.Request
    ) -> Generator[httpx.Request, httpx.Response]:
        tokens = self._tokens
        consumer_id = request.url.params.get("consumer_id", "")
        presented = request.headers.get("Authorization", "")
        if consumer_id in tokens and presented.startswith(
            "Bearer test-token-consumer-"
        ):
            request.headers["Authorization"] = f"Bearer {tokens[consumer_id]}"
        yield request


def eventbus_test_config(
    tmp_path: Path,
    *,
    max_retry: int = 3,
    sse_idle_timeout: float | None = None,
    token: str = "test-token",
) -> Any:
    """Build an EventBusConfig for test use.

    Returns a configured EventBusConfig instance with test tokens and paths
    derived from ``tmp_path``. This is a private test helper (not a leading
    underscore) because the restart test file imports it across modules.
    """
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=max_retry,
        **eventbus_test_tokens(token),
    )
    if sse_idle_timeout is not None:
        # The constructor validates the idle timeout against the heartbeat
        # interval, so a short value is assigned after construction.
        object.__setattr__(cfg, "sse_idle_timeout", sse_idle_timeout)
    return cfg


def make_eventbus_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    max_retry: int = 3,
    sse_idle_timeout: float | None = None,
    default_role: str = "publisher",
) -> Any:
    """Build a TestClient whose default Authorization header carries ``default_role``.

    The Event Bus enforces one-role-per-token, so a single global header can only
    carry one role. Callers that exercise more than one role must pass the correct
    header per call via :func:`eventbus_auth_headers`; ``default_role`` covers the
    common case where a test starts with (and mostly stays on) one role.

    The returned client must be entered as a context manager
    (``with make_eventbus_client(...) as c``): the production lifespan then starts
    the application and its shutdown sequence stops it. The helper builds no app
    state itself.
    """
    from eventbus import app as eb_app

    cfg = eventbus_test_config(
        tmp_path,
        max_retry=max_retry,
        sse_idle_timeout=sse_idle_timeout,
        token="test-token",
    )
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    client = TestClient(eb_app.app)
    client.auth = ConsumerCredentialAuth()
    client.headers["Authorization"] = eventbus_auth_headers(default_role)[
        "Authorization"
    ]
    return client


def eventbus_two_lifecycle_clients(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Any:
    """Yield (open_client, snapshots).

    open_client() enters TestClient(eb_app.app) so the production lifespan builds and
    tears down app.state; each entry appends (app.state.db, app.state.broker) to
    snapshots. Callers open two sequential lifecycles on the same tmp_path database.
    """
    from contextlib import contextmanager

    from eventbus import app as eb_app

    cfg = eventbus_test_config(tmp_path)
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    snapshots: list[tuple[Any, Any]] = []

    @contextmanager
    def open_client() -> Any:
        with TestClient(eb_app.app) as client:
            client.auth = ConsumerCredentialAuth()
            client.headers["Authorization"] = eventbus_auth_headers("publisher")[
                "Authorization"
            ]
            snapshots.append((eb_app.app.state.db, eb_app.app.state.broker))
            yield client

    yield open_client, snapshots


def current_principals() -> dict[str, Principal]:
    """Return the principals map of the AuthzGeneration currently in force.

    Mirrors the production fail-closed read: with no generation published there
    are no principals, so this returns an empty dict.
    """
    from eventbus import auth

    generation = auth.current_generation()
    return generation.principals if generation is not None else {}


def publish_derived_generation(
    overrides: dict[str, Principal],
    removed: frozenset[str] = frozenset(),
) -> AuthzGeneration:
    """Build and publish the next complete generation derived from the current one.

    Injection tests publish test principals through this instead of mutating any
    module-level map: the next generation copies the current principals with
    ``overrides`` applied and ``removed`` tokens dropped, then is published in
    one ``publish_generation()`` call, so concurrent readers never observe a
    partial state. Raises RuntimeError when no generation is published yet —
    injection tests must run after the lifespan baseline exists.
    """
    import time

    from eventbus import auth
    from eventbus.auth import AuthzGeneration

    current = auth.current_generation()
    if current is None:
        raise RuntimeError("no generation published to derive from")
    merged = {**current.principals, **overrides}
    principals = {token: p for token, p in merged.items() if token not in removed}
    generation = AuthzGeneration(
        generation=current.generation + 1,
        config=current.config,
        principals=principals,
        effective_at=time.time(),
        baseline_hash=current.baseline_hash,
        expiries=current.expiries,
    )
    auth.publish_generation(generation)
    return generation


def injectable_clock(start: float = 1_700_000_000.0) -> tuple[Any, Any]:
    """Return a controllable `(clock, advance)` pair for deterministic expiry tests.

    `clock()` reports the controlled unix epoch; `advance(seconds)` moves it
    forward. Passed as the TTL sweep's `clock` argument so expiry tests never
    sleep on wall-clock time.
    """
    state = {"now": start}

    def clock() -> float:
        return state["now"]

    def advance(seconds: float) -> None:
        state["now"] += seconds

    return clock, advance


@pytest.fixture()
def reset_generation_state() -> Any:
    """Snapshot the in-force AuthzGeneration and re-publish it on teardown.

    Restores the generation counter and the principals binding after tests that
    publish generations or rebuild the maps, so generation state does not leak
    between tests. Import this fixture into the test module that needs it;
    registration stays out of tests/eventbus/conftest.py.
    """
    from eventbus import auth

    before = auth.current_generation()
    yield
    if before is not None:
        auth.publish_generation(before)


def post_topics_authorization(
    client: Any,
    body: dict[str, Any],
    *,
    expected_generation: int | None = None,
    ttl_seconds: int | None = None,
    headers: dict[str, str] | None = None,
) -> Any:
    """POST /admin/topics/authorization with generation-aware request building.

    `expected_generation` defaults to the generation currently in force; pass an
    explicit value to exercise 409 conflict handling. `ttl_seconds` is sent only
    when provided. `headers` carries the admin credential for this request.
    """
    from eventbus import auth

    payload = dict(body)
    if expected_generation is None:
        generation = auth.current_generation()
        expected_generation = generation.generation if generation is not None else 0
    payload["expected_generation"] = expected_generation
    if ttl_seconds is not None:
        payload["ttl_seconds"] = ttl_seconds
    return client.post("/admin/topics/authorization", json=payload, headers=headers)
