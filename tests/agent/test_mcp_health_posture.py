"""tests/agent/test_mcp_health_posture.py

Tests for the MCP Security Posture gating in scripts/agent/services/mcp_health.py:
collect_server_postures() probes every usable HTTP server once and turns the answer into a gate,
classify_server_failure() separates Availability from Safety and Integrity, allowed_server_keys()
keeps only fully green gates, classify_capabilities() reads the parsed report for the server's catalog
required_capability, check_service_health() routes a required server's failure and any Safety
or Integrity posture failure into errors, and check_readiness() aborts startup on a Safety or Integrity
failure without copying a fingerprint or a server-supplied message into the Agent's message.

The capacity cases are characterization: they pin that a producer report of a capacity-critical
store makes the required capability unproven while the failure class and the gate decision stay as
the existing classification produces them (REQ-007, AC-3).
"""

from __future__ import annotations

import time
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from agent.commands.cmd_mcp import _format_availability_display
from agent.output_tags import OutputTag
from agent.services.enums import McpAvailability, McpTier
from agent.services.mcp_health import (
    CapabilityFinding,
    PostureGate,
    ServerFailureClass,
    allowed_server_keys,
    check_readiness,
    check_service_health,
    classify_capabilities,
    classify_server_failure,
    collect_server_postures,
)
from agent.services.models import McpProbeResult
from shared.mcp_config import McpServerConfig, StartupMode, TransportType
from shared.mcp_health import McpServerHealthRegistry, McpServerHealthState
from shared.mcp_health_contract import (
    CAPABILITY_STATE_DEGRADED,
    CAPABILITY_STATE_OK,
    CAPABILITY_STATE_UNAVAILABLE,
    HEALTH_REASON_CAPACITY_CRITICAL,
    LEGACY_HEALTH_SCHEMA_VERSION,
    READINESS_COUNT_PROVEN,
    HealthReport,
    derive_readiness,
    parse_health_body,
    prerequisite_result,
    readiness_from_report,
)
from shared.security.posture_contract import (
    REQUIRED_CHECK_IDS,
    SECURITY_CONTRACT_VERSION,
)
from shared.security.result_dto import (
    REASON_AUTH_TOKEN_MISSING,
    REASON_CAPABILITY_UNAVAILABLE,
    REASON_CHECK_SET_MISMATCH,
    REASON_CONFIG_INVALID,
    REASON_CONTRACT_VERSION_MISMATCH,
    REASON_DEPENDENCY_UNREACHABLE,
    REASON_OK,
    REASON_POSTURE_MISSING,
    REASON_SERVER_KEY_MISMATCH,
    SecurityCheckStatus,
)

SERVER_KEY = "mdq"
FINGERPRINT = "a" * 64
SECRET_TEXT = "/opt/llm/secret/token-value"
BASE_URL = "http://mdq-mcp:8091"
HEALTH_URL = f"{BASE_URL}/health"


def _server(
    url: str = BASE_URL,
    *,
    required: bool = True,
    startup_mode: StartupMode = StartupMode.PERSISTENT,
    auth_token: str = "test-token",
) -> McpServerConfig:
    """One configured MCP server, persistent so no cmd is required."""
    return McpServerConfig(
        transport=TransportType.HTTP,
        url=url,
        startup_mode=startup_mode,
        required=required,
        auth_token=auth_token,
    )


def _fake_cfg(**overrides: Any) -> MagicMock:
    """A server config that cannot be built as a real one, to prove a skip rule."""
    cfg = MagicMock()
    cfg.transport = TransportType.HTTP
    cfg.url = BASE_URL
    cfg.is_disabled = False
    cfg.required = True
    cfg.auth_headers.return_value = {}
    for name, value in overrides.items():
        setattr(cfg, name, value)
    return cfg


class _Probe:
    """Stands in for the shared httpx client: records every request, serves a canned answer."""

    def __init__(self, responses: dict[str, Any]) -> None:
        self.responses = responses
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def get(self, url: str, **kwargs: Any) -> Any:
        self.calls.append((url, kwargs))
        outcome = self.responses[url]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def _http(responses: dict[str, Any]) -> _Probe:
    """Serve each /health URL from `responses`; an Exception value is raised instead."""
    return _Probe(responses)


def _response(payload: object, status_code: int = 200) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = payload
    resp.text = str(payload)
    return resp


def _ctx(servers: dict[str, Any], http: _Probe | None) -> MagicMock:
    """A context with no LLM or embed endpoints, so only the MCP posture path runs."""
    ctx = MagicMock()
    ctx.cfg.mcp.mcp_servers = servers
    ctx.cfg.llm.llm_url = ""
    ctx.cfg.memory.memory_embed_url = ""
    ctx.services_required.http = http
    return ctx


def _security_block(
    server_key: str = SERVER_KEY, **overrides: object
) -> dict[str, object]:
    """A `security` block exactly as a server publishes it, with every required check OK."""
    checks = [
        {"id": check_id, "status": "ok", "reason_code": "ok", "message": "check passed"}
        for check_id in REQUIRED_CHECK_IDS[server_key]
    ]
    data: dict[str, object] = {
        "contract_version": SECURITY_CONTRACT_VERSION,
        "server_key": server_key,
        "policy_version": "1",
        "validated": True,
        "ready": True,
        "fingerprint": FINGERPRINT,
        "checks": checks,
    }
    data.update(overrides)
    return data


