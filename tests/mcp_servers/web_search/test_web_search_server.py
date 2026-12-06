"""tests/test_web_search_server.py

HTTP-boundary test: confirms `web_search_server.py`'s
`@app.exception_handler(WebSearchUpstreamError)` catches every new exception
subclass raised deep in the dispatch chain and returns a 502 Bad Gateway.
`search_duckduckgo` is monkeypatched at the point `service.py` looks it up
(no real network I/O).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from mcp_servers import dispatch
from mcp_servers.audit import hash_query_value
from mcp_servers.web_search import web_search_server
from mcp_servers.web_search import web_search_service as service
from mcp_servers.web_search.web_search_models import (
    BrowserFetchResponse,
    BrowserHttpStatusError,
    BrowserUnsupportedContentError,
    WebSearchNetworkError,
    WebSearchParseError,
    WebSearchProviderError,
    WebSearchTimeoutError,
)

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    server key as its `service` (Plan row 24, REQ-001). The retired logger capture is the
    recorded event list, so an assertion reads the contract event through the fixture.
    """
    fixture = build_audit_fixture(service="web_search")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


def records(fixture: AuditClientFixture) -> list[dict[str, str]]:
    """The recorded events as contract dict views."""
    return [dataclasses.asdict(event) for event in fixture.events]


class TestCallToolErrorClassification:
    @pytest.mark.parametrize(
        "exc_cls",
        [
            WebSearchTimeoutError,
            WebSearchNetworkError,
            WebSearchProviderError,
            WebSearchParseError,
        ],
    )
    def test_exception_subclass_returns_502(
        self, monkeypatch: pytest.MonkeyPatch, exc_cls: type[Exception]
    ) -> None:
        async def _raise(*args: object, **kwargs: object) -> None:
            raise exc_cls("boom")

        monkeypatch.setattr(
            "mcp_servers.web_search.web_search_service.search_duckduckgo", _raise
        )
        client = TestClient(web_search_server.app, headers=MCP_TEST_AUTH_HEADERS)

        resp = client.post(
            "/v1/call_tool", json={"name": "search_web", "args": {"query": "q"}}
        )

        assert resp.status_code == 502
        assert resp.json() == {"error": "boom"}


