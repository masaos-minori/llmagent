"""tests/shared/test_llm_stream_exit_contract.py
Exit-by-exit contract for LLM streaming: normal completion returns the
LLMResponse only; completion after a reconnect carries only the final attempt's
content; retry exhaustion exits through LLMTransportError with partial_text set
from content that arrived before the failure, never as a return; a non-retryable
kind after content is not reconnected; cancellation propagates untranslated and
produces no partial_text (no survival guarantee, pinned as current behavior).
Partial output exists only on LLMTransportError.partial_text and is diagnostic.

Requirement source: REQ-001, REQ-002, REQ-007, REQ-008, from
plans/done/20261210-173606_shared005_llm-streaming-partial-contract.md.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import AsyncMock, patch

import httpx
import pytest
import respx
from shared.llm_client import LLMClient
from shared.llm_exceptions import LLMTransportError
from shared.llm_reconnect import LlmReconnectHandler
from shared.llm_sse_stream import LlmStreamSettings
from shared.types import LLMMessage, LLMResponse

pytestmark = pytest.mark.contract

_URL = "http://llm/v1/chat"
_HISTORY: list[LLMMessage] = [{"role": "user", "content": "hi"}]


def _settings(**values: Any) -> LlmStreamSettings:
    defaults: dict[str, Any] = {
        "reconnect_max": 0,
        "retry_base_delay": 0.0,
        "retry_on_malformed_chunk": False,
    }
    return LlmStreamSettings(**(defaults | values))


class _MockStream(httpx.AsyncByteStream):
    """Minimal httpx-compatible async byte stream for testing."""

    def __init__(self, gen: AsyncIterator[bytes]) -> None:
        self._gen = gen

    async def __aiter__(self) -> AsyncIterator[bytes]:
        async for chunk in self._gen:
            yield chunk

    async def aclose(self) -> None:
        pass


def _delta_then_fail(delta_text: str, error: BaseException) -> _MockStream:
    """One SSE content delta, then the given failure mid-stream."""
    delta = (
        b'data: {"choices":[{"delta":{"content":"'
        + delta_text.encode("utf-8")
        + b'"},"finish_reason":null}]}\n\n'
    )

    async def _gen() -> AsyncIterator[bytes]:
        yield delta
        raise error

    return _MockStream(_gen().__aiter__())


def _happy_body(text: str) -> bytes:
    return (
        b'data: {"choices":[{"delta":{"content":"'
        + text.encode("utf-8")
        + b'"},"finish_reason":null}]}\n\n'
        b'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\n'
        b"data: [DONE]\n\n"
    )


def _make_client(http: httpx.AsyncClient) -> LLMClient:
    return LLMClient(
        http,
        retry_base_delay=0.0,
        temperature=0.5,
        max_tokens=100,
        sse_heartbeat_timeout=0.0,
        sse_malformed_retry=2,
        sse_reconnect_max=3,
        llm_stream_retry_on_heartbeat_timeout=True,
        llm_stream_retry_on_malformed_chunk=True,
    )


async def _handler_stream(http: httpx.AsyncClient) -> tuple[LLMResponse, int, int, int]:
    return await LlmReconnectHandler.stream(
        http,
        _URL,
        _HISTORY,
        [],
        _settings(
            temperature=0.5,
            max_tokens=100,
            malformed_retry=2,
            heartbeat_timeout=0.0,
            reconnect_max=3,
            retry_base_delay=0.0,
            retry_on_heartbeat_timeout=True,
            retry_on_malformed_chunk=True,
        ),
    )


class TestHandlerStreamExits:
    @pytest.mark.asyncio
    async def test_normal_completion_returns_response_with_zero_counters(self) -> None:
        with respx.mock:
            respx.post(_URL).mock(
                return_value=httpx.Response(200, content=_happy_body("hello"))
            )
            response, reconnects, heartbeat, parse_errors = await _handler_stream(
                httpx.AsyncClient()
            )
        assert isinstance(response, LLMResponse)
        assert response.message.get("content") == "hello"
        assert (reconnects, heartbeat, parse_errors) == (0, 0, 0)

    @pytest.mark.asyncio
    async def test_completion_after_reconnect_carries_only_final_attempt_content(
        self,
    ) -> None:
        call_count = [0]

        def _side_effect(request: httpx.Request) -> httpx.Response:
            call_count[0] += 1
            if call_count[0] == 1:
                raise httpx.ConnectError("refused")
            return httpx.Response(200, content=_happy_body("reconnected"))

        with respx.mock:
            respx.post(_URL).mock(side_effect=_side_effect)
            with patch("asyncio.sleep", new_callable=AsyncMock):
                response, reconnects, heartbeat, parse_errors = await _handler_stream(
                    httpx.AsyncClient()
                )
        assert response.message.get("content") == "reconnected"
        assert reconnects == 1
        assert (heartbeat, parse_errors) == (0, 0)

    @pytest.mark.asyncio
    async def test_exhaustion_without_partial_text_raises_empty_partial(self) -> None:
        with respx.mock:
            respx.post(_URL).mock(side_effect=httpx.ConnectError("refused"))
            with patch("asyncio.sleep", new_callable=AsyncMock):
                with pytest.raises(LLMTransportError) as exc_info:
                    await _handler_stream(httpx.AsyncClient())
        assert exc_info.value.partial_text == ""

    @pytest.mark.asyncio
    async def test_exhaustion_with_partial_text_raises_with_arrived_content(
        self,
    ) -> None:
        with respx.mock:
            respx.post(_URL).mock(
                return_value=httpx.Response(
                    200,
                    stream=_delta_then_fail("part", httpx.RemoteProtocolError("boom")),
                )
            )
            with patch("asyncio.sleep", new_callable=AsyncMock):
                with pytest.raises(LLMTransportError) as exc_info:
                    await _handler_stream(httpx.AsyncClient())
        assert exc_info.value.partial_text == "part"

    @pytest.mark.asyncio
    async def test_non_retryable_kind_with_partial_text_is_not_reconnected(
        self,
    ) -> None:
        call_count = [0]

        def _side_effect(request: httpx.Request) -> httpx.Response:
            call_count[0] += 1
            return httpx.Response(
                200,
                stream=_delta_then_fail("part", httpx.RemoteProtocolError("boom")),
            )

        with respx.mock:
            respx.post(_URL).mock(side_effect=_side_effect)
            with patch("asyncio.sleep", new_callable=AsyncMock):
                with pytest.raises(LLMTransportError) as exc_info:
                    await _handler_stream(httpx.AsyncClient())
        assert call_count[0] == 1
        assert exc_info.value.retryable is False
        assert exc_info.value.partial_text == "part"

    @pytest.mark.asyncio
    async def test_cancellation_propagates_untranslated_without_partial_text(
        self,
    ) -> None:
        with respx.mock:
            respx.post(_URL).mock(
                return_value=httpx.Response(
                    200, stream=_delta_then_fail("part", asyncio.CancelledError())
                )
            )
            with pytest.raises(asyncio.CancelledError) as exc_info:
                await _handler_stream(httpx.AsyncClient())
        assert not isinstance(exc_info.value, LLMTransportError)
        assert not hasattr(exc_info.value, "partial_text")


class TestClientStreamExits:
    @pytest.mark.asyncio
    async def test_client_returns_response_and_accumulates_counters(self) -> None:
        call_count = [0]

        def _side_effect(request: httpx.Request) -> httpx.Response:
            call_count[0] += 1
            if call_count[0] == 1:
                raise httpx.ConnectError("refused")
            return httpx.Response(200, content=_happy_body("reconnected"))

        client = _make_client(httpx.AsyncClient())
        with respx.mock:
            respx.post(_URL).mock(side_effect=_side_effect)
            with patch("asyncio.sleep", new_callable=AsyncMock):
                response = await client.stream(_URL, _HISTORY, [])
        assert isinstance(response, LLMResponse)
        assert response.message.get("content") == "reconnected"
        assert client.stat_reconnects == 1
        assert client.stat_heartbeat_timeouts == 0
        assert client.stat_parse_errors == 0
        assert not hasattr(client, "stat_partial_completions")

    @pytest.mark.asyncio
    async def test_client_cancellation_propagates_and_leaves_counters_at_zero(
        self,
    ) -> None:
        client = _make_client(httpx.AsyncClient())
        with respx.mock:
            respx.post(_URL).mock(
                return_value=httpx.Response(
                    200, stream=_delta_then_fail("part", asyncio.CancelledError())
                )
            )
            with pytest.raises(asyncio.CancelledError) as exc_info:
                await client.stream(_URL, _HISTORY, [])
        assert not isinstance(exc_info.value, LLMTransportError)
        assert (
            client.stat_reconnects,
            client.stat_heartbeat_timeouts,
            client.stat_parse_errors,
        ) == (0, 0, 0)