def _body(
    posture: dict[str, object] | None = None, **extra: object
) -> dict[str, object]:
    body: dict[str, object] = {"service": "mdq-mcp", "ready": True, "dependencies": {}}
    if posture is not None:
        body["security"] = posture
    body.update(extra)
    return body


def _gate(**overrides: Any) -> PostureGate:
    """A fully green gate, overridden per case."""
    data: dict[str, Any] = {
        "server_key": SERVER_KEY,
        "required": True,
        "reachable": True,
        "posture_accepted": True,
        "ready": True,
        "validated": True,
        "reason_code": REASON_OK,
    }
    data.update(overrides)
    return PostureGate(**data)


def _report(**extra: object) -> HealthReport:
    """A version-1 report, overridden per case."""
    return parse_health_body(
        {"health_schema_version": 1, "liveness": True, "ready": True, **extra}
    )


class TestCollectServerPostures:
    """One probe per usable server, and every answer becomes a gate with a reason code."""

    async def test_conforming_posture_produces_a_green_gate(self) -> None:
        http = _http({HEALTH_URL: _response(_body(_security_block()))})
        gates = await collect_server_postures(_ctx({SERVER_KEY: _server()}, http))
        gate = gates[SERVER_KEY]
        assert gate.failure_class is None
        assert gate.reason_code == REASON_OK
        assert (gate.reachable, gate.posture_accepted, gate.ready, gate.validated) == (
            True,
            True,
            True,
            True,
        )

    async def test_each_server_is_probed_exactly_once(self) -> None:
        http = _http(
            {
                HEALTH_URL: _response(_body(_security_block())),
                "http://other:1/health": _response(_body(_security_block("file_read"))),
            }
        )
        ctx = _ctx(
            {
                SERVER_KEY: _server(),
                "file_read": _server("http://other:1"),
            },
            http,
        )
        gates = await collect_server_postures(ctx)
        assert len(gates) == 2
        assert len(http.calls) == 2

    async def test_auth_headers_are_sent_to_the_probe(self) -> None:
        http = _http({HEALTH_URL: _response(_body(_security_block()))})
        cfg = _server(auth_token="probe-token")
        await collect_server_postures(_ctx({SERVER_KEY: cfg}, http))
        assert http.calls[0][1]["headers"] == {"Authorization": "Bearer probe-token"}

    async def test_probe_uses_the_servers_effective_timeout(self) -> None:
        """T-01 (REQ-001): the per-request timeout is the server's own, not a hard-coded 5.0."""
        http = _http({HEALTH_URL: _response(_body(_security_block()))})
        cfg = _server()
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url=BASE_URL,
            startup_mode=StartupMode.PERSISTENT,
            required=True,
            auth_token="test-token",
            health_timeout=7.5,
        )
        await collect_server_postures(_ctx({SERVER_KEY: cfg}, http))
        assert http.calls[0][1]["timeout"] == 7.5

    async def test_gate_carries_the_parsed_report(self) -> None:
        """REQ-004: the gate holds the body parsed through the shared contract."""
        body = _body(
            _security_block(),
            health_schema_version=1,
            liveness=True,
            capabilities={"mdq.corpus": {"state": "ok"}},
        )
        http = _http({HEALTH_URL: _response(body)})
        gate = (await collect_server_postures(_ctx({SERVER_KEY: _server()}, http)))[
            SERVER_KEY
        ]
        assert gate.report is not None
        assert gate.report.health_schema_version == 1
        assert gate.report.capabilities["mdq.corpus"].state == CAPABILITY_STATE_OK

    async def test_legacy_body_parses_through_the_legacy_branch(self) -> None:
        """D-6: a body with no capability block is a legacy report, reported as version 0."""
        http = _http({HEALTH_URL: _response(_body(_security_block()))})
        gate = (await collect_server_postures(_ctx({SERVER_KEY: _server()}, http)))[
            SERVER_KEY
        ]
        assert gate.report is not None
        assert gate.report.is_legacy is True
        assert gate.report.health_schema_version == LEGACY_HEALTH_SCHEMA_VERSION

    async def test_contract_violating_body_leaves_no_report(self) -> None:
        """A wrong field type is not proof: the gate keeps its reason code and carries no report."""
        http = _http(
            {
                HEALTH_URL: _response(
                    _body(_security_block(), liveness="false", ready=True)
                )
            }
        )
        gate = (await collect_server_postures(_ctx({SERVER_KEY: _server()}, http)))[
            SERVER_KEY
        ]
        assert gate.report is None

    async def test_unreachable_server_is_an_availability_gate(self) -> None:
        http = _http({HEALTH_URL: httpx.ConnectError("connection refused")})
        gates = await collect_server_postures(_ctx({SERVER_KEY: _server()}, http))
        gate = gates[SERVER_KEY]
        assert gate.failure_class is ServerFailureClass.AVAILABILITY
        assert gate.reason_code == REASON_DEPENDENCY_UNREACHABLE
        assert gate.reachable is False

    async def test_unparsable_body_is_an_availability_gate(self) -> None:
        resp = _response(None)
        resp.json.side_effect = ValueError("not json")
        http = _http({HEALTH_URL: resp})
        gates = await collect_server_postures(_ctx({SERVER_KEY: _server()}, http))
        assert gates[SERVER_KEY].failure_class is ServerFailureClass.AVAILABILITY
        assert gates[SERVER_KEY].reason_code == REASON_CONFIG_INVALID

    async def test_missing_security_block_is_an_integrity_gate(self) -> None:
        http = _http({HEALTH_URL: _response(_body())})
        gates = await collect_server_postures(_ctx({SERVER_KEY: _server()}, http))
        assert gates[SERVER_KEY].failure_class is ServerFailureClass.INTEGRITY
        assert gates[SERVER_KEY].reason_code == REASON_POSTURE_MISSING

    async def test_contract_version_mismatch_is_an_integrity_gate(self) -> None:
        http = _http(
            {HEALTH_URL: _response(_body(_security_block(contract_version="99")))}
        )
        gates = await collect_server_postures(_ctx({SERVER_KEY: _server()}, http))
        assert gates[SERVER_KEY].failure_class is ServerFailureClass.INTEGRITY
        assert gates[SERVER_KEY].reason_code == REASON_CONTRACT_VERSION_MISMATCH

    async def test_missing_required_check_is_an_integrity_gate(self) -> None:
        checks = _security_block()["checks"]
        assert isinstance(checks, list)
        checks.pop(0)
        http = _http({HEALTH_URL: _response(_body(_security_block(checks=checks)))})
        gates = await collect_server_postures(_ctx({SERVER_KEY: _server()}, http))
        assert gates[SERVER_KEY].failure_class is ServerFailureClass.INTEGRITY
        assert gates[SERVER_KEY].reason_code == REASON_CHECK_SET_MISMATCH

    async def test_a_posture_for_another_server_key_is_an_integrity_gate(self) -> None:
        http = _http({HEALTH_URL: _response(_body(_security_block("file_read")))})
        gates = await collect_server_postures(_ctx({SERVER_KEY: _server()}, http))
        assert gates[SERVER_KEY].failure_class is ServerFailureClass.INTEGRITY
        assert gates[SERVER_KEY].reason_code == REASON_SERVER_KEY_MISMATCH

    async def test_an_unvalidated_posture_is_a_safety_gate(self) -> None:
        http = _http(
            {
                HEALTH_URL: _response(
                    _body(_security_block(validated=False, ready=False))
                )
            }
        )
        gates = await collect_server_postures(_ctx({SERVER_KEY: _server()}, http))
        assert gates[SERVER_KEY].failure_class is ServerFailureClass.SAFETY
        assert gates[SERVER_KEY].reason_code == REASON_OK
        assert gates[SERVER_KEY].validated is False

    async def test_a_validated_but_not_ready_posture_is_an_availability_gate(
        self,
    ) -> None:
        http = _http(
            {HEALTH_URL: _response(_body(_security_block(ready=False), ready=False))}
        )
        gates = await collect_server_postures(_ctx({SERVER_KEY: _server()}, http))
        assert gates[SERVER_KEY].failure_class is ServerFailureClass.AVAILABILITY
        assert gates[SERVER_KEY].ready is False

    async def test_a_disabled_server_is_not_probed_or_gated(self) -> None:
        http = _http({HEALTH_URL: _response(_body(_security_block()))})
        ctx = _ctx({SERVER_KEY: _server(startup_mode=StartupMode.NONE)}, http)
        gates = await collect_server_postures(ctx)
        assert gates == {}
        assert http.calls == []

    async def test_a_server_without_a_url_is_not_probed_or_gated(self) -> None:
        http = _http({HEALTH_URL: _response(_body(_security_block()))})
        gates = await collect_server_postures(
            _ctx({SERVER_KEY: _fake_cfg(url="")}, http)
        )
        assert gates == {}
        assert http.calls == []

    async def test_a_non_http_transport_is_not_probed_or_gated(self) -> None:
        http = _http({HEALTH_URL: _response(_body(_security_block()))})
        gates = await collect_server_postures(
            _ctx({"legacy": _fake_cfg(transport="stdio")}, http)
        )
        assert gates == {}
        assert http.calls == []


