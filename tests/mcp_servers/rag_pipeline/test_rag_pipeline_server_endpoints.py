"""tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py

Characterization tests for scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py's
FastAPI wiring:
  - lifespan start/stop delegation to the shared service
  - GET  /v1/tools
  - POST /v1/call_tool (known and unknown tool)
  - POST /v1/call_tool audit record emission (mcp_tool_exec)
  - RagPipelineMCPServer.dispatch()

These tests lock the current, observed behavior of the thin FastAPI wiring layer before
refactoring. They monkeypatch the module-level `_service` singleton so no real pipeline,
HTTP client, or filesystem access occurs. Business logic (RagPipelineMCPService,
RagRunRequest/-Response, dispatch table contents) is already covered by
tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py; this file exists solely
to close the coverage gap on rag_pipeline_server.py's own route/dispatch/lifespan code.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import time
import uuid
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from audit_store.events import AuditEvent
from fastapi.testclient import TestClient
from mcp_servers import dispatch
from mcp_servers.audit import hash_query_value
from mcp_servers.rag_pipeline import rag_pipeline_health_probe as probe
from mcp_servers.rag_pipeline import rag_pipeline_server as server
from mcp_servers.rag_pipeline.rag_pipeline_models import RagPipelineConfig
from mcp_servers.rag_pipeline.rag_pipeline_service import RagPipelineMCPService
from rag.enums import PipelineOutcome
from rag.exceptions import RagPipelineError

from tests.conftest import AuditClientFixture, build_audit_fixture


def records(fixture: AuditClientFixture) -> list[dict[str, str]]:
    """The recorded events as contract dict views."""
    return [dataclasses.asdict(event) for event in fixture.events]


class _FakeService:
    """Minimal stand-in for RagPipelineMCPService, exposing only what
    rag_pipeline_server.py touches."""

    def __init__(self) -> None:
        self.start = AsyncMock()
        self.stop = AsyncMock()
        self._dispatch_table: dict[str, Any] = {}

    def get_dispatch_table(self) -> dict[str, Any]:
        return self._dispatch_table


@pytest.fixture
def fake_service(monkeypatch: pytest.MonkeyPatch) -> _FakeService:
    svc = _FakeService()
    monkeypatch.setattr(server, "_service", svc)
    return svc


_PROBE_TARGET = (
    "mcp_servers.rag_pipeline.rag_pipeline_health_probe.probe_embed_reachable"
)


def _stub_probe(monkeypatch: pytest.MonkeyPatch, state: str) -> AsyncMock:
    """Replace the embed probe with a call-recording stub returning `state`."""
    stub = AsyncMock(return_value=state)
    monkeypatch.setattr(_PROBE_TARGET, stub)
    return stub


def _stub_config(monkeypatch: pytest.MonkeyPatch, cfg: dict[str, Any]) -> None:
    """Make ConfigLoader().load(...) return `cfg` for the health check."""

    class _Loader:
        def load(self, _name: str) -> dict[str, Any]:
            return cfg

    monkeypatch.setattr("shared.config_loader.ConfigLoader", lambda: _Loader())


class _CountingCaller:
    """Embed transport stub that records each GET and answers with `status_code`."""

    def __init__(self, status_code: int = 200) -> None:
        self.calls = 0
        self._status_code = status_code

    async def get(self, _url: str, timeout: float) -> Any:
        self.calls += 1
        return type("_Resp", (), {"status_code": self._status_code})()


class _CountingCaller:
    """Embed transport stub that records each GET and answers with `status_code`."""

    def __init__(self, status_code: int = 200) -> None:
        self.calls = 0
        self._status_code = status_code

    async def get(self, _url: str, timeout: float) -> Any:
        self.calls += 1
        return type("_Resp", (), {"status_code": self._status_code})()


class _CountingCaller:
    """Embed transport stub that records each GET and answers with `status_code`."""

    def __init__(self, status_code: int = 200) -> None:
        self.calls = 0
        self._status_code = status_code

    async def get(self, _url: str, timeout: float) -> Any:
        self.calls += 1
        return type("_Resp", (), {"status_code": self._status_code})()


class _HangingCaller:
    """Embed transport stub that never answers."""

    async def get(self, _url: str, timeout: float) -> Any:
        await asyncio.Event().wait()


def _capture_audit(monkeypatch: pytest.MonkeyPatch) -> AuditClientFixture:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    server key as its `service` (Plan row 24, REQ-001). The retired logger capture is the
    recorded event list, so an assertion reads the contract event through the fixture.
    """
    fixture = build_audit_fixture(service="rag_pipeline")
    monkeypatch.setattr(dispatch, "_audit_client", fixture.client)
    return fixture


