"""tests/mcp_servers/web_search/test_web_search_call_tool_validation.py

Wire-level unknown-field coverage for the web-search tools (REQ-002, REQ-003): the request
models `scripts/mcp_servers/web_search/web_search_tools.py` registers under the `TOOL_LIST`
names reject an extra key on the wire, and a rejected call reaches neither the dispatch nor a
provider. The model boundary itself is asserted in
`tests/mcp_servers/web_search/test_web_search_models.py`; this module proves the wire path that
boundary now enforces, and that a refused call moves no health or metrics counter.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from typing import Any, cast

import pytest
from fastapi.testclient import TestClient
from mcp_servers import dispatch
from mcp_servers.web_search import health, metrics, web_search_models, web_search_server

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS

EXTRA_VALUE = "leaked-value"


def _no_dispatch(name: str, args: object, **kwargs: object) -> None:
    """Fail loudly if a rejected call reaches the dispatch layer.

    Without this the wire tests would call a real provider when validation wrongly
    accepts the arguments. `call_tool`'s generic handler catches the raised
    AssertionError, so a wrongly accepted call shows up as the wrong outcome in the
    audit record rather than as a network call.
    """
    raise AssertionError("dispatch must not be called for a rejected call")


@pytest.fixture(autouse=True)
def _reset_health() -> Iterator[None]:
    """Reset both before AND after each test, the way test_web_search_health.py does.

    The provider health and metrics singletons are process-global, so a leaked degraded
    state from another module would make the unmoved-counter assertions order-dependent.
    """
    health.reset()
    metrics.reset()
    health.reset_browser()
    metrics.reset_browser()
    yield
    health.reset()
    metrics.reset()
    health.reset_browser()
    metrics.reset_browser()


@pytest.fixture
def audit_stub(monkeypatch: pytest.MonkeyPatch) -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    server key as its `service` (Plan row 24, REQ-001). The boundary refuses a call with no
    client bound, so the wire tests need one.
    """
    fixture = build_audit_fixture(service="web_search")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """A TestClient over the web-search server with `browser_fetch` left enabled.

    The disabled-tool gate answers before the argument boundary, so the allowlist is set
    only so a rejected `browser_fetch` call is attributable to the model check.
    """
    monkeypatch.setattr(
        web_search_server._cfg, "browser_allowed_domains", ["example.com"]
    )
    return TestClient(web_search_server.app, headers=MCP_TEST_AUTH_HEADERS)


def records(fixture: AuditClientFixture) -> list[dict[str, str]]:
    """The recorded events as contract dict views."""
    return [dataclasses.asdict(event) for event in fixture.events]


class TestWebSearchCallToolUnknownField:
    """A call rejected at the argument boundary: the response names the model and the field,
    never the value, and exactly one audit record carries the rejection."""

    def _post(
        self, client: TestClient, name: str, args: dict[str, Any]
    ) -> dict[str, Any]:
        resp = client.post("/v1/call_tool", json={"name": name, "args": args})
        assert resp.status_code == 200
        return cast("dict[str, Any]", resp.json())

    def test_unknown_field_on_search_web(
        self, client: TestClient, audit_stub: AuditClientFixture
    ) -> None:
        data = self._post(
            client, "search_web", {"query": "python", "bogus_key": EXTRA_VALUE}
        )
        assert data["is_error"] is True
        result = data["result"]
        assert result.startswith("Validation error: ")
        assert "model SearchRequest" in result
        assert "bogus_key" in result
        assert EXTRA_VALUE not in result
        # The query text is not echoed either (mcp_04_01 error-shape note).
        assert "python" not in result

        call = records(audit_stub)[0]
        assert len(records(audit_stub)) == 1
        assert call["outcome"] == "rejected"
        assert call["error_code"] == "validation_error"

    def test_unknown_field_on_browser_fetch(
        self, client: TestClient, audit_stub: AuditClientFixture
    ) -> None:
        data = self._post(
            client,
            "browser_fetch",
            {"url": "https://example.com/a", "bogus_key": EXTRA_VALUE},
        )
        assert data["is_error"] is True
        result = data["result"]
        assert result.startswith("Validation error: ")
        assert "model BrowserFetchRequest" in result
        assert "bogus_key" in result
        assert EXTRA_VALUE not in result
        assert "example.com" not in result

        call = records(audit_stub)[0]
        assert len(records(audit_stub)) == 1
        assert call["outcome"] == "rejected"
        assert call["error_code"] == "validation_error"

    def test_mistyped_max_results(
        self, client: TestClient, audit_stub: AuditClientFixture
    ) -> None:
        data = self._post(
            client, "search_web", {"query": "python", "max_results": "not-a-number"}
        )
        assert data["is_error"] is True
        result = data["result"]
        assert "model SearchRequest" in result
        assert "invalid fields: max_results" in result

        call = records(audit_stub)[0]
        assert len(records(audit_stub)) == 1
        assert call["outcome"] == "rejected"
        assert call["error_code"] == "validation_error"

    def test_max_results_above_the_configured_limit(
        self,
        client: TestClient,
        audit_stub: AuditClientFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # The bound is the configured ceiling, so a caller value above it is refused at the
        # boundary instead of being clamped by the service. The bound is fixed at import time by
        # the Field constraint on the registered model, so this module must not be run while
        # another module has reloaded web_search_models under a patched config; that leaves the
        # patched bound on the module object while tool_validators still validates against the
        # class registered at first import (test_web_search_models.py restores the patch before
        # its restore reload).
        monkeypatch.setattr(web_search_server, "_dispatch_web_tool", _no_dispatch)
        limit = web_search_models._cfg.max_results_limit
        data = self._post(
            client, "search_web", {"query": "python", "max_results": limit + 1}
        )
        assert data["is_error"] is True
        result = data["result"]
        assert "model SearchRequest" in result
        assert "invalid fields: max_results" in result

        call = records(audit_stub)[0]
        assert len(records(audit_stub)) == 1
        assert call["outcome"] == "rejected"
        assert call["error_code"] == "validation_error"

    def test_counters_are_unmoved_by_a_rejected_call(
        self, client: TestClient, audit_stub: AuditClientFixture
    ) -> None:
        before = (metrics.snapshot(), metrics.browser_snapshot())
        data = self._post(
            client, "search_web", {"query": "python", "bogus_key": EXTRA_VALUE}
        )
        assert data["is_error"] is True
        assert metrics.snapshot() == before[0]
        assert metrics.browser_snapshot() == before[1]
        assert not health.is_degraded()
        assert not health.is_browser_degraded()


class TestRejectedCallOrdering:
    """REQ-003: a rejected call is refused before dispatch, so no provider is reached."""

    def test_dispatch_not_reached_when_rejected(
        self,
        client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
        audit_stub: AuditClientFixture,
    ) -> None:
        def _spy(name: str, args: object, **kwargs: object) -> None:
            raise AssertionError("dispatch must not be called for a rejected call")

        monkeypatch.setattr(web_search_server, "_dispatch_web_tool", _spy)
        resp = client.post(
            "/v1/call_tool",
            json={
                "name": "search_web",
                "args": {"query": "python", "bogus_key": EXTRA_VALUE},
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_error"] is True
        assert "model SearchRequest" in data["result"]

        call = records(audit_stub)[0]
        assert len(records(audit_stub)) == 1
        assert call["outcome"] == "rejected"
        assert call["error_code"] == "validation_error"