class TestClassifyServerFailure:
    """The fixed order, and an unclassified rejection is still a failure."""

    def test_green_gate_has_no_failure(self) -> None:
        assert classify_server_failure(_gate()) is None

    def test_unreachable_wins_over_everything_else(self) -> None:
        gate = _gate(
            reachable=False,
            posture_accepted=False,
            ready=False,
            validated=False,
            reason_code=REASON_POSTURE_MISSING,
        )
        assert classify_server_failure(gate) is ServerFailureClass.AVAILABILITY

    def test_rejected_contract_is_integrity(self) -> None:
        gate = _gate(
            posture_accepted=False,
            ready=False,
            validated=False,
            reason_code=REASON_CONTRACT_VERSION_MISMATCH,
        )
        assert classify_server_failure(gate) is ServerFailureClass.INTEGRITY

    def test_an_unreadable_body_is_availability_not_integrity(self) -> None:
        gate = _gate(
            posture_accepted=False,
            ready=False,
            validated=False,
            reason_code=REASON_CONFIG_INVALID,
            parse_failed=True,
        )
        assert classify_server_failure(gate) is ServerFailureClass.AVAILABILITY

    def test_an_unknown_rejection_reason_is_still_a_failure(self) -> None:
        gate = _gate(
            posture_accepted=False,
            ready=False,
            validated=False,
            reason_code=REASON_AUTH_TOKEN_MISSING,
        )
        assert classify_server_failure(gate) is ServerFailureClass.AVAILABILITY

    def test_unvalidated_accepted_posture_is_safety(self) -> None:
        gate = _gate(ready=False, validated=False)
        assert classify_server_failure(gate) is ServerFailureClass.SAFETY

    def test_validated_but_not_ready_is_availability(self) -> None:
        gate = _gate(ready=False)
        assert classify_server_failure(gate) is ServerFailureClass.AVAILABILITY


