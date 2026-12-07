"""scripts/audit_store/maintenance_cli.py — Operator commands for the maintenance socket.

Run as `python -m audit_store.maintenance_cli <command> [options]`, where the command is one
of the four maintenance kinds: `purge`, `verify`, `hold`, `release`. Each command sends exactly
its kind with typed named arguments, so no argument is a statement string (REQ-008, AC-8). The
argument names, the required arguments and the scope grammar come from
`audit_store.maintenance_protocol`, the same rule the Writer applies, so this module has no
argument rules of its own and cannot drift from the kind set.

The Writer checks the peer against the maintenance allow-list before it reads any argument
(AC-2), so a command from a peer outside the list answers `unauthorized`.

Exit codes: 0 for an ok reply; 1 for a refusal, which is an error reply or a command the
protocol would not accept; 2 when the socket cannot be reached or answers outside the protocol.
"""

from __future__ import annotations

import argparse
import socket
import sys
from collections.abc import Sequence
from typing import Any

from audit_store import ipc_protocol as proto
from audit_store import maintenance_protocol as mp
from audit_store.socket_writer import resolve_socket_path
from audit_store.writer_server import MAINTENANCE_SOCKET_SUFFIX

EXIT_OK = 0
EXIT_REFUSED = 1
EXIT_UNREACHABLE = 2

# The typed fields one command may carry, in the order the reply and the print use them.
_ARGUMENT_FIELDS = ("stream_id", "hold_id", "scope")


class MaintenanceUnreachableError(RuntimeError):
    """The maintenance socket could not be reached, so no command ran."""


def resolve_maintenance_socket_path() -> str:
    """The maintenance socket path: the environment override with the shared suffix."""
    return f"{resolve_socket_path()}{MAINTENANCE_SOCKET_SUFFIX}"


def parse_command(argv: Sequence[str] | None = None) -> mp.MaintenanceRequest:
    """Read the command and its typed named options; refuse before connecting.

    The command is not matched against a list here: `parse_maintenance_request` is the one
    rule that knows the kind set, the argument names, the required arguments and the scope
    grammar, so an unknown command or a missing argument is refused by that rule.
    """
    parser = argparse.ArgumentParser(
        prog="audit_store.maintenance_cli",
        exit_on_error=False,  # a usage refusal must reach main, not exit through argparse
    )
    parser.add_argument("command", help="purge, verify, hold or release")
    parser.add_argument(
        "--stream-id", default="", help="restrict the run to one stream"
    )
    parser.add_argument("--hold-id", default="", help="the hold to create or release")
    parser.add_argument("--scope", default="", help="all, or stream:<stream_id>")
    try:
        args = parser.parse_args(argv)
    except argparse.ArgumentError as exc:  # the usage error is the protocol's refusal
        raise mp.ProtocolError(str(exc)) from exc
    arguments = {
        name: value
        for name, value in (
            ("stream_id", args.stream_id),
            ("hold_id", args.hold_id),
            ("scope", args.scope),
        )
        if value
    }
    return mp.parse_maintenance_request({"kind": args.command, "arguments": arguments})


def run_command(
    request: mp.MaintenanceRequest,
    *,
    socket_path: str | None = None,
    timeout: float = proto.DEFAULT_REQUEST_TIMEOUT_SECONDS,
    max_frame_bytes: int = proto.DEFAULT_MAX_FRAME_BYTES,
) -> dict[str, Any]:
    """One connection, one request, one reply, as the runtime client is."""
    path = socket_path or resolve_maintenance_socket_path()
    payload = {
        "kind": request.kind,
        "arguments": {
            name: value
            for name in _ARGUMENT_FIELDS
            if (value := getattr(request, name))
        },
    }
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect(path)
        sock.sendall(proto.encode_frame(payload, max_frame_bytes))
        return proto.recv_frame(sock, max_frame_bytes)
    except (OSError, mp.ProtocolError) as exc:
        raise MaintenanceUnreachableError(
            f"maintenance socket {path!r} cannot be reached"
        ) from exc
    finally:
        sock.close()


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
    else:
        print(f"release: {request.hold_id} released={reply.get('released')}")


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command; return the process exit code."""
    try:
        request = parse_command(argv)
        reply = run_command(request)
    except mp.ProtocolError as exc:
        print(f"maintenance command refused: {exc}", file=sys.stderr)
        return EXIT_REFUSED
    except MaintenanceUnreachableError as exc:
        print(f"maintenance command failed: {exc}", file=sys.stderr)
        return EXIT_UNREACHABLE
    if reply.get("ok") is not True:
        code = reply.get("error")
        print(
            "maintenance command refused: "
            f"{code if code in proto.REPLY_ERRORS else 'unknown'}",
            file=sys.stderr,
        )
        return EXIT_REFUSED
    print_reply(request, reply)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
