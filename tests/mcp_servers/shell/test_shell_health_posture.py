"""tests/mcp_servers/shell/test_shell_health_posture.py

Security Posture publication and the HTTP bind gate for
scripts/mcp_servers/shell/shell_server.py.

The posture is built once at module import from the already loaded config, so these
tests read the module-level posture, the published `security` block, and the gate that
runs before `run_http()`.

Readiness is read through the single derivation, one case per prerequisite state, and the
startup-posture failure is kept distinct from a runtime degradation.
"""

from __future__ import annotations

import dataclasses
import json
import re
import shutil
from typing import Any

import pytest
from fastapi.testclient import TestClient
from mcp_servers.shell import shell_resource_limits, shell_security_checks, shell_server
from shared.mcp_health_contract import (
    CAPABILITY_STATE_OK,
    CAPABILITY_STATE_UNAVAILABLE,
    READINESS_COUNT_PROVEN,
    derive_readiness,
    prerequisite_result,
)
from shared.security.posture_contract import SECURITY_CONTRACT_VERSION
from shared.security.result_dto import (
    REASON_CAPABILITY_UNAVAILABLE,
    REASON_CONFIG_INVALID,
    REASON_CONTRACT_ENTRY_MISSING,
    REASON_CWD_NOT_VALIDATED,
    REASON_IDENTITY_NOT_APPLIED,
    REASON_NOT_APPLICABLE,
    REASON_OK,
    REASON_SANDBOX_BACKEND_MISSING,
    REASON_SANDBOX_OPTION_UNSUPPORTED,
    REASON_STATIC_PREREQUISITE_DENIED,
    SecurityCheckStatus,
)

from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS

_SHELL_CHECK_IDS = {
    "server.sandbox_backend",
    "server.sandbox_binary",
    "server.command_allowlist",
    "server.resource_limits",
    "server.path_composition",
    "server.cwd_policy",
    "server.allowlist_contract_coverage",
    "server.execution_identity",
    # The contract checks the health posture publishes.
    "server.sandbox_contract",
    "server.sandbox_option_support",
    "server.sandbox_version_policy",
    "server.capability_support",
}
_FINGERPRINT_RE = re.compile(r"\A[0-9a-f]{64}\Z")


@pytest.fixture
def client() -> TestClient:
    """TestClient for the real shell app with the test-suite Bearer token."""
    return TestClient(shell_server.app, headers=MCP_TEST_AUTH_HEADERS)


def _health_body(client: TestClient) -> dict[str, Any]:
    """The `/health` body as the Agent reads it."""
    body: dict[str, Any] = client.get("/health").json()
    return body


def _security_block(client: TestClient) -> dict[str, Any]:
    """Return the `security` block of a real /health response body."""
    block = _health_body(client)["security"]
    assert isinstance(block, dict)
    return block


def _published_check_ids(client: TestClient) -> set[str]:
    """Return the check ids the published block carries."""
    return {str(check["id"]) for check in _security_block(client)["checks"]}


def _capability_entry(body: dict[str, Any], prerequisite: str) -> dict[str, Any] | None:
    """The capability entry for one prerequisite name, or None when the body writes none.

    `not_applicable` has no member in the capability vocabulary, so an unprovable prerequisite
    writes no entry; the cases for those names assert the absence, which is what the contract
    states for them.
    """
    entry = body["capabilities"].get(prerequisite)
    return entry if isinstance(entry, dict) else None


def _observed_body(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    **config_changes: object,
) -> dict[str, Any]:
    """Read the body with one prerequisite state observed through the handler.

    The Audit Writer boundary is patched to the proven state, so `degraded_reasons` carries the
    observed prerequisite's code alone: the derivation reports the codes of the unproven
    prerequisites in name order, and a second unproven prerequisite would put another code in the
    body, which would not decide which rule reported it. Config values are restored.
    """
    monkeypatch.setattr(shell_server, "audit_client_available", lambda: True)
    cfg = shell_server._cfg
    original = dataclasses.replace(cfg)
    for field, value in config_changes.items():
        setattr(cfg, field, value)
    try:
        return _health_body(client)
    finally:
        for field in config_changes:
            setattr(cfg, field, getattr(original, field))