class TestClassifyCapabilities:
    """T-04: the parsed report is the proof; required loss and optional loss are different findings."""

    def test_required_capability_ok_proves_readiness(self) -> None:
        finding = classify_capabilities(
            _gate(report=_report(capabilities={"mdq.corpus": {"state": "ok"}})),
            "mdq.corpus",
        )
        assert finding == CapabilityFinding("mdq.corpus", True, ())

    def test_required_capability_degraded_is_not_proof(self) -> None:
        finding = classify_capabilities(
            _gate(
                report=_report(
                    capabilities={"mdq.corpus": {"state": CAPABILITY_STATE_DEGRADED}}
                )
            ),
            "mdq.corpus",
        )
        assert finding.required_proven is False

    def test_optional_loss_is_reported_without_affecting_readiness(self) -> None:
        finding = classify_capabilities(
            _gate(
                report=_report(
                    capabilities={
                        "mdq.corpus": {"state": "ok"},
                        "web.search": {"state": CAPABILITY_STATE_UNAVAILABLE},
                    }
                )
            ),
            "mdq.corpus",
        )
        assert finding.required_proven is True
        assert finding.degraded_optional == ("web.search",)

    def test_legacy_body_falls_back_to_ready(self) -> None:
        """D-6: no capability block, so the report's own `ready` flag is the proof."""
        finding = classify_capabilities(_gate(report=_report()), "mdq.corpus")
        assert finding.required_proven is True
        finding = classify_capabilities(
            _gate(report=_report(ready=False)), "mdq.corpus"
        )
        assert finding.required_proven is False

    def test_no_declared_capability_is_read_through_ready(self) -> None:
        finding = classify_capabilities(_gate(report=_report()), None)
        assert finding.required_proven is True
        assert finding.degraded_optional == ()

    def test_a_gate_with_no_report_proves_nothing(self) -> None:
        finding = classify_capabilities(_gate(report=None), "mdq.corpus")
        assert finding.required_proven is False

    def test_readiness_decision_delegates_to_the_shared_helper(self) -> None:
        """REQ-005, AC-6: the classification reports the route's decision, not its own.

        Adversarial verification, recorded 2026-12-10: the pin patched `HealthChecker.is_ready`,
        but plan row 9 landed and moved `classify_capabilities()` to call `readiness_from_report()`
        directly, so the pin is retargeted to the route the classification calls. The sentinel is
        built by the contract and disagrees with the report entry, so a recomputed predicate would
        prove the capability and only the route call can report the sentinel's decision.
        """
        name = "audit_writer_readiness"
        report = _report(capabilities={name: {"state": CAPABILITY_STATE_OK}})
        sentinel = derive_readiness(
            {
                name: prerequisite_result(
                    name,
                    SecurityCheckStatus.FAILED,
                    REASON_CAPABILITY_UNAVAILABLE,
                )
            }
        )
        with patch(
            "agent.services.mcp_health.readiness_from_report", return_value=sentinel
        ):
            finding = classify_capabilities(_gate(report=report), name)

        assert finding.required_proven == sentinel.proven(name)
        assert finding.required_proven is False
        # The optional-loss half is the classification's own contribution, so it is still reported.
        assert finding.degraded_optional == ()

    @pytest.mark.parametrize(
        "state",
        [
            CAPABILITY_STATE_OK,
            CAPABILITY_STATE_DEGRADED,
            CAPABILITY_STATE_UNAVAILABLE,
        ],
    )
    def test_classification_agrees_with_the_route_for_each_prerequisite_state(
        self, state: str
    ) -> None:
        """REQ-005, AC-6, AC-8: the decision is the route's for the same input, per state.

        `CapabilityFinding` carries the decision only, not codes or counts, so codes and counts are
        asserted through the route's record for the same report. The entry carries no code, so the
        code asserted is the one the route assigns for the state from the plan row 1 vocabulary:
        `REASON_CAPABILITY_UNAVAILABLE` for an unproven state, and no code written for a proven one;
        an `ok` code on an entry is rejected by the parser, which is why the case reads the route's
        assignment. `audit_writer_readiness` is both the observed prerequisite and the required
        capability, so the observed entry is the only entry the derivation reads.
        """
        name = "audit_writer_readiness"
        report = _report(capabilities={name: {"state": state}})
        derivation = readiness_from_report(report, name)
        finding = classify_capabilities(_gate(report=report), name)

        assert finding.required_proven == derivation.proven(name)
        assert finding.required_proven is (state == CAPABILITY_STATE_OK)
        assert derivation.state == state
        expected_codes = (
            () if state == CAPABILITY_STATE_OK else (REASON_CAPABILITY_UNAVAILABLE,)
        )
        assert derivation.codes == expected_codes
        assert derivation.counts[READINESS_COUNT_PROVEN] == (
            1 if state == CAPABILITY_STATE_OK else 0
        )
        assert finding.degraded_optional == ()

    def test_an_unprovable_prerequisite_is_not_proof_and_writes_no_code(self) -> None:
        """REQ-005, AC-8: `not_applicable` is the fourth prerequisite state.

        The route assigns `REASON_NOT_APPLICABLE` to a declared capability the report does not
        carry, and the derivation writes no code for an unprovable prerequisite, so this case
        asserts the status and the absence of a code, and that the classification agrees.
        """
        name = "sandbox_contract"
        report = _report(
            capabilities={"audit_writer_readiness": {"state": CAPABILITY_STATE_OK}}
        )
        derivation = readiness_from_report(report, name)
        finding = classify_capabilities(_gate(report=report), name)

        assert derivation.statuses[name] is SecurityCheckStatus.NOT_APPLICABLE
        assert derivation.codes == ()
        assert derivation.counts[READINESS_COUNT_PROVEN] == 1
        assert finding.required_proven is False
        assert finding.degraded_optional == ()


