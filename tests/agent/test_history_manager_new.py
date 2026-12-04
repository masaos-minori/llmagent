from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.context_budget import REASON_TOKENIZER_FAILURE
from agent.history import (
    HistoryManager,
)


@pytest.fixture
def mock_http():
    return MagicMock()


@pytest.fixture
def history_manager(mock_http):
    # char_limit=100, compress_turns=1, compress_temperature=0.0, compress_max_tokens=10, tokenize_url=""
    return HistoryManager(
        http=mock_http,
        llm_url="http://localhost:11434/api/chat",
        char_limit=100,
        compress_turns=1,
        compress_temperature=0.0,
        compress_max_tokens=10,
        protect_turns=1,  # n_protect = 2
    )


@pytest.mark.asyncio
async def test_compress_token_overflow_fallback_on_none(history_manager, mock_http):
    # Setup: under char limit, but over token limit, and enough turns to compress.
    # Per REQ-001 a token-only overflow with an unavailable summarizer falls back
    # to unit-drop truncation instead of returning the unchanged history.
    # n_protect = 2, n_compress = 2. Need len(turn_msgs) > 4.
    history = []
    for i in range(5):
        history.append({"role": "user", "content": f"msg {i}"})
        history.append({"role": "assistant", "content": f"resp {i}"})

    history_manager._call_compress_llm = AsyncMock(return_value=None)

    # Ensure we are under char limit but over token limit
    history_manager._char_limit = 1000
    history_manager._token_limit = 1

    # The decision reads the exact count only, so this fixture has to supply it;
    # two values so the decision reading and the post-stage reading stay distinct.
    stub = AsyncMock(side_effect=[1000, 120])
    with patch("agent.history.get_exact_token_count", stub):
        result_history, result = await history_manager.compress(history)

    assert result.is_fallback is True
    assert result.error is None
    assert result.compressed_count > 0
    assert len(result_history) < len(history)


@pytest.mark.asyncio
async def test_compress_token_overflow_records_fail_closed_reason_without_exact_count(
    history_manager, mock_http
):
    # With no exact count the stage cannot decide, so the fail-closed reason is recorded
    # and nothing is reduced; the estimate is never used for the decision.
    history = []
    for i in range(5):
        history.append({"role": "user", "content": f"msg {i}"})
        history.append({"role": "assistant", "content": f"resp {i}"})

    history_manager._call_compress_llm = AsyncMock(return_value=None)
    history_manager._char_limit = 1000
    history_manager._token_limit = 1

    # mock_http returns no usable response, so the tokenizer is unavailable here.
    result_history, result = await history_manager.compress(history)

    assert result.error == REASON_TOKENIZER_FAILURE
    assert result.is_fallback is False
    assert result.compressed_count == 0
    assert len(result_history) == len(history)


@pytest.mark.asyncio
async def test_compress_returns_fallback_on_none_and_over_limit(
    history_manager, mock_http
):
    # Setup: over limit, but enough turns to compress
    history = []
    for i in range(5):
        history.append({"role": "user", "content": f"msg {i} " * 20})  # make it long
        history.append({"role": "assistant", "content": f"resp {i} " * 20})

    history_manager._call_compress_llm = AsyncMock(return_value=None)

    # Ensure we are over char limit
    history_manager._char_limit = 10

    result_history, result = await history_manager.compress(history)

    assert result.is_fallback is True
    assert len(result_history) < len(history)
