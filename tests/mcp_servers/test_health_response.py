"""tests/mcp_servers/test_health_response.py

Tests for scripts/mcp_servers/health_response.py: the payload is unchanged when no posture is
supplied, and the Security Posture contract is published verbatim when one is. The read-only dedup
metrics block is published only when a store and its config are wired (mcpdl005 REQ-004). On the
prerequisites path the builder also publishes the capability names the handler declares, carrying
the state and reason the same derivation produced (mcpready001 REQ-001).
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any, cast

import mcp_servers.dispatch as dispatch
import pytest
from fastapi.responses import JSONResponse
from mcp_servers import health_response
from mcp_servers.health_response import (
    HEALTH_STATUS_DEGRADED,
    HEALTH_STATUS_OK,
    audit_availability_state,
    capability_state_for_level,
    dedup_health_details,
    make_health_response,
)
from shared.capacity_metrics import CapacityLevel
from shared.mcp_dedup import DedupStore, DedupStoreConfig
from shared.mcp_health_contract import (
    CAPABILITY_STATE_DEGRADED,
    CAPABILITY_STATE_OK,
    CAPABILITY_STATE_UNAVAILABLE,
    HEALTH_FIELD_AUDIT_AVAILABILITY,
    HEALTH_REASON_CAPACITY_CRITICAL,
    HEALTH_REASON_CONFIG_MISSING,
    HEALTH_SCHEMA_VERSION,
    CapabilityState,
    ReadinessDerivation,
    parse_health_body,
    prerequisite_result,
)
from shared.security.posture_contract import SECURITY_CONTRACT_VERSION, SecurityPosture
from shared.security.result_dto import (
    REASON_ALLOWLIST_EMPTY,
    REASON_CAPABILITY_UNAVAILABLE,
    REASON_OK,
    SecurityCheckResult,
    SecurityCheckStatus,
)

from tests.conftest import AuditClientFixture, build_audit_fixture


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """Bind the stand-in client to the call boundary and restore the state after each test."""
    previous = dispatch.audit_client()
    fixture = build_audit_fixture(service="health-response")
    dispatch.configure_audit_client(fixture.client)
    yield fixture
    dispatch.configure_audit_client(previous)


BASE_KEYS = {
    "status",
    "ready",
    "liveness",
    "restart_recommended",
    "operator_action_required",
    "dependencies",
    "details",
}
# The contract audit-availability field the builder reports from the client state (REQ-010).
CONTRACT_KEYS = BASE_KEYS | {HEALTH_FIELD_AUDIT_AVAILABILITY}
POSTURE_KEYS = {
    "contract_version",
    "server_key",
    "policy_version",
    "validated",
    "ready",
    "fingerprint",
    "checks",
}
# The metric fields the health `details.dedup` block publishes (mcpdl005 REQ-004).
# A per-metric status block appears only when that metric's threshold key is configured.
DEDUP_METRIC_KEYS = {
    "schema_version",
    "db_path",
    "generated_epoch",
    "row_states",
    "pending_overdue",
    "growth_rows_per_hour",
    "wal_size_bytes",
    "legal_hold_states",
    "held_past_retention",
    "lock_wait_ms",
}
# Component-keyed snapshot (execution_snapshot.COMPONENT_KEYS shape).
_SNAP = {
    "deployed_rev": "deadbeef",
    "git_sha": "abcdef1",
    "config_hash": "cafef00d",
    "schema_versions": "rag=17;skill=8",
    "dedup": "gen=1;schema=deadbeef",
    "mdq_schema": "deadbeef",
}


def _body(response: JSONResponse) -> dict[str, object]:
    """The decoded /health payload."""
    return cast("dict[str, object]", json.loads(cast("bytes", response.body)))


def _block(body: dict[str, object], key: str) -> dict[str, Any]:
    """A payload sub-block as an indexable mapping (test-side narrowing)."""
    return cast("dict[str, Any]", body[key])


@pytest.fixture()
def seeded_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[DedupStoreConfig]:
    """A tmp_path store with one row per state, wired into the dispatch globals.

    Every threshold stays unset unless the test names one, so the reported status is the
    configured one, not a default.
    """
    store_config = DedupStoreConfig(db_path=str(tmp_path / "mcp_dedup.sqlite"))
    store = DedupStore(str(store_config.db_path), config=store_config)
    now = time.time()
    old = now - 15 * 86400
    for key in ("kc", "kf", "ki", "kp"):
        store.try_acquire_execution(
            key, "web_search", f"h-{key}", _SNAP, "owner-a", now_epoch=old
        )
    store.record_completed("kc", _SNAP, "done", "owner-a", now_epoch=old)
    store.record_failed("kf", "timeout", "owner-a", now_epoch=old)
    store.mark_interrupted("ki", "owner-a", now_epoch=old)
    monkeypatch.setattr(dispatch, "_dedup_store", store)
    monkeypatch.setattr(dispatch, "_dedup_config", store_config)
    yield store_config
    store.close()


def _posture(*, validated: bool) -> SecurityPosture:
    """A shell posture whose one check follows the requested verdict."""
    check = SecurityCheckResult(
        check_id="server.command_allowlist",
        status=SecurityCheckStatus.OK if validated else SecurityCheckStatus.FAILED,
        reason_code=REASON_OK if validated else REASON_ALLOWLIST_EMPTY,
        message="command allowlist checked",
    )
    return SecurityPosture(
        contract_version=SECURITY_CONTRACT_VERSION,
        server_key="shell",
        policy_version="1",
        validated=validated,
        ready=validated,
        fingerprint="0" * 64,
        checks=(check,),
    )


class TestPayloadWithoutPosture:
    """A server that passes no posture publishes the keys it published before plus the contract
    audit-availability field (REQ-010)."""

    def test_no_posture_publishes_only_the_existing_keys(self) -> None:
        body = _body(make_health_response({}, {"service": "shell-mcp"}))

        assert set(body) == CONTRACT_KEYS
        assert "security" not in body

    def test_no_posture_keeps_a_healthy_server_ready(self) -> None:
        response = make_health_response({}, {"service": "shell-mcp"})

        assert response.status_code == 200
        assert _body(response)["status"] == HEALTH_STATUS_OK
        assert _body(response)["ready"] is True

    def test_no_posture_still_degrades_on_a_dependency_failure(self) -> None:
        response = make_health_response({"db": "unreachable"}, None)
        body = _body(response)

        assert response.status_code == 503
        assert body["status"] == HEALTH_STATUS_DEGRADED
        assert body["ready"] is False
        assert body["operator_action_required"] is True
        assert body["details"] == {}

    def test_the_existing_two_argument_call_form_still_works(self) -> None:
        body = _body(make_health_response({}, {}))

        assert body["dependencies"] == {}
        assert body["details"] == {}


class TestPosturePublication:
    """A server that passes a posture publishes it and lets it decide readiness (REQ-002)."""

    def test_a_validated_posture_adds_the_security_block(self) -> None:
        body = _body(make_health_response({}, {}, security=_posture(validated=True)))

        assert set(body) == CONTRACT_KEYS | {"security"}

    def test_the_security_block_carries_the_contract_field_names(self) -> None:
        body = _body(make_health_response({}, {}, security=_posture(validated=True)))

        assert set(_block(body, "security")) == POSTURE_KEYS

    def test_the_security_block_is_the_posture_published_verbatim(self) -> None:
        posture = _posture(validated=True)
        body = _body(make_health_response({}, {}, security=posture))

        assert body["security"] == posture.to_dict()

    def test_a_failed_posture_makes_the_server_not_ready(self) -> None:
        response = make_health_response({}, {}, security=_posture(validated=False))
        body = _body(response)

        assert response.status_code == 503
        assert body["status"] == HEALTH_STATUS_DEGRADED
        assert body["ready"] is False
        assert body["restart_recommended"] is False

    def test_a_validated_posture_does_not_hide_a_dependency_failure(self) -> None:
        response = make_health_response(
            {"db": "unreachable"},
            {},
            security=_posture(validated=True),
        )

        assert response.status_code == 503
        assert _body(response)["ready"] is False

    def test_the_published_block_carries_no_config_path_or_token(self) -> None:
        body = json.dumps(
            _body(make_health_response({}, {}, security=_posture(validated=True)))
        )

        assert "/opt/llm" not in body
        assert "sk-" not in body


class TestCapabilityBlock:
    """The version-1 capability block is additive (REQ-004, T-04).

    A server that supplies it keeps every key it published before; a server that does not stays
    a legacy body the Agent reads through the contract's legacy branch (D-6).
    """

    def test_supplying_capabilities_adds_the_new_keys_and_keeps_every_previous_one(
        self,
    ) -> None:
        body = _body(
            make_health_response(
                {},
                {"service": "github-mcp"},
                capabilities={
                    "github.operations": CapabilityState(CAPABILITY_STATE_OK)
                },
                degraded_reasons=[HEALTH_REASON_CONFIG_MISSING],
            )
        )

        assert BASE_KEYS <= set(body)
        assert body["health_schema_version"] == HEALTH_SCHEMA_VERSION
        assert body["degraded_reasons"] == [HEALTH_REASON_CONFIG_MISSING]
        assert body["capabilities"] == {
            "github.operations": {"state": CAPABILITY_STATE_OK, "reason_code": None}
        }

    def test_the_emitted_block_is_the_shape_the_contract_parser_reads(self) -> None:
        body = _body(
            make_health_response(
                {},
                {},
                capabilities={
                    "github.api": CapabilityState(
                        CAPABILITY_STATE_DEGRADED, HEALTH_REASON_CONFIG_MISSING
                    )
                },
            )
        )

        report = parse_health_body(body)
        assert report.health_schema_version == HEALTH_SCHEMA_VERSION
        assert report.capabilities["github.api"].state == CAPABILITY_STATE_DEGRADED
        assert report.capabilities["github.api"].reason_code == (
            HEALTH_REASON_CONFIG_MISSING
        )

    def test_no_capabilities_keeps_the_legacy_shape(self) -> None:
        body = _body(make_health_response({}, {"service": "shell-mcp"}))

        assert set(body) == CONTRACT_KEYS
        assert parse_health_body(body).is_legacy is True

    def test_a_reason_code_outside_the_vocabulary_raises(self) -> None:
        with pytest.raises(ValueError, match="degraded_reasons"):
            make_health_response(
                {}, {}, capabilities={}, degraded_reasons=["not_a_code"]
            )

    def test_an_unknown_capability_state_raises(self) -> None:
        with pytest.raises(ValueError, match="capabilities"):
            make_health_response(
                {},
                {},
                capabilities={"github.api": CapabilityState(cast("Any", "broken"))},
            )


def _prerequisites(
    varied: SecurityCheckStatus, reason: str
) -> dict[str, SecurityCheckResult]:
    """Two proven prerequisite results, one varied to the requested status (mcpready001 row 1)."""
    return {
        "sandbox_contract": prerequisite_result(
            "sandbox_contract", SecurityCheckStatus.OK, REASON_OK
        ),
        "cwd_policy": prerequisite_result("cwd_policy", varied, reason),
    }


class TestDeclaredCapabilities:
    """The prerequisites path publishes the names the handler's catalog declares, carrying the
    state and reason the same derivation produced (mcpready001 REQ-001, Decision D2)."""

    def test_a_proven_derivation_publishes_the_declared_name_as_ok(self) -> None:
        body = _body(
            make_health_response(
                {},
                {"service": "shell-mcp"},
                prerequisites=_prerequisites(SecurityCheckStatus.OK, REASON_OK),
                declared_capabilities=["shell.execution"],
            )
        )

        assert body["ready"] is True
        assert _block(body, "capabilities")["shell.execution"] == {
            "state": CAPABILITY_STATE_OK,
            "reason_code": None,
        }

    def test_a_failed_prerequisite_publishes_the_declared_name_as_unavailable(
        self,
    ) -> None:
        body = _body(
            make_health_response(
                {},
                {"service": "shell-mcp"},
                prerequisites=_prerequisites(
                    SecurityCheckStatus.FAILED, REASON_CAPABILITY_UNAVAILABLE
                ),
                declared_capabilities=["shell.execution"],
            )
        )

        assert body["ready"] is False
        assert _block(body, "capabilities")["shell.execution"] == {
            "state": CAPABILITY_STATE_UNAVAILABLE,
            "reason_code": REASON_CAPABILITY_UNAVAILABLE,
        }
        # The prerequisite entries stay next to the declared name (REQ-001).
        assert _block(body, "capabilities")["cwd_policy"]["state"] == (
            CAPABILITY_STATE_UNAVAILABLE
        )

    def test_a_warning_prerequisite_publishes_the_declared_name_as_degraded(
        self,
    ) -> None:
        body = _body(
            make_health_response(
                {},
                {"service": "shell-mcp"},
                prerequisites=_prerequisites(
                    SecurityCheckStatus.WARNING, REASON_CAPABILITY_UNAVAILABLE
                ),
                declared_capabilities=["shell.execution"],
            )
        )

        assert _block(body, "capabilities")["shell.execution"] == {
            "state": CAPABILITY_STATE_DEGRADED,
            "reason_code": REASON_CAPABILITY_UNAVAILABLE,
        }

    def test_declared_name_adds_nothing_to_the_prerequisite_entries_or_counts(
        self,
    ) -> None:
        prerequisites = _prerequisites(SecurityCheckStatus.OK, REASON_OK)
        counts = {"sandbox_contract": 2, "cwd_policy": 3}
        proven_entries = {
            "cwd_policy": {"state": CAPABILITY_STATE_OK, "reason_code": None},
            "sandbox_contract": {"state": CAPABILITY_STATE_OK, "reason_code": None},
        }
        without = _body(
            make_health_response({}, {}, prerequisites=prerequisites, counts=counts)
        )
        with_declared = _body(
            make_health_response(
                {},
                {},
                prerequisites=prerequisites,
                counts=counts,
                declared_capabilities=["shell.execution"],
            )
        )

        assert without["capabilities"] == proven_entries
        assert with_declared["capabilities"] == {
            **proven_entries,
            "shell.execution": {"state": CAPABILITY_STATE_OK, "reason_code": None},
        }
        assert with_declared["counts"] == without["counts"]
        assert with_declared["degraded_reasons"] == without["degraded_reasons"]

    def test_a_declared_name_equal_to_a_prerequisite_raises(self) -> None:
        with pytest.raises(ValueError, match="declared_capabilities"):
            make_health_response(
                {},
                {},
                prerequisites=_prerequisites(SecurityCheckStatus.OK, REASON_OK),
                declared_capabilities=["cwd_policy"],
            )

    def test_declared_names_without_prerequisites_raise(self) -> None:
        with pytest.raises(ValueError, match="declared_capabilities"):
            make_health_response({}, {}, declared_capabilities=["shell.execution"])

    def test_a_declared_name_that_is_not_a_non_empty_str_raises(self) -> None:
        with pytest.raises(ValueError, match="declared_capabilities"):
            make_health_response(
                {},
                {},
                prerequisites=_prerequisites(SecurityCheckStatus.OK, REASON_OK),
                declared_capabilities=[""],
            )

    def test_an_out_of_vocabulary_declared_state_fails_through_the_parser(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The merged block still passes the contract parser, so a bad state fails at the
        producer, not at comparison time."""

        def _bogus(prerequisites: object, counts: object = None) -> ReadinessDerivation:
            code = REASON_CAPABILITY_UNAVAILABLE
            return ReadinessDerivation(
                state=cast("Any", "broken"), codes=(code,), counts={}, statuses={}
            )

        monkeypatch.setattr(health_response, "derive_readiness", _bogus)
        with pytest.raises(ValueError, match="capabilities"):
            make_health_response(
                {},
                {},
                prerequisites=_prerequisites(SecurityCheckStatus.OK, REASON_OK),
                declared_capabilities=["shell.execution"],
            )


