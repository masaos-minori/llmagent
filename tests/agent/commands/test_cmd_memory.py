"""tests/test_cmd_memory.py
Tests for _MemoryMixin._cmd_memory() dispatch: no-args→status, disabled→M-02,
removed-subcommand rejection, reindex routing, and the postcondition before the success line.
"""

from __future__ import annotations

import inspect
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from agent.memory.enums import MemoryType
from agent.memory.models import MemoryImportResult
from agent.memory.types import MemoryEntry, SourceType
from agent.services.maintenance_jobs import (
    ApprovalLevel,
    JobState,
    MaintenanceJobRegistry,
)
from agent.session import SessionTarget

from tests.agent._config_test_defaults import MIN_DB_CONFIG

# Backing dir for rebuild backup writes in unit tests.
_TMP_JSONL_DIR = tempfile.mkdtemp(prefix="mem-cmd-test-jsonl-")


class _MockRebuildOps:
    """Minimal mock of MemoryRebuildOps that delegates to the real implementation."""

    def __init__(self, out, ctx):
        self._out = out
        self._ctx = ctx
        self.reindex_calls: list[tuple[object, list]] = []
        self.results: list[object] = []

    async def rebuild(self, mem, sub_tokens=None):
        from agent.commands.memory_rebuild_ops import MemoryRebuildOps

        # The real implementation runs against the same context the command path uses,
        # so the registry the run records on is the one the fixture owns.
        ops = MemoryRebuildOps(self._ctx, self._out)
        result = await ops.rebuild(mem, sub_tokens)
        self.results.append(result)
        return result

    async def reindex(self, mem, sub_tokens=None):
        self.reindex_calls.append((mem, list(sub_tokens or [])))


class _MockDataOps:
    """Minimal mock of MemoryDataOps."""

    def __init__(self, out):
        self._out = out
        self.awaited: list[tuple[str, list[str]]] = []

    def memory_list(self, mem, sub_tokens=None):
        pass

    def memory_search(self, mem, sub_tokens=None):
        pass

    def memory_show(self, mem, sub_tokens=None):
        pass

    def memory_pin(self, mem, sub_tokens=None, pin=None):
        pass

    async def memory_delete(self, mem, sub_tokens=None):
        self.awaited.append(("delete", list(sub_tokens or [])))

    async def memory_prune(self, mem, ctx, sub_tokens=None):
        self.awaited.append(("prune", list(sub_tokens or [])))


def _make_mixin():
    """Return a _MemoryMixin instance with minimal stubs."""
    from agent.commands.cmd_memory import _MemoryMixin

    ctx = SimpleNamespace(
        cfg=SimpleNamespace(
            # The command receives the typed configuration from the process that owns
            # the file; the fixture supplies it directly instead of reading a config file.
            db=MIN_DB_CONFIG,
            memory=SimpleNamespace(
                memory_embed_enabled=True,
                memory_max_pinned=10,
                memory_jsonl_dir=_TMP_JSONL_DIR,
                memory_retention_days=90,
            ),
        ),
        services=SimpleNamespace(
            audit_logger=None,
            memory=_make_memory_store(),
            # The single registry instance the command path reaches, as AppServices does.
            job_registry=MaintenanceJobRegistry(),
        ),
        stats=SimpleNamespace(stat_memory_consistency_failures=0),
        session=SimpleNamespace(
            capture_target=lambda: SessionTarget(session_id=1, generation=1)
        ),
    )
    # Alias for AgentContext.services_required property; the fixture owns one registry.
    ctx.services_required = ctx.services
    messages: list[str] = []
    out = SimpleNamespace(
        write=lambda msg: messages.append(msg),
        write_error=lambda msg: messages.append(msg),
        write_success=lambda msg: messages.append(msg),
        write_validation_error=lambda msg: messages.append(msg),
        write_table=lambda header, rows: messages.append(
            "TABLE:" + " | ".join(str(r) for r in rows)
        ),
    )

    class _ConcreteMemoryMixin(_MemoryMixin):
        pass

    mixin = _ConcreteMemoryMixin.__new__(_ConcreteMemoryMixin)
    mixin._ctx = ctx
    mixin._out = out
    mixin._rebuild_ops = _MockRebuildOps(out, ctx)
    mixin._data_ops = _MockDataOps(out)
    return mixin, messages


