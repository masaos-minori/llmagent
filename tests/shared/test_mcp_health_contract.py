"""tests/shared/test_mcp_health_contract.py
Strict-parse coverage for the shared `/health` body contract: full body, legacy
body, wrong-typed field, out-of-vocabulary reason code, unknown capability state, and
the audit-availability field (Plan auditsql003 row 4, REQ-010).

shellmcp005 adds the closed-vocabulary guard and the derivation shape: the pinned set is the
plan's 13 members, every code the derivation emits is a member of the single vocabulary, and a
ready derivation carries no code (REQ-005, REQ-006, AC-2, AC-5, AC-6, REQ-007).
"""

from __future__ import annotations

import pytest
from shared.mcp_health_contract import (
    AUDIT_AVAILABILITY_DEFAULT,
    CAPABILITY_STATE_DEGRADED,
    CAPABILITY_STATE_OK,
    CAPABILITY_STATE_UNAVAILABLE,
    HEALTH_DEGRADED_REASON_CODES,
    HEALTH_FIELD_AUDIT_AVAILABILITY,
    HEALTH_REASON_CAPACITY_CRITICAL,
    HEALTH_REASON_CONFIG_MISSING,
    HEALTH_REASON_HALF_OPEN_TRIAL_IN_PROGRESS,
    HEALTH_REASON_SERVER_UNAVAILABLE,
    HEALTH_SCHEMA_VERSION,
    LEGACY_HEALTH_SCHEMA_VERSION,
    PREREQUISITE_REASON_CODES,
    PREREQUISITE_RULE_REASON_CODES,
    READINESS_COUNT_PROVEN,
    READINESS_PREREQUISITE_NAMES,
    CapabilityState,
    HealthReport,
    derive_readiness,
    parse_health_body,
    prerequisite_result,
)
from shared.security.result_dto import (
    REASON_CAPABILITY_UNAVAILABLE,
    REASON_CONTRACT_COVERAGE_GAP,
    REASON_CONTRACT_VERSION_UNSUPPORTED,
    REASON_CWD_POLICY_MISMATCH,
    REASON_IDENTITY_UNAVAILABLE,
    REASON_LIMITS_NOT_APPLIABLE,
    REASON_OK,
    REASON_READINESS_SCOPE_MISMATCH,
    REASON_SANDBOX_OPTION_UNSUPPORTED,
    REASON_SANDBOX_VERSION_BELOW_POLICY,
    REASON_STATIC_PREREQUISITE_DENIED,
    SECURITY_REASON_CODES,
    SecurityCheckStatus,
)

# The health vocabulary as the plan defines it (plan row 2): the codes already pinned, plus the
# 9 codes plan row 1 declares. The rule codes the contract composes into the same set are asserted
# through membership, not restated here, so this module keeps one enumeration of the plan's decision.
_HEALTH_PLAN_CODES = frozenset(
    {
        HEALTH_REASON_CONFIG_MISSING,
        HEALTH_REASON_SERVER_UNAVAILABLE,
        HEALTH_REASON_HALF_OPEN_TRIAL_IN_PROGRESS,
        HEALTH_REASON_CAPACITY_CRITICAL,
        REASON_CONTRACT_VERSION_UNSUPPORTED,
        REASON_SANDBOX_OPTION_UNSUPPORTED,
        REASON_SANDBOX_VERSION_BELOW_POLICY,
        REASON_CAPABILITY_UNAVAILABLE,
        REASON_CWD_POLICY_MISMATCH,
        REASON_CONTRACT_COVERAGE_GAP,
        REASON_IDENTITY_UNAVAILABLE,
        REASON_LIMITS_NOT_APPLIABLE,
        REASON_READINESS_SCOPE_MISMATCH,
    }
)


