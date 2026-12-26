#!/usr/bin/env python3
"""scripts/agent/commands/cmd_session.py

Session management mixin for CommandRegistry.

Provides _SessionMixin with:
  _cmd_session             — /session dispatcher (list/load/rename/delete/export/stats/health/checkpoint/vacuum/purge/recover)
  generate_session_title  — background task: LLM-generated short title (delegates to SessionTitleService)
  _session_load_safe       — safe session restore by ID
  _session_delete          — session deletion with self-guard
  _load_session            — switch sessions atomically (delegates to SessionTransitionService)
  _cmd_jobs                — /jobs dispatcher (running jobs/status/cancel), reads the job record
"""

import asyncio
import logging
import shlex
import threading
from collections.abc import Callable

from shared.session_lock import SessionLockedError

from agent.commands.command_defs_list import command_def
from agent.commands.db_session_ops import DbSessionOps
from agent.commands.exceptions import CommandValidationError, UnknownSubcommandError
from agent.commands.maintenance_job_runner import MaintenanceJobRunner
from agent.commands.mixin_base import MixinBase
from agent.commands.session_title import SessionTitleGen
from agent.commands.utils import parse_command_args, parse_int_arg
from agent.memory.exceptions import MemoryStorageError
from agent.memory.operator_ops import LIST_LIMIT, delete_event_chain, list_events
from agent.memory.write_ops import rebuild_fts_index
from agent.services.export_formatter import render_export, write_export
from agent.services.maintenance_jobs import (
    MaintenanceJob,
    StoreTarget,
)
from agent.services.rag_maintenance_service import RagMaintenanceService

logger = logging.getLogger(__name__)


def _session_usage(subcommand: str) -> str:
    """Return the usage line of one /session subcommand, as the definition states it."""
    return command_def("/session").usage(subcommand)


def _session_id(arg: str) -> int:
    """Return arg as a positive session ID; raise CommandValidationError otherwise."""
    # default applies only to an absent argument, which a str never is.
    return parse_int_arg(
        arg,
        usage="Invalid session ID: must be a positive integer",
        default=0,
        minimum=1,
    )


