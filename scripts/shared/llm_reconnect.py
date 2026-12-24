#!/usr/bin/env python3
"""scripts/shared/llm_reconnect.py — LLM SSE reconnect-aware streaming.

Caller-visible guarantees, one per streaming exit: normal completion returns the
`LLMResponse` only; completion after a reconnect carries only the final
attempt's content; retry exhaustion exits through `LLMTransportError` with
`partial_text` set from content that arrived before the failure, never as a
return; a stream that produced partial output is not reconnected; cancellation
propagates `asyncio.CancelledError` untranslated and produces no `partial_text`
(no survival guarantee, stated as current behavior). Ownership: a completed
answer is the `LLMResponse`; partial output exists only on
`LLMTransportError.partial_text` and is diagnostic.
"""

import asyncio
import logging
from collections.abc import Callable
from typing import Any, cast

import httpx

from shared.llm_exceptions import LLMTransportError
from shared.llm_sse_helpers import LlmSseHelpers
from shared.llm_sse_stream import LlmSseStreamHandler
from shared.types import AccumulatedToolCall, LLMMessage, LLMResponse

logger = logging.getLogger(__name__)

# finish_reason, content parts, tool calls by index, parse error count
type _Received = tuple[str | None, list[str], dict[int, AccumulatedToolCall], int]


class LlmPayloadHandler:
    """Construct LLM request payloads and parse responses."""

    @staticmethod
    def _require_dict_field(value: object, field_repr: str) -> dict[str, Any]:
        """Validate that a raw response field is a dict; raise ValueError with field context."""
        if not isinstance(value, dict):
            raise ValueError(f"Unexpected LLM response: {field_repr} is not a dict")
        return value

    @staticmethod
    def parse_response(
        raw: dict[str, Any],
        on_usage: Callable[[int, int], None] | None = None,
    ) -> LLMResponse:
        """Validate and parse raw LLM JSON into LLMResponse DTO; raises ValueError on schema mismatch."""
        choices = raw.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ValueError("Unexpected LLM response: missing or empty 'choices'")
        choice = LlmPayloadHandler._require_dict_field(choices[0], "choices[0]")
        message_raw = LlmPayloadHandler._require_dict_field(
            choice.get("message"), "'message'"
        )
        finish_reason = choice.get("finish_reason")
        if finish_reason is not None and not isinstance(finish_reason, str):
            finish_reason = None
        usage = LlmSseHelpers.parse_usage(raw, on_usage)
        return LLMResponse(
            message=cast(LLMMessage, message_raw),
            finish_reason=finish_reason,
            usage=usage,
        )


