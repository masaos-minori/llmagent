#!/usr/bin/env python3
"""scripts/shared/llm_sse_stream.py — LLM SSE streaming and byte reading."""

import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from typing import Any

import httpx

from shared.llm_exceptions import LLMTransportError
from shared.llm_sse_helpers import LlmSseHelpers
from shared.sse_parser import RobustSSEParser, _anext_or_done
from shared.types import AccumulatedToolCall, LLMMessage

logger = logging.getLogger(__name__)


# HTTP status codes treated as transient (safe to retry): 429 Too Many Requests,
# 503 Service Unavailable.
_RETRYABLE_HTTP_STATUS_CODES = (429, 503)


class LlmTransportErrorHandler:
    """Static methods for translating HTTP/stream errors into LLMTransportError."""

    @staticmethod
    def raise_http_status_error(e: httpx.HTTPStatusError, url: str) -> None:
        """Convert an httpx HTTP status error into LLMTransportError and raise it."""
        code = e.response.status_code
        retryable = code in _RETRYABLE_HTTP_STATUS_CODES
        raise LLMTransportError(
            kind="HTTP_STATUS_RETRYABLE" if retryable else "HTTP_STATUS_FATAL",
            phase="pre_stream",
            url=url,
            status_code=code,
            retryable=retryable,
        ) from e

    @staticmethod
    def translate_stream_error(e: Exception, url: str) -> LLMTransportError:
        """Translate a stream-level exception into LLMTransportError.

        HTTP status errors are handled separately in raise_http_status_error.
        """
        if isinstance(e, httpx.ConnectError | httpx.ConnectTimeout | httpx.PoolTimeout):
            return LLMTransportError(
                kind="CONNECT_ERROR",
                phase="pre_stream",
                url=url,
                retryable=True,
                detail=str(e),
            )
        if isinstance(e, httpx.ReadTimeout):
            return LLMTransportError(
                kind="READ_TIMEOUT",
                phase="in_stream",
                url=url,
                retryable=True,
                detail=str(e),
            )
        return LLMTransportError(
            kind="UNKNOWN_STREAM_ERROR",
            phase="in_stream",
            url=url,
            retryable=False,
            detail=str(e),
        )


