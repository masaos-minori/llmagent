"""scripts/shared/token_counter.py

Accurate token counting via llamacpp /tokenize endpoint.

Priority:
  1. LLM usage.prompt_tokens (passed as last_input_tokens) — exact
  2. POST /tokenize endpoint   (llamacpp standard API)      — exact
  3. Category-aware estimate                               — estimated

The priority order above applies to the display path only. A budget decision reads the
exact count through `get_exact_token_count()`, which fails closed instead of estimating,
so the estimate below is never a decision source.

The display path uses category-aware estimation with different character-to-token ratios
per content type:

  - Natural language text (user/assistant/tool):   4.0 chars/token
  - Structured JSON (assistant tool_calls):        2.5 chars/token
  - System messages (mixed format):                3.5 chars/token

This is more accurate than a simple ``chars // 4`` heuristic, especially for
multilingual text and structured tool payloads.  The count is marked
``is_exact=False`` to distinguish it from LLM-provided or /tokenize-derived
counts.
"""

import logging
from collections.abc import Sequence
from typing import Any, Final

import httpx

from shared.chat_template import ChatTemplateUnavailableError, load_chat_template
from shared.json_utils import (
    dumps as _json_dumps,
)
from shared.json_utils import (
    parse_http_json,
)
from shared.token_estimation import estimate_tokens
from shared.types import LLMMessage

logger = logging.getLogger(__name__)


class _WarnOnce:
    """Module-level warn-once helper that suppresses repeated messages per session."""

    def __init__(self) -> None:
        """Initialize with no warnings emitted yet."""
        self._warned: bool = False

    def log(self, msg: str, *args: object) -> None:
        """Emit a warning message only once per session instance."""
        if not self._warned:
            logger.warning(msg, *args)
            self._warned = True

    def reset(self) -> None:
        """Reset the warn-once flag after a successful call."""
        self._warned = False


def _serialise_for_tokenize(history: list[LLMMessage]) -> str:
    """Flatten history to a single string for the /tokenize endpoint."""
    parts: list[str] = []
    for msg in history:
        role = msg.get("role", "")
        content_raw = msg.get("content")
        content = content_raw if isinstance(content_raw, str) else ""
        if content:
            parts.append(f"{role}: {content}")
        for tc in msg.get("tool_calls") or []:
            parts.append(_json_dumps(tc))
    return "\n".join(parts)


async def get_token_count(
    history: list[LLMMessage],
    tokenize_url: str,
    http: httpx.AsyncClient,
    timeout: float = 3.0,
    warn_once: _WarnOnce | None = None,
) -> tuple[int, bool]:
    """Return (token_count, is_exact) for the given history."""
    if not tokenize_url:
        return estimate_tokens(history)[0], False

    text = _serialise_for_tokenize(history)
    try:
        n_tokens = await _fetch_token_count(text, tokenize_url, http, timeout)
        if n_tokens > 0:
            if warn_once is not None:
                warn_once.reset()
            return n_tokens, True
        logger.warning("token_counter: /tokenize returned n_tokens=0, falling back")
    except (TimeoutError, httpx.HTTPStatusError, httpx.RequestError, ValueError) as exc:
        _warn_tokenize_unavailable(exc, warn_once)

    return estimate_tokens(history)[0], False


async def _fetch_token_count(
    text: str,
    tokenize_url: str,
    http: httpx.AsyncClient,
    timeout: float,
) -> int:
    """POST to /tokenize and extract n_tokens from the response."""
    resp = await http.post(
        tokenize_url,
        content=_json_dumps({"content": text}).encode(),
        headers={"Content-Type": "application/json"},
        timeout=timeout,
    )
    resp.raise_for_status()
    data = parse_http_json(resp)
    return _extract_n_tokens(data)


def _extract_n_tokens(data: dict[str, object]) -> int:
    """Extract the token count from a decoded /tokenize response payload."""
    n_tokens_raw = data.get("n_tokens")
    tokens_raw = data.get("tokens")
    if isinstance(n_tokens_raw, int) and n_tokens_raw > 0:
        return n_tokens_raw
    if isinstance(tokens_raw, list):
        return len(tokens_raw)
    return 0


