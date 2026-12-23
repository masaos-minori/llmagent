"""
tests/mcp_servers/shell/test_readiness_agreement.py
Cross-reader agreement: `/health`, the status display, the discovery gate, and dispatch report the
same state, code, and counts from the single readiness derivation (REQ-008, REQ-009, AC-8).

Each case passes one input to the four readers and reads each reader's own output, because the point
of the assertion is that no reader recomputes a value (AC-6). The readers' interfaces carry different
fields, so each half of the agreement is asserted where the reader reports it: the state and the code
at the health payload, the code and the numbers at the display row, the decision and the naming at the
gate, and the decision plus the resolver's value at the dispatch boundary.

Source issue: issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md.
"""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Mapping
from typing import Any, cast
from unittest.mock import MagicMock, patch

import pytest
from agent.services.mcp_health import PostureGate, classify_capabilities
from agent.services.mcp_status import McpStatusService
from agent.services.models import McpProbeResult
from mcp_servers import dispatch as dispatch_mod
from mcp_servers import health_response
from mcp_servers.models import McpTool
from mcp_servers.server import build_tools_response
from mcp_servers.shell import shell_server
from shared.error_codes import UNEXPECTED_ERROR, code_for_reason_code
from shared.mcp_config import McpServerConfig, StartupMode, TransportType
from shared.mcp_health_contract import (
    CAPABILITY_STATE_DEGRADED,
    CAPABILITY_STATE_OK,
    CAPABILITY_STATE_UNAVAILABLE,
    HEALTH_FIELD_COUNTS,
    PREREQUISITE_STATE_BY_STATUS,
    READINESS_COUNT_PROVEN,
    READINESS_PREREQUISITE_NAMES,
    HealthReport,
    parse_health_body,
    prerequisite_result,
    readiness_from_report,
)
from shared.security.result_dto import (
    REASON_CAPABILITY_UNAVAILABLE,
    REASON_OK,
    SECURITY_REASON_CODES,
    SecurityCheckResult,
    SecurityCheckStatus,
)

pytestmark = pytest.mark.contract

PREREQUISITE_NAMES: tuple[str, ...] = tuple(sorted(READINESS_PREREQUISITE_NAMES))

# The capability name the shell server publishes: its module constant `SHELL_CAPABILITY`, matching
# `required_capability = "shell.execution"` in `config/tool_catalog.toml`. A literal here on purpose:
# importing the shell server module for the constant would run its bootstrap (config load, auth
# attach) inside pytest (mcpready001 row 6).
DECLARED_CAPABILITY = "shell.execution"

# The two names the dispatch boundary can decide from its own observation (plan row 13).
GATE_NAMES: tuple[str, ...] = ("dedup_readiness", "audit_writer_readiness")

# The recovery location plan row 32 documents. The mapping is the module's own record, because this
# module does not read `docs/`; the case asserts it covers every prerequisite name, so a state added
# to the vocabulary without a documented recovery requirement fails here (REQ-009, AC-8).
RECOVERY_CHECKLIST = "docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md"
RECOVERY_REQUIREMENT_BY_PREREQUISITE: dict[str, str] = {
    "audit_writer_readiness": RECOVERY_CHECKLIST,
    "command_contract_coverage": RECOVERY_CHECKLIST,
    "cwd_policy": RECOVERY_CHECKLIST,
    "dedup_readiness": RECOVERY_CHECKLIST,
    "execution_identity": RECOVERY_CHECKLIST,
    "resource_limits": RECOVERY_CHECKLIST,
    "sandbox_contract": RECOVERY_CHECKLIST,
    "executable_resolution": RECOVERY_CHECKLIST,
}

STATES: tuple[tuple[SecurityCheckStatus, str], ...] = (
    (SecurityCheckStatus.OK, CAPABILITY_STATE_OK),
    (SecurityCheckStatus.WARNING, CAPABILITY_STATE_DEGRADED),
    (SecurityCheckStatus.FAILED, CAPABILITY_STATE_UNAVAILABLE),
)