class _SessionMixin(MixinBase):
    """Session management slash-command handlers."""

    def __init__(self) -> None:
        """Initialize the session mixin's sub-components from the bound context and port."""
        super().__init__()
        self._title_gen = SessionTitleGen(self._ctx, self._out)
        self._db_session_ops = DbSessionOps(self._ctx)
        self._job_runner = MaintenanceJobRunner(self._ctx, self._out)

    async def generate_session_title(self, first_input: str) -> None:
        """Generate and persist a session title via LLM (background task)."""
        await self._title_gen.generate(first_input)

    async def _session_load_safe(self, arg: str) -> None:
        """Parse arg as a positive session ID and load it."""
        await self._load_session(_session_id(arg))

    def _session_delete(self, arg: str) -> None:
        """Parse arg as a positive session ID and delete it; guard current session."""
        sid = _session_id(arg)
        if sid == self._ctx.session.session_id:
            self._out.write_validation_error("Cannot delete the current session.")
            return
        try:
            ok = self._ctx.session.delete_session(sid)
        except SessionLockedError as e:
            self._out.write_validation_error(str(e))
            return
        if ok:
            self._out.write_success(f"Session {sid} deleted.")
        else:
            self._out.write_no_data(f"Session {sid} not found.")

    def _session_list(self, limit_arg: str) -> None:
        """List sessions table; limit_arg is the raw CLI positional (digit string or empty)."""
        limit = parse_int_arg(
            limit_arg,
            usage=_session_usage("list"),
            default=20,
            minimum=1,
            maximum=200,
        )
        raw_rows = self._ctx.session.list_sessions(limit)
        if not raw_rows:
            self._out.write_no_data("No sessions found")
            return
        table_rows = []
        for sr in raw_rows:
            if self._ctx.session.is_title_pending(sr.session_id):
                title_display = "(generating...)"
            elif sr.title:
                title_display = sr.title
            else:
                title_display = "(no title)"
            table_rows.append(
                [
                    f"{sr.session_id:>4}{'*' if sr.is_current else ' '}",
                    title_display,
                    sr.created_at,
                    str(sr.message_count),
                ]
            )
        self._out.write_table(["ID  ", "Title", "Created", "Messages"], table_rows)

    def _db_session_stats(self) -> None:
        """Print session/message counts from the Session database."""
        result = self._db_session_ops.stats()
        self._out.write_kv(
            [
                ("sessions", f"{result.sessions:,}"),
                ("messages", f"{result.messages:,}"),
                ("target", "Session"),
            ]
        )

    def _rag_consistency(self) -> None:
        """Print RAG index consistency status (is_consistent + any issues)."""
        result = RagMaintenanceService(self._ctx.cfg.db).consistency()
        self._out.write_kv([("is_consistent", str(result.is_consistent))])
        for issue in result.issues:
            self._out.write(issue)

    def _parse_export_args(self, args: str) -> tuple[str, str | None]:
        """Parse `/session export` arguments into `(fmt, outfile)` (REQ-002).

        The only positional token is the format; the output file is named with
        `--output`. Quoted filenames keep their spaces because the tokens come from
        `shlex.split`. An unknown format, a positional filename, or more than one
        output file is a usage error.
        """
        usage = _session_usage("export")
        tokens = shlex.split(args.strip())
        parsed = parse_command_args(tokens)
        fmt = "md"
        if parsed.subcommand is not None:
            if parsed.subcommand in ("markdown", "md"):
                fmt = "md"
            elif parsed.subcommand == "json":
                fmt = "json"
            else:
                raise CommandValidationError(
                    f"{usage}: unknown format {parsed.subcommand!r}"
                )

        if parsed.positional:
            raise CommandValidationError(f"{usage}: name the output file with --output")

        if tokens.count("--output") > 1:
            raise CommandValidationError(f"{usage}: more than one output file")

        outfile: str | None = None
        flag = parsed.flags.get("output")
        if flag is not None:
            if flag is True:
                raise CommandValidationError(f"{usage}: --output requires a filename")
            outfile = str(flag)

        return fmt, outfile

    def _session_export(self, args: str) -> None:
        """Export the current conversation history to Markdown or JSON.

        Usage: /session export [markdown|md|json] [--output <file>]
        """
        ctx = self._ctx
        fmt, outfile = self._parse_export_args(args)
        content = render_export(ctx.conv.history, fmt)
        write_export(content, outfile, len(ctx.conv.history), out=self._out)

    async def _session_purge(self, rest: str) -> None:
        """Run /session purge after validating the arguments, before a job exists.

        An invalid argument raises before registration, so no job is registered and
        no approval prompt is asked for it.
        """
        max_sessions, max_age_days = self._db_session_ops.parse_purge_args(rest)
        await self._job_runner.run(
            "purge",
            StoreTarget.SESSION,
            lambda stop: self._db_session_ops.purge(
                max_sessions, max_age_days, stop=stop
            ),
        )

    def _session_rename(self, title: str) -> None:
        """Set the current session's title."""
        if not title:
            raise CommandValidationError(_session_usage("rename"))
        from agent.session_store_repo import (
            SESSION_TITLE_MAX_CHARS,
        )  # lazy import

        if not self._ctx.session.set_title(title):
            raise CommandValidationError(_session_usage("rename"))
        self._out.write_success(f"Session renamed: {title[:SESSION_TITLE_MAX_CHARS]!r}")

    async def _session_memory_list(self, query: str) -> None:
        """Print Episodic events, newest first, optionally filtered by *query*."""
        try:
            listing = await asyncio.to_thread(list_events, self._ctx.cfg.db, query)
        except MemoryStorageError as e:
            self._out.write_error(str(e))
            return
        if not listing.events:
            self._out.write_no_data("No memory events found")
            return
        self._out.write_table(
            ["ID", "Date", "Type", "Role", "Content"],
            [
                [e.event_id, e.date, e.event_type, e.role, e.excerpt]
                for e in listing.events
            ],
        )
        if listing.total > len(listing.events):
            self._out.write(
                f"  Showing the newest {LIST_LIMIT} of {listing.total} events;"
                " narrow the query to see the others."
            )

    async def _session_memory_delete(self, rest: str) -> None:
        """Delete one Episodic event together with its duplicate chain."""
        tokens = rest.split()
        if len(tokens) != 1:
            raise CommandValidationError(_session_usage("memory-delete"))
        try:
            deleted = await asyncio.to_thread(
                delete_event_chain, self._ctx.cfg.db, tokens[0]
            )
        except MemoryStorageError as e:
            self._out.write_error(str(e))
            return
        if not deleted:
            self._out.write_no_data(f"Memory event {tokens[0]!r} not found.")
            return
        self._out.write_success(f"Deleted {len(deleted)} memory event(s):")
        for event_id in deleted:
            self._out.write(f"    {event_id}")
        self._out.write(
            "  Session messages and database backups still keep the source text."
        )

    def _maintenance_routes(
        self, rest: str
    ) -> dict[str, tuple[StoreTarget, str, Callable[[threading.Event | None], object]]]:
        """Return the maintenance route table for the argument tail `rest`.

        Each route is the target store, the operation name, and the job callable. A RAG
        rebuild, prune, or recover returns its result instead of printing it: the message
        is the job record, so a run that did not finish cannot read as success.
        """
        # Each maintenance entry is register -> run -> report through the registry, so a
        # refused duplicate run reports the running job id instead of starting (REQ-001).
        # The table is built per call because checkpoint and recover read the tail.
        ops = self._db_session_ops
        return {
            "stats": (
                StoreTarget.SESSION,
                "stats",
                lambda stop: self._db_session_stats(),
            ),
            "health": (StoreTarget.SESSION, "health", lambda stop: ops.health()),
            "checkpoint": (
                StoreTarget.SESSION,
                "checkpoint",
                lambda stop: ops.checkpoint(rest.strip().upper() or None, stop=stop),
            ),
            "vacuum": (
                StoreTarget.SESSION,
                "vacuum",
                lambda stop: ops.vacuum(stop=stop),
            ),
            "recover": (
                StoreTarget.SESSION,
                "recover",
                lambda stop: ops.recover(rest.strip() or None, stop=stop),
            ),
            "retention": (
                StoreTarget.SESSION,
                "retention",
                lambda stop: ops.retention(stop=stop),
            ),
            "memory-rebuild-fts": (
                StoreTarget.SESSION,
                "rebuild",
                lambda stop: rebuild_fts_index(self._ctx.cfg.db, stop=stop),
            ),
            "rag-consistency": (
                StoreTarget.RAG,
                "consistency",
                lambda stop: self._rag_consistency(),
            ),
            "rag-rebuild-fts": (
                StoreTarget.RAG,
                "rebuild",
                lambda stop: RagMaintenanceService(self._ctx.cfg.db).rebuild_fts(
                    stop=stop
                ),
            ),
            # The embeddings live only in chunks_vec, so pruning removes rows and
            # cannot rebuild the table.
            "rag-prune-vec": (
                StoreTarget.RAG,
                "prune",
                lambda stop: RagMaintenanceService(
                    self._ctx.cfg.db
                ).prune_orphan_vectors(stop=stop),
            ),
            # The operator stops rag-pipeline-mcp and ingestion before rag-recover;
            # nothing here enforces exclusive access.
            "rag-recover": (
                StoreTarget.RAG,
                "recover",
                lambda stop: RagMaintenanceService(self._ctx.cfg.db).recover(
                    rest.strip() or None, stop=stop
                ),
            ),
        }

    async def _cmd_session(self, args: str) -> None:
        """Handle /session list [n] | load <id> | rename <title> | delete <id>
        | export markdown|md|json [--output <file>]
        | stats|health|checkpoint|vacuum|purge|recover|retention|memory-list [query]
        | memory-delete <event_id>|memory-rebuild-fts|rag-consistency|rag-rebuild-fts
        | rag-prune-vec|rag-recover.
        """
        parsed = parse_command_args(args.strip().split())
        sub = parsed.subcommand or "list"

        if sub == "list":
            self._session_list(parsed.positional[0] if parsed.positional else "20")
            return

        if sub == "load":
            arg = parsed.positional[0] if parsed.positional else ""
            await self._session_load_safe(arg)
            return

        if sub == "rename":
            self._session_rename(" ".join(parsed.positional))
            return

        if sub == "delete":
            arg = parsed.positional[0] if parsed.positional else ""
            self._session_delete(arg)
            return

        rest = args.strip()[len(sub) :].strip()
        # export, purge, and the memory operator commands do work before (or instead of)
        # a job, so they are not routes.
        if sub == "memory-list":
            await self._session_memory_list(rest)
            return
        if sub == "memory-delete":
            await self._session_memory_delete(rest)
            return
        if sub == "export":
            await asyncio.to_thread(self._session_export, rest)
            return
        if sub == "purge":
            await self._session_purge(rest)
            return

        routes = self._maintenance_routes(rest)
        if sub == "memory-rebuild-fts" and rest:
            raise CommandValidationError(_session_usage(sub))
        route = routes.get(sub)
        if route is not None:
            store, operation, run = route
            if sub == "recover":
                await self._session_recover(store, operation, run)
                return
            await self._job_runner.run(operation, store, run)
            return

        raise UnknownSubcommandError(
            sub, tuple(s.name for s in command_def("/session").subcommands)
        )

    async def _session_recover(
        self,
        store: StoreTarget,
        operation: str,
        run: Callable[[threading.Event | None], object],
    ) -> None:
        """Run the recovery job and, when it restored the database, switch sessions."""
        outcomes: list[object] = []

        def record(stop: threading.Event | None) -> object:
            outcomes.append(run(stop))
            return outcomes[0]

        await self._job_runner.run(operation, store, record)
        if not (outcomes and getattr(outcomes[0], "recovered", False)):
            return
        from agent.services.session_transition import (  # lazy import
            SessionTransitionService,
        )

        new_session_id = await SessionTransitionService.for_context(
            self._ctx, view=self._out
        ).restart_after_restore()
        self._out.write_success(
            f"The session database was restored: started session {new_session_id}. "
            "The previous conversation was not written to the restored database."
        )

    def _job_status_pairs(self, job: MaintenanceJob) -> list[tuple[str, str]]:
        """Render one job record as key-value lines, in the order the record holds it."""
        pairs = [
            ("job", job.job_id),
            ("operation", job.operation),
            ("store", str(job.store)),
            ("approval", str(job.approval_level)),
            ("cancelability", str(job.cancelability)),
            ("state", str(job.state)),
            ("progress", str(job.progress)),
        ]
        if job.started_at is not None:
            pairs.append(("started", str(job.started_at)))
        if job.outcome:
            pairs.append(("outcome", job.outcome))
        return pairs

    def _cmd_jobs(self, args: str) -> None:
        """Handle /jobs (running jobs) | status <id> | cancel <id>.

        Every line is read from the job record; the handler decides nothing itself,
        because approval is a property of the operation decided at registration
        (REQ-003). `cancel` only requests the interruption: the run reaches `cancelled`
        at its next progress callback, and a job declared `not_cancelable` states the
        reason the registry recorded for the refusal (REQ-002).
        """
        parsed = parse_command_args(args.strip().split())
        registry = self._ctx.services_required.job_registry
        sub = parsed.subcommand
        if sub is None:
            running = registry.running_jobs()
            if not running:
                self._out.write_success("no running jobs")
                return
            self._out.write_table(
                ["Job", "Operation", "Store", "State"],
                [
                    [job.job_id, job.operation, str(job.store), str(job.state)]
                    for job in running
                ],
            )
            return

        if sub not in ("status", "cancel"):
            raise UnknownSubcommandError(sub, ("status", "cancel"))

        job_id = parsed.positional[0] if parsed.positional else ""
        if not job_id:
            raise CommandValidationError(command_def("/jobs").usage(sub))

        if sub == "status":
            job = registry.lookup(job_id)
            if job is None:
                self._out.write_error(f"unknown job id: {job_id}")
                return
            self._out.write_kv(self._job_status_pairs(job))
            return

        result = registry.cancel(job_id)
        if result.interrupted:
            self._out.write(f"  job {result.job_id} {result.reason}")
        else:
            self._out.write_error(f"job {result.job_id}: {result.reason}")

    async def _load_session(self, session_id: int) -> None:
        """Switch to a stored session through the atomic transition service."""
        from agent.services.exceptions import (  # lazy import
            SessionNoMessagesError,
            SessionNotFoundError,
        )
        from agent.services.session_transition import (  # lazy import
            SessionTransitionRefusedError,
            SessionTransitionService,
        )

        try:
            result = await SessionTransitionService.for_context(
                self._ctx, view=self._out
            ).load(session_id)
        except (SessionNotFoundError, SessionNoMessagesError) as e:
            self._out.write_no_data(str(e))
        except (SessionTransitionRefusedError, SessionLockedError) as e:
            self._out.write_validation_error(str(e))
        else:
            self._out.write_success(
                f"Session {result.session_id} loaded: {result.fetched} fetched, "
                f"{result.synthesized} synthesized, {result.dropped} dropped, "
                f"{result.restored} restored."
            )
            if result.excluded:
                self._out.write_warning(
                    f"{result.excluded} tool result(s) without a matching call were "
                    "left out; the stored rows are unchanged."
                )