class TestCapacityReadinessAtTheConsumer:
    """REQ-007, AC-3: no capacity rule is added here; the producer's `degraded` state already decides it."""

    def test_a_capacity_degraded_required_capability_is_not_readiness_proof(
        self,
    ) -> None:
        report = _report(
            ready=False,
            degraded_reasons=[HEALTH_REASON_CAPACITY_CRITICAL],
            capabilities={
                "mdq.corpus": {
                    "state": CAPABILITY_STATE_DEGRADED,
                    "reason_code": HEALTH_REASON_CAPACITY_CRITICAL,
                }
            },
        )
        finding = classify_capabilities(_gate(report=report, ready=False), "mdq.corpus")
        assert finding.required_proven is False
        assert report.degraded_reasons == (HEALTH_REASON_CAPACITY_CRITICAL,)

    def test_the_capacity_case_keeps_the_failure_class_and_the_gate_decision(
        self,
    ) -> None:
        """The classification order is unchanged: a non-ready gate stays Availability and is not green."""
        report = _report(
            ready=False,
            degraded_reasons=[HEALTH_REASON_CAPACITY_CRITICAL],
            capabilities={
                "mdq.corpus": {
                    "state": CAPABILITY_STATE_DEGRADED,
                    "reason_code": HEALTH_REASON_CAPACITY_CRITICAL,
                }
            },
        )
        gate = _gate(report=report, ready=False)
        assert classify_server_failure(gate) is ServerFailureClass.AVAILABILITY
        assert allowed_server_keys({SERVER_KEY: gate}) == set()

    def test_the_capacity_code_on_an_optional_capability_does_not_change_readiness(
        self,
    ) -> None:
        """Only the capability the catalog names can make a gate not ready, so the ownership rule is the producer's."""
        report = _report(
            degraded_reasons=[HEALTH_REASON_CAPACITY_CRITICAL],
            capabilities={
                "mdq.corpus": {"state": CAPABILITY_STATE_OK},
                "db.write": {
                    "state": CAPABILITY_STATE_DEGRADED,
                    "reason_code": HEALTH_REASON_CAPACITY_CRITICAL,
                },
            },
        )
        finding = classify_capabilities(_gate(report=report), "mdq.corpus")
        assert finding.required_proven is True
        assert finding.degraded_optional == ("db.write",)


class TestAllowedServerKeys:
    """Only a fully green gate earns a place in the registry."""

    def test_green_gate_is_allowed(self) -> None:
        assert allowed_server_keys({SERVER_KEY: _gate()}) == {SERVER_KEY}

    @pytest.mark.parametrize(
        "overrides",
        [
            {"reachable": False},
            {"posture_accepted": False},
            {"ready": False},
            {"validated": False},
            {"reachable": False, "posture_accepted": False},
        ],
    )
    def test_any_non_green_field_excludes_the_server(
        self, overrides: dict[str, Any]
    ) -> None:
        assert allowed_server_keys({SERVER_KEY: _gate(**overrides)}) == set()

    def test_gates_are_not_a_second_probe(self) -> None:
        assert allowed_server_keys({}) == set()