def _warn_tokenize_unavailable(
    exc: Exception,
    warn_once: _WarnOnce | None = None,
) -> None:
    """Log a warning when /tokenize is unavailable."""
    msg = "token_counter: /tokenize unavailable (%s), using category-aware estimate"
    if warn_once is not None:
        warn_once.log(msg, exc)
    else:
        logger.warning(msg, exc)


# Config field path named by the fail-closed message. The failure signal carries this
# name and a count only, never the serialized text sent to the endpoint.
TOKENIZE_URL_FIELD_PATH: Final = "llm.tokenize_url"


class TokenizerUnavailableError(RuntimeError):
    """Fail-closed signal for a budget decision that needs the exact count.

    Aggregate fields only: the reason code, the configured field path, and the category
    count that triggered the decision. The text being counted is not stored, so repository
    content, Episodic contents, secrets, personal data and raw tool results cannot enter it.
    """

    def __init__(
        self,
        reason: str,
        *,
        category_count: int | None = None,
        field_path: str = TOKENIZE_URL_FIELD_PATH,
    ) -> None:
        """Initialize with the reason code and the aggregate count."""
        self.reason = reason
        self.field_path = field_path
        self.category_count = category_count
        super().__init__(self._aggregate_message())

    def _aggregate_message(self) -> str:
        """Build the message from the reason code, the field path and the count only."""
        parts = [
            f"tokenizer unavailable: reason={self.reason}",
            f"field={self.field_path}",
            (
                f"count={self.category_count}"
                if self.category_count is not None
                else "count=not counted"
            ),
        ]
        return " ".join(parts)


async def get_exact_token_count(
    payload: Sequence[LLMMessage] | str,
    tokenize_url: str,
    http: httpx.AsyncClient,
    timeout: float = 3.0,
    *,
    reason: str,
    category_count: int | None = None,
) -> int:
    """Return an exact token count for a decision, or fail closed.

    Unlike `get_token_count()` this never falls back to the display estimate: an empty
    `tokenize_url`, an unreachable endpoint, or a zero and unusable response raises
    `TokenizerUnavailableError`.

    Args:
        payload: Messages to count, or text already serialized, such as a tool schema.
        tokenize_url: Configured tokenizer endpoint.
        http: Shared HTTP client.
        timeout: Request timeout in seconds.
        reason: Fail-closed reason code supplied by the caller, so this leaf module does
            not name the agent-layer codes.
        category_count: Aggregate count of the category being measured.
    """
    if not tokenize_url:
        raise TokenizerUnavailableError(reason, category_count=category_count)

    text = (
        payload if isinstance(payload, str) else _serialise_for_tokenize(list(payload))
    )
    try:
        n_tokens = await _fetch_token_count(text, tokenize_url, http, timeout)
    except (TimeoutError, httpx.HTTPStatusError, httpx.RequestError, ValueError) as exc:
        raise TokenizerUnavailableError(reason, category_count=category_count) from exc

    if n_tokens <= 0:
        raise TokenizerUnavailableError(reason, category_count=category_count)
    return n_tokens


async def get_exact_request_token_count(
    messages: Sequence[LLMMessage],
    tools: Sequence[dict[str, Any]],
    tokenize_url: str,
    http: httpx.AsyncClient,
    timeout: float = 3.0,
    *,
    reason: str,
) -> int:
    """Return the exact token count of one whole request, or fail closed.

    The request is rendered with the server's chat template first, so the count holds
    the role markers and the tool instructions that a per-text count leaves out.
    """
    if not tokenize_url:
        raise TokenizerUnavailableError(reason)
    try:
        template = await load_chat_template(tokenize_url, http, timeout)
        text = template.render(messages, tools)
    except ChatTemplateUnavailableError as exc:
        raise TokenizerUnavailableError(reason) from exc
    return await get_exact_token_count(text, tokenize_url, http, timeout, reason=reason)
