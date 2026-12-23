"""tests/agent/test_repository_reference.py

Per-turn repository reference injection: `build_repository_reference` in
`agent/repository_reference.py`, reached through the manager's injection hook
(REQ-003, REQ-005). The first turn builds the snapshot, the per-turn counters are recorded on
the copy the selector returns, and injected content does not accumulate in history.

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

from unittest.mock import patch

import pytest
from agent.repository_context import (
    BLOCK_END,
    BLOCK_START,
    RepositoryContextSnapshot,
    SnapshotSection,
    SnapshotSourceEntry,
)
from shared.types import LLMMessage

from tests.agent._state_manager_stubs import (
    StubCtx,
    TokenizerStub,
    make_config,
    make_manager,
    write_sections,
)

pytestmark = pytest.mark.contract


class TestRepositoryReferenceInjection:
    """The caller's turn step: first-use build, the fail-closed fill, and the recorded
    counters."""

    @pytest.mark.asyncio
    async def test_first_turn_fails_closed_without_an_exact_count(
        self, tmp_path
    ) -> None:
        write_sections(tmp_path)
        ctx = StubCtx(make_config("docs/note.md", "docs/other.md"))
        with patch(
            "agent.repository_reference.resolve_repo_root", return_value=tmp_path
        ):
            await make_manager(ctx).handle_memory_injection("reference term alpha")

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
        ctx = StubCtx(make_config("docs/note.md", "docs/other.md"))
        ctx.services.repository_context = held
        await make_manager(ctx).handle_memory_injection("reference term alpha")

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
        write_sections(tmp_path)
        ctx = StubCtx(make_config("docs/note.md", "docs/other.md"))
        manager = make_manager(ctx)
        with patch(
            "agent.repository_reference.resolve_repo_root", return_value=tmp_path
        ):
            await manager.handle_memory_injection("reference term alpha")
            manager.clear_previous_turn_ephemeral_messages()
            await manager.handle_memory_injection("reference term alpha")

        assert len(ctx.conv.history) == 0
        assert ctx.services.repository_context.selected_count == 0
        assert ctx.services.repository_context.candidate_count == 1

    @pytest.mark.asyncio
    async def test_disabled_section_appends_nothing(self, tmp_path) -> None:
        ctx = StubCtx(make_config("docs/note.md", enabled=False))
        with patch(
            "agent.repository_reference.resolve_repo_root", return_value=tmp_path
        ):
            await make_manager(ctx).handle_memory_injection("reference term alpha")
        assert ctx.services.repository_context is None
        assert len(ctx.conv.history) == 0

    @pytest.mark.asyncio
    async def test_unconfigured_budget_appends_nothing(self, tmp_path) -> None:
        cfg = make_config("docs/note.md")
        cfg.llm.context_token_limit = 0
        ctx = StubCtx(cfg)
        with patch(
            "agent.repository_reference.resolve_repo_root", return_value=tmp_path
        ):
            await make_manager(ctx).handle_memory_injection("reference term alpha")
        assert ctx.services.repository_context is None
        assert len(ctx.conv.history) == 0

    @pytest.mark.asyncio
    async def test_rejected_candidate_appends_nothing(self, tmp_path) -> None:
        (tmp_path / "docs").mkdir()
        (tmp_path / "docs" / "note.csv").write_text("a,b,c", encoding="utf-8")
        ctx = StubCtx(make_config("docs/note.csv"))
        with patch(
            "agent.repository_reference.resolve_repo_root", return_value=tmp_path
        ):
            await make_manager(ctx).handle_memory_injection("reference term alpha")
        assert ctx.services.repository_context is None
        assert len(ctx.conv.history) == 0


class TestCallerSupplyPath:
    """The caller measures each candidate once and hands the stage a read-only lookup
    (REQ-001, REQ-005)."""

    _TOKENIZE_URL = "http://test/tokenize"
    _QUERY = "reference term alpha"

    @pytest.mark.asyncio
    async def test_one_request_per_candidate_appends_the_block(self, tmp_path) -> None:
        write_sections(tmp_path)
        ctx = StubCtx(
            make_config(
                "docs/note.md", "docs/other.md", tokenize_url=self._TOKENIZE_URL
            ),
            http=object(),
        )
        stub = TokenizerStub()
        with (
            patch(
                "agent.repository_reference.resolve_repo_root",
                return_value=tmp_path,
            ),
            patch("agent.repository_reference.get_exact_token_count", stub),
        ):
            await make_manager(ctx).handle_memory_injection(self._QUERY)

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
        write_sections(tmp_path)
        ctx = StubCtx(
            make_config(
                "docs/note.md", "docs/other.md", tokenize_url=self._TOKENIZE_URL
            ),
            http=object(),
        )
        stub = TokenizerStub(count=300)
        with (
            patch(
                "agent.repository_reference.resolve_repo_root",
                return_value=tmp_path,
            ),
            patch("agent.repository_reference.get_exact_token_count", stub),
        ):
            await make_manager(ctx).handle_memory_injection(self._QUERY)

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
        write_sections(tmp_path)
        ctx = StubCtx(make_config("docs/note.md", "docs/other.md"), http=object())
        stub = TokenizerStub()
        with (
            patch(
                "agent.repository_reference.resolve_repo_root",
                return_value=tmp_path,
            ),
            patch("agent.repository_reference.get_exact_token_count", stub),
        ):
            await make_manager(ctx).handle_memory_injection(self._QUERY)

        assert stub.contents == []
        stored = ctx.services.repository_context
        assert stored.exclusion_reasons == ("no-match:2", "exact-count-unavailable:1")
        assert len(ctx.conv.history) == 0

    @pytest.mark.asyncio
    async def test_unavailable_client_requests_nothing_and_fails_closed(
        self, tmp_path
    ) -> None:
        write_sections(tmp_path)
        ctx = StubCtx(
            make_config(
                "docs/note.md", "docs/other.md", tokenize_url=self._TOKENIZE_URL
            ),
            http=None,
        )
        stub = TokenizerStub()
        with (
            patch(
                "agent.repository_reference.resolve_repo_root",
                return_value=tmp_path,
            ),
            patch("agent.repository_reference.get_exact_token_count", stub),
        ):
            await make_manager(ctx).handle_memory_injection(self._QUERY)

        assert stub.contents == []
        stored = ctx.services.repository_context
        assert stored.exclusion_reasons == ("no-match:2", "exact-count-unavailable:1")
        assert len(ctx.conv.history) == 0

    @pytest.mark.asyncio
    async def test_raising_tokenizer_fails_closed_and_appends_nothing(
        self, tmp_path
    ) -> None:
        write_sections(tmp_path)
        ctx = StubCtx(
            make_config(
                "docs/note.md", "docs/other.md", tokenize_url=self._TOKENIZE_URL
            ),
            http=object(),
        )
        stub = TokenizerStub(raises=True)
        with (
            patch(
                "agent.repository_reference.resolve_repo_root",
                return_value=tmp_path,
            ),
            patch("agent.repository_reference.get_exact_token_count", stub),
        ):
            await make_manager(ctx).handle_memory_injection(self._QUERY)

        # The attempt is recorded, but no count reaches the stage, so it names itself.
        stored = ctx.services.repository_context
        assert stub.contents == [stored.sections[0].content]
        assert stored.selected_count == 0
        assert stored.exclusion_reasons == ("no-match:2", "exact-count-unavailable:1")
        assert len(ctx.conv.history) == 0

    @pytest.mark.asyncio
    async def test_appended_block_shape_and_no_accumulation(self, tmp_path) -> None:
        write_sections(tmp_path)
        ctx = StubCtx(
            make_config(
                "docs/note.md", "docs/other.md", tokenize_url=self._TOKENIZE_URL
            ),
            http=object(),
        )
        stub = TokenizerStub()
        appended: list[tuple[LLMMessage, str]] = []
        original = ctx.conv.append_message

        async def record(msg: LLMMessage, *, source: str = "") -> None:
            appended.append((msg, source))
            await original(msg, source=source)

        ctx.conv.append_message = record
        manager = make_manager(ctx)
        with (
            patch(
                "agent.repository_reference.resolve_repo_root",
                return_value=tmp_path,
            ),
            patch("agent.repository_reference.get_exact_token_count", stub),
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
        ctx = StubCtx(
            make_config(
                "docs/note.md", "docs/other.md", tokenize_url=self._TOKENIZE_URL
            ),
            http=object(),
        )
        ctx.services.repository_context = held
        stub = TokenizerStub()
        with patch("agent.repository_reference.get_exact_token_count", stub):
            await make_manager(ctx).handle_memory_injection(self._QUERY)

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
