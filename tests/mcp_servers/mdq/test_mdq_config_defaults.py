#!/usr/bin/env python3
"""Configured grep and outline values apply when a request omits them.

Source: issues/done/20261226-010724_mdqcfg001_apply-configured-mdq-grep.md (REQ-001, REQ-002).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from mcp_servers.mdq.mdq_models import (
    GrepDocsRequest,
    IndexPathsRequest,
    OutlineRequest,
)
from mcp_servers.mdq.mdq_service import MdqService

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.contract

CONTENT = """# Top

line before
a needle with a long tail
line after

### Deep

text
"""


@pytest.fixture
def path(tmp_path: Path) -> str:
    target = tmp_path / "doc.md"
    target.write_text(CONTENT, encoding="utf-8")
    return str(target.resolve())


@pytest.fixture
async def service(tmp_path: Path, path: str) -> MdqService:
    svc = MdqService(
        make_startup(
            str(tmp_path / "mdq.sqlite"),
            max_chars_per_match=10,
            context_before=0,
            context_after=0,
            max_outline_depth=1,
        )
    )
    svc._allowed_dirs = [str(tmp_path)]
    await svc.index_paths(IndexPathsRequest(paths=[path]))
    return svc


async def test_grep_uses_the_configured_values(service: MdqService) -> None:
    text, _ = await service.grep_docs(GrepDocsRequest(pattern="needle.*tail"))

    assert "Match: needle wit\n" in text
    assert "line before" not in text
    assert "line after" not in text


async def test_outline_uses_the_configured_depth(
    service: MdqService, path: str
) -> None:
    text, _ = await service.outline(OutlineRequest(path=path))

    assert "Top" in text
    assert "Deep" not in text


async def test_a_request_cannot_exceed_the_configured_caps(
    service: MdqService, path: str
) -> None:
    grep, _ = await service.grep_docs(
        GrepDocsRequest(pattern="needle.*tail", max_chars_per_match=500)
    )
    outline, _ = await service.outline(OutlineRequest(path=path, max_depth=6))

    assert "Match: needle wit\n" in grep
    assert "Deep" not in outline


async def test_a_request_can_narrow_the_caps(service: MdqService, path: str) -> None:
    grep, _ = await service.grep_docs(
        GrepDocsRequest(pattern="needle.*tail", max_chars_per_match=3)
    )

    assert "Match: nee\n" in grep


async def test_an_explicit_context_still_applies(service: MdqService) -> None:
    service.max_chars_per_match = 200
    text, _ = await service.grep_docs(
        GrepDocsRequest(pattern="needle", context_before=1, context_after=0)
    )

    assert "line before" in text
    assert "line after" not in text
