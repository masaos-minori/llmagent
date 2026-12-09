"""tests/shared/test_write_outcome.py

Unit tests for shared/write_outcome.py: the write-outcome vocabulary, the no-auto-retry
set, and the write-audit field contract.
"""

from __future__ import annotations

from typing import get_args

import pytest
from shared.write_outcome import (
    APPLIED,
    APPLIED_AUDIT_FAILED,
    CONFIRMED_NOT_APPLIED,
    NO_AUTO_RETRY_OUTCOMES,
    OUTCOME_UNKNOWN,
    PARTIALLY_APPLIED,
    TERMINATION_UNCONFIRMED,
    WriteOutcome,
    build_write_audit_fields,
)


def test_constants_match_the_vocabulary() -> None:
    assert OUTCOME_UNKNOWN == "outcome_unknown"
    assert APPLIED_AUDIT_FAILED == "applied_audit_failed"
    assert CONFIRMED_NOT_APPLIED == "confirmed_not_applied"
    assert APPLIED == "applied"
    assert PARTIALLY_APPLIED == "partially_applied"
    assert TERMINATION_UNCONFIRMED == "termination_unconfirmed"


def test_confirmed_not_applied_is_a_vocabulary_member_and_is_retryable() -> None:
    assert CONFIRMED_NOT_APPLIED in get_args(WriteOutcome)
    assert CONFIRMED_NOT_APPLIED not in NO_AUTO_RETRY_OUTCOMES


def test_no_auto_retry_set_contains_the_four_uncertain_outcomes() -> None:
    assert NO_AUTO_RETRY_OUTCOMES == frozenset(
        {
            OUTCOME_UNKNOWN,
            APPLIED_AUDIT_FAILED,
            PARTIALLY_APPLIED,
            TERMINATION_UNCONFIRMED,
        }
    )
    assert isinstance(NO_AUTO_RETRY_OUTCOMES, frozenset)


def test_new_uncertain_members_are_no_auto_retry_members() -> None:
    # A partially applied command cannot be replayed safely and an unconfirmed termination
    # is not evidence the process stopped, so both must be members of the set (REQ-007).
    for outcome in (PARTIALLY_APPLIED, TERMINATION_UNCONFIRMED):
        assert outcome in get_args(WriteOutcome), outcome
        assert outcome in NO_AUTO_RETRY_OUTCOMES, outcome
    assert APPLIED in get_args(WriteOutcome)
    assert APPLIED not in NO_AUTO_RETRY_OUTCOMES


def test_field_order_is_op_phase_session_request_call() -> None:
    fields = build_write_audit_fields("create_issue", "intent", "s1", "r1", "c1")
    assert list(fields) == ["op", "phase", "session", "request", "call"]
    assert fields == {
        "op": "create_issue",
        "phase": "intent",
        "session": "s1",
        "request": "r1",
        "call": "c1",
    }


def test_both_phases_are_accepted() -> None:
    assert (
        build_write_audit_fields("merge", "completion", "s", "r", "c")["phase"]
        == "completion"
    )
    assert (
        build_write_audit_fields("merge", "intent", "s", "r", "c")["phase"] == "intent"
    )


def test_empty_identifiers_render_as_dash() -> None:
    fields = build_write_audit_fields("push_files", "completion", "", "", "")
    assert fields["session"] == "-"
    assert fields["request"] == "-"
    assert fields["call"] == "-"
    assert fields["op"] == "push_files"
    assert fields["phase"] == "completion"


def test_unknown_phase_raises() -> None:
    with pytest.raises(ValueError):
        build_write_audit_fields("create_issue", "post", "s", "r", "c")
