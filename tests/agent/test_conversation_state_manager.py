"""tests/agent/test_conversation_state_manager.py

Per-turn repository reference injection, the caller path in
`agent/conversation_state_manager.py` (REQ-003, REQ-005): the first turn builds the snapshot,
the per-turn counters are recorded on the copy the selector returns, and injected content does not
accumulate in history. The memory path's own degraded-state cases stay in
`tests/agent/test_memory_injection_recovery.py`, which is unchanged by this row.

The caller supplies no exact-token callback, so the selection stage fails closed and appends
nothing: the cases below assert the recorded counters and the empty history, not an appended
block. The appended-block shape (role, trusted source key, block prefix) is asserted in
`tests/agent/repository_context/test_framing.py` and the memory injection tests; the caller path
coverage returns when the caller supplies the callback, which is the open item in
`issues/20261204-153744_amem012_selector-exact-count-supply.md`.

The fixtures keep three sections with every query term carried by one of them, so the ranking
reaches the selection stage: a term carried by every section falls to the FTS5 idf zero floor,
contributes nothing, and is counted at the `no-match` stage instead, which would leave nothing
to inject. The zero-floor case itself is asserted in
`tests/agent/repository_context/test_selector.py`.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import pytest
from agent.context import ConversationState
from agent.conversation_state_manager import ConversationStateManager
from agent.repository_context import (
    RepositoryContextSnapshot,
    SnapshotSection,
    SnapshotSourceEntry,
)

pytestmark = pytest.mark.contract


def _config(*paths: str, enabled: bool = True) -> SimpleNamespace:
    """Return the ctx-shaped configuration the caller reads, with the given sources."""
    entries = [
        SimpleNamespace(
            path=path,
            required=False,
            authority="observed",
            max_chars=0,
        )
        for path in paths
    ]
    return SimpleNamespace(
        repository_context=SimpleNamespace(
            repository_context_enabled=enabled,
            repository_context_sources=entries,
            repository_context_max_files=0,
            repository_context_max_total_chars=0,
        ),
        llm=SimpleNamespace(context_token_limit=200),
    )


class _StubCtx:
    """A ctx stand-in with the read-only accessor AgentContext exposes (Decision D3)."""

    def __init__(self, cfg: SimpleNamespace) -> None:
        self.conv = ConversationState()
        self.session = SimpleNamespace(session_id="test-session")
        self.cfg = cfg
        self.services = SimpleNamespace(memory=None, repository_context=None)

    @property
    def services_required(self) -> SimpleNamespace:
        return self.services

    @property
    def repository_context(self) -> RepositoryContextSnapshot | None:
        return self.services.repository_context


def _manager(ctx: _StubCtx) -> ConversationStateManager:
    """Return a manager over the stub ctx, with no background tasks."""
    return ConversationStateManager(ctx, tasks=set(), on_discard=lambda task: None)


def _write_sections(tmp_path) -> None:
    """Write three sections: the query terms are carried by one of them, not by all three."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "note.md").write_text(
        "# Policy\n\nreference term alpha", encoding="utf-8"
    )
    (tmp_path / "docs" / "other.md").write_text(
        "# Other\n\nbeta gamma\n\n# Extra\n\ndelta epsilon", encoding="utf-8"
    )