def _input_results(
    name: str, status: SecurityCheckStatus
) -> dict[str, SecurityCheckResult]:
    """The same input for the four readers: one name varied, the rest proven.

    The full prerequisite set is supplied because every consumer's derivation supplies
    `audit_writer_readiness` through the audit-availability field, so a single-name input would
    compute `prerequisites_proven` over a different set than the producer wrote.
    """
    code = (
        REASON_OK if status is SecurityCheckStatus.OK else REASON_CAPABILITY_UNAVAILABLE
    )
    return {
        entry: prerequisite_result(
            entry,
            status if entry == name else SecurityCheckStatus.OK,
            code if entry == name else REASON_OK,
        )
        for entry in PREREQUISITE_NAMES
    }


def _input_counts() -> dict[str, int]:
    """One number per prerequisite, so a count rendered as narrative text fails (AC-5)."""
    return {name: index for index, name in enumerate(PREREQUISITE_NAMES, start=1)}


def _health_payload(
    name: str,
    status: SecurityCheckStatus,
    results: Mapping[str, SecurityCheckResult],
    counts: Mapping[str, int],
    monkeypatch: pytest.MonkeyPatch,
) -> dict[str, object]:
    """The `/health` body the handler writes for the input (plan row 7).

    The audit-availability field is reported from the bound client state (REQ-010), so the case
    patches it to the state it varies for `audit_writer_readiness` and to `ok` otherwise; unpatched
    the comparison would be between two different observations.
    """
    state = PREREQUISITE_STATE_BY_STATUS[status]
    monkeypatch.setattr(
        health_response,
        "audit_availability_state",
        lambda: state if name == "audit_writer_readiness" else CAPABILITY_STATE_OK,
    )
    response = health_response.make_health_response(
        {},
        prerequisites=results,
        counts=counts,
        declared_capabilities=(DECLARED_CAPABILITY,),
    )
    return cast(dict[str, object], json.loads(cast(bytes, response.body).decode()))


def _gate(report: HealthReport) -> PostureGate:
    """The discovery gate for the same parsed report (plan row 12)."""
    return PostureGate(
        server_key="shell",
        required=True,
        reachable=True,
        posture_accepted=True,
        ready=report.ready,
        validated=True,
        reason_code=REASON_OK,
        report=report,
    )


async def _display_row(
    body: dict[str, object], *, disabled: bool = False
) -> McpProbeResult:
    """The status display's own row for the same body (plan row 11)."""
    cfg = McpServerConfig(
        transport=TransportType.HTTP,
        url="http://127.0.0.1:8000",
        startup_mode=StartupMode.NONE if disabled else StartupMode.PERSISTENT,
        auth_token="test-token",
    )
    ctx = MagicMock()
    ctx.cfg.mcp.mcp_servers = {"shell": cfg}
    ctx.services_required.runtime_tools = None

    class _FakeResponse:
        status_code = 200

        def json(self) -> dict[str, object]:
            return body

    class _FakeClient:
        def __init__(self, **kwargs: object) -> None:
            pass

        async def __aenter__(self) -> _FakeClient:
            return self

        async def __aexit__(self, *args: object) -> None:
            pass

        async def get(self, *args: object, **kwargs: object) -> _FakeResponse:
            return _FakeResponse()

    with patch("agent.services.mcp_status.httpx.AsyncClient", _FakeClient):
        results = await McpStatusService(ctx=ctx).probe_all()
    return results[0]


