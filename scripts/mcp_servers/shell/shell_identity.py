#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_identity.py

Execution identity resolution for shell-mcp (REQ-008): validating the configured
execution user and deriving the child environment variables that must match the
final execution identity.

These helpers have no instance state — they operate purely on their arguments.
"""

from __future__ import annotations

import os
import pwd

from shared.security.result_dto import REASON_IDENTITY_NOT_APPLIED

from mcp_servers.shell.shell_models import ShellAuthorizationError


def validate_execution_identity(
    execution_user: str,
) -> tuple[int | None, int | None, tuple[int, ...]]:
    """Return the (uid, gid, supplementary groups) the child runs under, or raise.

    An empty `execution_user` means the server identity is inherited, which is a valid state. A
    configured identity that cannot be applied is a denial, and root is prohibited (REQ-008).
    Supplementary groups are the server's groups only for an inherited identity: a switched
    identity starts with no groups, because membership cannot be derived from a user name here.

    Raises:
        ShellAuthorizationError: `REASON_IDENTITY_NOT_APPLIED`. The message names the rule, never
            the configured user name.
    """
    if not execution_user:
        return None, None, tuple(os.getgroups())
    if execution_user == "root":
        raise ShellAuthorizationError(
            "execution identity cannot be root", code=REASON_IDENTITY_NOT_APPLIED
        )
    try:
        entry = pwd.getpwnam(execution_user)
    except KeyError:
        raise ShellAuthorizationError(
            "execution identity does not resolve to a user",
            code=REASON_IDENTITY_NOT_APPLIED,
        ) from None
    if entry.pw_uid == 0:
        raise ShellAuthorizationError(
            "execution identity resolves to uid 0", code=REASON_IDENTITY_NOT_APPLIED
        )
    return entry.pw_uid, entry.pw_gid, ()


def identity_child_vars(execution_user: str) -> dict[str, str]:
    """The child variables that must match the final execution identity (REQ-008).

    An inherited identity keeps the base values, so an empty mapping is returned: the recorded
    identity and the environment are then the same identity. A switched identity takes `HOME`,
    `USER`, `LOGNAME`, and `SHELL` from the passwd entry, so the environment cannot report a
    different identity from the one `make_preexec` applies. A name that cannot be resolved is
    reported by `validate_execution_identity`, not here.

    Raises:
        ShellAuthorizationError: `REASON_IDENTITY_NOT_APPLIED` for a name the passwd database
            does not have.
    """
    if not execution_user:
        return {}
    try:
        pw = pwd.getpwnam(execution_user)
    except KeyError as exc:
        raise ShellAuthorizationError(
            "configured execution identity cannot be applied",
            code=REASON_IDENTITY_NOT_APPLIED,
        ) from exc
    return {
        "HOME": pw.pw_dir,
        "USER": pw.pw_name,
        "LOGNAME": pw.pw_name,
        "SHELL": pw.pw_shell,
    }
