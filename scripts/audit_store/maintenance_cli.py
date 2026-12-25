"""scripts/audit_store/maintenance_cli.py — Operator commands for the maintenance socket.

Run as `python -m audit_store.maintenance_cli <command> [options]`, where the command is one
of the maintenance kinds: `purge`, `verify`, `hold`, `release`, `query`, `export`, `backup`.
Each command sends exactly its kind with typed named arguments, so no argument is a statement
string (REQ-008, AC-8). The argument names, the required arguments and the scope grammar come
from `audit_store.maintenance_protocol`, the same rule the Writer applies, so this module has no
argument rules of its own and cannot drift from the kind set.

`restore` is the exception (REQ-007, AC-5): it is not a maintenance kind, because a request on
the socket requires the Writer to be running while restore runs only with the Writer stopped. It
is the one command this module names, the one that refuses before connecting, and the one that
opens the store directly, since no socket stands between the operator and the store.

The Writer checks the peer against the maintenance allow-list before it reads any argument
(AC-2), so a command from a peer outside the list answers `unauthorized`.

Exit codes: 0 for an ok reply; 1 for a refusal, which is an error reply, a command the protocol
would not accept, or a restore refusal; 2 when the socket cannot be reached, or when the outcome
of a sent command is unknown (no reply, a reply outside the protocol, or `append_unknown`).
"""

from __future__ import annotations

import argparse
import os
import socket
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from shared.config_loader import ConfigLoader

from audit_store import ipc_protocol as proto
from audit_store import maintenance_export, maintenance_restore
from audit_store import maintenance_protocol as mp
from audit_store.events import AuditEvent
from audit_store.socket_writer import resolve_socket_path
from audit_store.store import AuditStore
from audit_store.writer_config import (
    CONFIG_ENV_VAR,
    DEFAULT_CONFIG_PATH,
    WriterConfig,
    WriterConfigError,
    load_writer_config,
)
from audit_store.writer_server import MAINTENANCE_SOCKET_SUFFIX

EXIT_OK = 0
EXIT_REFUSED = 1
EXIT_UNREACHABLE = 2

# Added to the Writer's own request wait, so its reply arrives before this client gives up.
REPLY_MARGIN_SECONDS = 5.0

# The command this module names, the offline one outside the protocol's kind set (REQ-007).
RESTORE_COMMAND = "restore"

# The typed fields one command may carry, in the order the reply and the print use them.
# `backup_id` is not here: it belongs to the offline command, not to a request.
_ARGUMENT_FIELDS = (
    "stream_id",
    "hold_id",
    "scope",
    "operation_id",
    "period_start",
    "period_end",
    "filter_column",
    "filter_value",
    "limit",
    "format",
)


@dataclass(frozen=True)
class RestoreCommand:
    """The offline command's parsed arguments; it never becomes a request."""

    backup_id: str


class MaintenanceUnreachableError(RuntimeError):
    """The maintenance socket could not be reached, so no command ran."""


class MaintenanceOutcomeUnknownError(RuntimeError):
    """The command was sent and no usable reply came, so it may have run."""


def resolve_maintenance_socket_path() -> str:
    """The maintenance socket path: the environment override with the shared suffix."""
    return f"{resolve_socket_path()}{MAINTENANCE_SOCKET_SUFFIX}"


def resolve_config() -> WriterConfig:
    """The Writer configuration, or the defaults when no configuration file is present."""
    path = Path(os.environ.get(CONFIG_ENV_VAR) or DEFAULT_CONFIG_PATH)
    if not path.is_file():
        return WriterConfig()
    return load_writer_config(path)