class LlmReconnectHandler:
    """Handle reconnect-aware SSE streaming for LLM connections."""

    @staticmethod
    def resolve_retryable(
        e: LLMTransportError,
        heartbeat_timeout_retry: bool,
        malformed_chunk_retry: bool,
    ) -> bool:
        """Return effective retryable flag."""
        if e.kind == "HEARTBEAT_TIMEOUT":
            return heartbeat_timeout_retry
        if e.kind == "MALFORMED_SSE_FRAME":
            return malformed_chunk_retry
        return e.retryable

    @staticmethod
    def _evaluate_stream_error(
        e: LLMTransportError,
        content_parts: list[str],
        tool_calls_map: dict[int, AccumulatedToolCall],
        heartbeat_timeout_retry: bool,
        malformed_chunk_retry: bool,
        heartbeat_timeout_count: int,
    ) -> tuple[bool, int]:
        """Evaluate a stream error: update heartbeat-timeout count, decide whether to retry.

        Returns (should_retry, updated_heartbeat_timeout_count). Mutates
        `e.stat_heartbeat_timeouts` for HEARTBEAT_TIMEOUT errors so the count is visible on
        the exception if it is re-raised.
        """
        has_partial = (
            bool(content_parts) or bool(tool_calls_map) or bool(e.partial_text)
        )
        effective_retryable = LlmReconnectHandler.resolve_retryable(
            e,
            heartbeat_timeout_retry,
            malformed_chunk_retry,
        )
        if e.kind == "HEARTBEAT_TIMEOUT":
            heartbeat_timeout_count += 1
            e.stat_heartbeat_timeouts = heartbeat_timeout_count
        should_retry = not has_partial and effective_retryable
        return should_retry, heartbeat_timeout_count

    @staticmethod
    async def _receive_with_reconnect(
        http: httpx.AsyncClient,
        url: str,
        history: list[LLMMessage],
        tool_defs: list[dict[str, Any]],
        temperature: float,
        max_tokens: int,
        malformed_retry: int,
        heartbeat_timeout: float,
        reconnect_max: int,
        retry_base_delay: float,
        llm_stream_retry_on_heartbeat_timeout: bool,
        llm_stream_retry_on_malformed_chunk: bool,
        on_token: Callable[[str], None] | None = None,
        on_usage: Callable[[int, int], None] | None = None,
    ) -> tuple[_Received, int, int]:
        """Read one stream, reconnecting on retryable transport errors.

        Returns the received parts, the reconnect count, and the heartbeat timeout count.
        """
        content_parts: list[str] = []
        tool_calls_map: dict[int, AccumulatedToolCall] = {}
        finish_reason: str | None = None
        reconnect_count = 0
        heartbeat_timeout_count = 0
        parse_errors = 0
        for attempt in range(reconnect_max + 1):
            try:
                (
                    finish_reason,
                    content_parts,
                    tool_calls_map,
                    attempt_parse_errors,
                ) = await LlmSseStreamHandler.stream_once(
                    http,
                    url,
                    history,
                    tool_defs,
                    temperature,
                    max_tokens,
                    malformed_retry,
                    heartbeat_timeout,
                    llm_stream_retry_on_heartbeat_timeout,
                    on_token=on_token,
                    on_usage=on_usage,
                )
                parse_errors += attempt_parse_errors
                break  # success
            except LLMTransportError as e:
                should_retry, heartbeat_timeout_count = (
                    LlmReconnectHandler._evaluate_stream_error(
                        e,
                        content_parts,
                        tool_calls_map,
                        llm_stream_retry_on_heartbeat_timeout,
                        llm_stream_retry_on_malformed_chunk,
                        heartbeat_timeout_count,
                    )
                )
                if not should_retry:
                    raise
                if attempt >= reconnect_max:
                    raise
                reconnect_count += 1
                delay = retry_base_delay * (2**attempt)
                logger.warning(
                    "SSE error (attempt %d/%d): %s, reconnecting in %.1fs",
                    attempt + 1,
                    reconnect_max + 1,
                    e.kind,
                    delay,
                )
                await asyncio.sleep(delay)
                content_parts.clear()
                tool_calls_map.clear()

        received = (finish_reason, content_parts, tool_calls_map, parse_errors)
        return received, reconnect_count, heartbeat_timeout_count

    @staticmethod
    async def stream(
        http: httpx.AsyncClient,
        url: str,
        history: list[LLMMessage],
        tool_defs: list[dict[str, Any]],
        temperature: float,
        max_tokens: int,
        malformed_retry: int,
        heartbeat_timeout: float,
        reconnect_max: int,
        retry_base_delay: float,
        llm_stream_retry_on_heartbeat_timeout: bool,
        llm_stream_retry_on_malformed_chunk: bool,
        on_token: Callable[[str], None] | None = None,
        on_usage: Callable[[int, int], None] | None = None,
    ) -> tuple[LLMResponse, int, int, int]:
        """Stream a chat completion via SSE; returns (LLMResponse, reconnect_count, heartbeat_timeout_count, parse_errors); raises LLMTransportError with partial_text on failure."""
        (
            received,
            reconnect_count,
            heartbeat_timeout_count,
        ) = await LlmReconnectHandler._receive_with_reconnect(
            http,
            url,
            history,
            tool_defs,
            temperature,
            max_tokens,
            malformed_retry,
            heartbeat_timeout,
            reconnect_max,
            retry_base_delay,
            llm_stream_retry_on_heartbeat_timeout,
            llm_stream_retry_on_malformed_chunk,
            on_token=on_token,
            on_usage=on_usage,
        )
        finish_reason, content_parts, tool_calls_map, parse_errors = received

        if content_parts and on_token:
            on_token("\n")
        raw = LlmSseHelpers.build_stream_response(
            content_parts, tool_calls_map, finish_reason
        )
        llm_response = LlmPayloadHandler.parse_response(raw, on_usage)
        return (
            llm_response,
            reconnect_count,
            heartbeat_timeout_count,
            parse_errors,
        )