class TestPosturePublication:
    """shell-mcp publishes the posture on /health with no secret in it."""

    def test_health_body_carries_the_security_block(self, client: TestClient) -> None:
        block = _security_block(client)

        assert block["server_key"] == "shell"
        assert block["contract_version"] == SECURITY_CONTRACT_VERSION
        assert block["validated"] is True

    def test_published_check_ids_cover_shell_s_own_rules(
        self, client: TestClient
    ) -> None:
        published = _published_check_ids(client)

        assert _SHELL_CHECK_IDS <= published

    def test_shipped_config_produces_a_validated_posture(self) -> None:
        posture = shell_server._security_posture

        assert posture.validated is True
        assert posture.ready is True

    def test_shipped_config_publishes_the_new_checks_as_passed(
        self, client: TestClient
    ) -> None:
        """The contract checks are published, and the shipped config passes every one."""
        new_ids = {
            "server.path_composition",
            "server.cwd_policy",
            "server.allowlist_contract_coverage",
            "server.execution_identity",
        }
        checks = {check["id"]: check for check in _security_block(client)["checks"]}
        assert new_ids <= set(checks)
        assert all(checks[check_id]["status"] == "ok" for check_id in new_ids)

    def test_block_carries_no_token_path_or_allowlist_entry(
        self, client: TestClient
    ) -> None:
        text = json.dumps(_security_block(client), ensure_ascii=False)
        cfg = shell_server._cfg
        forbidden = [
            cfg.auth_token,
            cfg.default_cwd,
            *cfg.command_allowlist,
        ]

        assert all(value not in text for value in forbidden if value)


