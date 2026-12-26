"""tests/agent/_state_manager_stubs.py

Shared stubs for the conversation state manager and repository reference tests: the
ctx-shaped stand-in, the configuration builder, the tokenizer stand-in, the manager
factory, and the section writer.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import cast

from agent.context import AgentContext, ConversationState, TurnState
from agent.conversation_state_manager import ConversationStateManager
from agent.repository_context import RepositoryContextSnapshot
from shared.token_counter import TokenizerUnavailableError


def make_config(
    *paths: str, enabled: bool = True, tokenize_url: str = ""
) -> SimpleNamespace:
    """Return the ctx-shaped configuration the caller reads, with the given sources.

    `tokenize_url` keeps the unconfigured default so the fail-closed cases read an empty
    path; the supplied-lookup cases pass a configured one.
    """
    entries = [
        SimpleNamespace(
            path=path,
            required=False,
            authority="observed",
            max_chars=0,
        )
        for path in paths
    ]
    return SimpleNamespace(
        repository_context=SimpleNamespace(
            repository_context_enabled=enabled,
            repository_context_sources=entries,
            repository_context_max_files=0,
            repository_context_max_total_chars=0,
            repository_context_max_tokens=200,
        ),
        llm=SimpleNamespace(tokenize_url=tokenize_url),
    )


class StubCtx:
    """A ctx stand-in with the read-only accessor AgentContext exposes (Decision D3)."""

    def __init__(
        self,
        cfg: SimpleNamespace,
        http: object | None = None,
        memory: object | None = None,
    ) -> None:
        self.conv = ConversationState()
        self.turn = TurnState()
        self.session = SimpleNamespace(session_id="test-session")
        self.cfg = cfg
        self.services = SimpleNamespace(
            repository_context=None, http=http, memory=memory
        )

    @property
    def services_required(self) -> SimpleNamespace:
        return self.services

    @property
    def repository_context(self) -> RepositoryContextSnapshot | None:
        snapshot: RepositoryContextSnapshot | None = self.services.repository_context
        return snapshot


class TokenizerStub:
    """Stand-in for `get_exact_token_count` as the caller patches it (REQ-001).

    Records the content of every call, so a case can count the requests, and returns the
    count it is configured with rather than a length estimate. `raises` reproduces the
    fail-closed condition.
    """

    def __init__(self, *, count: int | None = None, raises: bool = False) -> None:
        self.contents: list[str] = []
        self._count = count
        self._raises = raises

    async def __call__(
        self,
        payload: str,
        tokenize_url: str,
        http: object,
        timeout: float = 3.0,
        *,
        reason: str,
        category_count: int | None = None,
    ) -> int:
        self.contents.append(payload)
        if self._raises:
            raise TokenizerUnavailableError(reason, category_count=category_count)
        return self._count if self._count is not None else len(payload.split())


def make_manager(ctx: StubCtx) -> ConversationStateManager:
    """Return a manager over the stub ctx, with no background tasks."""
    return ConversationStateManager(
        cast("AgentContext", ctx), tasks=set(), on_discard=lambda task: None
    )


def write_sections(tmp_path) -> None:
    """Write three sections: the query terms are carried by one of them, not by all three."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "note.md").write_text(
        "# Policy\n\nreference term alpha", encoding="utf-8"
    )
    (tmp_path / "docs" / "other.md").write_text(
        "# Other\n\nbeta gamma\n\n# Extra\n\ndelta epsilon", encoding="utf-8"
    )
