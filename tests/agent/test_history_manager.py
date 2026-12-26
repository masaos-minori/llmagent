"""tests/agent/test_history_manager.py

History size measurement of HistoryManager.
"""

from __future__ import annotations

from typing import cast
from unittest.mock import AsyncMock

import httpx
import orjson
from agent.history import HistoryManager
from shared.types import LLMMessage


def _make_manager() -> HistoryManager:
    return HistoryManager(AsyncMock(spec=httpx.AsyncClient), "http://llm", 0.1, 200)


def _history(*pairs: tuple[str, str]) -> list[LLMMessage]:
    return [
        cast("LLMMessage", {"role": role, "content": content})
        for role, content in pairs
    ]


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
            cast(
                "LLMMessage",
                {"role": "assistant", "content": None, "tool_calls": [tc]},
            )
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
