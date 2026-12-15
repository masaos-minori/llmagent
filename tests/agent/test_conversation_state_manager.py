"""tests/agent/test_conversation_state_manager.py

Per-turn repository reference injection, the caller path in
`agent/conversation_state_manager.py` (REQ-003, REQ-005): the first turn builds the snapshot,
the per-turn counters are recorded on the copy the selector returns, and injected content does not
accumulate in history.

The caller measures each candidate section once with the exact tokenizer and hands the
selection stage a read-only lookup (REQ-001), so a turn with an available tokenizer decides
on exact counts and appends the framed block. The fail-closed cases assert the recorded
counters and the empty history when no count can be measured: an empty `tokenize_url`, an
unavailable client, or a tokenizer that raises (REQ-004). The appended-block shape for the
caller path (role, trusted source key, block prefix, no accumulation across turns) is
asserted here, and the block content shape is asserted in
`tests/agent/repository_context/test_framing.py`.

Requirement citation: `issues/done/20261204-154038_amem012_selector-exact-count-supply.md`.

The fixtures keep three sections with every query term carried by one of them, so the ranking
reaches the selection stage: a term carried by every section falls to the FTS5 idf zero floor,
contributes nothing, and is counted at the `no-match` stage instead, which would leave nothing
to inject. The zero-floor case itself is asserted in
`tests/agent/repository_context/test_selector.py`.
"""

from __future__ import annotations

import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from agent.context import ConversationState
from agent.context_budget import REDUCTION_ORDER, BudgetCategory
from agent.conversation_state_manager import ConversationStateManager
from agent.llm_turn_runner import LLMTurnRunner
from agent.memory.models import MemorySnippet
from agent.memory.snippet_filter import build_memory_block
from agent.repository_context import (
    BLOCK_END,
    BLOCK_START,
    RepositoryContextSnapshot,
    SnapshotSection,
    SnapshotSourceEntry,
)
from shared.token_counter import TokenizerUnavailableError
from shared.types import LLMMessage

pytestmark = pytest.mark.contract


def _config(
    *paths: str, enabled: bool = True, tokenize_url: str = ""
) -> SimpleNamespace:
    """Return the ctx-shaped configuration the caller reads, with the given sources.

    `tokenize_url` keeps the unconfigured default so the fail-closed cases read an empty
    path; the supplied-lookup cases pass a configured one.
    """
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
        llm=SimpleNamespace(context_token_limit=200, tokenize_url=tokenize_url),
    )


class _StubCtx:
    """A ctx stand-in with the read-only accessor AgentContext exposes (Decision D3)."""

    def __init__(
        self,
        cfg: SimpleNamespace,
        http: object | None = None,
        memory: object | None = None,
    ) -> None:
        self.conv = ConversationState()
        self.session = SimpleNamespace(session_id="test-session")
        self.cfg = cfg
        self.services = SimpleNamespace(
            repository_context=None, http=http, memory=memory
        )

    @property
    def services_required(self) -> SimpleNamespace:
        return self.services

    @property
    def repository_context(self) -> RepositoryContextSnapshot | None:
        return self.services.repository_context


class _TokenizerStub:
    """Stand-in for `get_exact_token_count` as the caller patches it (REQ-001).

    Records the content of every call, so a case can count the requests, and returns the
    count it is configured with rather than a length estimate. `raises` reproduces the
    fail-closed condition.
    """

    def __init__(self, *, count: int | None = None, raises: bool = False) -> None:
        self.contents: list[str] = []
        self._count = count
        self._raises = raises

    async def __call__(
        self,
        payload: str,
        tokenize_url: str,
        http: object,
        timeout: float = 3.0,
        *,
        reason: str,
        category_count: int | None = None,
    ) -> int:
        self.contents.append(payload)
        if self._raises:
            raise TokenizerUnavailableError(reason, category_count=category_count)
        return self._count if self._count is not None else len(payload.split())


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
    async def test_rejected_candidate_appends_nothing(self, tmp_path) -> None:
        (tmp_path / "docs").mkdir()
        (tmp_path / "docs" / "note.csv").write_text("a,b,c", encoding="utf-8")
        ctx = _StubCtx(_config("docs/note.csv"))
        with patch(
            "agent.conversation_state_manager.resolve_repo_root", return_value=tmp_path
        ):
            await _manager(ctx).handle_memory_injection("reference term alpha")
        assert ctx.services.repository_context is None
        assert len(ctx.conv.history) == 0


