"""tests/agent/test_startup_prompt_setup.py

Behavior-lock tests for agent/startup.py: PromptSetup class.

Migrated from TestStartupOrchestratorSetupPrompt and TestStartupMemoryFailures
in tests/test_startup.py when _setup_prompt + _classify_memory_failure were
extracted to PromptSetup (REQ-006). amem008 row 70 removed the memory-setup
fixture, the memory-injection and failure-classification cases, and the
pinned-notes regression with the memory startup path; what remains is the
prompt-source contract.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from agent.context import ConversationState
from agent.startup import PromptSetup

# ── Helpers ───────────────────────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def prompt_source_env(tmp_path: Path, monkeypatch: Any) -> Path:
    """Point the prompt reader at a temporary typed source for every test (row 18).

    ``setup_prompt()`` resolves the initial prompt through ``agent.prompt_source``;
    tests must not depend on the committed ``registry/manifests/prompt_source.toml``,
    so the resolved directory is redirected to a per-test fixture whose ``default``
    entry carries the prompt content these tests assert on.
    """
    manifest_dir = tmp_path / "manifests"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    (manifest_dir / "prompt_source.toml").write_text(
        'default = "Initial prompt"\n', encoding="utf-8"
    )
    monkeypatch.setenv("LLMAGENT_REGISTRY_DIR", str(tmp_path))
    return tmp_path


def _make_prompt_setup(
    system_prompt_name: str = "default",
    session_id: str = "test-session",
) -> tuple[PromptSetup, MagicMock, MagicMock]:
    """Return a PromptSetup with mocked ctx/view for setup_prompt() tests.

    The prompt content is supplied by the typed source fixture (the autouse
    ``prompt_source_env``), not by ``ctx.cfg.tool``; the reader resolves it the
    same way production does.
    """
    ctx = MagicMock()
    ctx.conv = ConversationState()
    ctx.conv.system_prompt_name = system_prompt_name
    ctx.session.session_id = session_id
    view = MagicMock()
    ps = PromptSetup(ctx, view)
    return ps, ctx, view


# ── PromptSetup.setup_prompt ──────────────────────────────────────────────────


class TestPromptSetupSetupPrompt:
    """Behavior-lock tests for PromptSetup.setup_prompt(): the prompt is the typed source content."""

    @pytest.mark.asyncio
    async def test_system_prompt_content_is_the_source_entry(self) -> None:
        """The resolved entry is the whole prompt: nothing else is appended."""
        ps, ctx, _ = _make_prompt_setup()

        await ps.setup_prompt()

        assert ctx.conv.system_prompt_content == "Initial prompt"

    @pytest.mark.asyncio
    async def test_history_set_to_system_message(self) -> None:
        """conv.history is set to [system message] after setup_prompt."""
        ps, ctx, _ = _make_prompt_setup()

        await ps.setup_prompt()

        assert len(ctx.conv.history) == 1
        assert ctx.conv.history[0] == {"role": "system", "content": "Initial prompt"}

    @pytest.mark.asyncio
    async def test_explicit_name_resolves_from_typed_source(
        self, prompt_source_env: Path
    ) -> None:
        """An explicit name resolves to its entry in the typed source (AC-4)."""
        source = prompt_source_env / "manifests" / "prompt_source.toml"
        source.write_text(
            'default = "Initial prompt"\nstrict = "Strict prompt"\n', encoding="utf-8"
        )
        ps, ctx, _ = _make_prompt_setup(system_prompt_name="strict")

        await ps.setup_prompt()

        assert ctx.conv.system_prompt_content == "Strict prompt"
        assert ctx.conv.history[0] == {"role": "system", "content": "Strict prompt"}
