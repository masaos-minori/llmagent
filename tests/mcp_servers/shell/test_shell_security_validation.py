"""tests/mcp_servers/shell/test_shell_security_validation.py

Tests for scripts/mcp_servers/shell/shell_service_static_helpers.py: init_sandbox() refuses every
backend it cannot prove safe, and validate_shell_security() reports the same rules as posture checks.
The contract checks (REQ-002) are asserted here as startup posture failures, and the present and absent
binary pins keep the fail-closed startup behavior (AC-3).
"""

from __future__ import annotations

from collections.abc import Collection, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from mcp_servers.shell import shell_sandbox_contract as contract
from mcp_servers.shell import shell_service_static_helpers as startup
from mcp_servers.shell.shell_models import ShellAuthorizationError
from mcp_servers.shell.shell_service_static_helpers import (
    init_sandbox,
    resolve_executable,
    validate_shell_security,
)
from shared.protocols.shell import ShellPolicy
from shared.security.posture_contract import COMMON_CHECK_IDS, REQUIRED_CHECK_IDS
from shared.security.result_dto import (
    REASON_ALLOWLIST_EMPTY,
    REASON_CAPABILITY_UNAVAILABLE,
    REASON_CONTRACT_ENTRY_MISSING,
    REASON_CWD_NOT_VALIDATED,
    REASON_DUPLICATE_BASENAME,
    REASON_IDENTITY_NOT_APPLIED,
    REASON_NOT_APPLICABLE,
    REASON_OK,
    REASON_PATH_OUT_OF_BOUNDARY,
    REASON_SANDBOX_BACKEND_MISSING,
    REASON_SANDBOX_BACKEND_UNSUPPORTED,
    REASON_SANDBOX_OPTION_UNSUPPORTED,
    REASON_SANDBOX_VERSION_BELOW_POLICY,
    REASON_SYMLINK_ESCAPE,
    SecurityCheckResult,
    SecurityCheckStatus,
)

SHELL_SERVER_CHECK_IDS = (
    "server.sandbox_backend",
    "server.sandbox_binary",
    "server.command_allowlist",
    "server.resource_limits",
    "server.path_composition",
    "server.cwd_policy",
    "server.allowlist_contract_coverage",
    "server.execution_identity",
    # The contract checks plan row 3 publishes, in the order the startup flow emits them.
    "server.sandbox_contract",
    "server.sandbox_option_support",
    "server.sandbox_version_policy",
    "server.capability_support",
)
# The contract checks whose state depends on a value the service must observe: with no value
# observed they report not_applicable, which is the state plan row 5 defines (AC-3).
UNOBSERVED_CONTRACT_CHECK_IDS = (
    "server.sandbox_option_support",
    "server.sandbox_version_policy",
    "server.capability_support",
)
_WHICH_TARGET = "mcp_servers.shell.shell_service_static_helpers.shutil.which"


@pytest.fixture(autouse=True)
def _firejail_present() -> Iterator[None]:
    """Make the firejail binary present for every test here, so no test depends on the host."""
    with patch(_WHICH_TARGET, return_value="/usr/bin/firejail"):
        yield


def _results(
    backend: str,
    command_allowlist: tuple[str, ...] = ("ls",),
    *,
    contract_entries: tuple[str, ...] | None = None,
    cwd_allowed_dirs: tuple[str, ...] = ("/validated/dir",),
    execution_user: str = "",
    shell_path: str = "/usr/bin:/bin",
    observed_options: Collection[str] | None = None,
    observed_support: Collection[str] | None = None,
    observed_version: str | None = None,
) -> dict[str, SecurityCheckResult]:
    """Shell's check results keyed by check id.

    The keyword defaults are the configuration that satisfies every rule, so a test changes only
    the one value whose rule it asserts. `contract_entries` defaults to the allowlist it covers.
    The observed values are what the service saw at startup; `None` means unobserved, which is the
    state a case asserts as `not_applicable`.
    """
    covered = command_allowlist if contract_entries is None else contract_entries
    return {
        result.check_id: result
        for result in validate_shell_security(
            backend,
            command_allowlist,
            contract_entries=covered,
            cwd_allowed_dirs=cwd_allowed_dirs,
            execution_user=execution_user,
            shell_path=shell_path,
            observed_options=observed_options,
            observed_support=observed_support,
            observed_version=observed_version,
        )
    }


def _segments(segments: tuple[int, ...]) -> str:
    """A dotted value built from numeric segments, so a case states no version text (AC-10)."""
    return ".".join(str(part) for part in segments)


