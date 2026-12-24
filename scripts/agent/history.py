#!/usr/bin/env python3
"""scripts/agent/history.py

Conversation summary producer and history size measurement.

The stored conversation is never rewritten (ADR-021): this module only turns rows
into the text of the one conversation summary. Which rows the summary covers is
decided by `agent/context_assembly.py`.
"""

import logging
from collections.abc import Callable
from typing import cast

import httpx
from shared.json_utils import (
    extract_llm_content,
    parse_http_json,
    tool_call_serialized_length,
)
from shared.token_estimation import estimate_tokens
from shared.types import LLMMessage

from agent.reduction_state import summary_content

logger = logging.getLogger(__name__)

_ROW_MAX_CHARS = 300
_ARGUMENTS_MAX_CHARS = 200

# The headings of ADR-021 DD-12.
SUMMARY_HEADINGS = (
    "Goal",
    "Decisions",
    "Constraints",
    "Changed files",
    "Open items",
    "Failures",
)


class HistoryCompressionError(RuntimeError):
    """Raised when LLM-based history compression fails."""


class HistoryManager:
    """Produces the conversation summary and measures history size."""

    def __init__(
        self,
        http: httpx.AsyncClient,
        llm_url: str,
        compress_temperature: float,
        compress_max_tokens: int,
        on_compress: Callable[[int], None] | None = None,
    ) -> None:
        """Initialize the summary producer with its LLM parameters."""
        self._http = http
        self._llm_url = llm_url
        self._compress_temperature = compress_temperature
        self._compress_max_tokens = compress_max_tokens
        self._on_compress = on_compress
        # Cumulative summary count for this session
        self.stat_compress_count: int = 0
        # Cumulative count of reductions that dropped turns without a summary
        self.stat_fallback_truncate_count: int = 0

    def count_chars(self, history: list[LLMMessage]) -> int:
        """Total characters of content and serialised tool_calls in a history list."""
        total = 0
        for msg in history:
            total += len(str(msg.get("content") or ""))
            for tc in msg.get("tool_calls") or []:
                total += tool_call_serialized_length(tc)
        return total

    def count_tokens(
        self,
        history: list[LLMMessage],
        last_input_tokens: int | None = None,
    ) -> int:
        """Token count for display: ``last_input_tokens`` when given, else an estimate."""
        if last_input_tokens is not None:
            return last_input_tokens
        return estimate_tokens(history)[0]

    async def summarize(
        self, previous_summary: str, rows: list[LLMMessage]
    ) -> str | None:
        """Return the content of the new summary row, or None when none can be made.

        The summary is regenerated from the previous one and the newly covered rows.
        """
        transcript = self._build_history_text(rows)
        if previous_summary:
            transcript = f"PREVIOUS SUMMARY:\n{previous_summary}\n\n{transcript}"
        try:
            text = await self._call_compress_llm(transcript)
        except HistoryCompressionError as e:
            logger.warning("History summary failed: %s", e)
            return None
        self.stat_compress_count += 1
        logger.info("History summarized: %d messages", len(rows))
        if self._on_compress:
            self._on_compress(len(rows))
        return summary_content(text)

    def _build_history_text(self, messages: list[LLMMessage]) -> str:
        """Render messages as a transcript that keeps tool names and arguments."""
        lines: list[str] = []
        for message in messages:
            content = str(message.get("content") or "")[:_ROW_MAX_CHARS]
            lines.append(f"{message['role'].upper()}: {content}")
            for call in message.get("tool_calls") or []:
                function = cast("dict", call).get("function") or {}
                arguments = str(function.get("arguments", ""))[:_ARGUMENTS_MAX_CHARS]
                lines.append(f"TOOL CALL: {function.get('name')}({arguments})")
        return "\n".join(lines)

    async def _call_compress_llm(self, history_text: str) -> str:
        """Send history_text to the chat LLM and return the summary text."""
        headings = ", ".join(SUMMARY_HEADINGS)
        prompt = (
            "Summarize the following conversation history. Use exactly these headings,"
            f" in this order: {headings}. Write 'none' under a heading with nothing to"
            f" report.\n\n{history_text}"
        )
        try:
            resp = await self._http.post(
                self._llm_url,
                json={
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": self._compress_temperature,
                    "max_tokens": self._compress_max_tokens,
                },
            )
            resp.raise_for_status()
            data = parse_http_json(resp)
            raw_content = extract_llm_content(data)
            if not raw_content:
                raise HistoryCompressionError(
                    "Context compression: LLM returned empty summary"
                )
            return cast(str, raw_content)
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
            raise HistoryCompressionError(f"Context compression failed: {e}") from e