class TestReadersReportOneResultForOnePrerequisiteState:
    """REQ-008, REQ-009, AC-8: one input, four readers, one state, code, and counts.

    The round trip is the guard for the recorded finding: the handler writes `prerequisites_proven`
    into the body's `counts`, so the consumers must read that body back through the route. Before the
    fix the route refused the key, the display reported no reason value, and the gate raised, so the
    readers disagreed for a producer-written body.
    """

    @pytest.mark.parametrize("name", PREREQUISITE_NAMES)
    @pytest.mark.parametrize("status, state", STATES)
    async def test_four_readers_agree_for_the_same_input(
        self,
        name: str,
        status: SecurityCheckStatus,
        state: str,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Each unavailable state has a case here, and its recovery requirement is plan row 32's."""
        results = _input_results(name, status)
        counts = _input_counts()
        payload = _health_payload(name, status, results, counts, monkeypatch)
        report = parse_health_body(payload)
        expected_code = (
            None if status is SecurityCheckStatus.OK else REASON_CAPABILITY_UNAVAILABLE
        )

        # Reader 1: the health payload the handler wrote from the input.
        capabilities = cast(dict[str, dict[str, object]], payload["capabilities"])
        entry = capabilities[name]
        assert cast(str, entry["state"]) == state
        assert entry["reason_code"] == expected_code
        if expected_code is not None:
            assert expected_code in SECURITY_REASON_CODES
            assert cast(list[str], payload["degraded_reasons"]) == [expected_code]

        # The declared capability name joins the prerequisite entries with the derivation
        # aggregate (mcpready001 row 6): the same state and code the input produces.
        declared = capabilities[DECLARED_CAPABILITY]
        assert cast(str, declared["state"]) == state
        assert declared["reason_code"] == expected_code
        assert len(capabilities) == len(PREREQUISITE_NAMES) + 1

        # Reader 2: the display's own row for the same body.
        row = await _display_row(payload)
        assert row.health_reason == ("" if expected_code is None else expected_code)
        row_counts = cast(Mapping[str, int], row.body[HEALTH_FIELD_COUNTS])
        assert row_counts == payload[HEALTH_FIELD_COUNTS]
        assert all(isinstance(value, int) for value in row_counts.values())

        # Reader 3: the gate's decision, read through its own interface.
        finding = classify_capabilities(_gate(report), name)
        assert finding.required_proven == (state == CAPABILITY_STATE_OK)
        other = (
            PREREQUISITE_NAMES[0]
            if name != PREREQUISITE_NAMES[0]
            else PREREQUISITE_NAMES[1]
        )
        naming = classify_capabilities(_gate(report), other)
        # The optional-loss list is read from the published entries (mcp_health.py's decision),
        # so the declared name joins it when this probe queries a prerequisite name and the
        # derivation is not proven. Production queries for this server pass the catalog
        # capability (`config/tool_catalog.toml`), which the list excludes, so no production
        # decision moves (Plan AC-4).
        expected_optional = (
            ()
            if state == CAPABILITY_STATE_OK
            else tuple(sorted((name, DECLARED_CAPABILITY)))
        )
        assert naming.degraded_optional == expected_optional

        # Reader 4: the dispatch boundary, for the names it can observe.
        if name in GATE_NAMES:
            gate_result = dispatch_mod._gate_prerequisite(name, finding.required_proven)
            if status is SecurityCheckStatus.WARNING:
                # Recorded finding (plan row 27): the boundary's boolean cannot carry a warning, so
                # the shape agrees only for the states a boolean expresses; the decision agrees.
                assert gate_result.status is SecurityCheckStatus.FAILED
            else:
                assert gate_result == results[name]
            reported = code_for_reason_code(gate_result.reason_code)
            if expected_code is None:
                assert reported == code_for_reason_code(REASON_OK)
            else:
                # The gate code is not named by the resolver table, so the resolved value is the
                # resolver's fallback for the code the health reader reported (AC-12).
                assert (
                    reported == code_for_reason_code(expected_code) == UNEXPECTED_ERROR
                )
        else:
            # Naming only: the boundary has no observation path for this name, so the case asserts
            # the name is part of the derivation's set and is not one the gate can decide.
            assert name in READINESS_PREREQUISITE_NAMES
            assert name not in GATE_NAMES

    @pytest.mark.parametrize("status, state", STATES)
    async def test_producer_counts_read_back_as_the_derivation_counts(
        self, status: SecurityCheckStatus, state: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """AC-5, AC-8: the same numbers reach every reader that reports counts.

        `prerequisites_proven` is the derivation's computation, so the route reads the body the
        producer wrote and reports its own value; for the full input the producer's set and the
        consumer's set are the same set, so the numbers agree.
        """
        name = "command_contract_coverage"
        results = _input_results(name, status)
        counts = _input_counts()
        payload = _health_payload(name, status, results, counts, monkeypatch)
        report = parse_health_body(payload)
        # The aggregate is the derivation's when the reader declares the prerequisite, which is the
        # shape the discovery gate uses; a reader that declares none reads the ready flag instead.
        derivation = readiness_from_report(report, name)

        assert derivation.state == state
        assert dict(derivation.counts) == cast(
            Mapping[str, int], payload[HEALTH_FIELD_COUNTS]
        )
        assert derivation.counts[READINESS_COUNT_PROVEN] == sum(
            1 for result in results.values() if result.status is SecurityCheckStatus.OK
        )

        row = await _display_row(payload)
        assert row.self_reported_status == payload["status"]
        assert cast(Mapping[str, int], row.body[HEALTH_FIELD_COUNTS]) == cast(
            Mapping[str, int], payload[HEALTH_FIELD_COUNTS]
        )

        # Recorded finding: a reader with no declared capability takes the aggregate from the ready
        # flag, so a warning-only report reads as unavailable through that route while the display's
        # reported aggregate is the body's degraded status. The state that every reader shares is the
        # per-name entry, not this aggregate.
        no_capability = readiness_from_report(report)
        assert no_capability.state == (
            CAPABILITY_STATE_OK if report.ready else CAPABILITY_STATE_UNAVAILABLE
        )


class TestReadyReportCarriesNoCode:
    """AC-2: a ready report means every static prerequisite is proven and no code is present."""

    async def test_no_reader_reports_a_code_for_a_ready_derivation(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-005, AC-2: the ready report carries no prerequisite code in any reader."""
        results = _input_results("sandbox_contract", SecurityCheckStatus.OK)
        payload = _health_payload(
            "sandbox_contract",
            SecurityCheckStatus.OK,
            results,
            _input_counts(),
            monkeypatch,
        )
        report = parse_health_body(payload)

        assert cast(list[str], payload["degraded_reasons"]) == []
        assert all(
            entry["reason_code"] is None
            for entry in cast(
                dict[str, dict[str, object]], payload["capabilities"]
            ).values()
        )
        # The declared name is part of the ready report: proven, no code (mcpready001 row 6).
        ready_entry = cast(dict[str, dict[str, object]], payload["capabilities"])[
            DECLARED_CAPABILITY
        ]
        assert ready_entry["state"] == CAPABILITY_STATE_OK
        assert ready_entry["reason_code"] is None

        row = await _display_row(payload)
        assert row.health_reason == ""

        finding = classify_capabilities(_gate(report), "sandbox_contract")
        assert finding.required_proven is True
        assert finding.degraded_optional == ()

        for name in GATE_NAMES:
            gate_result = dispatch_mod._gate_prerequisite(name, True)
            assert gate_result.reason_code == REASON_OK
            assert gate_result.status is SecurityCheckStatus.OK


class TestDisabledToolIsNotLlmVisibleByDefault:
    """AC-7: `/v1/tools` and the display report the same tool as not LLM-visible by default.

    The two readers read different sources, the tool's `enabled` annotation and the config's
    `is_disabled` flag, so the case asserts the reported outcome; the gate half of the same criterion
    is plan row 26's.
    """

    async def test_both_readers_report_the_disabled_tool_as_not_visible(self) -> None:
        """REQ-008, AC-7: the tool listing excludes it by default and the row says not visible."""
        tool = cast(dict[str, object], dict(shell_server.TOOL_LIST[0]))
        tool["enabled"] = False
        cfg = McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:8000",
            startup_mode=StartupMode.NONE,
            auth_token="test-token",
        )

        def names(response: dict[str, Any]) -> list[str]:
            return [
                cast(str, cast(dict[str, object], entry)["name"])
                for entry in cast(list[dict[str, object]], response["tools"])
            ]

        assert names(build_tools_response([cast(McpTool, tool)], "shell")) == []
        assert names(
            build_tools_response([cast(McpTool, tool)], "shell", include_disabled=True)
        ) == [tool["name"]]

        body: dict[str, object] = {
            "health_schema_version": 1,
            "liveness": True,
            "ready": True,
            "capabilities": {"audit_writer_readiness": {"state": CAPABILITY_STATE_OK}},
        }
        row = await _display_row(body, disabled=True)

        assert cfg.is_disabled is True
        assert row.static_visibility is False


class TestNoPathOrUsernameInAnyReaderOutput:
    """AC-5: no emitted value from any reader carries a path or a user name."""

    async def test_the_four_outputs_carry_names_codes_and_numbers_only(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-006, AC-5: the control that keeps an operational value out of every reader."""
        path_value = "/opt/llm/sqlite-vec/vec0.so"
        user_value = "sugimoto"
        name = "resource_limits"
        results = _input_results(name, SecurityCheckStatus.FAILED)
        payload = _health_payload(
            name, SecurityCheckStatus.FAILED, results, _input_counts(), monkeypatch
        )
        # The display field a producer might compose from an operational value; the row transports
        # the body unchanged, so it is excluded from the scan (plan row 25's decision).
        payload["reason"] = f"limits not appliable for {user_value} at {path_value}"
        report = parse_health_body(payload)

        row = await _display_row(payload)
        outputs: dict[str, list[object]] = {
            "health": [
                payload["capabilities"],
                payload[HEALTH_FIELD_COUNTS],
                payload["degraded_reasons"],
            ],
            "display": [row],
            "gate": [classify_capabilities(_gate(report), name)],
            "dispatch": [
                code_for_reason_code(REASON_CAPABILITY_UNAVAILABLE),
                dispatch_mod._gate_prerequisite(
                    "audit_writer_readiness",
                    classify_capabilities(
                        _gate(report), "audit_writer_readiness"
                    ).required_proven,
                ),
            ],
        }

        for source, values in outputs.items():
            for value in values:
                if isinstance(value, McpProbeResult):
                    # The raw `body` field transports the producer's text unchanged, so the scan
                    # covers the fields the reader renders (plan row 25's decision).
                    rendered_fields = [
                        field.name
                        for field in dataclasses.fields(value)
                        if field.name != "body"
                    ]
                    for field_name in rendered_fields:
                        field_value = getattr(value, field_name)
                        if isinstance(field_value, str):
                            assert path_value not in field_value, (
                                f"{source}.{field_name}"
                            )
                            assert user_value not in field_value, (
                                f"{source}.{field_name}"
                            )
                    continue
                rendered = str(value)
                assert path_value not in rendered, source
                assert user_value not in rendered, source

        counts = cast(Mapping[str, int], payload[HEALTH_FIELD_COUNTS])
        assert all(isinstance(number, int) for number in counts.values())
        assert all(isinstance(count_name, str) for count_name in counts)
        # The declared entry is inside the scanned capability block: it carries a vocabulary
        # state and code, which is what the scan above just cleared (mcpready001 row 6).
        declared = cast(dict[str, dict[str, object]], payload["capabilities"])[
            DECLARED_CAPABILITY
        ]
        assert declared == {
            "state": CAPABILITY_STATE_UNAVAILABLE,
            "reason_code": REASON_CAPABILITY_UNAVAILABLE,
        }


class TestRecoveryRequirementIsRecordedForEveryUnavailableState:
    """REQ-009, AC-8: every unavailable state has a case here and a documented recovery location."""

    def test_every_prerequisite_state_names_the_recovery_requirement_location(
        self,
    ) -> None:
        """REQ-009: the mapping covers the vocabulary, so a state without recovery fails."""
        assert set(RECOVERY_REQUIREMENT_BY_PREREQUISITE) == set(
            READINESS_PREREQUISITE_NAMES
        )
        assert all(
            entry == RECOVERY_CHECKLIST
            for entry in RECOVERY_REQUIREMENT_BY_PREREQUISITE.values()
        )

    def test_the_dispatch_boundary_decides_only_the_names_it_observes(self) -> None:
        """The naming this case asserts is the boundary's own set of readable names (AC-6)."""
        assert set(GATE_NAMES) <= set(READINESS_PREREQUISITE_NAMES)
        assert len(READINESS_PREREQUISITE_NAMES) > len(GATE_NAMES)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
