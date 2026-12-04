"""
tests/test_history_manager.py
Behavior-lock tests for HistoryManager.

httpx.AsyncClient is mocked so no real HTTP calls are made.
"""

from __future__ import annotations

from collections.abc import Callable
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import orjson
import pytest
from agent.context_budget import REASON_TOKENIZER_FAILURE
from agent.history import HistoryManager, is_conversation_summary
from agent.history_selection_policy import _POLICY_KEYWORDS, HistorySelectionPolicy
from shared.token_counter import TokenizerUnavailableError
from shared.types import LLMMessage

_classify_importance = HistorySelectionPolicy.classify_importance

# ── Fixtures ──────────────────────────────────────────────────────────────────


def _make_manager(
    *,
    char_limit: int = 1000,
    compress_turns: int = 2,
    on_compress: Callable[[int], None] | None = None,
    http: httpx.AsyncClient | None = None,
    protect_turns: int = 0,
    token_limit: int = 0,
    tokenize_url: str = "",
) -> HistoryManager:
    return HistoryManager(
        http=http or AsyncMock(spec=httpx.AsyncClient),
        llm_url="http://localhost:8002/v1/chat/completions",
        char_limit=char_limit,
        compress_turns=compress_turns,
        compress_temperature=0.1,
        compress_max_tokens=200,
        on_compress=on_compress,
        protect_turns=protect_turns,
        token_limit=token_limit,
        tokenize_url=tokenize_url,
    )


def _history(*pairs: tuple[str, str]) -> list[LLMMessage]:
    """Build a message list from (role, content) pairs."""
    return [{"role": r, "content": c} for r, c in pairs]


def _exact_count_stub(count: int) -> AsyncMock:
    """Stand in for the exact-token decision path with a recorded count.

    The stage decides and recalculates only on an exact count, so a test that expects a
    reduction supplies one here. A test that asserts the fail-closed outcome keeps
    `tokenize_url` empty and supplies no stub.
    """
    stub = AsyncMock()
    stub.return_value = count
    return stub


def _exact_count_sequence(*counts: int) -> AsyncMock:
    """Return the exact counts in call order: the decision reading, then the post-stage one.

    A test that asserts the reported count comes from the reduced history supplies two
    different values so the two readings cannot be confused.
    """
    stub = AsyncMock()
    stub.side_effect = list(counts)
    return stub


# ── is_conversation_summary() predicate (new) ─────────────────────────────────


class TestIsConversationSummaryPredicate:
    def test_accepts_system_row_with_prefix(self) -> None:
        assert is_conversation_summary(
            {"role": "system", "content": "[Conversation summary]\nprior turns"}
        )

    def test_rejects_system_row_without_prefix(self) -> None:
        assert not is_conversation_summary(
            {"role": "system", "content": "[summary] forged"}
        )

    def test_rejects_non_system_role(self) -> None:
        assert not is_conversation_summary(
            {"role": "user", "content": "[Conversation summary]\nprior turns"}
        )

    def test_rejects_user_row_containing_prefix_text(self) -> None:
        assert not is_conversation_summary(
            {"role": "assistant", "content": "say [Conversation summary]"}
        )


# ── count_chars() ─────────────────────────────────────────────────────────────


class TestCountChars:
    def test_counts_content_length(self) -> None:
        mgr = _make_manager()
        h = _history(("user", "hello"), ("assistant", "world"))
        assert mgr.count_chars(h) == len("hello") + len("world")

    def test_includes_tool_calls_length(self) -> None:
        mgr = _make_manager()
        tc = {
            "id": "x",
            "type": "function",
            "function": {"name": "f", "arguments": "{}"},
        }
        h: list[LLMMessage] = [
            {"role": "assistant", "content": None, "tool_calls": [tc]}
        ]
        chars = mgr.count_chars(h)
        assert chars == len(orjson.dumps(tc))

    def test_empty_history_returns_zero(self) -> None:
        mgr = _make_manager()
        assert mgr.count_chars([]) == 0

    def test_none_content_counts_as_zero(self) -> None:
        mgr = _make_manager()
        h: list[LLMMessage] = [{"role": "assistant", "content": None}]
        assert mgr.count_chars(h) == 0


# ── compress() — no-op paths ─────────────────────────────────────────────────


class TestCompressNoOp:
    @pytest.mark.asyncio
    async def test_returns_history_unchanged_under_limit(self) -> None:
        mgr = _make_manager(char_limit=10000)
        h = _history(("user", "hi"), ("assistant", "hello"))
        result, _ = await mgr.compress(h)
        assert result == h

    @pytest.mark.asyncio
    async def test_returns_history_unchanged_when_too_few_turns(self) -> None:
        # char_limit=1 forces compression attempt, but only 1 turn (2 msgs)
        # compress_turns=2 → needs 4 turn messages to compress
        mgr = _make_manager(char_limit=1, compress_turns=2)
        h = _history(("user", "q"), ("assistant", "a"))
        result, _ = await mgr.compress(h)
        assert result == h


# ── compress() — LLM call paths ──────────────────────────────────────────────