class TestAuditAvailability:
    """`/health` reports the client state through the contract field (REQ-010, AC-10).

    The builder states what the boundary client can reach and decides nothing else: readiness is
    the dependencies and the posture, availability is the append path. The three-way mapping is
    the client's state read through the same seam, so the field reports the state it was given
    (REQ-004, AC-4, AC-5).
    """

    def test_an_unbound_boundary_reports_the_unavailable_state(self) -> None:
        dispatch.configure_audit_client(None)
        body = _body(make_health_response({}, {"service": "shell-mcp"}))

        assert body[HEALTH_FIELD_AUDIT_AVAILABILITY] == CAPABILITY_STATE_UNAVAILABLE

    def test_a_reachable_client_reports_ok(self, audit: AuditClientFixture) -> None:
        body = _body(make_health_response({}, {"service": "shell-mcp"}))

        assert audit.writer.is_available() is True
        assert body[HEALTH_FIELD_AUDIT_AVAILABILITY] == CAPABILITY_STATE_OK
        assert audit_availability_state() == CAPABILITY_STATE_OK

    def test_a_client_whose_writer_cannot_be_reached_reports_unavailable(
        self, audit: AuditClientFixture
    ) -> None:
        audit.writer.set_unavailable(False)
        body = _body(make_health_response({}, {"service": "shell-mcp"}))

        assert body[HEALTH_FIELD_AUDIT_AVAILABILITY] == CAPABILITY_STATE_UNAVAILABLE

    def test_a_warning_state_maps_to_degraded(self, audit: AuditClientFixture) -> None:
        audit.writer.set_capacity_state(CapacityLevel.WARNING)
        body = _body(make_health_response({}, {"service": "shell-mcp"}))

        assert body[HEALTH_FIELD_AUDIT_AVAILABILITY] == CAPABILITY_STATE_DEGRADED

    def test_an_ok_state_maps_to_ok(self, audit: AuditClientFixture) -> None:
        audit.writer.set_capacity_state(CapacityLevel.OK)
        body = _body(make_health_response({}, {"service": "shell-mcp"}))

        assert body[HEALTH_FIELD_AUDIT_AVAILABILITY] == CAPABILITY_STATE_OK

    def test_a_critical_state_maps_to_unavailable(
        self, audit: AuditClientFixture
    ) -> None:
        """Critical means new operations are refused, which is the state the Agent reads (AC-4)."""
        audit.writer.set_capacity_state(CapacityLevel.CRITICAL)
        body = _body(make_health_response({}, {"service": "shell-mcp"}))

        assert audit.writer.is_available() is True
        assert body[HEALTH_FIELD_AUDIT_AVAILABILITY] == CAPABILITY_STATE_UNAVAILABLE

    def test_a_writer_that_reports_no_state_maps_to_ok(
        self, audit: AuditClientFixture
    ) -> None:
        """A Writer that answers without the field is the state it has always reported."""
        audit.writer.set_capacity_state(None)
        body = _body(make_health_response({}, {"service": "shell-mcp"}))

        assert body[HEALTH_FIELD_AUDIT_AVAILABILITY] == CAPABILITY_STATE_OK

    def test_no_reason_code_is_attached_to_the_audit_field(
        self, audit: AuditClientFixture
    ) -> None:
        """The field is a state name only, so the capacity code stays on the capability block."""
        audit.writer.set_capacity_state(CapacityLevel.CRITICAL)
        body = _body(
            make_health_response(
                {},
                {"service": "mdq-mcp"},
                capabilities={
                    "db.write": capability_state_for_level(CapacityLevel.CRITICAL)
                },
            )
        )
        parsed = parse_health_body(body)

        assert parsed.audit_availability == CAPABILITY_STATE_UNAVAILABLE
        assert isinstance(body[HEALTH_FIELD_AUDIT_AVAILABILITY], str)
        assert parsed.capabilities["db.write"].reason_code == (
            HEALTH_REASON_CAPACITY_CRITICAL
        )

    def test_availability_is_reported_even_when_the_body_is_degraded(
        self, audit: AuditClientFixture
    ) -> None:
        """The two axes stay separate: a degraded body still reports the append path's state."""
        body = _body(
            make_health_response({"db": "unreachable"}, {"service": "shell-mcp"})
        )

        assert body["status"] == HEALTH_STATUS_DEGRADED
        assert body[HEALTH_FIELD_AUDIT_AVAILABILITY] == CAPABILITY_STATE_OK

    def test_the_field_reaches_the_agent_reader_through_the_contract_parser(
        self, audit: AuditClientFixture
    ) -> None:
        body = _body(make_health_response({}, {"service": "shell-mcp"}))

        assert parse_health_body(body).audit_availability == CAPABILITY_STATE_OK
        assert parse_health_body({"ready": True}).audit_availability == (
            CAPABILITY_STATE_UNAVAILABLE
        )

    def test_the_field_is_written_through_the_parser_with_the_capability_block(
        self, audit: AuditClientFixture
    ) -> None:
        body = _body(
            make_health_response(
                {},
                {"service": "mdq-mcp"},
                capabilities={
                    "db.write": capability_state_for_level(CapacityLevel.CRITICAL)
                },
            )
        )

        assert body[HEALTH_FIELD_AUDIT_AVAILABILITY] == CAPABILITY_STATE_OK
        assert (
            _block(body, "capabilities")["db.write"]["state"]
            == CAPABILITY_STATE_DEGRADED
        )