class TestEpisodicMemoryInjection:
    """The per-turn episodic step: it appends the framed block, attributes it to the
    Episodic Memory category, and contains a failure as a one-shot degraded state."""

    @staticmethod
    def _memory(*texts: str) -> SimpleNamespace:
        snippets = [MemorySnippet(text=t, source="episodic") for t in texts]
        return SimpleNamespace(on_user_prompt=AsyncMock(return_value=snippets))

    @staticmethod
    def _ctx(memory: object | None) -> _StubCtx:
        return _StubCtx(_config(enabled=False), memory=memory)

    @pytest.mark.asyncio
    async def test_appends_the_framed_block_attributed_to_episodic_memory(
        self,
    ) -> None:
        memory = self._memory("fix the build", "rerun the gate")
        ctx = self._ctx(memory)
        appended: list[tuple[LLMMessage, str]] = []
        original = ctx.conv.append_message

        async def record(msg: LLMMessage, *, source: str = "") -> None:
            appended.append((msg, source))
            await original(msg, source=source)

        ctx.conv.append_message = record

        await _manager(ctx).handle_memory_injection("how do I fix the build")

        memory.on_user_prompt.assert_awaited_once_with(
            query="how do I fix the build", session_id="test-session"
        )
        ((msg, source),) = appended
        assert source == "memory_injection"
        assert msg["role"] == "system"
        assert msg["_memory_injected"] is True
        assert msg["content"] == build_memory_block(["fix the build", "rerun the gate"])
        category = LLMTurnRunner._message_category(msg, 0, 99)
        assert category is BudgetCategory.EPISODIC_MEMORY

    @pytest.mark.asyncio
    async def test_nothing_is_appended_without_memory_or_snippets(self) -> None:
        absent = self._ctx(None)
        await _manager(absent).handle_memory_injection("q")
        assert absent.conv.history == []

        empty = self._ctx(self._memory())
        await _manager(empty).handle_memory_injection("q")
        assert empty.conv.history == []
        assert empty.conv.memory_disabled is False

    @pytest.mark.asyncio
    async def test_the_memory_block_precedes_the_repository_block(self) -> None:
        ctx = self._ctx(self._memory("a note"))
        manager = _manager(ctx)

        async def reference(line: str) -> None:
            await ctx.conv.append_message(
                {"role": "system", "content": "repo", "_memory_injected": True},
                source="memory_injection",
            )

        manager._inject_repository_reference = reference  # type: ignore[method-assign] — test double for the second half of the hook

        await manager.handle_memory_injection("q")

        contents = [m["content"] for m in ctx.conv.history]
        assert contents[0].startswith("--- USER MEMORY ---")
        assert contents[1] == "repo"

    def test_the_budget_stage_reduces_memory_before_repository_context(self) -> None:
        order = [entry.category for entry in REDUCTION_ORDER]
        assert order.index(BudgetCategory.EPISODIC_MEMORY) < order.index(
            BudgetCategory.REPOSITORY_CONTEXT
        )

    @pytest.mark.asyncio
    async def test_a_failure_degrades_once_and_recovery_clears_the_state(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        memory = SimpleNamespace(
            on_user_prompt=AsyncMock(side_effect=RuntimeError("embed down"))
        )
        ctx = self._ctx(memory)
        manager = _manager(ctx)

        with caplog.at_level(logging.DEBUG, logger="agent.conversation_state_manager"):
            await manager.handle_memory_injection("q")
            assert ctx.conv.memory_disabled is True
            # The REPL, not this step, shows the one-shot notice and sets the flag.
            assert ctx.conv.memory_warning_shown is False
            ctx.conv.memory_warning_shown = True
            first = [r for r in caplog.records if r.levelno == logging.WARNING]
            assert len(first) == 1

            await manager.handle_memory_injection("q")
            warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
            assert len(warnings) == 1  # the persisting failure logs at debug only

            memory.on_user_prompt.side_effect = None
            memory.on_user_prompt.return_value = []
            await manager.handle_memory_injection("q")

        assert ctx.conv.memory_disabled is False
        assert ctx.conv.memory_warning_shown is False
        assert "recovered" in caplog.records[-1].getMessage()
        assert ctx.conv.history == []


class TestCallerSupplyPath:
    """The caller measures each candidate once and hands the stage a read-only lookup
    (REQ-001, REQ-005)."""

    _TOKENIZE_URL = "http://test/tokenize"
    _QUERY = "reference term alpha"

    @pytest.mark.asyncio
    async def test_one_request_per_candidate_appends_the_block(self, tmp_path) -> None:
        _write_sections(tmp_path)
        ctx = _StubCtx(
            _config("docs/note.md", "docs/other.md", tokenize_url=self._TOKENIZE_URL),
            http=object(),
        )
        stub = _TokenizerStub()
        with (
            patch(
                "agent.conversation_state_manager.resolve_repo_root",
                return_value=tmp_path,
            ),
            patch("agent.conversation_state_manager.get_exact_token_count", stub),
        ):
            await _manager(ctx).handle_memory_injection(self._QUERY)

        # One request per candidate section, and the candidate is the only ranked one.
        stored = ctx.services.repository_context
        assert stub.contents == [stored.sections[0].content]
        assert stored.candidate_count == 1
        assert stored.selected_count == 1
        assert stored.exclusion_reasons == ("no-match:2",)
        assert len(ctx.conv.history) == 1

    @pytest.mark.asyncio
    async def test_the_stage_decides_on_the_measured_count_not_an_estimate(
        self, tmp_path
    ) -> None:
        # The stub reports a count larger than the budget for a three-word content, so the
        # `budget` drop can only come from the supplied lookup: the stage measures nothing
        # of its own and the length estimate would have fit inside the budget (REQ-001).
        _write_sections(tmp_path)
        ctx = _StubCtx(
            _config("docs/note.md", "docs/other.md", tokenize_url=self._TOKENIZE_URL),
            http=object(),
        )
        stub = _TokenizerStub(count=300)
        with (
            patch(
                "agent.conversation_state_manager.resolve_repo_root",
                return_value=tmp_path,
            ),
            patch("agent.conversation_state_manager.get_exact_token_count", stub),
        ):
            await _manager(ctx).handle_memory_injection(self._QUERY)

        stored = ctx.services.repository_context
        assert stub.contents == [stored.sections[0].content]
        assert stored.candidate_count == 1
        assert stored.selected_count == 0
        assert stored.exclusion_reasons == ("no-match:2", "budget:1")
        assert len(ctx.conv.history) == 0

    @pytest.mark.asyncio
    async def test_empty_tokenize_url_requests_nothing_and_fails_closed(
        self, tmp_path
    ) -> None:
        _write_sections(tmp_path)
        ctx = _StubCtx(_config("docs/note.md", "docs/other.md"), http=object())
        stub = _TokenizerStub()
        with (
            patch(
                "agent.conversation_state_manager.resolve_repo_root",
                return_value=tmp_path,
            ),
            patch("agent.conversation_state_manager.get_exact_token_count", stub),
        ):
            await _manager(ctx).handle_memory_injection(self._QUERY)

        assert stub.contents == []
        stored = ctx.services.repository_context
        assert stored.exclusion_reasons == ("no-match:2", "exact-count-unavailable:1")
        assert len(ctx.conv.history) == 0

    @pytest.mark.asyncio
    async def test_unavailable_client_requests_nothing_and_fails_closed(
        self, tmp_path
    ) -> None:
        _write_sections(tmp_path)
        ctx = _StubCtx(
            _config("docs/note.md", "docs/other.md", tokenize_url=self._TOKENIZE_URL),
            http=None,
        )
        stub = _TokenizerStub()
        with (
            patch(
                "agent.conversation_state_manager.resolve_repo_root",
                return_value=tmp_path,
            ),
            patch("agent.conversation_state_manager.get_exact_token_count", stub),
        ):
            await _manager(ctx).handle_memory_injection(self._QUERY)

        assert stub.contents == []
        stored = ctx.services.repository_context
        assert stored.exclusion_reasons == ("no-match:2", "exact-count-unavailable:1")
        assert len(ctx.conv.history) == 0

    @pytest.mark.asyncio
    async def test_raising_tokenizer_fails_closed_and_appends_nothing(
        self, tmp_path
    ) -> None:
        _write_sections(tmp_path)
        ctx = _StubCtx(
            _config("docs/note.md", "docs/other.md", tokenize_url=self._TOKENIZE_URL),
            http=object(),
        )
        stub = _TokenizerStub(raises=True)
        with (
            patch(
                "agent.conversation_state_manager.resolve_repo_root",
                return_value=tmp_path,
            ),
            patch("agent.conversation_state_manager.get_exact_token_count", stub),
        ):
            await _manager(ctx).handle_memory_injection(self._QUERY)

        # The attempt is recorded, but no count reaches the stage, so it names itself.
        stored = ctx.services.repository_context
        assert stub.contents == [stored.sections[0].content]
        assert stored.selected_count == 0
        assert stored.exclusion_reasons == ("no-match:2", "exact-count-unavailable:1")
        assert len(ctx.conv.history) == 0

    @pytest.mark.asyncio
    async def test_appended_block_shape_and_no_accumulation(self, tmp_path) -> None:
        _write_sections(tmp_path)
        ctx = _StubCtx(
            _config("docs/note.md", "docs/other.md", tokenize_url=self._TOKENIZE_URL),
            http=object(),
        )
        stub = _TokenizerStub()
        appended: list[tuple[LLMMessage, str]] = []
        original = ctx.conv.append_message

        async def record(msg: LLMMessage, *, source: str = "") -> None:
            appended.append((msg, source))
            await original(msg, source=source)

        ctx.conv.append_message = record
        manager = _manager(ctx)
        with (
            patch(
                "agent.conversation_state_manager.resolve_repo_root",
                return_value=tmp_path,
            ),
            patch("agent.conversation_state_manager.get_exact_token_count", stub),
        ):
            await manager.handle_memory_injection(self._QUERY)
            assert len(appended) == 1
            msg, source = appended[0]
            assert msg["role"] == "system"
            assert source == "memory_injection"
            assert msg["content"].startswith(BLOCK_START)
            # The previous turn's injected block is cleared before the next turn, so the
            # second turn appends one block rather than two.
            manager.clear_previous_turn_ephemeral_messages()
            await manager.handle_memory_injection(self._QUERY)

        assert len(appended) == 2
        assert len(ctx.conv.history) == 1

    @pytest.mark.asyncio
    async def test_one_turn_records_counters_on_the_copy_it_returns(self) -> None:
        # A held snapshot keeps the turn on the caller path with no file reads, so the
        # counters are the ones the supplied lookup let the stage decide on (Decision D3).
        section = SnapshotSection(
            path="docs/note.md",
            heading="Policy",
            authority="observed",
            content="reference term alpha",
            content_hash="hash",
        )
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
        ctx = _StubCtx(
            _config("docs/note.md", "docs/other.md", tokenize_url=self._TOKENIZE_URL),
            http=object(),
        )
        ctx.services.repository_context = held
        stub = _TokenizerStub()
        with patch("agent.conversation_state_manager.get_exact_token_count", stub):
            await _manager(ctx).handle_memory_injection(self._QUERY)

        assert stub.contents == ["reference term alpha"]
        stored = ctx.services.repository_context
        assert stored is not held
        assert stored.candidate_count == 1
        assert stored.selected_count == 1
        assert stored.exclusion_reasons == ("no-match:2",)
        assert held.candidate_count == 0
        assert held.selected_count == 0
        assert held.exclusion_reasons == ()
        # The turn's payload carries the framed section, so the block keeps the framing
        # boundary markers on the caller path.
        assert len(ctx.conv.history) == 1
        assert ctx.conv.history[0]["content"].startswith(BLOCK_START)
        assert ctx.conv.history[0]["content"].endswith(BLOCK_END)
