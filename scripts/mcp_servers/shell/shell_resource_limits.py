#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_resource_limits.py

Resource-limit computation and application for shell-mcp: the effective-limits
contract (REQ-003/AC-1), the single `resource.setrlimit` call site, and the
preexec_fn builder that applies identity and limits to the child (REQ-005/REQ-008).

These helpers have no instance state — they operate purely on their arguments.
"""

from __future__ import annotations

import os
import resource
from collections.abc import Callable, Sequence

from mcp_servers.shell.shell_models import EffectiveLimits

# RLIMIT_CPU: CPU time ceiling in seconds, computed as timeout_sec * multiplier,
# floored at a minimum so short timeouts still get a workable CPU budget.
_CPU_LIMIT_SAFETY_MULTIPLIER = 2
_MIN_CPU_LIMIT_SEC = 60
_BYTES_PER_MB = 1024 * 1024
# RLIMIT_NOFILE: max open file descriptors.
_MAX_OPEN_FILE_DESCRIPTORS = 256
# RLIMIT_NPROC: max subprocess/thread count (prevents fork bombs).
_MAX_SUBPROCESS_COUNT = 64
# RLIMIT_FSIZE: max size of any file written by the child, in megabytes.
_MAX_WRITTEN_FILE_MB = 256


def _resource_limits_error() -> str | None:
    """Return the name of a non-positive resource-limit constant, or None when all are positive.

    The constants are read at call time so the check reflects exactly the limits
    set_resource_limits() is about to apply.
    """
    limits = {
        "_CPU_LIMIT_SAFETY_MULTIPLIER": _CPU_LIMIT_SAFETY_MULTIPLIER,
        "_MIN_CPU_LIMIT_SEC": _MIN_CPU_LIMIT_SEC,
        "_MAX_OPEN_FILE_DESCRIPTORS": _MAX_OPEN_FILE_DESCRIPTORS,
        "_MAX_SUBPROCESS_COUNT": _MAX_SUBPROCESS_COUNT,
        "_MAX_WRITTEN_FILE_MB": _MAX_WRITTEN_FILE_MB,
    }
    for name, value in limits.items():
        if value <= 0:
            return name
    return None


def compute_effective_limits(
    max_memory_mb: int, timeout_sec: int, max_output_kb: int = 0
) -> EffectiveLimits:
    """Return the effective resource values, without applying them (REQ-003, AC-1).

    The same numbers `set_resource_limits()` applies, decided in one place so the preview can
    report them without calling `setrlimit` (REQ-005). `timeout_sec` and `max_output_kb` are the
    values the caller has already clamped; this function does not clamp them, because the clamp
    rule is the plan builder's (plan row 1). Enforceability is not claimed here: the parent
    observes only the exit result (plan UNK-01).
    """
    return EffectiveLimits(
        timeout_sec=timeout_sec,
        max_output_kb=max_output_kb,
        cpu_sec=max(timeout_sec * _CPU_LIMIT_SAFETY_MULTIPLIER, _MIN_CPU_LIMIT_SEC),
        memory_bytes=max_memory_mb * _BYTES_PER_MB,
        nofile=_MAX_OPEN_FILE_DESCRIPTORS,
        nproc=_MAX_SUBPROCESS_COUNT,
        fsize_bytes=_MAX_WRITTEN_FILE_MB * _BYTES_PER_MB,
    )


def set_resource_limits(max_memory_mb: int, timeout_sec: int) -> None:
    """Set resource limits in the child process via preexec_fn.

    The values are the ones `compute_effective_limits()` decides, so the computation has one
    implementation and this remains the only `resource.setrlimit` call site; the preview path
    never reaches it (REQ-005, AC-3). The signature is unchanged because the pins read it.

    Limits set: RLIMIT_CPU, RLIMIT_AS, RLIMIT_NOFILE, RLIMIT_NPROC, RLIMIT_FSIZE.
    """
    limits = compute_effective_limits(max_memory_mb, timeout_sec)
    resource.setrlimit(resource.RLIMIT_CPU, (limits.cpu_sec, limits.cpu_sec))
    resource.setrlimit(resource.RLIMIT_AS, (limits.memory_bytes, limits.memory_bytes))
    resource.setrlimit(resource.RLIMIT_NOFILE, (limits.nofile, limits.nofile))
    resource.setrlimit(resource.RLIMIT_NPROC, (limits.nproc, limits.nproc))
    resource.setrlimit(resource.RLIMIT_FSIZE, (limits.fsize_bytes, limits.fsize_bytes))


def make_preexec(
    max_memory_mb: int,
    timeout_sec: int,
    uid: int | None,
    gid: int | None,
    groups: Sequence[int] = (),
) -> Callable[[], None]:
    """Build preexec_fn for the child process.

    Identity is applied in the declared order: supplementary groups first, then GID, then UID
    (REQ-008). The order matters because group and user switching require privileges that are
    lost after `setuid`, so an application that ran after it could not be applied at all. An
    empty group sequence means no groups are applied, which is the state a switched identity
    starts from. Always applies resource limits. No logging here — called in forked child.
    """

    def _preexec() -> None:
        """Apply groups, then group id, then user id, then resource limits."""
        if groups:
            os.setgroups(tuple(groups))
        if gid is not None:
            os.setgid(gid)
        if uid is not None:
            os.setuid(uid)
        set_resource_limits(max_memory_mb, timeout_sec)

    return _preexec