def parse_command(
    argv: Sequence[str] | None = None,
) -> mp.MaintenanceRequest | RestoreCommand:
    """Read the command and its typed named options; refuse before connecting.

    The command is not matched against a list here: `parse_maintenance_request` is the one
    rule that knows the kind set, the argument names, the required arguments and the scope
    grammar, so an unknown command or a missing argument is refused by that rule. `restore` is
    the one exception, because it is outside the kind set (REQ-007).
    """
    parser = argparse.ArgumentParser(
        prog="audit_store.maintenance_cli",
        exit_on_error=False,  # a usage refusal must reach main, not exit through argparse
    )
    parser.add_argument(
        "command",
        help="purge, verify, hold, release, query, export, backup, resolve, or restore",
    )
    parser.add_argument(
        "--stream-id", default="", help="restrict the run to one stream"
    )
    parser.add_argument("--hold-id", default="", help="the hold to create or release")
    parser.add_argument("--scope", default="", help="all, or stream:<stream_id>")
    parser.add_argument(
        "--operation-id", default="", help="the operation being resolved"
    )
    parser.add_argument("--period-start", default="", help="the period's first second")
    parser.add_argument("--period-end", default="", help="the period's last second")
    parser.add_argument(
        "--filter-column", default="", help="one column from the query whitelist"
    )
    parser.add_argument("--filter-value", default="", help="the value to bound")
    parser.add_argument("--limit", default="", help="the row cap for the run")
    parser.add_argument(
        "--format",
        default="",
        choices=sorted(maintenance_export.EXPORT_FORMATS),
        help="the export format",
    )
    parser.add_argument("--backup-id", default="", help="the generation to restore")
    try:
        args = parser.parse_args(argv)
    except argparse.ArgumentError as exc:  # the usage error is the protocol's refusal
        raise mp.ProtocolError(str(exc)) from exc
    arguments = {
        name: value for name in _ARGUMENT_FIELDS if (value := getattr(args, name))
    }
    if args.command == RESTORE_COMMAND:
        if not args.backup_id:
            raise mp.ProtocolError("missing required argument for restore: backup_id")
        return RestoreCommand(backup_id=args.backup_id)
    return mp.parse_maintenance_request({"kind": args.command, "arguments": arguments})


def run_command(
    request: mp.MaintenanceRequest,
    *,
    socket_path: str | None = None,
    timeout: float | None = None,
    max_frame_bytes: int | None = None,
) -> dict[str, Any]:
    """One connection, one request, one reply, as the runtime client is."""
    path = socket_path or resolve_maintenance_socket_path()
    # The reply is read with the configured maintenance limit, not the runtime default, so a
    # reply built for the maintenance boundary is not truncated here (AC-3).
    config = resolve_config()
    limit = (
        max_frame_bytes
        if max_frame_bytes is not None
        else config.maintenance_frame_bytes
    )
    if timeout is None:
        timeout = config.request_timeout_seconds + REPLY_MARGIN_SECONDS
    payload = {
        "kind": request.kind,
        "arguments": {
            name: value
            for name in _ARGUMENT_FIELDS
            if (value := request.arguments.get(name))
        },
    }
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        try:
            sock.connect(path)
            sock.sendall(proto.encode_frame(payload, limit))
        except (OSError, mp.ProtocolError) as exc:
            raise MaintenanceUnreachableError(
                f"maintenance socket {path!r} cannot be reached"
            ) from exc
        try:
            return proto.recv_frame(sock, limit)
        except (OSError, mp.ProtocolError) as exc:
            raise MaintenanceOutcomeUnknownError(
                f"outcome unknown: no reply from maintenance socket {path!r}; "
                "the command may have run"
            ) from exc
    finally:
        sock.close()


def run_offline(command: RestoreCommand) -> maintenance_restore.RestoreResult:
    """Run the offline command; it refuses while the maintenance socket answers (AC-5).

    The liveness check runs before the store is opened, so the CLI never opens the audit store
    for write while the Writer is live (ADR-018 INV-01). A missing store file is refused here as
    well: the offline command never recreates an empty store (REQ-007).

    The sidecar refusal is a pre-open step here. A refused sidecar is one the store already had
    when the run started; once this command opens the append connection the sidecar exists by the
    documented durability setting, so the check cannot run after the open.

    The append connection is opened when the record is written, which is after activation, not
    before the run. A connection opened before the swap keeps writing to the file that was moved
    aside, so the completion record would land on the store the operator is replacing.
    """
    config = resolve_config()
    path = resolve_maintenance_socket_path()
    maintenance_restore.refuse_live_writer(path)
    store_path = Path(config.store_path)
    if not store_path.is_file():
        raise maintenance_restore.RestoreError(
            f"{store_path} does not exist: restore never recreates an empty store"
        )
    maintenance_restore.refuse_open_wal(store_path)
    return maintenance_restore.run_restore(
        config,
        command.backup_id,
        append=_append_after_activation(store_path),
        socket_path=path,
    )


