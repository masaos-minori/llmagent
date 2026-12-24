"""A failing rag_pipeline health probe is logged and keeps its failed state."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from unittest.mock import AsyncMock

import pytest
from mcp_servers.rag_pipeline import rag_pipeline_health_probe as probe
from mcp_servers.rag_pipeline import rag_pipeline_server as server


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("patched", "call", "expected"),
    [
        ("probe_rag_db", server._probe_rag_db_state, "unreadable"),
        ("probe_llm_reachable", lambda: server._llm_reachable("u"), False),
        ("probe_embed_reachable", lambda: server._embed_reachable("u"), False),
    ],
)
async def test_probe_failure_is_logged(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    patched: str,
    call: Callable[[], Awaitable[object]],
    expected: object,
) -> None:
    monkeypatch.setattr(probe, patched, AsyncMock(side_effect=RuntimeError("boom")))

    assert await call() == expected
    assert "health probe failed" in caplog.text
    assert "boom" in caplog.text
