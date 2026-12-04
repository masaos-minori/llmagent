"""
tests/test_token_counter.py
Unit tests for shared/token_counter.py.

httpx.AsyncClient is mocked so no real HTTP calls are made.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import httpx
import orjson
import pytest
from shared.token_counter import (
    TOKENIZE_URL_FIELD_PATH,
    TokenizerUnavailableError,
    _estimate_chars,
    _extract_n_tokens,
    _serialise_for_tokenize,
    _WarnOnce,
    get_exact_token_count,
    get_token_count,
)
from shared.token_estimation import estimate_tokens as _estimate_tokens
from shared.types import LLMMessage


def _history(*pairs: tuple[str, str]) -> list[LLMMessage]:
    return [{"role": r, "content": c} for r, c in pairs]


def _make_http(*, status: int = 200, body: dict | None = None) -> httpx.AsyncClient:
    """Build a mock AsyncClient that returns the given status/body."""
    mock = AsyncMock(spec=httpx.AsyncClient)
    response = MagicMock()
    response.status_code = status
    response.content = orjson.dumps(body or {})
    response.json.return_value = body or {}
    if status >= 400:
        response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=response
        )
    else:
        response.raise_for_status.return_value = None
    mock.post.return_value = response
    return mock


# ── _estimate_chars ────────────────────────────────────────────────────────────


def test_estimate_chars_empty() -> None:
    assert _estimate_chars([]) == 0


def test_estimate_chars_counts_content() -> None:
    msgs: list[LLMMessage] = [{"role": "user", "content": "hello"}]
    assert _estimate_chars(msgs) == 5


def test_estimate_chars_counts_tool_calls() -> None:
    tc = {"id": "c1", "function": {"name": "f", "arguments": "{}"}}
    msgs: list[LLMMessage] = [
        {"role": "assistant", "content": None, "tool_calls": [tc]}
    ]
    expected = len(orjson.dumps(tc))
    assert _estimate_chars(msgs) == expected


# ── _serialise_for_tokenize ────────────────────────────────────────────────────


def test_serialise_includes_role_prefix() -> None:
    msgs = _history(("user", "hello"))
    result = _serialise_for_tokenize(msgs)
    assert result == "user: hello"


def test_serialise_skips_empty_content() -> None:
    from shared.json_utils import dumps as _json_dumps

    tc = {"id": "c1", "function": {"name": "f", "arguments": "{}"}}
    msgs: list[LLMMessage] = [
        {"role": "assistant", "content": None, "tool_calls": [tc]}
    ]
    result = _serialise_for_tokenize(msgs)
    assert "assistant:" not in result
    # _serialise_for_tokenize uses _json_dumps (OPT_SORT_KEYS); match same encoding
    assert _json_dumps(tc) in result


# ── _extract_n_tokens ──────────────────────────────────────────────────────────


def test_extract_n_tokens_prefers_n_tokens_field() -> None:
    assert _extract_n_tokens({"n_tokens": 7, "tokens": [1, 2, 3]}) == 7


def test_extract_n_tokens_falls_back_to_tokens_list() -> None:
    assert _extract_n_tokens({"tokens": [1, 2, 3, 4]}) == 4


def test_extract_n_tokens_zero_with_tokens_list_uses_list_length() -> None:
    assert _extract_n_tokens({"n_tokens": 0, "tokens": [1, 2]}) == 2


def test_extract_n_tokens_returns_zero_when_neither_field_usable() -> None:
    assert _extract_n_tokens({}) == 0
    assert _extract_n_tokens({"n_tokens": 0, "tokens": "not-a-list"}) == 0


# ── get_token_count — tokenize_url="" (disabled) ───────────────────────────────


@pytest.mark.asyncio
async def test_empty_url_returns_fallback() -> None:

    http = AsyncMock(spec=httpx.AsyncClient)
    msgs = _history(("user", "1234"))  # 4 chars → 1 token
    count, is_exact = await get_token_count(msgs, "", http, timeout=1.0)
    assert count == 1
    assert is_exact is False
    http.post.assert_not_called()


# ── get_token_count — normal response ─────────────────────────────────────────


@pytest.mark.asyncio
async def test_successful_tokenize_n_tokens() -> None:

    http = _make_http(body={"n_tokens": 42, "tokens": list(range(42))})
    msgs = _history(("user", "test"))
    count, is_exact = await get_token_count(msgs, "http://host/tokenize", http)
    assert count == 42
    assert is_exact is True


@pytest.mark.asyncio
async def test_successful_tokenize_tokens_list_fallback() -> None:
    """When n_tokens is absent, len(tokens) is used."""

    http = _make_http(body={"tokens": [1, 2, 3]})
    msgs = _history(("user", "abc"))
    count, is_exact = await get_token_count(msgs, "http://host/tokenize", http)
    assert count == 3
    assert is_exact is True


# ── get_token_count — error handling ─────────────────────────────────────────


@pytest.mark.asyncio
async def test_http_error_falls_back_to_chars4() -> None:

    http = _make_http(status=503)
    msgs = _history(("user", "abcd"))  # 4 chars → 1 token
    count, is_exact = await get_token_count(msgs, "http://host/tokenize", http)
    assert count == 1
    assert is_exact is False


@pytest.mark.asyncio
async def test_timeout_falls_back_to_chars4() -> None:

    http = AsyncMock(spec=httpx.AsyncClient)
    http.post.side_effect = httpx.TimeoutException("timed out")
    msgs = _history(("user", "abcd"))
    count, is_exact = await get_token_count(msgs, "http://host/tokenize", http)
    assert count == 1
    assert is_exact is False


@pytest.mark.asyncio
async def test_n_tokens_zero_falls_back() -> None:
    """n_tokens=0 with empty tokens list should fall back."""

    http = _make_http(body={"n_tokens": 0, "tokens": []})
    msgs = _history(("user", "abcd"))
    count, is_exact = await get_token_count(msgs, "http://host/tokenize", http)
    assert count == 1
    assert is_exact is False


@pytest.mark.asyncio
async def test_response_missing_both_fields_falls_back() -> None:
    """Neither n_tokens nor tokens present -> _fetch_token_count returns 0, falls back."""

    http = _make_http(body={})
    msgs = _history(("user", "abcd"))  # 4 chars -> 1 token
    count, is_exact = await get_token_count(msgs, "http://host/tokenize", http)
    assert count == 1
    assert is_exact is False


# ── get_token_count — warn-once behaviour ─────────────────────────────────────


@pytest.mark.asyncio
async def test_warn_only_once_on_repeated_failure(
    caplog: pytest.LogCaptureFixture,
) -> None:
    http = AsyncMock(spec=httpx.AsyncClient)
    http.post.side_effect = httpx.ConnectError("refused")
    msgs = _history(("user", "x" * 8))
    warn_once = _WarnOnce()
    import logging

    with caplog.at_level(logging.WARNING, logger="shared.token_counter"):
        await get_token_count(msgs, "http://host/tokenize", http, warn_once=warn_once)
        await get_token_count(msgs, "http://host/tokenize", http, warn_once=warn_once)
    warnings = [r for r in caplog.records if "unavailable" in r.message]
    assert len(warnings) == 1


@pytest.mark.asyncio
async def test_warn_once_resets_after_subsequent_success(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A successful call after a failure resets warn_once so the next failure warns again."""
    import logging

    http = AsyncMock(spec=httpx.AsyncClient)
    msgs = _history(("user", "x" * 8))
    warn_once = _WarnOnce()

    with caplog.at_level(logging.WARNING, logger="shared.token_counter"):
        http.post.side_effect = httpx.ConnectError("refused")
        await get_token_count(msgs, "http://host/tokenize", http, warn_once=warn_once)

        success_response = MagicMock()
        success_response.status_code = 200
        success_response.content = orjson.dumps({"n_tokens": 5})
        success_response.raise_for_status.return_value = None
        http.post.side_effect = None
        http.post.return_value = success_response
        count, is_exact = await get_token_count(
            msgs, "http://host/tokenize", http, warn_once=warn_once
        )
        assert count == 5
        assert is_exact is True

        http.post.side_effect = httpx.ConnectError("refused")
        await get_token_count(msgs, "http://host/tokenize", http, warn_once=warn_once)

    warnings = [r for r in caplog.records if "unavailable" in r.message]
    assert len(warnings) == 2