def _audit_records(audit_logger: AuditClientFixture) -> list[dict[str, str]]:
    """The contract events the boundary client appended, as dict views (REQ-005)."""
    return [dataclasses.asdict(event) for event in audit_logger.events]


@pytest.fixture
def client(fake_service: _FakeService) -> TestClient:
    # fake_service dependency ensures _service is patched before lifespan runs.
    return TestClient(
        server.app, headers={"Authorization": f"Bearer {server._cfg.auth_token}"}
    )


class TestInboundAuth:
    def test_server_has_a_non_empty_token_in_tests(self) -> None:
        assert server._cfg.auth_token

    def test_missing_authorization_header_is_rejected(
        self, fake_service: _FakeService
    ) -> None:
        resp = TestClient(server.app).get("/v1/tools")
        assert resp.status_code == 401
        assert resp.json() == {"error": "Unauthorized"}

    def test_wrong_token_is_rejected_before_dispatch(
        self, fake_service: _FakeService
    ) -> None:
        handler = AsyncMock(return_value="ok result")
        fake_service._dispatch_table["rag_run_pipeline"] = handler
        resp = TestClient(server.app).post(
            "/v1/call_tool",
            json={"name": "rag_run_pipeline", "args": {}},
            headers={"Authorization": "Bearer wrong-token"},
        )
        assert resp.status_code == 401
        handler.assert_not_awaited()

    def test_x_rag_token_header_is_not_accepted(
        self, fake_service: _FakeService
    ) -> None:
        resp = TestClient(server.app).get(
            "/v1/tools", headers={"X-RAG-Token": server._cfg.auth_token}
        )
        assert resp.status_code == 401

    def test_correct_token_is_accepted(self, client: TestClient) -> None:
        assert client.get("/v1/tools").status_code == 200


class TestLifespan:
    def test_start_and_stop_delegate_to_service(
        self, fake_service: _FakeService
    ) -> None:
        with TestClient(server.app):
            fake_service.start.assert_awaited_once()
            fake_service.stop.assert_not_awaited()
        fake_service.stop.assert_awaited_once()


_DB_PROBE_TARGET = "mcp_servers.rag_pipeline.rag_pipeline_health_probe.probe_rag_db"
_LLM_PROBE_TARGET = (
    "mcp_servers.rag_pipeline.rag_pipeline_health_probe.probe_llm_reachable"
)


def _use_config(monkeypatch: pytest.MonkeyPatch, **overrides: Any) -> None:
    """Make the process configuration (`server._cfg`) the one the health check reads."""
    base = {
        "embed_url": "http://embed.invalid:8081",
        "llm_url": "http://llm.invalid:8080",
        "rag_db_path": "/secret/dir/rag.sqlite",
        "sqlite_vec_so": "/secret/ext/vec0.so",
    }
    monkeypatch.setattr(
        server,
        "_cfg",
        dataclasses.replace(RagPipelineConfig(), **{**base, **overrides}),
    )


def _stub_db(monkeypatch: pytest.MonkeyPatch, state: str = "ok") -> AsyncMock:
    stub = AsyncMock(return_value=state)
    monkeypatch.setattr(_DB_PROBE_TARGET, stub)
    return stub