# One code per prerequisite name, so a shape case names the prerequisite it decides rather than a
# code value, and the names carry distinct codes for the name-order assertion. Names are written in
# name order, which is the order the derivation reports codes in.
_PREREQUISITE_BY_CODE = {
    "audit_writer_readiness": REASON_CAPABILITY_UNAVAILABLE,
    "command_contract_coverage": REASON_CONTRACT_COVERAGE_GAP,
    "cwd_policy": REASON_CWD_POLICY_MISMATCH,
    "dedup_readiness": REASON_READINESS_SCOPE_MISMATCH,
    "execution_identity": REASON_IDENTITY_UNAVAILABLE,
    "resource_limits": REASON_LIMITS_NOT_APPLIABLE,
    "sandbox_contract": REASON_CONTRACT_VERSION_UNSUPPORTED,
}


class TestFullBodyParse:
    """A version-1 body with the capability block parses field by field."""

    def test_full_body_keeps_every_contract_field(self) -> None:
        body = {
            "health_schema_version": 1,
            "liveness": True,
            "ready": False,
            "degraded_reasons": [HEALTH_REASON_CONFIG_MISSING],
            "capabilities": {
                "github.operations": "ok",
                "github.api": {
                    "state": "degraded",
                    "reason_code": HEALTH_REASON_CONFIG_MISSING,
                },
            },
        }
        report = parse_health_body(body)

        assert isinstance(report, HealthReport)
        assert report.health_schema_version == HEALTH_SCHEMA_VERSION
        assert report.liveness is True
        assert report.ready is False
        assert report.degraded_reasons == (HEALTH_REASON_CONFIG_MISSING,)
        assert report.capabilities["github.operations"] == CapabilityState(
            CAPABILITY_STATE_OK
        )
        assert report.capabilities["github.api"].state == "degraded"
        assert (
            report.capabilities["github.api"].reason_code
            == HEALTH_REASON_CONFIG_MISSING
        )
        assert report.is_legacy is False

    def test_capability_block_is_read_only(self) -> None:
        report = parse_health_body(
            {"liveness": True, "ready": True, "capabilities": {}}
        )
        with pytest.raises(TypeError):
            report.capabilities["x"] = CapabilityState(CAPABILITY_STATE_OK)


class TestLegacyBodyParse:
    """A body with only `liveness`/`ready` stays parseable (D-6 legacy branch)."""

    def test_legacy_body_parses_with_defaults(self) -> None:
        report = parse_health_body({"status": "ok", "ready": True, "liveness": True})

        assert report.health_schema_version == LEGACY_HEALTH_SCHEMA_VERSION
        assert report.liveness is True
        assert report.ready is True
        assert report.degraded_reasons == ()
        assert report.capabilities == {}
        assert report.is_legacy is True

    def test_empty_capability_block_reads_as_legacy(self) -> None:
        report = parse_health_body(
            {"ready": False, "liveness": True, "capabilities": {}}
        )
        assert report.is_legacy is True


class TestStrictFieldTypes:
    """A present field of the wrong type is rejected, never coerced."""

    def test_wrong_typed_bool_field_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="liveness"):
            parse_health_body({"liveness": "true", "ready": True})

    def test_boolean_is_not_an_integer_schema_version(self) -> None:
        with pytest.raises(ValueError, match="health_schema_version"):
            parse_health_body({"health_schema_version": True, "ready": True})

    def test_non_object_body_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="body"):
            parse_health_body(["not", "an", "object"])

    def test_degraded_reasons_must_be_a_list_of_codes(self) -> None:
        with pytest.raises(ValueError, match="degraded_reasons"):
            parse_health_body({"ready": True, "degraded_reasons": "config_missing"})