# ── _estimate_tokens ───────────────────────────────────────────────────────────


def test_estimate_tokens_empty() -> None:
    total, breakdown = _estimate_tokens([])
    assert total == 0
    assert breakdown == {"text": 0, "tool_calls": 0, "system": 0}


def test_estimate_tokens_text_only() -> None:
    msgs: list[LLMMessage] = [{"role": "user", "content": "hello world"}]
    total, breakdown = _estimate_tokens(msgs)
    assert breakdown["text"] > 0
    assert breakdown["tool_calls"] == 0
    assert breakdown["system"] == 0
    assert total == breakdown["text"]


def test_estimate_tokens_tool_calls() -> None:
    tc = {"id": "c1", "function": {"name": "f", "arguments": "{}"}}
    msgs: list[LLMMessage] = [
        {"role": "assistant", "content": None, "tool_calls": [tc]}
    ]
    total, breakdown = _estimate_tokens(msgs)
    assert breakdown["tool_calls"] > 0
    assert breakdown["text"] == 0
    assert breakdown["system"] == 0
    assert total == breakdown["tool_calls"]


def test_estimate_tokens_system_message() -> None:
    msgs: list[LLMMessage] = [
        {"role": "system", "content": "You are a helpful assistant."}
    ]
    total, breakdown = _estimate_tokens(msgs)
    assert breakdown["system"] > 0
    assert breakdown["text"] == 0
    assert breakdown["tool_calls"] == 0
    assert total == breakdown["system"]


