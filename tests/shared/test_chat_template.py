"""Tests for shared.chat_template and the whole-request token count."""

from __future__ import annotations

import json
from typing import Any, cast

import httpx
import pytest
from shared.chat_template import (
    ChatTemplate,
    ChatTemplateUnavailableError,
    clear_chat_template_cache,
    load_chat_template,
    props_url_for,
)
from shared.token_counter import (
    TokenizerUnavailableError,
    get_exact_request_token_count,
)

pytestmark = pytest.mark.characterization

_SOURCE = (
    "{% for t in tools or [] %}{{ t | tojson }}\n{% endfor %}"
    "{% for m in messages %}<{{ m.role }}>{{ m.content }}"
    "{% for c in m.tool_calls or [] %}"
    "{% for k, v in c.function.arguments | items %}{{ k }}={{ v }}{% endfor %}"
    "{% endfor %}\n{% endfor %}"
    "{% if add_generation_prompt %}<assistant>{% endif %}"
)


@pytest.fixture(autouse=True)
def _fresh_cache() -> None:
    clear_chat_template_cache()


def _client(props: dict[str, object] | None) -> httpx.AsyncClient:
    def _handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/props":
            if props is None:
                return httpx.Response(404)
            return httpx.Response(200, json=props)
        text = json.loads(request.content)["content"]
        return httpx.Response(200, json={"tokens": list(range(len(text)))})

    return httpx.AsyncClient(transport=httpx.MockTransport(_handle))


def test_props_url_replaces_tokenize_path() -> None:
    assert props_url_for("http://h:1/tokenize") == "http://h:1/props"


def test_render_wraps_tools_and_decodes_arguments() -> None:
    message = {
        "role": "assistant",
        "content": "",
        "tool_calls": [{"function": {"name": "f", "arguments": '{"a": "<b>"}'}}],
    }
    text = ChatTemplate(source=_SOURCE).render(cast("Any", [message]), [{"name": "f"}])

    assert '"type": "function"' in text
    assert "a=<b>" in text


def test_sandbox_refuses_attribute_escape() -> None:
    template = ChatTemplate(source="{{ messages.__class__.__mro__ }}{{ x.y.z }}")
    with pytest.raises(ChatTemplateUnavailableError):
        template.render([], [])


@pytest.mark.asyncio
async def test_request_count_is_taken_over_the_rendered_text() -> None:
    async with _client({"chat_template": _SOURCE}) as http:
        count = await get_exact_request_token_count(
            [{"role": "user", "content": "hi"}],
            [],
            "http://h/tokenize",
            http,
            reason="r",
        )

    # The count endpoint of the mock returns one token per character.
    rendered = ChatTemplate(source=_SOURCE).render(
        [{"role": "user", "content": "hi"}], []
    )
    assert count == len(rendered)


@pytest.mark.asyncio
async def test_missing_props_fails_closed() -> None:
    async with _client(None) as http:
        with pytest.raises(TokenizerUnavailableError):
            await get_exact_request_token_count(
                [], [], "http://h/tokenize", http, reason="r"
            )


@pytest.mark.asyncio
async def test_n_ctx_is_read_from_props() -> None:
    props = {"chat_template": "x", "default_generation_settings": {"n_ctx": 4096}}
    async with _client(cast("Any", props)) as http:
        template = await load_chat_template("http://h/tokenize", http)

    assert template.n_ctx == 4096