class TestCapacityCapabilityMapping:
    """The shared mapping from a capacity level to the capability entry (REQ-007, AC-3).

    The assertions name the mapping outcome, not a threshold value, so the unconfirmed defaults
    (UNK-01) are not encoded here. A warning level has no code of its own because the closed
    vocabulary carries one capacity code and it names the critical condition.
    """

    def test_a_critical_level_maps_the_capability_to_degraded_with_the_capacity_code(
        self,
    ) -> None:
        state = capability_state_for_level(CapacityLevel.CRITICAL)
        assert state.state == CAPABILITY_STATE_DEGRADED
        assert state.reason_code == HEALTH_REASON_CAPACITY_CRITICAL

    def test_a_warning_level_reports_degraded_with_no_reason_code(self) -> None:
        state = capability_state_for_level(CapacityLevel.WARNING)
        assert state.state == CAPABILITY_STATE_DEGRADED
        assert state.reason_code is None

    def test_an_unconfigured_level_reports_ok_with_no_reason_code(self) -> None:
        assert capability_state_for_level(None) == CapabilityState(CAPABILITY_STATE_OK)

    def test_the_mapped_entry_reaches_the_body_and_the_reason_list_through_the_builder(
        self,
    ) -> None:
        state = capability_state_for_level(CapacityLevel.CRITICAL)
        body = _body(
            make_health_response(
                {},
                {"service": "mdq-mcp"},
                capabilities={"db.write": state},
                degraded_reasons=[cast("str", state.reason_code)],
            )
        )
        assert body["capabilities"] == {
            "db.write": {
                "state": CAPABILITY_STATE_DEGRADED,
                "reason_code": HEALTH_REASON_CAPACITY_CRITICAL,
            }
        }
        assert body["degraded_reasons"] == [HEALTH_REASON_CAPACITY_CRITICAL]

    def test_an_unconfigured_level_adds_no_reason_code_to_the_body(self) -> None:
        body = _body(
            make_health_response(
                {},
                {"service": "mdq-mcp"},
                capabilities={"db.write": capability_state_for_level(None)},
                degraded_reasons=[],
            )
        )
        assert body["degraded_reasons"] == []
        assert body["capabilities"] == {
            "db.write": {"state": CAPABILITY_STATE_OK, "reason_code": None}
        }
        # The top-level status is decided by the dependencies and the posture, not by a level.
        assert body["status"] == HEALTH_STATUS_OK
        assert body["ready"] is True