def _import_result(jsonl_count: int, inserted: int) -> MemoryImportResult:
    """The outcome the import path reports for one run (row 16's result shape)."""
    return MemoryImportResult(jsonl_count=jsonl_count, inserted=inserted, verified=True)


def _entry(memory_id: str) -> MemoryEntry:
    """One stored memory, as the backup writer receives it from the store."""
    return MemoryEntry(
        memory_id=memory_id,
        memory_type=MemoryType.SEMANTIC,
        source_type=SourceType.CONVERSATION,
        session_id=1,
        turn_id="t1",
        project="p",
        repo="r",
        branch="b",
        content="c",
        summary="s",
    )


def _make_memory_store():
    """Return a mock MemoryStore with import_from_jsonl stub."""
    store = SimpleNamespace()

    def _import(jsonl_store, dry_run=False):
        if dry_run:
            return _import_result(5, 0)
        return _import_result(5, 5)

    store.import_from_jsonl = _import
    store.check_consistency = lambda: SimpleNamespace(memories=3, fts=3, vec=0)
    # Entries whose ids all exist in the archive below (SQLite-only count is 0).
    store.list_entries = lambda limit=50: [_entry("m1"), _entry("m2")]

    # Mock the JSONL ingestion layer
    jsonl = SimpleNamespace(
        count_all=lambda: 5,
        iter_records=lambda: [
            ("memory", {"memory_id": "m1"}),
            ("memory", {"memory_id": "m2"}),
        ],
    )
    ingestion = SimpleNamespace(_jsonl=jsonl)

    mem = SimpleNamespace(
        store=store,
        ingestion=ingestion,
    )
    return mem


class TestMemoryRebuild:
    async def test_memory_rebuild_dry_run_mentions_archive(self):
        """Dry-run rebuild output should reference JSONL archive."""
        mixin, messages = _make_mixin()
        mem = _make_memory_store()
        mixin._ctx.services_required.memory = mem

        with patch(
            "agent.commands.memory_rebuild_ops.import_from_jsonl",
            return_value=_import_result(5, 0),
        ):
            await mixin._cmd_memory("rebuild --dry-run")

        assert any("archive" in msg.lower() for msg in messages), (
            f"Dry-run output should mention 'archive', got: {messages}"
        )

    async def test_memory_rebuild_actual_mentions_archive(self):
        """Actual rebuild output should reference JSONL archive."""
        mixin, messages = _make_mixin()
        mem = _make_memory_store()
        mixin._ctx.services_required.memory = mem

        with patch(
            "agent.commands.memory_rebuild_ops.import_from_jsonl",
            return_value=_import_result(5, 5),
        ):
            await mixin._cmd_memory("rebuild --confirm")

        assert any("archive" in msg.lower() for msg in messages), (
            f"Rebuild output should mention 'archive', got: {messages}"
        )


