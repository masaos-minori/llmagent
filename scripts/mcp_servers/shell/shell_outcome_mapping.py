#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_outcome_mapping.py — Process-result mapping table.

The one table that turns a process record into the write outcome, the stable code, and the
audit outcome (REQ-006, REQ-008, REQ-011). Every consumer reads this function, so no layer
decides the terminal state on its own.

Policy only: no I/O, no logging, and no transport status mapping. The display text is formatted
by the caller, which keeps text and stable codes separate (REQ-004). The audit-outcome rule is
not defined here; it is read from `scripts/shared/error_codes.py`, the single rule both audit
writers call.

Dependency direction: shell_outcome_mapping -> shell_models, shell_error_codes, shared
Import from here:  from mcp_servers.shell.shell_outcome_mapping import map_process_result
"""

from __future__ import annotations

import dataclasses

from shared.error_codes import derive_audit_outcome
from shared.write_outcome import (
    APPLIED,
    APPLIED_AUDIT_FAILED,
    CONFIRMED_NOT_APPLIED,
    PARTIALLY_APPLIED,
    WriteOutcome,
)
from shared.write_outcome import (
    TERMINATION_UNCONFIRMED as TERMINATION_UNCONFIRMED_OUTCOME,
)

from .shell_error_codes import (
    AUDIT_PERSIST_FAILED,
    AUDIT_UNAVAILABLE,
    NONZERO_EXIT,
    RESOURCE_LIMIT_EXCEEDED,
    SPAWN_FAILED,
    TERMINATION_UNCONFIRMED,
    TIMEOUT,
    UNEXPECTED_ERROR,
)
from .shell_models import ShellProcessResult, ShellTerminationKind

# The code a completed call reports: no failure occurred, so the audit record keeps the empty
# value the contract defines for it.
NO_FAILURE_CODE: str = ""

# The outcome and the code share the name `termination_unconfirmed`, so the code is read from the
# vocabulary module and the outcome from the outcome vocabulary; the alias keeps both owners visible
# at the table.
# One row per terminal result the runner records, with the conservative rule (REQ-006): a command
# that spawned is never `confirmed_not_applied`, because evidence of a partial run means the write
# may have landed. Only an unspawned command can be proven not to have applied. `signal_exit` is
# the code for an unattributable resource-limit death (UNK-01, owner 2026-12-08); the attributable
# case is the `resource_limit_kill` kind, which the runner records only for the CPU-time and
# file-size signals.
TERMINATION_RESULT: dict[ShellTerminationKind, tuple[WriteOutcome, str]] = {
    "confirmed_exit": (APPLIED, NO_FAILURE_CODE),
    "nonzero_exit": (PARTIALLY_APPLIED, NONZERO_EXIT),
    "signal_exit": (PARTIALLY_APPLIED, UNEXPECTED_ERROR),
    "timeout": (PARTIALLY_APPLIED, TIMEOUT),
    "resource_limit_kill": (PARTIALLY_APPLIED, RESOURCE_LIMIT_EXCEEDED),
    "spawn_failed": (CONFIRMED_NOT_APPLIED, SPAWN_FAILED),
    "unconfirmed_exit": (TERMINATION_UNCONFIRMED_OUTCOME, TERMINATION_UNCONFIRMED),
}

# The outcome a code the caller recorded carries, for the codes the evidence table cannot decide:
# a write that ran and then failed to persist its audit record is still a write that ran, whether the
# Writer was unreachable at append time (`audit_unavailable`, plan shellmcp003 row 15) or refused the
# persist (`audit_persist_failed`).
CODE_OUTCOME: dict[str, WriteOutcome] = {
    AUDIT_PERSIST_FAILED: APPLIED_AUDIT_FAILED,
    AUDIT_UNAVAILABLE: APPLIED_AUDIT_FAILED,
}

# The outcomes that are evidence the write landed, which is what `side_effect_applied` reports
# (REQ-008). An unconfirmed termination is not evidence, so it is not in the set.
APPLIED_EVIDENCE_OUTCOMES: frozenset[WriteOutcome] = frozenset(
    {APPLIED, PARTIALLY_APPLIED, APPLIED_AUDIT_FAILED}
)

# The kinds that are a failure rather than a completed run. They are what the mapping passes as
# `failed` to the shared rule, because a code that names no stage, such as `unexpected_error`,
# falls through to that argument (REQ-011). A completed zero exit is the only kind that is not a
# failure.
FAILED_TERMINATION_KINDS: frozenset[ShellTerminationKind] = frozenset(
    {
        "nonzero_exit",
        "signal_exit",
        "timeout",
        "resource_limit_kill",
        "spawn_failed",
        "unconfirmed_exit",
    }
)


@dataclasses.dataclass(frozen=True)
class MappedProcessResult:
    """The terminal state the table decides for one process record (REQ-006, REQ-008).

    `code` is the name the caller passes to the response, the ledger, and the audit record; it is
    never display text. `audit_outcome` is the value the shared rule derives from that code, and
    `side_effect_applied` is the execution-evidence flag dispatch reads.
    """

    write_outcome: WriteOutcome
    code: str
    audit_outcome: str
    side_effect_applied: bool


def map_process_result(result: ShellProcessResult) -> MappedProcessResult:
    """Return the write outcome, the code, and the audit outcome for one process record.

    A code the caller already decided at a decision point, such as `audit_persist_failed`, is read
    first: the evidence table cannot decide a failure that happened after the process ended. The
    table decides every result that has no caller-recorded code.

    The audit outcome comes from the shared rule, so a pre-spawn refusal reads `rejected`, a
    post-spawn failure `error`, and a completed call `ok`. A failure kind is passed as `failed`,
    because a code that names no stage, such as `unexpected_error`, falls through to that argument
    (REQ-011). Nothing here reads a message, so no exception text can enter the outcome (AC-5).
    `side_effect_applied` is spawn evidence: a handler that returns a value without having spawned
    reports false (REQ-008).
    """
    outcome_by_kind, table_code = TERMINATION_RESULT[result.termination_kind]
    code = result.code or table_code
    write_outcome = CODE_OUTCOME.get(code, outcome_by_kind)
    applied_evidence = result.spawned and write_outcome in APPLIED_EVIDENCE_OUTCOMES
    audit_outcome = derive_audit_outcome(
        code, failed=result.termination_kind in FAILED_TERMINATION_KINDS
    )
    return MappedProcessResult(
        write_outcome=write_outcome,
        code=code,
        audit_outcome=audit_outcome,
        side_effect_applied=applied_evidence,
    )
