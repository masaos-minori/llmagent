"""scripts/audit_store/writer_main.py — Entry point of the Audit Writer process.

Run as `python -m audit_store.writer_main [--config PATH] [--socket PATH]
[--maintenance-socket PATH] [--check] [--status]`.

Startup refuses, with a typed state and no socket, when the store is missing, drifted
or corrupt (ADR-018 INV-05): the Writer never migrates or recreates a store. The run
directory must be owner-only; the socket is created 0600. An existing socket file is
removed only when no Writer answers on it (stale); a live Writer makes the start fail.
The maintenance socket is the runtime path with `MAINTENANCE_SOCKET_SUFFIX` unless
`--maintenance-socket` names another path; both paths use the same run directory rule.
SIGTERM and SIGINT stop accepting, drain the queue and remove the socket. `--check`
exits 0 only when a Writer answers and its store is open. `--status` prints the status
reply as JSON, the reply that carries the capacity state and the readings, and prints
nothing when no Writer answers.

Exit codes: 0 clean stop or ready; 1 refused to start; 2 a live Writer owns the socket;
3 `--check` found no ready Writer; 4 the bounded startup verification failed.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import os
import signal
import socket
import sqlite3
import sys
from collections.abc import Sequence
from pathlib import Path

import orjson
from shared.config_loader import ConfigLoader

from audit_store import integrity
from audit_store import ipc_protocol as proto
from audit_store.identity import AuditStoreIdentityError
from audit_store.socket_writer import resolve_socket_path
from audit_store.writer_config import WriterConfigError, load_writer_config
from audit_store.writer_server import MAINTENANCE_SOCKET_SUFFIX, AuditWriterServer

EXIT_OK = 0
EXIT_REFUSED = 1
EXIT_LIVE_WRITER = 2
EXIT_NOT_READY = 3
EXIT_INTEGRITY_FAILURE = 4

_PROBE_TIMEOUT_SECONDS = 1.0


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse the command line."""
    parser = argparse.ArgumentParser(prog="audit_store.writer_main")
    parser.add_argument("--config", help="path of audit_writer.toml")
    parser.add_argument("--socket", help="socket path (default: the shared constant)")
    parser.add_argument(
        "--maintenance-socket",
        help="maintenance socket path (default: the runtime path plus the suffix)",
    )
    parser.add_argument(
        "--check", action="store_true", help="exit 0 only when a Writer is ready"
    )
    parser.add_argument(
        "--status", action="store_true", help="print the status reply as JSON"
    )
    return parser.parse_args(argv)


def prepare_socket_dir(socket_path: str) -> None:
    """Create the run directory owner-only, or refuse one that others can enter."""
    directory = Path(socket_path).parent
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.stat().st_mode & 0o077:
        raise PermissionError("the run directory must be owner-only (mode 0700)")


def _probe(socket_path: str, timeout: float) -> dict[str, object] | None:
    """Ask a Writer for its status; None when nothing answers."""
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect(socket_path)
        sock.sendall(proto.encode_frame({"kind": proto.KIND_STATUS}))
        return proto.recv_frame(sock)
    except OSError, proto.ProtocolError:
        return None
    finally:
        sock.close()


def remove_stale_socket(
    socket_path: str, timeout: float = _PROBE_TIMEOUT_SECONDS
) -> bool:
    """Remove a socket file nobody listens on; return False when a Writer is live."""
    if not Path(socket_path).exists():
        return True
    if _probe(socket_path, timeout) is not None:
        return False
    Path(socket_path).unlink()
    return True


def run_check(socket_path: str, timeout: float = _PROBE_TIMEOUT_SECONDS) -> int:
    """Exit code of `--check`: 0 only when a Writer answers with its store open."""
    reply = _probe(socket_path, timeout)
    if (
        reply is not None
        and reply.get("ok") is True
        and reply.get("store_open") is True
    ):
        return EXIT_OK
    return EXIT_NOT_READY


def run_status(socket_path: str, timeout: float = _PROBE_TIMEOUT_SECONDS) -> int:
    """Exit code of `--status`: 0 when a Writer answers, printing its reply as JSON.

    The reply is dumped as the Writer served it, so the output is not a reformatted view a
    checker would have to match. Only the reply's own fields are printed, so no path, uid or
    identity reaches standard output (AC-5). Nothing is printed when nobody answers, which is
    the same not-ready code `--check` uses.
    """
    reply = _probe(socket_path, timeout)
    if reply is None:
        return EXIT_NOT_READY
    print(orjson.dumps(reply).decode(), flush=True)
    return EXIT_OK


async def _serve(server: AuditWriterServer, socket_path: str) -> int:
    try:
        await server.start()
    except AuditStoreIdentityError as exc:
        print(f"audit store refused: {exc.state}", file=sys.stderr)
        return EXIT_REFUSED
    except integrity.IntegrityError as exc:
        # A broken chain is reported as itself, so a shell check tells it from exit 1.
        print(f"audit store refused: {exc}", file=sys.stderr)
        return EXIT_INTEGRITY_FAILURE
    except (sqlite3.Error, OSError) as exc:
        # An unreadable or corrupt file is refused too; the file is never replaced.
        print(
            f"audit store refused: unreadable ({type(exc).__name__})", file=sys.stderr
        )
        return EXIT_REFUSED
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(signum, stop.set)
    print("audit writer ready", flush=True)
    await stop.wait()
    await server.stop()
    with contextlib.suppress(FileNotFoundError):
        Path(socket_path).unlink()
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    """Run the Writer, or the readiness check; return the process exit code."""
    args = parse_args(argv)
    socket_path = args.socket or resolve_socket_path()
    if args.check:
        return run_check(socket_path)
    if args.status:
        return run_status(socket_path)
    maintenance_path = args.maintenance_socket or (
        f"{socket_path}{MAINTENANCE_SOCKET_SUFFIX}"
    )
    try:
        config = load_writer_config(args.config)
        for path in (socket_path, maintenance_path):
            prepare_socket_dir(path)
    except (WriterConfigError, PermissionError, OSError) as exc:
        print(f"audit writer cannot start: {exc}", file=sys.stderr)
        return EXIT_REFUSED
    os.umask(0o077)  # the store, its WAL files and the socket are owner-only
    for path in (socket_path, maintenance_path):
        if not remove_stale_socket(path):
            print("a live audit writer already owns the socket", file=sys.stderr)
            return EXIT_LIVE_WRITER
    server = AuditWriterServer(
        config, socket_path, maintenance_socket_path=maintenance_path
    )
    return asyncio.run(_serve(server, socket_path))


if __name__ == "__main__":
    # ADR-002: this process may load only its own file through ConfigLoader.
    ConfigLoader.restrict_to("audit_writer.toml")
    sys.exit(main())
