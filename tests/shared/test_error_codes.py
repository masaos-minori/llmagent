"""tests/shared/test_error_codes.py
Contract tests for the shared code vocabulary: the closed set, the code stage sets as
subsets, the exception `code` field name, the reason-code table the boundary reads, the derived
reference in the audit registry, and the audit-outcome rule for each stage.

Requirement source: REQ-009, REQ-010, REQ-011, REQ-015, from
plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md; REQ-005, from
plans/done/20261211-072357_gitreview006_git-policy-config-contract.md.
"""

from __future__ import annotations

import pytest
from audit_store import events as audit_events
from mcp_servers.git import errors as git_errors
from mcp_servers.shell import shell_models
from shared import error_codes
from shared.security.result_dto import REASON_SYMLINK_ESCAPE

pytestmark = pytest.mark.contract

# The eleven codes plan shellmcp002 adds to the closed set (REQ-009). The codes the shell
# reuses are already members and are not restated here.
SHELL_CODES = (
    "command_not_allowed",
    "argument_shape_not_allowed",
    "cwd_not_allowed",
    "environment_not_allowed",
    "sandbox_unavailable",
    "execution_user_unavailable",
    "termination_unconfirmed",
    "resource_limit_exceeded",
    "spawn_failed",
    "nonzero_exit",
    "audit_persist_failed",
)
# The ten codes plan gitreview006 row 1 adds to the closed set (REQ-005). The codes the Git
# plans reuse are already members and are not restated here.
GIT_CODES = (
    "path_not_allowed",
    "remote_not_allowed",
    "refspec_not_allowed",
    "protected_branch_denied",
    "dirty_worktree_denied",
    "detached_head_denied",
    "read_only_denied",
    "postcondition_unverifiable",
    "postcondition_mismatch",
    "non_fast_forward",
)
PRE_SPAWN_EXTRA = {"denied", "idempotency_key_required"}
POST_SPAWN_EXTRA = {"timeout"}


def test_registry_derives_the_closed_set_instead_of_restating_it() -> None:
    # The comparable pattern is tests/audit_store/test_events.py:56 for WriteOutcome.
    assert audit_events.ERROR_CODES is error_codes.ERROR_CODES
    assert audit_events.ERROR_CODES


def test_every_shell_code_is_a_closed_set_member() -> None:
    for code in SHELL_CODES:
        assert code in error_codes.ERROR_CODES, code


def test_every_git_code_is_a_closed_set_member() -> None:
    for code in GIT_CODES:
        assert code in error_codes.ERROR_CODES, code


def test_every_git_code_is_a_member_of_the_git_subset() -> None:
    # The subset is declared by the gitreview006 row 2 in scripts/mcp_servers/git/errors.py;
    # the membership test fails if a code is dropped from either the registry or the subset.
    for code in GIT_CODES:
        assert code in git_errors.GIT_DOMAIN_ERROR_CODES, code


def test_stage_sets_are_subsets_of_the_closed_set() -> None:
    pre_spawn = error_codes.PRE_SPAWN_REFUSAL_CODES
    post_spawn = error_codes.POST_SPAWN_FAILURE_CODES
    assert pre_spawn <= error_codes.ERROR_CODES
    assert post_spawn <= error_codes.ERROR_CODES
    assert not (pre_spawn & post_spawn)


def test_every_stage_set_member_is_named() -> None:
    for code in sorted(error_codes.PRE_SPAWN_REFUSAL_CODES):
        assert code in SHELL_CODES or code in PRE_SPAWN_EXTRA, code
    for code in sorted(error_codes.POST_SPAWN_FAILURE_CODES):
        assert code in SHELL_CODES or code in POST_SPAWN_EXTRA, code


def test_exception_code_field_name_is_carried_by_the_domain_exceptions() -> None:
    assert error_codes.EXCEPTION_CODE_FIELD == "code"
    cases = (
        (shell_models.ShellAuthorizationError("denied", "denied"), "denied"),
        (
            shell_models.ShellValidationError(
                "invalid input", "argv_shape_not_allowed"
            ),
            "argv_shape_not_allowed",
        ),
    )
    for exception, reason_code in cases:
        # The reason code is a posture vocabulary value, not an execution code, so the
        # field is read as the carrier name only.
        assert getattr(exception, error_codes.EXCEPTION_CODE_FIELD) == reason_code


def test_pre_spawn_refusal_codes_return_rejected() -> None:
    for code in sorted(error_codes.PRE_SPAWN_REFUSAL_CODES):
        outcome = error_codes.derive_audit_outcome(code, failed=True)
        assert outcome == error_codes.AUDIT_OUTCOME_REJECTED, code


def test_post_spawn_failure_codes_return_error() -> None:
    for code in sorted(error_codes.POST_SPAWN_FAILURE_CODES):
        outcome = error_codes.derive_audit_outcome(code)
        assert outcome == error_codes.AUDIT_OUTCOME_ERROR, code


def test_a_completed_call_returns_ok_and_a_codeless_failure_stays_error() -> None:
    # No code can be derived for an unclassified failure, so the caller's flag is read
    # only when the code is empty.
    assert error_codes.derive_audit_outcome("") == error_codes.AUDIT_OUTCOME_OK
    assert (
        error_codes.derive_audit_outcome("", failed=True)
        == error_codes.AUDIT_OUTCOME_ERROR
    )
    assert error_codes.derive_audit_outcome("tool") == error_codes.AUDIT_OUTCOME_OK


def test_the_rule_returns_only_audit_outcome_members() -> None:
    codes = sorted(
        error_codes.PRE_SPAWN_REFUSAL_CODES | error_codes.POST_SPAWN_FAILURE_CODES
    )
    for code in codes + [""]:
        assert error_codes.derive_audit_outcome(code) in audit_events.OUTCOMES, code


def test_a_code_outside_the_closed_set_is_refused_by_the_contract() -> None:
    event = audit_events.AuditEvent(
        event_type="mcp_tool_exec",
        outcome=error_codes.derive_audit_outcome("nonzero_exit", failed=True),
        error_code="raw exception text",
    )
    with pytest.raises(ValueError, match="error_code outside closed vocabulary"):
        audit_events.validate_event(event)


def test_the_table_resolves_only_reason_codes_that_name_one_condition() -> None:
    for reason_code, code in sorted(error_codes.REASON_CODE_TO_DOMAIN_CODE.items()):
        assert code in error_codes.ERROR_CODES, reason_code


def test_a_reason_code_the_table_does_not_name_returns_the_unclassified_code() -> None:
    # `REASON_SYMLINK_ESCAPE` names two conditions, so the caller names the condition in the
    # shell mapping; the table answers with the vocabulary's unclassified code.
    assert (
        error_codes.code_for_reason_code(REASON_SYMLINK_ESCAPE)
        == error_codes.UNEXPECTED_ERROR
    )