class TestClosedVocabulary:
    """Reason codes and capability states are closed sets; unknown values are rejected."""

    def test_reason_code_outside_the_vocabulary_is_rejected(self) -> None:
        assert HEALTH_DEGRADED_REASON_CODES == _HEALTH_PLAN_CODES | set(
            PREREQUISITE_RULE_REASON_CODES
        )
        assert len(_HEALTH_PLAN_CODES) == 13
        assert _HEALTH_PLAN_CODES <= HEALTH_DEGRADED_REASON_CODES
        with pytest.raises(ValueError, match="degraded_reasons"):
            parse_health_body(
                {"ready": True, "degraded_reasons": ["dependency_failure"]}
            )

    def test_every_code_the_derivation_reads_is_a_member_of_the_single_vocabulary(
        self,
    ) -> None:
        """REQ-006: the health set is a subset of `SECURITY_REASON_CODES`, not a second vocabulary.

        The plan's 13 members are the codes the derivation can carry; the rule codes the contract
        composes into the same set are checked through membership, not restated as literals.
        """
        assert HEALTH_DEGRADED_REASON_CODES <= SECURITY_REASON_CODES
        assert set(PREREQUISITE_REASON_CODES) <= _HEALTH_PLAN_CODES
        assert PREREQUISITE_RULE_REASON_CODES <= HEALTH_DEGRADED_REASON_CODES

    def test_the_gate_owned_code_is_not_in_the_health_vocabulary(self) -> None:
        """REQ-007: the code a bind refusal reports stays out of a runtime degradation."""
        assert REASON_STATIC_PREREQUISITE_DENIED in SECURITY_REASON_CODES
        assert REASON_STATIC_PREREQUISITE_DENIED not in HEALTH_DEGRADED_REASON_CODES

    @pytest.mark.parametrize("code", sorted(_HEALTH_PLAN_CODES))
    def test_each_pinned_code_is_parsed_against_the_closed_set(self, code: str) -> None:
        """AC-5: a code the pin names is accepted by the parser through the same definition."""
        report = parse_health_body({"ready": False, "degraded_reasons": [code]})
        assert report.degraded_reasons == (code,)

    def test_the_capacity_code_is_accepted_on_both_sides_of_the_contract(self) -> None:
        """The added code is read by the producer and the consumer through the same definition."""
        report = parse_health_body(
            {
                "ready": False,
                "degraded_reasons": [HEALTH_REASON_CAPACITY_CRITICAL],
                "capabilities": {
                    "db.write": {
                        "state": "degraded",
                        "reason_code": HEALTH_REASON_CAPACITY_CRITICAL,
                    }
                },
            }
        )
        assert HEALTH_REASON_CAPACITY_CRITICAL in report.degraded_reasons
        state = report.capabilities["db.write"]
        assert state.reason_code == HEALTH_REASON_CAPACITY_CRITICAL
        assert state.state == CAPABILITY_STATE_DEGRADED

    def test_capability_reason_code_outside_the_vocabulary_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="capabilities.github.api"):
            parse_health_body(
                {
                    "ready": True,
                    "capabilities": {
                        "github.api": {
                            "state": "degraded",
                            "reason_code": "token_missing",
                        }
                    },
                }
            )

    def test_unknown_capability_state_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="capabilities.github.api"):
            parse_health_body({"ready": True, "capabilities": {"github.api": "broken"}})

    def test_capability_entry_must_be_a_state_or_an_object(self) -> None:
        with pytest.raises(ValueError, match="capabilities.github.api"):
            parse_health_body({"ready": True, "capabilities": {"github.api": 1}})


