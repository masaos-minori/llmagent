"""scripts/agent/commands/memory_data_ops.py — Memory data operation handlers (list, search, show, pin, delete, prune)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from agent.commands.exceptions import CommandValidationError
from agent.commands.output_port import OutputPort
from agent.commands.utils import parse_int_arg
from agent.context import AgentContext
from agent.memory.config_path import resolve_memory_jsonl_dir
from agent.memory.models import MemoryMaintenanceResult
from agent.memory.types import MemoryEntry, MemoryQuery
from agent.repl_input_controller import (
    InputBusyError,
    InputOutcome,
    InputRequest,
    PromptKind,
    get_input_controller,
)
from agent.secrets_masker import _mask_secrets, redact_path
from agent.services.maintenance_jobs import (
    JobConflictError,
    JobState,
    MaintenanceJob,
    MaintenanceJobRegistry,
    StoreTarget,
)

if TYPE_CHECKING:
    from agent.memory.services import MemoryServices

# Local import for shared types/functions
from agent.commands.cmd_memory import MemoryOpResult, _emit_memory_audit


def _display_text(value: str) -> str:
    """Render stored user data for display.

    A value that is an absolute filesystem path is reduced to its logical identifier;
    every value is masked before it reaches the display line.
    """
    text = redact_path(value) if value.startswith("/") and "/" in value[1:] else value
    return _mask_secrets(text)


def _summary_preview(entry: MemoryEntry, max_chars: int = 60) -> str:
    """Return a single-line, length-capped preview: entry.summary or a content excerpt.

    Masking happens before the cap, so the cut cannot open a masked value.
    """
    return _display_text(entry.summary or entry.content).replace("\n", " ")[:max_chars]


def _emit_prune_event(memory_id: str) -> None:
    """Append a 'delete' change event after a prune removes one memory.

    Mirrors ``write_ops._emit_delete_event``: SQLite-first, so the archive append
    runs after the commit. A failed append propagates so the caller can surface
    M-07.
    """
    from agent.memory.jsonl_store import JsonlMemoryStore

    store = JsonlMemoryStore(Path(resolve_memory_jsonl_dir()) / "memories.jsonl")
    store.append_event("delete", memory_id)


_MIN_SHORT_ID = 8


async def _confirm(
    prompt: str, kind: PromptKind, operation_id: str, out: OutputPort
) -> bool:
    """Ask one destructive confirmation through the input controller.

    True only for a completed ``y``/``yes`` answer to this request; a timed-out,
    cancelled, EOF, or shutdown outcome, or a refusal because stdin is busy, is False.
    """
    request = InputRequest(kind, prompt, operation_id=operation_id, destructive=True)
    try:
        result = await get_input_controller().submit(request)
    except InputBusyError:
        out.write("  [memory] Input is busy; confirmation refused")
        return False
    if result.outcome is not InputOutcome.COMPLETED:
        return False
    return result.text.strip().lower() in {"y", "yes"}


@dataclass(frozen=True)
class _ListOptions:
    """Parsed arguments for ``memory_list``."""

    limit: int
    memory_type: str
    pinned_only: bool
    query: str


def _parse_list_options(self, tokens: list[str]) -> _ListOptions | None:
    """Parse ``memory_list`` tokens into ``_ListOptions`` or write an error and return None.

    A bare all-digit token sets the limit (1-200); ``--type`` requires ``semantic`` or
    ``episodic``; ``--pinned`` sets the flag; ``--query`` consumes following tokens up to
    the next ``--`` token. Any other ``--`` option or bare token is a validation error.
    """
    limit = 20
    memory_type = ""
    pinned_only = False
    query_parts: list[str] = []
    i = 0
    n = len(tokens)
    while i < n:
        tok = tokens[i]
        if tok == "--query":
            i += 1
            while i < n and not tokens[i].startswith("--"):
                query_parts.append(tokens[i])
                i += 1
            continue
        if not tok.startswith("--"):
            try:
                parsed_limit = parse_int_arg(
                    tok, usage="/memory list [n]", default=20, minimum=1, maximum=200
                )
            except CommandValidationError:
                self._out.write_validation_error("/memory list [n]")
                return None
            assert parsed_limit is not None
            limit = parsed_limit
            i += 1
            continue
        if tok == "--type":
            if i + 1 >= n:
                self._out.write_validation_error(
                    "/memory list [--type semantic|episodic]"
                )
                return None
            memory_type = tokens[i + 1]
            if memory_type not in ("semantic", "episodic"):
                self._out.write_validation_error(
                    "/memory list [--type semantic|episodic]"
                )
                return None
            i += 2
            continue
        if tok == "--pinned":
            pinned_only = True
            i += 1
            continue
        if tok.startswith("--"):
            self._out.write_validation_error(
                "/memory list [n] [--type semantic|episodic] [--pinned] [--query <text>]"
            )
            return None
        self._out.write_validation_error(
            "/memory list [n] [--type semantic|episodic] [--pinned] [--query <text>]"
        )
        return None
    return _ListOptions(
        limit=limit,
        memory_type=memory_type,
        pinned_only=pinned_only,
        query=" ".join(query_parts),
    )


def _parse_prune_days(self, tokens: list[str], default_days: int) -> int | None:
    """Parse ``--days`` for ``memory_prune`` or write an error and return None.

    ``--days`` must be an integer of at least 1. With no argument (and no positional
    token) the provided retention default is used. ``--dry-run`` is ignored.
    """
    clean = [t for t in tokens if t != "--dry-run"]
    if "--days" in clean:
        idx = clean.index("--days")
        raw = clean[idx + 1] if idx + 1 < len(clean) else ""
        try:
            days = int(raw)
        except (ValueError, TypeError):
            self._out.write_validation_error("/memory prune [--days <n>]")
            return None
        if days < 1:
            self._out.write_validation_error("/memory prune [--days <n>]")
            return None
        return days
    if not clean:
        return int(default_days)
    self._out.write_validation_error("/memory prune [--days <n>]")
    return None


class MemoryDataOps:
    """Handles memory data operations: list, search, show, pin, delete, prune."""

    def __init__(self, ctx: AgentContext, out: OutputPort) -> None:
        """Initialize the memory data operations handler with context and output port."""
        self._ctx = ctx
        self._out = out

    def _resolve_id(self, mem: MemoryServices, token: str) -> tuple[str, str]:
        """Resolve a full or short ID token to a concrete memory_id.

        Returns ``(memory_id, "")`` for a full or unambiguous short ID. Returns
        ``("", "ambiguous")`` when the prefix matches more than one entry and
        ``("", "unknown")`` when it matches none. Uses ``startswith`` on loaded
        ids (no SQL injection).
        """
        store = mem.store
        if store.get_by_id(token) is not None:
            return token, ""
        if len(token) < _MIN_SHORT_ID:
            return "", "unknown"
        existing = store.list_entries(limit=1000)
        matches = [e.memory_id for e in existing if e.memory_id.startswith(token)]
        if len(matches) == 1:
            return matches[0], ""
        return "", "ambiguous" if matches else "unknown"

    def _resolve_op_target(self, mem: MemoryServices, token: str) -> str | None:
        """Resolve a state-changing operation's target, writing M-03/M-04 on failure."""
        mid, status = self._resolve_id(mem, token)
        if status == "ambiguous":
            self._out.write(
                f"  [memory] M-04: ambiguous short ID (matches multiple): {token!r}"
            )
            return None
        if status == "unknown":
            self._out.write(f"  [memory] M-03: unknown memory ID: {token!r}")
            return None
        return mid

    def _registry(self) -> MaintenanceJobRegistry:
        """Return the single job registry the command path reaches (REQ-005).

        The handler holds no registry of its own: a per-handler registry would not see a run
        started from another mixin, so the one-writer-per-store guard would not be
        process-global.
        """
        return self._ctx.services_required.job_registry

    def _job_session_target(self) -> str:
        """Return the live session identity the run is attributed to (REQ-001)."""
        target = self._ctx.session.capture_target()
        return f"{target.session_id}:{target.generation}"

    def _register_run(self, operation: str) -> MaintenanceJob | None:
        """Record one destructive Memory run before anything is written.

        A second write job against `session.sqlite` is refused naming the running job, so the
        Memory path never takes the writer slot twice.
        """
        registry = self._registry()
        try:
            return registry.register(
                operation=operation,
                store=StoreTarget.SESSION,
                session_target=self._job_session_target(),
            )
        except JobConflictError as exc:
            self._out.write_error(f"job refused: {exc}")
            return None

    def _approve_and_report(self, job: MaintenanceJob) -> bool:
        """Enforce the level the registry declares for the operation, not the command line.

        The confirmation the handler obtained is recorded as the grant for this run, so the
        decision is bound to the run that requested it (REQ-003).
        """
        decision = self._registry().authorize(job, confirmed=bool(job.grants))
        if not decision.approved:
            self._out.write_error(f"job {job.job_id}: {decision.detail}")
        return decision.approved

    def _finish_and_report(
        self, job: MaintenanceJob, result: MemoryMaintenanceResult
    ) -> None:
        """Record the terminal outcome, then report the run by its job id and state (REQ-004)."""
        state = JobState.CANCELLED if result.interrupted else JobState.COMPLETED
        self._registry().finish(job, outcome="", verified=result.verified, state=state)
        self._out.write(f"  job {job.job_id} {job.state}")

    def memory_list(self, mem: MemoryServices, args: list[str]) -> None:
        """List entries by type with optional filtering."""
        options = _parse_list_options(self, args)
        if options is None:
            return

        if options.query:
            hits = mem.retriever.search(
                MemoryQuery(query=options.query, limit=200), branch=""
            )
            entries = [hit.entry for hit in hits]  # type: ignore[attr-defined]  # — hit is an EpisodicHit; display kept until the amem008 cutover
        elif options.memory_type:
            entries = mem.store.search_by_type(
                memory_type=options.memory_type, limit=200
            )
        else:
            sem = mem.store.search_by_type(memory_type="semantic", limit=200)
            epi = mem.store.search_by_type(memory_type="episodic", limit=200)
            entries = sem + epi

        entries = sorted(entries, key=lambda e: (not e.pinned, -e.importance))
        if options.pinned_only:
            entries = [e for e in entries if e.pinned]
        entries = entries[: options.limit]

        if not entries:
            self._out.write("  [memory] No entries found")
            return
        self._out.write(f"  {'ID':10}  {'Type':8}  {'Imp':4}  {'Pin':3}  Summary")
        self._out.write(f"  {'-' * 10}  {'-' * 8}  {'-' * 4}  {'-' * 3}  {'-' * 40}")
        for e in entries:
            pin_mark = "Y" if e.pinned else "-"
            summary = _summary_preview(e)
            self._out.write(
                f"  {e.memory_id[:8]:10}  {e.memory_type:8}  {e.importance:.2f}  {pin_mark:3}  {summary}",
            )

    def memory_search(self, mem: MemoryServices, args: list[str]) -> None:
        """FTS5 search across all entries."""
        branch = ""
        query_tokens: list[str] = []
        i = 0
        while i < len(args):
            if args[i] == "--branch" and i + 1 < len(args):
                branch = args[i + 1]
                i += 2
            else:
                query_tokens.append(args[i])
                i += 1
        if not query_tokens:
            self._out.write_validation_error("/memory search <query>")
            return
        query = " ".join(query_tokens)
        hits = mem.retriever.search(MemoryQuery(query=query, limit=10), branch=branch)
        if not hits:
            self._out.write(f"  [memory] No results for {query!r}")
            return
        self._out.write(f"  Results for {query!r}:")
        for hit in hits:
            e = hit.entry  # type: ignore[attr-defined]  # — hit is an EpisodicHit; display kept until the amem008 cutover
            summary = _summary_preview(e)
            self._out.write(
                f"    [{hit.score:+.3f}] {e.memory_type:8}  {e.memory_id[:12]}…  {summary}",
            )

    def memory_show(self, mem: MemoryServices, args: list[str]) -> None:
        """Show full content of one entry."""
        if not args:
            self._out.write_validation_error("/memory show <id>")
            return
        mid = args[0]
        entry = mem.store.get_by_id(mid)
        if entry is None:
            self._out.write(f"  [memory] Entry not found: {mid!r}")
            return
        self._out.write(f"  memory_id  : {entry.memory_id}")
        self._out.write(f"  type       : {entry.memory_type} / {entry.source_type}")
        self._out.write(
            f"  importance : {entry.importance:.2f}  pinned: {entry.pinned}"
        )
        self._out.write(
            f"  project    : {entry.project}  repo: {entry.repo}  branch: {entry.branch}",
        )
        self._out.write(f"  created_at : {entry.created_at}")
        self._out.write(f"  tags       : {entry.tags}")
        self._out.write(f"  summary    : {_display_text(entry.summary)}")
        self._out.write(f"  content:\n{_display_text(entry.content)}")

    def memory_pin(self, mem: MemoryServices, args: list[str], *, pin: bool) -> None:
        """Pin or unpin an entry."""
        if not args:
            cmd = "pin" if pin else "unpin"
            self._out.write_validation_error(f"/memory {cmd} <id>")
            return
        raw = args[0]
        mid, status = self._resolve_id(mem, raw)
        if status == "ambiguous":
            self._out.write(
                f"  [memory] M-04: ambiguous short ID (matches multiple): {raw!r}"
            )
            return
        if status == "unknown":
            self._out.write(f"  [memory] M-03: unknown memory ID: {raw!r}")
            return
        if pin:
            result = mem.store.pin(
                mid, max_pinned=self._ctx.cfg.memory.memory_max_pinned
            )
            if result.refused:
                max_pinned = self._ctx.cfg.memory.memory_max_pinned
                self._out.write(
                    f"  [memory] M-05: pin limit reached ({max_pinned}); "
                    f"cannot pin {mid!r}"
                )
                return
        else:
            result = mem.store.unpin(mid)
        action = "pinned" if pin else "unpinned"
        if result.count:
            self._out.write(f"  [memory] {action}: {mid}")
            _emit_memory_audit(
                self._ctx, MemoryOpResult(ok=True, memory_id=mid, action=action)
            )
        else:
            self._out.write(f"  [memory] Entry not found: {mid!r}")

    def _report_delete_dry_run(self, mem: MemoryServices, mid: str) -> None:
        """Report a dry run, which changes nothing and therefore records no job."""
        exists = mem.store.get_by_id(mid) is not None
        if exists:
            self._out.write(f"  [memory] (dry-run) would delete: {mid}")
        else:
            self._out.write(f"  [memory] (dry-run) Entry not found: {mid!r}")
        _emit_memory_audit(
            self._ctx,
            MemoryOpResult(ok=exists, memory_id=mid, action="deleted", dry_run=True),
        )

    async def memory_delete(self, mem: MemoryServices, args: list[str]) -> None:
        """Delete one entry as a tracked run the registry decides (REQ-003, REQ-006).

        The run is recorded before any write, and the confirmation the handler obtains through
        the request-bound input controller is recorded as the grant for that run: the registry
        is the authority that permits it, so a handler that never asked is refused. A dry run
        changes nothing, so there is no run to record.
        """
        dry_run = "--dry-run" in args
        ids = [a for a in args if not a.startswith("--")]
        if not ids:
            self._out.write_validation_error("/memory delete [--dry-run] <id>")
            return
        raw = ids[0]
        mid = self._resolve_op_target(mem, raw)
        if mid is None:
            return
        if dry_run:
            self._report_delete_dry_run(mem, mid)
            return

        job = self._register_run("delete")
        if job is None:
            return
        if not await _confirm(
            f"Delete memory {mid}? [y/N]: ", PromptKind.MEMORY_DELETE, mid, self._out
        ):
            self._out.write("  [memory] Cancelled: nothing was deleted")
            return
        self._registry().record_grant(job, "confirm")
        if not self._approve_and_report(job):
            return

        self._registry().start(job)
        result = mem.store.delete(mid, stop=job.stop_event)
        # The outcome is recorded on the job before the run is reported (REQ-004).
        self._finish_and_report(job, result)
        if result.count:
            self._out.write(f"  [memory] Deleted: {mid}")
        else:
            self._out.write(f"  [memory] Entry not found: {mid!r}")
        _emit_memory_audit(
            self._ctx,
            MemoryOpResult(
                ok=result.verified, memory_id=mid, action="deleted", job_id=job.job_id
            ),
        )

    def _emit_prune_events(self, result: MemoryMaintenanceResult) -> None:
        """Append one archive line per record the transaction committed."""
        for mid in result.ids:
            _emit_prune_event(mid)

    def _report_prune_dry_run(self, ctx: AgentContext, days: int, count: int) -> None:
        """Report a dry run, which changes nothing and therefore records no job."""
        self._out.write(
            f"  [memory] (dry-run) would prune {count} entries older than {days} days"
        )
        _emit_memory_audit(
            ctx,
            MemoryOpResult(
                ok=True, memory_id="", action="pruned", dry_run=True, count=count
            ),
        )

    async def memory_prune(
        self, mem: MemoryServices, ctx: AgentContext, args: list[str]
    ) -> None:
        """Delete entries older than N days as a tracked run the registry decides.

        The count the run reports is the count its own transaction deleted: the selection and
        the delete happen on one connection inside the store accessor, so a concurrent job
        cannot change the candidate set between a count read on a second connection and the
        write (REQ-008). A dry run changes nothing, so there is no run to record.
        """
        days = _parse_prune_days(self, args, ctx.cfg.memory.memory_retention_days)
        if days is None:
            return

        dry_run = "--dry-run" in args
        if dry_run:
            self._report_prune_dry_run(
                ctx, days, mem.store.prune(days, dry_run=True).count
            )
            return

        job = self._register_run("prune")
        if job is None:
            return
        candidates = mem.store.prune(days, dry_run=True).count
        if candidates == 0:
            self._out.write("  [memory] Nothing is prunable")
            return

        if not await _confirm(
            f"Delete {candidates} memories not updated for {days} days? [y/N]: ",
            PromptKind.MEMORY_PRUNE,
            f"prune:{days}d",
            self._out,
        ):
            self._out.write("  [memory] Cancelled: nothing was deleted")
            return
        self._registry().record_grant(job, "confirm")
        if not self._approve_and_report(job):
            return

        self._registry().start(job)
        result = mem.store.prune(days, stop=job.stop_event)
        # The outcome is recorded on the job before the run is reported (REQ-004).
        self._finish_and_report(job, result)
        if result.interrupted:
            # The transaction rolled back, so nothing was pruned and the run is not a success.
            _emit_memory_audit(
                ctx,
                MemoryOpResult(
                    ok=False, memory_id="", action="pruned", job_id=job.job_id
                ),
            )
            return
        # The append-only archive line follows the records the transaction committed.
        self._emit_prune_events(result)
        self._out.write_success(f"Pruned {result.count} entries older than {days} days")
        _emit_memory_audit(
            ctx,
            MemoryOpResult(
                ok=result.verified,
                memory_id="",
                action="pruned",
                count=result.count,
                job_id=job.job_id,
            ),
        )