def test_estimate_tokens_system_message_empty_content() -> None:
    """A system message with empty content contributes nothing to any category."""
    msgs: list[LLMMessage] = [{"role": "system", "content": ""}]
    total, breakdown = _estimate_tokens(msgs)
    assert total == 0
    assert breakdown == {"text": 0, "tool_calls": 0, "system": 0}


def test_estimate_tokens_user_message_empty_content() -> None:
    """A non-system, non-tool-call message with empty content contributes nothing."""
    msgs: list[LLMMessage] = [{"role": "user", "content": ""}]
    total, breakdown = _estimate_tokens(msgs)
    assert total == 0
    assert breakdown == {"text": 0, "tool_calls": 0, "system": 0}


def test_estimate_tokens_mixed_history() -> None:
    msgs: list[LLMMessage] = [
        {"role": "system", "content": "Be helpful"},
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi there!"},
    ]
    total, breakdown = _estimate_tokens(msgs)
    assert total > 0
    assert breakdown["system"] > 0
    assert breakdown["text"] > 0
    assert breakdown["tool_calls"] == 0
    assert total == breakdown["system"] + breakdown["text"] + breakdown["tool_calls"]


def test_estimate_tokens_assistant_with_tool_calls_and_content() -> None:
    tc = {"id": "c1", "function": {"name": "f", "arguments": "{}"}}
    msgs: list[LLMMessage] = [
        {"role": "assistant", "content": "Let me check.", "tool_calls": [tc]}
    ]
    total, breakdown = _estimate_tokens(msgs)
    assert breakdown["text"] > 0
    assert breakdown["tool_calls"] > 0
    assert breakdown["system"] == 0
    assert total == breakdown["text"] + breakdown["tool_calls"]


def test_estimate_tokens_ratio_text_vs_tool_call() -> None:
    """Tool call JSON should have a lower chars/token ratio than text."""
    text_msg: list[LLMMessage] = [{"role": "user", "content": "a" * 40}]
    total_text, bd_text = _estimate_tokens(text_msg)

    tc = {"id": "c1", "function": {"name": "f", "arguments": "{}" * 10}}
    tool_msg: list[LLMMessage] = [
        {"role": "assistant", "content": None, "tool_calls": [tc]}
    ]
    total_tool, bd_tool = _estimate_tokens(tool_msg)

    assert total_text > 0
    assert total_tool > 0
    # Tool call JSON (2.5 ratio) should yield more tokens per char than text (4.0 ratio)
    text_ratio = len("a" * 40) / total_text if total_text > 0 else float("inf")
    tool_json_len = len(orjson.dumps(tc))
    tool_ratio = tool_json_len / total_tool if total_tool > 0 else float("inf")
    assert tool_ratio < text_ratio