class TestBrowserFetchErrorClassification:
    def test_disallowed_domain_returns_403(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # browser_fetch is gated on _cfg.browser_allowed_domains being
        # non-empty (_web_search_tool_availability) — the real config has
        # none configured, which would otherwise report the tool as disabled
        # before ever reaching the per-domain check this test targets.
        monkeypatch.setattr(
            web_search_server._cfg, "browser_allowed_domains", ["example.com"]
        )
        client = TestClient(web_search_server.app, headers=MCP_TEST_AUTH_HEADERS)

        resp = client.post(
            "/v1/call_tool",
            json={
                "name": "browser_fetch",
                "args": {"url": "https://not-allowed.example/"},
            },
        )

        assert resp.status_code == 403

    def test_bad_scheme_returns_200_with_is_error(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # BrowserValidationError is a ValueError subclass, so
        # mcp_servers.dispatch.dispatch_tool() catches it before it can reach
        # the @app.exception_handler(BrowserValidationError) 422 handler —
        # exactly like search_web's own ValueError (validation) path, which
        # also surfaces as a 200 response with is_error=True rather than an
        # HTTP error status. This mirrors the pre-merge standalone
        # browser-mcp server's behavior (it used the same shared dispatch_tool()).
        monkeypatch.setattr(
            web_search_server._cfg, "browser_allowed_domains", ["example.com"]
        )
        client = TestClient(web_search_server.app, headers=MCP_TEST_AUTH_HEADERS)

        resp = client.post(
            "/v1/call_tool",
            json={"name": "browser_fetch", "args": {"url": "ftp://example.com/"}},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["is_error"] is True
        assert "Validation error" in body["result"]


class TestBrowserFetchToolsEndpoint:
    def test_tools_endpoint_lists_both_tools_under_web_search_server_key(self) -> None:
        """include_disabled=true: this test environment has an empty
        browser_allowed_domains, so REQ-005's default filtering would otherwise
        omit browser_fetch and this assertion would fail on a real gap instead
        of exercising the intended server_key/listing behavior."""
        client = TestClient(web_search_server.app, headers=MCP_TEST_AUTH_HEADERS)

        resp = client.get("/v1/tools?include_disabled=true")

        assert resp.status_code == 200
        tools = {t["name"]: t for t in resp.json()["tools"]}
        assert "search_web" in tools
        assert "browser_fetch" in tools
        assert tools["search_web"]["server_key"] == "web_search"
        assert tools["browser_fetch"]["server_key"] == "web_search"

    def test_include_disabled_false_omits_browser_fetch_when_domains_empty(
        self,
    ) -> None:
        client = TestClient(web_search_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.get("/v1/tools?include_disabled=false")
        names = {t["name"] for t in resp.json()["tools"]}
        assert "browser_fetch" not in names
        assert "search_web" in names

    def test_disabled_code_matches_browser_fetch_when_domains_empty(self) -> None:
        client = TestClient(web_search_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.get(
            "/v1/tools?include_disabled=true&disabled_code=browser_allowed_domains+is+empty"
        )
        names = {t["name"] for t in resp.json()["tools"]}
        assert names == {"browser_fetch"}


class TestBrowserFetchDispatchSuccess:
    def test_success_returns_200(self, monkeypatch: pytest.MonkeyPatch) -> None:
        mock_result = BrowserFetchResponse(
            text="ok",
            truncated=False,
            url="https://example.com/page",
            status_code=200,
            elapsed_sec=0.1,
        )

        async def _fake(args: dict[str, object]) -> BrowserFetchResponse:
            return mock_result

        monkeypatch.setattr(service, "fetch_browser", _fake)
        client = TestClient(web_search_server.app, headers=MCP_TEST_AUTH_HEADERS)

        resp = client.post(
            "/v1/call_tool",
            json={"name": "browser_fetch", "args": {"url": "https://example.com/page"}},
        )

        assert resp.status_code == 200


class TestBrowserFetchAuditErrorType:
    """The audit `error_type` of a fetch failure equals the metrics `error_type`."""

    _CASES = [
        (BrowserHttpStatusError("x", 301, "redirect"), "http_redirect"),
        (BrowserHttpStatusError("x", 404, "client_error"), "http_client_error"),
        (BrowserHttpStatusError("x", 429, "rate_limited"), "http_rate_limited"),
        (BrowserHttpStatusError("x", 503, "server_error"), "http_server_error"),
        (BrowserHttpStatusError("x", 199, "other"), "http_other"),
        (
            BrowserUnsupportedContentError("x", "application/pdf"),
            "unsupported_content",
        ),
    ]

    @pytest.mark.parametrize(("exc", "expected"), _CASES)
    def test_the_classifier_returns_the_documented_type(
        self, exc: Exception, expected: str
    ) -> None:
        assert web_search_server._classify_upstream_error(exc) == expected

    @pytest.mark.parametrize(("exc", "expected"), _CASES)
    def test_the_server_and_service_vocabularies_agree(
        self, exc: Exception, expected: str
    ) -> None:
        assert service._classify_browser_error(exc) == expected
        assert web_search_server._classify_upstream_error(exc) == expected

    @pytest.mark.parametrize(("exc", "expected"), _CASES)
    def test_a_failing_fetch_is_a_502_and_the_audit_carries_the_type(
        self, monkeypatch: pytest.MonkeyPatch, exc: Exception, expected: str
    ) -> None:
        fixture = build_audit_fixture(service="web_search")
        monkeypatch.setattr(dispatch, "_audit_client", fixture.client)

        async def _raise(*args: object, **kwargs: object) -> None:
            raise exc

        def records() -> list[dict[str, str]]:
            return [dataclasses.asdict(event) for event in fixture.events]

        monkeypatch.setattr(service, "_provider_fetch_browser", _raise)
        monkeypatch.setattr(
            web_search_server._cfg, "browser_allowed_domains", ["example.com"]
        )
        client = TestClient(web_search_server.app, headers=MCP_TEST_AUTH_HEADERS)

        resp = client.post(
            "/v1/call_tool",
            json={"name": "browser_fetch", "args": {"url": "https://example.com/"}},
        )

        assert resp.status_code == 502
        assert len(records()) == 1
        assert records()[0]["error_code"] == expected


class TestDisabledAndEnvelopeRejectionsAreAudited:
    """A disabled-tool call and a malformed envelope each leave exactly one record."""

    @staticmethod
    def _capture(monkeypatch: pytest.MonkeyPatch) -> Callable[[], list[dict[str, str]]]:
        fixture = build_audit_fixture(service="web_search")
        monkeypatch.setattr(dispatch, "_audit_client", fixture.client)

        def records() -> list[dict[str, str]]:
            return [dataclasses.asdict(event) for event in fixture.events]

        return records

    def test_a_disabled_tool_is_rejected_and_audited_once(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        records = self._capture(monkeypatch)
        monkeypatch.setattr(web_search_server._cfg, "browser_allowed_domains", [])
        client = TestClient(web_search_server.app, headers=MCP_TEST_AUTH_HEADERS)

        resp = client.post(
            "/v1/call_tool",
            json={
                "name": "browser_fetch",
                "args": {"url": "https://example.com/?token=SECRET"},
                "session_id": "ignored",
            },
            headers={"x-session-id": "sess-9"},
        )

        assert resp.status_code == 200
        assert resp.json()["is_error"] is True
        assert "Tool disabled" in resp.json()["result"]
        assert len(records()) == 1
        assert records()[0]["outcome"] == "rejected"
        assert records()[0]["error_code"] == "tool_disabled"
        assert records()[0]["session_id"] == "sess-9"
        assert (
            records()[0]["target_id"]
            == f"sha256:{hash_query_value('https://example.com')}"
        )
        assert "SECRET" not in str(records())

    def test_a_malformed_envelope_is_rejected_and_audited_once(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        records = self._capture(monkeypatch)
        client = TestClient(web_search_server.app, headers=MCP_TEST_AUTH_HEADERS)

        resp = client.post("/v1/call_tool", json={"args": {"query": "q"}})

        assert resp.status_code == 422
        assert len(records()) == 1
        assert records()[0]["outcome"] == "rejected"
        assert records()[0]["error_code"] == "validation_error"
        assert records()[0]["target_id"] == "-"

    def test_an_unauthenticated_malformed_request_is_not_audited(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        records = self._capture(monkeypatch)
        client = TestClient(web_search_server.app)

        resp = client.post("/v1/call_tool", json={"args": {}})

        assert resp.status_code == 401
        assert records() == []

    def test_another_route_keeps_the_default_validation_response_unaudited(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        records = self._capture(monkeypatch)
        client = TestClient(web_search_server.app, headers=MCP_TEST_AUTH_HEADERS)

        resp = client.get("/v1/tools", params={"include_disabled": "not-a-bool"})

        assert resp.status_code == 422
        assert records() == []
