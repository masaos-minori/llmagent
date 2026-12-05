"""scripts/agent/startup_prompt_setup.py

System prompt setup: resolve the initial prompt from the typed source.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from agent.prompt_source import load_prompt_source

if TYPE_CHECKING:
    from agent.cli_view import CLIView


class PromptSetup:
    """Owns the initial system prompt."""

    def __init__(self, ctx: Any, view: CLIView) -> None:
        self._ctx = ctx
        self._view = view

    async def setup_prompt(self) -> None:
        """Resolve the initial system prompt from the typed source."""
        ctx = self._ctx
        # Read boundary of the single source (agent.prompt_source): a missing
        # source or missing default entry raises here, at the read, with no
        # code-level fallback.
        initial_prompt = load_prompt_source().content(ctx.conv.system_prompt_name)
        ctx.conv.system_prompt_content = initial_prompt
        await ctx.conv.replace_history([{"role": "system", "content": initial_prompt}])
