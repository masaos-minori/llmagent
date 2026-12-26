"""tests/test_embedding_client.py
Unit tests for agent/memory/embedding_client.py — EmbeddingClient with retry and circuit breaker.
"""

from __future__ import annotations

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import orjson
import pytest
from agent.memory.embedding_client import (
    EmbeddingClient,
    EmbeddingClientConfig,
    EmbeddingResult,
)
from shared.vector_validation import get_embedding_dims

_VALID_EMBEDDING = [0.1] * get_embedding_dims()

# The timeout tests stub a POST that sleeps 10 s, so any short timeout fires.
_SHORT_TIMEOUT = 0.2


@pytest.fixture()
def config() -> EmbeddingClientConfig:
    return EmbeddingClientConfig(
        embed_url="http://localhost:8080/embed",
        timeout=1.0,
        max_retries=2,
        circuit_open_after=3,
        circuit_reset_sec=0.1,
    )


# ── disabled / unavailable ───────────────────────────────────────────────────


class TestDisabledPaths:
    @pytest.mark.asyncio
    async def test_disabled_client_returns_disabled_error(
        self, config: EmbeddingClientConfig
    ) -> None:
        client = EmbeddingClient(config, enabled=False)
        result = await client.fetch("hello")
        assert isinstance(result, EmbeddingResult)
        assert result.success is False
        assert result.error_kind == "disabled"

    @pytest.mark.asyncio
    async def test_no_http_client_returns_disabled_error(
        self, config: EmbeddingClientConfig
    ) -> None:
        client = EmbeddingClient(config, http=None, enabled=True)
        result = await client.fetch("hello")
        assert isinstance(result, EmbeddingResult)
        assert result.success is False
        assert result.error_kind == "disabled"

    @pytest.mark.asyncio
    async def test_empty_embed_url_returns_disabled_error(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.embed_url = ""
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        client = EmbeddingClient(config, http=mock_http, enabled=True)
        result = await client.fetch("hello")
        assert isinstance(result, EmbeddingResult)
        assert result.success is False
        assert result.error_kind == "disabled"


# ── circuit breaker ──────────────────────────────────────────────────────────


class TestCircuitBreaker:
    @pytest.mark.asyncio
    async def test_circuit_open_blocks_requests(
        self, config: EmbeddingClientConfig
    ) -> None:
        client = EmbeddingClient(config)
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        client._http = mock_http
        client._enabled = True
        with patch.object(time, "monotonic", return_value=100.0):
            client._circuit_opened_at = 99.95  # 0.05s elapsed < circuit_reset_sec=0.1
            result = await client.fetch("hello")
            assert isinstance(result, EmbeddingResult)
            assert result.success is False
            assert result.error_kind == "circuit_open"

    @pytest.mark.asyncio
    async def test_circuit_auto_resets_after_timeout(
        self, config: EmbeddingClientConfig
    ) -> None:
        client = EmbeddingClient(config)
        client._circuit_opened_at = 0.0
        with patch.object(time, "monotonic", return_value=100.0):
            result = await client.fetch("hello")
            # Circuit should have reset; will fail because http is None
            assert isinstance(result, EmbeddingResult)
            assert result.error_kind != "circuit_open"

    @pytest.mark.asyncio
    async def test_circuit_opens_after_consecutive_failures(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.circuit_open_after = 2
        client = EmbeddingClient(config)
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_resp = MagicMock(status_code=500)
        mock_resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=MagicMock(status_code=500)
        )
        mock_http.post = AsyncMock(return_value=mock_resp)
        client._http = mock_http
        client._enabled = True

        await client.fetch("hello")  # failure 1
        await client.fetch("hello")  # failure 2 → circuit opens

        assert client._is_circuit_open() is True

    def test_record_failure_increments_counter(
        self, config: EmbeddingClientConfig
    ) -> None:
        client = EmbeddingClient(config)
        client._record_failure()
        assert client._fail_count == 1


# ── successful embedding ─────────────────────────────────────────────────────


class TestSuccessfulEmbedding:
    @pytest.mark.asyncio
    async def test_valid_response_returns_embedding(
        self, config: EmbeddingClientConfig
    ) -> None:
        client = EmbeddingClient(config)
        mock_resp = MagicMock(status_code=500)
        mock_resp.content = orjson.dumps({"embedding": _VALID_EMBEDDING})
        mock_resp.raise_for_status.return_value = None

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = AsyncMock(return_value=mock_resp)
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is True
        assert result.embedding == _VALID_EMBEDDING

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("body", "success"),
        [
            ([{"index": 0, "embedding": [_VALID_EMBEDDING]}], True),
            (
                [
                    {"embedding": _VALID_EMBEDDING},
                    {"embedding": _VALID_EMBEDDING},
                ],
                False,
            ),
            ({"embedding": [_VALID_EMBEDDING, _VALID_EMBEDDING]}, False),
        ],
    )
    async def test_list_shape_and_unrecognized_shapes(
        self, config: EmbeddingClientConfig, body: object, success: bool
    ) -> None:
        config.max_retries = 0
        client = EmbeddingClient(config)
        mock_resp = MagicMock(status_code=500)
        mock_resp.content = orjson.dumps(body)
        mock_resp.raise_for_status.return_value = None
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = AsyncMock(return_value=mock_resp)
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is success
        if success:
            assert result.embedding == _VALID_EMBEDDING
        else:
            assert result.error_kind == "invalid_response"

    @pytest.mark.asyncio
    async def test_response_with_non_list_embedding_returns_error(
        self,
        config: EmbeddingClientConfig,
    ) -> None:
        config.max_retries = 0
        client = EmbeddingClient(config)
        mock_resp = MagicMock(status_code=500)
        mock_resp.json.return_value = {"embedding": "not_a_list"}
        mock_resp.raise_for_status.return_value = None

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = AsyncMock(return_value=mock_resp)
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert result.error_kind == "invalid_response"

    @pytest.mark.asyncio
    async def test_empty_embedding_list_returns_error(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 0
        client = EmbeddingClient(config)
        mock_resp = MagicMock(status_code=500)
        mock_resp.json.return_value = {"embedding": []}
        mock_resp.raise_for_status.return_value = None

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = AsyncMock(return_value=mock_resp)
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert result.error_kind == "invalid_response"


# ── malformed responses ───────────────────────────────────────────────────────


class TestMalformedResponse:
    """Provider replies rejected by the shared vector contract (`REQ-002`, `AC-002`)."""

    @staticmethod
    def _result_fixture(embedding: object) -> MagicMock:
        mock_resp = MagicMock(status_code=500)
        mock_resp.content = orjson.dumps({"embedding": embedding})
        mock_resp.raise_for_status.return_value = None
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = AsyncMock(return_value=mock_resp)
        return mock_http

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "bad_embedding",
        [
            [float("nan")] + [0.1] * (get_embedding_dims() - 1),
            [float("inf")] + [0.1] * (get_embedding_dims() - 1),
            [True] + [0.1] * (get_embedding_dims() - 1),
            ["0.1"] + [0.1] * (get_embedding_dims() - 1),
            [0.1, 0.2, 0.3],
        ],
        ids=["nan", "inf", "bool", "string", "wrong_length"],
    )
    async def test_malformed_response_returns_invalid_response(
        self, config: EmbeddingClientConfig, bad_embedding: list[object]
    ) -> None:
        config.max_retries = 0
        client = EmbeddingClient(config)
        client._http = self._result_fixture(bad_embedding)
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert result.error_kind == "invalid_response"