class TestInitSandboxFailClosed:
    """No backend value reaches the caller without being proven safe (REQ-005)."""

    def test_none_backend_raises(self) -> None:
        with pytest.raises(RuntimeError, match="not a sandboxing backend"):
            init_sandbox("none")

    def test_empty_backend_raises(self) -> None:
        with pytest.raises(RuntimeError, match="not a sandboxing backend"):
            init_sandbox("")

    def test_unrecognized_backend_raises(self) -> None:
        with pytest.raises(RuntimeError, match="not a sandboxing backend"):
            init_sandbox("firejail-lite")

    def test_refusal_message_names_the_backend_value(self) -> None:
        with pytest.raises(RuntimeError) as excinfo:
            init_sandbox("none")

        assert "backend='none'" in str(excinfo.value)

    def test_firejail_with_binary_present_returns_the_backend(self) -> None:
        assert init_sandbox("firejail") == "firejail"

    def test_firejail_with_missing_binary_raises(self) -> None:
        with patch(_WHICH_TARGET, return_value=None):
            with pytest.raises(RuntimeError, match="not found in PATH"):
                init_sandbox("firejail")


class TestValidateShellSecurityChecks:
    """The same rules as reportable posture checks, in a fixed order."""

    def test_returns_only_check_results(self) -> None:
        results = validate_shell_security("firejail", ("ls",))

        assert results
        assert all(isinstance(result, SecurityCheckResult) for result in results)

    def test_emits_the_required_check_ids_in_the_declared_order(self) -> None:
        results = validate_shell_security(
            "firejail",
            ("ls",),
            contract_entries=("ls",),
            cwd_allowed_dirs=("/validated/dir",),
            shell_path="/usr/bin:/bin",
        )

        assert [result.check_id for result in results] == list(SHELL_SERVER_CHECK_IDS)

    def test_check_ids_match_the_frozen_shell_contract(self) -> None:
        required = REQUIRED_CHECK_IDS["shell"]

        assert set(required) - set(COMMON_CHECK_IDS) == set(SHELL_SERVER_CHECK_IDS)

    def test_never_raises_for_a_policy_violation(self) -> None:
        results = validate_shell_security("none", ())

        assert len(results) == len(SHELL_SERVER_CHECK_IDS)

    def test_all_checks_pass_for_a_valid_configuration(self) -> None:
        results = _results("firejail", ("ls", "echo"))

        # The eight rule checks and the contract predicate are proven from the values this call
        # supplies. The three contract checks that need an observation the service did not make
        # report not_applicable, so no call site has to decide a policy here (AC-3).
        assert [results[check_id].status for check_id in SHELL_SERVER_CHECK_IDS] == [
            SecurityCheckStatus.OK
            if check_id not in UNOBSERVED_CONTRACT_CHECK_IDS
            else SecurityCheckStatus.NOT_APPLICABLE
            for check_id in SHELL_SERVER_CHECK_IDS
        ]
        assert all(
            result.reason_code == REASON_OK
            for check_id, result in results.items()
            if check_id not in UNOBSERVED_CONTRACT_CHECK_IDS
        )
        for check_id in UNOBSERVED_CONTRACT_CHECK_IDS:
            assert results[check_id].reason_code == REASON_NOT_APPLICABLE


class TestSandboxBackendChecks:
    """server.sandbox_backend and server.sandbox_binary carry the same rule init_sandbox enforces."""

    def test_unsupported_backend_fails_the_backend_check(self) -> None:
        results = _results("none")

        assert results["server.sandbox_backend"].status is SecurityCheckStatus.FAILED
        assert (
            results["server.sandbox_backend"].reason_code
            == REASON_SANDBOX_BACKEND_UNSUPPORTED
        )

    def test_unsupported_backend_makes_the_binary_check_not_applicable(self) -> None:
        results = _results("none")

        assert (
            results["server.sandbox_binary"].status
            is SecurityCheckStatus.NOT_APPLICABLE
        )
        assert results["server.sandbox_binary"].reason_code == REASON_NOT_APPLICABLE

    def test_missing_binary_fails_only_the_binary_check(self) -> None:
        with patch(_WHICH_TARGET, return_value=None):
            results = _results("firejail")

        assert results["server.sandbox_backend"].status is SecurityCheckStatus.OK
        assert results["server.sandbox_binary"].status is SecurityCheckStatus.FAILED
        assert (
            results["server.sandbox_binary"].reason_code
            == REASON_SANDBOX_BACKEND_MISSING
        )

    def test_backend_message_names_the_backend_not_the_allowlist(self) -> None:
        results = _results("none", ("curl",))
        message = results["server.sandbox_backend"].message

        assert "none" in message
        assert "curl" not in message


