"""
tests/test_token_counter.py
Unit tests for shared/token_counter.py.

httpx.AsyncClient is mocked so no real HTTP calls are made.
"""

from __future__ import annotations

from typing import cast
from unittest.mock import AsyncMock, MagicMock

import httpx
import orjson
import pytest
from shared.token_counter import (
    TOKENIZE_URL_FIELD_PATH,
    TokenizerUnavailableError,
    _extract_n_tokens,
    _serialise_for_tokenize,
    get_exact_token_count,
)
from shared.token_estimation import estimate_tokens as _estimate_tokens
from shared.types import LLMMessage, ToolCallDict


def _history(*pairs: tuple[str, str]) -> list[LLMMessage]:
    return [cast("LLMMessage", {"role": r, "content": c}) for r, c in pairs]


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


# ── _serialise_for_tokenize ────────────────────────────────────────────────────


def test_serialise_includes_role_prefix() -> None:
    msgs = _history(("user", "hello"))
    result = _serialise_for_tokenize(msgs)
    assert result == "user: hello"


def test_serialise_skips_empty_content() -> None:
    from shared.json_utils import dumps as _json_dumps

    tc: ToolCallDict = cast(
        "ToolCallDict",
        {"id": "c1", "function": {"name": "f", "arguments": "{}"}},
    )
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
    tc: ToolCallDict = cast(
        "ToolCallDict",
        {"id": "c1", "function": {"name": "f", "arguments": "{}"}},
    )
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
    tc: ToolCallDict = cast(
        "ToolCallDict",
        {"id": "c1", "function": {"name": "f", "arguments": "{}"}},
    )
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

    tc: ToolCallDict = cast(
        "ToolCallDict",
        {"id": "c1", "function": {"name": "f", "arguments": "{}" * 10}},
    )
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
async def test_exact_count_uses_the_tokens_list_without_n_tokens() -> None:
    http = _make_http(body={"tokens": [1, 2, 3]})
    count = await get_exact_token_count(
        _TEXT_WITH_CONTENT, "http://host/tokenize", http, reason=_REASON
    )
    assert count == 3


@pytest.mark.asyncio
async def test_exact_count_fails_closed_for_response_missing_both_fields() -> None:
    http = _make_http(body={})
    with pytest.raises(TokenizerUnavailableError):
        await get_exact_token_count(
            _TEXT_WITH_CONTENT, "http://host/tokenize", http, reason=_REASON
        )


@pytest.mark.asyncio
async def test_exact_count_fails_closed_for_timeout() -> None:
    http = AsyncMock(spec=httpx.AsyncClient)
    http.post.side_effect = httpx.TimeoutException("timed out")
    with pytest.raises(TokenizerUnavailableError):
        await get_exact_token_count(
            _TEXT_WITH_CONTENT, "http://host/tokenize", http, reason=_REASON
        )