class TestCheckServiceHealthPosture:
    """Posture entries reuse the required-versus-optional shape only for availability failures."""

    async def test_green_server_produces_no_issue(self) -> None:
        http = _http({HEALTH_URL: _response(_body(_security_block()))})
        result = await check_service_health(_ctx({SERVER_KEY: _server()}, http))
        assert not result.has_issues

    async def test_required_server_failure_is_an_error(self) -> None:
        http = _http({HEALTH_URL: _response(_body())})
        result = await check_service_health(_ctx({SERVER_KEY: _server()}, http))
        assert [w.label for w in result.errors] == [f"mcp:{SERVER_KEY}"]
        assert "integrity" in result.errors[0].message
        assert f"reason={REASON_POSTURE_MISSING}" in result.errors[0].message
        assert result.warnings == []

    async def test_optional_server_integrity_failure_is_an_error(self) -> None:
        """ADR-004 INV-09/INV-10: `required = false` does not soften an Integrity failure."""
        http = _http({HEALTH_URL: _response(_body())})
        ctx = _ctx({SERVER_KEY: _server(required=False)}, http)
        result = await check_service_health(ctx)
        assert [w.label for w in result.errors] == [f"mcp:{SERVER_KEY}"]
        assert "integrity" in result.errors[0].message
        assert result.warnings == []

    async def test_optional_server_safety_failure_is_an_error(self) -> None:
        """A published posture with `validated = false` is fatal even for an optional server."""
        http = _http(
            {
                HEALTH_URL: _response(
                    _body(_security_block(validated=False, ready=False))
                )
            }
        )
        ctx = _ctx({SERVER_KEY: _server(required=False)}, http)
        result = await check_service_health(ctx)
        assert [w.label for w in result.errors] == [f"mcp:{SERVER_KEY}"]
        assert "safety" in result.errors[0].message
        assert result.warnings == []

    async def test_optional_server_availability_failure_is_a_warning(self) -> None:
        http = _http({HEALTH_URL: httpx.ConnectError("connection refused")})
        ctx = _ctx({SERVER_KEY: _server(required=False)}, http)
        result = await check_service_health(ctx)
        assert result.errors == []
        assert result.warnings[0].label == f"mcp:{SERVER_KEY}"
        assert "availability" in result.warnings[0].message
        assert result.warnings[0].message.startswith(OutputTag.NON_FATAL)

    async def test_llm_and_posture_failures_coexist(self) -> None:
        http = _http(
            {
                HEALTH_URL: _response(_body()),
                "http://llm:8000/health": httpx.ConnectError("llm down"),
            }
        )
        ctx = _ctx({SERVER_KEY: _server()}, http)
        ctx.cfg.llm.llm_url = "http://llm:8000/v1/chat/completions"
        result = await check_service_health(ctx)
        labels = [w.label for w in result.errors]
        assert labels == ["llm", f"mcp:{SERVER_KEY}"]

    async def test_missing_http_client_raises_before_any_probe(self) -> None:
        with pytest.raises(RuntimeError, match="http service not initialized"):
            await check_service_health(_ctx({SERVER_KEY: _server()}, None))

    async def test_warning_carries_the_configured_url(self) -> None:
        http = _http({HEALTH_URL: httpx.ConnectError("connection refused")})
        ctx = _ctx({SERVER_KEY: _server(required=False)}, http)
        result = await check_service_health(ctx)
        assert result.warnings[0].url == BASE_URL

    async def test_required_capability_not_proven_is_an_error(self) -> None:
        """T-05 (REQ-005): a green posture gate whose required capability is degraded still blocks."""
        body = _body(
            _security_block(),
            capabilities={"mdq.corpus": {"state": CAPABILITY_STATE_DEGRADED}},
        )
        http = _http({HEALTH_URL: _response(body)})
        with patch(
            "agent.services.mcp_health.load_tool_catalog",
            return_value={
                "server": {SERVER_KEY: {"required_capability": "mdq.corpus"}}
            },
        ):
            result = await check_service_health(_ctx({SERVER_KEY: _server()}, http))
        assert [w.label for w in result.errors] == [f"mcp:{SERVER_KEY}"]
        assert "capability failure" in result.errors[0].message
        assert "required=mdq.corpus not proven" in result.errors[0].message
        assert result.warnings == []

    async def test_required_capability_not_proven_on_an_optional_server_is_a_warning(
        self,
    ) -> None:
        body = _body(
            _security_block(),
            capabilities={"mdq.corpus": {"state": CAPABILITY_STATE_UNAVAILABLE}},
        )
        http = _http({HEALTH_URL: _response(body)})
        with patch(
            "agent.services.mcp_health.load_tool_catalog",
            return_value={
                "server": {SERVER_KEY: {"required_capability": "mdq.corpus"}}
            },
        ):
            result = await check_service_health(
                _ctx({SERVER_KEY: _server(required=False)}, http)
            )
        assert result.errors == []
        assert result.warnings[0].message.startswith(OutputTag.NON_FATAL)
        assert "required=mdq.corpus not proven" in result.warnings[0].message

    async def test_optional_capability_loss_is_a_warning_only(self) -> None:
        """A degraded optional capability never blocks startup, whatever `required` says."""
        body = _body(
            _security_block(),
            capabilities={
                "mdq.corpus": {"state": "ok"},
                "web.search": {"state": CAPABILITY_STATE_DEGRADED},
            },
        )
        http = _http({HEALTH_URL: _response(body)})
        with patch(
            "agent.services.mcp_health.load_tool_catalog",
            return_value={
                "server": {SERVER_KEY: {"required_capability": "mdq.corpus"}}
            },
        ):
            result = await check_service_health(_ctx({SERVER_KEY: _server()}, http))
        assert result.errors == []
        assert "degraded_optional=web.search" in result.warnings[0].message
        assert result.warnings[0].message.startswith(OutputTag.NON_FATAL)

    async def test_unreadable_catalog_falls_back_to_the_legacy_ready_flag(self) -> None:
        """D-6: a missing catalog does not make this gate fail; the FATAL stays at discovery."""
        http = _http({HEALTH_URL: _response(_body(_security_block()))})
        with patch(
            "agent.services.mcp_health.load_tool_catalog",
            side_effect=OSError("no catalog"),
        ):
            result = await check_service_health(_ctx({SERVER_KEY: _server()}, http))
        assert not result.has_issues


