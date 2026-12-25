"""scripts/shared/token_counter.py — Exact token counting through llamacpp /tokenize.

A budget decision reads the count through `get_exact_token_count()` or
`get_exact_request_token_count()`. Both fail closed: they raise
`TokenizerUnavailableError` and never substitute an estimate. Display estimates live in
`shared/token_estimation.py`.
"""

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
from shared.types import LLMMessage


def _serialise_for_tokenize(history: list[LLMMessage]) -> str:
    """Flatten history to a single string for the /tokenize endpoint."""
    parts: list[str] = []
    for msg in history:
        role = msg.get("role", "")
        content_raw = msg.get("content")
        content = content_raw if isinstance(content_raw, str) else ""
        if content:
            parts.append(f"{role}: {content}")
        parts.extend(_json_dumps(tc) for tc in msg.get("tool_calls") or [])
    return "\n".join(parts)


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

    No estimate is substituted: an empty `tokenize_url`, an unreachable endpoint, or a
    zero and unusable response raises `TokenizerUnavailableError`.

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
