#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_env.py

Environment and executable resolution for shell-mcp: the base allowlist, the
secret-shape and loader-injection key rules (REQ-006), the command environment
decision both the applied and display views read (REQ-008/REQ-009), and the
canonical-contract executable resolver (the plan's `UNK-04` owner decision).

These helpers have no instance state — they operate purely on their arguments.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Final

from shared.security.result_dto import (
    REASON_DUPLICATE_BASENAME,
    REASON_PATH_OUT_OF_BOUNDARY,
    REASON_SYMLINK_ESCAPE,
)

from mcp_servers.shell.shell_models import ShellAuthorizationError

# Environment a sandboxed command may inherit from the server process. Everything else,
# in particular the MCP Bearer tokens and GITHUB_TOKEN the Agent hands to this process, is
# withheld so model-chosen commands cannot read credentials.
_BASE_ENV_KEYS = frozenset(
    {"HOME", "USER", "LOGNAME", "SHELL", "LANG", "TMPDIR", "TMP", "TEMP"}
)
_BASE_ENV_PREFIXES = ("LC_",)
# Matched on `_`-delimited segments so TOKENIZERS_PARALLELISM is kept.
_SECRET_ENV_SEGMENTS = frozenset(
    {"TOKEN", "SECRET", "PASSWORD", "PASSWD", "CREDENTIAL", "CREDENTIALS", "APIKEY"}
)
# Loader and interpreter injection variables (REQ-006). They are removed whatever their source
# is — the base environment, the request environment, or a server-set value — because they
# decide which code the resolved executable loads, so a name-based denylist cannot be the guard.
_LOADER_ENV_KEYS: Final[frozenset[str]] = frozenset(
    {
        "LD_PRELOAD",
        "LD_LIBRARY_PATH",
        "LD_AUDIT",
        "PYTHONPATH",
        "PYTHONSTARTUP",
        "DYLD_PRELOAD",
        "DYLD_LIBRARY_PATH",
    }
)


def is_loader_env_key(key: str) -> bool:
    """Return True when an environment variable name is a loader or interpreter injection key.

    The match is by name, not by source, so the removal does not depend on whether the value
    came from the base environment, the request environment, or the server (REQ-006).
    """
    return key.upper() in _LOADER_ENV_KEYS


def resolve_executable(token: str, shell_path: str) -> str:
    """Return the validated absolute path for one argv token inside the server search path.

    The rules the canonical contract states (owner decision for the plan's `UNK-04`): the token is
    a bare base name, only the directories declared by `shell_path` are searched, the candidate
    must be a regular executable file, a symlinked candidate is refused because its target can
    leave the search path, and a basename found in more than one search directory is refused as
    ambiguous. Resolution happens once here, so the authorized binary is the spawned binary (REQ-005).

    Raises:
        ShellAuthorizationError: with the reason code of the violated rule. The message names the
            rule, never the token or the resolved file, so the denial stays reportable.
    """
    if not shell_path:
        raise ShellAuthorizationError(
            "no server search path is configured", code=REASON_PATH_OUT_OF_BOUNDARY
        )
    if "/" in token:
        raise ShellAuthorizationError(
            "executable operand must be a base name, not a path",
            code=REASON_PATH_OUT_OF_BOUNDARY,
        )
    matches = []
    for directory in (entry for entry in shell_path.split(":") if entry):
        candidate = os.path.join(directory, token)
        if os.path.islink(candidate):
            raise ShellAuthorizationError(
                "executable candidate is a symlink", code=REASON_SYMLINK_ESCAPE
            )
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            matches.append(candidate)
    if not matches:
        raise ShellAuthorizationError(
            "executable is outside the server search path",
            code=REASON_PATH_OUT_OF_BOUNDARY,
        )
    if len(matches) > 1:
        raise ShellAuthorizationError(
            "executable basename is not unique in the server search path",
            code=REASON_DUPLICATE_BASENAME,
        )
    return os.path.abspath(matches[0])


def is_secret_env_key(key: str) -> bool:
    """Return True when an environment variable name looks like a credential.

    Matches MCP_* names and names with a TOKEN, SECRET, PASSWORD, PASSWD, CREDENTIAL(S) or
    API_KEY word segment; the name is split on underscores so harmless names that merely
    contain such letters (TOKENIZERS_PARALLELISM) are kept.
    """
    segments = key.upper().split("_")
    if segments[0] == "MCP":
        return True
    if any(segment in _SECRET_ENV_SEGMENTS for segment in segments):
        return True
    return any(
        first == "API" and second == "KEY"
        for first, second in zip(segments, segments[1:], strict=False)
    )


def _compose_command_env(
    base_env: Mapping[str, str],
    path: str,
    req_env: Mapping[str, str],
    identity_vars: Mapping[str, str] = {},
) -> dict[str, str]:
    """Decide which environment variables the sandboxed command gets (REQ-006, REQ-008).

    Copies only the base keys from `base_env`, merges the already filtered caller `req_env`, then
    applies the identity variables, then the server `PATH` last, so a request cannot change which
    binary the resolver searches or which identity the child reports. Drops every secret-shaped key
    and every loader or interpreter injection key, whatever source the key came from. `LC_*` base
    keys are still copied, and `LD_*` loader keys are refused by name regardless of source, so the
    child variables are decided at this boundary rather than inherited from whatever the caller
    passed. This is the single decision; both consumers read it.
    """
    env = {
        key: value
        for key, value in base_env.items()
        if key in _BASE_ENV_KEYS or key.startswith(_BASE_ENV_PREFIXES)
    }
    env.update(req_env)
    env.update(identity_vars)
    env["PATH"] = path
    return {
        key: value
        for key, value in env.items()
        if not is_secret_env_key(key) and not is_loader_env_key(key)
    }


def build_command_env(
    base_env: Mapping[str, str],
    path: str,
    req_env: Mapping[str, str],
    identity_vars: Mapping[str, str] = {},
) -> dict[str, str]:
    """Build the environment of a sandboxed command from an explicit allowlist.

    The applied-path view of `_compose_command_env()`, with the signature the existing pins read.
    """
    return _compose_command_env(base_env, path, req_env, identity_vars)


def command_env_key_names(
    base_env: Mapping[str, str],
    path: str,
    req_env: Mapping[str, str],
    identity_vars: Mapping[str, str] = {},
) -> tuple[str, ...]:
    """Return the sorted names of the environment variables the command gets, without values.

    The display view the plan record carries (REQ-009, AC-6): the names are the ones that survive
    the same decision `build_command_env()` makes, so the reported names cannot disagree with the
    names the applied path uses. Key names are not secrets (plan UNK-03); the values, which the
    masker protects, are never returned here.
    """
    return tuple(sorted(_compose_command_env(base_env, path, req_env, identity_vars)))