def _append_after_activation(store_path: Path) -> Callable[[AuditEvent], str]:
    """The append callable the restore run uses, bound to the store as it is after activation."""

    def append(event: AuditEvent) -> str:
        store = AuditStore(str(store_path))
        try:
            return store.append(event)
        finally:
            store.close()

    return append


def print_reply(request: mp.MaintenanceRequest, reply: dict[str, Any]) -> None:
    """Print the reply fields as they are; no finding is interpreted here.

    `hold` and `release` carry only a count in the reply, so the identifier is the one the
    command named; when a hold was created without a name the Writer assigned it and this
    module cannot know it.
    """
    if request.kind == mp.KIND_PURGE:
        print(
            f"purge: deleted={reply.get('deleted')} "
            f"blocked={reply.get('blocked')} batches={reply.get('batches')}"
        )
    elif request.kind == mp.KIND_VERIFY:
        findings = reply.get("findings") or []
        if not findings:
            print("verify: no finding")
        for finding in findings:
            print(
                f"verify: {finding['stream_id']} {finding['event_seq']} {finding['reason']}"
            )
    elif request.kind == mp.KIND_HOLD:
        print(
            f"hold: {request.hold_id or 'assigned by the Writer'} "
            f"scope={request.scope} created={reply.get('created')}"
        )
    elif request.kind == mp.KIND_QUERY:
        print(
            f"query: rows={len(reply.get('rows') or [])} "
            f"truncated={str(reply.get('truncated')).lower()}"
        )
    elif request.kind == mp.KIND_EXPORT:
        manifest = reply.get("manifest") or {}
        print(
            f"export: format={manifest.get('format')} "
            f"rows={manifest.get('rows_returned')} "
            f"truncated={manifest.get('truncated')} path_hash={manifest.get('path_hash')}"
        )
    elif request.kind == mp.KIND_BACKUP:
        manifest = reply.get("manifest") or {}
        print(
            f"backup: backup_id={manifest.get('backup_id')} rows={manifest.get('row_count')}"
        )
    elif request.kind == mp.KIND_RESOLVE:
        print(
            f"resolve: {request.arguments['operation_id']} "
            f"resolved={reply.get('resolved')}"
        )
    else:
        print(f"release: {request.hold_id} released={reply.get('released')}")


def print_restore(result: maintenance_restore.RestoreResult) -> None:
    """Print what the offline run activated, as the module reports it (REQ-007)."""
    print(
        f"restore: backup_id={result.backup_id} rows={result.rows_returned} "
        f"activated={result.store_path} replaced={result.aside_path}"
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command; return the process exit code."""
    try:
        command = parse_command(argv)
        if isinstance(command, RestoreCommand):
            print_restore(run_offline(command))
            return EXIT_OK
        reply = run_command(command)
    except mp.ProtocolError as exc:
        print(f"maintenance command refused: {exc}", file=sys.stderr)
        return EXIT_REFUSED
    except (WriterConfigError, maintenance_restore.RestoreError) as exc:
        # The offline command's refusal is the same shape the socket commands print.
        print(f"maintenance command refused: {exc}", file=sys.stderr)
        return EXIT_REFUSED
    except (MaintenanceUnreachableError, MaintenanceOutcomeUnknownError) as exc:
        print(f"maintenance command failed: {exc}", file=sys.stderr)
        return EXIT_UNREACHABLE
    if reply.get("error") == proto.ERR_APPEND_UNKNOWN:
        print(
            "maintenance command outcome unknown: append_unknown; "
            "the command may still be running",
            file=sys.stderr,
        )
        return EXIT_UNREACHABLE
    if reply.get("ok") is not True:
        code = reply.get("error")
        print(
            "maintenance command refused: "
            f"{code if code in proto.REPLY_ERRORS else 'unknown'}",
            file=sys.stderr,
        )
        return EXIT_REFUSED
    print_reply(command, reply)
    return EXIT_OK


if __name__ == "__main__":
    # ADR-002: this process may load only its own file through ConfigLoader.
    ConfigLoader.restrict_to("audit_writer.toml")
    sys.exit(main())