class TestCommandAllowlistCheck:
    """An empty allowlist is FAILED with no suppression flag, matching Shell's refusal behavior."""

    def test_empty_allowlist_fails_with_allowlist_empty(self) -> None:
        results = _results("firejail", ())

        assert results["server.command_allowlist"].status is SecurityCheckStatus.FAILED
        assert results["server.command_allowlist"].reason_code == REASON_ALLOWLIST_EMPTY

    def test_non_empty_allowlist_passes_and_hides_its_entries(self) -> None:
        results = _results("firejail", ("curl", "wget"))
        message = results["server.command_allowlist"].message

        assert results["server.command_allowlist"].status is SecurityCheckStatus.OK
        assert "2" in message
        assert "curl" not in message
        assert "wget" not in message


class TestResourceLimitsCheck:
    """server.resource_limits is the technical-safety check Shell owns."""

    def test_shipped_constants_pass(self) -> None:
        results = _results("firejail")

        assert results["server.resource_limits"].status is SecurityCheckStatus.OK

    def test_a_non_positive_constant_fails_the_check(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            "mcp_servers.shell.shell_service_static_helpers._MAX_SUBPROCESS_COUNT",
            0,
        )
        results = _results("firejail")

        assert results["server.resource_limits"].status is SecurityCheckStatus.FAILED
        assert "_MAX_SUBPROCESS_COUNT" in results["server.resource_limits"].message


class TestPathCompositionCheck:
    """server.path_composition: the child `PATH` comes only from the server search path."""

    def test_declared_search_path_passes(self) -> None:
        assert (
            _results("firejail")["server.path_composition"].status
            is SecurityCheckStatus.OK
        )

    def test_empty_search_path_fails_the_check(self) -> None:
        results = _results("firejail", shell_path="")

        assert results["server.path_composition"].status is SecurityCheckStatus.FAILED
        assert (
            results["server.path_composition"].reason_code
            == REASON_PATH_OUT_OF_BOUNDARY
        )


class TestCwdPolicyCheck:
    """server.cwd_policy: a validated CWD is required, so inheritance is not a fallback."""

    def test_declared_boundary_passes(self) -> None:
        assert (
            _results("firejail")["server.cwd_policy"].status is SecurityCheckStatus.OK
        )

    def test_missing_boundary_fails_the_check(self) -> None:
        results = _results("firejail", cwd_allowed_dirs=())

        assert results["server.cwd_policy"].status is SecurityCheckStatus.FAILED
        assert results["server.cwd_policy"].reason_code == REASON_CWD_NOT_VALIDATED


class TestAllowlistContractCoverageCheck:
    """server.allowlist_contract_coverage: an allowlist entry without a contract entry fails startup."""

    def test_covered_allowlist_passes(self) -> None:
        results = _results("firejail", ("ls",))

        assert (
            results["server.allowlist_contract_coverage"].status
            is SecurityCheckStatus.OK
        )

    def test_uncovered_entry_fails_with_the_contract_reason(self) -> None:
        results = _results("firejail", ("ls", "pytest"), contract_entries=("ls",))

        assert (
            results["server.allowlist_contract_coverage"].status
            is SecurityCheckStatus.FAILED
        )
        assert (
            results["server.allowlist_contract_coverage"].reason_code
            == REASON_CONTRACT_ENTRY_MISSING
        )

    def test_failure_message_counts_entries_and_hides_them(self) -> None:
        results = _results("firejail", ("curl", "pytest"), contract_entries=("curl",))
        message = results["server.allowlist_contract_coverage"].message

        assert "1" in message
        assert "curl" not in message
        assert "pytest" not in message


class TestExecutionIdentityCheck:
    """server.execution_identity: a configured identity that cannot be applied fails startup."""

    def test_inherited_identity_passes(self) -> None:
        results = _results("firejail")

        assert results["server.execution_identity"].status is SecurityCheckStatus.OK
        assert results["server.execution_identity"].reason_code == REASON_OK

    def test_root_identity_fails_the_check(self) -> None:
        results = _results("firejail", execution_user="root")

        assert results["server.execution_identity"].status is SecurityCheckStatus.FAILED
        assert (
            results["server.execution_identity"].reason_code
            == REASON_IDENTITY_NOT_APPLIED
        )

    def test_unresolvable_identity_fails_the_check(self) -> None:
        results = _results("firejail", execution_user="no-such-user")

        assert results["server.execution_identity"].status is SecurityCheckStatus.FAILED
        assert (
            results["server.execution_identity"].reason_code
            == REASON_IDENTITY_NOT_APPLIED
        )

    def test_resolvable_non_root_identity_passes(self) -> None:
        entry = SimpleNamespace(pw_uid=1001, pw_gid=1001)
        with patch(
            "mcp_servers.shell.shell_service_static_helpers.pwd.getpwnam",
            return_value=entry,
        ):
            results = _results("firejail", execution_user="www-data")

        assert results["server.execution_identity"].status is SecurityCheckStatus.OK


