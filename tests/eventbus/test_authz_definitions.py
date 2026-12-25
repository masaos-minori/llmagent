"""Pins the authorization decisions of eventbus: denials, audit fields, hash, duplicates."""

from __future__ import annotations

import asyncio
import dataclasses
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from eventbus import auth
from eventbus.auth import Principal, Role
from eventbus.config import (
    TOKEN_FIELD_NAMES,
    EventBusConfig,
    authorization_baseline_hash,
)
from fastapi import FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient

_TOKEN_FIELDS = TOKEN_FIELD_NAMES


def _config(**overrides: Any) -> EventBusConfig:
    values: dict[str, Any] = {
        "port": 8015,
        "db_path": "db",
        "storage_dir": "s",
        "deadletter_dir": "d",
        "max_retry": 3,
        "auth_token": "t-auth",
    }
    values.update(overrides)
    return EventBusConfig(**values)


def _request() -> Any:
    return SimpleNamespace(
        state=SimpleNamespace(request_id="rid"), url=SimpleNamespace(path="/r")
    )


def _principal(roles: set[Role], grants: set[tuple[str, str]]) -> Principal:
    return Principal(frozenset(roles), frozenset(grants), "fp")


@pytest.fixture
def audit(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    monkeypatch.setattr(auth, "log_auth_failure", lambda **kw: records.append(kw))
    return records


def _expected(consumer_id: str, target: str, error_type: str) -> dict[str, str]:
    return {
        "consumer_id": consumer_id,
        "request_id": "rid",
        "route": "/r",
        "target": target,
        "error_type": error_type,
        "detail": "",
    }


def test_role_denial(audit: list[dict[str, str]]) -> None:
    check = auth.require_role(Role.OPERATOR)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(check(_request(), _principal({Role.PUBLISHER}, set())))
    assert (exc.value.status_code, exc.value.headers) == (403, None)
    assert exc.value.detail == "Forbidden: requires operator role"
    assert audit == [_expected("", "operator", auth.AUTHORIZATION_FAILED)]


@pytest.mark.parametrize(
    ("roles", "grants", "consumer_id", "topics", "detail", "target", "error_type"),
    [
        (
            {Role.OPERATOR},
            {("c", "t")},
            "c",
            ["t"],
            "Forbidden: a Consumer-scoped credential is required",
            "c",
            auth.CONSUMER_IDENTITY_REJECTED,
        ),
        (
            {Role.CONSUMER},
            set(),
            "c",
            [],
            "Forbidden: a Consumer-scoped credential is required",
            "c",
            auth.CONSUMER_IDENTITY_REJECTED,
        ),
        (
            {Role.CONSUMER},
            {("c", "t")},
            "other",
            [],
            "Forbidden: consumer_id 'other' not allowed",
            "other",
            auth.CONSUMER_IDENTITY_REJECTED,
        ),
        (
            {Role.CONSUMER},
            {("c", "t")},
            "c",
            ["t", "u"],
            "Forbidden: topic 'u' not allowed",
            "u",
            auth.TOPIC_AUTHORIZATION_REJECTED,
        ),
        (
            {Role.CONSUMER},
            {("c", "t")},
            "",
            ["u"],
            "Forbidden: topic 'u' not allowed",
            "u",
            auth.TOPIC_AUTHORIZATION_REJECTED,
        ),
    ],
)
def test_consumer_denial(
    audit: list[dict[str, str]],
    roles: set[Role],
    grants: set[tuple[str, str]],
    consumer_id: str,
    topics: list[str],
    detail: str,
    target: str,
    error_type: str,
) -> None:
    with pytest.raises(HTTPException) as exc:
        auth.authorize_consumer_access(
            _request(), _principal(roles, grants), consumer_id, topics
        )
    assert (exc.value.status_code, exc.value.headers) == (403, None)
    assert exc.value.detail == detail
    assert audit == [_expected(consumer_id, target, error_type)]


def test_baseline_hash_value_is_fixed() -> None:
    cfg = _config(consumer_authorization={"b": ["y", "x", "y"], "a": ["x"]})
    assert authorization_baseline_hash(cfg) == (
        "75804b971d12158d1053e80d7ffa65cc86e9a1fa77d2cae4762eb3b1e0bf9761"
    )


@pytest.mark.parametrize("name", _TOKEN_FIELDS[1:])
def test_every_token_field_is_checked_for_duplicates(name: str) -> None:
    cfg = _config(consumer_authorization={}, **{name: "t-auth"})
    with pytest.raises(ValueError) as exc:
        auth._build_principal_map(cfg)
    assert str(exc.value) == (
        "eventbus config duplicate token: "
        f"{', '.join(sorted(['auth_token', name]))} share a non-empty value. "
        "Each token field must hold a distinct value."
    )


def test_token_field_list_covers_every_token_setting() -> None:
    declared = {
        f.name for f in dataclasses.fields(EventBusConfig) if f.name.endswith("_token")
    }
    assert declared == set(_TOKEN_FIELDS)


def test_resolve_principal_returns_the_published_principal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stored = _principal({Role.OPERATOR}, set())
    generation = SimpleNamespace(principals={"tok": stored})
    monkeypatch.setattr(auth, "current_generation", lambda: generation)
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="tok")
    assert asyncio.run(auth.resolve_principal(_request(), credentials)) is stored


def test_request_id_is_a_fresh_uuid4() -> None:
    app = FastAPI()
    auth.attach_request_id_middleware(app)

    @app.get("/x")
    def _x(request: Request) -> str:
        return str(request.state.request_id)

    client = TestClient(app)
    first, second = client.get("/x"), client.get("/x")
    assert first.json() == first.headers["X-Request-Id"] != second.json()
    assert UUID(first.json()).version == 4
