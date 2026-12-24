#!/usr/bin/env python3
"""scripts/rag/llm_client.py

RagLLM class and module-level LLM functions for the RAG pipeline.

Provides:
  RagLLM              — LLM-based query expansion (MQE) and cross-encoder reranking
  get_embedding       — convert text to a float embedding vector

Import from here:  from rag.llm_client import RagLLM, get_embedding
"""

from __future__ import annotations

import logging
from typing import Any, cast

import httpx
import orjson
from shared.json_utils import (
    extract_llm_content,
    parse_http_json,
    parse_http_json_value,
)
from shared.types import (
    LLMMessage,
    RagConfig,
    RagHit,
)
from shared.vector_validation import (
    VectorFault,
    embedding_from_payload,
    first_element_violation,
    get_embedding_dims,
)

from rag.exceptions import RagExpansionError, RagRerankError
from rag.llm_prompts import (
    _MQE_MAX_TOKENS,
    _MQE_TEMPERATURE,
    _REFINER_PROMPT_TEMPLATE,
    _REFINER_TEMPERATURE,
    _RERANK_MAX_TOKENS,
    _RERANK_TEMPERATURE,
    MqeParseError,
    _apply_rerank_scores,
    _build_rerank_prompt,
    _mqe_prompt,
    _parse_mqe_response,
)
from rag.utils import chunk_label, format_chunk_content

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# RagLLM class
# ─────────────────────────────────────────────────────────────────────────────


class RagLLM:
    """LLM-based query expansion (MQE) and cross-encoder reranking."""

    def __init__(
        self,
        client: httpx.AsyncClient,
        llm_url: str,
        cfg: RagConfig | None = None,
    ) -> None:
        """Initialize with HTTP client, LLM URL, and optional config mapping."""
        self._client = client
        self._llm_url = llm_url
        self._cfg: RagConfig | dict[str, object] = cfg if cfg is not None else {}

    async def _call_llm(
        self,
        messages: list[LLMMessage],
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Call the chat LLM endpoint and return the response content string.

        The per-request timeout is the injected client's configured timeout,
        declared explicitly at the call site.
        """
        resp = await self._client.post(
            self._llm_url,
            json={
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=self._client.timeout,
        )
        resp.raise_for_status()
        chat_content: str = extract_llm_content(parse_http_json(resp))
        return chat_content

    async def expand_queries(self, query: str, context: str = "") -> list[str]:
        """Expand query to MQE paraphrases via LLM.

        Raises RagExpansionError on HTTP failure, connection error, or malformed
        response (null content, empty choices, invalid JSON body). Prompt
        construction failures (a bad ``mqe_prompt_template``) raise TypeError or
        ValueError unconverted, so a configuration defect stays loud. The result
        holds the original query first and at most ``mqe_n_queries`` distinct
        paraphrases.
        """
        # Built outside the try: a config defect must not be disguised as an
        # LLM failure (ragrev001).
        prompt = _mqe_prompt(query, context, cast(RagConfig, self._cfg))
        try:
            raw = await self._call_llm(
                [
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                _MQE_TEMPERATURE,
                _MQE_MAX_TOKENS,
            )
            result = _parse_mqe_response(
                raw, query, max_paraphrases=cast(RagConfig, self._cfg).mqe_n_queries
            )
            queries: list[str] = result.queries
            return queries
        except (
            httpx.HTTPStatusError,
            httpx.RequestError,
            orjson.JSONDecodeError,
            MqeParseError,
            ValueError,
        ) as e:
            raise RagExpansionError(f"MQE expansion failed: {e}") from e

    async def cross_encoder_rerank(
        self,
        query: str,
        candidates: list[RagHit],
        top_k: int,
        rag_min_score: float = 0.0,
    ) -> list[RagHit]:
        """Re-rank candidates with a single batch LLM call; drops below rag_min_score.

        Raises RagRerankError on HTTP failure, connection error, or parse failure.
        """
        if not candidates:
            return []
        try:
            raw = await self._call_llm(
                [
                    {
                        "role": "user",
                        "content": _build_rerank_prompt(
                            query, candidates, cast(RagConfig, self._cfg)
                        ),
                    }
                ],
                _RERANK_TEMPERATURE,
                _RERANK_MAX_TOKENS,
            )
        except (httpx.HTTPStatusError, httpx.RequestError, ValueError) as e:
            raise RagRerankError(f"Cross-encoder rerank LLM call failed: {e}") from e
        result = _apply_rerank_scores(raw, candidates, top_k)
        if rag_min_score > 0.0:
            result = [
                c
                for c in result
                if (getattr(c, "rerank_score", None) or 0.0) >= rag_min_score
            ]
            logger.info(
                "Rerank score filter: %s chunks remain (min_score=%s)",
                len(result),
                rag_min_score,
            )
        reranked: list[Any] = result
        return reranked

    async def refine_context(
        self,
        chunks: list[RagHit],
        query: str,
        max_tokens: int,
        per_chunk_chars: int,
        timeout: float,
    ) -> str:
        """Compress chunks to query-relevant key points via a single LLM call; raises on error so callers can fall back."""
        items = []
        for i, c in enumerate(chunks, 1):
            label, _url = chunk_label(c.title or "", c.url or "")
            text = format_chunk_content(c.content, max_chars=per_chunk_chars)
            items.append(f"[{i}] {label}\n{text}")
        items_text = "\n\n".join(items)
        prompt = _REFINER_PROMPT_TEMPLATE.format(query=query, items_text=items_text)
        resp = await self._client.post(
            self._llm_url,
            json={
                "messages": [{"role": "user", "content": prompt}],
                "temperature": _REFINER_TEMPERATURE,
                "max_tokens": max_tokens,
            },
            timeout=timeout,
        )
        resp.raise_for_status()
        refined_text: str = extract_llm_content(parse_http_json(resp))
        return refined_text


# ─────────────────────────────────────────────────────────────────────────────
# Module-level functions (externally imported)
# ─────────────────────────────────────────────────────────────────────────────


async def get_embedding(
    text: str, client: httpx.AsyncClient, embed_url: str
) -> list[float]:
    """Convert text to a float embedding vector.

    The per-request timeout is the injected client's configured timeout,
    declared explicitly at the call site.

    Raises ValueError if the response has no 'embedding' list, if its length is not
    the configured dimension, or if any element is non-numeric (booleans and null
    included), non-finite, or outside the float32 range, naming the offending index.
    The rules are the shared contract in `shared.vector_validation`.
    """
    resp = await client.post(
        embed_url,
        json={"content": text},
        timeout=client.timeout,
    )
    resp.raise_for_status()
    embedding = embedding_from_payload(parse_http_json_value(resp))
    if embedding is None:
        raise ValueError("missing or empty 'embedding' field in embed response")
    violation = first_element_violation(embedding, get_embedding_dims())
    if violation is not None:
        if violation.fault is VectorFault.LENGTH:
            raise ValueError(
                f"embedding length {violation.observed} does not match the "
                f"configured dimension {violation.expected}"
            )
        raise ValueError(
            f"invalid embedding element at index {violation.index}: "
            f"{violation.value_repr} "
            "(must be finite and within float32 range)"
        )
    return embedding


__all__ = [
    "RagHit",
    "RagLLM",
    "get_embedding",
]