class TestSandboxOptionSupportCheck:
    """server.sandbox_option_support: the observed option set against the contract's required set (REQ-002)."""

    def test_observed_set_without_a_required_option_fails_the_check(self) -> None:
        """REQ-002, AC-3: an observed gap is a posture failure, which is the path that refuses the bind.

        The bind refusal itself is pinned by plan row 19, so this case asserts the failure state the
        startup gate reads, not the runtime degradation, which REQ-007 keeps separate.
        """
        missing = sorted(contract.REQUIRED_OPTIONS)[0]
        observed = frozenset(set(contract.REQUIRED_OPTIONS) - {missing})
        check = _results("firejail", observed_options=observed)[
            startup.CHECK_ID_SANDBOX_OPTION_SUPPORT
        ]

        assert check.status is SecurityCheckStatus.FAILED
        assert check.reason_code == REASON_SANDBOX_OPTION_UNSUPPORTED
        assert "firejail" in check.message
        for option in contract.REQUIRED_OPTIONS:
            assert option not in check.message

    def test_complete_observed_set_proves_the_check(self) -> None:
        """REQ-002, AC-3: an observed set that provides every required option reports the proven state."""
        check = _results("firejail", observed_options=contract.REQUIRED_OPTIONS)[
            startup.CHECK_ID_SANDBOX_OPTION_SUPPORT
        ]

        assert check.status is SecurityCheckStatus.OK
        assert check.reason_code == REASON_OK


