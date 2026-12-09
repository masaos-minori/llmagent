#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_audit_details.py — Shell audit redaction for detail values.

Policy only: no I/O, no configuration reads, no record shape, no logging. Each function returns
the value that enters `details_json` for one allow-listed detail key, so raw command text, raw
argument values, and an absolute working directory never reach `build_event()` (REQ-003, REQ-004,
REQ-005). The record shape, the outcome, and the error code are decided by the call boundary, and
the executable allow-list arrives as an argument because membership needs the configuration this
module must not read.

A value that is already the identifier form (the 16 hexadecimal characters the shared helper
produces) is returned unchanged, so the module never hashes a hash. A root-relative path is
returned unchanged by `path_identifier()` when it is inside an authorized root.

Dependency direction: shell_audit_details -> mcp_servers.audit (same layer)
Import from here:  from mcp_servers.shell.shell_audit_details import command_identity, cwd_identifier, hash_arguments, hash_command
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Container, Sequence

from mcp_servers.audit import hash_query_value, path_identifier

_IDENTIFIER_RE = re.compile(r"[0-9a-f]{16}")


def _is_identifier(value: str) -> bool:
    """Whether a value is already the persisted identifier form, so it needs no hashing."""
    return bool(_IDENTIFIER_RE.fullmatch(value))


def hash_command(command: str) -> str:
    """Return the `cmd` detail value: the command as a hash, never as raw text (REQ-003, AC-1)."""
    if _is_identifier(command):
        return command
    return hash_query_value(command)


def hash_arguments(argv: Sequence[str]) -> str:
    """Return the `argv` detail value: the hash of the canonical JSON text of the argument list.

    `carry_value()` hashes only path-shaped or URL-shaped strings, so an argument list would reach
    `details_json` as JSON text; the caller hashes the list here instead (REQ-003, AC-2).
    """
    return hash_query_value(json.dumps(list(argv), ensure_ascii=False, sort_keys=True))


def cwd_identifier(cwd: str, roots: Sequence[str]) -> str:
    """Return the `cwd` detail value: a root-relative identifier inside a root, else a hash.

    An empty working directory is not an identifier, so it carries the hash `path_identifier()`
    produces for it; the module never returns an empty string (REQ-003, AC-1).
    """
    if _is_identifier(cwd):
        return cwd
    return path_identifier(cwd, roots)


def command_identity(argv: Sequence[str], allowlist: Container[str]) -> str:
    """Return the identity the record names the executable by: the base name when it is allow-listed.

    The base name is the same comparison the authorization path uses, and a name outside the
    allow-list is hashed, so the value is never raw command text (REQ-004, AC-3). Membership is
    decided by the caller because it needs the configuration this module does not read. An empty
    argument list has no identity and returns the empty value.
    """
    if not argv:
        return ""
    base = os.path.basename(argv[0])
    return base if base in allowlist else hash_query_value(base)