class TestCheckReadinessPosture:
    """A Safety or Integrity failure aborts startup whatever `required` says."""

    async def test_integrity_failure_raises_with_remediation(self) -> None:
        http = _http({HEALTH_URL: _response(_body())})
        with pytest.raises(RuntimeError) as excinfo:
            await check_readiness(_ctx({SERVER_KEY: _server()}, http))
        message = str(excinfo.value)
        assert message.startswith(
            "Startup readiness check failed (required services unavailable)"
        )
        assert "integrity" in message
        assert "remediation" in message

    async def test_safety_failure_raises(self) -> None:
        http = _http(
            {
                HEALTH_URL: _response(
                    _body(_security_block(validated=False, ready=False))
                )
            }
        )
        with pytest.raises(RuntimeError) as excinfo:
            await check_readiness(_ctx({SERVER_KEY: _server()}, http))
        assert "safety" in str(excinfo.value)

    async def test_safety_failure_raises_for_an_optional_server(self) -> None:
        """ADR-004 INV-09/INV-10: `required = false` never turns a Safety failure into degraded mode."""
        http = _http(
            {
                HEALTH_URL: _response(
                    _body(_security_block(validated=False, ready=False))
                )
            }
        )
        ctx = _ctx({SERVER_KEY: _server(required=False)}, http)
        with pytest.raises(RuntimeError) as excinfo:
            await check_readiness(ctx)
        assert "safety" in str(excinfo.value)
        assert "remediation" in str(excinfo.value)

    async def test_availability_failure_for_an_optional_server_does_not_raise(
        self,
    ) -> None:
        http = _http({HEALTH_URL: httpx.ConnectError("connection refused")})
        ctx = _ctx({SERVER_KEY: _server(required=False)}, http)
        result = await check_readiness(ctx)
        assert len(result.warnings) == 1
        assert "availability" in result.warnings[0].message

    async def test_readiness_message_carries_no_fingerprint_or_server_text(
        self,
    ) -> None:
        checks = _security_block()["checks"]
        assert isinstance(checks, list)
        for entry in checks:
            entry["message"] = f"read {SECRET_TEXT} with {SECRET_TEXT}"
        posture = _security_block(validated=False, ready=False, checks=checks)
        http = _http({HEALTH_URL: _response(_body(posture, note=SECRET_TEXT))})
        with pytest.raises(RuntimeError) as excinfo:
            await check_readiness(_ctx({SERVER_KEY: _server()}, http))
        message = str(excinfo.value)
        assert SECRET_TEXT not in message
        assert FINGERPRINT not in message

    async def test_green_server_does_not_raise(self) -> None:
        http = _http({HEALTH_URL: _response(_body(_security_block()))})
        result = await check_readiness(_ctx({SERVER_KEY: _server()}, http))
        assert not result.has_issues


class TestOptionalGatesArgument:
    """check_service_health and check_readiness accept pre-collected gates so a
    caller that already probed does not cause a second probe (startrev005)."""

    async def test_passed_gates_are_used_without_a_second_probe(self) -> None:
        """REQ-001/AC-1: passing gates skips the probe and yields the same
        warnings and errors as a probed run for the same gates."""
        probe_http = _http({HEALTH_URL: _response(_body())})
        gates = await collect_server_postures(_ctx({SERVER_KEY: _server()}, probe_http))
        probed = await check_service_health(
            _ctx({SERVER_KEY: _server()}, _http({HEALTH_URL: _response(_body())}))
        )

        with patch(
            "agent.services.mcp_health.collect_server_postures",
            AsyncMock(return_value=gates),
        ) as collect:
            passed = await check_service_health(
                _ctx({SERVER_KEY: _server()}, _http({})), gates=gates
            )

        assert collect.call_count == 0
        assert passed == probed

    async def test_empty_gates_dict_does_not_probe(self) -> None:
        """REQ-001/AC-1: an empty dict is a valid pre-collected result and must
        not trigger a probe; `gates is None`, not truthiness, decides to probe."""
        with patch(
            "agent.services.mcp_health.collect_server_postures",
            AsyncMock(return_value={}),
        ) as collect:
            result = await check_service_health(
                _ctx({SERVER_KEY: _server()}, _http({})), gates={}
            )
        assert collect.call_count == 0
        assert result.warnings == []
        assert result.errors == []

    async def test_without_gates_probes_once(self) -> None:
        """REQ-001/AC-1: omitting gates still probes exactly once."""
        with patch(
            "agent.services.mcp_health.collect_server_postures",
            AsyncMock(return_value={SERVER_KEY: _gate()}),
        ) as collect:
            await check_service_health(
                _ctx(
                    {SERVER_KEY: _server()},
                    _http({HEALTH_URL: _response(_body(_security_block()))}),
                )
            )
        assert collect.call_count == 1

    async def test_passed_gates_raise_same_readiness_error_without_probing(
        self,
    ) -> None:
        """REQ-001/AC-3: check_readiness(ctx, gates=gates) raises the same
        RuntimeError text as a probed run for a Safety failure, without probing."""
        probe_http = _http(
            {
                HEALTH_URL: _response(
                    _body(_security_block(validated=False, ready=False))
                )
            }
        )
        gates = await collect_server_postures(_ctx({SERVER_KEY: _server()}, probe_http))
        with pytest.raises(RuntimeError) as probed_exc:
            await check_readiness(
                _ctx(
                    {SERVER_KEY: _server()},
                    _http(
                        {
                            HEALTH_URL: _response(
                                _body(_security_block(validated=False, ready=False))
                            )
                        }
                    ),
                )
            )
        probed_message = str(probed_exc.value)

        with patch(
            "agent.services.mcp_health.collect_server_postures",
            AsyncMock(return_value=gates),
        ) as collect:
            with pytest.raises(RuntimeError) as passed_exc:
                await check_readiness(
                    _ctx({SERVER_KEY: _server()}, _http({})), gates=gates
                )

        assert collect.call_count == 0
        assert str(passed_exc.value) == probed_message


