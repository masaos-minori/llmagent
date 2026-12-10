#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_sandbox_contract.py — Declared Firejail isolation contract.

Code-owned constants plus one pure function for shell-mcp (shellmcp005): the isolation
elements the sandbox must enforce, the arguments that implement them for the authorized
working directory, the host paths that must not be visible inside the sandbox, the option
and compile-time-support set startup validates, and the version policy. It reads no
configuration, no `setrlimit` value, and no host binary: the service passes the values in,
as shellmcp004 established for the execution plan.

Dependency direction: mcp_servers.shell.shell_sandbox_contract → (pure leaf, no import from
agent or another mcp_servers module, per the import-layer contract)
Import from here:  from mcp_servers.shell.shell_sandbox_contract import build_child_args
"""

from __future__ import annotations

from collections.abc import Sequence

# The elements the contract requires the sandbox to enforce (REQ-001). One name per element,
# so each one has a real integration case behind it (REQ-004) instead of a prose claim.
REQUIRED_ISOLATION_ELEMENTS: frozenset[str] = frozenset(
    {
        "read_only_root",
        "authorized_cwd_writable",
        "external_network",
        "loopback",
        "dns",
        "unix_socket",
        "inherited_file_descriptors",
        "execution_identity",
    }
)

# The arguments that implement the elements, in the order the runner applies them. The set
# keeps what the current prefix establishes and adds nothing that could remove the authorized
# working directory. The confirmed host-path isolation mechanism (NC-018) is carried in its
# own isolation group, not here: the contract declares the argument form, and the service
# passes the path values in.
CONTRACT_ARGS: tuple[str, ...] = ("--private", "--net=none", "--noroot")

# The argument group that carries the authorized-working-directory rule. It stays empty as
# decided: the isolation group is a separate group, so nothing here hides or makes read-only
# the authorized working directory (REQ-001).
CWD_ARGS: tuple[str, ...] = ()

# The separator between the contract arguments and the command the child runs.
ARG_SEPARATOR = "--"

# The code-owned argument form of the confirmed host-path isolation mechanism (NC-018): one
# `--blacklist=<path>` entry per configuration-passed path. The confirmed enforcement level is
# that the real file is replaced inside the sandbox by a `nobody`-owned zero-byte placeholder
# whose content cannot be read or written through. Path values are configuration-passed and
# never declared here (AC-10). Landlock runtime support is confirmed absent on the production
# kernel (NC-020), so no mechanism may depend on it.
ISOLATION_ARG_PREFIX = "--blacklist="

# The binary the contract runs the argument set through, so the executed vector has no second
# literal path: plan row 4's evidence prefix starts with the binary name.
SANDBOX_BINARY = "firejail"

# The host paths that must not be visible inside the sandbox, as the names this contract owns.
# No deployed absolute path is recorded here (AC-10): the values are configuration-owned by the
# frozen shellmcp001 Plan and the service passes them in.
ISOLATED_HOST_PATHS: frozenset[str] = frozenset(
    {
        "audit_writer_store",
        "server_config",
        "index_directory",
    }
)

# The options startup validates against the installed backend (REQ-002). The comparison is the
# startup path, not this module; this row only states what must be present.
REQUIRED_OPTIONS: frozenset[str] = frozenset(
    {
        "--private",
        "--net=none",
        "--noroot",
    }
)

# The compile-time support the contract requires. Landlock runtime support is confirmed absent
# on the production kernel (NC-020), so this set states what must be compiled in, not what a
# host that cannot run it is asserted to enforce.
COMPILE_TIME_SUPPORT: frozenset[str] = frozenset({"landlock"})

# The version policy (`UNK-01`, confirmed outcome NC-016): the maintainer confirmed no version
# policy applies, so the declared value stays `None` for that confirmed reason and the startup
# version check stays not-applicable. A probe-host version must not be copied into the design.
MIN_SUPPORTED_VERSION: str | None = None


def build_child_args(
    cwd: str,
    argv: Sequence[str],
    isolation_paths: Sequence[str] = (),
) -> list[str]:
    """The argument list the runner executes for one command, taken from this contract.

    This is the only source of the sandbox prefix (plan row 6), so the executed arguments can
    be compared with the contract instead of with a hardcoded string.

    Args:
        cwd: the authorized working directory. An empty value means no working directory is
            in scope: the working-directory argument group stays empty and the contract
            arguments still apply, which is the executed vector when no isolation paths are
            passed. No argument here removes the working directory's visibility or
            writability (REQ-001).
        argv: the command and its arguments, as the caller resolved them.
        isolation_paths: the configuration-passed host paths to isolate, one
            `ISOLATION_ARG_PREFIX` entry per path. The default empty value carries no
            isolation entry; no path value is declared by this contract (AC-10).

    Returns:
        The binary, the working-directory argument group, the contract arguments, the
        isolation group, the separator, and the command, in that order. No isolation entry is
        dropped, and with the empty default the vector is the same one the contract returned
        before the isolation group existed.
    """
    return (
        [SANDBOX_BINARY]
        + list(CWD_ARGS)
        + list(CONTRACT_ARGS)
        + [ISOLATION_ARG_PREFIX + path for path in isolation_paths]
        + [ARG_SEPARATOR]
        + list(argv)
    )
