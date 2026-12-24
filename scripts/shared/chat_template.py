#!/usr/bin/env python3
"""scripts/shared/chat_template.py

Chat-template rendering — render a request the way llama-server does, so that its exact
token count can be taken.

The template and the context size come from the server's `/props`. The template is
remote input, so it is compiled in an immutable Jinja sandbox.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, NoReturn

import httpx
from jinja2 import TemplateError, nodes
from jinja2.ext import Extension
from jinja2.parser import Parser
from jinja2.sandbox import ImmutableSandboxedEnvironment

from shared.json_utils import parse_http_json
from shared.types import LLMMessage

_TOKENIZE_SUFFIX = "/tokenize"
_PROPS_SUFFIX = "/props"


class ChatTemplateUnavailableError(RuntimeError):
    """The server gave no usable chat template, or a request cannot be rendered."""


class _GenerationTag(Extension):
    """Accept the training-only `generation` block and render its body unchanged."""

    tags = {"generation"}

    def parse(self, parser: Parser) -> list[nodes.Node]:
        next(parser.stream)
        return parser.parse_statements(("name:endgeneration",), drop_needle=True)


def _to_json(
    value: object, ensure_ascii: bool = False, indent: int | None = None
) -> str:
    """Replace Jinja's `tojson`, which escapes for HTML and so changes the count."""
    return json.dumps(value, ensure_ascii=ensure_ascii, indent=indent)


def _raise_exception(message: str) -> NoReturn:
    raise TemplateError(message)


def _with_decoded_arguments(message: LLMMessage) -> dict[str, Any]:
    """Return *message* with tool-call arguments as objects, as the server passes them."""
    rendered: dict[str, Any] = dict(message)
    if not message.get("tool_calls"):
        return rendered
    calls: list[dict[str, Any]] = []
    for call in message.get("tool_calls") or []:
        function: dict[str, Any] = dict(call.get("function") or {})
        arguments = function.get("arguments")
        if isinstance(arguments, str) and arguments.strip():
            try:
                function["arguments"] = json.loads(arguments)
            except json.JSONDecodeError:
                # The model produced broken JSON; count it as one raw value.
                function["arguments"] = {"arguments": arguments}
        calls.append({**call, "function": function})
    rendered["tool_calls"] = calls
    return rendered


@dataclass(frozen=True)
class ChatTemplate:
    """A compiled chat template and the server values needed to use it."""

    source: str
    bos_token: str = ""
    eos_token: str = ""
    n_ctx: int | None = None

    def render(
        self, messages: Sequence[LLMMessage], tools: Sequence[dict[str, Any]]
    ) -> str:
        """Render one request, including the generation prompt."""
        environment = ImmutableSandboxedEnvironment(
            trim_blocks=True,
            lstrip_blocks=True,
            extensions=["jinja2.ext.loopcontrols", _GenerationTag],
        )
        environment.filters["tojson"] = _to_json
        environment.globals["raise_exception"] = _raise_exception
        wrapped = [
            tool if "function" in tool else {"type": "function", "function": tool}
            for tool in tools
        ]
        try:
            return environment.from_string(self.source).render(
                messages=[_with_decoded_arguments(m) for m in messages],
                tools=wrapped or None,
                add_generation_prompt=True,
                bos_token=self.bos_token,
                eos_token=self.eos_token,
            )
        except (TemplateError, TypeError, ValueError, AttributeError) as exc:
            raise ChatTemplateUnavailableError(
                f"chat template cannot render the request: {type(exc).__name__}"
            ) from exc


_cache: dict[str, ChatTemplate] = {}


def props_url_for(tokenize_url: str) -> str:
    """Return the `/props` URL on the server that serves *tokenize_url*."""
    base = tokenize_url.rstrip("/").removesuffix(_TOKENIZE_SUFFIX)
    return f"{base}{_PROPS_SUFFIX}"


async def load_chat_template(
    tokenize_url: str, http: httpx.AsyncClient, timeout: float = 3.0
) -> ChatTemplate:
    """Return the server's chat template, fetched once per process and server.

    A model swapped on a running server is picked up only after a restart.
    """
    url = props_url_for(tokenize_url)
    cached = _cache.get(url)
    if cached is not None:
        return cached
    try:
        resp = await http.get(url, timeout=timeout)
        resp.raise_for_status()
        data = parse_http_json(resp)
    except (TimeoutError, httpx.HTTPError, ValueError) as exc:
        raise ChatTemplateUnavailableError(f"no response from {url}") from exc
    source = data.get("chat_template")
    if not isinstance(source, str) or not source:
        raise ChatTemplateUnavailableError(f"no chat_template in {url}")
    settings = data.get("default_generation_settings")
    n_ctx = settings.get("n_ctx") if isinstance(settings, dict) else None
    bos = data.get("bos_token")
    eos = data.get("eos_token")
    template = ChatTemplate(
        source=source,
        bos_token=bos if isinstance(bos, str) else "",
        eos_token=eos if isinstance(eos, str) else "",
        n_ctx=n_ctx if isinstance(n_ctx, int) and n_ctx > 0 else None,
    )
    _cache[url] = template
    return template


def clear_chat_template_cache() -> None:
    """Forget fetched templates; used by tests."""
    _cache.clear()