class LlmSseStreamHandler:
    """Handle SSE streaming for LLM connections."""

    @staticmethod
    async def read_next_chunk(
        byte_iter: AsyncIterator[bytes],
        heartbeat_timeout: float,
        url: str,
        llm_stream_retry_on_heartbeat_timeout: bool,
    ) -> tuple[bytes, bool]:
        """Await the next raw chunk with heartbeat timeout; returns (chunk, exhausted); raises HEARTBEAT_TIMEOUT when no bytes arrive within heartbeat_timeout."""
        try:
            coro = _anext_or_done(byte_iter)
            if heartbeat_timeout > 0:
                return await asyncio.wait_for(coro, timeout=heartbeat_timeout)
            return await coro
        except TimeoutError as exc:
            raise LLMTransportError(
                kind="HEARTBEAT_TIMEOUT",
                phase="in_stream",
                url=url,
                retryable=llm_stream_retry_on_heartbeat_timeout,
                detail=f"no bytes for {heartbeat_timeout:.1f}s",
            ) from exc

    @staticmethod
    async def stream_once(
        http: httpx.AsyncClient,
        url: str,
        history: list[LLMMessage],
        tool_defs: list[dict[str, Any]],
        temperature: float,
        max_tokens: int,
        malformed_retry: int,
        heartbeat_timeout: float,
        llm_stream_retry_on_heartbeat_timeout: bool,
        on_token: Callable[[str], None] | None = None,
        on_usage: Callable[[int, int], None] | None = None,
        stat_parse_errors_ref: list[int] | None = None,
    ) -> tuple[str | None, list[str], dict[int, AccumulatedToolCall], int]:
        """Execute one SSE connection attempt; returns (finish_reason, content_parts, tool_calls_map, parse_errors).

        Raises LLMTransportError on any failure, marked with the output received so far.
        """
        parser = RobustSSEParser(
            malformed_retry=malformed_retry,
        )
        content_parts: list[str] = []
        tool_calls_map: dict[int, AccumulatedToolCall] = {}
        finish_reason: str | None = None

        try:
            async with http.stream(
                "POST",
                url,
                json=LlmSseStreamHandler._build_payload(
                    history, tool_defs, temperature, max_tokens, stream=True
                ),
            ) as resp:
                await LlmSseStreamHandler._handle_status(resp, url)

                byte_iter = resp.aiter_bytes().__aiter__()
                is_done = False
                while True:
                    (
                        finish_reason,
                        is_done,
                        should_break,
                    ) = await LlmSseStreamHandler._process_next_chunk(
                        byte_iter,
                        url,
                        heartbeat_timeout,
                        llm_stream_retry_on_heartbeat_timeout,
                        parser,
                        content_parts,
                        tool_calls_map,
                        stat_parse_errors_ref,
                        on_token,
                        on_usage,
                        finish_reason,
                        is_done,
                    )
                    if should_break:
                        break

        except LLMTransportError as e:
            LlmSseStreamHandler._mark_partial_output(e, content_parts, tool_calls_map)
            raise
        except (TimeoutError, httpx.RequestError) as e:
            err = LlmTransportErrorHandler.translate_stream_error(e, url)
            LlmSseStreamHandler._mark_partial_output(err, content_parts, tool_calls_map)
            raise err from e

        parse_errors = parser.stat_parse_errors
        parser.stat_parse_errors = 0
        return finish_reason, content_parts, tool_calls_map, parse_errors

    @staticmethod
    async def _process_next_chunk(
        byte_iter: AsyncIterator[bytes],
        url: str,
        heartbeat_timeout: float,
        llm_stream_retry_on_heartbeat_timeout: bool,
        parser: RobustSSEParser,
        content_parts: list[str],
        tool_calls_map: dict[int, AccumulatedToolCall],
        stat_parse_errors_ref: list[int] | None,
        on_token: Callable[[str], None] | None,
        on_usage: Callable[[int, int], None] | None,
        finish_reason: str | None,
        is_done: bool,
    ) -> tuple[str | None, bool, bool]:
        """Read and process a single SSE chunk for one `stream_once` loop iteration.

        Must only be called from inside `stream_once`'s `try` block, so any `httpx`
        exception it does not itself catch is still translated by the enclosing
        `except` clauses there.

        Inputs: `byte_iter`, `url`, `heartbeat_timeout`,
        `llm_stream_retry_on_heartbeat_timeout`, `parser`, `content_parts`,
        `tool_calls_map`, `stat_parse_errors_ref`, `on_token`, `on_usage`, the current
        `finish_reason`, and the previous iteration's `is_done`. `content_parts`,
        `tool_calls_map`, and `stat_parse_errors_ref` are mutated in place.

        Returns `(finish_reason, is_done, should_break)`: the (possibly updated)
        `finish_reason`, the (possibly updated) `is_done`, and whether the caller's
        `while True:` loop should break.

        Raises LLMTransportError with kind="PREMATURE_EOF" if the stream is exhausted
        without having seen `[DONE]` or a `finish_reason`.
        """
        raw_chunk, exhausted = await LlmSseStreamHandler.read_next_chunk(
            byte_iter,
            heartbeat_timeout,
            url,
            llm_stream_retry_on_heartbeat_timeout,
        )
        if exhausted:
            if not is_done and finish_reason is None:
                raise LLMTransportError(
                    kind="PREMATURE_EOF",
                    phase="in_stream",
                    url=url,
                    retryable=True,
                )
            return finish_reason, is_done, True

        payloads, is_done = parser.feed(raw_chunk)
        if stat_parse_errors_ref is not None and parser.stat_parse_errors:
            stat_parse_errors_ref[0] += parser.stat_parse_errors
            parser.stat_parse_errors = 0

        reason = LlmSseHelpers.process_sse_payloads(
            payloads, content_parts, tool_calls_map, on_token, on_usage
        )
        if reason:
            finish_reason = reason

        return finish_reason, is_done, is_done

    @staticmethod
    def _mark_partial_output(
        error: LLMTransportError,
        content_parts: list[str],
        tool_calls_map: dict[int, AccumulatedToolCall],
    ) -> None:
        """Record on `error` what this attempt had received when it failed."""
        error.partial_text = "".join(content_parts)
        error.has_partial_tool_calls = bool(tool_calls_map)

    @staticmethod
    async def _handle_status(resp: httpx.Response, url: str) -> None:
        """Raise on HTTP errors."""
        try:
            resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            LlmTransportErrorHandler.raise_http_status_error(e, url)

    @staticmethod
    def _build_payload(
        history: list[LLMMessage],
        tool_defs: list[dict[str, Any]],
        temperature: float,
        max_tokens: int,
        stream: bool = True,
    ) -> dict[str, Any]:
        """Build the request payload for a chat completion request."""
        payload: dict[str, Any] = {
            "messages": history,
            "tools": tool_defs,
            "tool_choice": "auto",
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if stream:
            payload["stream"] = True
        return payload