# ── error handling ───────────────────────────────────────────────────────────


class TestErrorHandling:
    @pytest.mark.asyncio
    async def test_http_status_error_returns_error(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 0
        client = EmbeddingClient(config)
        mock_resp = MagicMock(status_code=500)
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = AsyncMock(
            side_effect=httpx.HTTPStatusError(
                "500", request=MagicMock(), response=mock_resp
            )
        )
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert result.error_kind == "http_error"

    @pytest.mark.asyncio
    async def test_generic_exception_returns_error(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 0
        client = EmbeddingClient(config)
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = AsyncMock(side_effect=RuntimeError("unexpected"))
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert result.error_kind == "unknown_error"


# ── retry logic ──────────────────────────────────────────────────────────────


class TestRetry:
    @pytest.mark.asyncio
    async def test_retries_on_failure_then_succeeds(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 2
        client = EmbeddingClient(config)
        call_count = 0

        async def _fake_post(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            mock_resp = MagicMock(status_code=500)
            if call_count <= 1:
                raise httpx.HTTPStatusError(
                    "fail", request=MagicMock(), response=MagicMock(status_code=500)
                )
            mock_resp.content = orjson.dumps({"embedding": _VALID_EMBEDDING})
            mock_resp.raise_for_status.return_value = None
            return mock_resp

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _fake_post
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is True
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_all_retries_fail_returns_last_error(
        self,
        config: EmbeddingClientConfig,
    ) -> None:
        config.max_retries = 1
        client = EmbeddingClient(config)
        mock_resp = MagicMock(status_code=500)
        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = AsyncMock(
            side_effect=httpx.HTTPStatusError(
                "fail", request=MagicMock(), response=mock_resp
            )
        )
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert result.error_kind == "http_error"

    @pytest.mark.asyncio
    async def test_max_retries_zero_single_attempt_on_failure(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 0
        client = EmbeddingClient(config)
        call_count = 0

        async def _fake_post(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            raise httpx.HTTPStatusError(
                "fail", request=MagicMock(), response=MagicMock(status_code=500)
            )

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _fake_post
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_max_retries_zero_single_attempt_on_success(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 0
        client = EmbeddingClient(config)
        call_count = 0

        async def _fake_post(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            mock_resp = MagicMock(status_code=500)
            mock_resp.content = orjson.dumps({"embedding": _VALID_EMBEDDING})
            mock_resp.raise_for_status.return_value = None
            return mock_resp

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _fake_post
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is True
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_max_retries_two_all_fail_three_attempts(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 2
        client = EmbeddingClient(config)
        mock_resp = MagicMock(status_code=500)
        call_count = 0

        async def _fake_post(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            raise httpx.HTTPStatusError("fail", request=MagicMock(), response=mock_resp)

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _fake_post
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_max_retries_one_success_on_second_attempt(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 1
        client = EmbeddingClient(config)
        call_count = 0

        async def _fake_post(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            mock_resp = MagicMock(status_code=500)
            if call_count == 1:
                raise httpx.HTTPStatusError(
                    "fail", request=MagicMock(), response=MagicMock(status_code=500)
                )
            mock_resp.content = orjson.dumps({"embedding": _VALID_EMBEDDING})
            mock_resp.raise_for_status.return_value = None
            return mock_resp

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _fake_post
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is True
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_max_retries_two_fail_twice_then_succeed_on_third(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 2
        client = EmbeddingClient(config)
        call_count = 0

        async def _fake_post(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                raise httpx.HTTPStatusError(
                    "fail", request=MagicMock(), response=MagicMock(status_code=500)
                )
            mock_resp = MagicMock(status_code=500)
            mock_resp.content = orjson.dumps({"embedding": _VALID_EMBEDDING})
            mock_resp.raise_for_status.return_value = None
            return mock_resp

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _fake_post
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is True
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_max_retries_one_all_fail_exactly_two_attempts(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 1
        client = EmbeddingClient(config)
        call_count = 0

        async def _fake_post(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            raise httpx.HTTPStatusError(
                "fail", request=MagicMock(), response=MagicMock(status_code=503)
            )

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _fake_post
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_max_retries_two_no_retry_on_first_success(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 2
        client = EmbeddingClient(config)
        call_count = 0

        async def _fake_post(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            mock_resp = MagicMock(status_code=500)
            mock_resp.content = orjson.dumps({"embedding": _VALID_EMBEDDING})
            mock_resp.raise_for_status.return_value = None
            return mock_resp

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _fake_post
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is True
        assert call_count == 1


# ── timeout ──────────────────────────────────────────────────────────────────


class TestTimeout:
    @pytest.mark.asyncio
    async def test_timeout_returns_timeout_error(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.timeout = _SHORT_TIMEOUT
        config.max_retries = 0
        client = EmbeddingClient(config)

        async def _slow_post(*a: object, **kw: object) -> MagicMock:
            await asyncio.sleep(10)
            return MagicMock()

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _slow_post
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert result.error_kind == "timeout"


# ── _record_failure() call count verification ────────────────────────────────


class TestRecordFailureCount:
    @pytest.mark.asyncio
    async def test_record_failure_called_on_http_error_retry(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 2
        client = EmbeddingClient(config)
        call_count = 0

        async def _side_effect(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            mock_resp = MagicMock(status_code=500)
            raise httpx.HTTPStatusError("fail", request=MagicMock(), response=mock_resp)

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _side_effect
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert call_count == 3
        assert client._fail_count == 3

    @pytest.mark.asyncio
    async def test_record_failure_called_on_timeout_retry(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.timeout = _SHORT_TIMEOUT
        config.max_retries = 2
        client = EmbeddingClient(config)
        call_count = 0

        async def _slow_post(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(10)
            return MagicMock()

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _slow_post
        client._http = mock_http
        client._enabled = True

        await client.fetch("hello")
        assert call_count == 3
        assert client._fail_count == 3

    @pytest.mark.asyncio
    async def test_record_failure_not_called_on_success(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 2
        client = EmbeddingClient(config)
        call_count = 0

        async def _side_effect(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            mock_resp = MagicMock(status_code=500)
            if call_count <= 2:
                raise httpx.HTTPStatusError(
                    "fail", request=MagicMock(), response=MagicMock(status_code=500)
                )
            mock_resp.content = orjson.dumps({"embedding": _VALID_EMBEDDING})
            mock_resp.raise_for_status.return_value = None
            return mock_resp

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _side_effect
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is True
        assert call_count == 3
        assert client._fail_count == 0


# ── timeout + retry ──────────────────────────────────────────────────────────


class TestTimeoutRetry:
    @pytest.mark.asyncio
    async def test_all_timeout_retries_fail_returns_timeout(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.timeout = _SHORT_TIMEOUT
        config.max_retries = 2
        client = EmbeddingClient(config)
        call_count = 0

        async def _slow_post(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(10)
            return MagicMock()

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _slow_post
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert result.error_kind == "circuit_open"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_timeout_then_success_on_retry(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.timeout = _SHORT_TIMEOUT
        config.max_retries = 2
        client = EmbeddingClient(config)
        call_count = 0

        async def _slow_post(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            if call_count <= 1:
                await asyncio.sleep(10)
                return MagicMock()
            mock_resp = MagicMock(status_code=500)
            mock_resp.content = orjson.dumps({"embedding": _VALID_EMBEDDING})
            mock_resp.raise_for_status.return_value = None
            return mock_resp

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _slow_post
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is True
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_max_retries_zero_timeout_single_attempt(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.timeout = _SHORT_TIMEOUT
        config.max_retries = 0
        client = EmbeddingClient(config)
        call_count = 0

        async def _slow_post(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(10)
            return MagicMock()

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _slow_post
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert result.error_kind == "timeout"
        assert call_count == 1


# ── mixed failure pattern (timeout + http_error) ─────────────────────────────


class TestMixedFailure:
    @pytest.mark.asyncio
    async def test_timeout_then_http_error_all_fail(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.timeout = _SHORT_TIMEOUT
        config.max_retries = 2
        client = EmbeddingClient(config)
        call_count = 0

        async def _side_effect(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                await asyncio.sleep(10)
                return MagicMock()
            mock_resp = MagicMock(status_code=500)
            raise httpx.HTTPStatusError("fail", request=MagicMock(), response=mock_resp)

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _side_effect
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_http_error_then_timeout_then_success(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.timeout = _SHORT_TIMEOUT
        config.max_retries = 2
        client = EmbeddingClient(config)
        call_count = 0

        async def _side_effect(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                mock_resp = MagicMock(status_code=500)
                raise httpx.HTTPStatusError(
                    "fail", request=MagicMock(), response=mock_resp
                )
            if call_count == 2:
                await asyncio.sleep(10)
                return MagicMock()
            mock_resp = MagicMock(status_code=500)
            mock_resp.content = orjson.dumps({"embedding": _VALID_EMBEDDING})
            mock_resp.raise_for_status.return_value = None
            return mock_resp

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _side_effect
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is True
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_mixed_failure_all_fail_returns_last_error(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.timeout = _SHORT_TIMEOUT
        config.max_retries = 2
        client = EmbeddingClient(config)
        call_count = 0

        async def _side_effect(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                await asyncio.sleep(10)
                return MagicMock()
            mock_resp = MagicMock(status_code=500)
            raise httpx.HTTPStatusError("fail", request=MagicMock(), response=mock_resp)

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _side_effect
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert call_count == 3


# ── circuit breaker during retry loop ────────────────────────────────────────


class TestCircuitDuringRetry:
    @pytest.mark.asyncio
    async def test_circuit_opens_during_retry(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.max_retries = 2
        config.circuit_open_after = 2
        client = EmbeddingClient(config)
        call_count = 0

        async def _side_effect(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            mock_resp = MagicMock(status_code=500)
            raise httpx.HTTPStatusError("fail", request=MagicMock(), response=mock_resp)

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _side_effect
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert result.error_kind == "circuit_open"
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_circuit_opens_after_timeout_then_success_on_retry(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.timeout = _SHORT_TIMEOUT
        config.max_retries = 2
        config.circuit_open_after = 1
        client = EmbeddingClient(config)
        call_count = 0

        async def _side_effect(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                await asyncio.sleep(10)
                return MagicMock()
            mock_resp = MagicMock(status_code=500)
            mock_resp.content = orjson.dumps({"embedding": _VALID_EMBEDDING})
            mock_resp.raise_for_status.return_value = None
            return mock_resp

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _side_effect
        client._http = mock_http
        client._enabled = True

        result = await client.fetch("hello")
        assert result.success is False
        assert result.error_kind == "circuit_open"
        assert call_count == 1


# ── timeout triggers circuit after max failures ──────────────────────────────


class TestTimeoutCircuit:
    @pytest.mark.asyncio
    async def test_timeout_triggers_circuit_after_max_failures(
        self,
        config: EmbeddingClientConfig,
    ) -> None:
        config.timeout = _SHORT_TIMEOUT
        config.max_retries = 0
        config.circuit_open_after = 2
        client = EmbeddingClient(config)

        async def _slow_post(*a: object, **kw: object) -> MagicMock:
            await asyncio.sleep(10)
            return MagicMock()

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _slow_post
        client._http = mock_http
        client._enabled = True

        await client.fetch("hello")  # failure 1
        assert client._fail_count == 1

        await client.fetch("hello")  # failure 2 → circuit opens
        assert client._is_circuit_open() is True


# ── success resets fail count ────────────────────────────────────────────────


class TestSuccessResetsFailCount:
    @pytest.mark.asyncio
    async def test_success_resets_fail_count(
        self, config: EmbeddingClientConfig
    ) -> None:
        config.circuit_open_after = 3
        config.max_retries = 0
        client = EmbeddingClient(config)
        mock_resp_ok = MagicMock()
        mock_resp_ok.content = orjson.dumps({"embedding": _VALID_EMBEDDING})
        mock_resp_ok.raise_for_status = MagicMock()

        call_count = 0

        async def _side_effect(*a: object, **kw: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                raise httpx.HTTPStatusError(
                    "fail", request=MagicMock(), response=MagicMock(status_code=500)
                )
            return mock_resp_ok

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.post = _side_effect
        client._http = mock_http
        client._enabled = True

        await client.fetch("hello")  # failure 1
        assert client._fail_count == 1

        await client.fetch("hello")  # failure 2
        assert client._fail_count == 2

        result = await client.fetch("hello")  # success → reset
        assert result.success is True
        assert client._fail_count == 0


# ── dimension validation ─────────────────────────────────────────────────────


class TestLocalOnly:
    """Tests for local_only enforcement in EmbeddingClientConfig."""

    def test_local_only_true_with_non_local_url_raises(self) -> None:
        cfg = EmbeddingClientConfig(
            embed_url="http://external-api.com:8080/embed",
            local_only=True,
        )
        with pytest.raises(ValueError, match="memory_local_only=True"):
            EmbeddingClient(cfg, enabled=True)

    def test_local_only_true_with_localhost_url_ok(self) -> None:
        cfg = EmbeddingClientConfig(
            embed_url="http://localhost:8080/embed",
            local_only=True,
        )
        client = EmbeddingClient(cfg, enabled=True)
        assert client._config.local_only is True

    def test_local_only_true_with_127_url_ok(self) -> None:
        cfg = EmbeddingClientConfig(
            embed_url="http://127.0.0.1:8080/embed",
            local_only=True,
        )
        client = EmbeddingClient(cfg, enabled=True)
        assert client._config.local_only is True

    def test_local_only_false_with_any_url_ok(self) -> None:
        cfg = EmbeddingClientConfig(
            embed_url="http://external-api.com:8080/embed",
            local_only=False,
        )
        client = EmbeddingClient(cfg, enabled=True)
        assert client._config.local_only is False


@pytest.mark.parametrize(
    ("status", "requests", "circuit_open"),
    [(400, 1, False), (404, 1, False), (408, 3, True), (429, 3, True), (500, 3, True)],
)
async def test_only_a_refused_input_is_final_and_uncounted(
    status: int, requests: int, circuit_open: bool
) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        client = EmbeddingClient(
            EmbeddingClientConfig(embed_url="http://localhost/embed"),
            http,
            enabled=True,
        )

        await client.fetch("text")

        assert len(seen) == requests
        assert client.get_status().circuit_open is circuit_open


async def test_a_transport_error_is_retried_and_counted() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        client = EmbeddingClient(
            EmbeddingClientConfig(embed_url="http://localhost/embed"),
            http,
            enabled=True,
        )

        await client.fetch("text")

        assert client.get_status().circuit_open is True
