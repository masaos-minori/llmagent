"""tests/mcp_servers/shell/test_shell_error_codes.py
Contract tests for the shell code vocabulary: the shell set as a subset of the closed registry,
the set equality, one case per code the reason-code table resolves, and the condition the caller
names when a reason code names more than one condition.

The process-result codes are mapped by `shell_outcome_mapping.py`, so this file asserts only
that they are members of the shell set (plan row 19 asserts the mapping).

Requirement source: REQ-004, REQ-009, REQ-015, from
plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md.
"""

from __future__ import annotations

import pytest
from mcp_servers.shell import shell_error_codes
from mcp_servers.shell.shell_models import ShellAuthorizationError, ShellValidationError
from shared import error_codes
from shared.security.result_dto import (
    REASON_CONTRACT_ENTRY_MISSING,
    REASON_CWD_NOT_VALIDATED,
    REASON_DUPLICATE_BASENAME,
    REASON_IDENTITY_NOT_APPLIED,
    REASON_NULL_OR_CONTROL_CHARACTER,
    REASON_PATH_OUT_OF_BOUNDARY,
    REASON_SYMLINK_ESCAPE,
    REASON_TOKEN_FORM_UNSUPPORTED,
    REASON_VECTOR_INVALID,
)

pytestmark = pytest.mark.contract

# The codes the shell set has that no reason code can produce (procedure 03): membership only,
# because inventing a reason code would assert a value `SECURITY_REASON_CODES` does not have.
MEMBER_ONLY_CODES = (
    "environment_not_allowed",
    "sandbox_unavailable",
    "idempotency_key_required",
)

# One case per code, keyed by the reason code that resolves through the shared table. The pair is
# the assertion input, so a code with no mapping cannot pass by iterating the set.
REASON_CODE_CASES = (
    (REASON_CONTRACT_ENTRY_MISSING, ShellAuthorizationError, "command_not_allowed"),
    (REASON_PATH_OUT_OF_BOUNDARY, ShellAuthorizationError, "command_not_allowed"),
    (REASON_DUPLICATE_BASENAME, ShellAuthorizationError, "command_not_allowed"),
    (REASON_VECTOR_INVALID, ShellValidationError, "argument_shape_not_allowed"),
    (REASON_TOKEN_FORM_UNSUPPORTED, ShellValidationError, "argument_shape_not_allowed"),
    (
        REASON_NULL_OR_CONTROL_CHARACTER,
        ShellValidationError,
        "argument_shape_not_allowed",
    ),
    (REASON_CWD_NOT_VALIDATED, ShellAuthorizationError, "cwd_not_allowed"),
    (
        REASON_IDENTITY_NOT_APPLIED,
        ShellAuthorizationError,
        "execution_user_unavailable",
    ),
)