class TestStaticVsDynamicDisplay:
    """Static visibility and dynamic health render as two labeled values.

    Display composition contract for the /mcp status output (plan AC-4):
    static visibility is config-derived, dynamic health is the registry
    circuit state with a closed reason code and retry timing only for
    UNAVAILABLE/HALF_OPEN rows, and the display path performs no state
    transition.
    """

    @staticmethod
    def _probe(health: str, *, static_visibility: bool = True) -> McpProbeResult:
        return McpProbeResult(
            key=SERVER_KEY,
            transport="http",
            startup_mode="persistent",
            auth=False,
            tier=McpTier.READ_ONLY,
            role="",
            availability=McpAvailability.OK,
            health=health,
            endpoint=BASE_URL,
            static_visibility=static_visibility,
        )

    @staticmethod
    def _unavailable_registry() -> McpServerHealthRegistry:
        registry = McpServerHealthRegistry(
            failure_threshold=3, half_open_cooldown_sec=30.0
        )
        for _ in range(3):
            registry.record_failure(SERVER_KEY)
        return registry

    def test_disabled_server_shows_excluded_and_still_renders_dynamic_state(
        self,
    ) -> None:
        registry = McpServerHealthRegistry()
        registry.record_success(SERVER_KEY)
        static_line, dynamic_line = _format_availability_display(
            self._probe("HEALTHY", static_visibility=False), registry
        )
        assert static_line == "Static visibility: excluded"
        assert dynamic_line == "Dynamic health: HEALTHY"

    def test_enabled_server_shows_visible(self) -> None:
        static_line, _ = _format_availability_display(
            self._probe("HEALTHY", static_visibility=True), McpServerHealthRegistry()
        )
        assert static_line == "Static visibility: visible"

    def test_unavailable_row_carries_reason_and_retry_after(self) -> None:
        registry = self._unavailable_registry()
        _, dynamic_line = _format_availability_display(
            self._probe("UNAVAILABLE"), registry
        )
        retry_text = dynamic_line.split("retry_after=", 1)[1]
        retry_after = int(retry_text)
        assert dynamic_line.startswith(
            "Dynamic health: UNAVAILABLE reason=server_unavailable retry_after="
        )
        assert 0 <= retry_after <= 30

    def test_half_open_row_carries_reason_without_retry_after(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        registry = self._unavailable_registry()
        # Cooldown elapsed: is_unavailable() performs UNAVAILABLE → HALF_OPEN.
        elapsed = time.monotonic() + 31.0
        monkeypatch.setattr(time, "monotonic", lambda: elapsed)
        assert registry.is_unavailable(SERVER_KEY) is False
        assert registry.get_state(SERVER_KEY) == McpServerHealthState.HALF_OPEN
        _, dynamic_line = _format_availability_display(
            self._probe("HALF_OPEN"), registry
        )
        assert dynamic_line == (
            "Dynamic health: HALF_OPEN reason=half_open_trial_in_progress"
        )

    def test_healthy_row_carries_neither_reason_nor_retry_after(self) -> None:
        _, dynamic_line = _format_availability_display(
            self._probe("HEALTHY"), McpServerHealthRegistry()
        )
        assert dynamic_line == "Dynamic health: HEALTHY"

    def test_missing_registry_falls_back_to_reason_without_retry_after(self) -> None:
        _, dynamic_line = _format_availability_display(self._probe("UNAVAILABLE"), None)
        assert dynamic_line == "Dynamic health: UNAVAILABLE reason=server_unavailable"

    def test_display_path_performs_no_state_transition(self) -> None:
        registry = self._unavailable_registry()
        before = registry.get_state(SERVER_KEY)
        _format_availability_display(self._probe("UNAVAILABLE"), registry)
        _format_availability_display(self._probe("UNAVAILABLE"), registry)
        assert registry.get_state(SERVER_KEY) == before