class TestCompressWithLLM:
    def _over_limit_history(self, limit: int = 10) -> list[LLMMessage]:
        # 5 turn pairs (10 messages), all well above any small char_limit
        pairs = [(r, "x" * 20) for r, _ in [("user", ""), ("assistant", "")] * 5]
        return _history(*pairs)

    @pytest.mark.asyncio
    async def test_calls_compress_llm_when_over_limit(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        mgr = _make_manager(char_limit=1, compress_turns=2, http=mock_http)
        h = self._over_limit_history()
        result, _ = await mgr.compress(h)

        mock_http.post.assert_called_once()
        # Result should contain a summary message
        roles = [m["role"] for m in result]
        assert "system" in roles

    @pytest.mark.asyncio
    async def test_increments_stat_compress_count(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        mgr = _make_manager(char_limit=1, compress_turns=2, http=mock_http)
        h = self._over_limit_history()
        await mgr.compress(h)
        assert mgr.stat_compress_count == 1

    @pytest.mark.asyncio
    async def test_calls_on_compress_callback(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        callback = MagicMock()
        mgr = _make_manager(
            char_limit=1, compress_turns=2, http=mock_http, on_compress=callback
        )
        h = self._over_limit_history()
        await mgr.compress(h)
        callback.assert_called_once()

    @pytest.mark.asyncio
    async def test_returns_fallback_truncated_history_on_llm_failure(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post.side_effect = httpx.RequestError("connection refused")

        mgr = _make_manager(char_limit=1, compress_turns=2, http=mock_http)
        h = self._over_limit_history()
        result, cr = await mgr.compress(h)
        # LLM fails -> fallback truncation applied (still over limit since char_limit=1)
        assert cr.is_fallback is True
        assert mgr.stat_fallback_truncate_count == 1
        assert len(result) <= len(h)

    @pytest.mark.asyncio
    async def test_returns_original_and_error_when_llm_fails_under_limit(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post.side_effect = httpx.RequestError("connection refused")
        # char_limit=1000 ensures we are under the limit. compress_turns=1 needs 2 msgs.
        mgr = _make_manager(char_limit=1000, compress_turns=1, http=mock_http)
        h = _history(("user", "q"), ("assistant", "a"))
        result, cr = await mgr.compress(h)
        assert result == h
        assert cr.error is None
        assert cr.is_fallback is False

    @pytest.mark.asyncio
    async def test_returns_fallback_when_llm_fails_over_limit(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post.side_effect = httpx.RequestError("connection refused")
        # char_limit=1 ensures we are over the limit. compress_turns=1 needs 2 msgs.
        # Four messages (two units) so the unit-atomic fallback can drop one.
        mgr = _make_manager(char_limit=1, compress_turns=1, http=mock_http)
        h = _history(
            ("user", "q"),
            ("assistant", "a"),
            ("user", "q2"),
            ("assistant", "a2"),
        )
        result, cr = await mgr.compress(h)
        # Since it's over limit and LLM failed, it should fall back to truncation
        assert cr.is_fallback is True
        assert len(result) < len(h)

    @pytest.mark.asyncio
    async def test_returns_original_and_error_when_llm_returns_none_under_limit(
        self,
    ) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        # Simulate an empty response that triggers HistoryCompressionError
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps({"choices": []})
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp
        # char_limit=1000 ensures we are under the limit. compress_turns=1 needs 2 msgs.
        mgr = _make_manager(char_limit=1000, compress_turns=1, http=mock_http)
        h = _history(("user", "q"), ("assistant", "a"))
        result, cr = await mgr.compress(h)
        assert result == h
        assert cr.error is None
        assert cr.is_fallback is False

    @pytest.mark.asyncio
    async def test_preserves_system_messages(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        mgr = _make_manager(char_limit=1, compress_turns=2, http=mock_http)
        system_msg: LLMMessage = {"role": "system", "content": "You are helpful."}
        h = [system_msg] + self._over_limit_history()
        result, _ = await mgr.compress(h)
        assert result[0] == system_msg

    @pytest.mark.asyncio
    async def test_compress_produces_canonical_summary_row(self) -> None:
        """The produced summary row is recognized through the promoted
        CONVERSATION_SUMMARY_PREFIX constant (canonical shape only)."""
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        mgr = _make_manager(char_limit=1, compress_turns=2, http=mock_http)
        history, result = await mgr.compress(self._over_limit_history())
        assert result.summary_added is True
        summary_rows = [m for m in history if is_conversation_summary(m)]
        assert len(summary_rows) == 1
        assert summary_rows[0]["content"].startswith("[Conversation summary]")


# ── compress_turns public property ────────────────────────────────────────────


class TestCompressTurnsProperty:
    def test_compress_turns_property_matches_init(self) -> None:
        mgr = _make_manager(compress_turns=3)
        assert mgr.compress_turns == 3

    def test_compress_turns_property_is_readable(self) -> None:
        mgr = _make_manager(compress_turns=2)
        # Ensure the property is accessible (not AttributeError)
        val = mgr.compress_turns
        assert isinstance(val, int)


# ── compress_turns/char_limit boundary conditions ──────────────────────────────


class TestCompressBoundary:
    @pytest.mark.asyncio
    async def test_char_limit_zero_never_compresses(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mgr = _make_manager(char_limit=0, compress_turns=2, http=mock_http)
        h = _history(
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "q2"),
            ("assistant", "a2"),
            ("user", "q3"),
            ("assistant", "a3"),
            ("user", "q4"),
            ("assistant", "a4"),
            ("user", "q5"),
            ("assistant", "a5"),
        )
        result, info = await mgr.compress(h)
        assert result == h
        mock_http.post.assert_not_called()
        assert mgr.stat_compress_count == 0

    @pytest.mark.asyncio
    async def test_compress_turns_one_compresses_single_pair(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        mgr = _make_manager(char_limit=1, compress_turns=1, http=mock_http)
        h = _history(
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "q2"),
            ("assistant", "a2"),
            ("user", "q3"),
            ("assistant", "a3"),
        )
        _, info = await mgr.compress(h)
        mock_http.post.assert_called_once()
        assert mgr.stat_compress_count == 1

    @pytest.mark.asyncio
    async def test_compress_turns_one_with_single_turn_skips(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mgr = _make_manager(
            char_limit=1, compress_turns=1, protect_turns=1, http=mock_http
        )
        h = _history(("user", "only question"), ("assistant", "only answer"))
        result, info = await mgr.compress(h)
        assert result == h
        assert mgr.stat_compress_count == 0


# ── protect_turns — recent turns are excluded from compression ────────────────


class TestProtectTurns:
    @pytest.mark.asyncio
    async def test_protected_turns_not_compressed(self) -> None:
        """With protect_turns=2, the most-recent 2 turn pairs must survive compression."""
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        # 6 turn messages total; compress_turns=2 wants to compress 4 messages,
        # but protect_turns=2 protects the last 4 messages.
        # Result: not enough messages to compress → original history returned.
        mgr = _make_manager(
            char_limit=1, compress_turns=2, http=mock_http, protect_turns=2
        )
        h = _history(
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "q2"),
            ("assistant", "a2"),
            ("user", "q3"),
            ("assistant", "a3"),
        )
        result, _ = await mgr.compress(h)
        # When protect_turns=2 and compress_turns=2, need at least 8 turn messages;
        # with only 6, _select_turns_to_compress returns None → original returned
        assert result == h

    @pytest.mark.asyncio
    async def test_enough_turns_allows_compression_with_protection(self) -> None:
        """With protect_turns=1 and compress_turns=2, and 7 turn pairs, compression proceeds."""
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        # 10 turn messages; compress_turns=2 (4 msgs); protect_turns=1 (2 msgs)
        # Needs at least 6 turn messages → 10 >= 6 → compression proceeds
        mgr = _make_manager(
            char_limit=1, compress_turns=2, http=mock_http, protect_turns=1
        )
        pairs = [("user", "x" * 20), ("assistant", "x" * 20)] * 5
        h = _history(*pairs)
        result, _ = await mgr.compress(h)
        # Summary message should appear; history should be shorter
        roles = [m["role"] for m in result]
        assert "system" in roles
        assert len(result) < len(h)


# ── count_tokens() ────────────────────────────────────────────────────────────


class TestCountTokens:
    def test_uses_last_input_tokens_when_provided(self) -> None:
        mgr = _make_manager()
        h = _history(("user", "x" * 100))
        # last_input_tokens takes priority over chars // 4
        assert mgr.count_tokens(h, last_input_tokens=42) == 42

    def test_falls_back_to_chars_div_4(self) -> None:
        mgr = _make_manager()
        h = _history(("user", "x" * 400))
        # chars = 400, estimate = 400 // 4 = 100
        assert mgr.count_tokens(h, last_input_tokens=None) == 100

    def test_empty_history_returns_zero(self) -> None:
        mgr = _make_manager()
        assert mgr.count_tokens([], last_input_tokens=None) == 0


# ── compress() — token_limit trigger ─────────────────────────────────────────


class TestCompressTokenLimit:
    def _over_token_history(self) -> list[LLMMessage]:
        # Each message: 400 chars → ~100 tokens. 5 pairs = 10 msgs × 100 = ~1000 tokens.
        pairs = [(r, "x" * 400) for r, _ in [("user", ""), ("assistant", "")] * 5]
        return _history(*pairs)

    def _mock_http(self) -> AsyncMock:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp
        return mock_http

    @pytest.mark.asyncio
    async def test_token_limit_triggers_compression(self) -> None:
        # token_limit=10; an exact count above it triggers the stage, which cannot decide
        # on the estimate (REQ-006).
        mgr = _make_manager(
            char_limit=0,
            compress_turns=2,
            http=self._mock_http(),
            token_limit=10,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        h = self._over_token_history()
        with patch("agent.history.get_exact_token_count", _exact_count_stub(1000)):
            result, _ = await mgr.compress(h)
        roles = [m["role"] for m in result]
        assert "system" in roles
        assert len(result) < len(h)

    @pytest.mark.asyncio
    async def test_token_limit_zero_does_not_trigger(self) -> None:
        # token_limit=0 (disabled); char_limit large → no compression
        mgr = _make_manager(
            char_limit=999999, compress_turns=2, http=self._mock_http(), token_limit=0
        )
        h = self._over_token_history()
        result, _ = await mgr.compress(h)
        assert result == h

    @pytest.mark.asyncio
    async def test_char_only_over_limit_triggers_compression(self) -> None:
        # char_limit=1 (over), token_limit=0 (disabled) → char trigger fires
        mgr = _make_manager(
            char_limit=1, compress_turns=2, http=self._mock_http(), token_limit=0
        )
        h = self._over_token_history()
        result, _ = await mgr.compress(h)
        roles = [m["role"] for m in result]
        assert "system" in roles

    @pytest.mark.asyncio
    async def test_token_only_over_limit_triggers_compression(self) -> None:
        # char_limit=0 (disabled), token_limit=10 → token trigger fires on an exact count
        mgr = _make_manager(
            char_limit=0,
            compress_turns=2,
            http=self._mock_http(),
            token_limit=10,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        h = self._over_token_history()
        with patch("agent.history.get_exact_token_count", _exact_count_stub(1000)):
            result, _ = await mgr.compress(h)
        roles = [m["role"] for m in result]
        assert "system" in roles

    @pytest.mark.asyncio
    async def test_token_decision_fails_closed_without_an_exact_count(self) -> None:
        """No exact count means no token decision and no reduction, only the reason code."""
        mgr = _make_manager(
            char_limit=0,
            compress_turns=2,
            http=self._mock_http(),
            token_limit=10,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        h = self._over_token_history()
        with patch(
            "agent.history.get_exact_token_count",
            AsyncMock(side_effect=TokenizerUnavailableError("tokenizer_failure")),
        ):
            result, cr = await mgr.compress(h)
        assert result == h
        assert cr.error == REASON_TOKENIZER_FAILURE
        assert cr.token_count is None
        assert cr.compressed_count == 0
        assert mgr.stat_compress_count == 0


# ── split is None warning log ─────────────────────────────────────────────────


class TestCompressSkippedWarning:
    @pytest.mark.asyncio
    async def test_warns_when_not_enough_turns_but_over_limit(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """When _select_turns_to_compress returns None and chars > limit, a warning is logged."""
        import logging

        # char_limit=1 ensures we're over the limit
        # compress_turns=2, protect_turns=3 → needs (2+3)*2=10 turn msgs; only 4 available
        mgr = _make_manager(char_limit=1, compress_turns=2, protect_turns=3)
        h = _history(
            ("user", "question 1"),
            ("assistant", "answer 1"),
            ("user", "question 2"),
            ("assistant", "answer 2"),
        )
        with caplog.at_level(logging.WARNING, logger="history_manager"):
            result, _ = await mgr.compress(h)
        # History returned unchanged
        assert result == h
        # Warning logged
        assert any("compression skipped" in r.message.lower() for r in caplog.records)


# ── apply_config / force_compress ────────────────────────────────────────────


class TestApplyConfig:
    def test_apply_config_updates_char_limit(self) -> None:
        mgr = _make_manager(char_limit=1000)
        mgr.apply_config(char_limit=500)
        assert mgr._char_limit == 500

    def test_apply_config_updates_compress_turns(self) -> None:
        mgr = _make_manager(compress_turns=2)
        mgr.apply_config(compress_turns=4)
        assert mgr._compress_turns == 4

    def test_apply_config_updates_token_limit(self) -> None:
        mgr = _make_manager(token_limit=0)
        mgr.apply_config(token_limit=8000)
        assert mgr._token_limit == 8000

    def test_apply_config_updates_tokenize_url(self) -> None:
        mgr = _make_manager()
        mgr.apply_config(tokenize_url="http://localhost/tokenize")
        assert mgr._tokenize_url == "http://localhost/tokenize"

    def test_apply_config_none_args_are_no_op(self) -> None:
        mgr = _make_manager(char_limit=1000, compress_turns=2)
        mgr.apply_config()
        assert mgr._char_limit == 1000
        assert mgr._compress_turns == 2


class TestForceCompress:
    def _mock_http(self) -> httpx.AsyncClient:
        mock = AsyncMock(spec=httpx.AsyncClient)
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "compressed summary"}}]}
        )
        mock.post = AsyncMock(return_value=resp)
        return mock

    @pytest.mark.asyncio
    async def test_force_compress_proceeds_regardless_of_limit(self) -> None:
        # char_limit=99999 normally never triggers compression
        mgr = _make_manager(char_limit=99999, compress_turns=2, http=self._mock_http())
        h = _history(
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "q2"),
            ("assistant", "a2"),
            ("user", "q3"),
            ("assistant", "a3"),
        )
        result, _ = await mgr.force_compress(h)
        # Should have compressed (fewer messages)
        assert len(result) < len(h)

    @pytest.mark.asyncio
    async def test_force_compress_restores_original_limits(self) -> None:
        mgr = _make_manager(char_limit=5000, token_limit=1000, http=self._mock_http())
        h = _history(
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "q2"),
            ("assistant", "a2"),
            ("user", "q3"),
            ("assistant", "a3"),
        )
        await mgr.force_compress(h)
        # Limits must be restored after force_compress
        assert mgr._char_limit == 5000
        assert mgr._token_limit == 1000


# ── _classify_importance / importance-based protection ──────────────────────


class TestClassifyImportance:
    def test_system_message_returns_1(self) -> None:
        msg: LLMMessage = {"role": "system", "content": "You are helpful."}
        assert _classify_importance(msg) == 1.0

    def test_pinned_message_returns_inf(self) -> None:
        msg: LLMMessage = {"role": "user", "content": "remember this", "pinned": True}
        assert _classify_importance(msg) == float("inf")

    def test_explicit_importance_overrides_rule(self) -> None:
        msg: LLMMessage = {"role": "user", "content": "hi", "importance": 0.42}
        assert _classify_importance(msg) == 0.42

    def test_user_with_policy_keyword_returns_09(self) -> None:
        msg: LLMMessage = {
            "role": "user",
            "content": "You must always use type annotations.",
        }
        assert _classify_importance(msg) >= 0.9

    def test_assistant_with_policy_keyword_returns_08(self) -> None:
        msg: LLMMessage = {
            "role": "assistant",
            "content": "Always prefer explicit typing.",
        }
        assert _classify_importance(msg) >= 0.8

    def test_tool_error_returns_08(self) -> None:
        msg: LLMMessage = {"role": "tool", "content": "Error: file not found"}
        assert _classify_importance(msg) >= 0.8

    def test_tool_success_returns_low(self) -> None:
        msg: LLMMessage = {"role": "tool", "content": "OK: done"}
        assert _classify_importance(msg) < 0.5

    def test_neutral_user_message_returns_05(self) -> None:
        msg: LLMMessage = {"role": "user", "content": "What is the weather today?"}
        assert _classify_importance(msg) == 0.5

    def test_policy_keywords_regex_matches(self) -> None:
        for kw in ("always", "never", "must", "rule", "policy", "constraint"):
            assert _POLICY_KEYWORDS.search(kw), f"keyword not matched: {kw}"


class TestCompressResult:
    @pytest.mark.asyncio
    async def test_no_op_returns_zero_counts(self) -> None:
        mgr = _make_manager(char_limit=99999)
        h = _history(("user", "hi"), ("assistant", "hello"))
        _, result = await mgr.compress(h)
        assert result.compressed_count == 0
        assert result.protected_count == 0
        assert result.summary_added is False

    @pytest.mark.asyncio
    async def test_successful_compress_sets_summary_added(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        mgr = _make_manager(char_limit=1, compress_turns=2, http=mock_http)
        h = _history(
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "q2"),
            ("assistant", "a2"),
            ("user", "q3"),
            ("assistant", "a3"),
        )
        _, result = await mgr.compress(h)
        assert result.summary_added is True
        assert result.compressed_count > 0

    @pytest.mark.asyncio
    async def test_system_message_not_compressed(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        mgr = _make_manager(char_limit=1, compress_turns=2, http=mock_http)
        system_msg: LLMMessage = {"role": "system", "content": "You are helpful."}
        h = [system_msg] + list(
            _history(
                ("user", "q1"),
                ("assistant", "a1"),
                ("user", "q2"),
                ("assistant", "a2"),
                ("user", "q3"),
                ("assistant", "a3"),
            )
        )
        new_history, result = await mgr.compress(h)
        assert any(m["role"] == "system" for m in new_history)
        assert result.compressed_count > 0

    @pytest.mark.asyncio
    async def test_token_count_reported_after_the_stage(self) -> None:
        """The reported count is measured on the reduced history, not before it (AC-2)."""
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        # char_limit large so the decision path is the token one and reads the exact count.
        mgr = _make_manager(
            char_limit=999999,
            compress_turns=2,
            http=mock_http,
            token_limit=10,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        h = _history(
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "q2"),
            ("assistant", "a2"),
            ("user", "q3"),
            ("assistant", "a3"),
        )
        with patch(
            "agent.history.get_exact_token_count", _exact_count_sequence(1000, 240)
        ):
            _, result = await mgr.compress(h)
        assert result.summary_added is True
        assert result.token_count == 240
        assert result.error is None

    @pytest.mark.asyncio
    async def test_dropped_units_counts_whole_turn_units(self) -> None:
        """Six turn messages make three units; the stage summarises the two oldest (REQ-002)."""
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps(
            {"choices": [{"message": {"content": "Summary."}}]}
        )
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        mgr = _make_manager(
            char_limit=1,
            compress_turns=2,
            http=mock_http,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        h = _history(
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "q2"),
            ("assistant", "a2"),
            ("user", "q3"),
            ("assistant", "a3"),
        )
        with patch("agent.history.get_exact_token_count", _exact_count_stub(1000)):
            _, result = await mgr.compress(h)
        assert result.compressed_count == 4
        assert result.dropped_units == 2
        assert result.token_count == 1000


# ── compress() — LLM returns None / raises HistoryCompressionError ─────────────


class TestCompressLLMFailurePaths:
    """Regression tests for compress() failure paths per implementations/20260731-201219_test_history_manager.py.md."""

    @pytest.mark.asyncio
    async def test_compress_token_overflow_fallback_when_llm_returns_none(self) -> None:
        """Token-only overflow + LLM returns None -> fallback truncation runs (REQ-001)."""
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        # Simulate empty response that triggers HistoryCompressionError in _call_compress_llm
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps({"choices": []})
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        # char_limit large (under limit), but token_limit small to trigger compression via token path
        # Each message 400 chars → ~100 tokens → 2 msgs × 100 = 200 tokens >> 10 token_limit
        mgr = _make_manager(
            char_limit=999999,
            compress_turns=1,
            http=mock_http,
            token_limit=10,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        h = _history(("user", "x" * 400), ("assistant", "y" * 400))
        with patch("agent.history.get_exact_token_count", _exact_count_stub(200)):
            result, cr = await mgr.compress(h)
        assert cr.is_fallback is True
        assert cr.error is None
        assert mgr.stat_fallback_truncate_count == 1
        assert result == h

    @pytest.mark.asyncio
    async def test_compress_token_overflow_fallback_when_llm_raises(self) -> None:
        """Token-only overflow + LLM raises -> fallback truncation runs (REQ-001)."""
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        # Simulate a request error that raises HistoryCompressionError
        mock_http.post.side_effect = httpx.RequestError("connection refused")

        # char_limit large (under limit), but token_limit small to trigger compression via token path
        mgr = _make_manager(
            char_limit=999999,
            compress_turns=1,
            http=mock_http,
            token_limit=10,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        h = _history(("user", "x" * 400), ("assistant", "y" * 400))
        with patch("agent.history.get_exact_token_count", _exact_count_stub(200)):
            result, cr = await mgr.compress(h)
        assert cr.is_fallback is True
        assert cr.error is None
        assert mgr.stat_fallback_truncate_count == 1
        assert result == h

    @pytest.mark.asyncio
    async def test_compress_returns_none_with_over_char_triggers_fallback(self) -> None:
        """compress() returns None but over_char is True -> verify fallback truncation is triggered."""
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        # Simulate empty response that triggers HistoryCompressionError in _call_compress_llm
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps({"choices": []})
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        # Over char_limit triggers fallback truncation instead of returning original
        mgr = _make_manager(char_limit=1, compress_turns=1, http=mock_http)
        h = _history(
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "q2"),
            ("assistant", "a2"),
        )
        result, cr = await mgr.compress(h)
        assert cr.is_fallback is True
        assert len(result) < len(h)
        assert cr.compressed_count > 0


# ── count_tokens_async() ───────────────────────────────────────────────────────


class TestCountTokensAsync:
    @pytest.mark.asyncio
    async def test_uses_last_input_tokens_when_provided(self) -> None:
        mgr = _make_manager()
        h = _history(("user", "hello"))
        count, exact = await mgr.count_tokens_async(h, last_input_tokens=42)
        assert count == 42
        assert exact is True

    @pytest.mark.asyncio
    async def test_delegates_to_get_token_count_when_no_last_input(self) -> None:
        mgr = _make_manager()
        h = _history(("user", "x" * 100))
        with patch("agent.history.get_token_count", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = (50, False)
            count, exact = await mgr.count_tokens_async(h)
        assert count == 50
        assert exact is False
        mock_get.assert_awaited_once_with(h, "", mgr._http, warn_once=mgr._warn_once)

    @pytest.mark.asyncio
    async def test_exact_from_tokenize(self) -> None:
        mgr = _make_manager()
        h = _history(("user", "hello"))
        with patch("agent.history.get_token_count", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = (10, True)
            count, exact = await mgr.count_tokens_async(h)
        assert count == 10
        assert exact is True


# ── _fallback_truncate() ──────────────────────────────────────────────────────


class TestFallbackTruncate:
    def _mgr(self, *, char_limit: int = 200, protect_turns: int = 1) -> HistoryManager:
        return _make_manager(char_limit=char_limit, protect_turns=protect_turns)

    def _msg(self, role: str, content: str = "") -> LLMMessage:
        return {"role": role, "content": content}

    @pytest.mark.asyncio
    async def test_drops_tool_messages_first(self) -> None:
        mgr = self._mgr(char_limit=40, protect_turns=0)
        tool_msg = self._msg("tool", "x" * 20)
        user_msg = self._msg("user", "x" * 20)
        assistant_msg = self._msg("assistant", "x" * 20)
        # The orphan tool row is a turn unit of its own (REQ-001).
        h = [tool_msg, user_msg, assistant_msg]
        result, cr = await mgr._fallback_truncate(h)
        assert cr.is_fallback is True
        assert cr.compressed_count == 1
        assert tool_msg not in result
        assert result == [user_msg, assistant_msg]

    @pytest.mark.asyncio
    async def test_drops_whole_units_and_leaves_no_partial_unit(self) -> None:
        # A drop removes whole turn units only; no unit is split mid-way (AC-6).
        mgr = self._mgr(char_limit=40, protect_turns=0)
        u0 = self._msg("user", "x" * 20)
        a0 = self._msg("assistant", "x" * 20)
        t0 = self._msg("tool", "OK: done")
        recent = self._msg("user", "recent")
        newest = self._msg("assistant", "newest")
        h = [u0, a0, t0, recent, newest]
        result, cr = await mgr._fallback_truncate(h)
        assert cr.compressed_count == 3
        assert result == [recent, newest]

    @pytest.mark.asyncio
    async def test_protected_tail_is_never_split(self) -> None:
        # The protected tail rounds outward to whole units, so it is never split
        # (REQ-006 first clause).
        tool_call = {
            "id": "x",
            "type": "function",
            "function": {"name": "f", "arguments": "{}"},
        }
        mgr = self._mgr(char_limit=1, protect_turns=1)
        old_user = self._msg("user", "x" * 20)
        old_asst = self._msg("assistant", "x" * 20)
        recent_user = self._msg("user", "recent question")
        recent_asst = {
            "role": "assistant",
            "content": "recent answer",
            "tool_calls": [tool_call],
        }
        recent_tool = self._msg("tool", "OK: done")
        h = [old_user, old_asst, recent_user, recent_asst, recent_tool]
        result, cr = await mgr._fallback_truncate(h)
        assert len(result) == 3
        assert [m["role"] for m in result] == ["user", "assistant", "tool"]
        assert cr.compressed_count == 2
        assert cr.protected_count == 3

    @pytest.mark.asyncio
    async def test_never_leaves_an_orphan_tool_row(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        # A dropped unit never leaves a tool row whose declaring assistant is
        # gone (AC-6, the turn006_probe3c.out shape).
        import logging

        tool_call = {
            "id": "call_1",
            "type": "function",
            "function": {"name": "f", "arguments": "{}"},
        }
        mgr = self._mgr(char_limit=60, protect_turns=0)
        q0 = self._msg("user", "q0")
        a1 = self._msg("assistant", "a1")
        q2 = self._msg("user", "must always keep this")
        a2 = {
            "role": "assistant",
            "content": "Always prefer explicit typing.",
            "tool_calls": [tool_call],
        }
        t_ok = self._msg("tool", "OK: done")
        t_ok["tool_call_id"] = "call_1"
        t_ok2 = self._msg("tool", "OK: done2")
        t_ok2["tool_call_id"] = "call_1"
        h = [q0, a1, q2, a2, t_ok, t_ok2]
        with caplog.at_level(logging.WARNING, logger="history_manager"):
            result, cr = await mgr._fallback_truncate(h)
        assert result == h[2:]
        assert cr.compressed_count == 2
        assert cr.summary_chars == 0
        assistant_ids = {
            tc["id"]
            for m in result
            if m.get("role") == "assistant"
            for tc in m.get("tool_calls") or []
        }
        for tool_msg in (m for m in result if m.get("role") == "tool"):
            assert tool_msg.get("tool_call_id") in assistant_ids
        assert any(r.levelno == logging.WARNING for r in caplog.records), (
            "soft-limit WARNING must still fire when a unit cannot reach the limit"
        )

    @pytest.mark.asyncio
    async def test_preserves_system_messages(self) -> None:
        mgr = self._mgr(char_limit=1, protect_turns=0)
        sys_msg = self._msg("system", "sys")
        user_msg = self._msg("user", "x" * 10)
        h = [sys_msg, user_msg]
        result, _ = await mgr._fallback_truncate(h)
        assert sys_msg in result

    @pytest.mark.asyncio
    async def test_preserves_protected_tail(self) -> None:
        mgr = self._mgr(char_limit=1, protect_turns=1)
        old_user = self._msg("user", "x" * 20)
        old_asst = self._msg("assistant", "x" * 20)
        new_user = self._msg("user", "recent")
        new_asst = self._msg("assistant", "recent2")
        h = [old_user, old_asst, new_user, new_asst]
        result, _ = await mgr._fallback_truncate(h)
        assert new_user in result
        assert new_asst in result

    @pytest.mark.asyncio
    async def test_increments_stat_fallback_truncate_count(self) -> None:
        mgr = self._mgr(char_limit=1, protect_turns=0)
        h = [self._msg("user", "x" * 10)]
        await mgr._fallback_truncate(h)
        await mgr._fallback_truncate(h)
        assert mgr.stat_fallback_truncate_count == 2

    @pytest.mark.asyncio
    async def test_compress_result_is_fallback_true(self) -> None:
        mgr = self._mgr(char_limit=1, protect_turns=0)
        h = [self._msg("user", "x" * 5)]
        _, cr = await mgr._fallback_truncate(h)
        assert cr.is_fallback is True

    @pytest.mark.asyncio
    async def test_reset_for_testing_clears_counters(self) -> None:
        mgr = self._mgr(char_limit=1)
        mgr.stat_compress_count = 3
        mgr.stat_fallback_truncate_count = 5
        mgr._reset_for_testing()
        assert mgr.stat_compress_count == 0
        assert mgr.stat_fallback_truncate_count == 0

    @pytest.mark.asyncio
    async def test_compress_calls_fallback_when_llm_fails_and_over_limit(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post.side_effect = httpx.RequestError("fail")
        mgr = _make_manager(char_limit=50, compress_turns=2, http=mock_http)
        h = [
            {"role": "user", "content": "x" * 20},
            {"role": "assistant", "content": "x" * 20},
            {"role": "user", "content": "x" * 20},
            {"role": "assistant", "content": "x" * 20},
            {"role": "user", "content": "x" * 20},
            {"role": "assistant", "content": "x" * 20},
        ]
        result, cr = await mgr.compress(h)
        assert cr.is_fallback is True
        assert mgr.stat_fallback_truncate_count == 1
        assert len(result) < len(h)

    @pytest.mark.asyncio
    async def test_compress_falls_back_on_token_only_overflow_when_llm_fails(
        self,
    ) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post.side_effect = httpx.RequestError("fail")
        # Under char_limit, over token_limit -> token-only overflow triggers fallback
        mgr = _make_manager(
            char_limit=999999,
            token_limit=5,
            compress_turns=1,
            http=mock_http,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        h = _history(
            ("user", "x" * 400),
            ("assistant", "y" * 400),
            ("user", "z" * 400),
            ("assistant", "w" * 400),
            ("user", "a" * 400),
            ("assistant", "b" * 400),
        )
        with patch("agent.history.get_exact_token_count", _exact_count_stub(600)):
            result, cr = await mgr.compress(h)
        assert cr.is_fallback is True
        assert cr.error is None
        assert mgr.stat_fallback_truncate_count == 1
        assert 0 < len(result) < len(h)

    @pytest.mark.asyncio
    async def test_compress_falls_back_on_token_overflow_when_llm_fails(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post.side_effect = httpx.RequestError("connection refused")
        # Under char_limit, but over token_limit to trigger compression attempt
        # Each message 400 chars → ~100 tokens; 6 msgs × 100 = 600 >> 5 token_limit
        mgr = _make_manager(
            char_limit=999999,
            token_limit=5,
            compress_turns=1,
            http=mock_http,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        h = _history(
            ("user", "x" * 400),
            ("assistant", "y" * 400),
            ("user", "z" * 400),
            ("assistant", "w" * 400),
            ("user", "a" * 400),
            ("assistant", "b" * 400),
        )
        with patch("agent.history.get_exact_token_count", _exact_count_stub(600)):
            result, cr = await mgr.compress(h)

        assert cr.is_fallback is True
        assert cr.error is None
        assert mgr.stat_fallback_truncate_count == 1
        assert 0 < len(result) < len(h)

    @pytest.mark.asyncio
    async def test_compress_falls_back_on_token_overflow_when_llm_returns_empty_summary(
        self,
    ) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps({"choices": [{"message": {"content": ""}}]})
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        # Under char_limit, but over token_limit to trigger compression attempt
        # Each message 400 chars → ~100 tokens; 6 msgs × 100 = 600 >> 5 token_limit
        mgr = _make_manager(
            char_limit=999999,
            token_limit=5,
            compress_turns=1,
            http=mock_http,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        h = _history(
            ("user", "x" * 400),
            ("assistant", "y" * 400),
            ("user", "z" * 400),
            ("assistant", "w" * 400),
            ("user", "a" * 400),
            ("assistant", "b" * 400),
        )
        with patch("agent.history.get_exact_token_count", _exact_count_stub(600)):
            result, cr = await mgr.compress(h)

        assert cr.is_fallback is True
        assert cr.error is None
        assert mgr.stat_fallback_truncate_count == 1
        assert 0 < len(result) < len(h)

    @pytest.mark.asyncio
    async def test_compress_token_only_fallback_preserves_tool_rounds(self) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post.side_effect = httpx.RequestError("fail")
        # Two turn units; protect_turns keeps the newest whole while the oldest
        # drops whole. A tool round (assistant tool_calls + tool row) is one unit.
        h: list[LLMMessage] = [
            {"role": "user", "content": "z" * 400},
            {"role": "assistant", "content": "n" * 400},
            {"role": "user", "content": "a" * 400},
            {"role": "assistant", "content": "m" * 400},
            {"role": "tool", "tool_call_id": "call_1", "content": "r" * 400},
        ]
        mgr = _make_manager(
            char_limit=999999,
            token_limit=5,
            compress_turns=1,
            protect_turns=1,
            http=mock_http,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        with patch("agent.history.get_exact_token_count", _exact_count_stub(600)):
            result, cr = await mgr.compress(h)

        assert cr.is_fallback is True
        assert len(result) < len(h)
        # The protected tail survives whole, never split.
        assert all(a is b for a, b in zip(result[-3:], h[2:]))
        # Whole units drop atomically: each unit is fully kept or fully dropped,
        # so a tool round is never split (no orphaned tool row remains).
        original_units = HistorySelectionPolicy.group_turn_messages(h)
        kept_ids = {id(m) for m in result}
        for unit in original_units:
            kept_in_unit = sum(1 for m in unit if id(m) in kept_ids)
            assert kept_in_unit == 0 or kept_in_unit == len(unit)

    @pytest.mark.asyncio
    async def test_compress_token_only_fallback_stays_bounded_repeated(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post.side_effect = httpx.RequestError("fail")
        mgr = _make_manager(
            char_limit=999999,
            token_limit=5,
            compress_turns=1,
            http=mock_http,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        h = _history(
            ("user", "x" * 400),
            ("assistant", "y" * 400),
            ("user", "z" * 400),
            ("assistant", "w" * 400),
            ("user", "a" * 400),
            ("assistant", "b" * 400),
        )
        with patch("agent.history.get_exact_token_count", _exact_count_stub(600)):
            first_result, first_cr = await mgr.compress(h)
        assert first_cr.is_fallback is True
        with patch("agent.history.get_exact_token_count", _exact_count_stub(600)):
            second_result, second_cr = await mgr.compress(first_result)
        assert second_cr.is_fallback is True
        assert len(second_result) <= len(first_result)
        # Either it shrank further, or it hit the minimal floor and logged the
        # "could not bring context under limit" warning.
        if len(second_result) == len(first_result):
            assert any(
                "could not bring context under limit" in r.getMessage()
                for r in caplog.records
            )

    @pytest.mark.asyncio
    async def test_returns_fallback_when_llm_returns_empty_summary_over_limit(
        self,
    ) -> None:
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock()
        mock_resp.content = orjson.dumps({"choices": [{"message": {"content": ""}}]})
        mock_resp.raise_for_status = MagicMock()
        mock_http.post.return_value = mock_resp

        # Over char_limit triggers fallback on LLM failure
        mgr = _make_manager(char_limit=1, compress_turns=1, http=mock_http)
        h = _history(
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "q2"),
            ("assistant", "a2"),
            ("user", "q3"),
            ("assistant", "a3"),
        )
        result, cr = await mgr.compress(h)

        assert cr.is_fallback is True
        assert len(result) < len(h)

    @staticmethod
    def _reference_apply_unit_drops(
        mgr: HistoryManager,
        history: list[LLMMessage],
        drop_candidates: list[list[LLMMessage]],
    ) -> list[LLMMessage]:
        """Reference nested-scan implementation of `_apply_unit_drops`.

        Mirrors the pre-refactor body exactly; the single-pass rewrite is
        asserted identical against it by identity and order.
        """
        new_history = list(history)
        for unit in drop_candidates:
            if (
                mgr._is_over_any_limit(new_history)
                and len(new_history) - len(unit) >= 1
            ):
                for m in unit:
                    new_history = [x for x in new_history if x is not m]
            else:
                break
        return new_history

    @staticmethod
    def _turn(i: int) -> list[LLMMessage]:
        """A single turn: user question + assistant answer (one grouped unit)."""
        return [
            {"role": "user", "content": f"question {i} " + "q" * 20},
            {"role": "assistant", "content": f"answer {i} " + "a" * 20},
        ]

    @pytest.mark.asyncio
    async def test_apply_unit_drops_matches_reference_nested_scan(self) -> None:
        # The single-pass rewrite must produce byte-, identity-, and order-
        # identical output to the nested scan across every scenario, including
        # heavy truncation where most units are dropped.
        scenarios: list[tuple[int, int, int, list[LLMMessage]]] = [
            # (char_limit, token_limit, protect_turns, history)
            (
                20,
                0,
                0,
                [
                    m
                    for p in (TestFallbackTruncate._turn(i) for i in range(8))
                    for m in p
                ],
            ),
            (
                10,
                0,
                0,
                [self._msg("system", "system instructions here")]
                + [
                    m
                    for p in (TestFallbackTruncate._turn(i) for i in range(6))
                    for m in p
                ],
            ),
            (
                999999,
                3,
                0,
                [
                    m
                    for p in (TestFallbackTruncate._turn(i) for i in range(6))
                    for m in p
                ],
            ),
            (
                20,
                0,
                1,
                [
                    m
                    for p in (TestFallbackTruncate._turn(i) for i in range(6))
                    for m in p
                ],
            ),
            (
                1_000_000,
                0,
                0,
                [
                    m
                    for p in (TestFallbackTruncate._turn(i) for i in range(6))
                    for m in p
                ],
            ),
            (
                20,
                0,
                0,
                [self._msg("tool", "tool result " + "t" * 30)]
                + [
                    m
                    for p in (TestFallbackTruncate._turn(i) for i in range(5))
                    for m in p
                ],
            ),
        ]

        for char_limit, token_limit, protect_turns, h in scenarios:
            mgr = _make_manager(
                char_limit=char_limit,
                token_limit=token_limit,
                protect_turns=protect_turns,
            )
            protected_ids = mgr._build_protected_ids(h)
            drop_candidates = mgr._drop_candidate_units(h, protected_ids)
            got = mgr._apply_unit_drops(h, drop_candidates)
            ref = self._reference_apply_unit_drops(mgr, h, drop_candidates)
            # Same length, same order, same identities.
            assert len(got) == len(ref)
            assert got == ref
            assert all(a is b for a, b in zip(got, ref))
            # Never emptied (the never-empty guard).
            assert len(got) >= 1

    @pytest.mark.asyncio
    async def test_apply_unit_drops_heavy_truncation_keeps_minimal_floor(
        self,
    ) -> None:
        # A scenario where nearly every unit drops: the result must still be a
        # non-empty prefix-preserving subset matching the reference.
        h = [m for p in (TestFallbackTruncate._turn(i) for i in range(8)) for m in p]
        mgr = _make_manager(char_limit=15, token_limit=0, protect_turns=0)
        drop_candidates = mgr._drop_candidate_units(h, mgr._build_protected_ids(h))
        got = mgr._apply_unit_drops(h, drop_candidates)
        ref = self._reference_apply_unit_drops(mgr, h, drop_candidates)
        assert got == ref
        assert len(got) >= 1
        assert len(got) < len(h)

    @pytest.mark.asyncio
    async def test_reports_post_reduction_count_on_reduced_history(self) -> None:
        """The count the diagnostics see is measured after the drops, not before (AC-2)."""
        mgr = _make_manager(
            char_limit=40,
            protect_turns=1,
            tokenize_url="http://tokenizer.invalid/tokenize",
        )
        h = [
            self._msg("user", "q0 " + "x" * 17),
            self._msg("assistant", "a0 " + "x" * 17),
            self._msg("user", "q1 " + "x" * 17),
            self._msg("assistant", "a1 " + "x" * 17),
            self._msg("user", "q2 " + "x" * 17),
            self._msg("assistant", "a2 " + "x" * 17),
        ]
        with patch("agent.history.get_exact_token_count", _exact_count_stub(120)):
            result, cr = await mgr._fallback_truncate(h)
        assert cr.is_fallback is True
        assert cr.token_count == 120
        assert cr.error is None

    @pytest.mark.asyncio
    async def test_dropped_units_counts_whole_units_and_excludes_the_protected_tail(
        self,
    ) -> None:
        """Six turn messages make three units; two drop, the protected tail stays whole."""
        mgr = _make_manager(char_limit=40, protect_turns=1)
        h = [
            self._msg("user", "q0 " + "x" * 17),
            self._msg("assistant", "a0 " + "x" * 17),
            self._msg("user", "q1 " + "x" * 17),
            self._msg("assistant", "a1 " + "x" * 17),
            self._msg("user", "q2 " + "x" * 17),
            self._msg("assistant", "a2 " + "x" * 17),
        ]
        result, cr = await mgr._fallback_truncate(h)
        assert cr.compressed_count == 4
        assert cr.dropped_units == 2
        assert cr.protected_count == 2
        assert result == h[4:]

    @pytest.mark.asyncio
    async def test_records_fail_closed_reason_when_tokenizer_unavailable(self) -> None:
        """The char path reduces without a measurement; the count stays unmeasured (REQ-006)."""
        mgr = _make_manager(char_limit=40, protect_turns=1)
        h = [
            self._msg("user", "q0 " + "x" * 17),
            self._msg("assistant", "a0 " + "x" * 17),
            self._msg("user", "q1 " + "x" * 17),
            self._msg("assistant", "a1 " + "x" * 17),
            self._msg("user", "q2 " + "x" * 17),
            self._msg("assistant", "a2 " + "x" * 17),
        ]
        result, cr = await mgr._fallback_truncate(h)
        assert result == h[4:]
        assert cr.token_count is None
        assert cr.error == REASON_TOKENIZER_FAILURE


# ── summary contract (REQ-005, REQ-007) ────────────────────────────────────


class TestSummaryContract:
    def _mock_http(self, summaries: list[str]) -> httpx.AsyncClient:
        queue = list(summaries)
        mock_http = AsyncMock(spec=httpx.AsyncClient)

        async def _post(url: str, json: object = None, **kwargs: object) -> object:
            text = queue.pop(0)
            resp = MagicMock()
            resp.content = orjson.dumps({"choices": [{"message": {"content": text}}]})
            resp.raise_for_status = MagicMock()
            return resp

        mock_http.post = AsyncMock(side_effect=_post)
        return mock_http

    @pytest.mark.asyncio
    async def test_compression_emits_exactly_one_summary_message(self) -> None:
        # Exactly one summary row replaces the oldest turns (AC-5).
        mock_http = self._mock_http(["Summary one."])
        mgr = _make_manager(
            char_limit=1, compress_turns=2, protect_turns=1, http=mock_http
        )
        system_msg: LLMMessage = {"role": "system", "content": "You are helpful."}
        h = [system_msg] + _history(
            ("user", "question one"),
            ("assistant", "answer one"),
            ("user", "question two"),
            ("assistant", "answer two"),
            ("user", "question three"),
            ("assistant", "answer three"),
            ("user", "question four"),
            ("assistant", "answer four"),
        )
        result, cr = await mgr.compress(h)
        summaries = [
            m
            for m in result
            if isinstance(m.get("content"), str)
            and m.get("content").startswith("[Conversation summary]")
        ]
        assert len(summaries) == 1
        assert result[0] == system_msg
        assert result[1]["role"] == "system"
        assert len(result) == 6
        assert cr.compressed_count == 4
        assert cr.protected_count == 4
        assert cr.summary_added is True

    @pytest.mark.asyncio
    async def test_summary_replaces_the_previous_one_across_cycles(self) -> None:
        # A second compression replaces the prior summary row instead of
        # accumulating it (AC-5, the turn006_probe2.out repair).
        mock_http = self._mock_http(["Summary one.", "Summary two."])
        mgr = _make_manager(
            char_limit=1, compress_turns=2, protect_turns=1, http=mock_http
        )
        h = _history(
            ("user", "question one"),
            ("assistant", "answer one"),
            ("user", "question two"),
            ("assistant", "answer two"),
            ("user", "question three"),
            ("assistant", "answer three"),
            ("user", "question four"),
            ("assistant", "answer four"),
            ("user", "question five"),
            ("assistant", "answer five"),
        )
        result, _ = await mgr.compress(h)
        result, cr = await mgr.compress(result)
        summaries = [
            m
            for m in result
            if isinstance(m.get("content"), str)
            and m.get("content").startswith("[Conversation summary]")
        ]
        assert len(summaries) == 1
        assert summaries[0]["content"] == "[Conversation summary]\nSummary two."
        assert len(result) == 3
        assert cr.summary_added is True
        assert mgr.stat_compress_count == 2

    @pytest.mark.asyncio
    async def test_prior_summary_block_is_in_the_llm_prompt(self) -> None:
        # The prior summary is fed to the model in the prompt, not concatenated
        # by code (DR-002).
        mock_http = self._mock_http(["Summary one.", "Summary two."])
        mgr = _make_manager(
            char_limit=1, compress_turns=2, protect_turns=1, http=mock_http
        )
        h = _history(
            ("user", "question one"),
            ("assistant", "answer one"),
            ("user", "question two"),
            ("assistant", "answer two"),
            ("user", "question three"),
            ("assistant", "answer three"),
            ("user", "question four"),
            ("assistant", "answer four"),
            ("user", "question five"),
            ("assistant", "answer five"),
        )
        result, _ = await mgr.compress(h)
        result, _ = await mgr.compress(result)
        prompts = [
            call.kwargs["json"]["messages"][0]["content"]
            for call in mock_http.post.call_args_list
        ]
        assert "PREVIOUS SUMMARY" not in prompts[0]
        assert "PREVIOUS SUMMARY:" in prompts[1]
        assert "[Conversation summary]\nSummary one." in prompts[1]

    @pytest.mark.asyncio
    async def test_legacy_multiple_summary_rows_collapse_to_one(self) -> None:
        # Several legacy summary rows collapse into one condensed block (AC-5,
        # DR-002's repair path).
        mock_http = self._mock_http(["Summary one."])
        mgr = _make_manager(
            char_limit=1, compress_turns=2, protect_turns=1, http=mock_http
        )
        old_one: LLMMessage = {
            "role": "system",
            "content": "[Conversation summary]\nOld one.",
        }
        old_two: LLMMessage = {
            "role": "system",
            "content": "[Conversation summary]\nOld two.",
        }
        plain: LLMMessage = {"role": "system", "content": "You are helpful."}
        h = [old_one, old_two, plain] + _history(
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "q2"),
            ("assistant", "a2"),
            ("user", "q3"),
            ("assistant", "a3"),
            ("user", "q4"),
            ("assistant", "a4"),
        )
        result, cr = await mgr.compress(h)
        summaries = [
            m
            for m in result
            if isinstance(m.get("content"), str)
            and m.get("content").startswith("[Conversation summary]")
        ]
        assert len(summaries) == 1
        system_rows = [m for m in result if m.get("role") == "system"]
        assert plain in system_rows
        assert len(result) == 6
        assert cr.compressed_count == 4
        assert cr.protected_count == 4

    @pytest.mark.asyncio
    async def test_summary_chars_is_reported_and_the_no_shrink_warning_fires(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        # summary_chars is reported and a WARNING fires when the summary did not
        # shrink the context (AC-7).
        import logging

        mock_http = self._mock_http(["Summary."])
        mgr = _make_manager(
            char_limit=1, compress_turns=2, protect_turns=0, http=mock_http
        )
        h = _history(
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "q2"),
            ("assistant", "a2"),
        )
        with caplog.at_level(logging.INFO, logger="history_manager"):
            result, cr = await mgr.compress(h)
        assert len(result) == 1
        assert result[0]["content"].startswith("[Conversation summary]")
        assert cr.summary_chars == 31
        assert any("summary_chars=31" in r.message for r in caplog.records)
        assert any(
            "summary_chars" in r.message
            for r in caplog.records
            if r.levelno == logging.WARNING
        )


# ── config snapshot / restore pair (REQ-006) ──────────────────────────────────


class TestConfigSnapshotAndRestore:
    """apply_config is reversible through snapshot_config and restore_config."""

    def test_snapshot_covers_every_value_apply_config_changes(self) -> None:
        mgr = _make_manager(char_limit=1000, compress_turns=2, token_limit=0)

        snapshot = mgr.snapshot_config()

        assert snapshot.service == "history"
        assert snapshot.values["char_limit"] == 1000
        assert snapshot.values["compress_turns"] == 2
        assert snapshot.values["token_limit"] == 0
        assert isinstance(snapshot.values["selection_policy"], HistorySelectionPolicy)

    def test_restore_puts_the_pre_apply_limits_into_the_same_manager(self) -> None:
        mgr = _make_manager(char_limit=1000, compress_turns=2, token_limit=0)
        snapshot = mgr.snapshot_config()

        mgr.apply_config(char_limit=50, compress_turns=8, token_limit=100)
        mgr.restore_config(snapshot)

        assert mgr.compress_turns == 2
        restored = mgr.snapshot_config()
        assert restored.values["char_limit"] == 1000
        assert restored.values["token_limit"] == 0

    def test_restore_rebuilds_the_selection_policy_from_the_restored_turns(
        self,
    ) -> None:
        """Restoring the limits alone would leave a policy built from the failed values."""
        mgr = _make_manager(char_limit=1000, compress_turns=2, protect_turns=1)
        snapshot = mgr.snapshot_config()

        mgr.apply_config(compress_turns=8)
        failed_policy = mgr.snapshot_config().values["selection_policy"]
        mgr.restore_config(snapshot)

        policy = mgr.snapshot_config().values["selection_policy"]
        assert policy is not failed_policy
        # The rebuilt policy carries the restored compress_turns and the untouched
        # protect_turns, the same pair apply_config would have built it from.
        assert policy._compress_turns == 2
        assert policy._protect_turns == 1

    def test_restore_leaves_the_compression_counters_alone(self) -> None:
        """Counters are session state, not config-derived state (REQ-006)."""
        mgr = _make_manager(char_limit=1000, compress_turns=2)
        snapshot = mgr.snapshot_config()
        mgr.stat_compress_count = 3
        mgr.stat_fallback_truncate_count = 2

        mgr.apply_config(char_limit=50, compress_turns=8)
        mgr.restore_config(snapshot)

        assert mgr.stat_compress_count == 3
        assert mgr.stat_fallback_truncate_count == 2

    def test_apply_config_with_no_arguments_is_undone_by_the_snapshot(self) -> None:
        """A no-op apply still round-trips through the snapshot pair."""
        mgr = _make_manager(char_limit=1000, compress_turns=2, token_limit=0)
        snapshot = mgr.snapshot_config()

        mgr.apply_config()
        mgr.restore_config(snapshot)
        restored = mgr.snapshot_config()

        for key in ("char_limit", "compress_turns", "token_limit", "tokenize_url"):
            assert restored.values[key] == snapshot.values[key]