class TestShellCodeVocabulary:
    """The shell subset is proven against the closed registry (REQ-009, AC-5, AC-12)."""

    def test_shell_set_is_a_subset_of_the_closed_registry(self) -> None:
        for code in sorted(shell_error_codes.SHELL_DOMAIN_ERROR_CODES):
            assert code in error_codes.ERROR_CODES, code

    def test_shell_set_is_closed(self) -> None:
        assert shell_error_codes.SHELL_DOMAIN_ERROR_CODES == frozenset(
            {
                "command_not_allowed",
                "argument_shape_not_allowed",
                "cwd_not_allowed",
                "environment_not_allowed",
                "sandbox_unavailable",
                "execution_user_unavailable",
                "idempotency_key_required",
                "dedup_store_error",
                "timeout",
                "termination_unconfirmed",
                "resource_limit_exceeded",
                "spawn_failed",
                "nonzero_exit",
                "audit_persist_failed",
                # Registered by plan shellmcp003 row 1 (REQ-009, AC-9): the code the call boundary
                # reports when the Writer cannot be reached at append time.
                "audit_unavailable",
                "unexpected_error",
            }
        )

    def test_the_codes_with_no_reason_code_are_members_of_the_shell_set(self) -> None:
        for code in MEMBER_ONLY_CODES:
            assert code in shell_error_codes.SHELL_DOMAIN_ERROR_CODES, code
            assert code in error_codes.ERROR_CODES, code

    def test_the_process_result_codes_are_members_of_the_shell_set(self) -> None:
        # Asserted as members only: row 3's module maps exceptions, so the process result is
        # mapped by `shell_outcome_mapping.py` and asserted by plan row 19.
        for code in (
            "timeout",
            "termination_unconfirmed",
            "resource_limit_exceeded",
            "spawn_failed",
            "nonzero_exit",
            "audit_persist_failed",
        ):
            assert code in shell_error_codes.SHELL_DOMAIN_ERROR_CODES, code

    def test_every_case_names_a_reason_code_the_table_resolves(self) -> None:
        for reason_code, _cls, code in REASON_CODE_CASES:
            assert error_codes.REASON_CODE_TO_DOMAIN_CODE[reason_code] == code
            assert code in shell_error_codes.SHELL_DOMAIN_ERROR_CODES, code

    def test_the_cases_cover_every_entry_of_the_shared_table(self) -> None:
        assert {reason_code for reason_code, _cls, _code in REASON_CODE_CASES} == set(
            error_codes.REASON_CODE_TO_DOMAIN_CODE
        )


class TestExceptionToCodeMapping:
    """Each code is asserted individually from the code the exception carries (REQ-004, AC-5)."""

    @pytest.mark.parametrize(
        ("reason_code", "exception_class", "expected"), REASON_CODE_CASES
    )
    def test_a_reason_code_that_names_one_condition_returns_its_code(
        self, reason_code: str, exception_class: type[BaseException], expected: str
    ) -> None:
        exc = exception_class("policy check failed", reason_code)
        assert shell_error_codes.code_for_exception(exc) == expected

    def test_a_shared_reason_code_with_no_named_condition_is_unclassified(self) -> None:
        # `REASON_SYMLINK_ESCAPE` names two conditions, so it is not in the table and the
        # caller must name one; with none it stays the vocabulary's unclassified code.
        exc = ShellAuthorizationError(
            "symlink escapes the boundary", REASON_SYMLINK_ESCAPE
        )
        assert shell_error_codes.code_for_exception(exc) == "unexpected_error"

    def test_a_recorded_condition_returns_the_condition_the_caller_names(self) -> None:
        # `REASON_SYMLINK_ESCAPE` is shared by the executable resolver and the CWD check, so the
        # caller names the condition at the decision point.
        exc = ShellAuthorizationError(
            "symlink escapes the boundary", REASON_SYMLINK_ESCAPE
        )
        assert (
            shell_error_codes.code_for_exception(exc, condition="command_not_allowed")
            == "command_not_allowed"
        )
        assert (
            shell_error_codes.code_for_exception(exc, condition="cwd_not_allowed")
            == "cwd_not_allowed"
        )

    def test_a_condition_outside_the_shell_set_is_refused(self) -> None:
        exc = ShellAuthorizationError("policy check failed", REASON_SYMLINK_ESCAPE)
        with pytest.raises(ValueError, match="condition is not a shell execution code"):
            shell_error_codes.code_for_exception(exc, condition="denied")

    def test_a_condition_is_refused_when_the_error_is_not_a_policy_denial(self) -> None:
        exc = ShellValidationError(
            "argv contains a control character", REASON_SYMLINK_ESCAPE
        )
        with pytest.raises(ValueError, match="recorded only by a policy denial"):
            shell_error_codes.code_for_exception(exc, condition="command_not_allowed")

    def test_an_exception_with_no_recorded_code_is_resolved_by_the_class_check(
        self,
    ) -> None:
        assert (
            shell_error_codes.code_for_exception(ShellValidationError("invalid input"))
            == "argument_shape_not_allowed"
        )
        assert (
            shell_error_codes.code_for_exception(
                ShellAuthorizationError("policy check failed")
            )
            == "unexpected_error"
        )