class TestSandboxVersionPolicyCheck:
    """server.sandbox_version_policy: the observed version against the declared policy (REQ-002)."""

    def test_observed_version_below_the_policy_fails_the_check(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-002, AC-3, AC-10: the case asserts the state only, with no version value.

        The policy carries no value (`UNK-01`), so the case supplies the numeric segments the
        comparison needs; nothing here asserts a version string, and the message carries the backend
        value and the state only.
        """
        assert contract.MIN_SUPPORTED_VERSION is None
        below_policy = _segments((1, 9))
        monkeypatch.setattr(startup, "MIN_SUPPORTED_VERSION", _segments((2, 0)))
        check = _results("firejail", observed_version=below_policy)[
            startup.CHECK_ID_SANDBOX_VERSION_POLICY
        ]

        assert check.status is SecurityCheckStatus.FAILED
        assert check.reason_code == REASON_SANDBOX_VERSION_BELOW_POLICY
        assert "firejail" in check.message
        assert below_policy not in check.message


class TestSandboxCapabilitySupportCheck:
    """server.capability_support: the compile-time support set, asserted as a state only (REQ-002)."""

    def test_observed_set_without_a_required_element_fails_the_check(self) -> None:
        """REQ-002, AC-3: the required support is asserted as the state, not as runtime enforcement.

        `UNK-04` is unconfirmed, so the case cannot assert that the host runs the element; it asserts
        only that an observed set lacking it reports the state code plan row 1 names.
        """
        missing = sorted(contract.COMPILE_TIME_SUPPORT)[0]
        observed = frozenset(set(contract.COMPILE_TIME_SUPPORT) - {missing})
        check = _results("firejail", observed_support=observed)[
            startup.CHECK_ID_SANDBOX_CAPABILITY_SUPPORT
        ]

        assert check.status is SecurityCheckStatus.FAILED
        assert check.reason_code == REASON_CAPABILITY_UNAVAILABLE
        assert "firejail" in check.message
        for element in contract.COMPILE_TIME_SUPPORT:
            assert element not in check.message

    def test_complete_observed_set_proves_the_check(self) -> None:
        """REQ-002, AC-3: an observed set that provides every required element reports the proven state."""
        check = _results("firejail", observed_support=contract.COMPILE_TIME_SUPPORT)[
            startup.CHECK_ID_SANDBOX_CAPABILITY_SUPPORT
        ]

        assert check.status is SecurityCheckStatus.OK
        assert check.reason_code == REASON_OK

    def test_unobserved_support_set_reports_not_applicable(self) -> None:
        """REQ-002, AC-3: an unobserved value cannot prove the state, so no case asserts enforcement."""
        check = _results("firejail")[startup.CHECK_ID_SANDBOX_CAPABILITY_SUPPORT]

        assert check.status is SecurityCheckStatus.NOT_APPLICABLE
        assert check.reason_code == REASON_NOT_APPLICABLE


class TestExecutableResolution:
    """resolve_executable applies the rules the canonical contract states (REQ-005, AC-3)."""

    @staticmethod
    def _binary(directory: Path) -> Path:
        """Create an executable regular file and return its path."""
        directory.mkdir(parents=True, exist_ok=True)
        binary = directory / "ls"
        binary.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        binary.chmod(0o755)
        return binary

    def test_plain_token_resolves_to_an_absolute_path(self, tmp_path: Path) -> None:
        binary = self._binary(tmp_path)

        assert resolve_executable("ls", str(tmp_path)) == str(binary)

    def test_path_operand_is_refused(self, tmp_path: Path) -> None:
        self._binary(tmp_path)
        with pytest.raises(ShellAuthorizationError) as excinfo:
            resolve_executable("sub/ls", str(tmp_path))

        assert excinfo.value.code == REASON_PATH_OUT_OF_BOUNDARY

    def test_candidate_outside_the_search_path_is_refused(self, tmp_path: Path) -> None:
        self._binary(tmp_path)
        with pytest.raises(ShellAuthorizationError) as excinfo:
            resolve_executable("ls", str(tmp_path.parent))

        assert excinfo.value.code == REASON_PATH_OUT_OF_BOUNDARY

    def test_non_executable_candidate_is_refused(self, tmp_path: Path) -> None:
        plain = tmp_path / "ls"
        plain.write_text("not executable", encoding="utf-8")
        with pytest.raises(ShellAuthorizationError) as excinfo:
            resolve_executable("ls", str(tmp_path))

        assert excinfo.value.code == REASON_PATH_OUT_OF_BOUNDARY

    def test_symlinked_candidate_is_refused(self, tmp_path: Path) -> None:
        target = self._binary(tmp_path / "outside")
        (tmp_path / "inside").mkdir(parents=True, exist_ok=True)
        (tmp_path / "inside" / "ls").symlink_to(target)

        with pytest.raises(ShellAuthorizationError) as excinfo:
            resolve_executable("ls", str(tmp_path / "inside"))

        assert excinfo.value.code == REASON_SYMLINK_ESCAPE

    def test_ambiguous_basename_is_refused(self, tmp_path: Path) -> None:
        first = self._binary(tmp_path / "first")
        second = self._binary(tmp_path / "second")
        search_path = f"{first.parent}:{second.parent}"

        with pytest.raises(ShellAuthorizationError) as excinfo:
            resolve_executable("ls", search_path)

        assert excinfo.value.code == REASON_DUPLICATE_BASENAME

    def test_refusal_message_names_the_rule_not_the_operand(
        self, tmp_path: Path
    ) -> None:
        self._binary(tmp_path)
        with pytest.raises(ShellAuthorizationError) as excinfo:
            resolve_executable("sub/ls", str(tmp_path))

        message = str(excinfo.value)
        assert "base name" in message
        assert "sub/ls" not in message


class TestBackendSetAlignment:
    """ShellPolicy and the service accept the same backend set (REQ-009, AC-6)."""

    @staticmethod
    def _policy_kwargs(tmp_path: Path, backend: str) -> dict[str, Any]:
        return {
            "allowed_commands": frozenset(["ls"]),
            "cwd_allowed_dirs": (str(tmp_path),),
            "default_cwd": "",
            "timeout_sec": 30,
            "max_output_kb": 512,
            "max_memory_mb": 256,
            "kill_policy": "sigterm_then_sigkill",
            "kill_grace_sec": 2.0,
            "execution_user": "",
            "shell_path": "/usr/bin:/bin",
            "sandbox_backend": backend,
            "env_allowlist": (),
            "env_denylist": (),
        }

    def test_policy_and_service_accept_the_same_backend(self, tmp_path: Path) -> None:
        policy = ShellPolicy(**self._policy_kwargs(tmp_path, "firejail"))
        results = _results(
            policy.sandbox_backend,
            cwd_allowed_dirs=policy.cwd_allowed_dirs,
            shell_path=policy.shell_path,
        )

        assert results["server.sandbox_backend"].status is SecurityCheckStatus.OK

    def test_policy_refuses_none_before_the_service_reports_it(
        self, tmp_path: Path
    ) -> None:
        with pytest.raises(ValueError, match="sandbox_backend must be one of"):
            ShellPolicy(**self._policy_kwargs(tmp_path, "none"))

        assert (
            _results("none")["server.sandbox_backend"].status
            is SecurityCheckStatus.FAILED
        )
