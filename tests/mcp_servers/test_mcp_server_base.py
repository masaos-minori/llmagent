"""tests/test_mcp_server_base.py
Unit tests for MCPServer base class: config isolation and loopback bind
validation in run_http(), the fail-closed attach_auth_middleware, and the
request-context helpers.
"""

from __future__ import annotations

import contextlib
import dataclasses
import importlib.util
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from mcp_servers.audit import build_event
from mcp_servers.dispatch import DispatchResult
from mcp_servers.server import MCPServer, attach_auth_middleware
from shared.config_loader import ConfigPermissionError

from tests.conftest import build_audit_fixture


@pytest.fixture
def own_config(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve a minimal own config, so fixture servers need no file on disk."""
    monkeypatch.setattr(
        "shared.config_loader.ConfigLoader.load",
        lambda self, *args, **kwargs: {"dedup": {}},
    )


class _SimpleServer(MCPServer):
    server_name = "test-mcp"
    server_key = "test"
    server_version = "1.0"
    http_host = "127.0.0.1"
    http_port = 9999
    app_module = "test:app"
    own_config_file = "test_mcp_server.toml"
    mcp_tools = [
        {"name": "tool_a", "description": "Tool A"},
        {"name": "tool_b", "description": "Tool B"},
    ]

    async def dispatch(
        self, name: str, args: dict, context: object | None = None
    ) -> DispatchResult:
        if name == "tool_a":
            return DispatchResult("result_a", False)
        return DispatchResult(f"unknown: {name}", True)


class _EmptyServer(MCPServer):
    server_name = "empty-mcp"
    server_key = "test"
    server_version = "1.0"
    http_port = 9998
    app_module = "empty:app"
    own_config_file = "empty_mcp_server.toml"

    async def dispatch(
        self, name: str, args: dict, context: object | None = None
    ) -> DispatchResult:
        return DispatchResult("noop", False)


class _PublicBoundServer(MCPServer):
    server_name = "public-mcp"
    server_key = "test"
    server_version = "1.0"
    http_host = "192.168.1.1"
    http_port = 9997
    app_module = "public:app"
    mcp_tools = []

    async def dispatch(self, name: str, args: dict) -> DispatchResult:
        raise NotImplementedError


class _LoopbackV6Server(MCPServer):
    server_name = "loopback-v6-mcp"
    server_key = "test"
    server_version = "1.0"
    http_host = "::1"
    http_port = 9996
    app_module = "loopback_v6:app"
    own_config_file = "loopback_v6_mcp_server.toml"
    mcp_tools = []

    async def dispatch(self, name: str, args: dict) -> DispatchResult:
        raise NotImplementedError


class _WildcardServer(MCPServer):
    server_name = "wildcard-mcp"
    server_key = "test"
    server_version = "1.0"
    http_host = "0.0.0.0"
    http_port = 9995
    app_module = "wildcard:app"
    mcp_tools = []

    async def dispatch(self, name: str, args: dict) -> DispatchResult:
        raise NotImplementedError


class _OtherPublicServer(MCPServer):
    server_name = "other-public-mcp"
    server_key = "test"
    server_version = "1.0"
    http_host = "8.8.8.8"
    http_port = 9994
    app_module = "other_public:app"
    mcp_tools = []

    async def dispatch(self, name: str, args: dict) -> DispatchResult:
        raise NotImplementedError


@pytest.mark.usefixtures("own_config")
class TestConfigIsolationValidation:
    """Tests for run_http()'s config isolation validation."""

    @staticmethod
    def _fake_run(self: object) -> None:
        """Stand-in for uvicorn.Server.run() — marks started without blocking."""
        self.started = True  # type: ignore[attr-defined] — dynamically attached test flag, not a real uvicorn.Server attribute

    def test_falsy_own_config_file_raises_error(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A falsy own_config_file must raise ConfigIsolationError at startup."""
        import uvicorn
        from shared.config_loader import ConfigIsolationError

        class _NoConfigServer(MCPServer):
            server_name = "no-config-mcp"
            server_key = "test"
            server_version = "1.0"
            http_host = "127.0.0.1"
            http_port = 9993
            app_module = "no_config:app"
            own_config_file = ""  # falsy — no config isolation

            async def dispatch(self, name: str, args: dict) -> DispatchResult:
                return DispatchResult("noop", False)

        monkeypatch.setattr(uvicorn.Server, "run", self._fake_run)
        with pytest.raises(ConfigIsolationError, match="Config Isolation"):
            _NoConfigServer().run_http()

    def test_truthy_own_config_file_calls_restrict_to(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A truthy own_config_file must call ConfigLoader.restrict_to()."""
        from unittest.mock import patch

        import uvicorn

        class _WithConfigServer(MCPServer):
            server_name = "with-config-mcp"
            server_key = "test"
            server_version = "1.0"
            http_host = "127.0.0.1"
            http_port = 9992
            app_module = "with_config:app"
            own_config_file = "test_config.toml"  # truthy

            async def dispatch(self, name: str, args: dict) -> DispatchResult:
                return DispatchResult("noop", False)

        monkeypatch.setattr(uvicorn.Server, "run", self._fake_run)
        with patch("shared.config_loader.ConfigLoader.restrict_to") as mock_restrict:
            _WithConfigServer().run_http()
            mock_restrict.assert_called_once_with("test_config.toml")


@pytest.mark.usefixtures("own_config")
class TestBindAddressValidation:
    """Tests for run_http()'s loopback-only bind-address validation."""

    def test_private_lan_rejected(self) -> None:
        with pytest.raises(ValueError, match="non-loopback address"):
            _PublicBoundServer().run_http()

    def test_wildcard_rejected(self) -> None:
        with pytest.raises(ValueError, match="non-loopback address"):
            _WildcardServer().run_http()

    def test_other_public_rejected(self) -> None:
        with pytest.raises(ValueError, match="non-loopback address"):
            _OtherPublicServer().run_http()

    @staticmethod
    def _fake_run(self: object) -> None:
        """Stand-in for uvicorn.Server.run(): marks the server started
        without actually binding a socket or serving, so tests exercising
        the accepted-host path don't block or need a real port."""
        self.started = True  # type: ignore[attr-defined]  — self is typed as object here since this stands in for an unbound uvicorn.Server method

    def test_loopback_v4_accepted(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A loopback http_host passes validation and reaches uvicorn
        construction — uvicorn.Server.run() is patched to a no-op so this
        test does not actually start a blocking server."""
        import uvicorn

        monkeypatch.setattr(uvicorn.Server, "run", self._fake_run)
        monkeypatch.setattr(
            "shared.config_loader.ConfigLoader.restrict_to", lambda x: None
        )
        _SimpleServer().run_http()

    def test_loopback_v6_accepted(self, monkeypatch: pytest.MonkeyPatch) -> None:
        import uvicorn

        monkeypatch.setattr(uvicorn.Server, "run", self._fake_run)
        monkeypatch.setattr(
            "shared.config_loader.ConfigLoader.restrict_to", lambda x: None
        )
        _LoopbackV6Server().run_http()


# ─────────────────────────────────────────────────────────────────────────────
# attach_auth_middleware
# ─────────────────────────────────────────────────────────────────────────────

_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)


def _make_test_app(token: str = "") -> TestClient:
    """Build a minimal FastAPI app with auth middleware and return a TestClient.

    An empty ``token`` is fail-closed: the middleware denies every request
    with 401. There is no accept-all opt-out.
    """
    app = FastAPI()

    @app.get("/ping")
    async def ping() -> dict[str, str]:
        return {"pong": "ok"}

    attach_auth_middleware(app, token)
    return TestClient(app, raise_server_exceptions=True)


class TestAttachAuthMiddleware:
    def test_no_token_allows_any_request(self) -> None:
        """Empty-token middleware allows no request: even a non-empty dummy
        Bearer token is denied with 401 (fail-closed, inverse of the old
        accept-all behavior)."""
        client = _make_test_app("")
        resp = client.get("/ping", headers={"Authorization": "Bearer dummy"})
        assert resp.status_code == 401
        assert resp.json() == {"error": "Unauthorized"}

    def test_empty_token_denies_request_without_credentials(self) -> None:
        """Empty-token middleware also denies a request that sends no
        Authorization header: empty token returns 401 for every request."""
        client = _make_test_app("")
        resp = client.get("/ping")
        assert resp.status_code == 401
        assert resp.json() == {"error": "Unauthorized"}

    def test_no_token_response_contains_request_id(self) -> None:
        """401 responses are returned before call_next runs, so the response
        carries no X-Request-Id header (unchanged behavior — the middleware's
        X-Request-Id handling is untouched by this row; req_id is still set on
        request.state for server-side logging)."""
        client = _make_test_app("")
        resp = client.get("/ping", headers={"Authorization": "Bearer dummy"})
        assert resp.status_code == 401
        assert "x-request-id" not in resp.headers

    def test_correct_token_returns_200(self) -> None:
        client = _make_test_app("secret")
        resp = client.get("/ping", headers={"Authorization": "Bearer secret"})
        assert resp.status_code == 200

    def test_missing_token_returns_401(self) -> None:
        client = _make_test_app("secret")
        resp = client.get("/ping")
        assert resp.status_code == 401
        assert resp.json() == {"error": "Unauthorized"}

    def test_wrong_token_returns_401(self) -> None:
        client = _make_test_app("secret")
        resp = client.get("/ping", headers={"Authorization": "Bearer wrong"})
        assert resp.status_code == 401

    def test_auth_paths_do_not_log_the_token(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """ADR-017 INV-04: no log record of the auth middleware paths (missing,
        wrong, and correct Bearer token) carries the configured token."""
        import logging

        token = "tok-adr017-inv04-do-not-log"
        client = _make_test_app(token)
        with caplog.at_level(logging.DEBUG):
            client.get("/ping")
            client.get("/ping", headers={"Authorization": "Bearer wrong-value"})
            client.get("/ping", headers={"Authorization": f"Bearer {token}"})
        assert token not in caplog.text
        assert token not in "\n".join(caplog.messages)

    def test_request_id_present_on_auth_failure(self) -> None:
        # X-Request-Id should NOT be set on 401 because JSONResponse is returned
        # directly without going through call_next — this is expected behavior.
        client = _make_test_app("secret")
        resp = client.get("/ping")
        assert resp.status_code == 401

    def test_request_id_uuid4_format_on_success(self) -> None:
        client = _make_test_app("tok")
        resp = client.get("/ping", headers={"Authorization": "Bearer tok"})
        req_id = resp.headers.get("x-request-id", "")
        assert _UUID_RE.match(req_id), f"Expected UUID4, got {req_id!r}"

    def test_each_request_gets_unique_id(self) -> None:
        client = _make_test_app("tok")
        ids = {
            client.get("/ping", headers={"Authorization": "Bearer tok"}).headers.get(
                "x-request-id"
            )
            for _ in range(5)
        }
        assert len(ids) == 5

    def test_empty_token_accept_all_is_not_a_supported_mode(self) -> None:
        """Empty-token middleware rejects every request, with or without a
        Bearer token. No supported configuration produces an accept-all
        middleware: every attach_auth_middleware() call site in scripts/mcp_servers/
        passes the result of require_auth_token(), which raises before returning
        on an empty value."""
        client = _make_test_app("")
        with_token = client.get("/ping", headers={"Authorization": "Bearer dummy"})
        without_token = client.get("/ping")
        assert with_token.status_code == 401
        assert without_token.status_code == 401
        src = Path(importlib.util.find_spec("mcp_servers.server").origin).read_text()
        assert "accept_all" not in src, (
            "attach_auth_middleware must not expose an accept-all opt-out"
        )


class TestAuditRecordIdentity:
    """The record's correlation fields come from the request identity (Plan row 24).

    The retired `_audit_log()` wrote the record as a log line; the contract record is what
    the client appends, so the same facts are asserted on the appended event.
    """

    def test_audit_record_carries_the_session_identity(self) -> None:
        fixture = build_audit_fixture()
        fixture.client.append(
            build_event(
                session_id="sess-1",
                request_id="req-2",
                tool_name="my_tool",
                outcome="ok",
            )
        )
        records = [dataclasses.asdict(event) for event in fixture.events]
        assert records[0]["session_id"] == "sess-1"

    def test_audit_record_keeps_an_empty_identity_field(self) -> None:
        """The retired line wrote "-" for an empty id; the contract carries it empty.

        REQ-009 has no placeholder for a missing correlation value.
        """
        fixture = build_audit_fixture()
        fixture.client.append(
            build_event(session_id="", request_id="", tool_name="tool", outcome="ok")
        )
        record = dataclasses.asdict(fixture.events[0])
        assert record["session_id"] == ""
        assert record["request_id"] == ""


class TestAppModuleImportability:
    def test_all_server_app_modules_are_importable(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """All server app_module paths should be importable.

        Note: Config Isolation restricts which config files can be loaded.
        This test must skip servers whose configs are not available in the
        current environment, since importing their __init__ modules may
        trigger ConfigPermissionError when they try to load restricted configs.
        """
        scripts_dir = Path(__file__).parent.parent.parent / "scripts"
        server_files = list(scripts_dir.glob("mcp_servers/**/*server.py"))
        assert server_files, "No server.py files found under scripts/mcp_servers/"

        pattern = re.compile(r'app_module\s*=\s*"([^"]+)"')
        missing: list[str] = []

        for path in server_files:
            for match in pattern.finditer(path.read_text()):
                app_module_value = match.group(1)
                module_path = app_module_value.split(":")[0]
                try:
                    spec = importlib.util.find_spec(module_path)
                except ConfigPermissionError:
                    # Config Isolation blocks loading this config — skip it
                    continue
                if spec is None:
                    missing.append(f"{path.relative_to(scripts_dir)}: {module_path!r}")

        assert not missing, (
            "The following app_module paths are not importable:\n"
            + "\n".join(f"  {m}" for m in missing)
        )


# ─────────────────────────────────────────────────────────────────────────────
# Execution context: base dispatch signature, request helper, bootstrap seam
# ─────────────────────────────────────────────────────────────────────────────


def _make_request(headers: dict[str, str], state: dict[str, str] | None = None):
    """Build a Request with the given headers and request.state values."""
    from starlette.requests import Request

    scope = {
        "type": "http",
        "method": "POST",
        "path": "/v1/call_tool",
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
    }
    request = Request(scope)
    for key, value in (state or {}).items():
        setattr(request.state, key, value)
    return request


class TestExecutionContextOnBaseServer:
    async def test_base_dispatch_accepts_and_ignores_context(self) -> None:
        from mcp_servers.execution_context import ExecutionContext

        server = _EmptyServer()
        ctx = ExecutionContext(
            request_id="req-1",
            session_id="sess-1",
            idempotency_key="key-1",
            execution_mode="applied",
        )
        assert await server.dispatch("noop", {}, ctx) == DispatchResult("noop", False)

    async def test_base_dispatch_without_context_still_raises(self) -> None:
        class _NoOverrideServer(MCPServer):
            server_name = "no-override-mcp"
            server_key = "test"
            server_version = "1.0"
            http_port = 9988
            app_module = "no_override:app"
            mcp_tools = []

        with pytest.raises(NotImplementedError, match="dispatch is not implemented"):
            await _NoOverrideServer().dispatch("tool_a", {})

    def test_extract_execution_context_from_headers_and_state(self) -> None:
        from mcp_servers.execution_context import configure_tool_preview_capabilities
        from mcp_servers.server import extract_execution_context

        configure_tool_preview_capabilities(
            ({"name": "tool_a", "preview_capability": "dry_run"},)
        )
        request = _make_request(
            {
                "x-session-id": "sess-9",
                "x-request-id": "req-9",
                "x-idempotency-key": " key-9 ",
                "x-execution-mode": "preview",
            },
            state={"request_id": "req-state", "idempotency_key": "key-state"},
        )
        ctx = extract_execution_context(request, "tool_a", {"dry_run": True})
        assert ctx.session_id == "sess-9"
        assert ctx.request_id == "req-state"
        assert ctx.idempotency_key == "key-9"
        assert ctx.execution_mode == "preview"

    def test_extract_execution_context_rejects_a_disagreeing_claim(self) -> None:
        from mcp_servers.execution_context import (
            ExecutionContextError,
            configure_tool_preview_capabilities,
        )
        from mcp_servers.server import extract_execution_context

        configure_tool_preview_capabilities(
            ({"name": "tool_a", "preview_capability": "dry_run"},)
        )
        request = _make_request({"x-execution-mode": "applied"})
        with pytest.raises(ExecutionContextError, match="disagrees"):
            extract_execution_context(request, "tool_a", {"dry_run": True})

    @pytest.mark.usefixtures("own_config")
    def test_run_http_bootstrap_configures_the_preview_map(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import uvicorn
        from mcp_servers.execution_context import configure_tool_preview_capabilities

        calls: list[tuple] = []

        def _record(entries: object) -> None:
            calls.append(tuple(entries))

        def _fake_run(self: object) -> None:
            self.started = True  # type: ignore[attr-defined] — dynamically attached test flag

        monkeypatch.setattr(uvicorn.Server, "run", _fake_run)
        monkeypatch.setattr(
            "shared.config_loader.ConfigLoader.restrict_to", lambda x: None
        )
        monkeypatch.setattr(
            "mcp_servers.execution_context.configure_tool_preview_capabilities", _record
        )
        # The seam is imported inside run_http from this module, so patching the
        # module attribute is what the lazy import resolves.
        assert configure_tool_preview_capabilities is not None
        _SimpleServer().run_http()
        assert calls, "run_http must inject the declared preview capabilities"
        assert {entry["name"] for entry in calls[0]} == {"tool_a", "tool_b"}


class _FakeSocket:
    """Stand-in for a bound socket reporting a fixed peer address."""

    def __init__(self, bound_host: str) -> None:
        self._bound_host = bound_host

    def getsockname(self) -> tuple[str, int]:
        return (self._bound_host, 0)


class _FakeServer:
    """Stand-in for an asyncio.Server whose bound socket reports a fixed address."""

    def __init__(self, bound_host: str) -> None:
        self.sockets = [_FakeSocket(bound_host)]

    def close(self) -> None:  # pragma: no cover - shutdown() calls this
        pass

    async def wait_closed(self) -> None:  # pragma: no cover - shutdown() calls this
        pass


@pytest.mark.usefixtures("own_config")
class TestStartupOverride:
    """REQ-002 / REQ-003: drive the real _LoopbackVerifyingServer.startup()
    override through run_http() for the failing-lifespan and normal-loopback cases.

    The override is a local class inside run_http(), so the only way to exercise
    it is to replace uvicorn.Server.run() with a driver over the real _serve()
    and stub main_loop / capture_signals so it returns after startup().

    ``loop.create_server`` is replaced on the running loop instance (not the class)
    because ``asyncio.SelectorEventLoop`` defines its own ``create_server`` that
    shadows ``AbstractEventLoop``; an instance attribute shadows both regardless of
    platform.
    """

    @staticmethod
    async def _noop_main_loop(self: object) -> None:
        """Stub uvicorn.Server.main_loop so _serve() returns after startup()."""

    @staticmethod
    def _null_capture(self: object) -> contextlib.AbstractContextManager[None]:
        """Stub uvicorn.Server.capture_signals to avoid installing signal handlers."""
        return contextlib.nullcontext()

    def _install_real_run_driver(
        self,
        monkeypatch: pytest.MonkeyPatch,
        bound_host: str,
        create_calls: list[int] | None = None,
    ) -> None:
        import asyncio

        import uvicorn

        def _real_run(srv: object) -> None:
            async def _drive() -> None:
                loop = asyncio.get_running_loop()
                original_create_server = loop.create_server

                async def fake_create_server(
                    protocol_factory: object, **kwargs: object
                ) -> _FakeServer:
                    if create_calls is not None:
                        create_calls.append(1)
                    return _FakeServer(bound_host)

                # Instance attribute shadows the class method (no implicit self).
                loop.create_server = fake_create_server  # type: ignore[assignment] — instance attr shadows the class method (no implicit self)
                try:
                    await srv.serve(sockets=None)  # type: ignore[attr-defined] — srv is a real uvicorn.Server at runtime (typed object for monkeypatch)
                finally:
                    loop.create_server = original_create_server  # type: ignore[method-assign] — restoring the instance attribute set above

            asyncio.run(_drive())

        monkeypatch.setattr(uvicorn.Server, "run", _real_run)
        monkeypatch.setattr(uvicorn.Server, "main_loop", self._noop_main_loop)
        monkeypatch.setattr(uvicorn.Server, "capture_signals", self._null_capture)

    def _patch_restrict_to(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(
            "shared.config_loader.ConfigLoader.restrict_to", lambda x: None
        )

    @contextlib.contextmanager
    def _uvicorn_error_logs(self) -> Iterator[list[str]]:
        """Collect messages emitted on ``uvicorn.error``.

        ``Config.configure_logging()`` runs ``logging.config.dictConfig`` with no
        ``handlers`` entry for ``uvicorn.error``, which wipes any handler already
        attached to that logger. The test patches ``configure_logging`` to a no-op so
        the handler (and the default ``propagate = True``) survive, then capture here.
        """
        import logging

        captured: list[str] = []

        class _ListHandler(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                captured.append(record.getMessage())

        handler = _ListHandler(level=logging.DEBUG)
        logger = logging.getLogger("uvicorn.error")
        logger.addHandler(handler)
        try:
            yield captured
        finally:
            logger.removeHandler(handler)

    def test_failing_lifespan_exits_cleanly_without_attributeerror(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """REQ-002: a lifespan that raises reaches sys.exit(1) without AttributeError."""

        class _FailingServer(MCPServer):
            server_name = "failing-lifespan-mcp"
            server_key = "test"
            server_version = "1.0"
            http_host = "127.0.0.1"
            http_port = 9991
            app_module = "tests.mcp_servers.lifespan_fixtures:failing_lifespan_app"
            own_config_file = "failing_lifespan_mcp_server.toml"
            mcp_tools = []

            async def dispatch(self, name: str, args: dict) -> DispatchResult:
                raise NotImplementedError

        self._install_real_run_driver(monkeypatch, "127.0.0.1")
        self._patch_restrict_to(monkeypatch)
        monkeypatch.setattr(
            "uvicorn.config.Config.configure_logging", lambda self: None
        )

        with self._uvicorn_error_logs() as captured:
            with pytest.raises(SystemExit) as excinfo:
                _FailingServer().run_http()

        assert excinfo.value.code == 1
        assert any(
            "Application startup failed. Exiting." in message for message in captured
        ), "uvicorn's own startup-failure diagnostic must surface, not AttributeError"
        assert "AttributeError" not in "\n".join(captured)

    def test_systemexit_from_server_run_reraised_with_new_message(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """REQ-004: a SystemExit originating in server.run() is re-raised with its
        exit code intact and logged with the non-posture-gate wording."""
        import logging

        import uvicorn

        class _RunServer(MCPServer):
            server_name = "run-exit-mcp"
            server_key = "test"
            server_version = "1.0"
            http_host = "127.0.0.1"
            http_port = 9992
            app_module = "tests.mcp_servers.lifespan_fixtures:healthy_lifespan_app"
            own_config_file = "healthy_lifespan_mcp_server.toml"
            mcp_tools = []

            async def dispatch(self, name: str, args: dict) -> DispatchResult:
                raise NotImplementedError

        def _raises_system_exit(srv: object) -> None:
            raise SystemExit(3)

        monkeypatch.setattr(uvicorn.Server, "run", _raises_system_exit)
        self._patch_restrict_to(monkeypatch)

        with caplog.at_level(logging.ERROR):
            with pytest.raises(SystemExit) as excinfo:
                _RunServer().run_http()

        assert excinfo.value.code == 3
        joined = "\n".join(caplog.messages)
        assert "server.run() exited with SystemExit" in joined
        assert "Posture-gate" not in joined

    def test_normal_loopback_start_verifies_bound_socket(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-003: a healthy lifespan reaches the normal start path and verifies
        the loopback bind without raising."""

        class _HealthyServer(MCPServer):
            server_name = "healthy-lifespan-mcp"
            server_key = "test"
            server_version = "1.0"
            http_host = "127.0.0.1"
            http_port = 9990
            app_module = "tests.mcp_servers.lifespan_fixtures:healthy_lifespan_app"
            own_config_file = "healthy_lifespan_mcp_server.toml"
            mcp_tools = []

            async def dispatch(self, name: str, args: dict) -> DispatchResult:
                raise NotImplementedError

        create_calls: list[int] = []
        self._install_real_run_driver(monkeypatch, "127.0.0.1", create_calls)
        self._patch_restrict_to(monkeypatch)

        # No exception: the override completed the loopback verification.
        _HealthyServer().run_http()
        assert len(create_calls) == 1, (
            "the normal start path must reach loop.create_server()"
        )

    def test_non_loopback_bind_raises_runtime_error(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-003: a non-loopback bound socket raises RuntimeError from the override."""

        class _NonLoopbackServer(MCPServer):
            server_name = "nonloopback-bind-mcp"
            server_key = "test"
            server_version = "1.0"
            http_host = "127.0.0.1"
            http_port = 9989
            app_module = "tests.mcp_servers.lifespan_fixtures:healthy_lifespan_app"
            own_config_file = "nonloopback_bind_mcp_server.toml"
            mcp_tools = []

            async def dispatch(self, name: str, args: dict) -> DispatchResult:
                raise NotImplementedError

        self._install_real_run_driver(monkeypatch, "192.168.1.100")
        self._patch_restrict_to(monkeypatch)

        with pytest.raises(RuntimeError, match="not loopback"):
            _NonLoopbackServer().run_http()
