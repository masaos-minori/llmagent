#!/usr/bin/env python3
"""scripts/mcp_servers/git/errors.py

Domain exceptions shared across the git-mcp modules.
"""

from __future__ import annotations


class GitServiceError(RuntimeError):
    """Raised on general git service errors."""


class GitPolicyError(GitServiceError):
    """Raised on policy rejections (not execution failures)."""


class WriteOutcomeError(GitServiceError):
    """A dispatch rejection that carries the classified write outcome for the audit record.

    `dispatch_tool()` classifies it as a dispatch error, and `git_server.py` catches
    it before the generic `GitServiceError` handler to read `outcome`. `outcome` is a
    member of the closed write-outcome vocabulary (`scripts/shared/write_outcome.py`);
    `condition` names the postcondition condition decided at the attribution point
    (`scripts/mcp_servers/git/repository_state.py`), a member of the closed code
    vocabulary (`scripts/shared/error_codes.py`). Message text is detail, not a contract.
    """

    def __init__(self, message: str, outcome: str, condition: str = "") -> None:
        super().__init__(message)
        self.outcome = outcome
        self.condition = condition
