"""scripts/shared/write_outcome.py — Write-outcome vocabulary and no-auto-retry set.

The vocabulary names the outcomes that a write can end in: an ambiguous transport
failure leaves the caller unable to tell whether the write was applied, a completion
audit that cannot be written after an applied write leaves the audit record missing
although the write landed, and a postcondition can confirm that the write did not land
at all. The uncertain outcomes are never retried automatically; a confirmed non-application is
safe to retry, so the no-retry rule is stated once here and read by every server that
performs writes.
"""

from __future__ import annotations

from typing import Literal

WriteOutcome = Literal[
    "outcome_unknown",
    "applied_audit_failed",
    "confirmed_not_applied",
    "applied",
    "partially_applied",
    "termination_unconfirmed",
]

OUTCOME_UNKNOWN: WriteOutcome = "outcome_unknown"
APPLIED_AUDIT_FAILED: WriteOutcome = "applied_audit_failed"
CONFIRMED_NOT_APPLIED: WriteOutcome = "confirmed_not_applied"
APPLIED: WriteOutcome = "applied"
PARTIALLY_APPLIED: WriteOutcome = "partially_applied"
TERMINATION_UNCONFIRMED: WriteOutcome = "termination_unconfirmed"

# The members in this set are never retried automatically. An unknown outcome may
# already have been applied remotely, and an applied write with a missing audit record
# must be resolved by a human rather than replayed. A partially applied command cannot
# be replayed safely, because part of it already ran, and an unconfirmed termination is
# not evidence that the process stopped, so both stay in the set. CONFIRMED_NOT_APPLIED is
# not in the set because a write proven not to have landed is safe to replay, and neither
# is APPLIED, the normal terminal state of a write that completed.
NO_AUTO_RETRY_OUTCOMES: frozenset[str] = frozenset(
    {OUTCOME_UNKNOWN, APPLIED_AUDIT_FAILED, PARTIALLY_APPLIED, TERMINATION_UNCONFIRMED}
)
