#!/usr/bin/env python3
"""scripts/mcp_servers/git/errors.py

Domain exceptions shared across the git-mcp modules.

The Git subset names the codes a Git policy rejection can carry, and is a subset of the
closed set in `scripts/shared/error_codes.py`; the membership is pinned by
`tests/shared/test_error_codes.py` (`skills/DESIGN.md` Import layer contract keeps this
module policy-only: no I/O, no state).
"""

from __future__ import annotations

import dataclasses
import subprocess  # nosec B404 — base class only; this module runs no subprocess
from typing import Literal

# Git subset of the closed vocabulary, following the shape of
# scripts/mcp_servers/mdq/mdq_error_codes.py:34. The codes plan gitreview006 row 1 registers
# plus the already-registered codes the Git plans read (plan gitreview006 REQ-005).
GIT_DOMAIN_ERROR_CODES: frozenset[str] = frozenset(
    {
        "validation_error",
        "denied",
        "tool_disabled",
        "timeout",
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
    }
)


@dataclasses.dataclass(frozen=True)
class Rejection:
    """One guard rejection as data: the registered code plus the redacted detail.

    The guard functions keep their `(ok, reason)` shape and the reason is this pair, so the
    caller reads the code instead of parsing text (REQ-005). `git_ref_validation.require_ok()`
    turns a rejected pair into the `GitPolicyError` the dispatch boundary reads.
    """

    code: str
    detail: str


# The pair a passed guard reports: no code, no detail. Guards return it instead of an empty string.
OK_REJECTION = Rejection(code="", detail="")


class GitServiceError(RuntimeError):
    """Raised on general git service errors."""


class GitPolicyError(GitServiceError):
    """Raised on policy rejections (not execution failures).

    The `code` field is the contract the response, the audit record, and the tests read
    (REQ-005); `detail` is the redacted human-readable text kept for logs, so message text
    stops being a contract.

    `ledger_code` is what the failed dedup row records: a policy rejection refused the
    request as given, and the git codes are not keys of the shared reason-code table.
    """

    ledger_code = "validation_error"

    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {detail}")


class WriteOutcomeError(GitServiceError):
    """A dispatch rejection that carries the classified write outcome for the audit record.

    `dispatch_tool()` classifies it as a dispatch error, and `git_server.py` catches
    it before the generic `GitServiceError` handler to read `outcome`. `outcome` is a
    member of the closed write-outcome vocabulary (`scripts/shared/write_outcome.py`);
    `condition` names the postcondition condition decided at the attribution point
    (`scripts/mcp_servers/git/write_reconciliation.py`), a member of the closed code
    vocabulary (`scripts/shared/error_codes.py`). Message text is detail, not a contract.

    A stage rejection is the `Rejection` shape, so `condition` falls back to the rejection's
    code when the caller has no separate attribution, and the rendered message is the same
    `<code>: <detail>` form `GitPolicyError` reports.

    `termination_result` is the step of the bounded termination sequence the formatter recorded,
    carried here as data so the call boundary reads the recorded value instead of re-deriving it
    (REQ-004). It is None on every path that never reached the deadline.
    """

    def __init__(
        self,
        message: str | Rejection,
        outcome: str,
        condition: str = "",
        termination_result: TerminationResult | None = None,
    ) -> None:
        if isinstance(message, Rejection):
            super().__init__(f"{message.code}: {message.detail}")
            self.condition = condition or message.code
        else:
            super().__init__(message)
            self.condition = condition
        self.outcome = outcome
        self.termination_result = termination_result


# The step of the bounded termination sequence that confirmed the stop (REQ-003). These are
# recorded data, not message text, so the pipeline carries them as values. The unconfirmed
# value maps to the `termination_unconfirmed` member of the shared write-outcome vocabulary.
TerminationResult = Literal["exited_after_term", "exited_after_kill", "unconfirmed"]

EXITED_AFTER_TERM: TerminationResult = "exited_after_term"
EXITED_AFTER_KILL: TerminationResult = "exited_after_kill"
STOP_UNCONFIRMED: TerminationResult = "unconfirmed"


class GitWriteTimeout(subprocess.TimeoutExpired):
    """The deadline the write reached, with the step that confirmed the stop (REQ-004).

    `termination_result` is recorded data, so the pipeline reads the value rather than
    inferring it from the message. The class subclasses `subprocess.TimeoutExpired` so
    callers that catch the deadline keep working while the formatter still propagates the
    deadline rather than deciding an outcome itself.
    """

    def __init__(
        self, cmd: str, timeout: float, termination_result: TerminationResult
    ) -> None:
        super().__init__(cmd, timeout)
        self.termination_result = termination_result