class TestDedupHealthDetails:
    """The metrics block appears only when a store and its config are wired (REQ-004)."""

    def test_an_unwired_dispatcher_publishes_no_block(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(dispatch, "_dedup_store", None)
        monkeypatch.setattr(dispatch, "_dedup_config", None)

        # The default is an empty mapping and nothing raises, so /health still answers.
        assert dedup_health_details() == {}
        assert _body(make_health_response({}, {}))["details"] == {}

    def test_a_wired_store_publishes_the_documented_metric_fields(
        self, seeded_store: DedupStoreConfig
    ) -> None:
        block = cast("dict[str, Any]", dedup_health_details()["dedup"])

        assert isinstance(block, dict)
        assert set(block) == DEDUP_METRIC_KEYS
        # D-6: with no threshold configured there is no status block at all.
        assert not (set(block) & {"rows", "growth", "wal"})
        assert block["row_states"] == {
            "completed": 1,
            "failed": 1,
            "interrupted": 1,
            "pending": 1,
        }
        assert block["legal_hold_states"] == []

    def test_only_a_set_and_breached_threshold_adds_its_status_block(
        self, seeded_store: DedupStoreConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # The seeded store holds 4 rows; only the row-count threshold is set, so only that
        # metric reports a status and the other fields stay as they are.
        configured = replace(seeded_store, max_dedup_rows=1)
        monkeypatch.setattr(dispatch, "_dedup_config", configured)
        block = cast("dict[str, Any]", dedup_health_details()["dedup"])

        assert set(block) == DEDUP_METRIC_KEYS | {"rows"}
        assert block["rows"] == {"value": 4, "threshold": 1, "status": "fail"}

    def test_the_response_builder_publishes_the_block_under_dedup(
        self, seeded_store: DedupStoreConfig
    ) -> None:
        block = dedup_health_details()
        body = _body(make_health_response({}, {"service": "web-search-mcp", **block}))

        # The payload the builder publishes is unchanged apart from the contract field; the block
        # sits only inside details.
        assert set(body) == CONTRACT_KEYS
        assert _block(body, "details")["service"] == "web-search-mcp"
        assert set(_block(body, "details")["dedup"]) == DEDUP_METRIC_KEYS
        text = json.dumps(body)
        assert "/opt/llm" not in text
        assert "sk-" not in text


class TestDedupReadIsPure:
    """A /health dedup read on an unconfigured dispatcher changes nothing (D-6 purity)."""

    def test_unconfigured_read_keeps_state_and_logs_nothing(
        self, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        monkeypatch.setattr(dispatch, "_dedup_store", None)
        monkeypatch.setattr(dispatch, "_dedup_config", None)
        before_disabled = dispatch._dedup_disabled
        before_state = dispatch._dedup_start_state

        with caplog.at_level(logging.WARNING):
            block = dedup_health_details()

        assert block == {}
        assert dispatch._dedup_disabled == before_disabled
        assert dispatch._dedup_start_state == before_state
        # Contrast: calling dispatch._dedup_context() here would flip the start state and emit
        # the "not configured" warning — the accessor must never do either.
        assert "not configured" not in caplog.text