class TestMemoryDispatch:
    """No-args→status, disabled→M-02, removed-subcommand rejection, reindex routing."""

    async def test_no_args_runs_status(self):
        """A bare /memory runs status (not help)."""
        mixin, messages = _make_mixin()
        # Provide a mem whose embed_client is absent so status takes the
        # enabled-but-no-client branch (distinct from the disabled/help paths).
        mixin._ctx.services_required.memory = SimpleNamespace(
            retriever=SimpleNamespace(
                embed_client=None, fts_fallback_count=0, last_retrieval_mode=""
            ),
            # Status reads the pinned figure and the consistency counts through the store
            # accessor (row 8, row 18), so the stand-in supplies them rather than a
            # connection.
            store=SimpleNamespace(
                pinned_count=lambda: 0,
                check_consistency=lambda: SimpleNamespace(memories=0, fts=0, vec=0),
            ),
            get_stats=lambda: {
                "total": 0,
                "semantic": 0,
                "episodic": 0,
                "by_source": {},
            },
            get_activation_mode=lambda: "",
        )

        await mixin._cmd_memory("")

        joined = " ".join(messages)
        assert "embed_client not available" in joined, (
            f"Expected status output, got: {messages}"
        )

    async def test_disabled_non_status_writes_m02(self):
        """With the layer disabled, a non-status subcommand prints M-02 and changes nothing."""
        mixin, messages = _make_mixin()
        mixin._ctx.services_required.memory = None  # type: ignore[attr-defined] — ctx is a SimpleNamespace stub; memory assigned dynamically

        await mixin._cmd_memory("list")

        joined = " ".join(messages)
        assert "M-02" in joined, f"Expected M-02, got: {messages}"

    async def test_status_runs_even_when_disabled(self):
        """status remains reachable when the layer is disabled."""
        mixin, messages = _make_mixin()
        mixin._ctx.services_required.memory = None  # type: ignore[attr-defined] — ctx is a SimpleNamespace stub; memory assigned dynamically

        await mixin._cmd_memory("status")

        assert any("disabled" in m.lower() for m in messages), (
            f"status should report disabled, got: {messages}"
        )

    async def test_removed_subcommand_raises(self):
        """A removed subcommand raises UnknownSubcommandError over the reduced set."""
        from agent.commands.exceptions import UnknownSubcommandError

        mixin, messages = _make_mixin()
        mem = _make_memory_store()
        mixin._ctx.services_required.memory = mem

        with pytest.raises(UnknownSubcommandError) as exc_info:
            await mixin._cmd_memory("search")

        assert exc_info.value.sub == "search"
        for kept in ("list", "delete", "pin", "unpin", "prune", "reindex", "rebuild"):
            assert kept in exc_info.value.valid, (
                f"{kept} should remain a valid subcommand"
            )
        assert "search" not in exc_info.value.valid

    async def test_reindex_routes_to_rebuild_ops(self):
        """reindex routes to MemoryRebuildOps.reindex with the sub tokens."""
        mixin, messages = _make_mixin()
        mem = _make_memory_store()
        mixin._ctx.services_required.memory = mem

        await mixin._cmd_memory("reindex --fts")

        assert mixin._rebuild_ops.reindex_calls == [(mem, ["--fts"])], (
            f"reindex should route to rebuild_ops.reindex, got: {mixin._rebuild_ops.reindex_calls}"
        )


class TestAsyncHandlersAreAwaited:
    async def test_delete_and_prune_coroutines_are_awaited(self):
        mixin, _messages = _make_mixin()
        await mixin._cmd_memory("delete abc123")
        await mixin._cmd_memory("prune --days 7")
        assert mixin._data_ops.awaited == [
            ("delete", ["abc123"]),
            ("prune", ["--days", "7"]),
        ]

    async def test_sync_handlers_still_work_without_awaiting(self):
        mixin, _messages = _make_mixin()
        await mixin._cmd_memory("list")
        assert mixin._data_ops.awaited == []

    def test_cmd_memory_is_a_coroutine_function_matching_its_command_def(self):
        import inspect

        from agent.commands.cmd_memory import _MemoryMixin
        from agent.commands.command_defs_list import _COMMANDS

        memory = next(c for c in _COMMANDS if c.name == "/memory")
        assert memory.is_async is True
        assert inspect.iscoroutinefunction(_MemoryMixin._cmd_memory)