class TestDerivationShape:
    """REQ-005, AC-6: the derivation is one record, so a consumer cannot recompute a field."""

    def test_a_ready_derivation_carries_no_code(self) -> None:
        """AC-2: every proven prerequisite yields an empty code tuple."""
        derivation = derive_readiness(
            {
                name: prerequisite_result(name, SecurityCheckStatus.OK, REASON_OK)
                for name in READINESS_PREREQUISITE_NAMES
            }
        )

        assert derivation.state == CAPABILITY_STATE_OK
        assert derivation.codes == ()
        assert derivation.counts[READINESS_COUNT_PROVEN] == len(
            READINESS_PREREQUISITE_NAMES
        )
        assert all(
            status is SecurityCheckStatus.OK for status in derivation.statuses.values()
        )

    def test_a_failed_prerequisite_reports_state_code_and_counts_as_one_record(
        self,
    ) -> None:
        """AC-5, AC-6: state, codes, and counts are read from the same record, codes in name order."""
        for name, code in _PREREQUISITE_BY_CODE.items():
            derivation = derive_readiness(
                {name: prerequisite_result(name, SecurityCheckStatus.FAILED, code)}
            )

            assert derivation.state == CAPABILITY_STATE_UNAVAILABLE
            assert derivation.codes == (code,)
            assert derivation.counts[READINESS_COUNT_PROVEN] == 0
            assert derivation.statuses[name] is SecurityCheckStatus.FAILED

    def test_a_warning_prerequisite_reports_degraded_with_its_code(self) -> None:
        for name, code in _PREREQUISITE_BY_CODE.items():
            derivation = derive_readiness(
                {name: prerequisite_result(name, SecurityCheckStatus.WARNING, code)}
            )

            assert derivation.state == CAPABILITY_STATE_DEGRADED
            assert derivation.codes == (code,)
            assert derivation.statuses[name] is SecurityCheckStatus.WARNING

    def test_names_are_read_in_name_order(self) -> None:
        """The codes are the derivation's in name order, so the order is the contract's, not a message."""
        prerequisites = {
            name: prerequisite_result(
                name,
                SecurityCheckStatus.FAILED,
                _PREREQUISITE_BY_CODE[name],
            )
            for name in sorted(_PREREQUISITE_BY_CODE)
        }
        derivation = derive_readiness(prerequisites)

        assert derivation.codes == tuple(
            _PREREQUISITE_BY_CODE[name] for name in sorted(prerequisites)
        )

    def test_an_unprovable_prerequisite_is_neither_proven_nor_degraded(self) -> None:
        """`not_applicable` writes no code, so it cannot be a member of the degraded set."""
        name = "dedup_readiness"
        for code in sorted(_HEALTH_PLAN_CODES):
            derivation = derive_readiness(
                {
                    name: prerequisite_result(
                        name, SecurityCheckStatus.NOT_APPLICABLE, code
                    )
                }
            )

            assert derivation.state == CAPABILITY_STATE_OK
            assert derivation.codes == ()
            assert derivation.counts[READINESS_COUNT_PROVEN] == 0
            assert not derivation.proven(name)

    def test_the_gate_owned_code_is_refused_by_the_derivation(self) -> None:
        """REQ-007: a bind refusal cannot travel through the derivation as a runtime state."""
        name = "sandbox_contract"
        denied = prerequisite_result(
            name, SecurityCheckStatus.FAILED, REASON_STATIC_PREREQUISITE_DENIED
        )

        with pytest.raises(ValueError, match="closed vocabulary"):
            derive_readiness({name: denied})

    def test_a_code_outside_the_vocabulary_is_refused_at_construction(self) -> None:
        """REQ-006: the guard rejects a code the closed vocabulary does not name."""
        name = "sandbox_contract"
        with pytest.raises(ValueError, match="reason_code"):
            prerequisite_result(name, SecurityCheckStatus.FAILED, "dependency_failure")


class TestAuditAvailabilityField:
    """The audit-availability field is one contract field and is never omitted (REQ-010, AC-10)."""

    def test_the_recorded_field_name_is_the_single_contract_field(self) -> None:
        assert HEALTH_FIELD_AUDIT_AVAILABILITY == "audit_availability"

    def test_a_reported_state_is_carried_through_the_contract(self) -> None:
        report = parse_health_body(
            {"ready": True, "liveness": True, "audit_availability": "degraded"}
        )
        assert report.audit_availability == CAPABILITY_STATE_DEGRADED

    def test_an_omitted_field_still_reports_unavailable(self) -> None:
        """Fail-closed: the state is represented, not omitted, when the body carries no field."""
        assert AUDIT_AVAILABILITY_DEFAULT == CAPABILITY_STATE_UNAVAILABLE
        report = parse_health_body({"ready": True, "liveness": True})
        assert report.audit_availability == CAPABILITY_STATE_UNAVAILABLE

    def test_wrong_typed_availability_field_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="audit_availability"):
            parse_health_body({"ready": True, "audit_availability": True})

    def test_unknown_availability_state_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="audit_availability"):
            parse_health_body({"ready": True, "audit_availability": "broken"})