class TestRepositoryReferenceInjection:
    """The caller's turn step: first-use build, the fail-closed fill, and the recorded
    counters."""

    @pytest.mark.asyncio
    async def test_first_turn_fails_closed_without_an_exact_count(
        self, tmp_path
    ) -> None:
        _write_sections(tmp_path)
        ctx = _StubCtx(_config("docs/note.md", "docs/other.md"))
        with patch(
            "agent.conversation_state_manager.resolve_repo_root", return_value=tmp_path
        ):
            await _manager(ctx).handle_memory_injection("reference term alpha")

        assert ctx.services.repository_context is not None
        stored = ctx.services.repository_context
        # Ranking still reaches the selection stage; only the fill fails closed, so the
        # candidate is counted and nothing is appended.
        assert stored.candidate_count == 1
        assert stored.selected_count == 0
        assert stored.exclusion_reasons == ("no-match:2", "exact-count-unavailable:1")
        assert ctx.conv.history == []

    @pytest.mark.asyncio
    async def test_counters_are_recorded_on_the_copy_not_the_held_snapshot(
        self,
    ) -> None:
        section = SnapshotSection(
            path="docs/note.md",
            heading="Policy",
            authority="observed",
            content="reference term alpha",
            content_hash="hash",
        )
        # Two sections that carry none of the query terms, so the matching one is a
        # candidate rather than a zero-floor section dropped at the `no-match` stage.
        others = (
            SnapshotSection(
                path="docs/other.md",
                heading="Other",
                authority="observed",
                content="beta gamma",
                content_hash="hash",
            ),
            SnapshotSection(
                path="docs/other.md",
                heading="Extra",
                authority="observed",
                content="delta epsilon",
                content_hash="hash",
            ),
        )
        held = RepositoryContextSnapshot(
            sources=(
                SnapshotSourceEntry(
                    path="docs/note.md",
                    authority="observed",
                    content="reference term alpha",
                    content_hash="hash",
                ),
                SnapshotSourceEntry(
                    path="docs/other.md",
                    authority="observed",
                    content="beta gamma",
                    content_hash="hash",
                ),
            ),
            sections=(section, *others),
            source_count=2,
            aggregate_size=42,
        )
        ctx = _StubCtx(_config("docs/note.md", "docs/other.md"))
        ctx.services.repository_context = held
        await _manager(ctx).handle_memory_injection("reference term alpha")

        stored = ctx.services.repository_context
        assert stored is not held
        assert stored.candidate_count == 1
        # The fill fails closed on this caller path, so no section is selected and nothing
        # is appended; the copy still carries what ranking produced.
        assert stored.selected_count == 0
        assert stored.exclusion_reasons == ("no-match:2", "exact-count-unavailable:1")
        assert held.candidate_count == 0
        assert held.selected_count == 0
        assert held.exclusion_reasons == ()
        assert ctx.conv.history == []

    @pytest.mark.asyncio
    async def test_nothing_accumulates_across_turns_while_the_fill_fails_closed(
        self, tmp_path
    ) -> None:
        _write_sections(tmp_path)
        ctx = _StubCtx(_config("docs/note.md", "docs/other.md"))
        manager = _manager(ctx)
        with patch(
            "agent.conversation_state_manager.resolve_repo_root", return_value=tmp_path
        ):
            await manager.handle_memory_injection("reference term alpha")
            manager.clear_previous_turn_ephemeral_messages()
            await manager.handle_memory_injection("reference term alpha")

        assert len(ctx.conv.history) == 0
        assert ctx.services.repository_context.selected_count == 0
        assert ctx.services.repository_context.candidate_count == 1

    @pytest.mark.asyncio
    async def test_disabled_section_appends_nothing(self, tmp_path) -> None:
        ctx = _StubCtx(_config("docs/note.md", enabled=False))
        with patch(
            "agent.conversation_state_manager.resolve_repo_root", return_value=tmp_path
        ):
            await _manager(ctx).handle_memory_injection("reference term alpha")
        assert ctx.services.repository_context is None
        assert len(ctx.conv.history) == 0

    @pytest.mark.asyncio
    async def test_unconfigured_budget_appends_nothing(self, tmp_path) -> None:
        cfg = _config("docs/note.md")
        cfg.llm.context_token_limit = 0
        ctx = _StubCtx(cfg)
        with patch(
            "agent.conversation_state_manager.resolve_repo_root", return_value=tmp_path
        ):
            await _manager(ctx).handle_memory_injection("reference term alpha")
        assert ctx.services.repository_context is None
        assert len(ctx.conv.history) == 0

    @pytest.mark.asyncio
    async def test_rejected_candidate_appends_nothing_and_keeps_the_memory_flag(
        self, tmp_path
    ) -> None:
        (tmp_path / "docs").mkdir()
        (tmp_path / "docs" / "note.csv").write_text("a,b,c", encoding="utf-8")
        ctx = _StubCtx(_config("docs/note.csv"))
        with patch(
            "agent.conversation_state_manager.resolve_repo_root", return_value=tmp_path
        ):
            await _manager(ctx).handle_memory_injection("reference term alpha")

        assert ctx.conv.memory_disabled is False
        assert ctx.services.repository_context is None
        assert len(ctx.conv.history) == 0