class TestMemoryRunsAsTrackedJobs:
    """The run is recorded as a job and reported through its job id (REQ-001, REQ-003).

    The fixture owns one registry instance and the command path reaches it, as the
    factory-built process does; the flag forms are asserted as recorded grants rather than
    as the authority that permits the run, and the reported outcome is the postcondition's
    result rather than a success line.
    """

    async def test_run_records_a_job_and_reports_the_job_id_and_state(self):
        mixin, messages = _make_mixin()
        mem = _make_memory_store()
        mixin._ctx.services_required.memory = mem
        registry = mixin._ctx.services_required.job_registry

        with patch(
            "agent.commands.memory_rebuild_ops.import_from_jsonl",
            return_value=_import_result(5, 5),
        ):
            await mixin._cmd_memory("rebuild --confirm")

        result = mixin._rebuild_ops.results[0]
        job = registry.lookup(result.job_id)
        assert job is not None
        assert job.operation == "rebuild"
        assert job.session_target == "1:1"
        assert job.grants == ["confirm"]
        assert registry.grant(result.job_id).approved is True
        assert job.state is JobState.COMPLETED
        assert any(f"job {result.job_id} {job.state}" in msg for msg in messages)

    async def test_run_with_no_recorded_grant_is_refused_by_the_approval_level(self):
        mixin, messages = _make_mixin()
        mem = _make_memory_store()
        mixin._ctx.services_required.memory = mem
        registry = mixin._ctx.services_required.job_registry

        with patch(
            "agent.commands.memory_rebuild_ops.import_from_jsonl",
            return_value=_import_result(5, 0),
        ):
            await mixin._cmd_memory("rebuild")

        result = mixin._rebuild_ops.results[0]
        decision = registry.grant(result.job_id)
        assert decision is not None
        assert decision.level is ApprovalLevel.CONFIRM
        assert decision.approved is False
        assert result.dry_run is True
        assert any(f"job {result.job_id}" in msg for msg in messages)

    async def test_handlers_are_async_so_the_run_can_be_tracked(self):
        from agent.commands.memory_rebuild_ops import MemoryRebuildOps

        assert inspect.iscoroutinefunction(MemoryRebuildOps.rebuild)
        assert inspect.iscoroutinefunction(MemoryRebuildOps.reindex)

    async def test_loss_message_names_the_job_the_run_was_recorded_on(self):
        mixin, messages = _make_mixin()
        mem = _make_memory_store()
        mixin._ctx.services_required.memory = mem
        registry = mixin._ctx.services_required.job_registry

        def _import(*args, **kwargs):
            raise ValueError("backup without allow_loss: memories would be lost")

        with patch(
            "agent.commands.memory_rebuild_ops.import_from_jsonl", side_effect=_import
        ):
            await mixin._cmd_memory("rebuild --confirm")

        result = mixin._rebuild_ops.results[0]
        assert "allow_loss" in str(result.error)
        assert any(f"job {result.job_id}" in msg for msg in messages)
        assert registry.lookup(result.job_id).state is JobState.FAILED

    async def test_postcondition_runs_before_the_success_line(self):
        """The check result is the run's outcome; success follows only a verified run."""
        mixin, messages = _make_mixin()
        mem = _make_memory_store()
        # The fixture's context has embedding enabled, so the check requires the vec rows too.
        mem.store.check_consistency = lambda: SimpleNamespace(
            memories=3, fts=3, vec=3, jsonl=3
        )
        mixin._ctx.services_required.memory = mem

        with patch(
            "agent.commands.memory_rebuild_ops.import_from_jsonl",
            return_value=_import_result(5, 5),
        ):
            await mixin._cmd_memory("rebuild --confirm")

        result = mixin._rebuild_ops.results[0]
        assert result.verified is True
        table_at = next(i for i, msg in enumerate(messages) if "Consistent" in msg)
        success_at = next(i for i, msg in enumerate(messages) if "Imported" in msg)
        assert table_at < success_at

    async def test_unverified_postcondition_is_reported_instead_of_success(self):
        """A run the postcondition did not confirm reports the check, never a success line."""
        mixin, messages = _make_mixin()
        mem = _make_memory_store()
        mem.store.check_consistency = lambda: SimpleNamespace(
            memories=3, fts=1, vec=0, jsonl=3
        )
        mixin._ctx.services_required.memory = mem
        registry = mixin._ctx.services_required.job_registry

        with patch(
            "agent.commands.memory_rebuild_ops.import_from_jsonl",
            return_value=_import_result(5, 5),
        ):
            await mixin._cmd_memory("rebuild --confirm")

        result = mixin._rebuild_ops.results[0]
        assert result.verified is False
        assert not any("Imported" in msg for msg in messages)
        assert "NO" in " ".join(messages)
        job = registry.lookup(result.job_id)
        assert job is not None
        assert job.verified is False

    async def test_repair_guidance_names_the_registered_commands(self):
        from agent.commands.memory_rebuild_ops import MemoryRebuildOps

        mixin, messages = _make_mixin()
        mem = _make_memory_store()
        mem.store.check_consistency = lambda: SimpleNamespace(
            memories=3, fts=2, vec=1, jsonl=3
        )
        ops = MemoryRebuildOps(mixin._ctx, mixin._out)
        ops.check_consistency(mem)

        joined = " ".join(messages)
        assert "/memory reindex --fts" in joined, f"got: {messages}"
        assert "/memory reindex --vec" in joined, f"got: {messages}"
        assert "rebuild-fts" not in joined
        assert "rebuild-vec" not in joined