class TestPrerequisiteReadiness:
    """Readiness is the single derivation the health body reports.

    One case per prerequisite state, so a state with no case is visible in the coverage report.
    Codes are the constants the vocabulary declares, read through
    `scripts/shared/security/result_dto.py`, so no case restates a code value.
    """

    def test_sandbox_contract_reports_an_unobserved_state(
        self, client: TestClient
    ) -> None:
        """An unobserved option, version, or support set cannot prove the state.

        The self-consistency predicate proves `server.sandbox_contract` itself, but the three
        checks that need an observation report `not_applicable`, and the grouping rule keeps the
        most severe status, so the prerequisite writes no capability entry and the derivation
        counts it neither proven nor degraded.
        """
        body = _health_body(client)
        checks = {check["id"]: check for check in body["security"]["checks"]}

        assert (
            checks[shell_security_checks.CHECK_ID_SANDBOX_CONTRACT]["reason_code"]
            == REASON_OK
        )
        for check_id in (
            shell_security_checks.CHECK_ID_SANDBOX_OPTION_SUPPORT,
            shell_security_checks.CHECK_ID_SANDBOX_VERSION_POLICY,
            shell_security_checks.CHECK_ID_SANDBOX_CAPABILITY_SUPPORT,
        ):
            assert checks[check_id]["reason_code"] == REASON_NOT_APPLICABLE

        assert _capability_entry(body, "sandbox_contract") is None

    def test_executable_resolution_reports_the_observed_denial(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A binary the lookup cannot resolve is a failed prerequisite."""
        monkeypatch.setattr(shell_security_checks.shutil, "which", lambda cmd: None)
        body = _observed_body(client, monkeypatch)

        entry = _capability_entry(body, "executable_resolution")
        assert entry is not None
        assert entry["state"] == CAPABILITY_STATE_UNAVAILABLE
        assert entry["reason_code"] == REASON_SANDBOX_BACKEND_MISSING
        assert body["degraded_reasons"] == [REASON_SANDBOX_BACKEND_MISSING]

    def test_cwd_policy_reports_a_boundary_the_case_supplied(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A policy that names no boundary cannot validate a CWD."""
        body = _observed_body(client, monkeypatch, shell_cwd_allowed_dirs=[])
        entry = _capability_entry(body, "cwd_policy")

        assert entry is not None
        assert entry["state"] == CAPABILITY_STATE_UNAVAILABLE
        assert entry["reason_code"] == REASON_CWD_NOT_VALIDATED
        assert body["degraded_reasons"] == [REASON_CWD_NOT_VALIDATED]

    def test_command_contract_coverage_reports_the_missing_entry(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The code names the state and the count carries the number."""
        body = _observed_body(client, monkeypatch, command_allowlist=["ls"])
        entry = _capability_entry(body, "command_contract_coverage")

        assert entry is not None
        assert entry["state"] == CAPABILITY_STATE_UNAVAILABLE
        assert entry["reason_code"] == REASON_CONTRACT_ENTRY_MISSING
        assert body["degraded_reasons"] == [REASON_CONTRACT_ENTRY_MISSING]

        counts = body["counts"]
        assert isinstance(counts, dict)
        assert all(isinstance(value, int) for value in counts.values())
        assert READINESS_COUNT_PROVEN in counts
        assert counts["command_contract_coverage"] == 0

    def test_execution_identity_reports_the_identity_it_cannot_apply(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An identity the rule refuses is a failed prerequisite."""
        body = _observed_body(client, monkeypatch, execution_user="root")
        entry = _capability_entry(body, "execution_identity")

        assert entry is not None
        assert entry["state"] == CAPABILITY_STATE_UNAVAILABLE
        assert entry["reason_code"] == REASON_IDENTITY_NOT_APPLIED
        assert body["degraded_reasons"] == [REASON_IDENTITY_NOT_APPLIED]

    def test_resource_limits_reports_a_constant_the_case_supplied(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A non-positive limit constant is a failed prerequisite."""
        monkeypatch.setattr(shell_resource_limits, "_MIN_CPU_LIMIT_SEC", 0)
        body = _observed_body(client, monkeypatch)
        entry = _capability_entry(body, "resource_limits")

        assert entry is not None
        assert entry["state"] == CAPABILITY_STATE_UNAVAILABLE
        assert entry["reason_code"] == REASON_CONFIG_INVALID
        assert body["degraded_reasons"] == [REASON_CONFIG_INVALID]

    def test_dedup_readiness_reports_an_unwired_store_as_unprovable(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An unwired store is an unprovable state, not a new code.

        The readiness is read through the existing read-only boundary, so nothing is written here.
        A store the fixture wired reports its existing state, and a store the boundary cannot
        observe writes no capability entry and no code, which is the existing shape rather than a
        new code.
        """
        body = _observed_body(client, monkeypatch)
        wired = _capability_entry(body, "dedup_readiness")
        assert wired is not None
        assert wired["state"] == CAPABILITY_STATE_OK

        monkeypatch.setattr(shell_server, "dedup_health_details", lambda: {})
        unprovable = _health_body(client)

        assert _capability_entry(unprovable, "dedup_readiness") is None
        assert unprovable["degraded_reasons"] == []

    def test_audit_writer_readiness_reports_its_existing_code(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An unavailable Audit Writer yields the code the vocabulary already has."""
        body = _health_body(client)
        entry = _capability_entry(body, "audit_writer_readiness")

        assert entry is not None
        assert entry["state"] == CAPABILITY_STATE_UNAVAILABLE
        assert entry["reason_code"] == REASON_CAPABILITY_UNAVAILABLE

        monkeypatch.setattr(shell_server, "audit_client_available", lambda: True)
        proven = _capability_entry(_health_body(client), "audit_writer_readiness")
        assert proven is not None
        assert proven["state"] == CAPABILITY_STATE_OK
        assert proven["reason_code"] is None

    def test_a_ready_body_carries_no_prerequisite_code(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A ready report proves every prerequisite it can observe and carries no code."""
        monkeypatch.setattr(shell_server, "audit_client_available", lambda: True)
        body = _health_body(client)

        assert body["ready"] is True
        assert body["degraded_reasons"] == []
        assert all(
            entry["reason_code"] is None for entry in body["capabilities"].values()
        )
        assert all(
            entry["state"] == CAPABILITY_STATE_OK
            for entry in body["capabilities"].values()
        )
        assert isinstance(body["counts"], dict)
        # The declared capability name (mcpready001 row 2) is not a prerequisite, so the proven
        # count is compared with the prerequisite entries and the declared name is asserted
        # as its own entry.
        prerequisite_entries = set(body["capabilities"]) - {
            shell_server.SHELL_CAPABILITY
        }
        assert body["counts"][READINESS_COUNT_PROVEN] == len(prerequisite_entries)
        assert shell_server.SHELL_CAPABILITY in body["capabilities"]

    def test_a_ready_body_publishes_the_declared_capability_ok(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The catalog name `shell.execution` is published beside the prerequisite entries
        with the derivation's proven state (Plan AC-1, AC-3)."""
        monkeypatch.setattr(shell_server, "audit_client_available", lambda: True)
        body = _health_body(client)
        entry = _capability_entry(body, shell_server.SHELL_CAPABILITY)

        assert entry is not None
        assert entry["state"] == CAPABILITY_STATE_OK
        assert entry["reason_code"] is None
        # The prerequisite entries are unchanged next to it.
        assert _capability_entry(body, "audit_writer_readiness") is not None

    def test_a_refused_prerequisite_reports_the_declared_capability_as_unavailable(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The declared name carries the derivation's own state and first code (Decision D2):
        a refused prerequisite yields `unavailable` for the name, not `ok` (Plan AC-3)."""
        body = _observed_body(client, monkeypatch, shell_cwd_allowed_dirs=[])
        entry = _capability_entry(body, shell_server.SHELL_CAPABILITY)

        assert entry is not None
        assert entry["state"] == CAPABILITY_STATE_UNAVAILABLE
        assert entry["reason_code"] == REASON_CWD_NOT_VALIDATED

    def test_sh_absence_does_not_change_readiness(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """No readiness input named `sh` remains, so its absence changes nothing.

        No `sh` pin existed to remove: the readiness cases are the assertion for the derivation,
        because the handler reports what the derivation derives and writes no dependency entry.
        """
        real_which = shutil.which
        body = _observed_body(client, monkeypatch)
        monkeypatch.setattr(
            shutil, "which", lambda cmd: None if cmd == "sh" else real_which(cmd)
        )
        without_sh = _health_body(client)

        assert body["dependencies"] == {}
        assert "sh" not in without_sh
        assert without_sh["ready"] == body["ready"]
        assert without_sh["degraded_reasons"] == body["degraded_reasons"]
        assert without_sh["capabilities"] == body["capabilities"]


class TestFingerprintView:
    """The fingerprint view is scalars and counts only."""

    def test_view_carries_counts_instead_of_list_values(self) -> None:
        view = shell_server._shell_security_view(shell_server._cfg)

        assert view["command_allowlist_count"] == len(
            shell_server._cfg.command_allowlist
        )
        assert not any(isinstance(value, list) for value in view.values())

    def test_fingerprint_is_64_lowercase_hex(self) -> None:
        assert _FINGERPRINT_RE.match(shell_server._security_posture.fingerprint)

    def test_fingerprint_changes_when_a_security_setting_changes(self) -> None:
        original = shell_server._security_posture.fingerprint

        shell_server._cfg.shell_sandbox_backend = "none"
        try:
            rebuilt = shell_server._build_security_posture()
        finally:
            shell_server._cfg.shell_sandbox_backend = "firejail"

        assert rebuilt.fingerprint != original

    def test_fingerprint_changes_when_a_new_setting_changes(self) -> None:
        """The view carries the count of the CWD policy boundary, so changing that setting moves
        the fingerprint the Agent reads."""
        original = shell_server._security_posture.fingerprint
        cfg = shell_server._cfg
        allowed = list(cfg.shell_cwd_allowed_dirs)
        cfg.shell_cwd_allowed_dirs = [*allowed, "/srv/second-project"]
        try:
            rebuilt = shell_server._build_security_posture()
        finally:
            cfg.shell_cwd_allowed_dirs = allowed

        assert rebuilt.fingerprint != original


class TestBindGate:
    """shell-mcp does not bind HTTP when validation fails."""

    def test_validated_posture_does_not_block_bind(self) -> None:
        shell_server._enforce_posture_gate()

    def test_empty_allowlist_makes_the_posture_unvalidated(self) -> None:
        cfg = shell_server._cfg
        original = list(cfg.command_allowlist)
        cfg.command_allowlist = []
        try:
            posture = shell_server._build_security_posture()
        finally:
            cfg.command_allowlist = original

        assert posture.validated is False
        failed = {
            check.check_id for check in posture.checks if check.status.value == "failed"
        }
        assert "server.command_allowlist" in failed

    def test_gate_refuses_bind_and_logs_reason_codes(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        cfg = shell_server._cfg
        original = dataclasses.replace(cfg)
        # The new rules fail at the same time, so the refused-bind message reports their codes in
        # the same `check_id:reason_code` shape as the existing one.
        cfg.command_allowlist = []
        cfg.shell_cwd_allowed_dirs = []
        cfg.shell_path = ""
        cfg.execution_user = "root"
        try:
            monkeypatch.setattr(
                shell_server,
                "_security_posture",
                shell_server._build_security_posture(),
            )
        finally:
            cfg.command_allowlist = original.command_allowlist
            cfg.shell_cwd_allowed_dirs = original.shell_cwd_allowed_dirs
            cfg.shell_path = original.shell_path
            cfg.execution_user = original.execution_user

        with pytest.raises(SystemExit) as excinfo:
            shell_server._enforce_posture_gate()

        assert excinfo.value.code == 1
        message = "\n".join(record.getMessage() for record in caplog.records)
        assert "server.command_allowlist:allowlist_empty" in message
        assert "server.cwd_policy:cwd_not_validated" in message
        assert "server.path_composition:path_out_of_boundary" in message
        assert "server.execution_identity:identity_not_applied" in message

    def test_gate_refuses_bind_and_logs_the_contract_coverage_code(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """An uncontracted allowlist entry is reported before bind.

        The coverage rule cannot fail while the allowlist is empty, so its code is asserted as its
        own refused bind rather than added to the multi-failure message.
        """
        cfg = shell_server._cfg
        original = list(cfg.command_allowlist)
        cfg.command_allowlist = ["ls"]
        try:
            monkeypatch.setattr(
                shell_server,
                "_security_posture",
                shell_server._build_security_posture(),
            )
        finally:
            cfg.command_allowlist = original

        with pytest.raises(SystemExit) as excinfo:
            shell_server._enforce_posture_gate()

        assert excinfo.value.code == 1
        message = "\n".join(record.getMessage() for record in caplog.records)
        assert "server.allowlist_contract_coverage:contract_entry_missing" in message
        assert "refusing to bind" in message

    def test_health_returns_503_when_the_posture_is_not_validated(
        self,
        client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        cfg = shell_server._cfg
        original = list(cfg.command_allowlist)
        cfg.command_allowlist = []
        try:
            monkeypatch.setattr(
                shell_server,
                "_security_posture",
                shell_server._build_security_posture(),
            )
            response = client.get("/health")
        finally:
            cfg.command_allowlist = original

        assert response.status_code == 503
        body: dict[str, Any] = response.json()
        assert body["ready"] is False
        assert body["security"]["validated"] is False


class TestStartupFailureVersusRuntimeDegradation:
    """The bind refusal and the runtime state are reported by different paths."""

    def test_contract_violation_refuses_bind_as_a_posture_failure(
        self,
        client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """An observed option set that lacks a required option refuses the bind.

        The handler passes no observed values, so the case supplies the observation the contract
        validates against. An empty observed set is an observation, not a missing one, which is what
        emits the state code instead of `not_applicable`. The refusal is the posture's, and the same
        observation reaches the health body only as the capability state its rule decided.
        """
        cfg = shell_server._cfg
        observed = shell_security_checks.validate_shell_security(
            cfg.shell_sandbox_backend,
            cfg.command_allowlist,
            contract_entries=shell_server._COMMAND_ARG_CONTRACT.keys(),
            cwd_allowed_dirs=cfg.shell_cwd_allowed_dirs,
            execution_user=cfg.execution_user,
            shell_path=cfg.shell_path,
            observed_options=frozenset(),
        )
        monkeypatch.setattr(shell_server, "_shell_checks", lambda _cfg: observed)
        posture = shell_server._build_security_posture()
        monkeypatch.setattr(shell_server, "_security_posture", posture)
        checks = {check.check_id: check for check in posture.checks}
        option_id = shell_security_checks.CHECK_ID_SANDBOX_OPTION_SUPPORT

        assert checks[option_id].status is SecurityCheckStatus.FAILED
        assert checks[option_id].reason_code == REASON_SANDBOX_OPTION_UNSUPPORTED
        assert posture.validated is False

        with pytest.raises(SystemExit) as excinfo:
            shell_server._enforce_posture_gate()

        assert excinfo.value.code == 1
        message = "\n".join(record.getMessage() for record in caplog.records)
        assert f"{option_id}:{REASON_SANDBOX_OPTION_UNSUPPORTED}" in message
        assert "refusing to bind" in message

        body = _health_body(client)
        entry = _capability_entry(body, "sandbox_contract")
        assert entry is not None
        assert entry["state"] == CAPABILITY_STATE_UNAVAILABLE
        assert entry["reason_code"] == REASON_SANDBOX_OPTION_UNSUPPORTED
        assert REASON_STATIC_PREREQUISITE_DENIED not in body["degraded_reasons"]

    def test_the_gate_owned_code_cannot_travel_through_the_derivation(self) -> None:
        """`static_prerequisite_denied` is refused by the derivation.

        The code is a member of the reason-code vocabulary but not of the health path's, so a bind
        refusal cannot be reported as a runtime degradation. The same prerequisite read with the code
        its own rule decided reports the runtime state instead.
        """
        denied = prerequisite_result(
            "sandbox_contract",
            SecurityCheckStatus.FAILED,
            REASON_STATIC_PREREQUISITE_DENIED,
        )
        with pytest.raises(ValueError):
            derive_readiness({"sandbox_contract": denied})

        observed = prerequisite_result(
            "sandbox_contract",
            SecurityCheckStatus.FAILED,
            REASON_SANDBOX_OPTION_UNSUPPORTED,
        )
        derivation = derive_readiness({"sandbox_contract": observed})

        assert derivation.state == CAPABILITY_STATE_UNAVAILABLE
        assert derivation.codes == (REASON_SANDBOX_OPTION_UNSUPPORTED,)


class TestAvailabilityEvaluatesChecksOnce:
    """One availability decision reads one observation of the security checks."""

    def test_shell_checks_called_once_per_decision(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls: list[object] = []
        real = shell_server._shell_checks

        def counting(cfg: Any) -> Any:
            calls.append(cfg)
            return real(cfg)

        monkeypatch.setattr(shell_server, "_shell_checks", counting)

        shell_server._shell_tool_availability(shell_server._cfg, "shell_run")

        assert len(calls) == 1
