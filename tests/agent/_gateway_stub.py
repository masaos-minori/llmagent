"""tests/agent/_gateway_stub.py

Gateway stand-in for MagicMock-based agent contexts.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock


def forwarding_gateway(ctx: MagicMock) -> MagicMock:
    """Return a gateway whose execute() forwards to the context's tool executor.

    The executor is looked up at call time, so a test may assign
    ``ctx.services_required.tools.execute`` after building the context.
    """

    async def _execute(
        _ctx: Any,
        name: str,
        args: dict[str, Any],
        *,
        grant: Any = None,
        context: Any,
    ) -> Any:
        return await ctx.services_required.tools.execute(name, args, context=context)

    gateway = MagicMock()
    gateway.execute = _execute
    return gateway