def _stub_llm(monkeypatch: pytest.MonkeyPatch, state: str = "reachable") -> AsyncMock:
    stub = AsyncMock(return_value=state)
    monkeypatch.setattr(_LLM_PROBE_TARGET, stub)
    return stub


class TestHealthEndpoint:
    def test_all_dependencies_reachable_reports_ready(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _use_config(monkeypatch)
        embed = _stub_probe(monkeypatch, "reachable")
        _stub_db(monkeypatch)
        _stub_llm(monkeypatch)
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["dependencies"] == {}
        assert body["ready"] is True
        embed.assert_awaited_once_with("http://embed.invalid:8081")

    def test_unreachable_embed_url_reports_degraded_but_live(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _use_config(monkeypatch)
        _stub_probe(monkeypatch, "unreachable")
        _stub_db(monkeypatch)
        _stub_llm(monkeypatch)
        resp = client.get("/health")
        assert resp.status_code == 503
        body = resp.json()
        assert body["status"] == "degraded"
        assert body["dependencies"] == {"embed_url": "unreachable"}
        assert body["ready"] is False
        assert body["liveness"] is True
        assert body["restart_recommended"] is False
        assert body["operator_action_required"] is True

    def test_empty_embed_url_is_not_probed(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _use_config(monkeypatch, embed_url="")
        stub = _stub_probe(monkeypatch, "reachable")
        _stub_db(monkeypatch)
        _stub_llm(monkeypatch)
        resp = client.get("/health")
        assert resp.status_code == 503
        assert resp.json()["dependencies"] == {"embed_url": "not configured"}
        stub.assert_not_called()

    @pytest.mark.parametrize(
        ("state", "key"),
        [
            ("unreadable", "rag_db"),
            ("missing_table", "rag_db"),
            ("load_failed", "sqlite_vec"),
        ],
    )
    def test_database_and_extension_failures_degrade_readiness(
        self,
        client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
        state: str,
        key: str,
    ) -> None:
        _use_config(monkeypatch)
        _stub_probe(monkeypatch, "reachable")
        _stub_db(monkeypatch, state)
        _stub_llm(monkeypatch)
        resp = client.get("/health")
        assert resp.status_code == 503
        assert resp.json()["dependencies"] == {key: state}

    def test_llm_is_probed_only_when_a_stage_needs_it(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _use_config(monkeypatch, use_mqe=False, use_rerank=False, use_refiner=False)
        _stub_probe(monkeypatch, "reachable")
        _stub_db(monkeypatch)
        llm = _stub_llm(monkeypatch, "unreachable")
        assert client.get("/health").status_code == 200
        llm.assert_not_called()

    def test_unreachable_llm_degrades_when_rerank_is_enabled(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _use_config(monkeypatch, use_rerank=True)
        _stub_probe(monkeypatch, "reachable")
        _stub_db(monkeypatch)
        _stub_llm(monkeypatch, "unreachable")
        resp = client.get("/health")
        assert resp.status_code == 503
        assert resp.json()["dependencies"] == {"llm_url": "unreachable"}

    def test_probe_fault_is_unreachable_not_config_failure(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _use_config(monkeypatch)
        stub = _stub_probe(monkeypatch, "reachable")
        stub.side_effect = RuntimeError("boom")
        _stub_db(monkeypatch)
        _stub_llm(monkeypatch)
        resp = client.get("/health")
        assert resp.status_code == 503
        assert resp.json()["dependencies"] == {"embed_url": "unreachable"}

    def test_editing_the_toml_after_startup_does_not_change_the_probed_endpoint(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _use_config(monkeypatch)
        stub = _stub_probe(monkeypatch, "reachable")
        _stub_db(monkeypatch)
        _stub_llm(monkeypatch)

        class _Loader:
            def load(self, _name: str) -> dict[str, Any]:
                return {"embed_url": "http://changed.invalid:1"}

        monkeypatch.setattr("shared.config_loader.ConfigLoader", lambda: _Loader())
        client.get("/health")
        stub.assert_awaited_once_with("http://embed.invalid:8081")

    def test_dependency_values_and_body_carry_no_path_or_host(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _use_config(monkeypatch)
        _stub_probe(monkeypatch, "unreachable")
        _stub_db(monkeypatch, "load_failed")
        _stub_llm(monkeypatch, "unreachable")
        text = client.get("/health").text
        for secret in ("/secret/dir", "/secret/ext", "embed.invalid", "llm.invalid"):
            assert secret not in text

    def test_fingerprint_comes_from_the_active_posture(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _use_config(monkeypatch)
        _stub_probe(monkeypatch, "reachable")
        _stub_db(monkeypatch)
        _stub_llm(monkeypatch)
        body = client.get("/health").json()
        assert body["security"]["fingerprint"] == (server._security_posture.fingerprint)

    def test_shipped_config_llm_url_reaches_health_probe(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The shipped config file, loaded fresh, is the value the handler hands to the LLM probe (REQ-003).

        `RagPipelineConfig.load()` reads `config/rag_pipeline_mcp_server.toml` and its `auth_token` is
        an env reference, so both token variables are set before the load; the tool token is set to the
        value the `client` fixture authenticated with, so the request stays valid against the swapped
        configuration. The assertion compares the probe argument with `cfg.llm_url` rather than a host
        literal: this case guards the wiring, and the host pairing belongs to
        `tests/mcp_servers/test_llm_endpoint_agreement.py`.
        """
        monkeypatch.setenv("MCP_RAG_PIPELINE_AUTH_TOKEN", server._cfg.auth_token)
        monkeypatch.setenv("MCP_RAG_PIPELINE_CONTROL_TOKEN", "test-control-token")
        cfg = RagPipelineConfig.load()
        monkeypatch.setattr(server, "_cfg", cfg)
        _stub_probe(monkeypatch, "reachable")
        _stub_db(monkeypatch)
        llm = _stub_llm(monkeypatch)
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["dependencies"] == {}
        assert body["ready"] is True
        llm.assert_awaited_once_with(cfg.llm_url)


class TestEmbedProbe:
    @pytest.fixture(autouse=True)
    def _fresh_cache(self) -> None:
        probe.reset_cache()

    def test_ok_answer_is_reachable(self) -> None:
        caller = _CountingCaller(200)
        state = asyncio.run(
            probe.probe_embed_reachable("http://embed.invalid:8081/", caller=caller)
        )
        assert state == "reachable"

    def test_non_200_answer_is_unreachable(self) -> None:
        caller = _CountingCaller(503)
        state = asyncio.run(
            probe.probe_embed_reachable("http://embed.invalid:8081", caller=caller)
        )
        assert state == "unreachable"

    def test_hanging_transport_resolves_within_the_timeout(self) -> None:
        started = time.monotonic()
        state = asyncio.run(
            probe.probe_embed_reachable(
                "http://embed.invalid:8081", caller=_HangingCaller(), timeout=0.05
            )
        )
        assert state == "unreachable"
        assert time.monotonic() - started < 1.0

    def test_repeated_calls_within_the_ttl_issue_one_request(self) -> None:
        caller = _CountingCaller(200)

        async def _poll() -> list[str]:
            return [
                await probe.probe_embed_reachable(
                    "http://embed.invalid:8081", caller=caller
                )
                for _ in range(3)
            ]

        assert asyncio.run(_poll()) == ["reachable"] * 3
        assert caller.calls == 1

    def test_reset_cache_forces_a_new_request(self) -> None:
        caller = _CountingCaller(200)
        asyncio.run(
            probe.probe_embed_reachable("http://embed.invalid:8081", caller=caller)
        )
        probe.reset_cache()
        asyncio.run(
            probe.probe_embed_reachable("http://embed.invalid:8081", caller=caller)
        )
        assert caller.calls == 2


class TestToolsListEndpoint:
    def test_lists_rag_run_pipeline_with_server_key(self, client: TestClient) -> None:
        resp = client.get("/v1/tools")
        assert resp.status_code == 200
        body = resp.json()
        assert "schema_version" in body
        names = {t["name"]: t for t in body["tools"]}
        assert "rag_run_pipeline" in names
        assert names["rag_run_pipeline"]["server_key"] == "rag_pipeline"

    def test_embed_url_unset_disables_pipeline_tools_only(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(server, "_cfg", RagPipelineConfig(embed_url=""))
        resp = client.get("/v1/tools?include_disabled=true")
        assert resp.status_code == 200
        names = {t["name"]: t for t in resp.json()["tools"]}
        assert names["rag_run_pipeline"]["enabled"] is False
        assert (
            names["rag_run_pipeline"]["disabled_reason"]
            == "embed_url is not configured"
        )
        assert names["rag_debug_pipeline"]["enabled"] is False
        assert names["rag_list_documents"]["enabled"] is True
        assert names["rag_delete_document"]["enabled"] is True

    def test_include_disabled_false_omits_disabled_tool(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(server, "_cfg", RagPipelineConfig(embed_url=""))
        resp = client.get("/v1/tools?include_disabled=false")
        names = {t["name"] for t in resp.json()["tools"]}
        assert "rag_run_pipeline" not in names
        assert "rag_list_documents" in names

    def test_disabled_code_filters_to_matching_tools(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(server, "_cfg", RagPipelineConfig(embed_url=""))
        resp = client.get(
            "/v1/tools?include_disabled=true&disabled_code=embed_url+is+not+configured"
        )
        names = {t["name"] for t in resp.json()["tools"]}
        assert names == {"rag_run_pipeline", "rag_debug_pipeline"}


class TestCallToolDisabledGate:
    def test_disabled_tool_returns_error_without_dispatch(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(server, "_cfg", RagPipelineConfig(embed_url=""))
        handler = AsyncMock(return_value="ok result")
        fake_service._dispatch_table["rag_run_pipeline"] = handler
        resp = client.post(
            "/v1/call_tool", json={"name": "rag_run_pipeline", "args": {}}
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_error"] is True
        assert "embed_url is not configured" in body["result"]
        handler.assert_not_awaited()

    def test_disabled_tool_record_reports_the_rejected_call(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        audit_logger = _capture_audit(monkeypatch)
        monkeypatch.setattr(server, "_cfg", RagPipelineConfig(embed_url=""))
        fake_service._dispatch_table["rag_run_pipeline"] = AsyncMock(
            return_value="ok result"
        )
        resp = client.post(
            "/v1/call_tool", json={"name": "rag_run_pipeline", "args": {}}
        )
        assert resp.status_code == 200
        assert resp.json()["is_error"] is True
        # The single emission in the dispatch `finally` records a call that never ran: the tool was
        # refused before the handler, so the record carries the refusal, not a result.
        records = _audit_records(audit_logger)
        assert len(records) == 1
        assert records[0]["outcome"] == "rejected"
        assert records[0]["error_code"] == "tool_disabled"


class TestCallToolEndpoint:
    def test_dispatches_known_tool(
        self, client: TestClient, fake_service: _FakeService
    ) -> None:
        handler = AsyncMock(return_value="ok result")
        fake_service._dispatch_table["rag_run_pipeline"] = handler
        resp = client.post(
            "/v1/call_tool",
            json={"name": "rag_run_pipeline", "args": {"query": "hi"}},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body == {
            "result": "ok result",
            "is_error": False,
            "dedup_state": "",
            "execution_mode": "applied",
            "side_effect_applied": False,
            "write_outcome": "",
            "error_type": "",
        }
        handler.assert_awaited_once_with({"query": "hi"})

    def test_unknown_tool_returns_error_result(
        self, client: TestClient, fake_service: _FakeService
    ) -> None:
        resp = client.post("/v1/call_tool", json={"name": "not_a_tool", "args": {}})
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_error"] is True
        assert "Unknown tool" in body["result"]

    def test_delete_document_emits_audit_record(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        audit_logger = _capture_audit(monkeypatch)
        url = "https://example.com/docs/a1b2c3"
        handler = AsyncMock(return_value=f"Deleted: {url}")
        fake_service._dispatch_table["rag_delete_document"] = handler
        resp = client.post(
            "/v1/call_tool",
            json={"name": "rag_delete_document", "args": {"url": url}},
            headers={"x-session-id": "sess-1", "x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.status_code == 200
        records = _audit_records(audit_logger)
        assert len(records) == 1
        record = records[0]
        assert record["event_type"] == "mcp_tool_exec"
        assert record["tool_name"] == "rag_delete_document"
        assert record["outcome"] == "ok"
        assert record["service"] == "rag_pipeline"
        assert record["session_id"] == "sess-1"
        assert record["request_id"] not in ("", "-")
        assert record["target_id"] == hash_query_value(url)
        assert record["error_code"] == ""

    def test_delete_document_target_is_truncated_to_80_chars(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        audit_logger = _capture_audit(monkeypatch)
        url = "https://example.com/" + "d" * 100
        handler = AsyncMock(return_value=f"Deleted: {url}")
        fake_service._dispatch_table["rag_delete_document"] = handler
        client.post(
            "/v1/call_tool",
            json={"name": "rag_delete_document", "args": {"url": url}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        records = _audit_records(audit_logger)
        assert len(records) == 1
        assert records[0]["target_id"] == hash_query_value(url[:80])

    def test_delete_not_found_is_audited_as_ok(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        audit_logger = _capture_audit(monkeypatch)
        url = "https://example.com/docs/missing"
        handler = AsyncMock(return_value=f"Not found: {url}")
        fake_service._dispatch_table["rag_delete_document"] = handler
        resp = client.post(
            "/v1/call_tool",
            json={"name": "rag_delete_document", "args": {"url": url}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.json()["is_error"] is False
        records = _audit_records(audit_logger)
        assert len(records) == 1
        assert records[0]["outcome"] == "ok"
        assert records[0]["error_code"] == ""

    def test_handler_error_emits_error_audit_record(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        audit_logger = _capture_audit(monkeypatch)
        handler = AsyncMock(side_effect=ValueError("bad url"))
        fake_service._dispatch_table["rag_delete_document"] = handler
        resp = client.post(
            "/v1/call_tool",
            json={"name": "rag_delete_document", "args": {"url": "https://x"}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.json()["is_error"] is True
        records = _audit_records(audit_logger)
        assert len(records) == 1
        assert records[0]["outcome"] == "error"
        assert records[0]["error_code"] == "validation_error"

    def test_invalid_limit_returns_structured_error(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A handler ValueError on the limit path maps to the structured error result (REQ-005)."""
        audit_logger = _capture_audit(monkeypatch)
        fake_service._dispatch_table["rag_list_documents"] = AsyncMock(
            side_effect=ValueError("rag_list_documents: limit must be >= 1")
        )
        resp = client.post(
            "/v1/call_tool",
            json={"name": "rag_list_documents", "args": {"limit": 0}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.status_code == 200
        assert resp.json()["is_error"] is True
        records = _audit_records(audit_logger)
        assert len(records) == 1
        assert records[0]["outcome"] == "error"
        assert records[0]["error_code"] == "validation_error"

    def test_audit_record_carries_no_document_content(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        audit_logger = _capture_audit(monkeypatch)
        url = "https://example.com/docs/secret"
        body_marker = "SECRET-DOC-BODY"
        handler = AsyncMock(return_value=f"Deleted: {url} {body_marker}")
        fake_service._dispatch_table["rag_delete_document"] = handler
        client.post(
            "/v1/call_tool",
            json={"name": "rag_delete_document", "args": {"url": url}},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        records = _audit_records(audit_logger)
        assert len(records) == 1
        assert body_marker not in json.dumps(records[0])
        assert set(records[0]) == {f.name for f in dataclasses.fields(AuditEvent)}

    def test_query_tool_record_carries_empty_target(
        self,
        client: TestClient,
        fake_service: _FakeService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        audit_logger = _capture_audit(monkeypatch)
        query = "user-secret-query"
        handler = AsyncMock(return_value="ok result")
        fake_service._dispatch_table["rag_run_pipeline"] = handler
        client.post(
            "/v1/call_tool", json={"name": "rag_run_pipeline", "args": {"query": query}}
        )
        records = _audit_records(audit_logger)
        assert len(records) == 1
        assert records[0]["target_id"] == ""
        assert query not in json.dumps(records[0])


def _outcome_service(
    monkeypatch: pytest.MonkeyPatch, outcome: PipelineOutcome, text: str
) -> RagPipelineMCPService:
    """The real service bound to a fake pipeline reporting `outcome`.

    The endpoint path reads the outcome through the service formatter, so the
    response reflects the structured outcome rather than a transport error.
    """
    pipeline = MagicMock()
    pipeline.augment = AsyncMock(return_value=text)
    pipeline.last_fetch_result = None
    pipeline.last_timings = {}
    pipeline.last_outcome = outcome

    svc = RagPipelineMCPService.__new__(RagPipelineMCPService)
    svc._http = MagicMock()
    svc._pipeline = pipeline
    svc._doc_mgr = MagicMock()
    monkeypatch.setattr(server, "_service", svc)
    return svc


class TestCallToolOutcomeMapping:
    """POST /v1/call_tool reports the structured outcome as a tool-level result (REQ-005)."""

    def test_failure_outcome_returns_error_result(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _outcome_service(monkeypatch, PipelineOutcome.FAILURE, "")
        resp = client.post(
            "/v1/call_tool",
            json={"name": "rag_run_pipeline", "args": {"query": "hi"}},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_error"] is True
        assert body["result"] == "Error: RAG pipeline failed"

    def test_service_error_message_carries_no_host_or_path(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        svc = _outcome_service(monkeypatch, PipelineOutcome.FAILURE, "")
        svc._pipeline.augment = AsyncMock(
            side_effect=RagPipelineError(
                "embed unreachable: http://localhost:9999/v1/embeddings /opt/llm/rag.db"
            )
        )
        resp = client.post(
            "/v1/call_tool",
            json={"name": "rag_run_pipeline", "args": {"query": "hi"}},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_error"] is True
        assert "http://localhost:9999" not in body["result"]
        assert "/opt/llm" not in body["result"]

    def test_zero_hit_search_returns_documented_text_non_error(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _outcome_service(monkeypatch, PipelineOutcome.EMPTY, "")
        resp = client.post(
            "/v1/call_tool",
            json={"name": "rag_run_pipeline", "args": {"query": "hi"}},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_error"] is False
        assert "No relevant documents" in body["result"]

    def test_degraded_run_returns_context_non_error(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _outcome_service(monkeypatch, PipelineOutcome.DEGRADED, "RAG context block")
        resp = client.post(
            "/v1/call_tool",
            json={"name": "rag_run_pipeline", "args": {"query": "hi"}},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_error"] is False
        assert body["result"] == "RAG context block"


class TestRagPipelineMCPServerDispatch:
    @pytest.mark.asyncio
    async def test_dispatch_routes_through_service_table(
        self, fake_service: _FakeService
    ) -> None:
        handler = AsyncMock(return_value="dispatched")
        fake_service._dispatch_table["rag_run_pipeline"] = handler
        instance = server.RagPipelineMCPServer()
        result = await instance.dispatch("rag_run_pipeline", {"query": "hi"})
        assert result.output == "dispatched"
        assert result.is_error is False