@pytest.mark.asyncio
async def test_get_token_count_uses_estimate_tokens() -> None:
    """Verify get_token_count falls back to _estimate_tokens when URL is empty."""

    http = AsyncMock(spec=httpx.AsyncClient)
    msgs: list[LLMMessage] = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "hello"},
    ]
    count, is_exact = await get_token_count(msgs, "", http, timeout=1.0)
    assert is_exact is False
    expected_total, _ = _estimate_tokens(msgs)
    assert count == expected_total
    http.post.assert_not_called()


# ── get_exact_token_count — fail closed for a budget decision ──────────────────

# The reason code is supplied by the caller, so the leaf module does not name the
# agent-layer codes; this is the code the enforcement point passes.
_REASON = "tokenizer_failure"
_TEXT_WITH_CONTENT = "assistant: secret-token-value"


@pytest.mark.asyncio
async def test_exact_count_fails_closed_for_empty_url() -> None:
    http = AsyncMock(spec=httpx.AsyncClient)
    with pytest.raises(TokenizerUnavailableError) as exc_info:
        await get_exact_token_count(
            _TEXT_WITH_CONTENT, "", http, timeout=1.0, reason=_REASON, category_count=2
        )
    assert exc_info.value.reason == _REASON
    assert exc_info.value.field_path == TOKENIZE_URL_FIELD_PATH
    assert exc_info.value.category_count == 2
    http.post.assert_not_called()


@pytest.mark.asyncio
async def test_exact_count_fails_closed_for_unreachable_endpoint() -> None:
    http = AsyncMock(spec=httpx.AsyncClient)
    http.post.side_effect = httpx.ConnectError("unreachable")
    with pytest.raises(TokenizerUnavailableError) as exc_info:
        await get_exact_token_count(
            _TEXT_WITH_CONTENT,
            "http://host/tokenize",
            http,
            timeout=1.0,
            reason=_REASON,
            category_count=7,
        )
    assert exc_info.value.reason == _REASON
    assert isinstance(exc_info.value.__cause__, httpx.ConnectError)


@pytest.mark.asyncio
async def test_exact_count_fails_closed_for_status_error() -> None:
    http = _make_http(status=503)
    with pytest.raises(TokenizerUnavailableError):
        await get_exact_token_count(
            _TEXT_WITH_CONTENT,
            "http://host/tokenize",
            http,
            timeout=1.0,
            reason=_REASON,
        )


@pytest.mark.asyncio
async def test_exact_count_fails_closed_for_unusable_response() -> None:
    """n_tokens=0 with no usable tokens list cannot support a decision."""

    http = _make_http(body={"n_tokens": 0, "tokens": []})
    with pytest.raises(TokenizerUnavailableError):
        await get_exact_token_count(
            _TEXT_WITH_CONTENT,
            "http://host/tokenize",
            http,
            timeout=1.0,
            reason=_REASON,
        )


@pytest.mark.asyncio
async def test_exact_count_returns_the_exact_value() -> None:
    http = _make_http(body={"n_tokens": 42, "tokens": list(range(42))})
    count = await get_exact_token_count(
        _TEXT_WITH_CONTENT, "http://host/tokenize", http, timeout=1.0, reason=_REASON
    )
    assert count == 42


@pytest.mark.asyncio
async def test_the_failure_signal_holds_aggregate_values_only() -> None:
    """No counted text enters the exception: fields are the code, path and count."""

    exc = TokenizerUnavailableError(_REASON, category_count=3)
    assert {name for name in vars(exc) if not name.startswith("_")} == {
        "reason",
        "field_path",
        "category_count",
    }
    message = str(exc)
    assert "secret-token-value" not in message
    assert message == (
        "tokenizer unavailable: reason=tokenizer_failure field=llm.tokenize_url count=3"
    )


@pytest.mark.asyncio
async def test_the_display_path_still_falls_back_to_the_estimate() -> None:
    """The same empty URL is a display fallback and a decision failure: two contracts."""

    http = AsyncMock(spec=httpx.AsyncClient)
    msgs = _history(("user", "abcd"))
    count, is_exact = await get_token_count(msgs, "", http, timeout=1.0)
    assert is_exact is False
    assert count == _estimate_tokens(msgs)[0]
    with pytest.raises(TokenizerUnavailableError):
        await get_exact_token_count("", "", http, timeout=1.0, reason=_REASON)
